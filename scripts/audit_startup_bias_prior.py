"""Paired sensor-only startup screen with explicit poorer turn-on bias specs."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.startup import sensor_startup
from scripts.audit_scheme import budget, consistency_budget


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', required=True)
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('distinct seeds required')
    raw = load_config('configs/example_sim.yaml')
    raw['imu'].update(gyro_bias_sigma=400., accel_bias_sigma=50.)
    cfg = _filter_config(raw)
    cfg.startup = 'sensor'
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(config=raw, startup='sensor', accuracy_promoted=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        res = sensor_startup(imu, gnss, gs.lever_arm, spec, gs)
        log = run(truth, imu, gnss, spec, gs, cfg)
        row = dict(seed=seed, startup=log.extra['startup'],
                   available_before_scoring=bool(res.status == 'ok' and res.t < 30.))
        if res.status == 'ok':
            row['bias_sigma_si'] = np.sqrt(np.diag(res.P0)[9:15]).tolist()
            row['initial_bias_error_si'] = np.r_[res.bg-imu.gyro_bias[res.k],
                                                 -imu.accel_bias[res.k]].tolist()
        if len(log.t):
            error = log.p_est-log.p_true
            row['segments'] = budget(log.t, error, gs.outages, 30., scenario_end=truth.t[-1])
            row['consistency'] = consistency_budget(log.t, error, log.P_pos,
                                                   gs.outages, 30., scenario_end=truth.t[-1])
            np.savez_compressed(args.out/f'trace_{seed}.npz', t=log.t, error=error, P_pos=log.P_pos)
        result['rows'].append(row)
        result['available_before_scoring'] = sum(r['available_before_scoring'] for r in result['rows'])
        result['attempted'] = len(result['rows'])
        (args.out/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, res.status, res.t, flush=True)


if __name__ == '__main__':
    main()
