"""Paired scale/slip sensor controls for the optional wheel-aided estimator.

This is a changed-sensor diagnostic, not an implementable slip correction or a
base IMU/GNSS improvement. All controls retain identical random draws and use
the same existing scale-state estimator, including its prior in zero-scale arms.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.wheel import WheelSpec, simulate_wheel
from scripts.audit_scheme import budget, consistency_budget, heading_budget, time_bins


def sensor_controls(truth, seed):
    spec = WheelSpec()
    return {name: simulate_wheel(truth, candidate, seed) for name, candidate in (
        ('nominal', spec),
        ('no_slip', replace(spec, slip_per_mps2=0.)),
        ('no_scale', replace(spec, scale_sigma=0., scale_rw=0.)),
        ('no_scale_no_slip', replace(spec, scale_sigma=0., scale_rw=0., slip_per_mps2=0.)),
    )}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999101, 999102])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('independent seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, scope=__doc__, promoted=False, production_changed=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        traces = {}
        cfg = replace(_filter_config(raw), wheel_scale_state=True)
        for arm, sensor in sensor_controls(truth, seed).items():
            log = run(truth, imu, gnss, spec, gs, cfg, odometry=sensor)
            error = log.p_est - log.p_true
            idx = np.searchsorted(truth.t, log.t)
            if not np.array_equal(truth.t[idx], log.t):
                raise ValueError('exact truth epoch alignment required')
            result['rows'].append(dict(seed=seed, arm=arm,
                segments=budget(log.t, error, gs.outages, 30., scenario_end=180.),
                consistency=consistency_budget(log.t, error, log.P_pos, gs.outages, 30., scenario_end=180.),
                heading=heading_budget(log.t, error, truth.R[idx], gs.outages, 30., scenario_end=180.),
                bins=time_bins(log.t, error, 30., 180.), motion=log.extra['motion']))
            traces[arm] = np.column_stack([log.t, error])
            traces[arm+'_P'] = log.P_pos
            traces[arm+'_sensor'] = np.column_stack([sensor.t, sensor.speed, sensor.sigma])
            np.savez_compressed(args.out/f'traces_{seed}.npz', **traces)
            (args.out/'slip.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
            print(seed, arm, result['rows'][-1]['segments']['outage_120_180']['rmse_h'], flush=True)


if __name__ == '__main__':
    main()
