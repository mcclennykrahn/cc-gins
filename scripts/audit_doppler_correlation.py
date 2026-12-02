"""Frozen sensitivity trial: synthetic Doppler with stationary colored error.

No default change. GM receiver error is independent of position and IMU error;
this is an adverse sensor scenario, not a validated real receiver model.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins import pipeline
from ccgins.cli import _build_inputs, _filter_config, load_config
from scripts.audit_doppler import observations, doppler_updates
from scripts.audit_scheme import budget, consistency_budget, time_bins


def receiver_error(t, seed, sigma=.1, tau=30.):
    """Stationary 3-axis GM sampled at all receiver epochs, including outages."""
    t = np.asarray(t, dtype=float)
    if (t.ndim != 1 or not len(t) or not np.isfinite(t).all()
            or np.any(np.diff(t) <= 0) or not np.isfinite(sigma) or sigma < 0
            or not np.isfinite(tau) or tau <= 0):
        raise ValueError('ordered finite epochs, nonnegative sigma, positive tau required')
    rng = np.random.default_rng(seed + 8_000_000)
    z = rng.standard_normal((len(t), 3))
    e = np.empty_like(z)
    e[0] = sigma*z[0]
    for k, dt in enumerate(np.diff(t), 1):
        a = np.exp(-dt/tau)
        e[k] = a*e[k-1] + sigma*np.sqrt(-np.expm1(-2*dt/tau))*z[k]
    return e


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    white = observations(truth, gnss, gs.lever_arm, seed)
    colored = receiver_error(gnss.t, seed)
    rows = []
    # Identical sensors in the two colored arms; only the assumed white R differs.
    for arm, data, sigma in [('native', None, .1), ('white', white, .1),
                             ('colored_naive', white+colored, .1),
                             ('colored_marginal', white+colored, np.sqrt(.02))]:
        used = []
        if data is None:
            log = pipeline.run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        else:
            with doppler_updates(imu, gnss, gs.lever_arm, data, sigma) as used:
                log = pipeline.run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        error = log.p_est-log.p_true
        rows.append(dict(seed=seed, arm=arm, updates=used,
            segments=budget(log.t, error, gs.outages, raw['metrics']['t_start'], scenario_end=truth.t[-1]),
            consistency=consistency_budget(log.t, error, log.P_pos, gs.outages,
                raw['metrics']['t_start'], scenario_end=truth.t[-1]),
            bins=time_bins(log.t, error, raw['metrics']['t_start'], truth.t[-1])))
        np.savez_compressed(out/f'{seed}_{arm}.npz', t=log.t, error=error,
            covariance=log.P_pos, receiver_error=colored, observation_t=gnss.t,
            valid=gnss.valid)
        print(seed, arm, rows[-1]['segments']['outage_120_180']['rmse_h'], flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 999401, 999402])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, sigma_white=.1, sigma_colored=.1, tau_s=30.,
                  production_navigation_changed=False, added_sensor=True, rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, args.out))
        (args.out/'correlation.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
