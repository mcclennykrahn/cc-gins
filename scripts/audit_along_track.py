"""Along-track error budget at long-outage entry (diagnostic only; truth never feeds the filter).

For each seed the production pipeline is run once with covariance logging. The logged
posterior state at the entry of each outage is then replayed through the same IMU samples
and the same fixed lateral/vertical NHC updates as ``ccgins.pipeline.run``. The unmodified
replay must reproduce the production trace; counterfactual replays substitute individual
truth components at outage entry (forward speed, forward accel bias, heading, ...) to
apportion the along-track outage error. Counterfactuals are oracle diagnostics, never a
deployable result.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import InEKF, NoiseParams
from ccgins.geometry import so3_exp
from ccgins.learning import WINDOW
from ccgins.pipeline import run
from ccgins.timing import outage_end

AXES = ('rot', 'vel', 'pos', 'bg', 'ba')


def heading_axes(R):
    """Unit horizontal forward / left axes of body-to-nav rotations (N,3,3)."""
    fwd = R[..., :2, 0]
    fwd = fwd / np.linalg.norm(fwd, axis=-1, keepdims=True)
    left = np.stack([-fwd[..., 1], fwd[..., 0]], axis=-1)
    return fwd, left


def decompose(error_h, R_true):
    fwd, left = heading_axes(R_true)
    return np.sum(error_h * fwd, axis=-1), np.sum(error_h * left, axis=-1)


def yaw_of(R):
    return np.arctan2(R[1, 0], R[0, 0])


def replay(state, imu, truth, k0, k1, noise, cfg, nhc_var):
    """Propagate from IMU index k0 to k1 with production NHC cadence; log every 10th sample."""
    R, v, p, bg, ba, P = state
    F = InEKF(R, v, p, P, noise, bg, ba)
    dt = truth.dt
    out_t, out_p = [], []
    for k in range(k0, k1):
        F.propagate(imu.gyro[k], imu.accel[k], dt)
        kk = k + 1
        if cfg.pseudo == 'nhc' and kk % cfg.pseudo_every == 0 and kk >= WINDOW:
            h, H = F.body_vel_model((1, 2))
            F.update(-h, H, np.diag(nhc_var))
        if kk % 10 == 0:
            out_t.append(truth.t[kk])
            out_p.append(F.p.copy())
    return np.array(out_t), np.array(out_p)


def scores(t, p_est, truth, idx):
    err = p_est - truth.p[idx]
    along, cross = decompose(err[:, :2], truth.R[idx])
    h = np.hypot(err[:, 0], err[:, 1])
    rms = lambda x: float(np.sqrt(np.mean(np.square(x))))
    return dict(h_rmse=rms(h), along_rmse=rms(along), cross_rmse=rms(cross),
                h_end=float(h[-1]), along_end=float(along[-1]), cross_end=float(cross[-1]),
                h_max=float(h.max()))


def substitute(state, truth, imu, k, what):
    R, v, p, bg, ba, P = (np.array(x, float) for x in state)
    if 'yaw' in what:
        dyaw = yaw_of(truth.R[k]) - yaw_of(R)
        dR = so3_exp(np.array([0., 0., np.arctan2(np.sin(dyaw), np.cos(dyaw))]))
        R, v = dR @ R, dR @ v
    if 'tilt' in what:
        # Keep estimated heading, take true roll/pitch: R_new = Rz(yaw_est) * (Rz(yaw_t)^T R_t)
        yt, ye = yaw_of(truth.R[k]), yaw_of(R)
        Rz = lambda a: so3_exp(np.array([0., 0., a]))
        vb = R.T @ v
        R = Rz(ye) @ Rz(yt).T @ truth.R[k]
        v = R @ vb
    if 'fwd_speed' in what:
        vb = R.T @ v
        vb[0] = truth.v_body[k, 0]
        v = R @ vb
    if 'vel' in what:
        v = truth.v[k].copy()
    if 'ba_x' in what:
        ba[0] = imu.accel_bias[k, 0]
    if 'ba' in what:
        ba = imu.accel_bias[k].copy()
    if 'bg' in what:
        bg = imu.gyro_bias[k].copy()
    if 'pos' in what:
        p = truth.p[k].copy()
    return R, v, p, bg, ba, P


COUNTERFACTUALS = [
    ('none', ()),
    ('pos', ('pos',)),
    ('fwd_speed', ('fwd_speed',)),
    ('vel', ('vel',)),
    ('ba_x', ('ba_x',)),
    ('ba', ('ba',)),
    ('bg', ('bg',)),
    ('yaw', ('yaw',)),
    ('tilt', ('tilt',)),
    ('fwd_speed+ba_x', ('fwd_speed', 'ba_x')),
    ('vel+ba+bg+att', ('yaw', 'tilt', 'vel', 'ba', 'bg')),
    ('all', ('yaw', 'tilt', 'vel', 'ba', 'bg', 'pos')),
]


def entry_state_errors(log, i, truth, imu, k):
    P = np.asarray(log.extra['covariance'][i])[:15, :15]  # core block (aux states: see analyse)
    R = log.extra['rotation_est'][i]
    b = log.extra['bias_est'][i]
    v = log.v_est[i]
    fwd_axis = truth.R[k][:, 0]
    vb_est, vb_true = R.T @ v, truth.v_body[k]
    # 1-sigma of body-forward speed from the invariant covariance: v_err ~ xi_v - v^ xi_R
    J = np.zeros((3, 15)); J[:, 3:6] = np.eye(3)
    from ccgins.geometry import skew
    J[:, 0:3] = -skew(v)
    Pv = J @ P @ J.T
    fwd_n = R[:, 0]
    return dict(
        fwd_speed_err=float(vb_est[0] - vb_true[0]),
        fwd_speed_sigma=float(np.sqrt(fwd_n @ Pv @ fwd_n)),
        true_fwd_speed=float(vb_true[0]),
        ba_err=(b[3:] - imu.accel_bias[k]).tolist(),
        ba_sigma=np.sqrt(np.diag(P)[12:15]).tolist(),
        bg_err_degph=((b[:3] - imu.gyro_bias[k]) * 180 / np.pi * 3600).tolist(),
        bg_sigma_degph=(np.sqrt(np.diag(P)[9:12]) * 180 / np.pi * 3600).tolist(),
        yaw_err_deg=float(np.degrees(np.angle(np.exp(1j * (yaw_of(R) - yaw_of(truth.R[k])))))),
        yaw_sigma_deg=float(np.degrees(np.sqrt(P[2, 2]))),
        tilt_err_deg=np.degrees(np.r_[(truth.R[k].T @ R)[2, 1], -(truth.R[k].T @ R)[2, 0]]).tolist(),
        fwd_axis_check=float(fwd_axis @ R[:, 0]),
    )


def analyse(raw, seed, cfg_override=None):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = cfg_override if cfg_override is not None else _filter_config(raw)
    log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
    noise = NoiseParams.from_spec(spec, dt=truth.dt)
    nhc_var = cfg.nhc_variances()
    t_start = raw['metrics']['t_start']
    rows = []
    for start, dur in gs.outages:
        end = outage_end(start, dur)
        i0 = int(np.flatnonzero(np.isclose(log.t, start))[0])
        k0 = int(round((start - truth.t[0]) / truth.dt))
        k1 = min(int(round((end - truth.t[0]) / truth.dt)), len(truth.t) - 1)
        state = (log.extra['rotation_est'][i0], log.v_est[i0], log.p_est[i0],
                 log.extra['bias_est'][i0][:3], log.extra['bias_est'][i0][3:],
                 # Core 15x15 marginal. Colored-GNSS states only enter GNSS updates, none of
                 # which occur inside an outage, and NHC Jacobians are zero on them, so the
                 # core trajectory (and gains) of the replay are unchanged by dropping them.
                 np.asarray(log.extra['covariance'][i0])[:15, :15])
        mask = (log.t > start) & (log.t < end)  # replayed epochs strictly inside the window
        idx_prod = np.flatnonzero(mask)
        row = dict(outage=[start, end], entry=entry_state_errors(log, i0, truth, imu, k0))
        prod_idx = np.round((log.t[idx_prod] - truth.t[0]) / truth.dt).astype(int)
        row['production'] = scores(log.t[idx_prod], log.p_est[idx_prod], truth, prod_idx)
        cf = {}
        for name, what in COUNTERFACTUALS:
            tt, pp = replay(substitute(state, truth, imu, k0, what), imu, truth, k0, k1 - 1,
                            noise, cfg, nhc_var)
            sel = (tt > start) & (tt < end)
            k_idx = np.round((tt[sel] - truth.t[0]) / truth.dt).astype(int)
            if name == 'none':
                row['replay_max_abs_diff_m'] = float(np.max(np.abs(pp[sel] - log.p_est[idx_prod])))
            cf[name] = scores(tt[sel], pp[sel], truth, k_idx)
        row['counterfactual'] = cf
        rows.append(row)
    return dict(seed=seed, rows=rows, t_start=t_start)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', default='configs/example_sim_white.yaml')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('seeds', nargs='+', type=int)
    a = ap.parse_args()
    raw = load_config(a.config)
    result = dict(config=a.config, rows=[analyse(raw, s) for s in a.seeds])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=1) + '\n')


if __name__ == '__main__':
    main()
