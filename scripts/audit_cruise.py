"""Offline straight-road speed controls; never an online-filter accuracy fix.

Both controls accelerate at 1.5 m/s² from rest, then cruise at 10 or 20 m/s.
Changing speed also changes vibration and pre-outage GNSS learning;
this paired scenario contrast does not identify any single causal mechanism.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.sim import G_NAV, Truth, simulate_gnss, simulate_imu
from scripts.audit_scheme import budget, gnss_reference_budget, pure_ins_budget, time_bins


def cruise_truth(t, speed):
    """Flat ENU/FLU truth, constant attitude; inverse discrete mechanization."""
    t = np.asarray(t, dtype=float)
    if (t.ndim != 1 or len(t) < 2 or not np.isfinite(t).all()
            or t[0] != 0 or not np.isfinite(speed) or speed <= 0):
        raise ValueError('finite zero-start regular grid and positive speed required')
    dt = float(t[1] - t[0])
    if dt <= 0 or not np.allclose(np.diff(t), dt, rtol=1e-10, atol=1e-12):
        raise ValueError('regular increasing grid required')
    n = len(t)
    R = np.repeat(np.eye(3)[None], n, axis=0)
    v = np.zeros((n, 3))
    v[:, 0] = np.minimum(1.5 * t, speed)
    a = np.diff(v, axis=0) / dt
    p = np.zeros_like(v)
    p[1:] = np.cumsum(v[:-1] * dt + 0.5 * a * dt**2, axis=0)
    accel = np.empty_like(v)
    accel[:-1] = a - G_NAV
    accel[-1] = accel[-2]
    return Truth(t.copy(), R, v, p, v.copy(), np.zeros_like(v), accel, dt)


def flat_earth(cfg):
    earth = cfg.earth_model()
    if earth is None:
        return dict(w_ie=None, g=G_NAV.copy())
    if earth['w_ie'] is not None or not np.array_equal(earth['g'], G_NAV):
        raise ValueError('cruise control requires default flat Earth')
    return earth


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=[900, 174001, 174002])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    cfg = _filter_config(raw)
    # This control's inverse mechanization is explicitly flat/nonrotating.
    earth = flat_earth(cfg)
    result = dict(config=raw, online_filter_changed=False, rows=[],
                  protocol='straight flat road, 1.5 m/s2 ramp, 10/20 m/s; paired random seeds; no tuning')
    for seed in args.seeds:
        original, _, _, spec, gs = _build_inputs(raw, seed_override=seed)
        for speed in (10., 20.):
            truth = cruise_truth(original.t, speed)
            imu = simulate_imu(truth, spec, seed=seed)
            gnss = simulate_gnss(truth, gs, seed=seed)
            log = run(truth, imu, gnss, spec, gs, cfg)
            error = log.p_est - log.p_true
            row = dict(seed=seed, speed=speed,
                       segments=budget(log.t, error, gs.outages, 30., scenario_end=truth.t[-1]),
                       bins=time_bins(log.t, error, 30., truth.t[-1]),
                       gnss_only=gnss_reference_budget(truth, gnss, gs, 30.),
                       pure_ins=pure_ins_budget(truth, imu, gs.outages, earth=earth))
            result['rows'].append(row)
            np.savez_compressed(args.out / f'trace_{seed}_{speed:g}.npz',
                                t=log.t, error=error, covariance=log.P_pos)
            (args.out / 'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
            print(seed, speed, row['segments']['overall']['rmse_h'], flush=True)


if __name__ == '__main__':
    main()
