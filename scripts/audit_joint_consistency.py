"""Offline full invariant-state calibration at independent-run checkpoints.

No truth enters navigation. Gaussian intervals are diagnostic references;
checkpoints within a drive are dependent and eight drives do not bound tails.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.geometry import so3_exp, so3_left_jacobian, so3_log
from ccgins.pipeline import run
from scripts.audit_scheme import budget


BLOCKS = {'joint': slice(0, 15), 'attitude': slice(0, 3),
          'velocity_coordinate': slice(3, 6), 'position_coordinate': slice(6, 9),
          'gyro_bias': slice(9, 12), 'accel_bias': slice(12, 15)}
CHECKPOINTS = (30., 59.9, 89.9, 119.9, 179.9)


def invariant_error(R_est, v_est, p_est, bias_est, R_true, v_true, p_true, bias_true):
    """Log(X_true X_est^-1), then additive body bias truth minus estimate.

    Inverts InEKF._inject exactly, including the SO(3) left Jacobian. These
    velocity/position coordinates are NOT physical ENU residuals.
    """
    phi = so3_log(R_true @ R_est.T)
    dR, J = so3_exp(phi), so3_left_jacobian(phi)
    return np.r_[phi, np.linalg.solve(J, v_true - dR @ v_est),
                 np.linalg.solve(J, p_true - dR @ p_est), bias_true - bias_est]


def consistency(samples):
    """One sample per independent run at the same epoch; preserve correlations."""
    if not samples:
        raise ValueError('require independent samples')
    errors = np.asarray([s['error'] for s in samples], dtype=float)
    cov = np.asarray([s['covariance'] for s in samples], dtype=float)
    if (errors.shape != (len(samples), 15) or cov.shape != (len(samples), 15, 15)
            or not np.isfinite(errors).all() or not np.isfinite(cov).all()):
        raise ValueError('finite aligned 15D errors and 15x15 covariances required')
    if not np.allclose(cov, cov.swapaxes(1, 2), rtol=1e-10, atol=1e-15):
        raise ValueError('symmetric joint covariance required')
    # Positive marginal blocks alone do not establish a valid joint covariance.
    # Reject corrupt evidence rather than reporting negative NEES as coverage.
    try:
        np.linalg.cholesky(cov)
    except np.linalg.LinAlgError as exc:
        raise ValueError('positive definite joint covariance required') from exc
    result = {}
    for name, block in BLOCKS.items():
        e, P = errors[:, block], cov[:, block, block]
        d, n = e.shape[1], len(e)
        white = np.linalg.solve(np.linalg.cholesky(P), e[..., None])[..., 0]
        nees = np.einsum('ni,ni->n', white, white)
        result[name] = dict(n=n, dimension=d, mean_nees_per_dim=float(nees.mean()/d),
            coverage_95=float(np.mean(nees <= chi2.ppf(.95, d))),
            ideal_gaussian_mean_nees_per_dim_95_interval=(chi2.ppf([.025, .975], d*n)/(d*n)).tolist(),
            component_rms=np.sqrt(np.mean(e*e, axis=0)).tolist())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=list(range(133001, 133009)))
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('duplicate seeds are not independent runs')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    result = dict(candidate_id='scheme_joint_consistency', config=raw, scope=__doc__,
                  coordinates='Log(X_true X_est^-1), additive body biases, SI', rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        cfg = _filter_config(raw)
        cfg.init_seed = seed + 200000
        log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        checkpoints = []
        for epoch in CHECKPOINTS:
            i = np.flatnonzero(np.isclose(log.t, epoch, rtol=0, atol=1e-8))[0]
            k = np.flatnonzero(np.isclose(truth.t, epoch, rtol=0, atol=1e-8))[0]
            # Bias[k] is the latent bias at state epoch k; IMU[k] drives the next step.
            e = invariant_error(log.extra['rotation_est'][i], log.v_est[i], log.p_est[i],
                log.extra['bias_est'][i], truth.R[k], truth.v[k], truth.p[k],
                np.r_[imu.gyro_bias[k], imu.accel_bias[k]])
            checkpoints.append(dict(t=epoch, error=e.tolist(), covariance=log.extra['covariance'][i].tolist()))
        result['rows'].append(dict(seed=seed, init_seed=cfg.init_seed, checkpoints=checkpoints,
            segments=budget(log.t, log.p_est-log.p_true, gs.outages, raw['metrics']['t_start'], scenario_end=truth.t[-1])))
        (args.out/'joint.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, flush=True)
    result['ensemble'] = {str(t): consistency([next(c for c in r['checkpoints'] if c['t'] == t)
                                              for r in result['rows']]) for t in CHECKPOINTS}
    (args.out/'joint.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
