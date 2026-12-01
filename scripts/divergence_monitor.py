"""Outage divergence monitor / refusal on the real i2Nav drive, from NHC pseudo-measurement innovations.

During a GNSS outage the only aiding is the fixed lateral/vertical NHC. When the solution
diverges (heading / bias / velocity runaway) the NHC innovations stop looking like their
predicted covariance. Statistic per outage: the running mean of the 2-dof NHC NIS over a
trailing ``window`` seconds (10 Hz pseudo epochs), normalised by 2; the monitor flags
("refuses") the outage at the first epoch where it exceeds ``tau``.

Exploration on the TRAIN halves showed the NHC NIS is uninformative (divergent ICM20602
outages have windowed NIS/2 ~ 0.04-0.2, as low as healthy ones), but the filter's own
predicted horizontal sigma is large in most divergent outages. So each row also carries the
1 Hz predicted sigma (sqrt of the largest eigenvalue of the horizontal position covariance)
for the pre-registered covariance-based refusal rule (see results/cc_scheme_audit/
divergence_refusal/protocol.json and scripts/evaluate_refusal.py).

Rows (one per outage) carry end error, end NEES, the max windowed NIS/2 and its first-crossing
times so that any tau can be evaluated without rerunning. Train/test halves are the time folds
of ``ccgins.i2nav_scenarios``; mount/NHC calibration is truth-free on the train half.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_outage_tails import DURS, calib_job  # noqa: E402

WINDOW_S = 10.0


def windowed(trace, t0, t1, window=WINDOW_S):
    """Times and trailing-window mean NIS/2 for pseudo epochs inside [t0, t1)."""
    m = (trace[:, 0] >= t0) & (trace[:, 0] < t1)
    t, nis = trace[m, 0], trace[m, 1]
    out = np.array([nis[(t > ti - window) & (t <= ti)].mean() / 2.0 for ti in t]) if len(t) else np.zeros(0)
    return t, out


def job(a):
    from ccgins import i2nav_scenarios as I
    from ccgins.pipeline import Config, run
    name, fold, half, dur, first, gap, calib = a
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
    log = run(seq.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg, log_covariance=True)
    trace = log.extra['pseudo_trace']
    err = np.linalg.norm(log.p_est[:, :2] - log.p_true[:, :2], axis=1)
    rows = []
    for s0, d in outs:
        m = (log.t >= s0) & (log.t < s0 + d)
        if m.sum() < 2:
            continue
        i_end = np.flatnonzero(m)[-1]
        e2 = log.p_est[i_end, :2] - log.p_true[i_end, :2]
        P2 = log.P_pos[i_end][:2, :2]
        tw, w = windowed(trace, s0, s0 + d)
        t_err = log.t[m]; e_in = err[m]
        rows.append(dict(imu=name, fold=fold, half=half, start=float(s0), duration=float(d),
                         end_h=float(err[i_end]), end_nees2=float(e2 @ np.linalg.solve(P2, e2)),
                         max_w=float(w.max()) if len(w) else 0.0,
                         w_t=tw.round(2).tolist(), w=w.round(4).tolist(),
                         err_t=t_err[::10].round(2).tolist(), err=e_in[::10].round(3).tolist(),
                         sig=[float(np.sqrt(np.linalg.eigvalsh(P[:2, :2]).max()))
                              for P in log.P_pos[np.flatnonzero(m)[::10]]]))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--imus', nargs='+', default=None)
    ap.add_argument('--halves', nargs='+', default=['train'])
    ap.add_argument('--firsts', type=float, nargs='+', default=[50.0, 80.0, 110.0, 140.0])
    ap.add_argument('--gap', type=float, default=60.0)
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    from ccgins import i2nav_scenarios as I
    imus = a.imus or I.IMUS
    with ProcessPoolExecutor(a.jobs) as ex:
        calib = {k: c for k, c in ex.map(calib_job, [(n, f) for n in imus for f in 'AB'])}
        jobs = [(n, f, h, d, fi, a.gap, calib[(n, f)]) for n in imus for f in 'AB' for h in a.halves
                for d in DURS for fi in a.firsts]
        rows = [r for rr in ex.map(job, jobs) for r in rr]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(scope=__doc__, window_s=WINDOW_S, halves=a.halves, firsts=a.firsts,
                                     gap=a.gap, rows=rows), indent=0) + '\n')
    print(len(rows), 'outages')


if __name__ == '__main__':
    main()
