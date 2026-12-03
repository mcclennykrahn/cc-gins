"""Moving leveling must reject motion inconsistent with its acceleration fit."""
import numpy as np

from ccgins.startup import StartupConfig, _steady_window
from scripts.audit_dynamic_leveling import motion_case


def test_quartic_acceleration_cannot_hide_in_quadratic_fit_residual():
    t, gyro, gnss, actual_accel, residual = motion_case()
    assert actual_accel > .7
    assert residual > .3  # max_residual_k * specified horizontal fix sigma
    assert _steady_window(t, gyro, .01, gnss, StartupConfig(), .1) is None


def test_straight_constant_speed_remains_a_leveling_candidate():
    t, gyro, gnss, _, _ = motion_case(0.)
    # Deterministic sensor-scale scatter, without a hidden acceleration trend.
    gnss.pos[:, 1] = .02 * np.cos(gnss.t)
    result = _steady_window(t, gyro, .01, gnss, StartupConfig(), .1)
    assert result is not None
    assert result[:2] == (0, 1000)
    assert result[2] < StartupConfig().steady_max_accel
