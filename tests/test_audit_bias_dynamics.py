"""Filter density experiment must not change the sensor data-generating model."""
import numpy as np
import pytest

from ccgins.filters import NoiseParams
from ccgins.sim import ImuSpec, generate_trajectory, simulate_imu
from scripts.audit_bias_dynamics import bias_density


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
