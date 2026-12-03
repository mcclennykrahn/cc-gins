import numpy as np
import pytest

from ccgins.zupt import OdometryData
from scripts.audit_wheel_memory import scheduled_sensor


def test_schedules_partition_boundary_and_preserve_invalid_sensor_epochs():
    wheel = OdometryData([119.9, 120., 120.1], [3., 4., 5.], .05,
                         np.eye(3), [-1.2, 0., -.4], [True, True, False])
    before = scheduled_sensor(wheel, 'before_gap')
    during = scheduled_sensor(wheel, 'during_gap')
    np.testing.assert_array_equal(before.valid, [True, False, False])
    np.testing.assert_array_equal(during.valid, [False, True, False])
    np.testing.assert_array_equal(before.valid | during.valid, wheel.valid)
    assert not np.any(before.valid & during.valid)
    for sensor in [before, during, scheduled_sensor(wheel, 'continuous')]:
        np.testing.assert_array_equal(sensor.speed, wheel.speed)
        np.testing.assert_array_equal(sensor.t, wheel.t)
        np.testing.assert_array_equal(sensor.sigma, wheel.sigma)
        np.testing.assert_array_equal(sensor.lever_b, wheel.lever_b)
    np.testing.assert_array_equal(wheel.valid, [True, True, False])
    with pytest.raises(ValueError, match='unknown wheel schedule'):
        scheduled_sensor(wheel, 'typo')
