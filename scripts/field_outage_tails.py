"""Real-recording GNSS-outage tails, binned by speed, vs simulator tails at matched speeds.

Real: i2Nav-WHU (one 1617 s drive, four real MEMS IMUs, real 1 Hz RTK, post-processed
reference). For each IMU and each time-fold test half, 30 s and 60 s outages are injected at
staggered start offsets (separate runs; outages in one run are spaced by >= 60 s of RTK).
Mount angles and the correlation-aware NHC sigma are calibrated on the OTHER half without
truth (``i2nav_scenarios.calibrate_mount``). Filter: InEKF + NHC + mount + correlated sigma
(the repo's real-data baseline). Simulator: the reference scenario (colored default), its two
outages per seed. Per outage: mean true speed, horizontal error at outage end, horizontal
RMS and max inside the outage, 2D NEES at outage end.

Limits (reported, not hidden): one vehicle / one drive / one city; outages within a drive are
dependent; RTK (cm) vs simulated 1 m GNSS entry quality; real IMU grades differ from the
simulated spec. Speed is matched; grade and GNSS quality are not.
"""
from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np

DURS = (30.0, 60.0)
SPEED_BINS = (0.0, 5.0, 10.0, 15.0, 25.0)


def _per_outage(log, truth, outages):
    out = []
    err = np.linalg.norm(log.p_est[:, :2] - log.p_true[:, :2], axis=1)
    for s, d in outages:
        m = (log.t >= s) & (log.t < s + d)
        if m.sum() < 2:
            continue
        i_end = np.flatnonzero(m)[-1]
        k = np.round((log.t[m] - truth.t[0]) / truth.dt).astype(int)
        e2 = (log.p_est[i_end, :2] - log.p_true[i_end, :2])
        P2 = log.P_pos[i_end][:2, :2]
        out.append(dict(start=float(s), duration=float(d),
                        mean_speed=float(np.mean(np.linalg.norm(truth.v[k, :2], axis=1))),
                        end_h=float(err[i_end]), rms_h=float(np.sqrt(np.mean(err[m]**2))),
                        max_h=float(err[m].max()), end_nees2=float(e2 @ np.linalg.solve(P2, e2))))
    return out


def real_job(a):
    from ccgins import i2nav_scenarios as I
    from ccgins.pipeline import Config, run
    name, fold, dur, first, calib = a
    _, te = I.fold_ranges(fold)
    seq = I.segment(name, *te)
    I.enable_earth(seq)
    t_end = seq.truth.t[-1]
    outs, s = [], first
    while s + dur <= t_end - 20.0:
        outs.append((s, dur))
        s += dur + 60.0
    sc = I.make_scenario(seq, 0, outs)
    cfg = Config(filter='inekf', pseudo='nhc', init_seed=0, **I.REAL_CFG,
                 mount_py=tuple(calib['mount_py']), nhc_sigma=calib['nhc_sigma_eff'])
    log = run(seq.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg)
    return [dict(source='i2nav', imu=name, fold=fold, **r) for r in _per_outage(log, seq.truth, outs)]


def calib_job(a):
    from ccgins import i2nav_scenarios as I
    name, fold = a
    tr, _ = I.fold_ranges(fold)
    m, sig, sig_eff, neff = I.calibrate_mount(I.segment(name, *tr), return_eff=True)
    return (name, fold), dict(mount_py=list(m), nhc_sigma_eff=float(sig_eff))


def sim_job(a):
    from ccgins.cli import _build_inputs, _filter_config, load_config
    from ccgins.pipeline import run
    config, seed = a
    raw = load_config(config)
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    log = run(truth, imu, gnss, spec, gs, _filter_config(raw))
    return [dict(source='sim', imu='sim_spec', fold='-', seed=seed, **r)
            for r in _per_outage(log, truth, gs.outages)]


def tails(rows):
    v = np.array([r['end_h'] for r in rows])
    n2 = np.array([r['end_nees2'] for r in rows])
    return dict(n=int(len(v)), median_end=float(np.median(v)), p90_end=float(np.percentile(v, 90)),
                max_end=float(v.max()), median_rms=float(np.median([r['rms_h'] for r in rows])),
                cov95_end=float(np.mean(n2 <= 5.991)))


def table(rows):
    res = {}
    groups = sorted({(r['source'], r['imu']) for r in rows})
    for g in groups:
        for d in sorted({r['duration'] for r in rows}):
            for lo, hi in zip(SPEED_BINS[:-1], SPEED_BINS[1:]):
                sel = [r for r in rows if (r['source'], r['imu']) == g and r['duration'] == d
                       and lo <= r['mean_speed'] < hi]
                if sel:
                    res[f'{g[0]}/{g[1]}/{d:g}s/{lo:g}-{hi:g}mps'] = tails(sel)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--sim-config', default='configs/example_sim.yaml')
    ap.add_argument('--sim-seeds', type=int, nargs='*', default=[])
    ap.add_argument('--firsts', type=float, nargs='+', default=[50.0, 80.0, 110.0, 140.0])
    a = ap.parse_args()
    from ccgins import i2nav_scenarios as I
    with ProcessPoolExecutor(a.jobs) as ex:
        calib = {f'{n}/{f}': c for (n, f), c in ex.map(calib_job, [(n, f) for n in I.IMUS for f in 'AB'])}
        jobs = [(n, f, d, fi, calib[f'{n}/{f}']) for n in I.IMUS for f in 'AB' for d in DURS for fi in a.firsts]
        rows = [r for rr in ex.map(real_job, jobs) for r in rr]
        rows += [r for rr in ex.map(sim_job, [(a.sim_config, s) for s in a.sim_seeds]) for r in rr]
    out = dict(scope=__doc__, calibration=calib, table=table(rows), rows=rows)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + '\n')
    for k, v in out['table'].items():
        print(f"{k:42s} n={v['n']:3d} med_end={v['median_end']:7.2f} p90_end={v['p90_end']:7.2f} "
              f"max_end={v['max_end']:7.2f} med_rms={v['median_rms']:6.2f} cov95_end={v['cov95_end']:.2f}")


if __name__ == '__main__':
    main()
