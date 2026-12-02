"""Offline pre-gap yaw excitation experiment; no production filter changes."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.geometry import so3_exp, so3_log
from ccgins.pipeline import run
from ccgins.sim import G_NAV, simulate_imu, simulate_gnss
from scripts.audit_scheme import budget, heading_budget, time_bins, consistency_budget
from scripts.audit_exposure import exposure_budget


def corrected_force_error(R_true, R_est, force_true, bias_error):
    """Debiased, noiseless acceleration error projected into true body axes.

    Gravity cancels in navigation axes. bias_error is estimate minus truth.
    """
    return R_true.T @ R_est @ (force_true - bias_error) - force_true


def excite(truth):
    """Preserve body speeds, add three windowed yaw cycles before the final gap.

    Re-invert the default flat ENU mechanization; this diagnostic intentionally
    does not support Earth-enabled scenarios. Outage rotations/velocities match
    native; accumulated position offsets reflect the changed pre-gap route.
    """
    x = np.clip((truth.t - 90.) / 30., 0., 1.)
    angle = .25 * np.sin(np.pi*x)**4 * np.sin(6*np.pi*x)
    angle[(truth.t <= 90.) | (truth.t >= 120.)] = 0.
    R = np.stack([so3_exp(np.array([0., 0., a])) @ r
                  for a, r in zip(angle, truth.R)])
    v = np.einsum('nij,nj->ni', R, truth.v_body)
    dt = truth.dt
    a = np.diff(v, axis=0) / dt
    p = np.zeros_like(truth.p)
    p[0] = truth.p[0]
    p[1:] = p[0] + np.cumsum((v[:-1]+v[1:]) * (.5*dt), axis=0)
    accel = np.empty_like(truth.accel)
    accel[:-1] = np.einsum('nji,nj->ni', R[:-1], a-G_NAV)
    gyro = np.empty_like(truth.gyro)
    gyro[:-1] = np.stack([so3_log(r.T @ s)/dt for r, s in zip(R[:-1], R[1:])])
    gyro[-1], accel[-1] = gyro[-2], accel[-2]
    return replace(truth, R=R, v=v, p=p, gyro=gyro, accel=accel)


def experiment(raw, seed, intervention=excite, variant_name="pregap_yaw"):
    native, _, _, spec, gs = _build_inputs(raw, seed_override=seed)
    if not np.array_equal(native.t[[0, -1]], [0., 180.]):
        raise ValueError("maneuver study requires the frozen 180 second scenario")
    cfg = _filter_config(raw)
    earth = cfg.earth_model()
    if earth is not None and (earth['w_ie'] is not None or not np.array_equal(earth['g'], G_NAV)):
        raise ValueError('flat default Earth model required')
    if cfg.filter != 'inekf' or cfg.monitor != 'none':
        raise ValueError('single unmonitored InEKF required')
    rows = []
    for variant, truth in [('native', native), (variant_name, intervention(native))]:
        imu, gnss = simulate_imu(truth, spec, seed), simulate_gnss(truth, gs, seed)
        log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        idx = np.searchsorted(truth.t, log.t)
        np.testing.assert_array_equal(log.t, truth.t[idx])
        e = log.p_est-log.p_true
        entries = []
        for start, _ in gs.outages:
            i = int(np.flatnonzero(log.t == start)[0]); k = int(idx[i])
            Rhat = log.extra['rotation_est'][i]
            # Body-frame attitude discrepancy is descriptive, not invariant P coordinates.
            rot = so3_log(truth.R[k].T @ Rhat)
            ba = log.extra['bias_est'][i, 3:] - imu.accel_bias[k]
            P = log.extra['covariance'][i]
            # Native rotation error is nav-frame; biases are additive body-frame.
            Ctt = Rhat.T @ P[:3, :3] @ Rhat
            Ctb = Rhat.T @ P[:3, 12:15]
            corr = Ctb / np.sqrt(np.outer(np.diag(Ctt), np.diag(P[12:15, 12:15])))
            entries.append(dict(start=start, attitude_error_body_rad=rot.tolist(),
                accel_bias_error_body=ba.tolist(),
                accel_bias_sigma=np.sqrt(np.diag(P)[12:15]).tolist(),
                attitude_sigma_body_rad=np.sqrt(np.diag(Ctt)).tolist(),
                attitude_accel_bias_correlation=corr.tolist(),
                forward_velocity_error=float((Rhat.T @ log.v_est[i])[0]-truth.v_body[k, 0]),
                corrected_specific_force_error_true_body=corrected_force_error(
                    truth.R[k], Rhat, truth.accel[k], ba).tolist()))
        pre = (truth.t >= 90.) & (truth.t < 120.)
        acc = np.diff(truth.v, axis=0)/truth.dt
        rows.append(dict(seed=seed, variant=variant,
            segments=budget(log.t, e, gs.outages, 30., scenario_end=truth.t[-1]),
            heading_error=heading_budget(log.t, e, truth.R[idx], gs.outages, 30., scenario_end=truth.t[-1]),
            bins=time_bins(log.t, e, 30., truth.t[-1]), entries=entries,
            consistency=consistency_budget(log.t, e, log.P_pos, gs.outages, 30., scenario_end=truth.t[-1]),
            exposure=exposure_budget(truth.t, truth.p, gs.outages, 30.),
            pregap_peak_acceleration=float(np.linalg.norm(acc[pre[:-1]], axis=1).max()),
            pregap_peak_yaw_rate=float(np.abs(truth.gyro[pre, 2]).max())))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 998401, 998402])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(config=load_config('configs/example_sim.yaml'), production_changed=False,
        intervention='0.25*sin(pi*x)^4*sin(6*pi*x) yaw radians, x=(t-90)/30; unchanged body speed/slip/heave',
        scoring='t>=30; IMU origin; online posterior; half-open outages; terminal available separately',
        rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(result['config'], seed))
        (args.out/'maneuver.json').write_text(json.dumps(result, indent=2)+'\n')
        print(seed, [(r['variant'], r['segments']['outage_120_180']['rmse_h'])
                     for r in result['rows'] if r['seed'] == seed], flush=True)


if __name__ == '__main__':
    main()
