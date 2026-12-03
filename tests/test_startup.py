import copy
import dataclasses

import numpy as np
import pytest

from ccgins.cli import _build_inputs, load_config
from ccgins.geometry import so3_exp, so3_log
from ccgins.pipeline import Config, run
from ccgins.sim import ImuData, GnssData
from ccgins.startup import StartupConfig, detect_static_prefix, sensor_startup
from ccgins.stream import StreamingNavigator

RAW = load_config('configs/example_sim.yaml')


def _inputs(seed=900, duration=60.0):
    raw = copy.deepcopy(RAW)
    raw['scenario']['duration'] = duration
    raw['gnss']['outages'] = [{'start': 40.0, 'duration': 10.0}]
    return _build_inputs(raw, seed_override=seed)


def test_static_prefix_stops_at_motion_onset():
    rng = np.random.default_rng(0)
    n, dt = 600, .01
    accel = np.tile([0., 0., 9.81], (n, 1)) + rng.standard_normal((n, 3)) * .01
    gyro = rng.standard_normal((n, 3)) * 1e-3
    accel[350:, 0] += 1.5  # acceleration starts at 3.5 s
    end = detect_static_prefix(np.arange(n) * dt, gyro, accel, dt, .01, 1e-3, StartupConfig())
    assert end == 300


@pytest.mark.parametrize('pitch_deg', [-15., 0., 15.])
def test_steady_grade_startup_recovers_body_forward_speed(pitch_deg):
    """GNSS horizontal speed must be lifted onto the leveled forward axis."""
    from ccgins.geometry import euler_to_rot
    from ccgins.sim import ImuSpec, GnssSpec

    dt = .01
    t = np.arange(2001) * dt
    R = euler_to_rot(.05, np.radians(pitch_deg), .7)
    velocity = R @ np.array([10., 0., 0.])
    zeros = np.zeros((len(t), 3))
    accel = np.tile(R.T @ np.array([0., 0., 9.81]), (len(t), 1))
    imu = ImuData(t, zeros, accel, zeros, zeros, dt)
    idx = np.arange(0, len(t), 100)
    lever = np.array([.5, 0., 1.2])
    positions = t[idx, None] * velocity + R @ lever
    gnss = GnssData(t[idx], idx, positions, np.ones(len(idx), bool),
                    np.zeros(len(idx), bool), np.array([1., 1., 2.]))
    res = sensor_startup(imu, gnss, lever, ImuSpec(), GnssSpec())
    assert res.status == 'ok'
    assert res.info['leveling'] == 'steady_moving'
    np.testing.assert_allclose(res.R, R, atol=1e-12)
    np.testing.assert_allclose(res.v, velocity, atol=1e-12)
    np.testing.assert_allclose(res.p, t[res.k] * velocity, atol=1e-12)


def test_sensor_startup_is_close_to_truth_and_within_its_covariance():
    truth, imu, gnss, spec, gs = _inputs()
    res = sensor_startup(imu, gnss, gs.lever_arm, spec, gs)
    assert res.status == 'ok' and res.info['leveling'] == 'static'
    err = so3_log(truth.R[res.k] @ res.R.T)
    sig = np.sqrt(np.diag(res.P0))
    assert np.all(np.abs(err) < 3 * sig[:3])
    # right-invariant SE_2(3) errors (the filter's convention): X = Exp(xi) X_hat
    ev = truth.v[res.k] - res.v - np.cross(err, res.v)
    ep = truth.p[res.k] - res.p - np.cross(err, res.p)
    assert np.all(np.abs(ev) < 3 * sig[3:6])
    assert np.all(np.abs(ep) < 3 * sig[6:9])
    assert res.bg[0] == res.bg[1] == 0.0 and res.bg[2] != 0.0


def test_sensor_startup_never_reads_truth_state():
    truth, imu, gnss, spec, gs = _inputs()
    blind = dataclasses.replace(truth, R=np.full_like(truth.R, np.nan), v=np.full_like(truth.v, np.nan),
                                p=np.full_like(truth.p, np.nan), v_body=np.full_like(truth.v, np.nan),
                                gyro=np.full_like(truth.gyro, np.nan),
                                accel=np.full_like(truth.accel, np.nan))
    cfg = Config(pseudo='nhc', startup='sensor')
    log = run(blind, imu, gnss, spec, gs, cfg)
    ref = run(truth, imu, gnss, spec, gs, cfg)
    assert log.extra['startup']['status'] == 'ok'
    np.testing.assert_array_equal(log.p_est, ref.p_est)
    assert log.t[0] > log.extra['startup']['t']


