"""End-to-end GNSS/INS pipeline: IMU propagation, GNSS update, motion pseudo-measurements,
ACI calibration, integrity monitoring."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from scipy.stats import chi2

from .aci import ACICalibrator, GNSSACICalibrator
from .adaptive import AdaptiveR
from .filters import NoiseParams, make_filter
from .geometry import euler_to_rot
from .integrity import Cusum, GuardReferenceHealth, dr_statistic
from .learning import WINDOW
from .sim import DEG
from .timing import aci_outage_time
from .range_coupling import BaselineRangeCoupler
from .zupt import AdaptiveZeroVelocity, zupt_update, zaru_update, mounted_odometry_update, OdometryStopGuard, gnss_cluster_stationary


@dataclass
class Config:
    filter: str = "inekf"            # eskf | inekf
    pseudo: str = "none"             # none | nhc | learned_nhc | learned_vel | hybrid
    # hybrid: NHC (fixed sigma) for lateral/vertical + learned forward speed (corr-inflated, ACI-
    # calibrated); forward channel dropped (fallback to pure NHC) when its calibrated std exceeds
    # hybrid_max_std.
    hybrid_max_std: float = 1e9
    hybrid_max_kappa: float = 1e9    # fallback to NHC when ACI scale kappa (forward) exceeds this
    # bias monitor (v3): while GNSS is healthy, test the windowed MEAN of the forward residual
    # (learned speed - GNSS-constrained filter speed) against its correlation-aware std
    # sqrt(mean(var) * n_eff / W). |z| > hybrid_bias_z -> drop the forward channel (latched,
    # re-enabled below hybrid_bias_z/2; frozen during outages). ACI only rescales variance and
    # cannot see a bias that the inflated variance already "covers"; this test can. 0 = off.
    hybrid_bias_z: float = 0.0
    hybrid_bias_window: int = 100     # pseudo-measurement epochs (10 Hz -> 10 s)
    hybrid_bias_min: int = 30         # need this many residuals before trusting the forward channel
    hybrid_bias_latch: bool = False   # once a bias is detected, never re-enable the forward channel
    nhc_sigma: float = 0.1           # m/s, fixed NHC
    nhc_vertical_sigma: float | None = None  # m/s; None uses nhc_sigma for both channels
    pseudo_every: int = 10           # IMU samples (10 Hz)
    corr_scale: tuple | None = None  # per-channel variance inflation for temporally correlated errors (n_eff)
    aci: bool = False
    aci_alpha: float = 0.05
    aci_gamma: float = 0.01
    aci_window: int = 300
    aci_beta: float = 2.0             # chosen on VAL seeds (sweep 0.5/2/5/10, small effect)
    aci_t_ref: float = 60.0
    gnss_aci: bool = False  # joint vector NIS scale; opt-in, next-fix application
    gnss_gate: float = float(chi2.ppf(0.999, 3))
    max_consecutive_rejects: int = 5
    monitor: str = "none"            # none | single | dual
    cusum_k: float = 3.0
    cusum_h: float = 50.0
    recovery_epochs: int = 0       # 0 preserves permanent historical latch
    recovery_q: float = 3.0        # heuristic agreement threshold, not FA calibration
    # opt-in whole-DR-interval guard-reference health (ccgins.integrity). When a
    # scheduled reset interval contains any rejected/forced/stale/missing/nonfinite
    # or alarm/recovery epoch, the interval stays unhealthy: bias-monitor/ACI
    # reference updates are held, learned forward aiding falls back to fixed NHC,
    # and DR is not reseeded until the next scheduled boundary opens a new interval.
    # False preserves every historical default exactly.
    guard_ref_health: bool = False
    guard_ref_max_age: float = 1.5
    dr_reset_period: float = 30.0
    # opt-in: what forward-velocity aiding the dual-monitor guard B dead-reckons with.
    # "shared" (default, historical) feeds B the same learned forward channel as A;
    # "nhc" gives B only the fixed lateral/vertical NHC, so the integrity reference
    # does not inherit the learned channel's time-correlated (unmodelled) error.
    guard_forward: str = "shared"
    # opt-in: seconds after the navigation start before the CUSUM accumulates (q is still
    # logged). 0 = historical (accumulate from the first fix). Prevents the warm-up
    # convergence transient from pre-loading g; with g >= cusum_h/4 the guard is never
    # reseeded, so a stale DR guard can then latch a false alarm on a clean run.
    monitor_arm_s: float = 0.0
    # Experimental (opt-in, default off). Extra white accel process noise on the GUARD
    # filter B only, with density g * deg2rad(guard_pitch_leak_deg). Intended to cover
    # gravity leak from a pitch error that P_att may understate. None = off.
    guard_pitch_leak_deg: float | None = None
    # Experimental (opt-in, default off). After |along-track accel of B| exceeds
    # guard_accel_hold_thresh (m/s^2), CUSUM does not accumulate for this many seconds
    # (q is still logged). 0 = off.
    guard_accel_hold_s: float = 0.0
    guard_accel_hold_thresh: float = 0.5
    # Experimental (opt-in, default off): make the guard's copied covariance conservative when it
    # is (re)seeded from A. guard_reseed_inflate c >= 1 scales the attitude+velocity blocks by
    # congruence (P' = S P S, S = diag(sqrt(c) on rot,vel; 1 elsewhere), cross terms kept PSD).
    # guard_reseed_vel_sigma adds this std (m/s) to every velocity component (additive variance).
    guard_reseed_inflate: float = 1.0
    guard_reseed_vel_sigma: float = 0.0
    # If True, guard_reseed_inflate also scales the position block (P' = c*P on the whole nav 9x9
    # block, a Loewner-larger covariance); if False the cross terms with position are only
    # scaled by sqrt(c) (not a Loewner increase).
    guard_reseed_inflate_pos: bool = False
    # Experimental (opt-in, default off): ZUPT the guard only, confirmed by a
    # GNSS position cluster (see gnss_cluster_stationary). The default two-epoch
    # zupt_require_gnss_stop test is not used for this path (it cannot fire with
    # 1 m GNSS). After an accepted guard ZUPT, skip reseeding B from A for
    # guard_zupt_reseed_hold_s seconds so a later copy does not undo the ZUPT.
    guard_zupt: bool = False
    guard_zupt_cluster_s: float = 0.0
    guard_zupt_cluster_rms: float = 3.0
    guard_zupt_reseed_hold_s: float = 0.0
    exclude_on_alarm: bool = True
    init_seed: int = 0
    # real data: use the receiver's per-epoch std (GnssData.sigma_ep) floored at gnss_sigma_floor
    use_epoch_sigma: bool = False
    # opt-in: estimate time-correlated GNSS error (GnssSpec.mp_sigma / mp_tau Gauss-Markov) as
    # three augmented filter states instead of treating it as white noise. False = historical.
    gnss_colored: bool = False
    # opt-in (only with an odometry input): estimate the wheel scale-factor error as a filter
    # state; prior std and random-walk density are the wheel sensor's calibration spec.
    wheel_scale_state: bool = False
    wheel_scale_sigma: float = 0.01
    wheel_scale_rw: float = 1e-5
    gnss_sigma_floor: float = 0.0
    # opt-in innovation-based R estimation (ccgins/adaptive.py); off = existing behaviour
    robust_gnss_delta: float | None = None  # Huber innovation threshold
    adaptive_r: bool = False
    # IMU-to-vehicle mounting (real data): (pitch, yaw) [rad] of the vehicle forward axis seen in the
    # IMU body frame. NHC / hybrid lateral-vertical constraints are applied in the VEHICLE frame
    # v_veh = C_vb v_body. None = IMU assumed aligned with the vehicle (simulation / KITTI).
    mount_py: tuple | None = None
    p0_bias: tuple | None = None      # (gyro rad/s, accel m/s^2) initial bias std; None = legacy
    baseline_range_start_s: float = 0.0  # optional vector-RTK warmup
    baseline_range_anchor: tuple | None = None  # replace RTK vector by one scalar range
    earth_rate_enu: tuple | None = None
    local_gravity: float | None = None
    zupt: bool = False
    zupt_require_gnss_stop: bool = True  # opt out only with independent external stop assurance
    zupt_accel_var: float | None = None  # frozen held-out calibration; None = noise-only floor
    zupt_gyro_var: float | None = None
    zupt_odometry_stop: bool = False  # explicit independent wheel-zero confirmation
    zupt_odometry_window_s: float = 0.0  # >0: windowed statistical wheel-zero test
    zaru: bool = False  # yaw-axis zero angular-rate update with every accepted ZUPT
    # Process noise with vibration evaluated at the filter's own speed estimate each step
    # (causal), instead of the fixed 12 m/s nominal of NoiseParams.from_spec.
    speed_scheduled_q: bool = False
    zupt_sigma: float = 0.05
    motion_every: int = 10
    label: str = ""
    # 'warm': synthetic truth-perturbed warm start (historical, simulation only).
    # 'sensor': deployable sensor-only coarse alignment with refusal (ccgins.startup);
    # navigation starts at the accepted GNSS epoch, or the run is refused.
    startup: str = "warm"

    def earth_model(self) -> dict | None:
        """Resolve an explicit fixed local ENU Earth model, if configured."""
        if self.earth_rate_enu is None and self.local_gravity is None:
            return None
        w = None if self.earth_rate_enu is None else np.asarray(self.earth_rate_enu, dtype=float)
        if w is not None and (w.shape != (3,) or not np.isfinite(w).all()):
            raise ValueError("Earth rate must be a finite ENU 3-vector")
        gravity = 9.81 if self.local_gravity is None else float(self.local_gravity)
        if not np.isfinite(gravity) or gravity <= 0:
            raise ValueError("local gravity must be finite and positive")
        return {"w_ie": w, "g": np.array([0., 0., -gravity])}

    def nhc_variances(self) -> np.ndarray:
        """Fixed lateral/vertical vehicle-frame variances (also used by fallback)."""
        sigmas = np.array([self.nhc_sigma, self.nhc_sigma if self.nhc_vertical_sigma is None
                           else self.nhc_vertical_sigma], dtype=float)
        if not np.all(np.isfinite(sigmas)) or np.any(sigmas <= 0):
            raise ValueError("NHC sigmas must be finite and positive")
        return sigmas**2


@dataclass
class RunLog:
    t: np.ndarray
    p_est: np.ndarray
    p_true: np.ndarray
    P_pos: np.ndarray
    v_est: np.ndarray
    v_true: np.ndarray
    gnss_t: np.ndarray
    stat_q: np.ndarray
    stat_g: np.ndarray
    alarm_time: float | None
    kappa_hist: np.ndarray
    runtime_per_step_us: float
    extra: dict = field(default_factory=dict)


def initial_state(truth, seed, p0_bias=None):
    """Synthetic warm start; optional bias prior is [gyro rad/s, accel m/s²] std.

    These prior units are SI, unlike the simulator's deg/h and mg turn-on
    bias specifications. This changes covariance, not the initial bias mean.
    """
    rng = np.random.default_rng(seed + 30_000)
    att_sig = np.array([0.5, 0.5, 3.0]) * DEG
    datt = rng.standard_normal(3) * att_sig
    R0 = euler_to_rot(*datt) @ truth.R[0]  # small nav-frame error (Z-Y-X small angles ~ vector)
    v0 = truth.v[0] + rng.standard_normal(3) * 0.1
    p0 = truth.p[0] + rng.standard_normal(3) * np.array([1.5, 1.5, 3.0])
    P0 = np.diag(np.r_[(np.array([1.0, 1.0, 5.0]) * DEG) ** 2, np.full(3, 0.3**2),
                       np.array([2.0, 2.0, 4.0]) ** 2,
                       np.full(3, (40 * DEG / 3600) ** 2), np.full(3, (8e-3 * 9.81) ** 2)])
    if p0_bias is not None:
        message = "filter.p0_bias requires two finite nonnegative standard deviations [gyro rad/s, accel m/s^2]"
        try:
            std = np.asarray(p0_bias, dtype=float)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(message) from exc
        if (std.shape != (2,) or not np.isfinite(std).all() or np.any(std < 0)
                or np.any(std >= np.sqrt(np.finfo(float).max))):
            raise ValueError(message)
        P0[9:12, 9:12] = np.eye(3) * std[0] ** 2
        P0[12:15, 12:15] = np.eye(3) * std[1] ** 2
    return R0, v0, p0, P0


def mount_matrix(pitch, yaw):
    """C_vb (body -> vehicle). Vehicle x-axis expressed in body FLU = (cp*cy, cp*sy, sp)."""
    from .geometry import so3_exp
    C_bv = so3_exp(np.array([0.0, 0.0, yaw])) @ so3_exp(np.array([0.0, -pitch, 0.0]))
    return C_bv.T


def _validate_imu_epochs(truth, imu):
    """Batch propagation consumes one start-tagged sample per fixed interval."""
    epochs = np.asarray(truth.t)
    if (epochs.ndim != 1 or not len(epochs) or not np.isfinite(epochs).all()
            or not np.isfinite(truth.dt) or truth.dt <= 0
            or not np.isclose(imu.dt, truth.dt, rtol=1e-10, atol=0)):
        raise ValueError("batch propagation requires matching positive IMU periods")
    expected = epochs[0] + np.arange(len(epochs)) * truth.dt
    if np.any(np.diff(epochs) <= 0) or not np.allclose(epochs, expected, atol=1e-7, rtol=0):
        raise ValueError("batch propagation requires a uniform reference grid")
    times = np.asarray(imu.t)
    if (times.ndim != 1 or times.size not in (epochs.size - 1, epochs.size)
            or not np.allclose(times, epochs[:times.size], atol=1e-7, rtol=0)):
        raise ValueError("IMU timestamps must identify propagation interval starts")
    if np.shape(imu.gyro) != (times.size, 3) or np.shape(imu.accel) != (times.size, 3):
        raise ValueError("IMU gyro and accel must have three components per timestamp")
    steps = epochs.size - 1
    for samples in (imu.gyro, imu.accel):
        used = np.asarray(samples)[:steps]
        if used.size and (used.dtype.kind not in "iuf" or not np.isfinite(used).all()):
            raise ValueError("finite IMU acceleration and angular rate required for propagation")


def _gnss_epoch_lookup(gnss, imu_times):
    """Build the batch lookup for fixes already aligned to the IMU grid."""
    indices = np.asarray(gnss.idx)
    times = np.asarray(gnss.t)
    if (indices.ndim != 1 or indices.shape != times.shape
            or not np.issubdtype(indices.dtype, np.integer)
            or np.any(indices < 0) or np.any(indices >= len(imu_times))):
        raise ValueError("GNSS indices must identify IMU epochs")
    if np.unique(indices).size != indices.size:
        raise ValueError("GNSS indices must be unique")
    if not np.allclose(times, imu_times[indices], atol=1e-7, rtol=0):
        raise ValueError("GNSS timestamps must align with their indexed IMU epochs")
    return {int(index): row for row, index in enumerate(indices)}


def _gnss_variances(gnss, cfg):
    """Validate batch fix payloads and prepare the variances used by the filter."""
    valid = np.asarray(gnss.valid)
    positions = np.asarray(gnss.pos)
    if (valid.shape != np.shape(gnss.t) or valid.dtype != np.dtype(bool)
            or positions.shape != (valid.size, 3)):
        raise ValueError("GNSS requires a boolean validity flag and three position components per epoch")
    # The batch filter ignores epoch zero and outage placeholders.
    used = valid & (np.asarray(gnss.idx) != 0)
    if used.any() and (positions.dtype.kind not in "iuf" or not np.isfinite(positions[used]).all()):
        raise ValueError("finite GNSS position required at valid propagated epochs")
    max_sigma = np.sqrt(np.finfo(float).max)
    nominal = np.asarray(gnss.sigma)
    if (nominal.shape != (3,) or nominal.dtype.kind not in "iuf"
            or not np.all((nominal >= 0) & (nominal <= max_sigma))):
        raise ValueError("GNSS nominal sigma requires three nonnegative values with finite variances")
    epoch_variances = None
    if cfg.use_epoch_sigma and gnss.sigma_ep is not None:
        sigma = np.asarray(gnss.sigma_ep)
        if sigma.shape != positions.shape:
            raise ValueError("GNSS epoch sigma requires three standard deviations per epoch")
        used_sigma = sigma[used]
        floor = np.asarray(cfg.gnss_sigma_floor)
        if (floor.ndim != 0 or floor.dtype.kind not in "iuf" or not 0 <= floor <= max_sigma
                or (used_sigma.size and (used_sigma.dtype.kind not in "iuf"
                    or not np.all((used_sigma >= 0) & (used_sigma <= max_sigma))))):
            raise ValueError("GNSS epoch sigma and floor require nonnegative values with finite variances")
        epoch_variances = np.zeros(positions.shape)
        if used_sigma.size:
            epoch_variances[used] = np.maximum(used_sigma.astype(float), float(floor)) ** 2
    return nominal.astype(float) ** 2, epoch_variances


def run(truth, imu, gnss, imu_spec, gnss_spec, cfg: Config, pred=None, odometry=None,
        log_covariance=False, model=None, heading=None) -> RunLog:
    """pred: (idx, mu, var) learned predictions at pseudo epochs (IMU end index).

    GNSS rows must identify unique IMU grid epochs by index and timestamp.
    Index zero is allowed for input parity and has no propagation update.

    model: optional live MotionNet/TCN; trailing filter attitude and current bias
    estimates feed inference (guard uses its own estimates). Mutually exclusive with pred.

    log_covariance adds full internal 15x15 covariance at the existing every-tenth-sample
    log epochs to extra['covariance'] and body-frame bias estimates to
    extra['bias_est'] and body-to-nav rotations to extra['rotation_est'];
    otherwise those entries are None. Diagnostics never
    feed truth or bias errors back into the filter.
    """
    if model is not None and pred is not None:
        raise ValueError("supply model or precomputed pred, not both")
    if model is not None and cfg.pseudo not in ("learned_vel", "learned_nhc", "hybrid"):
        raise ValueError("model requires a learned pseudo mode")
    if cfg.motion_every < 1 or not np.isfinite(cfg.zupt_sigma) or cfg.zupt_sigma <= 0:
        raise ValueError("positive motion cadence and ZUPT sigma required")
    if cfg.gnss_aci and (cfg.adaptive_r or cfg.baseline_range_anchor is not None):
        raise ValueError("GNSS ACI cannot be combined with adaptive R or scalar range coupling")
    _validate_imu_epochs(truth, imu)
    gnss_at = _gnss_epoch_lookup(gnss, truth.t)
    nominal_variances, epoch_variances = _gnss_variances(gnss, cfg)
    nhc_var = cfg.nhc_variances()
    noise = NoiseParams.from_spec(imu_spec, dt=truth.dt)
    C_vb = None if cfg.mount_py is None else mount_matrix(*cfg.mount_py)

    def bvm(F, ch):
        h, H = F.body_vel_model((0, 1, 2))
        if C_vb is not None and cfg.pseudo in ("nhc", "hybrid", "learned_nhc"):
            h, H = C_vb @ h, C_vb @ H
        ch = list(ch)
        return h[ch], H[ch]
    earth = cfg.earth_model()
    k_start = 0
    startup_info = {"mode": cfg.startup}
    if cfg.startup == "warm":
        R0, v0, p0, P0 = initial_state(truth, cfg.init_seed, cfg.p0_bias)
        A = make_filter(cfg.filter, R0, v0, p0, P0, noise, earth=earth)
    elif cfg.startup == "sensor":
        if cfg.p0_bias is not None:
            raise ValueError("p0_bias applies to the warm start only")
        from .startup import sensor_startup
        res = sensor_startup(imu, gnss, gnss_spec.lever_arm, imu_spec, gnss_spec, earth=earth)
        startup_info.update(status=res.status, reason=res.reason, t=res.t, info=res.info)
        if res.status != "ok":
            return _refused_log(startup_info)
        k_start = res.k
        A = make_filter(cfg.filter, res.R, res.v, res.p, res.P0, noise, bg=res.bg, earth=earth)
    else:
        raise ValueError("startup must be 'warm' or 'sensor'")
    if cfg.gnss_colored:
        A.enable_colored_gnss(gnss_spec.mp_sigma, gnss_spec.mp_tau)
    if cfg.wheel_scale_state:
        if odometry is None:
            raise ValueError("wheel_scale_state requires an odometry input")
        A.enable_wheel_scale(cfg.wheel_scale_sigma, cfg.wheel_scale_rw)
    if heading is not None and getattr(heading, 'bias_prior', None) is not None:
        A.enable_heading_bias(heading.bias_prior)
    lever = gnss_spec.lever_arm
    Rm = np.diag(nominal_variances)
    adaptive = AdaptiveR(Rm) if cfg.adaptive_r else None
    coupler = None if cfg.baseline_range_anchor is None else BaselineRangeCoupler(cfg.baseline_range_anchor)
    range_alarm_time = None
    range_trace = []
    n = len(truth.t)
    dt = truth.dt

    if not np.isfinite(cfg.monitor_arm_s) or cfg.monitor_arm_s < 0:
        raise ValueError("monitor_arm_s must be finite and nonnegative")
    if cfg.guard_pitch_leak_deg is not None and (
            not np.isfinite(cfg.guard_pitch_leak_deg) or cfg.guard_pitch_leak_deg <= 0):
        raise ValueError("guard_pitch_leak_deg must be None or a finite positive angle in degrees")
    if cfg.guard_zupt and (not np.isfinite(cfg.guard_zupt_cluster_s) or cfg.guard_zupt_cluster_s <= 0):
        raise ValueError("guard_zupt_cluster_s must be finite and positive when guard_zupt is set")
    if not np.isfinite(cfg.guard_zupt_cluster_rms) or cfg.guard_zupt_cluster_rms <= 0:
        raise ValueError("guard_zupt_cluster_rms must be finite and positive")
    if not np.isfinite(cfg.guard_zupt_reseed_hold_s) or cfg.guard_zupt_reseed_hold_s < 0:
        raise ValueError("guard_zupt_reseed_hold_s must be finite and nonnegative")
    if not np.isfinite(cfg.guard_reseed_inflate) or cfg.guard_reseed_inflate < 1.0:
        raise ValueError("guard_reseed_inflate must be finite and >= 1")
    if not np.isfinite(cfg.guard_reseed_vel_sigma) or cfg.guard_reseed_vel_sigma < 0:
        raise ValueError("guard_reseed_vel_sigma must be finite and nonnegative")
    if not np.isfinite(cfg.guard_accel_hold_s) or cfg.guard_accel_hold_s < 0:
        raise ValueError("guard_accel_hold_s must be finite and nonnegative")
    if not np.isfinite(cfg.guard_accel_hold_thresh) or cfg.guard_accel_hold_thresh <= 0:
        raise ValueError("guard_accel_hold_thresh must be finite and positive")
    if cfg.guard_forward not in ("shared", "nhc"):
        raise ValueError("guard_forward must be 'shared' or 'nhc'")
    if cfg.zaru and not cfg.zupt:
        raise ValueError("zaru rides on accepted ZUPTs; enable zupt")
    if not np.isfinite(cfg.zupt_odometry_window_s) or cfg.zupt_odometry_window_s < 0:
        raise ValueError("zupt_odometry_window_s must be finite and nonnegative")
    detector = None
    if cfg.zupt:
        d = imu_spec.densities()
        detector = AdaptiveZeroVelocity(
            cfg.zupt_accel_var if cfg.zupt_accel_var is not None else 4*d['accel']**2/dt,
            cfg.zupt_gyro_var if cfg.zupt_gyro_var is not None else 4*d['gyro']**2/dt,
            dt=dt, gravity=9.81 if cfg.local_gravity is None else cfg.local_gravity)
    guard_detector = None
    if cfg.guard_zupt:
        d = imu_spec.densities()
        guard_detector = AdaptiveZeroVelocity(
            cfg.zupt_accel_var if cfg.zupt_accel_var is not None else 4*d['accel']**2/dt,
            cfg.zupt_gyro_var if cfg.zupt_gyro_var is not None else 4*d['gyro']**2/dt,
            dt=dt, gravity=9.81 if cfg.local_gravity is None else cfg.local_gravity)
    gnss_cluster_t = []
    gnss_cluster_p = []
    t_last_guard_zupt = -1e18
    motion = {"zupt_attempted": 0, "zupt_accepted": 0, "odometry_attempted": 0,
              "odometry_accepted": 0, "zupt_times": [],
              "guard_zupt_attempted": 0, "guard_zupt_accepted": 0, "guard_zupt_times": []}
    odo_stop = OdometryStopGuard(cfg.zupt_odometry_window_s)
    stop_verified = False
    stop_confirmations = 0
    previous_fix = None
    motion["unconfirmed_stop_vetoes"] = 0
    odo_at = {}
    if odometry is not None:
        for j, ot in enumerate(odometry.t):
            idx = int(round((ot - truth.t[0]) / dt))
            if idx < 1 or idx >= n or abs(truth.t[idx] - ot) > 1e-7 or idx in odo_at:
                raise ValueError("odometry epochs must be unique and aligned to propagated IMU grid")
            odo_at[idx] = j

    pseudo_trace = []
    heading_at = {}
    if heading is not None:
        # optional simulated heading sensor (ccgins.heading; separate configuration)
        for j, k in enumerate(np.asarray(heading.idx, int)):
            if k < 1 or k >= n or abs(truth.t[k] - heading.t[j]) > 1e-7 or k in heading_at:
                raise ValueError("heading epochs must be unique and aligned to propagated IMU grid")
            heading_at[int(k)] = j
        motion["heading_attempted"] = 0
        motion["heading_accepted"] = 0

    pred_map = {}
    if pred is not None:
        for i, k in enumerate(pred[0]):
            pred_map[int(k)] = (pred[1][i], pred[2][i])

    chans = (1, 2) if cfg.pseudo in ("nhc", "learned_nhc") else (0, 1, 2)
    cal_dim = 1 if cfg.pseudo == "hybrid" else len(chans)
    n_fallback = 0
    n_pseudo = 0
    from collections import deque
    bias_r = deque(maxlen=cfg.hybrid_bias_window)
    bias_v = deque(maxlen=cfg.hybrid_bias_window)
    bias_bad = cfg.hybrid_bias_z > 0
    bias_latched = False
    n_eff_f = float(cfg.corr_scale[0]) if cfg.corr_scale is not None else 1.0
    cal = ACICalibrator(cal_dim, alpha=cfg.aci_alpha, gamma=cfg.aci_gamma, window=cfg.aci_window,
                        beta=cfg.aci_beta, t_ref=cfg.aci_t_ref, enabled=cfg.aci)

    gnss_cal = GNSSACICalibrator(alpha=cfg.aci_alpha, gamma=cfg.aci_gamma, window=cfg.aci_window) if cfg.gnss_aci else None
    gnss_cal_trace = []
    start_time = truth.t[k_start]
    warmup_end = start_time + 30.0
    # The sensor startup already used the fix at k_start (not re-assimilated).
    t_last_gnss = -np.inf if k_start == 0 else truth.t[k_start]
    rejects = 0
    cus = Cusum(cfg.cusum_k, cfg.cusum_h, recovery_epochs=cfg.recovery_epochs,
                recovery_q=cfg.recovery_q)
    B = A.copy() if cfg.monitor == "dual" else None
    t_last_reset = start_time
    t_accel_hold_until = -np.inf
    alarm_time = None
    recovery_times = []
    grh = (GuardReferenceHealth(cfg.guard_ref_max_age, start_t=start_time)
           if cfg.guard_ref_health else None)
    guard_ref_fallbacks = 0
    guard_ref_first_fallback = None

    logs = {k: [] for k in ("t", "pe", "pt", "P", "ve", "vt", "vb", "tg")}
    gq = {"t": [], "q": [], "g": []}
    full_cov = []  # opt-in parity diagnostics
    bias_est = []
    rotation_est = []
    t0 = time.perf_counter()

    def _guard_from_primary():
        G = A.copy()
        if cfg.guard_reseed_inflate > 1.0 or cfg.guard_reseed_vel_sigma > 0.0:
            S = np.ones(G.P.shape[0])
            S[0:9 if cfg.guard_reseed_inflate_pos else 6] = np.sqrt(cfg.guard_reseed_inflate)
            G.P = (S[:, None] * G.P) * S[None, :]
            if cfg.guard_reseed_vel_sigma > 0.0:
                G.P[3:6, 3:6] += (cfg.guard_reseed_vel_sigma ** 2) * np.eye(3)
            G.P = 0.5 * (G.P + G.P.T)
        return G

    if B is not None:
        B = _guard_from_primary()
    attitude_window = deque(maxlen=WINDOW)
    guard_attitude_window = deque(maxlen=WINDOW)
    for k in range(k_start, n - 1):
        if model is not None:
            from .learning import roll_pitch
            attitude_window.append(roll_pitch(A.R))
            if B is not None:
                guard_attitude_window.append(roll_pitch(B.R))
        if cfg.speed_scheduled_q:
            A.noise = NoiseParams.at_speed(imu_spec, float(np.linalg.norm(A.v)), dt=dt)
            if B is not None:
                B.noise = NoiseParams.at_speed(imu_spec, float(np.linalg.norm(B.v)), dt=dt)
        A.propagate(imu.gyro[k], imu.accel[k], dt)
        if B is not None:
            R_b, v_b = B.R.copy(), B.v.copy()
            B.propagate(imu.gyro[k], imu.accel[k], dt)
            a_long_B = float((R_b.T @ (B.v - v_b))[0] / dt)
            if cfg.guard_pitch_leak_deg:
                sig = 9.81 * np.radians(float(cfg.guard_pitch_leak_deg))
                B.P[3:6, 3:6] = B.P[3:6, 3:6] + (sig * sig * dt) * np.eye(3)
                B.P = 0.5 * (B.P + B.P.T)
            if cfg.guard_accel_hold_s > 0 and abs(a_long_B) >= cfg.guard_accel_hold_thresh:
                t_accel_hold_until = truth.t[k + 1] + cfg.guard_accel_hold_s
        kk = k + 1
        t = truth.t[kk]
        tau = t - t_last_gnss

        # Only samples already propagated are visible to the causal detector.
        stationary = False if detector is None else detector.step(
            imu.gyro[k], imu.accel[k], np.linalg.norm(A.v))
        # A quiet IMU and a small FILTER speed cannot independently prove rest.
        # Once GNSS has confirmed rest, retain it through an outage only while
        # the IMU dwell remains uninterrupted. New outage stops need the opt-in
        # independent wheel-zero guard; the GNSS-only default cannot confirm them.
        if detector is not None and detector.quiet == 0:
            stop_verified = False
            stop_confirmations = 0
        stop_allowed = (stop_verified or not cfg.zupt_require_gnss_stop or
                        (cfg.zupt_odometry_stop and odo_stop.confirmed(t)))
        if stationary and not stop_allowed and kk % cfg.motion_every == 0:
            motion['unconfirmed_stop_vetoes'] += 1
        if stationary and stop_allowed and kk % cfg.motion_every == 0:
            motion['zupt_attempted'] += 1
            info = zupt_update(A, cfg.zupt_sigma, gate=float(chi2.ppf(.999, 3)))
            motion['zupt_accepted'] += int(info.accepted)
            if info.accepted:
                motion['zupt_times'].append(float(t))
                if cfg.zaru:
                    w = imu.gyro[max(0, k - cfg.motion_every + 1):k + 1]
                    zi = zaru_update(A, w, imu_spec.densities()['gyro'], dt, gate=float(chi2.ppf(.999, 1)))
                    motion['zaru_accepted'] = motion.get('zaru_accepted', 0) + int(zi.accepted)
            if B is not None:
                zupt_update(B, cfg.zupt_sigma, gate=float(chi2.ppf(.999, 3)))
        if guard_detector is not None and B is not None:
            g_stat = guard_detector.step(imu.gyro[k], imu.accel[k], np.linalg.norm(B.v))
            if g_stat and kk % cfg.motion_every == 0:
                cluster_ok = gnss_cluster_stationary(
                    np.asarray(gnss_cluster_t, float),
                    np.asarray(gnss_cluster_p, float).reshape(-1, 3) if gnss_cluster_p else np.zeros((0, 3)),
                    t, cfg.guard_zupt_cluster_s, cfg.guard_zupt_cluster_rms)
                if cluster_ok:
                    motion['guard_zupt_attempted'] += 1
                    info = zupt_update(B, cfg.zupt_sigma, gate=float(chi2.ppf(.999, 3)))
                    motion['guard_zupt_accepted'] += int(info.accepted)
                    if info.accepted:
                        motion['guard_zupt_times'].append(float(t))
                        t_last_guard_zupt = float(t)
                else:
                    motion['unconfirmed_stop_vetoes'] += 1
        if kk in odo_at:
            j = odo_at[kk]
            if odometry.valid[j]:
                motion['odometry_attempted'] += 1
                for F in ([A] if B is None else [A, B]):
                    info = mounted_odometry_update(F, odometry.speed[j], odometry.sigma[j],
                        imu.gyro[k], odometry.C_vb, odometry.lever_b)
                    if F is A:
                        motion['odometry_accepted'] += int(info.accepted)
                        odo_stop.observe(t, odometry.speed[j], odometry.sigma[j], info.accepted)

        if kk in heading_at and heading.valid[heading_at[kk]]:
            from .heading import heading_update
            j = heading_at[kk]
            motion['heading_attempted'] += 1
            for F in ([A] if B is None else [A, B]):
                info = heading_update(F, heading.yaw[j], heading.sigma, gate=float(chi2.ppf(.999, 1)))
                if F is A:
                    motion['heading_accepted'] += int(info.accepted)

        # On-path inference uses only propagated IMU samples, historical filter
        # roll/pitch, and CURRENT estimated biases applied to the trailing window.
        live_prediction = None
        guard_prediction = None
        if model is not None and kk >= WINDOW and kk % cfg.pseudo_every == 0:
            from .learning import predict
            raw = np.concatenate([imu.gyro[kk-WINDOW:kk], imu.accel[kk-WINDOW:kk]], axis=1)
            mu_live, var_live = predict(model, raw, np.array([WINDOW]),
                attitude=np.asarray(attitude_window), bias=np.r_[A.bg, A.ba])
            live_prediction = (mu_live[0], var_live[0])
            if B is not None:
                # Guard inference must not consume A's GNSS-constrained attitude/bias.
                mu_b, var_b = predict(model, raw, np.array([WINDOW]),
                    attitude=np.asarray(guard_attitude_window), bias=np.r_[B.bg, B.ba])
                guard_prediction = (mu_b[0], var_b[0])

        # ---------- motion pseudo-measurement ----------
        if cfg.pseudo != "none" and kk % cfg.pseudo_every == 0 and kk >= WINDOW:
            ok = True
            if cfg.pseudo == "nhc":
                z = np.zeros(2)
                s2 = nhc_var.copy()
            else:
                if kk not in pred_map and live_prediction is None:
                    ok = False
                else:
                    mu, var = live_prediction if live_prediction is not None else pred_map[kk]
                    if cfg.pseudo == "learned_nhc":
                        z = np.zeros(2)
                        s2 = var[1:] + mu[1:] ** 2
                    else:
                        z = mu.copy()
                        s2 = var.copy()
            ref_ok = True
            if grh is not None:
                grh.check_fresh(t)
                ref_ok = grh.healthy
            if ok and cfg.pseudo == "hybrid":
                n_pseudo += 1
                h, H = bvm(A, (0, 1, 2))
                healthy_ref = (tau < 1.5) and (t > warmup_end) and (not cus.alarm) and ref_ok
                if cfg.aci and healthy_ref:
                    c = np.einsum("ij,jk,ik->i", H[:1], A.P, H[:1])
                    cal.observe(z[:1] - h[:1], s2[:1], c)
                if cfg.hybrid_bias_z > 0 and healthy_ref:
                    bias_r.append(float(z[0] - h[0]))
                    bias_v.append(float(s2[0]))
                    if len(bias_r) >= cfg.hybrid_bias_min:
                        zb = abs(np.mean(bias_r)) / np.sqrt(np.mean(bias_v) * n_eff_f / len(bias_r))
                        if zb > cfg.hybrid_bias_z:
                            bias_bad = True
                            bias_latched = cfg.hybrid_bias_latch
                        elif zb < 0.5 * cfg.hybrid_bias_z and not bias_latched:
                            bias_bad = False
                out_t = aci_outage_time(tau, t - start_time)
                vf = cal.effective_var(s2[:1], out_t)
                if cfg.corr_scale is not None:
                    vf = vf * float(cfg.corr_scale[0])
                zz = np.array([z[0], 0.0, 0.0])
                vv = np.r_[vf[0], nhc_var]
                sel = [0, 1, 2]
                ref_fallback = grh is not None and not ref_ok
                if (np.sqrt(vf[0]) > cfg.hybrid_max_std or
                        float(np.atleast_1d(cal.kappa)[0]) > cfg.hybrid_max_kappa or
                        bias_bad or ref_fallback):
                    sel = [1, 2]
                    n_fallback += 1
                    if ref_fallback:
                        guard_ref_fallbacks += 1
                        if guard_ref_first_fallback is None:
                            guard_ref_first_fallback = float(t)
                A.update(zz[sel] - h[sel], H[sel], np.diag(vv[sel]))
                if B is not None:
                    hB, HB = bvm(B, (0, 1, 2))
                    zzB, vvB = zz, vv
                    if guard_prediction is not None:
                        mb, vb = guard_prediction
                        vfb = cal.effective_var(vb[:1], out_t)
                        if cfg.corr_scale is not None:
                            vfb *= float(cfg.corr_scale[0])
                        zzB = np.array([mb[0], 0., 0.])
                        vvB = np.r_[vfb[0], nhc_var]
                    selB = [c for c in sel if c != 0] if cfg.guard_forward == "nhc" else sel
                    B.update(zzB[selB] - hB[selB], HB[selB], np.diag(vvB[selB]))
            elif ok:
                h, H = bvm(A, chans)
                healthy_ref = (tau < 1.5) and (t > warmup_end) and (not cus.alarm) and ref_ok
                if cfg.aci and healthy_ref:
                    c = np.einsum("ij,jk,ik->i", H, A.P, H)
                    cal.observe(z - h, s2, c)
                out_t = aci_outage_time(tau, t - start_time)
                ref_fallback = cfg.pseudo == "learned_vel" and grh is not None and not ref_ok
                if ref_fallback:
                    # No trustworthy reference: drop learned forward aiding and
                    # retain lateral/vertical fixed NHC.  No ACI/bias update above.
                    sel = [1, 2]
                    A.update(-h[sel], H[sel], np.diag(nhc_var))
                    if B is not None:
                        hB, HB = bvm(B, chans)
                        B.update(-hB[sel], HB[sel], np.diag(nhc_var))
                    n_fallback += 1
                    guard_ref_fallbacks += 1
                    if guard_ref_first_fallback is None:
                        guard_ref_first_fallback = float(t)
                else:
                    var_eff = cal.effective_var(s2, out_t)
                    if cfg.corr_scale is not None and cfg.pseudo == "learned_vel":
                        var_eff = var_eff * np.asarray(cfg.corr_scale, float)
                    info_ps = A.update(z - h, H, np.diag(var_eff))
                    if log_covariance:
                        # per-epoch pseudo-measurement innovation trace (diagnostics/monitors)
                        pseudo_trace.append((float(t), float(info_ps.nis), *np.ravel(z - h).tolist()))
                    if B is not None and cfg.guard_forward == "nhc":
                        hB, HB = bvm(B, (1, 2))
                        B.update(-hB, HB, np.diag(nhc_var))
                    elif B is not None:
                        hB, HB = bvm(B, chans)
                        zB, varB = z, var_eff
                        if guard_prediction is not None:
                            mb, vb = guard_prediction
                            zB = np.zeros(2) if cfg.pseudo == "learned_nhc" else mb
                            sb = vb[1:] + mb[1:]**2 if cfg.pseudo == "learned_nhc" else vb
                            varB = cal.effective_var(sb, out_t)
                            if cfg.corr_scale is not None and cfg.pseudo == "learned_vel":
                                varB *= np.asarray(cfg.corr_scale, float)
                        B.update(zB - hB, HB, np.diag(varB))

        # ---------- GNSS ----------
        if kk in gnss_at:
            m = gnss_at[kk]
            if gnss.valid[m]:
                zg = gnss.pos[m]
                gnss_cluster_t.append(float(t))
                gnss_cluster_p.append(np.asarray(zg, float).reshape(3).copy())
                if epoch_variances is not None:
                    Rm = np.diag(epoch_variances[m])
                slow_fix = False
                if detector is not None and cfg.zupt_require_gnss_stop:
                    if previous_fix is not None:
                        tp, zp, Rp = previous_fix
                        gap = t - tp
                        uncertainty = 2*np.sqrt(np.linalg.eigvalsh(Rp + Rm).max())
                        slow_fix = (0 < gap <= 2.0 and
                                    (np.linalg.norm(zg-zp) + uncertainty)/gap < .25)
                    # Even a filter-rejected moving fix must revoke a stop latch:
                    # otherwise a false ZUPT could gate out evidence of motion.
                    if not slow_fix:
                        stop_confirmations = 0
                        stop_verified = False
                Rg = Rm if gnss_cal is None else gnss_cal.effective_cov(Rm)
                # Monitor and update use the same PREVIOUS scale.
                # integrity statistic
                if cfg.monitor == "dual":
                    q = dr_statistic(B, zg, lever, Rg)
                elif cfg.monitor == "single":
                    h, H = A.gnss_model(lever)
                    S = H @ A.P @ H.T + Rg
                    q = float((zg - h) @ np.linalg.solve(S, zg - h))
                else:
                    q = np.nan
                was = cus.alarm
                if cfg.monitor != "none":
                    if (t - start_time >= cfg.monitor_arm_s
                            and t >= t_accel_hold_until):
                        cus.step(q)
                    if was and not cus.alarm:
                        recovery_times.append(float(t))
                    if cus.alarm and alarm_time is None:
                        alarm_time = t
                    gq["t"].append(t)
                    gq["q"].append(q)
                    gq["g"].append(cus.g)
                use = not ((was or cus.alarm) and cfg.exclude_on_alarm)
                recovered = bool(was and not cus.alarm)
                forced = rejects >= cfg.max_consecutive_rejects
                fix_accepted = False
                q_obs = q if cfg.monitor != "none" else None
                if use:
                    h, H = A.gnss_model(lever)
                    force = forced
                    Rm_eff = Rg if adaptive is None else adaptive.update(zg - h, H, A.P)
                    projected = H @ A.P @ H.T
                    residual = zg - h
                    kappa_used = 1.0 if gnss_cal is None else gnss_cal.kappa
                    if coupler is None or t < cfg.baseline_range_start_s:
                        info = A.update_gnss(zg, lever, Rm_eff, gate=cfg.gnss_gate, force=force,
                                             robust_delta=cfg.robust_gnss_delta)
                    else:
                        info = coupler.update(A, zg, lever, Rm_eff,
                                              gate=float(chi2.ppf(0.999, 1)), force=force)
                        range_trace.append((float(t), coupler.last_residual, info.nis))
                        if coupler.monitor.alarm and range_alarm_time is None:
                            range_alarm_time = float(t)
                    if gnss_cal is not None:
                        eligible = info.accepted and not force and not cus.alarm and t > warmup_end
                        if eligible:
                            gnss_cal.observe(residual, Rm, projected)
                        gnss_cal_trace.append(dict(t=float(t), kappa_used=kappa_used,
                            kappa_next=gnss_cal.kappa, eligible=bool(eligible),
                            accepted=bool(info.accepted), nis=float(info.nis)))
                    if info.accepted:
                        fix_accepted = True
                        if detector is not None and cfg.zupt_require_gnss_stop and not force:
                            previous_fix = (t, zg.copy(), Rm.copy())
                            stop_confirmations = stop_confirmations + 1 if slow_fix else 0
                            stop_verified = stop_confirmations >= 2
                        rejects = 0
                        t_last_gnss = t
                    else:
                        rejects += 1
                if (detector is not None and cfg.zupt_require_gnss_stop
                        and (not fix_accepted or forced)):
                    # Stop evidence requires admission through the normal gate.
                    previous_fix = None
                    stop_confirmations = 0
                    stop_verified = False
                if grh is not None:
                    grh.observe(t, accepted=fix_accepted, q=q_obs, forced=forced,
                                alarm=bool(was or cus.alarm), recovery=recovered)
            # DR channel re-seeding
            # Invalid placeholder rows are not received fixes. Like streaming,
            # defer boundary assessment until a valid fix supplies fresh evidence.
            if gnss.valid[m] and B is not None and (t - t_last_reset) >= cfg.dr_reset_period:
                skip_reseed = (cfg.guard_zupt and cfg.guard_zupt_reseed_hold_s > 0
                               and (t - t_last_guard_zupt) < cfg.guard_zupt_reseed_hold_s)
                if grh is None:
                    if (not skip_reseed and not cus.alarm and cus.g < 0.25 * cfg.cusum_h
                            and (t - t_last_gnss) < 1.5):
                        B = _guard_from_primary()
                        t_last_reset = t
                else:
                    grh.check_fresh(t)
                    if (not skip_reseed and grh.healthy and not cus.alarm
                            and cus.g < 0.25 * cfg.cusum_h
                            and (t - t_last_gnss) < 1.5):
                        B = _guard_from_primary()
                        grh.resets += 1
                    else:
                        grh.reset_skips += 1
                    # A scheduled boundary always opens a new interval, even when
                    # the previous was unhealthy, so an outage cannot deadlock
                    # reseeding forever.
                    grh.begin(t)
                    # All boundary evidence belongs to the new interval,
                    # including active alarm, recovery and rejection reasons.
                    grh.observe(t, accepted=fix_accepted, q=q_obs, forced=forced,
                                alarm=bool(was or cus.alarm), recovery=recovered)
                    t_last_reset = t

        if kk % 10 == 0:
            if log_covariance:
                full_cov.append(A.P.copy())
                bias_est.append(np.r_[A.bg, A.ba])
                rotation_est.append(A.R.copy())
            logs["t"].append(t)
            logs["pe"].append(A.p.copy())
            logs["pt"].append(truth.p[kk].copy())
            logs["P"].append(A.pos_cov())
            logs["ve"].append(A.v.copy())
            logs["vt"].append(truth.v[kk].copy())
            logs["vb"].append(A.R.T @ A.v)
            # Posterior age is infinite until the first accepted GNSS fix.
            logs["tg"].append(t - t_last_gnss)

    rt = (time.perf_counter() - t0) / (n - 1) * 1e6
    return RunLog(
        t=np.array(logs["t"]), p_est=np.array(logs["pe"]), p_true=np.array(logs["pt"]),
        P_pos=np.array(logs["P"]), v_est=np.array(logs["ve"]), v_true=np.array(logs["vt"]),
        gnss_t=np.array(gq["t"]), stat_q=np.array(gq["q"]), stat_g=np.array(gq["g"]),
        alarm_time=alarm_time, kappa_hist=np.array(cal.history), runtime_per_step_us=rt,
        extra={"recovery_times": recovery_times, "gnss_aci": gnss_cal_trace, "covariance": np.array(full_cov) if log_covariance else None,
               "bias_est": np.array(bias_est) if log_covariance else None,
               "rotation_est": np.array(rotation_est) if log_covariance else None,
               "pseudo_trace": np.array(pseudo_trace) if log_covariance else None,
               "motion": motion, "range_alarm_time": range_alarm_time, "range_trace": range_trace,
               "fallback_frac": n_fallback / max(n_pseudo, 1), "vb_est": np.array(logs["vb"]),
               "since_gnss": np.array(logs["tg"]),
               "guard_ref_health": None if grh is None else grh.summary(),
               "guard_ref_fallback_epochs": guard_ref_fallbacks,
               "guard_ref_first_fallback": guard_ref_first_fallback,
               "startup": startup_info},
    )


def _refused_log(startup_info) -> RunLog:
    """Empty navigation history for a refused startup (no output is a valid answer)."""
    z3, z33 = np.zeros((0, 3)), np.zeros((0, 3, 3))
    return RunLog(t=np.zeros(0), p_est=z3, p_true=z3.copy(), P_pos=z33, v_est=z3.copy(),
                  v_true=z3.copy(), gnss_t=np.zeros(0), stat_q=np.zeros(0), stat_g=np.zeros(0),
                  alarm_time=None, kappa_hist=np.zeros(0), runtime_per_step_us=float("nan"),
                  extra={"startup": startup_info, "motion": {}, "since_gnss": np.zeros(0)})
