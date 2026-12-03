import copy
import dataclasses

import numpy as np
import pytest

from ccgins.cli import _build_inputs, _filter_config, _wheel_input, load_config
from ccgins.filters import ESKF, InEKF, NoiseParams
from ccgins.geometry import so3_exp
from ccgins.pipeline import Config, run
from ccgins.sim import ImuSpec
from ccgins.stream import StreamingNavigator
from ccgins.zupt import OdometryStopGuard, zaru_update


def _feed(guard, speeds, t0=0.0, sigma=0.05, rate=10.0):
    for i, s in enumerate(speeds):
        guard.observe(t0 + i / rate, s, sigma, True)
    return t0 + (len(speeds) - 1) / rate


def test_default_guard_cannot_confirm_noisy_encoder_but_window_can():
    rng = np.random.default_rng(1)
    z = rng.standard_normal(30) * 0.05
    g0, g1 = OdometryStopGuard(), OdometryStopGuard(1.0)
    t = _feed(g0, z)
    assert not g0.confirmed(t)          # |v| + 3*0.05 < 0.1 is impossible
    t = _feed(g1, z)
    assert g1.confirmed(t)
    assert not g1.confirmed(t + 0.5)    # never held indefinitely


def test_windowed_guard_rejects_motion_gaps_and_short_windows():
    rng = np.random.default_rng(2)
    g = OdometryStopGuard(1.0)
    t = _feed(g, 0.3 + rng.standard_normal(30) * 0.05)
    assert not g.confirmed(t)
    g = OdometryStopGuard(1.0)
    t = _feed(g, rng.standard_normal(5) * 0.05)       # only 0.4 s of data
    assert not g.confirmed(t)
    g = OdometryStopGuard(1.0)
    t = _feed(g, rng.standard_normal(20) * 0.05)
    t = _feed(g, rng.standard_normal(5) * 0.05, t0=t + 0.5)  # 0.5 s gap restarts window
    assert not g.confirmed(t)
    g = OdometryStopGuard(1.0)
    t = _feed(g, rng.standard_normal(20) * 0.05)
    g.observe(t + 0.1, 0.0, 0.05, False)              # rejected sample breaks confirmation
    assert not g.confirmed(t + 0.1)


def test_zaru_pulls_only_the_z_gyro_bias_toward_the_stationary_mean():
    spec = ImuSpec()
    dt = 0.01
    noise = NoiseParams.from_spec(spec, dt=dt)
    P = np.eye(15) * 1e-4
    P[9:12, 9:12] = np.eye(3) * (30 * np.pi / 180 / 3600) ** 2
    F = InEKF(np.eye(3), np.zeros(3), np.zeros(3), P, noise, np.zeros(3), np.zeros(3))
    true_bz = 25 * np.pi / 180 / 3600
    rng = np.random.default_rng(3)
    dens = spec.densities()['gyro']
    for _ in range(50):
        w = np.column_stack([np.full(10, 0.02), np.full(10, -0.03), np.full(10, true_bz)])
        w += rng.standard_normal((10, 3)) * dens / np.sqrt(dt)
        info = zaru_update(F, w, dens, dt)
        assert info.accepted
    assert abs(F.bg[2] - true_bz) < 3 * np.sqrt(F.P[11, 11])
    assert np.sqrt(F.P[11, 11]) < 0.5 * 30 * np.pi / 180 / 3600
    assert np.allclose(F.bg[:2], 0.0)   # roll/pitch rates at rest are not used


@pytest.mark.parametrize("filter_class", [ESKF, InEKF])
def test_earth_aware_zaru_prediction_and_attitude_jacobian(filter_class, monkeypatch):
    earth_rate = np.array([0., 5.156304e-5, 5.156304e-5])
    rotation = so3_exp(np.array([.2, -.3, .5]))
    noise = NoiseParams.from_spec(ImuSpec())
    nav = filter_class(rotation, np.zeros(3), np.zeros(3), np.eye(15), noise,
                       bg=np.array([1e-5, 2e-5, 3e-5]),
                       earth={"w_ie": earth_rate, "g": np.array([0., 0., -9.81])})
    measured = nav.bg + rotation.T @ earth_rate
    update = nav.update
    monkeypatch.setattr(nav, "update", lambda residual, H, *args, **kwargs: (residual, H))
    residual, H = zaru_update(nav, measured[None, :], noise.gyro, .01, axes=(0, 1, 2))
    np.testing.assert_allclose(residual, 0., atol=1e-16)
    for column in range(3):
        dx = np.zeros(15)
        dx[column] = 1e-5
        plus, minus = nav.copy(), nav.copy()
        plus._inject(dx)
        minus._inject(-dx)
        derivative = (plus.R.T @ earth_rate - minus.R.T @ earth_rate) / (2 * dx[column])
        np.testing.assert_allclose(H[:, column], derivative, atol=1e-13)

    monkeypatch.setattr(nav, "update", update)
    initial_bias = nav.bg.copy()
    assert zaru_update(nav, measured[None, :], noise.gyro, .01).accepted
    np.testing.assert_array_equal(nav.bg, initial_bias)


