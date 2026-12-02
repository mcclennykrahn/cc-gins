import numpy as np

from ccgins.geometry import euler_to_rot, so3_log
from ccgins.startup import _leveling_mean


def test_leveling_transports_rocking_platform_to_exact_anchor():
    # Nonlinear pitch means average tilt is not midpoint tilt. Gravity is fixed
    # in navigation coordinates; ideal IMU rates describe interval starts.
    dt = .01
    t = np.arange(401)*dt
    R = np.array([euler_to_rot(.01*np.sin(x), .04*np.cos(1.2*x), .1) for x in t])
    gyro = np.zeros((len(t), 3))
    gyro[:-1] = np.array([so3_log(a.T@b)/dt for a, b in zip(R[:-1], R[1:])])
    gravity = np.array([0., 0., 9.81])
    accel = np.einsum('nji,j->ni', R, gravity)
    k0, k1, anchor = 30, 370, 200
    bg = np.array([.001, -.002, .003])
    got = _leveling_mean(accel, gyro+bg, bg, dt, k0, k1, anchor)
    expected = R[anchor].T@gravity
    np.testing.assert_allclose(got, expected, atol=1e-12)
    assert np.linalg.norm(accel[k0:k1].mean(axis=0)-expected) > .05
    # Samples at/after k1 must not influence this causal leveling interval.
    accel[k1:] = np.nan
    gyro[k1:] = np.nan
    np.testing.assert_allclose(
        _leveling_mean(accel, gyro+bg, bg, dt, k0, k1, anchor), expected, atol=1e-12)


def test_fixed_body_mean_retains_sensor_offsets():
    accel = np.tile([.04, -.03, 9.82], (201, 1))
    gyro = np.zeros_like(accel)
    np.testing.assert_allclose(_leveling_mean(accel, gyro, np.zeros(3), .01, 0, 200, 100),
                               accel[0], atol=1e-13)
