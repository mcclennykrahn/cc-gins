"""Separate-sensor ablation: pre-gap calibration versus ongoing speed aiding.

Frozen schedule, not a deployable outage detector. All wheel arms share the
same noisy/slipping sensor and estimate its unknown scale. No truth updates.
"""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.timing import at_or_after
from ccgins.wheel import WheelSpec, simulate_wheel
from ccgins.zupt import OdometryData
from scripts.audit_maneuver import corrected_force_error
from scripts.audit_scheme import budget, consistency_budget, time_bins


def scheduled_sensor(wheel, arm, boundary=120.):
    """Partition the final-gap boundary without holding or regenerating samples."""
    after = at_or_after(wheel.t, boundary)
    masks = {'before_gap': ~after, 'during_gap': after,
             'continuous': np.ones(len(wheel.t), dtype=bool)}
    if arm not in masks:
        raise ValueError('unknown wheel schedule')
    return OdometryData(wheel.t.copy(), wheel.speed.copy(), wheel.sigma.copy(),
                        wheel.C_vb.copy(), wheel.lever_b.copy(),
                        wheel.valid & masks[arm])


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    if gs.outages != [(60., 30.), (120., 60.)] or truth.t[-1] != 180.:
        raise ValueError('requires frozen 180s example outage scenario')
    wheel = simulate_wheel(truth, WheelSpec(), seed)
    rows = []
    for arm in ['base', 'before_gap', 'during_gap', 'continuous']:
        cfg = _filter_config(raw)
        sensor = None if arm == 'base' else scheduled_sensor(wheel, arm)
        if sensor is not None:
            cfg = replace(cfg, wheel_scale_state=True)
        log = run(truth, imu, gnss, spec, gs, cfg, odometry=sensor,
                  log_covariance=True)
        error = log.p_est-log.p_true
        idx = np.searchsorted(truth.t, log.t)
        np.testing.assert_array_equal(truth.t[idx], log.t)
        # Last IMU epoch strictly before any final-gap wheel update (120s).
        i = int(np.flatnonzero(log.t < 120.)[-1]); k = int(idx[i])
        ba_error = log.extra['bias_est'][i, 3:] - imu.accel_bias[k]
        Rhat = log.extra['rotation_est'][i]
        entry = dict(t=float(log.t[i]), accel_bias_error_body=ba_error.tolist(),
            forward_velocity_error=float((Rhat.T @ log.v_est[i])[0]-truth.v_body[k, 0]),
            corrected_force_error_true_body=corrected_force_error(
                truth.R[k], Rhat, truth.accel[k], ba_error).tolist())
        rows.append(dict(seed=seed, arm=arm, entry=entry,
            segments=budget(log.t, error, gs.outages, 30., scenario_end=180.),
            consistency=consistency_budget(log.t, error, log.P_pos, gs.outages,
                                           30., scenario_end=180.),
            bins=time_bins(log.t, error, 30., 180.), motion=log.extra['motion']))
        np.savez_compressed(out/f'{seed}_{arm}.npz', t=log.t, error=error,
                            covariance=log.P_pos)
        print(seed, arm, rows[-1]['segments']['outage_120_180']['rmse_h'], flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 1000011, 1000012])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    wheel_spec = asdict(WheelSpec())
    wheel_spec['lever_arm'] = wheel_spec['lever_arm'].tolist()
    result = dict(config=raw, added_sensor=wheel_spec, production_changed=False,
        promoted=False, schedule_boundary=120.,
        interpretation='Added simulated wheel sensor; frozen diagnostic schedule, not base accuracy',
        rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, args.out))
        (args.out/'memory.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