def test_pipeline_stop_updates_fire_only_when_configured():
    raw = load_config('configs/example_sim_wheel_stop.yaml')
    raw = copy.deepcopy(raw)
    raw['scenario']['duration'] = 60.0
    raw['gnss']['outages'] = [{'start': 40.0, 'duration': 10.0}]
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    odo = _wheel_input(raw, truth, 900)
    cfg = _filter_config(raw)
    assert cfg.zupt and cfg.zaru and cfg.zupt_odometry_window_s == 1.0
    log = run(truth, imu, gnss, spec, gs, cfg, odometry=odo)
    m = log.extra['motion']
    assert m['zupt_accepted'] > 0 and m['zaru_accepted'] == m['zupt_accepted']
    stopped = truth.v_body[np.round(np.array(m['zupt_times']) / truth.dt).astype(int), 0]
    assert np.all(np.abs(stopped) < 0.5)   # every stop update happened at a true stop
    base = dataclasses.replace(cfg, zupt=False, zaru=False)
    assert 'zaru_accepted' not in run(truth, imu, gnss, spec, gs, base, odometry=odo).extra['motion']
    with pytest.raises(ValueError):
        run(truth, imu, gnss, spec, gs, dataclasses.replace(cfg, zupt=False), odometry=odo)
    with pytest.raises(ValueError):
        run(truth, imu, gnss, spec, gs, dataclasses.replace(cfg, zupt_odometry_window_s=-1.0),
            odometry=odo)


@pytest.mark.parametrize('motion_every', [10, 200])
def test_earth_aware_wheel_stop_batch_stream_parity(motion_every):
    raw = load_config('configs/example_sim_wheel_stop.yaml')
    raw['scenario']['duration'] = 8.0
    raw['filter']['motion_every'] = motion_every
    raw['filter']['earth_rate_enu'] = [0., 5.156304e-5, 5.156304e-5]
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    odo = _wheel_input(raw, truth, 900)
    cfg = _filter_config(raw)
    batch = run(truth, imu, gnss, spec, gs, cfg, odometry=odo, log_covariance=True)
    nav = StreamingNavigator.from_truth(truth, spec, gs, cfg)
    for j in np.flatnonzero(gnss.valid):
        nav.push_gnss(gnss.t[j], gnss.pos[j], np.diag(gnss.sigma**2))
    for j, t in enumerate(odo.t):
        nav.push_odometry(t, odo.speed[j], odo.sigma[j], odo.C_vb, odo.lever_b, odo.valid[j])
    for t, acc, gyro in zip(imu.t, imu.accel, imu.gyro):
        nav.push_imu(t, acc, gyro)

    if motion_every == 200:
        # ZUPTs pass dwell, but this noisy route has no qualifying full
        # two-second quiet gyro window at a motion update epoch.
        assert nav.motion['zupt_accepted'] > 0
        assert nav.motion.get('zaru_accepted', 0) == 0
    else:
        assert nav.motion['zaru_accepted'] > 0
    assert nav.motion == batch.extra['motion']
    np.testing.assert_allclose(nav.filter.p, batch.p_est[-1], atol=1e-10, rtol=0)
    np.testing.assert_allclose(nav.filter.bg, batch.extra['bias_est'][-1, :3], atol=1e-12, rtol=0)
    np.testing.assert_allclose(nav.filter.P, batch.extra['covariance'][-1], atol=1e-10, rtol=0)
    with pytest.raises(ValueError, match="enable zupt"):
        StreamingNavigator.from_truth(truth, spec, gs, dataclasses.replace(cfg, zupt=False))
    with pytest.raises(ValueError, match="odometry_window_s"):
        StreamingNavigator.from_truth(
            truth, spec, gs, dataclasses.replace(cfg, zupt_odometry_window_s=-1.0))


