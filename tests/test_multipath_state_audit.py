import numpy as np

from ccgins.filters import InEKF, NoiseParams
from scripts.audit_multipath_state import MultipathInEKF


def test_zero_multipath_matches_native_with_gnss_and_nhc():
    args = (np.eye(3), np.zeros(3), np.ones(3), np.eye(15),
            NoiseParams(.001, .01, .0001, .001))
    earth = {"w_ie": None, "g": np.array([0., 0., -9.81])}
    native = InEKF(*args, earth=earth)
    colored = MultipathInEKF(*args, sigma=0., tau=30., earth=earth)
    for filt in (native, colored):
        filt.propagate(np.zeros(3), np.array([0., 0., 9.81]), .01)
        filt.update_gnss(np.array([2., 1., 1.]), np.ones(3), np.eye(3))
        h, H = filt.body_vel_model((1, 2))
        filt.update(-h, H, np.eye(2))
    np.testing.assert_allclose(colored.p, native.p)
    np.testing.assert_allclose(colored.R, native.R)
    np.testing.assert_allclose(colored.P[:15, :15], native.P)
    np.testing.assert_array_equal(colored.P[:, 15:], 0.)


def test_multipath_update_and_outage_match_scalar_ou():
    filt = MultipathInEKF(np.eye(3), np.zeros(3), np.zeros(3), np.zeros((15, 15)),
                         NoiseParams(0., 0., 0., 0.), sigma=.5, tau=30.,
                         start_delay=1.,
                         earth={"w_ie": None, "g": np.array([0., 0., -9.81])})
    assert not filt.P.any()
    filt.propagate(np.zeros(3), np.array([0., 0., 9.81]), 1.)
    assert not filt.P.any()
    filt.propagate(np.zeros(3), np.array([0., 0., 9.81]), 1.)
    prior = .25 * (1 - np.exp(-2/30))
    filt.update_gnss(np.ones(3), np.zeros(3), np.eye(3))
    posterior = prior / (1 + prior)
    np.testing.assert_allclose(filt.mp, posterior)
    np.testing.assert_allclose(filt.P[15:, 15:], np.eye(3) * posterior)
    for _ in range(60):
        filt.propagate(np.zeros(3), np.array([0., 0., 9.81]), 1.)
    np.testing.assert_allclose(filt.mp, np.exp(-2) * posterior)
    np.testing.assert_allclose(filt.P[15:, 15:],
                               np.eye(3) * (.25 + np.exp(-4) * (posterior - .25)))
