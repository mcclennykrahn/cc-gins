import numpy as np
import pytest
from scripts.audit_doppler_correlation import receiver_error


def test_stationary_receiver_error_covariance():
    # Independent draws across seeds test startup stationarity, marginal variance,
    # lag correlation, and axis independence without navigation assumptions.
    draws = np.array([receiver_error([0., 30.], seed) for seed in range(10000)])
    np.testing.assert_allclose(draws.mean(axis=0), 0, atol=.003)
    np.testing.assert_allclose(draws.var(axis=0), .01, rtol=.05)
    np.testing.assert_allclose((draws[:, 0]*draws[:, 1]).mean(axis=0),
                               .01/np.e, rtol=.1)
    assert abs(np.mean(draws[:, 0, 0]*draws[:, 0, 1])) < .0003
    np.testing.assert_array_equal(receiver_error([0., 1., 31.], 900),
                                   receiver_error([0., 1., 31.], 900))


@pytest.mark.parametrize('t,sigma,tau', [([0., 0.], .1, 30.),
    ([0., np.nan], .1, 30.), ([0.], -.1, 30.), ([0.], .1, 0.)])
def test_receiver_error_rejects_invalid_scenario(t, sigma, tau):
    with pytest.raises(ValueError):
        receiver_error(t, 900, sigma, tau)
