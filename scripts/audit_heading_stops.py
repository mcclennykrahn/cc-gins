"""Heading through stops (diagnostic; truth is only used for scoring).

For every true stop of >= 5 s (|forward speed| < 0.05 m/s) report the filter's yaw error and
1-sigma at stop start, stop end and 10 s after motion resumes. Answers two questions for the
long-stop-before-outage case: does heading drift/inflate across stops (would an explicit
heading hold help?), and how fast does heading re-converge once moving (would a separate
GNSS course check add information)?
"""
from __future__ import annotations

import argparse
import dataclasses
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, _wheel_input, load_config
from ccgins.pipeline import run


def _yaw(R):
    return np.arctan2(R[..., 1, 0], R[..., 0, 0])


def stops(config, seed, overrides=None, min_stop_s=5.0, after_s=10.0):
    raw = config if isinstance(config, dict) else load_config(config)
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = dataclasses.replace(_filter_config(raw), **(overrides or {}))
    log = run(truth, imu, gnss, spec, gs, cfg, odometry=_wheel_input(raw, truth, seed),
              log_covariance=True)
    idx = np.round((log.t - truth.t[0]) / truth.dt).astype(int)
    ye = np.degrees(np.angle(np.exp(1j * (_yaw(log.extra['rotation_est']) - _yaw(truth.R[idx])))))
    sy = np.degrees(np.sqrt(np.asarray(log.extra['covariance'])[:, 2, 2]))
    still = np.abs(truth.v_body[idx, 0]) < 0.05
    in_outage = lambda t: any(s <= t < s + d for s, d in gs.outages)
    step = log.t[1] - log.t[0]
    out, i = [], 0
    while i < len(idx):
        if not still[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(idx) and still[j + 1]:
            j += 1
        if log.t[j] - log.t[i] >= min_stop_s:
            k = min(len(idx) - 1, j + int(round(after_s / step)))
            out.append(dict(seed=seed, t0=float(log.t[i]), t1=float(log.t[j]),
                            at_start=bool(i == 0), in_outage=bool(in_outage(log.t[j])),
                            yaw0=float(ye[i]), sig0=float(sy[i]), yaw1=float(ye[j]), sig1=float(sy[j]),
                            yaw_after=float(ye[k]), sig_after=float(sy[k])))
        i = j + 1
    return out


def _job(a):
    return stops(*a)


def summarize(rows):
    res = {}
    for name, sel in (('startup_stops', [r for r in rows if r['at_start']]),
                      ('midrun_stops', [r for r in rows if not r['at_start']])):
        if not sel:
            continue
        d = np.array([r['yaw1'] - r['yaw0'] for r in sel])
        res[name] = dict(n=len(sel), mean_duration_s=float(np.mean([r['t1'] - r['t0'] for r in sel])),
                         yaw_change_rms_deg=float(np.sqrt(np.mean(d**2))),
                         yaw_change_max_deg=float(np.abs(d).max()),
                         sigma_start_mean_deg=float(np.mean([r['sig0'] for r in sel])),
                         sigma_end_mean_deg=float(np.mean([r['sig1'] for r in sel])),
                         yaw_z_end_rms=float(np.sqrt(np.mean([(r['yaw1'] / r['sig1'])**2 for r in sel]))),
                         yaw_z_after_rms=float(np.sqrt(np.mean([(r['yaw_after'] / r['sig_after'])**2 for r in sel]))))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', default='configs/example_sim_wheel_stop.yaml')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('seeds', nargs='+', type=int)
    a = ap.parse_args()
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = [r for rr in ex.map(_job, [(a.config, s) for s in a.seeds]) for r in rr]
    out = dict(config=a.config, summary=summarize(rows), rows=rows)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    main()
