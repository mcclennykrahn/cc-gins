"""Filter density experiment must not change the sensor data-generating model."""
import numpy as np
import pytest

from ccgins.filters import NoiseParams, InEKF
from ccgins.sim import ImuSpec, generate_trajectory, simulate_imu
from scripts.audit_bias_dynamics import bias_density, forward_bias_density


def test_density_trial_is_filter_only_and_restores_after_failure():
    spec = ImuSpec()
    truth = generate_trajectory(duration=1., dt=.01, seed=900)
    before = simulate_imu(truth, spec, seed=900)
    original = NoiseParams.__dict__['from_spec']
    native = NoiseParams.from_spec(spec)
    with pytest.raises(RuntimeError):
        with bias_density(10.):
            changed = NoiseParams.from_spec(spec)
            assert changed.accel_bias_rw == 10 * native.accel_bias_rw
            assert changed.gyro_bias_rw == native.gyro_bias_rw
            assert changed.gyro == native.gyro
            assert changed.accel == native.accel
            assert NoiseParams.at_speed(spec, 12.).accel_bias_rw == changed.accel_bias_rw
            after = simulate_imu(truth, spec, seed=900)
            np.testing.assert_array_equal(before.accel, after.accel)
            np.testing.assert_array_equal(before.gyro, after.gyro)
            raise RuntimeError('probe scoped cleanup')
    assert NoiseParams.__dict__['from_spec'] is original
    assert NoiseParams.from_spec(spec) == native


@pytest.mark.parametrize('factor', [-1., np.nan, np.inf])
def test_invalid_density_factor(factor):
    with pytest.raises(ValueError):
        with bias_density(factor):
            pass


def test_forward_density_changes_only_body_x_bias_driving_covariance():
    """Exercise full augmented propagation, not just the patched Jacobian."""
    filt = InEKF(np.eye(3), np.zeros(3), np.zeros(3), np.eye(15),
                 NoiseParams.from_spec(ImuSpec()))
    filt.enable_colored_gnss(np.array([.5, .5, .5]), 30.)
    native, trial = filt.copy(), filt.copy()
    gyro, accel, dt = np.array([.1, -.2, .05]), np.array([1., 2., 9.81]), .01
    native.propagate(gyro, accel, dt)
    descriptor = InEKF.__dict__['_jacobians']
    with pytest.raises(RuntimeError):
        with forward_bias_density(10.):
            trial.propagate(gyro, accel, dt)
            raise RuntimeError('check cleanup')
    assert InEKF.__dict__['_jacobians'] is descriptor
    expected = np.zeros_like(native.P)
    expected[12, 12] = 99 * filt.noise.accel_bias_rw**2 * dt
    np.testing.assert_allclose(trial.P-native.P, expected, atol=2e-16, rtol=1e-9)
    for name in ('R', 'v', 'p', 'bg', 'ba', 'cg'):
        np.testing.assert_array_equal(getattr(native, name), getattr(trial, name))


@pytest.mark.parametrize('factor', [-1., np.nan, np.inf])
def test_invalid_forward_density_factor(factor):
    with pytest.raises(ValueError):
        with forward_bias_density(factor):
            pass
