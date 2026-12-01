"""Measure the experimental sensor startup prior; never fit or promote a prior.

One vector per independent scenario, after sensor-only epoch/state selection.
Assumes the existing assured stop and forward travel protocol. Truth and injected
biases are evaluation labels only. This does not validate operational alignment.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from ccgins.cli import _build_inputs, load_config
from ccgins.geometry import so3_log
from scripts.audit_causal_navigation import sensor_start


BLOCKS = dict(attitude=slice(0, 3), velocity=slice(3, 6),
              position=slice(6, 9), gyro_bias=slice(9, 12), accel_bias=slice(12, 15))


def summarize(errors, priors):
    """Whiten physical [nav attitude,v,p,body bg,ba] errors with each P0.

    Report uncentered second moments (including systematic offsets), separately
    from centered correlations. No covariance is estimated for use by a filter.
    """
    e, p = np.asarray(errors, float), np.asarray(priors, float)
    if (e.ndim != 2 or e.shape[1] != 15 or len(e) < 2
            or p.shape != (len(e), 15, 15)
            or not np.isfinite(e).all() or not np.isfinite(p).all()
            or not np.allclose(p, p.swapaxes(1, 2), rtol=1e-10, atol=1e-15)):
        raise ValueError('at least two finite 15D errors and symmetric priors required')
    try:
        z = np.linalg.solve(np.linalg.cholesky(p), e[..., None])[..., 0]
    except np.linalg.LinAlgError as exc:
        raise ValueError('positive definite priors required') from exc
    # Marginal block NEES uses the marginal covariance, not slices of joint z.
    blocks = {}
    for name, sl in BLOCKS.items():
        w = np.linalg.solve(np.linalg.cholesky(p[:, sl, sl]), e[:, sl, None])[..., 0]
        q = np.sum(w*w, axis=1)
        blocks[name] = dict(mean_nees_per_dof=float(q.mean()/3),
                            fraction_inside_nominal95=float(np.mean(q <= chi2.ppf(.95, 3))))
    q = np.sum(z*z, axis=1)
    centered = z-z.mean(axis=0)
    cov = centered.T @ centered/(len(z)-1)
    scales = np.sqrt(np.diag(cov))
    # Constant components have undefined centered correlation, encoded as null.
    denom = np.outer(scales, scales)
    corr = np.divide(cov, denom, out=np.zeros_like(cov), where=denom > 0)
    correlation = [[float(corr[i, j]) if denom[i, j] > 0 else None
                    for j in range(15)] for i in range(15)]
    return dict(n=len(e), mean_nees_per_dof=float(q.mean()/15),
                fraction_inside_nominal95=float(np.mean(q <= chi2.ppf(.95, 15))),
                standardized_mean=z.mean(axis=0).tolist(),
                standardized_second_moment=(z.T @ z/len(z)).tolist(),
                centered_correlation=correlation, blocks=blocks)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', nargs='+', type=int, required=True)
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or len(args.seeds) < 2:
        ap.error('at least two distinct seeds required')
    raw = load_config('configs/example_sim_white.yaml')
    result = dict(config=raw, scope=__doc__, production_changed=False, promoted=False,
                  coordinates='truth minus estimate: log(R_true R_est.T), v,p,bg,ba; SI',
                  rows=[])
    errors, priors = [], []
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for seed in args.seeds:
        truth, imu, gnss, _, gs = _build_inputs(raw, seed_override=seed)
        initial = sensor_start(imu, gnss, gs.lever_arm)
        row = dict(seed=seed, status='unavailable_before_scoring')
        if initial is not None and initial['time'] < raw['metrics']['t_start']:
            k = int(gnss.idx[initial['index']])
            error = np.r_[so3_log(truth.R[k] @ initial['R'].T),
                          truth.v[k]-initial['v'], truth.p[k]-initial['p'],
                          imu.gyro_bias[k], imu.accel_bias[k]]
            errors.append(error)
            priors.append(initial['P0'])
            row.update(status='scored', time_s=initial['time'], error=error.tolist(),
                       prior=initial['P0'].tolist())
        result['rows'].append(row)
        if len(errors) >= 2:
            result['summary'] = summarize(errors, priors)
        args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, row['status'], flush=True)


if __name__ == '__main__':
    main()
