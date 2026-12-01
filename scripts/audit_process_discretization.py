"""Frozen-linear covariance truncation diagnostic; no production promotion.

The polynomial transition and integrated Q are second-order approximations to
constant-F continuous error dynamics, NOT exact Jacobians of mechanize. Nominal
mechanization, sensor inputs, white R, fixed-speed noise and aiding stay matched.
"""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import NavFilter, mechanize
from ccgins.pipeline import run
from scripts.audit_joint_consistency import CHECKPOINTS, invariant_error
from scripts.audit_scheme import budget


def polynomial_discretization(F, L, dt):
    """Phi=I+Fdt+F²dt²/2; Q=integral Phi(s)L Phi(s)^T ds.

    Integrating the polynomial product keeps Q positive semidefinite for PSD L;
    dropping its higher powers selectively would not preserve that property.
    """
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError('dt must be finite and positive')
    terms = (np.eye(len(F)), F, F @ F / 2)
    Phi = sum(A * dt**i for i, A in enumerate(terms))
    Q = sum(A @ L @ B.T * dt**(i+j+1)/(i+j+1)
            for i, A in enumerate(terms) for j, B in enumerate(terms))
    return Phi, (Q + Q.T)/2


@contextmanager
def second_order_propagation():
    def propagate(filt, gyro, accel, dt):
        w, f = gyro - filt.bg, accel - filt.ba
        F, G = filt._jacobians(w, f)
        n = filt.noise
        Qc = np.diag(np.repeat([n.gyro**2, n.accel**2,
                               n.gyro_bias_rw**2, n.accel_bias_rw**2], 3))
        Phi, Q = polynomial_discretization(F, G @ Qc @ G.T, dt)
        filt.P = Phi @ filt.P @ Phi.T + Q
        filt.R, filt.v, filt.p = mechanize(filt.R, filt.v, filt.p, w, f, dt, earth=filt.earth)
    with patch.object(NavFilter, 'propagate', propagate):
        yield


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    if cfg.filter != 'inekf' or cfg.monitor != 'none':
        raise ValueError('requires a single InEKF without monitor')
    rows = []
    for mode in ('native', 'second_order'):
        if mode == 'native':
            log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        else:
            with second_order_propagation():
                log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        checkpoints = []
        for epoch in CHECKPOINTS:
            i = int(np.flatnonzero(np.isclose(log.t, epoch, atol=1e-8, rtol=0))[0])
            k = int(np.flatnonzero(np.isclose(truth.t, epoch, atol=1e-8, rtol=0))[0])
            e = invariant_error(log.extra['rotation_est'][i], log.v_est[i], log.p_est[i],
                log.extra['bias_est'][i], truth.R[k], truth.v[k], truth.p[k],
                np.r_[imu.gyro_bias[k], imu.accel_bias[k]])
            P = log.extra['covariance'][i]
            checkpoints.append(dict(t=epoch, joint_nees_per_dim=float(e @ np.linalg.solve(P, e)/15)))
        rows.append(dict(seed=seed, init_seed=cfg.init_seed, mode=mode,
            checkpoints=checkpoints, segments=budget(log.t, log.p_est-log.p_true,
                gs.outages, raw['metrics']['t_start'], scenario_end=truth.t[-1])))
        np.savez_compressed(out / f'trace_{seed}_{mode}.npz', t=log.t,
                            error=log.p_est-log.p_true)
        print(seed, mode, rows[-1]['segments']['overall']['rmse_h'], flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 136001, 136002])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('duplicate seeds')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    result = dict(candidate_id='scheme_process_discretization', config=raw,
                  production_changed=False, scope=__doc__, rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, args.out))
        (args.out/'comparison.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
