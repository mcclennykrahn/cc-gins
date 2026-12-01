"""Joint invariant-state calibration by block and phase, over independent drives.

For each drive (one seed = independent trajectory/sensor/warm-start draw) the full 15-state
invariant error Log(X_true X_est^-1) + additive bias residuals is compared with the logged
core 15x15 covariance (auxiliary colored-GNSS / wheel states marginalised) at checkpoints
every ``--every`` s from t_start. NEES/dim and 95% coverage are pooled per block and per phase
(available / outage), and reported per checkpoint. Variants (JSON Config overrides) are
paired on identical draws. Diagnostic only; truth never enters navigation.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from ccgins.cli import _build_inputs, _filter_config, _wheel_input, load_config
from ccgins.pipeline import run
from scripts.audit_joint_consistency import BLOCKS, invariant_error
from scripts.audit_scheme import budget


def drive(config, seed, overrides, every=10.0):
    raw = load_config(config)
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = dataclasses.replace(_filter_config(raw), init_seed=seed + 200000, **overrides)
    log = run(truth, imu, gnss, spec, gs, cfg, odometry=_wheel_input(raw, truth, seed),
              log_covariance=True)
    t0 = raw['metrics']['t_start']
    cps = np.arange(t0, truth.t[-1] - 1e-9, every)
    out = []
    for epoch in cps:
        i = int(np.argmin(np.abs(log.t - epoch)))
        k = int(round((log.t[i] - truth.t[0]) / truth.dt))
        e = invariant_error(log.extra['rotation_est'][i], log.v_est[i], log.p_est[i],
                            log.extra['bias_est'][i][:6], truth.R[k], truth.v[k], truth.p[k],
                            np.r_[imu.gyro_bias[k], imu.accel_bias[k]])
        P = np.asarray(log.extra['covariance'][i])[:15, :15]
        phase = 'outage' if any(s <= log.t[i] < s + d for s, d in gs.outages) else 'available'
        nees = {}
        for name, b in BLOCKS.items():
            L = np.linalg.cholesky(P[b, b])
            w = np.linalg.solve(L, e[b])
            nees[name] = float(w @ w)
        out.append(dict(t=float(log.t[i]), phase=phase, nees=nees,
                        z=(e / np.sqrt(np.diag(P))).tolist()))
    seg = budget(log.t, log.p_est - log.p_true, gs.outages, t0, scenario_end=truth.t[-1])
    return dict(seed=seed, checkpoints=out, rmse_overall=seg['overall']['rmse_h'])


def _job(a):
    return a[0], drive(*a[1:])


def pooled(rows, phase=None):
    res = {}
    for name, b in BLOCKS.items():
        d = b.stop - b.start
        v = np.array([c['nees'][name] for r in rows for c in r['checkpoints']
                      if phase is None or c['phase'] == phase])
        res[name] = dict(n=int(len(v)), nees_per_dim=float(v.mean() / d),
                         cov95=float(np.mean(v <= chi2.ppf(.95, d))))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', default='configs/example_sim.yaml')
    ap.add_argument('--variants', default='{"default": {}}')
    ap.add_argument('--every', type=float, default=10.0)
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('seeds', nargs='+', type=int)
    a = ap.parse_args()
    variants = json.loads(a.variants)
    jobs = [(v, a.config, s, o, a.every) for v, o in variants.items() for s in a.seeds]
    rows = {v: [] for v in variants}
    with ProcessPoolExecutor(a.jobs) as ex:
        for v, r in ex.map(_job, jobs):
            rows[v].append(r)
    summary = {v: dict(all=pooled(rs), available=pooled(rs, 'available'),
                       outage=pooled(rs, 'outage'),
                       rmse_overall_pooled=float(np.sqrt(np.mean([r['rmse_overall']**2 for r in rs]))))
               for v, rs in rows.items()}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(config=a.config, variants=variants, seeds=a.seeds,
                                     summary=summary, rows=rows), indent=1) + '\n')
    for v, s in summary.items():
        print(f'== {v}  rmse_overall_pooled {s["rmse_overall_pooled"]:.3f}')
        for ph in ('available', 'outage'):
            print('  ', ph, ' '.join(f'{k}:{x["nees_per_dim"]:.2f}/{x["cov95"]:.2f}'
                                    for k, x in s[ph].items()))


if __name__ == '__main__':
    main()
