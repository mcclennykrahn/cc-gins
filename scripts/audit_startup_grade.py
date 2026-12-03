"""Sensor-startup grade correction screen; truth used only after navigation.

Run on the same configuration and seeds before and after a change. Refusals
remain in service denominators; no conditional accuracy promotion is inferred.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, consistency_budget


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', required=True)
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    cfg = _filter_config(raw)
    cfg.startup = 'sensor'
    result = dict(config=raw, startup='sensor', rows=[], accuracy_promoted=False)
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        log = run(truth, imu, gnss, spec, gs, cfg)
        row = dict(seed=seed, startup=log.extra['startup'],
                   available_before_scoring=bool(len(log.t) and
                       log.extra['startup']['t'] < raw['metrics']['t_start']))
        if len(log.t):
            e = log.p_est - log.p_true
            row['segments'] = budget(log.t, e, gs.outages,
                raw['metrics']['t_start'], scenario_end=truth.t[-1])
            row['consistency'] = consistency_budget(log.t, e, log.P_pos,
                gs.outages, raw['metrics']['t_start'], scenario_end=truth.t[-1])
            np.savez_compressed(args.out / f'trace_{seed}.npz',
                t=log.t, error=e, P_pos=log.P_pos)
        result['rows'].append(row)
        result['available_before_scoring'] = sum(r['available_before_scoring']
                                                for r in result['rows'])
        result['attempted'] = len(result['rows'])
        (args.out / 'summary.json').write_text(json.dumps(result, indent=2,
                                                        allow_nan=False) + '\n')
        print(seed, row['startup']['status'], row['startup']['t'], flush=True)


if __name__ == '__main__':
    main()
