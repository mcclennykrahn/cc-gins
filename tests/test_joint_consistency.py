import numpy as np
import pytest

from ccgins.filters import InEKF, NoiseParams
from ccgins.geometry import euler_to_rot
from scripts.audit_joint_consistency import invariant_error, consistency


def test_error_inverts_finite_invariant_injection_at_distant_origin():
    R = euler_to_rot(.2, -.1, 1.2)
    v, p = np.array([17., -3., 1.]), np.array([2000., -1000., 30.])
    f = InEKF(R.copy(), v.copy(), p.copy(), np.eye(15), NoiseParams(0., 0., 0., 0.))
    dx = np.array([.15, -.08, .3, .2, -.4, .1, 3., -2., 1., .001, -.002, .003, .01, -.02, .03])
    f._inject(dx)
    actual = invariant_error(R, v, p, np.zeros(6), f.R, f.v, f.p, np.r_[f.bg, f.ba])
    np.testing.assert_allclose(actual, dx, atol=1e-12)


def test_joint_nees_retains_cross_state_covariance():
    P = np.eye(15)
    P[0, 9] = P[9, 0] = .8
    error = np.zeros(15)
    error[[0, 9]] = 1.
    result = consistency([dict(error=error, covariance=P), dict(error=-error, covariance=P)])
    assert result['joint']['mean_nees_per_dim'] == pytest.approx((2/1.8)/15)
    assert result['attitude']['mean_nees_per_dim'] == pytest.approx(1/3)
    assert result['gyro_bias']['mean_nees_per_dim'] == pytest.approx(1/3)
    assert result['joint']['n'] == 2
    with pytest.raises(ValueError):
        consistency([])
