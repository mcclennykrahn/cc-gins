"""Unpromoted sensor-only acceleration-compensated moving leveling experiment.

Fixed straight, forward-travel vehicle assumption; no truth or future samples
enter startup. GNSS quadratic tangential acceleration is removed from body-x
specific force. Grade, slip, variable acceleration and antenna rotation remain
model errors. This is an availability trial, not calibrated alignment.
"""
import argparse
from contextlib import contextmanager
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

import ccgins.startup as startup
from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, consistency_budget


def compensated_window(t, gyro, dt, gnss, cfg, sig):
    """First qualified completed GNSS window; return fit and its uncertainty."""
    gt, gp, valid = map(np.asarray, (gnss.t, gnss.pos, gnss.valid))
    for j in np.flatnonzero(valid):
        now = gt[j]
        if now - t[0] > cfg.deadline_s:
            break
        sel = valid & (gt >= now-cfg.steady_window_s-1e-9) & (gt <= now+1e-9)
        ts, ps = gt[sel], gp[sel, :2]
        if (len(ts) < 2*cfg.min_fixes or ts[-1]-ts[0] < cfg.steady_window_s-1e-6
                or np.any(np.diff(ts) > cfg.max_fix_gap_s)):
            continue
        tc = ts-ts.mean()
        A = np.column_stack([np.ones_like(tc), tc, .5*tc**2])
        coef = np.linalg.lstsq(A, ps, rcond=None)[0]
        speed = np.linalg.norm(coef[1])
        residual = np.sqrt(np.mean((ps-A@coef)**2))
        sigma_a = sig*np.sqrt(2*np.linalg.inv(A.T@A)[2, 2])
        k0 = int(round((ts[0]-t[0])/dt))
        k1 = int(round((now-t[0])/dt))
        # Path length bounds rotation even if opposite turns cancel.
        turn = np.degrees(np.linalg.norm(gyro[k0:k1], axis=1).sum()*dt)
        if (speed >= cfg.min_speed and residual <= cfg.max_residual_k*sig
                and np.linalg.norm(coef[2])+sigma_a <= 2.
                and turn < cfg.steady_max_turn_deg):
            tangential = float(coef[2] @ coef[1] / speed)
            return k0, k1, float(sigma_a), tangential
    return None


@contextmanager
def compensation():
    """Scope experimental hooks to one replay, restoring production methods."""
    original_mean = startup._leveling_mean
    selected = {}

    def window(t, gyro, dt, gnss, cfg, sig):
        result = compensated_window(t, gyro, dt, gnss, cfg, sig)
        selected.clear()
        if result is None:
            return None
        k0, k1, uncertainty, acceleration = result
        selected[k0, k1] = acceleration
        return k0, k1, uncertainty

    def mean(accel, gyro, bg, dt, k0, k1, anchor):
        f = original_mean(accel, gyro, bg, dt, k0, k1, anchor)
        return f - np.array([selected.pop((k0, k1), 0.), 0., 0.])

    with patch.object(startup, '_steady_window', window), patch.object(startup, '_leveling_mean', mean):
        yield


def crop_inputs(truth, imu, gnss, start_s):
    """Changed recording scenario: retain absolute epochs and physical draws."""
    k = int(np.searchsorted(truth.t, start_s))
    if k >= len(truth.t) or truth.t[k] != start_s:
        raise ValueError('recording start must be on the truth grid')
    truth = replace(truth, **{name: getattr(truth, name)[k:] for name in
        ('t', 'R', 'v', 'p', 'v_body', 'gyro', 'accel')})
    imu = replace(imu, **{name: getattr(imu, name)[k:] for name in
        ('t', 'gyro', 'accel', 'gyro_bias', 'accel_bias')})
    keep = gnss.idx >= k
    gnss = replace(gnss, **{name: getattr(gnss, name)[keep] for name in
        ('t', 'idx', 'pos', 'valid', 'spoofed')},
        sigma_ep=None if gnss.sigma_ep is None else gnss.sigma_ep[keep])
    gnss = replace(gnss, idx=gnss.idx-k)
    return truth, imu, gnss


def experiment(raw, seed, out, recording_start=0.):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    if recording_start:
        truth, imu, gnss = crop_inputs(truth, imu, gnss, recording_start)
    cfg = _filter_config(raw)
    cfg.startup = 'sensor'
    logs, row = {}, dict(seed=seed)
    for arm in ('native', 'compensated'):
        if arm == 'native':
            log = run(truth, imu, gnss, spec, gs, cfg)
        else:
            with compensation():
                log = run(truth, imu, gnss, spec, gs, cfg)
        logs[arm] = log
        r = dict(startup=log.extra['startup'], timely=bool(len(log.t) and log.extra['startup']['t'] < 30.))
        if len(log.t) and log.t[-1] >= 30.:
            e = log.p_est-log.p_true
            r.update(segments=budget(log.t, e, gs.outages, 30., scenario_end=180.),
                     consistency=consistency_budget(log.t, e, log.P_pos, gs.outages, 30., scenario_end=180.))
            np.savez_compressed(out/f'{arm}_{seed}.npz', t=log.t, error=e, P=log.P_pos)
        row[arm] = r
    common, ia, ib = np.intersect1d(logs['native'].t, logs['compensated'].t, return_indices=True)
    if len(common) and common[-1] >= 30.:
        row['paired_common'] = {arm: budget(common, logs[arm].p_est[idx]-logs[arm].p_true[idx],
            gs.outages, 30., scenario_end=180.) for arm, idx in [('native', ia), ('compensated', ib)]}
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--recording-start', type=float, default=0.)
    ap.add_argument('--seeds', nargs='+', type=int, required=True)
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('distinct seeds required')
    raw = load_config('configs/example_sim.yaml')
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(config=raw, scope=__doc__, production_changed=False, promoted=False, recording_start_s=args.recording_start, rows=[])
    for seed in args.seeds:
        row = experiment(raw, seed, args.out, args.recording_start)
        result['rows'].append(row)
        (args.out/'startup.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, [(a, row[a]['startup']['status'], row[a]['startup']['t']) for a in ('native', 'compensated')], flush=True)


if __name__ == '__main__':
    main()
