import numpy as np
from ccgins.filters import mechanize
from ccgins.sim import G_NAV, generate_trajectory
from scripts.audit_tilt import excite, whiten_gnss


def test_pitch_trajectory_closes_discrete_mechanization():
    native = generate_trajectory(duration=180., dt=.1, seed=900)
    truth = excite(native)
    outside = (truth.t <= 90.) | (truth.t >= 120.)
    np.testing.assert_array_equal(native.R[outside], truth.R[outside])
    np.testing.assert_array_equal(native.v_body, truth.v_body)
    assert np.max(np.abs(native.R-truth.R)) > .02
    R, v, p = truth.R[0], truth.v[0], truth.p[0]
    for k in range(len(truth.t)-1):
        R, v, p = mechanize(R, v, p, truth.gyro[k], truth.accel[k], truth.dt,
                            dict(w_ie=None, g=G_NAV))
        np.testing.assert_allclose(R, truth.R[k+1], atol=1e-11)
        np.testing.assert_allclose(v, truth.v[k+1], atol=1e-10)
        np.testing.assert_allclose(p, truth.p[k+1], atol=1e-8)


def test_colored_whitening_matches_direct_information():
    rng = np.random.default_rng(42)
    times = np.array([0., 1., 3.])
    blocks = rng.normal(size=(3, 3, 4))
    sigmas = np.array([1., 1., 2.])
    white = whiten_gnss(blocks, times, sigmas, .5, 30.)
    info = np.zeros((4, 4))
    for axis, sigma in enumerate(sigmas):
        cov = .25*np.exp(-np.abs(times[:, None]-times[None, :])/30.) + sigma**2*np.eye(3)
        d = blocks[:, axis, :]
        info += d.T @ np.linalg.solve(cov, d)
    np.testing.assert_allclose(white.T @ white, info, atol=1e-12)
