"""Paired offline bias-dynamics experiment; never modifies simulated IMU noise.

Variants change filter accel-bias density on all axes. Truth is used only in
post-run entry-error diagnostics. No navigation configuration is promoted.
"""
from contextlib import contextmanager
from dataclasses import replace
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import NoiseParams
from ccgins.pipeline import run
from scripts.audit_scheme import budget, consistency_budget, heading_budget, time_bins

VARIANTS = {'native': 1., 'constant_bias': 0., 'fast_bias': 10.}


@contextmanager
def bias_density(factor):
    """Scope filter-only instrumentation; restore the class descriptor on exit."""
    if not np.isfinite(factor) or factor < 0:
        raise ValueError('finite nonnegative density factor required')
    original = NoiseParams.from_spec

    def scaled(cls, spec, vmax_eff=12., dt=.01):
        noise = original(spec, vmax_eff=vmax_eff, dt=dt)
        return replace(noise, accel_bias_rw=noise.accel_bias_rw * factor)

    with patch.object(NoiseParams, 'from_spec', classmethod(scaled)):
        yield


def experiment(raw, seed):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    if cfg.monitor != 'none' or cfg.filter != 'inekf':
        raise ValueError('single InEKF without monitor required')
    start = float(raw['metrics']['t_start'])
    rows = []
    for variant, factor in VARIANTS.items():
        with bias_density(factor):
            log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        idx = np.searchsorted(truth.t, log.t)
        np.testing.assert_array_equal(log.t, truth.t[idx])
        e = log.p_est - log.p_true
        entries = []
        for s, duration in gs.outages:
            matches = np.flatnonzero(np.isclose(log.t, s, atol=1e-9, rtol=0))
            if len(matches) != 1:
                raise ValueError('outage entry must have one exact logged epoch')
            i = int(matches[0]); k = int(idx[i])
            ba = log.extra['bias_est'][i, 3:]
            P = log.extra['covariance'][i]
            entries.append(dict(start=s, duration=duration,
                accel_bias_error_body=(ba - imu.accel_bias[k]).tolist(),
                accel_bias_posterior_sigma=np.sqrt(np.diag(P)[12:15]).tolist(),
                forward_speed_error=float((log.extra['rotation_est'][i].T @ log.v_est[i])[0] - truth.v_body[k, 0])))
        rows.append(dict(seed=seed, variant=variant, density_factor=factor,
            segments=budget(log.t, e, gs.outages, start, scenario_end=truth.t[-1]),
            heading_error=heading_budget(log.t, e, truth.R[idx], gs.outages, start, scenario_end=truth.t[-1]),
            consistency=consistency_budget(log.t, e, log.P_pos, gs.outages, start, scenario_end=truth.t[-1]),
            bins=time_bins(log.t, e, start, truth.t[-1]), entries=entries))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', default='configs/example_sim.yaml')
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 998301, 998302, 998303, 998304])
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config(args.config)
    result = dict(config=raw, variants=VARIANTS, production_changed=False, rows=[])
    for seed in args.seeds:
        rows = experiment(raw, seed)
        result['rows'].extend(rows)
        (args.out/'bias_dynamics.json').write_text(json.dumps(result, indent=2)+'\n')
        print(seed, [(r['variant'], r['segments']['overall']['rmse_h']) for r in rows], flush=True)


if __name__ == '__main__':
    main()
