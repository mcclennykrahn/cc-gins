"""Unpromoted causal multi-window leveling experiment; no production defaults change."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

import ccgins.startup as startup
from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, consistency_budget, time_bins

WINDOWS = (8., 10., 15., 20.)


def multiscale_window(original, t, gyro, dt, gnss, cfg, sig):
    """Earliest accepted end, shortest span on ties, using the supplied prefix only."""
    choices = [original(t, gyro, dt, gnss, replace(cfg, steady_window_s=w), sig)
               for w in WINDOWS]
    choices = [x for x in choices if x is not None]
    return min(choices, key=lambda x: (x[1], x[1]-x[0])) if choices else None


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    cfg.startup = 'sensor'
    original = startup._steady_window
    logs, result = {}, dict(seed=seed)
    for arm in ('fixed', 'multiscale'):
        def candidate(*args):
            return multiscale_window(original, *args)
        with patch.object(startup, '_steady_window', original if arm == 'fixed' else candidate):
            log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        logs[arm] = log
        row = dict(startup=log.extra['startup'],
                   before_scoring=bool(len(log.t) and log.extra['startup']['t'] < 30.))
        if len(log.t):
            e = log.p_est-log.p_true
            row.update(segments=budget(log.t, e, gs.outages, 30., scenario_end=truth.t[-1]),
                       consistency=consistency_budget(log.t, e, log.P_pos, gs.outages, 30.,
                                                      scenario_end=truth.t[-1]),
                       bins=time_bins(log.t, e, 30., truth.t[-1]))
            np.savez_compressed(out/f'{arm}_{seed}.npz', t=log.t, error=e, covariance=log.P_pos)
        result[arm] = row
    # Compare only common epochs; late/missing output never receives zero error.
    a, b = logs['fixed'], logs['multiscale']
    common, ia, ib = np.intersect1d(a.t, b.t, return_indices=True)
    if len(common) and common[-1] >= 30.:
        result['paired_common'] = {
            arm: budget(common, log.p_est[idx]-log.p_true[idx], gs.outages, 30.,
                        scenario_end=truth.t[-1])
            for arm, log, idx in [('fixed', a, ia), ('multiscale', b, ib)]}
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999601, 999602, 169003, 169004])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, windows_s=WINDOWS, promoted=False, rows=[])
    for seed in args.seeds:
        row = experiment(raw, seed, args.out)
        result['rows'].append(row)
        (args.out/'startup.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, [(a, row[a]['startup']['status'], row[a]['startup']['t'])
                     for a in ('fixed', 'multiscale')], flush=True)


if __name__ == '__main__':
    main()