def test_refusals_are_explicit():
    truth, imu, gnss, spec, gs = _inputs()
    no_fix = dataclasses.replace(gnss, valid=np.zeros_like(gnss.valid))
    res = sensor_startup(imu, no_fix, gs.lever_arm, spec, gs)
    assert res.status == 'refused' and 'course' in res.reason
    tilted = dataclasses.replace(imu, accel=imu.accel @ so3_exp(np.array([.6, 0, 0])))
    res = sensor_startup(tilted, gnss, gs.lever_arm, spec, gs)
    assert res.status == 'refused' and 'tilt' in res.reason
    slow = sensor_startup(imu, gnss, gs.lever_arm, spec, gs, StartupConfig(min_speed=1e3))
    assert slow.status == 'refused'
    log = run(truth, imu, no_fix, spec, gs, Config(pseudo='nhc', startup='sensor'))
    assert len(log.t) == 0 and log.extra['startup']['status'] == 'refused'


def _slice_from(imu, gnss, k0):
    sl = slice(k0, None)
    imu2 = ImuData(imu.t[sl] - imu.t[k0], imu.gyro[sl], imu.accel[sl], imu.gyro_bias[sl],
                   imu.accel_bias[sl], imu.dt)
    keep = gnss.idx > k0
    gnss2 = GnssData(gnss.t[keep] - imu.t[k0], gnss.idx[keep] - k0, gnss.pos[keep],
                     gnss.valid[keep], gnss.spoofed[keep], gnss.sigma)
    return imu2, gnss2


def test_moving_start_levels_on_a_steady_straight_window():
    truth, imu, gnss, spec, gs = _build_inputs(copy.deepcopy(RAW), seed_override=180001)
    k0 = 3500  # data stream starts at 35 s while driving
    imu2, gnss2 = _slice_from(imu, gnss, k0)
    res = sensor_startup(imu2, gnss2, gs.lever_arm, spec, gs)
    assert res.info['static_prefix_s'] < 2.0
    assert res.status == 'ok' and res.info['leveling'] == 'steady_moving'
    assert res.info['gyro_bias_init'].startswith('zero')
    err = so3_log(truth.R[res.k + k0] @ res.R.T)
    assert np.all(np.abs(err) < 3 * np.sqrt(np.diag(res.P0))[:3])


def test_moving_start_refuses_when_never_steady():
    truth, imu, gnss, spec, gs = _build_inputs(copy.deepcopy(RAW), seed_override=900)
    imu2, gnss2 = _slice_from(imu, gnss, 3500)
    res = sensor_startup(imu2, gnss2, gs.lever_arm, spec, gs)
    assert res.status == 'refused' and 'leveling' in res.reason


def test_sensor_startup_rejects_warm_only_options():
    truth, imu, gnss, spec, gs = _inputs()
    with pytest.raises(ValueError):
        run(truth, imu, gnss, spec, gs, Config(startup='sensor', p0_bias=(1e-4, 1e-2)))
    with pytest.raises(ValueError):
        run(truth, imu, gnss, spec, gs, Config(startup='bogus'))
    with pytest.raises(ValueError):
        StreamingNavigator.from_truth(truth, spec, gs, Config(startup='sensor'))


def test_quiet_translation_starts_without_waiting_for_future_motion():
    # Exact steady forward motion is indistinguishable from rest to the IMU.
    # GNSS establishes the forward course; a longer quiet recording must not
    # extend the leveling interval indefinitely and prevent an available fix.
    dt = .01
    t = np.arange(2001) * dt
    zeros = np.zeros((len(t), 3))
    accel = zeros.copy()
    accel[:, 2] = 9.81
    imu = ImuData(t, zeros, accel, zeros, zeros, dt)
    idx = np.arange(100, len(t), 100)
    pos = np.zeros((len(idx), 3))
    pos[:, 0] = 10 * t[idx]
    gnss = GnssData(t[idx], idx, pos, np.ones(len(idx), bool),
                    np.zeros(len(idx), bool), np.array([1., 1., 2.]))
    from ccgins.sim import ImuSpec, GnssSpec
    result = sensor_startup(imu, gnss, np.zeros(3), ImuSpec(), GnssSpec())
    assert result.status == 'ok' and result.t <= 30.
    assert result.info['leveling'] == 'steady_moving'
    assert result.info['static_prefix_s'] == result.t
    np.testing.assert_allclose(result.v, [10., 0., 0.], atol=1e-12)
    # Re-run with only data available at the accepted epoch (no future samples).
    imu_prefix = dataclasses.replace(imu, **{
        name: getattr(imu, name)[:result.k + 1]
        for name in ('t', 'gyro', 'accel', 'gyro_bias', 'accel_bias')})
    mask = gnss.t <= result.t
    gnss_prefix = dataclasses.replace(gnss, **{
        name: getattr(gnss, name)[mask]
        for name in ('t', 'idx', 'pos', 'valid', 'spoofed')})
    prefix = sensor_startup(imu_prefix, gnss_prefix, np.zeros(3), ImuSpec(), GnssSpec())
    assert prefix.status == 'ok' and prefix.t == result.t
    for name in ('R', 'v', 'p', 'bg', 'P0'):
        np.testing.assert_array_equal(getattr(result, name), getattr(prefix, name))
    # Future acceleration used to change the static-prefix branch and delay
    # this decision to 16 s, although all observations through 12 s agree.
    future_accel = accel.copy()
    future_accel[t >= 15., 0] = 1.
    future = sensor_startup(dataclasses.replace(imu, accel=future_accel), gnss,
                            np.zeros(3), ImuSpec(), GnssSpec())
    assert future.status == result.status and future.t == result.t
    assert future.info == result.info
    for name in ('R', 'v', 'p', 'bg', 'P0'):
        np.testing.assert_array_equal(getattr(result, name), getattr(future, name))


