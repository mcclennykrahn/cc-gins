"""Check the startup joint prior against independent rigid-body geometry."""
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


def test_velocity_attitude_and_position_cross_covariance(aligned):
    res, gs = aligned
    eps = 1e-6
    Dv = np.column_stack([
        (so3_exp(eps*a) @ res.v - so3_exp(-eps*a) @ res.v)/(2*eps)
        for a in np.eye(3)])
    Dp = np.column_stack([
        (-so3_exp(eps*a) @ res.R @ gs.lever_arm
         + so3_exp(-eps*a) @ res.R @ gs.lever_arm)/(2*eps)
        for a in np.eye(3)])
    C = res.P0[:3, :3]
    np.testing.assert_allclose(res.P0[3:6, :3], Dv @ C, atol=1e-11)
    np.testing.assert_allclose(res.P0[3:6, 6:9], Dv @ C @ Dp.T, atol=1e-11)
    # Recover conditional velocity residual; geometry adds a PSD marginal term.
    residual = res.P0[3:6, 3:6] - Dv @ C @ Dv.T
    assert np.linalg.eigvalsh(residual).min() > 0
    np.testing.assert_allclose(residual, np.eye(3)*residual[0, 0], atol=1e-11)
    np.linalg.cholesky(res.P0)


@pytest.mark.parametrize('kind', ['eskf', 'inekf'])
def test_body_velocity_observation_cancels_orientation_uncertainty(aligned, kind):
    res, _ = aligned
    filt = make_filter(kind, res.R, res.v, res.p, res.P0,
                       NoiseParams(1e-4, 1e-3, 1e-7, 1e-4))
    _, H = filt.body_vel_model()
    # Derivative of R_true.T*v_true under a common rigid rotation is zero.
    # Independent finite differences give the physical-coordinate observation.
    eps = 1e-6
    D = np.column_stack([
        ((so3_exp(eps*a) @ res.R).T @ res.v
         - (so3_exp(-eps*a) @ res.R).T @ res.v)/(2*eps)
        for a in np.eye(3)])
    B = np.zeros((3, 15))
    B[:, :3], B[:, 3:6] = D, res.R.T
    expected = B @ res.P0 @ B.T
    np.testing.assert_allclose(H @ filt.P @ H.T, expected, atol=1e-10)
    np.testing.assert_allclose(expected, np.eye(3)*expected[0, 0], atol=1e-10)


def test_nonlinear_common_rotation_joint_prior(aligned):
    """Small independent rotations reproduce the joint attitude/velocity block."""
    res, _ = aligned
    rng = np.random.default_rng(792013)
    # Scale the prior into the linear regime; the statistic checks geometry,
    # not whether the approximate startup prior is empirically calibrated.
    C = res.P0[:3, :3] * 1e-4
    angles = rng.multivariate_normal(np.zeros(3), C, size=30000)
    velocity_errors = np.array([so3_exp(a) @ res.v - res.v for a in angles])
    empirical = np.cov(np.column_stack([angles, velocity_errors]), rowvar=False)
    expected = res.P0[:6, :6] * 1e-4
    # The independent residual contributes nothing to this cross block.
    np.testing.assert_allclose(empirical[:3, 3:], expected[:3, 3:],
                               rtol=.04, atol=2e-9)
