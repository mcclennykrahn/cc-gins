import dataclasses

import numpy as np
import pytest

from ccgins.filters import InEKF, ESKF, NoiseParams, make_filter
from ccgins.pipeline import Config, initial_state, run
from ccgins.sim import GnssSpec, ImuSpec, generate_trajectory, simulate_gnss, simulate_imu
from ccgins.stream import StreamingNavigator


def _filter(kind='inekf'):
    truth = generate_trajectory(5.0, seed=3)
    R, v, p, P = initial_state(truth, 0)
    return make_filter(kind, R, v, p, P, NoiseParams.from_spec(ImuSpec(), dt=.01))


@pytest.mark.parametrize('kind', ['inekf', 'eskf'])
def test_augmentation_shapes_prior_and_padding(kind):
    f = _filter(kind)
    P15 = f.P.copy()
    f.enable_colored_gnss(.5, 30.)
    assert f.P.shape == (18, 18)
    np.testing.assert_array_equal(f.P[:15, :15], P15)
    np.testing.assert_allclose(np.diag(f.P)[15:], .25)
    lever = np.array([.5, 0., 1.2])
    f.cg = np.array([.1, -.2, .3])
    h, H = f.gnss_model(lever)
    np.testing.assert_allclose(h, f.p + f.R @ lever + f.cg)
    np.testing.assert_array_equal(H[:, 15:], np.eye(3))
    _, Hv = f.body_vel_model()
    assert Hv.shape == (3, 18) and not Hv[:, 15:].any()
    assert f.pos_cov().shape == (3, 3)
    with pytest.raises(ValueError):
        f.enable_colored_gnss(.5, 30.)


@pytest.mark.parametrize('sigma,tau', [(0., 30.), (-1., 30.), (.5, 0.), (np.nan, 1.), (.5, np.inf)])
def test_invalid_colored_parameters_rejected(sigma, tau):
    with pytest.raises(ValueError):
        _filter().enable_colored_gnss(sigma, tau)


def test_gauss_markov_block_is_exact_and_decoupled():
    f = _filter()
    f.enable_colored_gnss(.5, 30.)
    f.P[15:, 15:] = 0.
    f.cg = np.array([1., 0., -1.])
    for _ in range(3000):  # 30 s at 100 Hz, stationary IMU at rest
        f.propagate(np.zeros(3), np.array([0., 0., 9.81]), .01)
    a = np.exp(-1.0)
    np.testing.assert_allclose(f.cg, [a, 0., -a], rtol=1e-10)
    np.testing.assert_allclose(np.diag(f.P)[15:], .25 * (1 - a * a), rtol=1e-10)
    assert not f.P[:15, 15:].any()


def test_update_moves_colored_state_and_keeps_symmetry():
    f = _filter()
    f.enable_colored_gnss(.5, 30.)
    lever = np.zeros(3)
    z = f.p + np.array([1., 1., 1.])
    info = f.update_gnss(z, lever, np.eye(3))
    assert info.accepted
    assert np.all(f.cg > 0) and np.all(f.cg < 1)
    np.testing.assert_allclose(f.P, f.P.T, atol=0)
    assert np.all(np.linalg.eigvalsh(f.P) > 0)


def _scenario(duration=60.):
    truth = generate_trajectory(duration, seed=21)
    spec = ImuSpec()
    gs = GnssSpec(outages=[(30., 15.)])
    return truth, simulate_imu(truth, spec, seed=21), simulate_gnss(truth, gs, seed=21), spec, gs


def test_disabled_flag_is_historical_and_enabled_run_differs():
    truth, imu, gnss, spec, gs = _scenario()
    cfg = Config(pseudo='nhc')
    a = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
    b = run(truth, imu, gnss, spec, gs, dataclasses.replace(cfg, gnss_colored=True),
            log_covariance=True)
    assert a.extra['covariance'].shape[1:] == (15, 15)
    assert b.extra['covariance'].shape[1:] == (18, 18)
    assert np.isfinite(b.p_est).all() and not np.allclose(a.p_est, b.p_est)


def test_stream_matches_batch_with_colored_gnss():
    truth, imu, gnss, spec, gs = _scenario(40.)
    cfg = Config(pseudo='nhc', gnss_colored=True)
    log = run(truth, imu, gnss, spec, gs, cfg)
    nav = StreamingNavigator.from_truth(truth, spec, gs, cfg)
    for m in np.flatnonzero(gnss.valid & (gnss.idx > 0)):
        nav.push_gnss(gnss.t[m], gnss.pos[m], np.diag(gnss.sigma**2))
    states = {}
    for k in range(len(truth.t)):
        nav.push_imu(truth.t[k], imu.accel[k], imu.gyro[k])
        if k % 10 == 0:
            states[k] = nav.get_state()
    kk = np.rint(log.t / truth.dt).astype(int)
    np.testing.assert_allclose([states[k].position for k in kk], log.p_est, atol=1e-8, rtol=0)
    np.testing.assert_allclose([states[k].position_covariance for k in kk], log.P_pos,
                               atol=1e-8, rtol=0)


def test_stream_requires_explicit_colored_parameters():
    truth = generate_trajectory(5.0, seed=3)
    R, v, p, P = initial_state(truth, 0)
    noise = NoiseParams.from_spec(ImuSpec(), dt=.01)
    with pytest.raises(ValueError):
        StreamingNavigator(R, v, p, P, noise, motion_cfg=Config(gnss_colored=True))
    with pytest.raises(ValueError):
        StreamingNavigator(R, v, p, P, noise, colored_gnss=(.5, 30.))
