"""Paired sensor-startup leveling audit; truth is used only for evaluation."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, consistency_budget, time_bins


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    cfg.startup = 'sensor'
    log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
    row = dict(seed=seed, startup=log.extra['startup'],
               available_before_scoring=False)
    if len(log.t):
        row['available_before_scoring'] = bool(log.extra['startup']['t'] < raw['metrics']['t_start'])
        error = log.p_est-log.p_true
        row.update(segments=budget(log.t, error, gs.outages, raw['metrics']['t_start'],
                                   scenario_end=truth.t[-1]),
                   consistency=consistency_budget(log.t, error, log.P_pos, gs.outages,
                       raw['metrics']['t_start'], scenario_end=truth.t[-1]),
                   bins=time_bins(log.t, error, raw['metrics']['t_start'], truth.t[-1]))
        np.savez_compressed(out/f'sensor_{seed}.npz', t=log.t, error=error, covariance=log.P_pos)
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 999501, 999502])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, startup_mode='sensor', rows=[])
    for seed in args.seeds:
        row = experiment(raw, seed, args.out)
        result['rows'].append(row)
        (args.out/'startup.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, row['startup']['status'], row['startup'].get('t'), flush=True)


if __name__ == '__main__':
    main()
