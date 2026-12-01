"""Causal startup attitude feasibility, assuming an externally assured initial stop.

This diagnostic does not initialize the online filter. Gravity samples are
transported into the candidate epoch before averaging, avoiding attitude-average
lag. Heading uses the existing first-course protocol and assumes forward motion.
Neither stop assurance nor initial covariance is inferred by this experiment.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, load_config
from ccgins.geometry import euler_to_rot, so3_exp, so3_log
from scripts.audit_coarse_alignment import angle_deg, gravity_direction
from scripts.audit_first_course import first_course


def transported_up(imu, now, stop_end=4.9):
    """Return body up at a sampled epoch using only completed causal IMU steps.

    Gyro samples describe [t[k],t[k+1]); accel samples refer to its old body
    attitude. Prefix accelerations are presumed gravity-only. The frozen 4.9 s
    cutoff avoids the simulator's acceleration-onset interval at 4.99 s.
    Default no-Earth local frame only; gyro bias remains unestimated.
    """
    t = np.asarray(imu.t)
    if (t.ndim != 1 or len(t) < 2 or not np.isfinite(t).all()
            or np.any(np.diff(t) <= 0)
            or not np.isfinite([now, stop_end, imu.dt]).all() or imu.dt <= 0
            or not t[0] < stop_end <= now <= t[-1]
            or not np.allclose(np.diff(t), imu.dt, rtol=1e-9, atol=1e-12)):
        raise ValueError('finite uniform IMU grid and causal stop/epoch required')
    end = int(np.argmin(abs(t - now)))
    if not np.isclose(t[end], now, rtol=0, atol=1e-9):
        raise ValueError('candidate epoch must be on the IMU grid')
    gyro, accel = np.asarray(imu.gyro), np.asarray(imu.accel)
    if gyro.shape != (len(t), 3) or accel.shape != (len(t), 3):
        raise ValueError('expected Nx3 IMU samples')
    prefix = np.flatnonzero(t[:end] < stop_end)
    if (not len(prefix) or not np.isfinite(gyro[:end]).all()
            or not np.isfinite(accel[prefix]).all()):
        raise ValueError('nonempty finite causal IMU samples required')
    # C maps current body vectors to the initial body frame. C_end.T C_k
    # transports each gravity sample into the body frame at the output epoch.
    C = np.eye(3)
    total = np.zeros(3)
    for k in range(end):
        if t[k] < stop_end:
            total += C @ accel[k]
        C = C @ so3_exp(gyro[k] * imu.dt)
    return gravity_direction((C.T @ total)[None, :])


def attitude_from_up_course(up, course):
    """Compose body-to-ENU attitude under forward travel and positive body up."""
    up = gravity_direction(np.asarray(up)[None, :])
    if not np.isfinite(course) or up[2] <= 0:
        raise ValueError('finite course and upright vehicle required')
    pitch = -np.arcsin(np.clip(up[0], -1., 1.))
    roll = np.arctan2(up[1], up[2])
    return euler_to_rot(roll, pitch, course)


def evaluate(truth, imu, gnss):
    selected = first_course(imu, gnss)
    if selected is None:
        return dict(status='unavailable', time_s=None)
    index, course, rotation = selected
    now = float(gnss.t[index])
    up = transported_up(imu, now)
    estimate = attitude_from_up_course(up, course)
    # All truth use follows the sensor-only candidate construction above.
    R = truth.R[gnss.idx[index]]
    ideal_imu = type('IdealImu', (), dict(t=truth.t, dt=truth.dt,
                                       gyro=truth.gyro, accel=truth.accel))()
    ideal_up = transported_up(ideal_imu, now)
    prefix = truth.t < 4.9
    stale_up = gravity_direction(imu.accel[prefix])
    true_up = R.T @ np.array([0., 0., 1.])
    return dict(status='candidate', time_s=now, available_by_scoring_start=now <= 30.,
                rotation_deg=float(rotation),
                transported_tilt_error_deg=angle_deg(up, true_up),
                noiseless_transported_tilt_error_deg=angle_deg(ideal_up, true_up),
                untransported_tilt_error_deg=angle_deg(stale_up, true_up),
                attitude_error_deg=float(np.degrees(np.linalg.norm(so3_log(estimate @ R.T)))),
                assumed_stop_max_speed_mps=float(np.linalg.norm(truth.v[prefix], axis=1).max()),
                R_body_to_enu=estimate.tolist())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--seeds', required=True, nargs='+', type=int)
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    result = dict(candidate_id='scheme_transported_startup', production_changed=False,
                  protocol='Fixed presumed stop [0,4.9); measured gyro transport; first course; '
                           'forward travel assumed; no bias estimate, covariance or online accuracy claim',
                  rows=[])
    for seed in args.seeds:
        truth, imu, gnss, _, _ = _build_inputs(raw, seed_override=seed)
        result['rows'].append(dict(seed=seed, **evaluate(truth, imu, gnss)))
        args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(json.dumps(result['rows'][-1]), flush=True)


if __name__ == '__main__':
    main()
