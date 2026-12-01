"""Optional SIMULATED heading sensor (SEPARATE CONFIGURATION, not the base sensor set).

Models a dual-antenna GNSS heading (baseline along body x): a direct yaw measurement that,
like the position fix, exists only at VALID GNSS epochs (it dies in GNSS outages). Error model
(simulation assumptions, not fitted to a real receiver): white yaw noise ``sigma_deg`` plus a
constant baseline-mounting bias ~ N(0, bias_sigma_deg) that the filter does NOT model (it is
covered only through ``sigma_deg`` in the filter, so a nonzero bias is an honest stress).

Its purpose is the long-stop / short-drive case (e.g. seed 993038) where the GNSS course has no
time to observe heading before an outage; it is not a proposal for the base IMU+GNSS system.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .geometry import so3_exp

DEG = np.pi / 180.0


@dataclass
class HeadingSpec:
    sigma_deg: float = 0.3        # white yaw noise (about 1 m baseline RTK class)
    bias_sigma_deg: float = 0.1   # unmodelled constant mounting bias std
    filter_sigma_deg: float | None = None  # filter-side sigma; None -> hypot(sigma, bias), or
                                           # sigma alone when the bias is a filter state
    bias_state: bool = False      # estimate the constant bias as a filter state (prior bias_sigma)

    def validate(self):
        v = np.r_[self.sigma_deg, self.bias_sigma_deg,
                  0.0 if self.filter_sigma_deg is None else self.filter_sigma_deg]
        if (not np.isfinite(v).all() or self.sigma_deg <= 0 or self.bias_sigma_deg < 0
                or (self.filter_sigma_deg is not None and self.filter_sigma_deg <= 0)):
            raise ValueError("heading spec requires finite positive sigma and nonnegative bias")

    def filter_sigma(self) -> float:
        if self.filter_sigma_deg is not None:
            s = self.filter_sigma_deg
        elif self.bias_state:
            s = self.sigma_deg
        else:
            s = float(np.hypot(self.sigma_deg, self.bias_sigma_deg))
        return s * DEG

    def bias_prior(self) -> float | None:
        if not self.bias_state:
            return None
        if self.bias_sigma_deg <= 0:
            raise ValueError("bias_state requires bias_sigma_deg > 0")
        return self.bias_sigma_deg * DEG


@dataclass
class HeadingData:
    t: np.ndarray       # epoch times (GNSS epochs)
    idx: np.ndarray     # IMU grid index
    yaw: np.ndarray     # rad, measured
    valid: np.ndarray   # bool (valid GNSS epoch)
    sigma: float        # rad, filter-side 1-sigma
    bias_prior: float | None = None  # rad; set -> the filter estimates a constant bias state


def yaw_of(R) -> float:
    return float(np.arctan2(R[1, 0], R[0, 0]))


def wrap(a):
    return (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi


def simulate_heading(truth, gnss, spec: HeadingSpec, seed: int = 0) -> HeadingData:
    spec.validate()
    rng = np.random.default_rng(seed + 50_000)
    idx = np.asarray(gnss.idx, int)
    bias = rng.standard_normal() * spec.bias_sigma_deg * DEG
    yaw = np.array([yaw_of(truth.R[k]) for k in idx])
    meas = wrap(yaw + bias + rng.standard_normal(len(idx)) * spec.sigma_deg * DEG)
    return HeadingData(np.asarray(gnss.t, float), idx, meas, np.asarray(gnss.valid, bool).copy(),
                       spec.filter_sigma(), spec.bias_prior())


def heading_model(nav, eps: float = 1e-6):
    """h = yaw(R) (+ b); right-invariant error R <- Exp(phi) R, dh/dphi by central differences."""
    h = yaw_of(nav.R)
    H = np.zeros((1, 15))
    for i in range(3):
        d = np.zeros(3); d[i] = eps
        H[0, i] = float(wrap(yaw_of(so3_exp(d) @ nav.R) - yaw_of(so3_exp(-d) @ nav.R))) / (2 * eps)
    i_b = getattr(nav, 'heading_bias_index', None)
    if i_b is not None:
        H = nav._pad(H)
        H[0, i_b] = 1.0
        h = h + nav.heading_bias
    return h, H


def heading_update(nav, yaw_meas, sigma, gate=None):
    h, H = heading_model(nav)
    r = np.array([float(wrap(yaw_meas - h))])
    return nav.update(r, H, np.array([[sigma**2]]), gate=gate)
