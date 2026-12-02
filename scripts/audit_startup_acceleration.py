"""Unpromoted quadratic course model; preserves native startup acceptance thresholds.

Velocity is evaluated at the mean fix epoch, so existing gyro/acceleration
transport remains applicable. White-noise velocity uncertainty uses the actual
fit design; correlated multipath and shared-fix correlations remain limitations.
"""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

import ccgins.startup as startup
from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, consistency_budget


def quadratic_course_fit(tc, ps, sig_h):
    A = np.column_stack([np.ones_like(tc), tc, .5 * tc**2])
    coef = np.linalg.lstsq(A, ps, rcond=None)[0]
    sv = sig_h * np.sqrt(np.linalg.inv(A.T @ A)[1, 1])
    return coef[1], ps - A @ coef, sv


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    cfg.startup = 'sensor'
    original = startup._course_fit
    row = dict(seed=seed)
    for arm, fit in [('linear', original), ('quadratic', quadratic_course_fit)]:
        attempts = []
        fits = []
        prefix = startup._startup_prefix
        def measured_fit(tc, ps, sig_h):
            vel, residual, sv = fit(tc, ps, sig_h)
            fits.append(dict(speed_mps=float(np.linalg.norm(vel[:2])),
                             rms_h_m=float(np.sqrt(np.mean(residual[:, :2]**2))),
                             velocity_sigma_mps=float(sv)))
            return vel, residual, sv
        def observed(*args, **kwargs):
            fits.clear()
            result = prefix(*args, **kwargs)
            attempts.append(dict(t=float(args[0].t[-1]), status=result.status,
                                 reason=result.reason, info=result.info, fits=list(fits)))
            return result
        with patch.object(startup, '_course_fit', measured_fit), patch.object(startup, '_startup_prefix', observed):
            log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        r = dict(startup=log.extra['startup'], attempts=attempts,
                 before_scoring=bool(len(log.t) and log.t[0] < 30.))
        if len(log.t):
            e = log.p_est-log.p_true
            r['segments'] = budget(log.t, e, gs.outages, 30., scenario_end=truth.t[-1])
            r['consistency'] = consistency_budget(log.t, e, log.P_pos, gs.outages, 30., scenario_end=truth.t[-1])
            np.savez_compressed(out/f'{arm}_{seed}.npz', t=log.t, error=e, covariance=log.P_pos)
        row[arm] = r
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999701, 999702, 169003, 169004])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, promoted=False, rows=[])
    for seed in args.seeds:
        row = experiment(raw, seed, args.out)
        result['rows'].append(row)
        (args.out/'startup.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, [(a, row[a]['startup']['status'], row[a]['startup']['t'])
                     for a in ('linear', 'quadratic')], flush=True)


if __name__ == '__main__':
    main()
