"""Sensor-only startup (coarse alignment) with an explicit refusal protocol.

Replaces the synthetic truth-perturbed warm start (``pipeline.initial_state``) when
``Config.startup == 'sensor'``. Uses only IMU samples, GNSS fixes, the GNSS lever arm and the
sensor noise specifications; never truth.

Protocol (all causal; evaluated at successive valid GNSS epochs):
1. Leveling. Preferred: a static prefix detected from the IMU itself (1 s blocks whose accel
   and gyro sample spread is consistent with white sensor noise and whose mean specific force
   does not drift; >= ``static_min_s``). Roll/pitch from mean specific force; the static gyro
   mean initialises the gyro bias (only when no Earth rate is configured, otherwise Earth rate
   and bias are inseparable without heading). Fallback: a steady straight window while moving
   (GNSS speed change and integrated rotation both small) where mean specific force ~ gravity.
2. Heading. At a GNSS epoch, regress antenna velocity over the trailing ``course_window_s``.
   Accept only with enough fixes, no gaps, speed >= ``min_speed`` and a small fit residual.
   The regression velocity is the mid-window velocity (exact for constant turn rate), so the
   body heading at mid-window is the course (forward-travel / small-slip vehicle model) and it
   is transported to the current epoch with the leveled gyro attitude chain.
3. Velocity = current body heading x (regression speed + integrated forward specific force since
   mid-window); position = current fix - R*lever.
4. Refusal. No leveling interval, implausible tilt, no acceptable course before
   ``deadline_s`` -> status 'refused' with a reason; the caller must not navigate.
The covariance is built from the same physics (GNSS noise incl. correlated part, accel-bias
tilt, slip allowance); nothing is tuned to a scenario seed.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from .geometry import euler_to_rot, skew, so3_exp

DEG = np.pi / 180.0


@dataclass
class StartupConfig:
    block_s: float = 1.0
    static_min_s: float = 2.0
    static_sigma_k: float = 3.0         # block spread threshold in white-noise sigmas
    static_mean_tol: float = 0.05       # m/s^2 allowed block-mean drift (plus noise)
    course_window_s: float = 5.0
    min_fixes: int = 4
    max_fix_gap_s: float = 1.01
    min_speed: float = 3.0              # m/s
    max_window_turn_deg: float = 45.0
    max_residual_k: float = 3.0         # fit residual RMS limit in GNSS sigmas
    max_tilt_deg: float = 20.0
    steady_window_s: float = 10.0
    steady_max_accel: float = 0.3       # m/s^2 bound on GNSS-fitted mean acceleration (+1 sigma)
    steady_max_turn_deg: float = 3.0    # net integrated rotation over the window
    slip_deg: float = 1.0               # heading allowance for slip / mounting
    deadline_s: float = 60.0            # refuse if not initialised this long after start


@dataclass
class StartupResult:
    status: str                          # 'ok' | 'refused'
    reason: str = ''
    t: float | None = None
    k: int | None = None                 # IMU index of the initial state
    R: np.ndarray | None = None
    v: np.ndarray | None = None
    p: np.ndarray | None = None
    bg: np.ndarray | None = None
    P0: np.ndarray | None = None         # nav-frame 15x15 (make_filter convention)
    info: dict = field(default_factory=dict)


def _up_to_rot(up, yaw=0.0):
    up = up / np.linalg.norm(up)
    return euler_to_rot(np.arctan2(up[1], up[2]), -np.arcsin(np.clip(up[0], -1, 1)), yaw)


def _yaw(R):
    return float(np.arctan2(R[1, 0], R[0, 0]))


def _static_bias_walk_time(n, k, dt):
    """Variance / density² of b[k] - mean(b[:n]) for sampled random walk.

    Increments inside the mean have weights 1/n,...,(n-1)/n;
    increments after the window have unit weight. The common first increment
    cancels. This is a marginal variance, not a joint alignment covariance.
    """
    return dt * ((n - 1) * (2 * n - 1) / (6 * n) + k - n + 1)


def detect_static_prefix(t, gyro, accel, dt, accel_sigma, gyro_sigma, cfg: StartupConfig):
    """Length (samples) of the initial static prefix built from whole quiet blocks."""
    n_block = max(2, int(round(cfg.block_s / dt)))
    a_thr = cfg.static_sigma_k * accel_sigma
    g_thr = cfg.static_sigma_k * gyro_sigma
    ref = None
    end = 0
    while end + n_block <= len(t):
        a, g = accel[end:end + n_block], gyro[end:end + n_block]
        if a.std(axis=0).max() > a_thr or g.std(axis=0).max() > g_thr:
            break
        m = a.mean(axis=0)
        if ref is not None and np.linalg.norm(m - ref) > cfg.static_mean_tol + 3 * a_thr / np.sqrt(n_block):
            break
        ref = m if ref is None else ref
        end += n_block
    return end


def _attitude_chain(gyro, bg, dt, k0, k1):
    """C_k = prod exp((w-bg)dt) from k0 (identity) to each k in [k0, k1]."""
    out = np.empty((k1 - k0 + 1, 3, 3))
    C = np.eye(3)
    out[0] = C
    for i, k in enumerate(range(k0, k1)):
        C = C @ so3_exp((gyro[k] - bg) * dt)
        out[i + 1] = C
    return out


def _leveling_mean(accel, gyro, bg, dt, k0, k1, k_anchor):
    """Average specific force in the anchor body, using start-tagged samples.

    This removes attitude-average lag; it does not remove vehicle acceleration
    or accelerometer bias. The caller must still establish a leveling interval.
    Uses the same local, Earth-rate-neglected gyro transport as the startup chain.
    """
    chain = _attitude_chain(gyro, bg, dt, k0, k1)
    common = np.einsum('nij,nj->ni', chain[:-1], accel[k0:k1]).mean(axis=0)
    return chain[k_anchor-k0].T @ common


def _course_fit(tc, ps, sig_h):
    """Linear antenna velocity at the mean epoch and its white-noise scale."""
    vel = tc @ (ps - ps.mean(axis=0)) / (tc @ tc)
    resid = ps - ps.mean(axis=0) - np.outer(tc, vel)
    return vel, resid, sig_h / np.sqrt(tc @ tc)


def sensor_startup(imu, gnss, lever_arm, imu_spec, gnss_spec, cfg: StartupConfig | None = None,
                   earth=None) -> StartupResult:
    """Replay successive GNSS epochs, freezing the first accepted causal decision.

    Quiet-prefix classification depends on where a recording ends. Evaluating
    the entire recording once can therefore change an earlier decision when
    future motion is appended. Each attempt sees only data through its epoch.
    No truth or simulated bias arrays are used to construct the state.
    """
    cfg = StartupConfig() if cfg is None else cfg
    result = StartupResult('refused', 'no acceptable GNSS course before deadline')
    times = np.asarray(imu.t)
    for j in np.flatnonzero(np.asarray(gnss.valid)):
        now = gnss.t[j]
        if now - times[0] > cfg.deadline_s:
            break
        k = int(gnss.idx[j])
        imu_prefix = replace(imu, **{
            name: getattr(imu, name)[:k + 1]
            for name in ('t', 'gyro', 'accel', 'gyro_bias', 'accel_bias')})
        gnss_prefix = replace(gnss, **{
            name: getattr(gnss, name)[:j + 1]
            for name in ('t', 'idx', 'pos', 'valid', 'spoofed')})
        result = _startup_prefix(imu_prefix, gnss_prefix, lever_arm, imu_spec,
                                 gnss_spec, cfg, earth)
        if result.status == 'ok':
            return result
    return result


def _startup_prefix(imu, gnss, lever_arm, imu_spec, gnss_spec, cfg, earth):
    """One alignment attempt on the currently available sensor prefix."""
    cfg = StartupConfig() if cfg is None else cfg
    t, dt = np.asarray(imu.t), float(imu.dt)
    gyro, accel = np.asarray(imu.gyro), np.asarray(imu.accel)
    lever = np.asarray(lever_arm, float)
    g = 9.81 if earth is None else float(-earth['g'][2])
    earth_rate = None if earth is None else earth.get('w_ie')
    d = imu_spec.densities()
    accel_sigma = d['accel'] / np.sqrt(dt)
    gyro_sigma = d['gyro'] / np.sqrt(dt)
    info = {}

    # ---- 1. leveling: static prefix -------------------------------------------------
    n_static = detect_static_prefix(t, gyro, accel, dt, accel_sigma, gyro_sigma, cfg)
    info['static_prefix_s'] = n_static * dt
    bg = np.zeros(3)
    # Retain the conservative startup floors, but never replace a supplied
    # poorer turn-on bias distribution with a smaller, fixed covariance.
    # A static z-rate observation below supersedes only that observed axis.
    bg_sigma = np.full(3, max(40., imu_spec.gyro_bias_sigma) * DEG / 3600)
    # Quiet IMU data cannot distinguish rest from uniform translation. If the
    # quiet prefix consumes every possible course epoch, try the independently
    # GNSS-acceleration-bounded moving-leveling path instead of refusing solely
    # because heading must follow that prefix. Never shorten it and assume rest:
    # sustained acceleration can also have constant, quiet specific force.
    valid_before_deadline = (np.asarray(gnss.valid)
                             & (np.asarray(gnss.t) - t[0] <= cfg.deadline_s))
    # A partial trailing block is not evidence that a quiet interval ended.
    # Otherwise a fix at e.g. 2.5 s would follow the two completed blocks and
    # permit constant acceleration to be mistaken for static gravity.
    n_block = max(2, int(round(cfg.block_s / dt)))
    quiet_prefix_open = n_static + n_block > len(t)
    # Quiet IMU can also be sustained acceleration. Veto a static assumption
    # when the GNSS fixes within that interval independently resolve it.
    # This is a conflict detector, not certification of rest from sparse fixes.
    static_accel_conflict = False
    if n_static:
        selected = (valid_before_deadline
                    & (np.asarray(gnss.idx) < n_static))
        ts = np.asarray(gnss.t)[selected]
        if (len(ts) >= cfg.min_fixes
                and np.all(np.diff(ts) <= cfg.max_fix_gap_s)):
            tc = ts - ts.mean()
            A = np.column_stack([np.ones_like(tc), tc, 0.5 * tc**2])
            coef = np.linalg.lstsq(A, np.asarray(gnss.pos)[selected, :2], rcond=None)[0]
            sig = float(np.hypot(gnss_spec.sigma_h, gnss_spec.mp_sigma))
            lower = np.linalg.norm(coef[2]) - sig * np.sqrt(2 * np.linalg.inv(A.T @ A)[2, 2])
            static_accel_conflict = lower > cfg.steady_max_accel
            info['static_accel_lower_mps2'] = float(lower)
    prefix_consumes_fixes = (np.any(valid_before_deadline)
                            and (quiet_prefix_open
                                 or not np.any(valid_before_deadline
                                               & (np.asarray(gnss.idx) > n_static))))
    if (n_static * dt >= cfg.static_min_s and not prefix_consumes_fixes
            and not static_accel_conflict):
        k_level0, k_level1 = 0, n_static
        info['leveling'] = 'static'
        if earth_rate is None:
            # Yaw rate of a stopped ground vehicle is zero; roll/pitch can still move
            # (suspension, loading, and the simulator's speed-independent pitch/roll
            # oscillation), so only the z-axis static mean is taken as gyro bias.
            bg[2] = gyro[:n_static, 2].mean()
            bg_sigma[2] = d['gyro'] / np.sqrt(n_static * dt)
            info['gyro_bias_init'] = 'static_mean_z'
        else:
            info['gyro_bias_init'] = 'zero (Earth rate configured)'
    else:
        level = _steady_window(t, gyro, dt, gnss, cfg,
                               float(np.hypot(gnss_spec.sigma_h, gnss_spec.mp_sigma)))
        if level is None:
            return StartupResult('refused', 'no static prefix or steady straight window '
                                 'for leveling before deadline', info=info)
        k_level0, k_level1, a_bound = level
        info['leveling'] = 'steady_moving'
        info['steady_accel_bound_mps2'] = float(a_bound)
        info['gyro_bias_init'] = 'zero (no static interval)'
    # Samples are expressed in different body frames, including while a stopped
    # vehicle rocks on its suspension. Transport before averaging and assign the
    # resulting vector to exactly the same anchor used by the attitude chain.
    k_anchor = (k_level0 + k_level1) // 2
    f_mean = _leveling_mean(accel, gyro, bg, dt, k_level0, k_level1, k_anchor)
    up = f_mean / np.linalg.norm(f_mean)
    tilt = np.degrees(np.arccos(np.clip(up[2], -1, 1)))
    info['tilt_deg'] = float(tilt)
    if tilt > cfg.max_tilt_deg:
        return StartupResult('refused', f'implausible leveling tilt {tilt:.1f} deg', info=info)
    # Attitude chain anchored at the middle of the leveling interval (yaw 0 frame).
    R_anchor = _up_to_rot(up)

    # ---- 2. heading from GNSS course ------------------------------------------------
    sig_h = float(np.hypot(gnss_spec.sigma_h, gnss_spec.mp_sigma))
    sig_v = float(np.hypot(gnss_spec.sigma_v, gnss_spec.mp_sigma))
    gt, gp, gv, gi = (np.asarray(gnss.t), np.asarray(gnss.pos), np.asarray(gnss.valid),
                      np.asarray(gnss.idx))
    chain = None
    reasons = {}
    for j in np.flatnonzero(gv & (gi > max(k_level1, 0))):
        # Leveling was established using this prefix. Never backdate a state
        # to a fix preceding the observation that established its validity.
        if j != len(gt) - 1:
            continue
        now = gt[j]
        if now - t[0] > cfg.deadline_s:
            break
        sel = gv & (gt >= now - cfg.course_window_s - 1e-9) & (gt <= now + 1e-9)
        ts, ps = gt[sel], gp[sel]
        if len(ts) < cfg.min_fixes or np.any(np.diff(ts) > cfg.max_fix_gap_s):
            reasons['insufficient_fixes'] = reasons.get('insufficient_fixes', 0) + 1
            continue
        tc = ts - ts.mean()
        vel, resid, sv = _course_fit(tc, ps, sig_h)
        speed = float(np.hypot(vel[0], vel[1]))
        if speed < cfg.min_speed:
            reasons['low_speed'] = reasons.get('low_speed', 0) + 1
            continue
        rms_h = float(np.sqrt(np.mean(np.sum(resid[:, :2]**2, axis=1)) / 2))
        if rms_h > cfg.max_residual_k * sig_h:
            reasons['fit_residual'] = reasons.get('fit_residual', 0) + 1
            continue
        k_now = int(gi[j])
        k_mid = int(round((ts.mean() - t[0]) / dt))
        if chain is None:
            # chain from sample 0 so a course window that starts before the leveling anchor
            # (short static prefix) never indexes backwards; R_base levels it at the anchor
            chain = _attitude_chain(gyro, bg, dt, 0, max(int(gi[np.flatnonzero(gv)[-1]]), k_anchor))
            R_base = R_anchor @ chain[k_anchor].T
        R_mid = R_base @ chain[k_mid]
        R_now0 = R_base @ chain[k_now]
        # integrated rotation over the window
        k_first = int(round((ts[0] - t[0]) / dt))
        turn = np.degrees(abs(_yaw(R_now0) - _yaw(R_base @ chain[k_first])))
        turn = min(turn, 360 - turn)
        if turn > cfg.max_window_turn_deg:
            reasons['turning'] = reasons.get('turning', 0) + 1
            continue
        # antenna -> IMU velocity at mid-window (lever-arm rotation), one fixed-point pass
        w_mid = gyro[k_mid] - bg
        psi = np.arctan2(vel[1], vel[0]) - _yaw(R_mid)
        Rz = lambda a: euler_to_rot(0., 0., a)
        v_imu = vel - Rz(psi) @ R_mid @ np.cross(w_mid, lever)
        psi = np.arctan2(v_imu[1], v_imu[0]) - _yaw(R_mid)
        R_now = Rz(psi) @ R_now0
        # Course fitting measures horizontal speed. Lift it onto the leveled
        # forward axis before transporting body speed; on a grade |v_h|=u*cos(pitch).
        # Keep the noisier GNSS vertical velocity out of the forward estimate.
        forward_projection = float(np.hypot(R_mid[0, 0], R_mid[1, 0]))
        if forward_projection < 1e-6:
            reasons['vertical_forward_axis'] = reasons.get('vertical_forward_axis', 0) + 1
            continue
        forward_speed = float(np.hypot(v_imu[0], v_imu[1])) / forward_projection
        u = forward_speed
        for k in range(k_mid, k_now):
            Rk = Rz(psi) @ R_base @ chain[k]
            a_nav = Rk @ accel[k] + np.array([0., 0., -g])
            u += float(a_nav @ Rk[:, 0]) * dt
        v_now = R_now @ np.array([u, 0., 0.])
        p_now = gp[j] - R_now @ lever
        # ---- 3. covariance from the same physics ----
        span = (k_now - k_mid) * dt
        ab = imu_spec.accel_bias_sigma * 1e-3 * 9.81
        # unmodelled vehicle acceleration during a moving leveling window tilts 'up' by a/g
        a_lvl = info.get('steady_accel_bound_mps2', 0.0)
        sig_tilt = np.sqrt((ab / g)**2 + (0.2 * DEG)**2 + (a_lvl / g)**2)
        sig_yaw = np.sqrt((sv / speed)**2 + (cfg.slip_deg * DEG)**2
                          + (bg_sigma[2] * (k_now - k_mid) * dt)**2)
        sig_vel = np.sqrt((sv / forward_projection)**2 + (ab * span)**2
                          + (forward_speed * cfg.slip_deg * DEG)**2)
        P0 = np.zeros((15, 15))
        P0[0:3, 0:3] = np.diag([sig_tilt, sig_tilt, sig_yaw])**2
        P0[3:6, 3:6] = np.eye(3) * sig_vel**2
        P0[6:9, 6:9] = np.diag([sig_h, sig_h, sig_v])**2
        # Bias priors precede sample zero (simulate_imu draws a walk increment
        # there). Carry diffusion through the accepted startup sample. For an
        # observed static z-rate mean, use mean-to-current diffusion instead:
        # the turn-on bias cancels, but subsequent random walk does not.
        bias_age = (k_now + 1) * dt
        bg_var = bg_sigma**2 + d['gyro_bias_rw']**2 * bias_age
        if info['gyro_bias_init'] == 'static_mean_z':
            bg_var[2] = (bg_sigma[2]**2 + d['gyro_bias_rw']**2
                         * _static_bias_walk_time(n_static, k_now, dt))
        P0[9:12, 9:12] = np.diag(bg_var)
        ba_var = ((max(8., imu_spec.accel_bias_sigma) * 1e-3 * 9.81)**2
                  + d['accel_bias_rw']**2 * bias_age)
        P0[12:15, 12:15] = np.eye(3) * ba_var
        # v_now = R_now * [u, 0, 0]: a common nav attitude perturbation
        # rotates the velocity too, dv = -skew(v_now)*dtheta + dv_residual.
        # sig_vel retains the conservative independent residual (including
        # slip); it is not the full marginal velocity uncertainty. Omitting
        # this transport invents body-velocity uncertainty from a common
        # rotation and loses the attitude/velocity/position cross blocks.
        # The position noise above belongs to the antenna fix. For physical
        # true-minus-estimate nav errors, p = antenna - R*lever gives
        # dp = dantenna + skew(R*lever)*dtheta. Transport the joint prior,
        # including the attitude/position correlation, before make_filter
        # converts it to its own error coordinates. Course/fix and alignment
        # correlations absent from the source prior remain an approximation.
        state_transport = np.eye(15)
        state_transport[3:6, :3] = -skew(v_now)
        state_transport[6:9, :3] = skew(R_now @ lever)
        P0 = state_transport @ P0 @ state_transport.T
        info.update(course_epoch_s=float(now), window_fixes=int(len(ts)),
                    regression_speed_mps=speed, window_turn_deg=float(turn),
                    fit_rms_m=rms_h, skipped=reasons,
                    sigma_yaw_deg=float(np.degrees(sig_yaw)))
        return StartupResult('ok', '', float(now), k_now, R_now, v_now, p_now, bg, P0, info)
    info['skipped'] = reasons
    return StartupResult('refused', 'no acceptable GNSS course before deadline', info=info)


def _steady_window(t, gyro, dt, gnss, cfg, sig):
    """First moving window that is straight with small mean acceleration.

    Mean specific force equals gravity + mean vehicle acceleration, so leveling error is about
    a/g. The horizontal acceleration is bounded with a quadratic GNSS fit (estimate + 1 sigma),
    qualified by a sensor-scale residual check. Higher-order motion can have a zero quadratic
    coefficient despite nonzero mean physical acceleration; the coefficient alone is insufficient.
    The net rotation is the norm of the integrated gyro vector (oscillation cancels, a turn
    does not). Returns (k0, k1, accel_bound) or None.
    """
    gt, gp, gv = np.asarray(gnss.t), np.asarray(gnss.pos), np.asarray(gnss.valid)
    W = cfg.steady_window_s
    for j in np.flatnonzero(gv):
        now = gt[j]
        if now - t[0] > cfg.deadline_s:
            return None
        sel = gv & (gt >= now - W - 1e-9) & (gt <= now + 1e-9)
        ts, ps = gt[sel], gp[sel]
        if (len(ts) < 2 * cfg.min_fixes or ts[-1] - ts[0] < W - 1e-6
                or np.any(np.diff(ts) > cfg.max_fix_gap_s)):
            continue
        tc = ts - ts.mean()
        A = np.column_stack([np.ones_like(tc), tc, 0.5 * tc**2])
        coef, *_ = np.linalg.lstsq(A, ps[:, :2], rcond=None)
        residual = ps[:, :2] - A @ coef
        rms_h = float(np.sqrt(np.mean(np.sum(residual**2, axis=1)) / 2))
        if rms_h > cfg.max_residual_k * sig:
            continue
        speed = np.hypot(*coef[1])
        if speed < cfg.min_speed:
            continue
        cov = np.linalg.inv(A.T @ A)
        a_bound = float(np.linalg.norm(coef[2]) + sig * np.sqrt(2 * cov[2, 2]))
        k0 = int(round((ts[0] - t[0]) / dt))
        k1 = int(round((now - t[0]) / dt))
        turn = np.degrees(np.linalg.norm(gyro[k0:k1].sum(axis=0) * dt))
        if a_bound < cfg.steady_max_accel and turn < cfg.steady_max_turn_deg:
            return k0, k1, a_bound
    return None
