"""Independent kinematic and causality checks for the unpromoted diagnostic."""
from types import SimpleNamespace

import numpy as np
import pytest

from ccgins.geometry import euler_to_rot, so3_log
from scripts.audit_startup_velocity import transported_velocity


def fixture():
    dt = .01
    t = np.arange(1001)*dt
    # Nonconstant acceleration: fitting a quadratic alone cannot remove this lag.
    a = np.column_stack([.4+.08*t, .2*np.sin(t), -.1*np.cos(t)])
    v = np.zeros((len(t), 3))
    p = np.zeros_like(v)
    v[0] = [4., 1., .2]
    for k in range(len(t)-1):
        p[k+1] = p[k]+v[k]*dt+.5*a[k]*dt**2
        v[k+1] = v[k]+a[k]*dt
    R = np.array([euler_to_rot(.01*x, -.02*x, .1*x+.003*x*x) for x in t])
    gyro = np.zeros_like(v)
    for k in range(len(t)-1):
        gyro[k] = so3_log(R[k].T @ R[k+1])/dt
    accel = np.einsum('nji,nj->ni', R, a+[0., 0., 9.81])
    imu = SimpleNamespace(t=t, dt=dt, gyro=gyro, accel=accel)
    idx = np.arange(0, len(t), 100)
    lever = np.array([1.4, -.8, .6])
    gnss = SimpleNamespace(t=t[idx], pos=p[idx]+np.einsum('nij,j->ni', R[idx], lever),
                           valid=np.ones(len(idx), bool))
    return imu, gnss, R, v, lever


def test_transport_recovers_current_velocity_under_acceleration_and_rotation():
    imu, gnss, R, v, lever = fixture()
    got = transported_velocity(imu, gnss, 8., R[800], lever)
    np.testing.assert_allclose(got, v[800], atol=2e-11)
    lagged = transported_velocity(imu, gnss, 8., R[800], lever, acceleration=False)
    assert np.linalg.norm(lagged-v[800]) > 1.
    wrong_origin = transported_velocity(imu, gnss, 8., R[800], np.zeros(3))
    assert np.linalg.norm(wrong_origin-v[800]) > .05


def test_transport_uses_only_completed_intervals_and_valid_trailing_fixes():
    imu, gnss, R, v, lever = fixture()
    original = transported_velocity(imu, gnss, 8., R[800], lever)
    imu.gyro[800:] = np.nan
    imu.accel[800:] = np.nan
    # Fixes before the window and after the output epoch must be irrelevant.
    gnss.pos[:3] = np.nan
    gnss.pos[9:] = np.nan
    np.testing.assert_array_equal(transported_velocity(imu, gnss, 8., R[800], lever), original)
    gnss.valid[4] = False
    gnss.pos[4] = np.nan
    np.testing.assert_allclose(transported_velocity(imu, gnss, 8., R[800], lever), v[800], atol=2e-11)


@pytest.mark.parametrize('case', ['off_grid', 'missing_current', 'few_fixes', 'invalid_accel', 'improper_R'])
def test_transport_rejects_unsupported_payload(case):
    imu, gnss, R, _, lever = fixture()
    now = 8.
    current = R[800].copy()
    if case == 'off_grid':
        now = 8.001
    elif case == 'missing_current':
        gnss.valid[8] = False
    elif case == 'few_fixes':
        gnss.valid[:7] = False
    elif case == 'invalid_accel':
        imu.accel[799] = np.nan
    else:
        current[:, 0] *= -1
    with pytest.raises(ValueError):
        transported_velocity(imu, gnss, now, current, lever)