def test_long_zaru_window_can_include_rotation_before_endpoint_stop():
    from ccgins.zupt import AdaptiveZeroVelocity

    detector = AdaptiveZeroVelocity(0.01, 1e-6, dt=.01)
    gyro = np.zeros((1000, 3))
    gyro[:800, 2] = .01
    for sample in gyro:
        stationary = detector.step(sample, np.array([0., 0., 9.81]), 0.)
    assert stationary
    assert detector.quiet < len(gyro)
    assert gyro[:, 2].mean() == pytest.approx(.008)
    assert np.all(gyro[-detector.quiet:, 2] == 0.)


@pytest.mark.parametrize("window_s", [0.0, 1.0])
def test_invalid_wheel_sample_revokes_stop_before_same_epoch_update(window_s):
    raw = load_config("configs/example_sim_wheel_stop.yaml")
    raw["scenario"]["duration"] = 4.0
    raw["gnss"]["outages"] = [{"start": 0.0, "duration": 5.0}]
    raw["wheel"]["sigma"] = .01
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    wheel = _wheel_input(raw, truth, 900)
    wheel.speed[:] = 0.0
    wheel.valid[np.isclose(wheel.t, 2.0)] = False
    cfg = dataclasses.replace(_filter_config(raw), zupt_odometry_window_s=window_s)
    batch = run(truth, imu, gnss, spec, gs, cfg, odometry=wheel, log_covariance=True)
    nav = StreamingNavigator.from_truth(truth, spec, gs, cfg)
    for j, t in enumerate(wheel.t):
        nav.push_odometry(t, wheel.speed[j], wheel.sigma[j], wheel.C_vb, wheel.lever_b,
                          valid=wheel.valid[j])
    for t, accel, gyro in zip(imu.t, imu.accel, imu.gyro):
        nav.push_imu(t, accel, gyro)

    times = np.asarray(batch.extra["motion"]["zupt_times"])
    assert np.any(np.isclose(times, 1.9))
    first_possible = 2.3 if window_s == 0 else 3.1
    assert not np.any((times >= 2.0) & (times < first_possible - 1e-9))
    assert np.any(times >= first_possible)
    assert nav.motion == batch.extra["motion"]
    np.testing.assert_allclose(nav.filter.p, batch.p_est[-1], atol=1e-10, rtol=0)
    np.testing.assert_allclose(nav.filter.P, batch.extra["covariance"][-1], atol=1e-10, rtol=0)


@pytest.mark.parametrize("window_s", [0.0, 1.0])
def test_rejected_wheel_sample_revokes_same_epoch_stop(window_s):
    raw = load_config("configs/example_sim_wheel_stop.yaml")
    raw["scenario"]["duration"] = 4.0
    raw["gnss"]["outages"] = [{"start": 0.0, "duration": 5.0}]
    raw["wheel"]["sigma"] = .01
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    wheel = _wheel_input(raw, truth, 900)
    wheel.speed[:] = 0.0
    wheel.speed[np.isclose(wheel.t, 2.0)] = 2.0
    cfg = dataclasses.replace(_filter_config(raw), zupt_odometry_window_s=window_s)
    batch = run(truth, imu, gnss, spec, gs, cfg, odometry=wheel, log_covariance=True)
    nav = StreamingNavigator.from_truth(truth, spec, gs, cfg)
    for j, t in enumerate(wheel.t):
        nav.push_odometry(t, wheel.speed[j], wheel.sigma[j], wheel.C_vb, wheel.lever_b)
    for t, accel, gyro in zip(imu.t, imu.accel, imu.gyro):
        nav.push_imu(t, accel, gyro)

    motion = batch.extra["motion"]
    assert motion["odometry_attempted"] - motion["odometry_accepted"] == 1
    times = np.asarray(motion["zupt_times"])
    assert np.any(np.isclose(times, 1.9))
    assert not np.any(np.isclose(times, 2.0))
    assert np.any(times > 2.0)
    assert nav.motion == motion
    np.testing.assert_allclose(nav.filter.P, batch.extra["covariance"][-1], atol=1e-10, rtol=0)
