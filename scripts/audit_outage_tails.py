"""Frozen independent-run outage targets and uncertainty, never a tuning sweep.

Exact binomial intervals describe success probabilities under this synthetic
scenario distribution. They do not certify rare tails or sensor-only alignment.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.timing import at_or_after, in_window
from scripts.audit_calibration import position_consistency
from scripts.audit_checkpoint_consistency import aggregate
from scripts.audit_scheme import budget, pure_ins_budget


TARGETS = {'available': 1., 'outage_60_90': 5., 'outage_120_180': 15.}
CHECKPOINTS = (30., 59.9, 89.9, 119.9, 179.9)
SEEDS = tuple(range(124101, 124133))


def success_interval(successes, n):
    """Exact two-sided 95% Clopper-Pearson interval, including zero/all cases."""
    if not isinstance(n, int) or not isinstance(successes, int) or not 0 <= successes <= n or n < 1:
        raise ValueError('require integer 0 <= successes <= n and n >= 1')
    return [float(beta.ppf(.025, successes, n-successes+1)) if successes else 0.,
            float(beta.ppf(.975, successes+1, n-successes)) if successes < n else 1.]


def summarize_runs(rows):
    if not rows or len({r['seed'] for r in rows}) != len(rows):
        raise ValueError('require nonempty distinct scenario seeds')
    n = len(rows)
    result = {'n_independent_runs': n, 'targets': {}, 'checkpoints': {}}
    for name, target in TARGETS.items():
        values = np.array([r['segments'][name]['rmse_h'] for r in rows])
        if not np.isfinite(values).all():
            raise ValueError('nonfinite horizontal RMSE')
        successes = int(np.sum(values <= target))
        result['targets'][name] = dict(target_rmse_h_m=target, successes=successes,
            success_probability_95_interval=success_interval(successes, n),
            rmse_h_m=dict(min=float(values.min()), median=float(np.median(values)),
                          max=float(values.max())),
            # Empirical quantiles are descriptive order statistics, not bounds.
            empirical_p90_rmse_h_m=float(np.quantile(values, .9)))
    result['long_outage_majority_sse_count'] = sum(
        r['segments']['outage_120_180']['horizontal_sse_fraction'] > .5 for r in rows)
    for t in CHECKPOINTS:
        samples = [next(c for c in r['checkpoints'] if c['t'] == t) for r in rows]
        summary = aggregate(samples)
        for axis in ('horizontal', 'vertical'):
            count = int(round(summary[f'{axis}_95pct_coverage'] * n))
            summary[f'{axis}_coverage_count'] = count
            summary[f'{axis}_coverage_probability_95_interval'] = success_interval(count, n)
        result['checkpoints'][str(t)] = summary
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(candidate_id='scheme_independent_outage_tails', config=raw,
        scenario_seeds=list(SEEDS), init_seed_rule='seed+1000000', targets=TARGETS,
        production_changed=False, rows=[],
        scope='Per-run independent synthetic draws; truth-relative initialization. Thresholds frozen before execution. Reused checkpoints are dependent. No rare-tail or deployment certification.')
    for seed in SEEDS:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        cfg = replace(_filter_config(raw), init_seed=seed+1000000)
        log = run(truth, imu, gnss, spec, gs, cfg)
        row = dict(seed=seed, init_seed=cfg.init_seed,
            **position_consistency(log, gs.outages, raw['metrics']['t_start'],
                                   scenario_end=truth.t[-1]))
        ant = truth.p[gnss.idx] + np.einsum('nij,j->ni', truth.R[gnss.idx], gs.lever_arm)
        valid = gnss.valid & at_or_after(gnss.t, raw['metrics']['t_start'])
        row['gnss_only'] = budget(gnss.t[valid], (gnss.pos-ant)[valid], [],
                                  raw['metrics']['t_start'])['overall']
        row['pure_ins'] = pure_ins_budget(truth, imu, gs.outages, earth=cfg.earth_model())
        error = log.p_est-log.p_true
        row['bins'] = []
        for start in np.arange(raw['metrics']['t_start'], truth.t[-1], 10.):
            mask = in_window(log.t, start, min(start+10., truth.t[-1]))
            row['bins'].append(dict(start=float(start),
                **budget(log.t[mask], error[mask], [], start)['overall']))
        np.savez_compressed(args.out/f'trace_{seed}.npz', t=log.t, error=error,
                            position_covariance=log.P_pos)
        result['rows'].append(row)
        result['summary'] = summarize_runs(result['rows'])
        (args.out/'tails.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, {k: row['segments'][k]['rmse_h'] for k in TARGETS}, flush=True)


if __name__ == '__main__':
    main()
