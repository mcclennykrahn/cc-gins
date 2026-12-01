"""Decompose first eligible antenna course error; evaluation truth never selects it."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, load_config
from ccgins.timing import at_or_after
from scripts.audit_causal_course import causal_course, wrap_angle
from scripts.audit_first_course import first_course


def fitted_course(t, position):
    """Unweighted least-squares course, with no truth-based acceptance gate."""
    tc = t - t.mean()
    velocity = tc @ (position - position.mean(axis=0)) / (tc @ tc)
    if np.linalg.norm(velocity[:2]) < 1e-12:
        return None
    return float(np.arctan2(velocity[1], velocity[0]))


def decompose(truth, imu, gnss, lever_arm):
    selected = first_course(imu, gnss)
    if selected is None:
        return dict(status='unavailable', time_s=None)
    index, course, rotation = selected
    now = gnss.t[index]
    observed = causal_course(gnss.t, gnss.pos, gnss.valid, now)
    mask = gnss.valid & at_or_after(gnss.t, observed['first_fix_s']) & (gnss.t <= now)
    # Selection above uses sensors only. Truth below is evaluation, at identical fixes.
    idx = gnss.idx[mask]
    origin = truth.p[idx]
    antenna = origin + np.einsum('nij,j->ni', truth.R[idx], lever_arm)
    ideal = fitted_course(gnss.t[mask], antenna)
    body = fitted_course(gnss.t[mask], origin)
    R = truth.R[gnss.idx[index]]
    yaw = float(np.arctan2(R[1, 0], R[0, 0]))
    row = dict(status='candidate', time_s=float(now), n_fixes=int(mask.sum()),
               rotation_deg=float(rotation), speed_mps=observed['speed_mps'],
               observed_yaw_error_deg=float(np.degrees(wrap_angle(course-yaw))),
               ideal_antenna_yaw_error_deg=None, origin_yaw_error_deg=None,
               noise_increment_deg=None, lever_increment_deg=None)
    if ideal is not None:
        row.update(ideal_antenna_yaw_error_deg=float(np.degrees(wrap_angle(ideal-yaw))),
                   noise_increment_deg=float(np.degrees(wrap_angle(course-ideal))))
    if body is not None:
        row['origin_yaw_error_deg'] = float(np.degrees(wrap_angle(body-yaw)))
    if ideal is not None and body is not None:
        row['lever_increment_deg'] = float(np.degrees(wrap_angle(ideal-body)))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--seeds', required=True, nargs='+', type=int)
    args = parser.parse_args()
    raw = load_config('configs/example_sim_white.yaml')
    result = dict(candidate_id='scheme_course_error_budget', production_changed=False,
                  protocol='First sensor-selected course; identical epochs for all components; '
                           'wrapped angular increments are not independent variance components.',
                  rows=[])
    for seed in args.seeds:
        truth, imu, gnss, _, gs = _build_inputs(raw, seed_override=seed)
        result['rows'].append(dict(seed=seed, **decompose(truth, imu, gnss, gs.lever_arm)))
        args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
