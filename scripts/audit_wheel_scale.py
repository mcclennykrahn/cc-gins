"""Bounded added-wheel scale uncertainty experiment; not a calibrated estimator.

The inflated arm treats a persistent scale error as marginal per-epoch variance.
It does not model temporal correlation and cannot establish calibrated coverage.
All arms share IMU/GNSS and wheel RNG draws; only the sensor control changes scale.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.wheel import WheelSpec, simulate_wheel
from ccgins.zupt import OdometryData
from scripts.audit_scheme import budget, consistency_budget, time_bins


def marginal_scale_uncertainty(wheel, scale_sigma=0.01):
    if not np.isfinite(scale_sigma) or scale_sigma < 0:
        raise ValueError('finite nonnegative scale uncertainty required')
    return OdometryData(wheel.t.copy(), wheel.speed.copy(),
                        np.hypot(wheel.sigma, scale_sigma * np.abs(wheel.speed)),
                        wheel.C_vb.copy(), wheel.lever_b.copy(), wheel.valid.copy())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999001, 999002])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, production_changed=False, promoted=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        wheel = simulate_wheel(truth, WheelSpec(), seed)
        calibrated = simulate_wheel(truth, WheelSpec(scale_sigma=0., scale_rw=0.), seed)
        traces = {}
        for arm, sensor in [('uncalibrated', wheel),
                            ('marginal_variance', marginal_scale_uncertainty(wheel)),
                            ('calibrated_sensor_control', calibrated),
                            ('scale_state', wheel)]:
            cfg = _filter_config(raw)
            if arm == 'scale_state':
                cfg = replace(cfg, wheel_scale_state=True)
            log = run(truth, imu, gnss, spec, gs, cfg, odometry=sensor)
            error = log.p_est-log.p_true
            traces[arm] = np.column_stack([log.t, error])
            traces[arm+'_P'] = log.P_pos
            traces[arm+'_sensor'] = np.column_stack([sensor.t, sensor.speed, sensor.sigma])
            result['rows'].append(dict(seed=seed, arm=arm,
                uncalibrated_source_true_scale_start=float(wheel.true_scale[0]),
                segments=budget(log.t,error,gs.outages,30.,scenario_end=180.),
                consistency=consistency_budget(log.t,error,log.P_pos,gs.outages,30.,scenario_end=180.),
                bins=time_bins(log.t,error,30.,180.), motion=log.extra['motion']))
            np.savez_compressed(args.out/f'traces_{seed}.npz', **traces)
            (args.out/'scale.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
            print(seed, arm, result['rows'][-1]['segments']['outage_120_180']['rmse_h'], flush=True)


if __name__ == '__main__':
    main()
