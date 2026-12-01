"""Offline startup error attribution at a frozen sensor-selected course epoch.

Truth and injected biases are diagnostic oracles only. Counterfactual errors
interact and must not be summed as an independent variance decomposition.
"""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ccgins.cli import _build_inputs, load_config
from ccgins.geometry import so3_log
from scripts.audit_first_course import first_course
from scripts.audit_coarse_alignment import angle_deg
from scripts.audit_startup_attitude import transported_up, attitude_from_up_course


def components(truth, imu, gnss):
    selected = first_course(imu, gnss)
    if selected is None:
        return dict(status='unavailable')
    index, course, _ = selected
    now = float(gnss.t[index])
    # Freeze the sensor-selected epoch before any oracle substitution.
    R = truth.R[gnss.idx[index]]
    true_up = R[2, :]
    heading = np.arctan2(R[1, 0], R[0, 0])
    variants = {
        'measured': (imu.gyro, imu.accel),
        'ideal': (truth.gyro, truth.accel),
        'ideal_gyro': (truth.gyro, imu.accel),
        'ideal_accel': (imu.gyro, truth.accel),
        'remove_accel_bias': (imu.gyro, imu.accel - imu.accel_bias),
        'remove_gyro_bias': (imu.gyro - imu.gyro_bias, imu.accel),
        'remove_both_biases': (imu.gyro - imu.gyro_bias, imu.accel - imu.accel_bias),
    }
    rows = {}
    for name, (gyro, accel) in variants.items():
        up = transported_up(SimpleNamespace(t=imu.t, dt=imu.dt, gyro=gyro, accel=accel), now)
        estimate = attitude_from_up_course(up, course)
        oracle_heading = attitude_from_up_course(up, heading)
        rows[name] = dict(tilt_deg=angle_deg(up, true_up),
            attitude_deg=float(np.rad2deg(np.linalg.norm(so3_log(estimate @ R.T)))),
            true_heading_attitude_deg=float(np.rad2deg(np.linalg.norm(so3_log(oracle_heading @ R.T)))))
    return dict(status='candidate', time_s=now, available_by_30=now <= 30.,
                signed_course_error_deg=float(np.rad2deg(np.arctan2(
                    np.sin(course-heading), np.cos(course-heading)))), variants=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--seeds', required=True, nargs='+', type=int)
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    result = dict(candidate_id='scheme_startup_components', production_changed=False,
                  protocol='Frozen first sensor-selected course; oracle substitutions only after selection; '
                           'presumed initial stop and forward travel; nonadditive counterfactuals', rows=[])
    raw = load_config('configs/example_sim_white.yaml')
    for seed in args.seeds:
        truth, imu, gnss, _, _ = _build_inputs(raw, seed_override=seed)
        result['rows'].append(dict(seed=seed, **components(truth, imu, gnss)))
        args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, flush=True)


if __name__ == '__main__':
    main()
