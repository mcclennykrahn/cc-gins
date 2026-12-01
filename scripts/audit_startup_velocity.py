"""Decompose causal startup velocity lag and evaluate inertial/lever transport.

Experimental local ENU/no-Earth diagnostic. Uses the existing assured-stop,
forward-course attitude and unchanged uncalibrated P0; never promoted by this
script. No truth enters the candidate velocity. Oracle controls are labelled.
"""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import NoiseParams
from ccgins.geometry import so3_exp
from ccgins.stream import StreamingNavigator
from ccgins.timing import at_or_after
from scripts.audit_causal_navigation import sensor_start, replay, score


def transported_velocity(imu, gnss, now, R_now, lever, *, window=5., acceleration=True):
    """Fit initial velocity after removing integrated acceleration and lever.

    For interval-old samples, p_i=p_first+v_first*tau_i+dp_i and
    v_now=v_first+dv_now. Transport R backward from the frozen current attitude;
    subtract R_i*lever at each fix, rather than subtracting a noisy derivative
    of the lever. Biases remain zero and are an explicit limitation.
    """
    t = np.asarray(imu.t)
    R_now, lever = np.asarray(R_now), np.asarray(lever)
    if (t.ndim != 1 or len(t) < 2 or not np.isfinite(t).all()
            or not np.isfinite([now, window, imu.dt]).all() or window <= 0 or imu.dt <= 0
            or not np.allclose(np.diff(t), imu.dt, rtol=1e-9, atol=1e-12)
            or R_now.shape != (3, 3) or lever.shape != (3,)
            or not np.isfinite(R_now).all() or not np.isfinite(lever).all()
            or not np.allclose(R_now.T @ R_now, np.eye(3), atol=1e-9)
            or not np.isclose(np.linalg.det(R_now), 1.)):
        raise ValueError('finite uniform IMU grid, proper rotation and body lever required')
    end = int(np.searchsorted(t, now))
    if end >= len(t) or not np.isclose(t[end], now, atol=1e-9, rtol=0):
        raise ValueError('startup epoch must lie on the IMU grid')
    gt, pos, valid = map(np.asarray, (gnss.t, gnss.pos, gnss.valid))
    if (gt.ndim != 1 or pos.shape != (len(gt), 3) or valid.shape != gt.shape
            or not np.isfinite(gt).all() or np.any(np.diff(gt) <= 0)):
        raise ValueError('aligned, strictly increasing GNSS fixes required')
    selected = np.flatnonzero(valid.astype(bool) & at_or_after(gt, now-window) & (gt <= now))
    if len(selected) < 4 or not np.isclose(gt[selected[-1]], now, atol=1e-9, rtol=0):
        raise ValueError('four causal fixes including the startup epoch required')
    times = gt[selected]
    indices = np.searchsorted(t, times)
    if (np.any(indices > end) or np.any(indices >= len(t))
            or not np.allclose(t[indices], times, atol=1e-9, rtol=0)
            or not np.isfinite(pos[selected]).all()):
        raise ValueError('finite GNSS positions on the IMU grid required')
    first = int(indices[0])
    gyro, accel = np.asarray(imu.gyro), np.asarray(imu.accel)
    if (gyro.shape != (len(t), 3) or accel.shape != (len(t), 3)
            or not np.isfinite(gyro[first:end]).all()
            or (acceleration and not np.isfinite(accel[first:end]).all())):
        raise ValueError('finite completed causal IMU samples required')
    rotations = np.empty((end-first+1, 3, 3))
    rotations[-1] = R_now
    for k in range(end-1, first-1, -1):
        rotations[k-first] = rotations[k-first+1] @ so3_exp(-gyro[k]*imu.dt)
    dv, dp = np.zeros((end-first+1, 3)), np.zeros((end-first+1, 3))
    if acceleration:
        for k in range(end-first):
            a = rotations[k] @ accel[first+k] + np.array([0., 0., -9.81])
            dp[k+1] = dp[k] + dv[k]*imu.dt + .5*a*imu.dt**2
            dv[k+1] = dv[k] + a*imu.dt
    local = indices-first
    corrected = pos[selected] - np.einsum('nij,j->ni', rotations[local], lever) - dp[local]
    tc = times-times.mean()
    v_first = tc @ (corrected-corrected.mean(axis=0)) / (tc @ tc)
    return v_first + dv[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--seeds', nargs='+', type=int, default=[900, 162001, 162002])
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('duplicate seeds')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    cfg = _filter_config(raw)
    result = dict(candidate_id='scheme_startup_velocity', production_changed=False,
                  promoted=False, assumptions=__doc__, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        initial = sensor_start(imu, gnss, gs.lever_arm)
        row = dict(seed=seed, status='unavailable')
        if initial is not None and initial['time'] < raw['metrics']['t_start']:
            now = initial['time']
            k = int(gnss.idx[initial['index']])
            corrected = transported_velocity(imu, gnss, now, initial['R'], gs.lever_arm)
            geometry = transported_velocity(imu, gnss, now, initial['R'], gs.lever_arm,
                                            acceleration=False)
            # Freeze candidate before any oracle data is constructed.
            ideal_imu = SimpleNamespace(t=truth.t, dt=truth.dt, gyro=truth.gyro, accel=truth.accel)
            antenna = truth.p[gnss.idx] + np.einsum('nij,j->ni', truth.R[gnss.idx], gs.lever_arm)
            ideal_gnss = SimpleNamespace(t=gnss.t, pos=antenna, valid=gnss.valid)
            oracle = transported_velocity(ideal_imu, ideal_gnss, now, truth.R[k], gs.lever_arm)
            row.update(status='diagnostic', startup_time_s=now,
                       velocity_error_enu_mps={
                           'trailing_antenna': (initial['v']-truth.v[k]).tolist(),
                           'lever_only': (geometry-truth.v[k]).tolist(),
                           'inertial_and_lever': (corrected-truth.v[k]).tolist(),
                           'oracle_transport': (oracle-truth.v[k]).tolist()})
            for name, velocity in [('trailing', initial['v']), ('transported', corrected)]:
                nav = StreamingNavigator(initial['R'], velocity, initial['p'], initial['P0'],
                    NoiseParams.from_spec(spec, dt=imu.dt), kind=cfg.filter,
                    lever_arm=gs.lever_arm, motion_cfg=cfg, imu_spec=spec, dt=imu.dt,
                    gate=cfg.gnss_gate, max_consecutive_rejects=cfg.max_consecutive_rejects,
                    earth=cfg.earth_model())
                ii, ss = replay(nav, imu, gnss, k)
                row[name], error = score(ii, ss, truth, gs.outages, raw['metrics']['t_start'])
                np.savez_compressed(args.out/f'{name}_{seed}.npz', t=truth.t[ii], error=error)
        result['rows'].append(row)
        (args.out/'velocity.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, row['status'], flush=True)


if __name__ == '__main__':
    main()
