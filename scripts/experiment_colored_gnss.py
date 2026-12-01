"""Paired before/after: white-GNSS baseline vs colored (Gauss-Markov) GNSS error states.

Same truth/IMU/GNSS draws and initialization per seed; only ``filter.gnss_colored`` differs.
Outputs per-seed segment H/V RMSE (production scoring via scripts.audit_scheme.budget),
along/cross-track RMSE in each outage, position NEES and 95% coverage.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.timing import outage_end
from scripts.audit_scheme import budget

CHI2_3_95 = 7.814727903251179


def _seed_row(args):
    config, seed, variants = args
    raw = load_config(config)
    t_start = raw['metrics']['t_start']
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    base = _filter_config(raw)
    row = {'seed': seed}
    for name, overrides in variants.items():
        cfg = dataclasses.replace(base, **overrides)
        log = run(truth, imu, gnss, spec, gs, cfg)
        err = log.p_est - log.p_true
        seg = budget(log.t, err, gs.outages, t_start, scenario_end=truth.t[-1])
        idx = np.round((log.t - truth.t[0]) / truth.dt).astype(int)
        fwd = truth.R[idx][:, :2, 0]
        fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
        left = np.column_stack([-fwd[:, 1], fwd[:, 0]])
        along = np.sum(err[:, :2] * fwd, axis=1)
        cross = np.sum(err[:, :2] * left, axis=1)
        nees = np.einsum('ni,nij,nj->n', err, np.linalg.inv(log.P_pos), err)
        extra = {}
        for s, d in gs.outages:
            e = outage_end(s, d)
            m = (log.t >= s) & (log.t < e) & (log.t >= t_start)
            extra[f'outage_{s:g}_{e:g}'] = dict(
                along_rmse=float(np.sqrt(np.mean(along[m]**2))),
                cross_rmse=float(np.sqrt(np.mean(cross[m]**2))),
                nees3=float(np.mean(nees[m]) / 3), cov95=float(np.mean(nees[m] < CHI2_3_95)))
        m = log.t >= t_start
        extra['overall'] = dict(nees3=float(np.mean(nees[m]) / 3),
                                cov95=float(np.mean(nees[m] < CHI2_3_95)))
        row[name] = dict(segments=seg, outage_detail=extra)
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', default='configs/example_sim_white.yaml')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('seeds', nargs='+', type=int)
    a = ap.parse_args()
    variants = {'white': {'gnss_colored': False}, 'colored': {'gnss_colored': True}}
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(_seed_row, [(a.config, s, variants) for s in a.seeds]))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(config=a.config, variants=variants, rows=rows), indent=1) + '\n')


if __name__ == '__main__':
    main()
