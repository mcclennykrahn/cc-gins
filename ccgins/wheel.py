"""Optional simulated wheel-odometer sensor (SEPARATE CONFIGURATION, not the base sensor set).

The base cc-gins scenario is IMU + GNSS (+ NHC pseudo-measurements). This module adds an
explicitly configured rear-axle wheel-speed sensor so that forward speed becomes observable
during GNSS outages. Error model (simulation assumptions, not fitted to real wheel data):

* unknown turn-on scale factor  s0 ~ N(0, scale_sigma)  (tyre radius / calibration error),
  slow random walk ``scale_rw`` (tyre pressure / temperature);
* longitudinal slip proportional to body-forward acceleration ``slip_per_mps2`` (traction /
  braking slip, NOT modelled by the filter -> unmodelled time-correlated error);
* white speed noise ``sigma`` (encoder quantization / jitter);
* measurement point = IMU origin + ``lever_arm`` (body FLU), so rotation adds omega x lever.

measured = (1 + s) * (1 + slip) * v_wheel_forward + noise.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .zupt import OdometryData
from .geometry import so3_log


@dataclass
class WheelSpec:
    rate_hz: float = 10.0
    sigma: float = 0.05            # m/s white
    scale_sigma: float = 0.01      # 1 % turn-on scale-factor std
    scale_rw: float = 1e-5         # 1/sqrt(s) scale random walk
    slip_per_mps2: float = 0.003   # slip ratio per m/s^2 of forward acceleration
    lever_arm: np.ndarray = field(default_factory=lambda: np.array([-1.2, 0.0, -0.4]))

    def validate(self):
        values = np.r_[self.rate_hz, self.sigma, self.scale_sigma, self.scale_rw,
                       self.slip_per_mps2, np.asarray(self.lever_arm, float)]
        if (not np.isfinite(values).all() or self.rate_hz <= 0 or self.sigma <= 0
                or self.scale_sigma < 0 or self.scale_rw < 0 or self.slip_per_mps2 < 0
                or np.shape(self.lever_arm) != (3,)):
            raise ValueError("wheel spec requires finite positive rate/sigma, nonnegative "
                             "scale/slip terms and a 3-vector lever arm")


def simulate_wheel(truth, spec: WheelSpec, seed: int = 0) -> OdometryData:
    """Wheel speed on the IMU grid at ``rate_hz`` (first epoch after t0; never at index 0)."""
    spec.validate()
    if spec.rate_hz > 1.0 / truth.dt:
        raise ValueError("wheel rate exceeds IMU grid resolution")
    step = int(round(1.0 / (spec.rate_hz * truth.dt)))
    idx = np.arange(step, len(truth.t), step)
    rng = np.random.default_rng(seed + 40_000)
    lever = np.asarray(spec.lever_arm, float)
    # Wheel lever velocity needs body rotation relative to navigation, not the
    # inertial gyro rate (which also includes Earth rotation when enabled).
    # As with the simulated IMU, use the forward interval's discrete rotation;
    # the terminal sample holds the preceding interval. The online estimator
    # only has the preceding gyro interval, so changing-rate hold error remains.
    first = np.minimum(idx, len(truth.t) - 2)
    omega = np.array([so3_log(truth.R[k].T @ truth.R[k + 1]) / truth.dt
                      for k in first]).reshape(-1, 3)
    v_point = truth.v_body[idx] + np.cross(omega, lever)
    forward = v_point[:, 0]
    accel_fwd = np.gradient(truth.v_body[:, 0], truth.dt)[idx]
    dt_w = step * truth.dt
    scale = (rng.standard_normal() * spec.scale_sigma
             + np.cumsum(rng.standard_normal(len(idx)) * spec.scale_rw * np.sqrt(dt_w)))
    slip = spec.slip_per_mps2 * accel_fwd
    speed = (1.0 + scale) * (1.0 + slip) * forward + rng.standard_normal(len(idx)) * spec.sigma
    data = OdometryData(truth.t[idx], speed, spec.sigma, np.eye(3), lever)
    data.true_scale = scale       # diagnostics only; never read by the filter
    return data