@pytest.mark.parametrize('fix_step,first_fix', [(100, 100), (50, 50), (100, 50)])
def test_quiet_constant_acceleration_is_not_used_as_gravity(fix_step, first_fix):
    from ccgins.sim import ImuSpec, GnssSpec
    dt = .01
    t = np.arange(2001) * dt
    zeros = np.zeros((len(t), 3))
    accel = zeros.copy()
    accel[:, 0], accel[:, 2] = 1., 9.81
    imu = ImuData(t, zeros, accel, zeros, zeros, dt)
    idx = np.arange(first_fix, len(t), fix_step)
    pos = np.zeros((len(idx), 3))
    pos[:, 0] = 10 * t[idx] + .5 * t[idx]**2
    gnss = GnssData(t[idx], idx, pos, np.ones(len(idx), bool),
                    np.zeros(len(idx), bool), np.array([1., 1., 2.]))
    result = sensor_startup(imu, gnss, np.zeros(3), ImuSpec(), GnssSpec())
    assert result.status == 'refused' and 'leveling' in result.reason


def test_acceleration_ending_between_blocks_cannot_backdate_static_alignment():
    from ccgins.sim import ImuSpec, GnssSpec
    dt = .01
    t = np.arange(2001) * dt
    z = np.zeros((len(t), 3))
    accel = z.copy()
    accel[:, 0] = t < 15.25
    accel[:, 2] = 9.81
    imu = ImuData(t, z, accel, z, z, dt)
    idx = np.arange(50, len(t), 50)
    gt = t[idx]
    pos = np.zeros((len(idx), 3))
    pos[:, 0] = 10 * gt + np.where(gt <= 15.25, .5 * gt**2,
                                  .5 * 15.25**2 + 15.25 * (gt - 15.25))
    gnss = GnssData(gt, idx, pos, np.ones(len(idx), bool),
                    np.zeros(len(idx), bool), np.array([1., 1., 2.]))
    result = sensor_startup(imu, gnss, np.zeros(3), ImuSpec(), GnssSpec())
    assert result.status == 'refused'
    assert result.info['static_accel_lower_mps2'] > StartupConfig().steady_max_accel


def test_sensor_startup_waits_for_aligned_live_tcn_window(monkeypatch):
    from ccgins import learning

    truth, imu, gnss, spec, gs = _inputs(duration=20.)
    start = sensor_startup(imu, gnss, gs.lever_arm, spec, gs)
    assert start.status == 'ok'
    cadence = 7
    calls = []
    predict = learning.predict

    def capture(model, raw, idx, *, attitude, bias):
        calls.append(raw.copy())
        return predict(model, raw, idx, attitude=attitude, bias=bias)

    monkeypatch.setattr(learning, 'predict', capture)
    config = Config(startup='sensor', pseudo='hybrid', pseudo_every=cadence,
                    monitor='dual')
    log = run(truth, imu, gnss, spec, gs, config, model=learning.MotionNetTCN())
    first_end = ((start.k + learning.WINDOW + cadence - 1) // cadence) * cadence
    raw = np.column_stack((imu.gyro, imu.accel))
    assert len(calls) == 2 * len(range(first_end, len(imu.t), cadence))
    assert calls and np.isfinite(log.p_est).all()
    for batch, end in enumerate(range(first_end, len(imu.t), cadence)):
        expected = raw[end - learning.WINDOW:end]
        np.testing.assert_array_equal(calls[2 * batch], expected)
        np.testing.assert_array_equal(calls[2 * batch + 1], expected)
