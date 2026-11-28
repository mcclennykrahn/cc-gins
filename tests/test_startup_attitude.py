from types import SimpleNamespace

import numpy as np
import pytest

from ccgins.geometry import euler_to_rot, so3_exp
from scripts.audit_startup_attitude import transported_up, attitude_from_up_course


def rotating_stop():
    dt = .01
    t = np.arange(701)*dt
    R0 = euler_to_rot(.15, -.12, .8)
    w = np.array([.09, -.05, .02])
    R = np.array([R0 @ so3_exp(w*s) for s in t])
    accel = 9.81 * R[:, 2, :]
    return SimpleNamespace(t=t, dt=dt, gyro=np.tile(w, (len(t), 1)), accel=accel), R


def test_transport_recovers_rotating_gravity_and_composes_enu_attitude():
    imu, R = rotating_stop()
    up = transported_up(imu, 6.)
    np.testing.assert_allclose(up, R[600, 2, :], atol=1e-13)
    yaw = np.arctan2(R[600, 1, 0], R[600, 0, 0])
    np.testing.assert_allclose(attitude_from_up_course(up, yaw), R[600], atol=1e-13)
    assert np.linalg.norm(imu.accel[:490].mean(0)/9.81-up) > .1


def test_transport_ignores_future_and_post_stop_acceleration():
    imu, _ = rotating_stop()
    up = transported_up(imu, 6.)
    imu.gyro[600:] = np.nan  # sample 600 spans the future, so must not enter
    imu.accel[490:] = np.nan
    np.testing.assert_array_equal(transported_up(imu, 6.), up)


def test_bias_remains_an_alignment_error():
    imu, R = rotating_stop()
    imu.gyro += [.001, -.001, 0.]
    assert np.linalg.norm(transported_up(imu, 6.)-R[600, 2, :]) > .001


@pytest.mark.parametrize('now,stop', [(4., 4.9), (8., 4.9), (6.005, 4.9),
                                    (np.nan, 4.9), (6., 0.)])
def test_invalid_alignment_intervals(now, stop):
    imu, _ = rotating_stop()
    with pytest.raises(ValueError):
        transported_up(imu, now, stop)
