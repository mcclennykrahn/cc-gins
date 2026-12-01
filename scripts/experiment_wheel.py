"""SEPARATE-CONFIGURATION experiment: base IMU+GNSS+NHC vs added simulated wheel odometer.

Same truth/IMU/GNSS/init per seed. Wheel data from ``ccgins.wheel.simulate_wheel`` (explicit
simulated sensor with unknown scale factor, unmodelled slip and noise); the wheel sensor is
NOT part of the base scenario and these numbers must not be reported as base-config results.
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
from ccgins.wheel import WheelSpec, simulate_wheel
from scripts.audit_scheme import budget

CHI2_3_95 = 7.814727903251179

VARIANTS = {
    'base': dict(wheel=False, cfg={}),
    'wheel_no_scale': dict(wheel=True, cfg={}),
    'wheel_scale': dict(wheel=True, cfg={'wheel_scale_state': True}),
    'wheel_scale_colored': dict(wheel=True, cfg={'wheel_scale_state': True, 'gnss_colored': True}),
}


def _seed_row(args):
    config, seed, wheel_kwargs = args
    raw = load_config(config)
    t_start = raw['metrics']['t_start']
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    wheel = simulate_wheel(truth, WheelSpec(**wheel_kwargs), seed=seed)
    base = _filter_config(raw)
    row = {'seed': seed, 'true_wheel_scale_start': float(wheel.true_scale[0])}
    for name, v in VARIANTS.items():
        cfg = dataclasses.replace(base, **v['cfg'])
        log = run(truth, imu, gnss, spec, gs, cfg, odometry=wheel if v['wheel'] else None,
                  log_covariance=True)
        err = log.p_est - log.p_true
        seg = budget(log.t, err, gs.outages, t_start, scenario_end=truth.t[-1])
        idx = np.round((log.t - truth.t[0]) / truth.dt).astype(int)
        fwd = truth.R[idx][:, :2, 0]
        fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
        along = np.sum(err[:, :2] * fwd, axis=1)
        cross = np.sum(err[:, :2] * np.column_stack([-fwd[:, 1], fwd[:, 0]]), axis=1)
        nees = np.einsum('ni,nij,nj->n', err, np.linalg.inv(log.P_pos), err)
        detail = {}
        for s, d in gs.outages:
            e = outage_end(s, d)
            m = (log.t >= s) & (log.t < e) & (log.t >= t_start)
            detail[f'outage_{s:g}_{e:g}'] = dict(
                along_rmse=float(np.sqrt(np.mean(along[m]**2))),
                cross_rmse=float(np.sqrt(np.mean(cross[m]**2))),
                nees3=float(np.mean(nees[m]) / 3), cov95=float(np.mean(nees[m] < CHI2_3_95)))
        m = log.t >= t_start
        detail['overall'] = dict(nees3=float(np.mean(nees[m]) / 3),
                                 cov95=float(np.mean(nees[m] < CHI2_3_95)))
        out = dict(segments=seg, outage_detail=detail, motion={
            k: log.extra['motion'][k] for k in ('odometry_attempted', 'odometry_accepted')})
        if v['cfg'].get('wheel_scale_state'):
            P = log.extra['covariance'][-1]
            out['final_scale_sigma'] = float(np.sqrt(P[-1, -1]))
        row[name] = out
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', default='configs/example_sim_white.yaml')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('seeds', nargs='+', type=int)
    a = ap.parse_args()
    raw = load_config(a.config)
    wheel_kwargs = dict(raw.get('wheel', {}))
    if 'lever_arm' in wheel_kwargs:
        wheel_kwargs['lever_arm'] = np.asarray(wheel_kwargs['lever_arm'], float)
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(_seed_row, [(a.config, s, wheel_kwargs) for s in a.seeds]))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(config=a.config, wheel=raw.get('wheel', 'WheelSpec defaults'),
                                     variants=VARIANTS, rows=rows), indent=1, default=str) + '\n')


if __name__ == '__main__':
    main()
