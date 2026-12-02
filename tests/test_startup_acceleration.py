import numpy as np

from scripts.audit_startup_acceleration import quadratic_course_fit
from ccgins.startup import _course_fit


def test_quadratic_course_recovers_mean_epoch_velocity_with_acceleration():
    # Asymmetric fix epochs couple linear and quadratic terms. Merely changing
    # residuals while retaining the old velocity would fail this case.
    t = np.array([0., .8, 2., 3., 4., 5.])
    tc = t-t.mean()
    velocity = np.array([4., 2., .1])
    acceleration = np.array([1., -.4, .2])
    position = 10. + tc[:, None]*velocity + .5*tc[:, None]**2*acceleration
    v, residual, sv = quadratic_course_fit(tc, position, 1.2)
    np.testing.assert_allclose(v, velocity, atol=1e-12)
    np.testing.assert_allclose(residual, 0., atol=1e-12)
    expected_linear_bias = .5 * (tc @ tc**2) / (tc @ tc) * acceleration
    np.testing.assert_allclose(_course_fit(tc, position, 1.2)[0]-velocity,
                               expected_linear_bias, atol=1e-12)
    assert np.linalg.norm(expected_linear_bias) > 0.
    A = np.column_stack([np.ones_like(tc), tc, .5*tc**2])
    weights = np.linalg.pinv(A)[1]
    np.testing.assert_allclose(sv**2, 1.2**2*(weights@weights))


def test_regular_symmetric_course_velocity_and_uncertainty_match_linear():
    tc = np.arange(6.)-2.5
    ps = np.column_stack([3.*tc, tc*tc, -tc])
    linear = _course_fit(tc, ps, 1.)
    quadratic = quadratic_course_fit(tc, ps, 1.)
    np.testing.assert_allclose(quadratic[0], linear[0], atol=1e-12)
    np.testing.assert_allclose(quadratic[2], linear[2], atol=1e-12)
    assert np.linalg.norm(quadratic[1]) < 1e-12
    assert np.linalg.norm(linear[1]) > 1.
