"""Cross-fitted IMU noise-model calibration on the real i2Nav drive (outage-end consistency).

Motivation: in field_outage_tails the datasheet noise table makes ADIS16460 overconfident at
60 s outage end (cov95 0.76). Here one scalar variance multiplier m on the whole IMU noise
model (ARW, VRW, bias instability, bias random walk; sigmas scaled by sqrt(m)) is selected per
IMU and per time fold on the TRAIN half only, then evaluated once on the TEST half.

Rule (fixed before running): grid m in {1, 2, 4, 8, 16}; choose the smallest m whose pooled
(30 s + 60 s outages, all speeds) train-half end cov95 >= 0.95; if none, the largest m.
cov95 = fraction of outages with 2D end NEES <= chi2_2(0.95). The test half never enters
the selection. Same filter, mount/NHC calibration (truth-free, train half) and outage layout
as scripts/field_outage_tails.py. One vehicle, one drive: outages are dependent.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_outage_tails import DURS, _per_outage, calib_job  # noqa: E402

GRID = (1.0, 2.0, 4.0, 8.0, 16.0)
FIRSTS = (50.0, 80.0, 110.0, 140.0)
SCALED = ('gyro_arw', 'accel_vrw', 'gyro_bias_sigma', 'accel_bias_sigma', 'gyro_bias_rw', 'accel_bias_rw')


def scaled_spec(spec, m):
    return dataclasses.replace(spec, **{f: getattr(spec, f) * np.sqrt(m) for f in SCALED})


def job(a):
    from ccgins import i2nav_scenarios as I
    from ccgins.pipeline import Config, run
    name, fold, half, dur, first, m, calib = a[:7]
    gap = a[7] if len(a) > 7 else 60.0
    tr, te = I.fold_ranges(fold)
    seq = I.segment(name, *(tr if half == 'train' else te))
    I.enable_earth(seq)
    outs, s = [], first
    while s + dur <= seq.truth.t[-1] - 20.0:
        outs.append((s, dur))
        s += dur + gap
    sc = I.make_scenario(seq, 0, outs)
    cfg = Config(filter='inekf', pseudo='nhc', init_seed=0, **I.REAL_CFG,
                 mount_py=tuple(calib['mount_py']), nhc_sigma=calib['nhc_sigma_eff'])
    log = run(seq.truth, sc.imu, sc.gnss, scaled_spec(sc.imu_spec, m), sc.gnss_spec, cfg)
    return [dict(imu=name, fold=fold, half=half, m=m, **r) for r in _per_outage(log, seq.truth, outs)]


def stats(rows):
    if not rows:
        return None
    v = np.array([r['end_h'] for r in rows]); n2 = np.array([r['end_nees2'] for r in rows])
    return dict(n=len(rows), median_end=float(np.median(v)), p90_end=float(np.percentile(v, 90)),
                max_end=float(v.max()), cov95_end=float(np.mean(n2 <= 5.991)),
                mean_nees2_over_2=float(np.mean(n2) / 2))


def select(train_rows, grid=GRID):
    for m in grid:
        if stats([r for r in train_rows if r['m'] == m])['cov95_end'] >= 0.95:
            return m
    return grid[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--imus', nargs='+', default=None)
    ap.add_argument('--grid', type=float, nargs='+', default=list(GRID))
    ap.add_argument('--firsts', type=float, nargs='+', default=list(FIRSTS))
    ap.add_argument('--gap', type=float, default=60.0, help='RTK seconds between outages in one run')
    a = ap.parse_args()
    grid = tuple(a.grid)
    from ccgins import i2nav_scenarios as I
    imus = a.imus or I.IMUS
    with ProcessPoolExecutor(a.jobs) as ex:
        calib = {k: c for k, c in ex.map(calib_job, [(n, f) for n in imus for f in 'AB'])}
        jobs = [(n, f, h, d, fi, m, calib[(n, f)], a.gap) for n in imus for f in 'AB' for h in ('train', 'test')
                for d in DURS for fi in a.firsts for m in grid]
        rows = [r for rr in ex.map(job, jobs) for r in rr]
    res = {}
    for n in imus:
        per_fold = {}
        for f in 'AB':
            tr = [r for r in rows if r['imu'] == n and r['fold'] == f and r['half'] == 'train']
            per_fold[f] = dict(selected_m=select(tr, grid),
                               train_cov95_by_m={str(m): stats([r for r in tr if r['m'] == m])['cov95_end'] for m in grid})
        test = lambda m_of, d: stats([r for r in rows if r['imu'] == n and r['half'] == 'test' and r['duration'] == d
                                     and r['m'] == m_of(r['fold'])])
        res[n] = dict(per_fold=per_fold,
                      test={f'{d:g}s': dict(datasheet=test(lambda f: 1.0, d),
                                            calibrated=test(lambda f: per_fold[f]['selected_m'], d)) for d in DURS},
                      test_sensitivity_not_used_for_selection={
                          f'{d:g}s/m{m:g}': stats([r for r in rows if r['imu'] == n and r['half'] == 'test'
                                                   and r['duration'] == d and r['m'] == m]) for d in DURS for m in grid})
    out = dict(scope=__doc__, grid=grid, firsts=a.firsts, gap=a.gap, calibration={f'{k[0]}/{k[1]}': v for k, v in calib.items()},
               results=res, rows=rows)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + '\n')
    for n, r in res.items():
        print(n, 'selected m', {f: r['per_fold'][f]['selected_m'] for f in 'AB'},
              'train cov95', {f: r['per_fold'][f]['train_cov95_by_m'] for f in 'AB'})
        for d, v in r['test'].items():
            ds, ca = v['datasheet'], v['calibrated']
            print(f"  test {d}: datasheet med/p90 {ds['median_end']:.2f}/{ds['p90_end']:.2f} cov95 {ds['cov95_end']:.2f} "
                  f"NEES/2 {ds['mean_nees2_over_2']:.2f} | calibrated med/p90 {ca['median_end']:.2f}/{ca['p90_end']:.2f} "
                  f"cov95 {ca['cov95_end']:.2f} NEES/2 {ca['mean_nees2_over_2']:.2f} (n={ca['n']})")


if __name__ == '__main__':
    main()
