"""Independent geometry checks of sensor-startup antenna-to-IMU covariance."""
import numpy as np
import pytest

from ccgins.cli import _build_inputs, load_config
from ccgins.filters import NoiseParams, make_filter
from ccgins.geometry import so3_exp
from ccgins.startup import sensor_startup


@pytest.fixture(scope='module')
def aligned():
    raw = load_config('configs/example_sim.yaml')
    raw['scenario']['duration'] = 25.
    _, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    res = sensor_startup(imu, gnss, gs.lever_arm, spec, gs)
    assert res.status == 'ok'
    return res, gs


def test_lever_covariance_matches_finite_difference_geometry(aligned):
    res, gs = aligned
    # Perturb the TRUE orientation relative to the estimate by a left nav
    # rotation, keeping the observed antenna position fixed. Differentiate the
    # resulting true-minus-estimate IMU position without using a skew helper.
    eps = 1e-6
    D = np.column_stack([
        (-(so3_exp(eps*axis) @ res.R @ gs.lever_arm)
         + so3_exp(-eps*axis) @ res.R @ gs.lever_arm)/(2*eps)
        for axis in np.eye(3)])
    C = res.P0[:3, :3]
    np.testing.assert_allclose(res.P0[6:9, :3], D @ C, atol=1e-12)
    noise = np.diag([gs.sigma_h**2+gs.mp_sigma**2]*2
                    + [gs.sigma_v**2+gs.mp_sigma**2])
    np.testing.assert_allclose(res.P0[6:9, 6:9], noise + D @ C @ D.T, atol=1e-12)
    # The reconstructed antenna cancels attitude-induced origin uncertainty.
    A = np.column_stack([-D, np.eye(3)])
    ids = [0, 1, 2, 6, 7, 8]
    np.testing.assert_allclose(A @ res.P0[np.ix_(ids, ids)] @ A.T, noise, atol=1e-12)
    np.linalg.cholesky(res.P0)


@pytest.mark.parametrize('kind', ['eskf', 'inekf'])
def test_filter_coordinates_preserve_antenna_covariance(aligned, kind):
    res, gs = aligned
    filt = make_filter(kind, res.R, res.v, res.p, res.P0,
                       NoiseParams(1e-4, 1e-3, 1e-7, 1e-4))
    _, H = filt.gnss_model(gs.lever_arm)
    expected = np.diag([gs.sigma_h**2+gs.mp_sigma**2]*2
                       + [gs.sigma_v**2+gs.mp_sigma**2])
    np.testing.assert_allclose(H @ filt.P @ H.T, expected, atol=1e-12)


def test_lever_joint_covariance_matches_nonlinear_monte_carlo(aligned):
    res, gs = aligned
    rng = np.random.default_rng(961739)
    n = 60000
    theta = rng.multivariate_normal(np.zeros(3), res.P0[:3, :3], size=n)
    antenna_error = rng.normal(size=(n, 3)) * np.sqrt(
        [gs.sigma_h**2+gs.mp_sigma**2]*2+[gs.sigma_v**2+gs.mp_sigma**2])
    arm = res.R @ gs.lever_arm
    # Rodrigues rotation on each sample; independent of production covariance.
    angles = np.linalg.norm(theta, axis=1)
    axes = theta / angles[:, None]
    rotated = (np.cos(angles)[:, None]*arm
               + np.sin(angles)[:, None]*np.cross(axes, arm)
               + (1-np.cos(angles))[:, None]*axes*(axes @ arm)[:, None])
    e = np.column_stack([theta, antenna_error + arm - rotated])
    ids = [0, 1, 2, 6, 7, 8]
    L = np.linalg.cholesky(res.P0[np.ix_(ids, ids)])
    white = np.linalg.solve(L, e.T).T
    np.testing.assert_allclose(white.T @ white/n, np.eye(6), atol=.02)


def test_zero_lever_has_no_attitude_position_coupling():
    raw = load_config('configs/example_sim.yaml')
    raw['scenario']['duration'] = 25.
    raw['gnss']['lever_arm'] = [0., 0., 0.]
    _, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    res = sensor_startup(imu, gnss, gs.lever_arm, spec, gs)
    assert res.status == 'ok'
    np.testing.assert_array_equal(res.P0[6:9, :3], 0.)
    np.testing.assert_allclose(np.diag(res.P0)[6:9],
                               [gs.sigma_h**2+gs.mp_sigma**2]*2
                               + [gs.sigma_v**2+gs.mp_sigma**2])
