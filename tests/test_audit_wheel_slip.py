import numpy as np

from ccgins.geometry import so3_log
from ccgins.sim import generate_trajectory
from ccgins.wheel import WheelSpec
from scripts.audit_wheel_slip import sensor_controls


def test_factorial_sensor_controls_share_white_noise_and_scale_draws():
    truth = generate_trajectory(12., seed=71)
    arms = sensor_controls(truth, 71)
    spec = WheelSpec()
    idx = np.searchsorted(truth.t, arms['nominal'].t)
    first = np.minimum(idx, len(truth.t)-2)
    omega = np.array([so3_log(truth.R[k].T @ truth.R[k+1])/truth.dt for k in first])
    forward = (truth.v_body[idx] + np.cross(omega, spec.lever_arm))[:, 0]
    slip = spec.slip_per_mps2 * np.gradient(truth.v_body[:, 0], truth.dt)[idx]
    assert np.max(np.abs(slip * forward)) > .001  # nontrivial intervention
    scale = arms['nominal'].true_scale
    np.testing.assert_array_equal(scale, arms['no_slip'].true_scale)
    residuals = []
    for name, wheel in arms.items():
        np.testing.assert_array_equal(wheel.t, arms['nominal'].t)
        np.testing.assert_array_equal(wheel.valid, arms['nominal'].valid)
        np.testing.assert_array_equal(wheel.sigma, arms['nominal'].sigma)
        s = 0. if name.startswith('no_scale') else scale
        a = 0. if 'no_slip' in name else slip
        residuals.append(wheel.speed - (1+s)*(1+a)*forward)
    for residual in residuals[1:]:
        np.testing.assert_allclose(residual, residuals[0], atol=1e-14, rtol=0)
    np.testing.assert_allclose(
        arms['nominal'].speed - arms['no_slip'].speed
        - arms['no_scale'].speed + arms['no_scale_no_slip'].speed,
        scale * slip * forward, atol=1e-14, rtol=0)
