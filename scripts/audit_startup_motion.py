"""Posthoc startup information diagnosis; truth never changes acceptance or state.

Compare identical sampled-time regressions of observed and noiseless antenna
positions, rather than confusing an instantaneous vehicle speed with fit speed.
Heading comparisons are at the mean fix epoch, not the trailing endpoint.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, load_config
from ccgins.startup import StartupConfig, _course_fit, sensor_startup


def diagnose(truth, imu, gnss, spec, gs):
    cfg = StartupConfig()
    # Freeze the real sensor-only decision before consulting truth diagnostics.
    decision = sensor_startup(imu, gnss, gs.lever_arm, spec, gs, cfg)
    antenna = truth.p[gnss.idx] + np.einsum('nij,j->ni', truth.R[gnss.idx], gs.lever_arm)
    sigma = float(np.hypot(gs.sigma_h, gs.mp_sigma))
    records = []
    for j in np.flatnonzero(gnss.valid & (gnss.t <= cfg.deadline_s + imu.t[0])):
        now = gnss.t[j]
        sel = gnss.valid & (gnss.t >= now-cfg.course_window_s-1e-9) & (gnss.t <= now+1e-9)
        ts = gnss.t[sel]
        if len(ts) < cfg.min_fixes or np.any(np.diff(ts) > cfg.max_fix_gap_s):
            continue
        tc = ts-ts.mean()
        measured = _course_fit(tc, gnss.pos[sel], sigma)[0]
        ideal = _course_fit(tc, antenna[sel], sigma)[0]
        k_mid = int(round((ts.mean()-imu.t[0])/imu.dt))
        observed_speed = float(np.linalg.norm(measured[:2]))
        ideal_speed = float(np.linalg.norm(ideal[:2]))
        yaw = np.arctan2(truth.R[k_mid, 1, 0], truth.R[k_mid, 0, 0])
        delta = np.arctan2(measured[1], measured[0])-yaw
        records.append(dict(
            time_s=float(now), mean_fix_time_s=float(ts.mean()),
            truth_heading_epoch_s=float(truth.t[k_mid]), n_fixes=len(ts),
            observed_fit_speed_mps=observed_speed, noiseless_fit_speed_mps=ideal_speed,
            truth_mid_forward_speed_mps=float(truth.v_body[k_mid, 0]),
            observed_passes_speed_gate=observed_speed >= cfg.min_speed,
            noiseless_passes_speed_gate=ideal_speed >= cfg.min_speed,
            course_minus_truth_heading_deg=float(np.degrees(np.arctan2(np.sin(delta), np.cos(delta)))),
            velocity_noise_error_mps=float(np.linalg.norm((measured-ideal)[:2]))))
    return dict(startup=dict(status=decision.status, t=decision.t, reason=decision.reason,
                             info=decision.info),
                warning='Speed-gate diagnostic only; no leveling/turn/full acceptance inferred. '
                        'Course is antenna course, not lever-corrected body heading. '
                        'All eligible windows through deadline included even after startup.',
                windows=records)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999801, 999802, 169003, 169004])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, truth_used_for='posthoc evaluation only', production_changed=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        row = dict(seed=seed, **diagnose(truth, imu, gnss, spec, gs))
        result['rows'].append(row)
        (args.out/'motion.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, row['startup']['status'], row['startup']['t'], flush=True)


if __name__ == '__main__':
    main()
