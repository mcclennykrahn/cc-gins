"""Paired wheel_stop vs wheel_stop + simulated dual-antenna heading (separate configuration)."""
from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np

CONFIGS = {'wheel_stop': 'configs/example_sim_wheel_stop.yaml',
           'wheel_stop_heading': 'configs/example_sim_wheel_stop_heading.yaml'}
KEYS = ('rmse_h', 'end_err_outage_30s', 'end_err_outage_60s', 'anees_pos', 'coverage95_h')


def job(a):
    from ccgins.cli import _build_inputs, _extend_metrics, _filter_config, _heading_input, _wheel_input, load_config
    from ccgins.pipeline import run
    name, seed = a
    raw = load_config(CONFIGS[name])
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    log = run(truth, imu, gnss, spec, gs, _filter_config(raw), odometry=_wheel_input(raw, truth, seed),
              heading=_heading_input(raw, truth, gnss, seed))
    m = _extend_metrics(log, gs.outages, float(raw.get('metrics', {}).get('t_start', 30.0)))
    return dict(variant=name, seed=seed, **{k: float(m[k]) for k in KEYS},
                heading_accepted=log.extra.get('motion', {}).get('heading_accepted') if isinstance(log.extra.get('motion'), dict) else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seeds', type=int, nargs='+', required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(job, [(n, s) for s in a.seeds for n in CONFIGS]))
    summary = {}
    for k in KEYS:
        base = np.array([r[k] for r in rows if r['variant'] == 'wheel_stop'])
        head = np.array([r[k] for r in rows if r['variant'] == 'wheel_stop_heading'])
        summary[k] = dict(wheel_stop_mean=float(base.mean()), heading_mean=float(head.mean()),
                          wheel_stop_median=float(np.median(base)), heading_median=float(np.median(head)),
                          heading_lower=int(np.sum(head < base)), n=int(len(base)))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(seeds=a.seeds, rows=rows, summary=summary), indent=1) + '\n')
    for k, v in summary.items():
        print(f"{k:20s} mean {v['wheel_stop_mean']:.3f} -> {v['heading_mean']:.3f}  median {v['wheel_stop_median']:.3f} -> "
              f"{v['heading_median']:.3f}  heading lower in {v['heading_lower']}/{v['n']}")


if __name__ == '__main__':
    main()
