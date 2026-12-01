"""Time to the first sensor-only course candidate on the simulated drive."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, load_config
from scripts.audit_causal_course import (
    TURN_LIMIT_DEG, causal_course, measured_rotation, wrap_angle,
)


def first_course(imu, gnss):
    """Return the first eligible fix index, course and integrated rotation."""
    for index in np.flatnonzero(gnss.valid):
        now = gnss.t[index]
        candidate = causal_course(gnss.t, gnss.pos, gnss.valid, now)
        if candidate['status'] != 'candidate':
            continue
        rotation = measured_rotation(imu, candidate['first_fix_s'], now)
        if rotation <= TURN_LIMIT_DEG:
            return index, candidate['course_rad'], rotation
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--seeds', required=True, nargs='+', type=int)
    args = parser.parse_args()
    raw = load_config('configs/example_sim_white.yaml')
    rows = []
    for seed in args.seeds:
        truth, imu, gnss, _, _ = _build_inputs(raw, seed_override=seed)
        first = first_course(imu, gnss)
        row = dict(seed=seed, first_fix_s=None, course_rad=None,
                   rotation_deg=None, yaw_error_deg=None)
        if first is not None:
            index, course, rotation = first
            R = truth.R[gnss.idx[index]]
            yaw = np.arctan2(R[1, 0], R[0, 0])
            row.update(first_fix_s=float(gnss.t[index]), course_rad=course,
                       rotation_deg=rotation,
                       yaw_error_deg=float(np.degrees(wrap_angle(course - yaw))))
        rows.append(row)
    args.out.write_text(json.dumps(rows, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
