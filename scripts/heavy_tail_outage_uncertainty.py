"""Heavy-tailed outage-end uncertainty on the real i2Nav drive (cross-fitted by time fold).

Input: the per-outage rows of results/cc_scheme_audit/real_imu_noise_calibration/calibration.json
(2D end error and filter covariance through end NEES d2 = e^T P^-1 e, 30 s and 60 s outages).
For each IMU, noise multiplier m and time fold, three predictive models of d2 are fitted on the
TRAIN half only and scored on the TEST half:
  gauss       d2 ~ chi2_2                       (the filter as is)
  gauss_c     d2 / c ~ chi2_2                   (one covariance inflation c, MLE)
  student_t   d2 / (2c) ~ F(2, nu)              (bivariate Student-t with scale c*P, MLE c, nu)
Test scores: coverage of the 68/95/99 % regions, the 95 % radius multiplier relative to the
filter's own 95 % ellipse, and mean log predictive density of d2 (higher is better; proper score).
Fit pools 30 s and 60 s outages; scores are per duration. Outages of one drive are dependent.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import optimize, stats

LEVELS = (0.68, 0.95, 0.99)
NU_MIN, NU_MAX = 1.0, 1000.0   # nu at the upper bound means 'Gaussian is enough'


def fit(d2, model):
    d2 = np.asarray(d2, float)
    if model == 'gauss':
        return dict(c=1.0)
    if model == 'gauss_c':
        return dict(c=float(np.mean(d2) / 2.0))
    def nll(p):
        c, nu = np.exp(p)
        v = -np.sum(stats.f.logpdf(d2 / (2 * c), 2, nu) - np.log(2 * c))
        return float(v) if np.isfinite(v) else 1e300
    bounds = [(np.log(1e-3), np.log(1e3)), (np.log(NU_MIN), np.log(NU_MAX))]
    best = min((optimize.minimize(nll, [np.log(c0), np.log(nu0)], method='L-BFGS-B', bounds=bounds)
                for c0 in (0.5, 1.0, 2.0) for nu0 in (2.0, 5.0, 30.0)), key=lambda r: r.fun)
    c, nu = np.exp(best.x)
    return dict(c=float(c), nu=float(nu))


def threshold(p, model, q):
    if model == 'student_t':
        return 2 * p['c'] * stats.f.ppf(q, 2, p['nu'])
    return p['c'] * stats.chi2.ppf(q, 2)


def logpdf(d2, p, model):
    d2 = np.asarray(d2, float)
    if model == 'student_t':
        return stats.f.logpdf(d2 / (2 * p['c']), 2, p['nu']) - np.log(2 * p['c'])
    return stats.chi2.logpdf(d2 / p['c'], 2) - np.log(p['c'])


def score(d2, p, model):
    d2 = np.asarray(d2, float)
    return dict(n=int(len(d2)), **{f'cov{int(q*100)}': float(np.mean(d2 <= threshold(p, model, q))) for q in LEVELS},
                radius95_x=float(np.sqrt(threshold(p, model, .95) / stats.chi2.ppf(.95, 2))),
                mean_logpdf=float(np.mean(logpdf(d2, p, model))))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--calibration', type=Path,
                    default=Path('results/cc_scheme_audit/real_imu_noise_calibration/calibration.json'))
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    rows = json.loads(a.calibration.read_text())['rows']
    out = {}
    for imu in sorted({r['imu'] for r in rows}):
        for m in sorted({r['m'] for r in rows if r['imu'] == imu}):
            for model in ('gauss', 'gauss_c', 'student_t'):
                agg = {}
                params = {}
                for fold in 'AB':
                    tr = [r['end_nees2'] for r in rows if r['imu'] == imu and r['m'] == m and r['fold'] == fold and r['half'] == 'train']
                    p = fit(tr, model); params[fold] = p
                    for d in (30.0, 60.0):
                        te = [r['end_nees2'] for r in rows if r['imu'] == imu and r['m'] == m and r['fold'] == fold
                              and r['half'] == 'test' and r['duration'] == d]
                        agg.setdefault(d, []).append((te, p))
                res = {}
                for d, parts in agg.items():
                    sc = [score(te, p, model) for te, p in parts]
                    n = sum(s['n'] for s in sc)
                    res[f'{d:g}s'] = {k: (n if k == 'n' else float(sum(s[k] * s['n'] for s in sc) / n)) for k in sc[0]}
                out[f'{imu}/m{m:g}/{model}'] = dict(params=params, test=res)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(scope=__doc__, results=out), indent=1) + '\n')
    for k, v in out.items():
        pa = ' '.join(f"{f}:c={p['c']:.2f}" + (f",nu={p['nu']:.1f}" if 'nu' in p else '') for f, p in v['params'].items())
        for d, s in v['test'].items():
            print(f"{k:32s} {d} n={s['n']:2d} cov68 {s['cov68']:.2f} cov95 {s['cov95']:.2f} cov99 {s['cov99']:.2f} "
                  f"r95x {s['radius95_x']:.2f} logp {s['mean_logpdf']:.2f} | {pa}")


if __name__ == '__main__':
    main()
