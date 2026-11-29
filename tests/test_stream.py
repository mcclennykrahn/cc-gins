import numpy as np
import pytest

from ccgins.pipeline import Config, run
from ccgins.sim import GnssSpec, ImuSpec, generate_trajectory, simulate_gnss, simulate_imu
from ccgins.stream import StreamingNavigator

DURATION = 40.0
SEED = 12


def _data():
    truth = generate_trajectory(DURATION, seed=SEED)
    imu_spec = ImuSpec()
    gnss_spec = GnssSpec(rate_hz=1.0)
    imu = simulate_imu(truth, imu_spec, seed=SEED)
    gnss = simulate_gnss(truth, gnss_spec, seed=SEED)
    cfg = Config(filter="inekf", pseudo="none", monitor="none", adaptive_r=False)
    return truth, imu_spec, gnss_spec, imu, gnss, cfg


def _feed(nav, truth, imu, captured=None):
    for k in range(len(truth.t)):
        nav.push_imu(truth.t[k], imu.accel[k], imu.gyro[k])
        if captured is not None and k % 10 == 0:
            captured[k] = nav.get_state()


def _gnss_args(gnss, m):
    return gnss.t[m], gnss.pos[m], np.diag(gnss.sigma ** 2)


def test_stream_matches_batch():
    truth, imu_spec, gnss_spec, imu, gnss, cfg = _data()
    log = run(truth, imu, gnss, imu_spec, gnss_spec, cfg)

    nav = StreamingNavigator.from_truth(truth, imu_spec, gnss_spec, cfg)
    for m in range(len(gnss.t)):
        nav.push_gnss(*_gnss_args(gnss, m))
    states = {}
    _feed(nav, truth, imu, states)

    kk = np.rint(log.t / truth.dt).astype(int)
    pos = np.array([states[k].position for k in kk])
    vel = np.array([states[k].velocity for k in kk])
    pos_cov = np.array([states[k].position_covariance for k in kk])

    np.testing.assert_allclose(pos, log.p_est, atol=1e-8, rtol=0)
    np.testing.assert_allclose(vel, log.v_est, atol=1e-8, rtol=0)
    np.testing.assert_allclose(pos_cov, log.P_pos, atol=1e-8, rtol=0)


def test_out_of_order_gnss_matches_in_order():
    truth, imu_spec, gnss_spec, imu, gnss, cfg = _data()

    ordered = StreamingNavigator.from_truth(truth, imu_spec, gnss_spec, cfg)
    shuffled = StreamingNavigator.from_truth(truth, imu_spec, gnss_spec, cfg)
    for m in range(len(gnss.t)):
        ordered.push_gnss(*_gnss_args(gnss, m))
    rng = np.random.default_rng(7)
    for m in rng.permutation(len(gnss.t)):
        shuffled.push_gnss(*_gnss_args(gnss, m))

    _feed(ordered, truth, imu)
    _feed(shuffled, truth, imu)

    a, b = ordered.get_state(), shuffled.get_state()
    assert a.t == b.t
    np.testing.assert_allclose(a.position, b.position, atol=1e-12, rtol=0)
    np.testing.assert_allclose(a.velocity, b.velocity, atol=1e-12, rtol=0)
    np.testing.assert_allclose(a.attitude, b.attitude, atol=1e-12, rtol=0)
    np.testing.assert_allclose(a.covariance, b.covariance, atol=1e-12, rtol=0)
    np.testing.assert_allclose(a.position_covariance, b.position_covariance, atol=1e-12, rtol=0)


def test_stream_rejects_buffered_gnss_before_first_imu_and_can_retry():
    truth, imu_spec, gnss_spec, imu, _, cfg = _data()
    nav = StreamingNavigator.from_truth(truth, imu_spec, gnss_spec, cfg)
    t = 100.
    fix = (t, truth.p[0], 1.)
    nav.push_gnss(*fix)
    initial_position = nav.filter.p.copy()
    with pytest.raises(ValueError, match="GNSS precedes first IMU epoch"):
        nav.push_imu(t + truth.dt, imu.accel[0], imu.gyro[0])
    with pytest.raises(RuntimeError, match="no IMU sample"):
        nav.get_state()
    np.testing.assert_array_equal(nav.filter.p, initial_position)

    nav.push_imu(t, imu.accel[0], imu.gyro[0])
    reference = StreamingNavigator.from_truth(truth, imu_spec, gnss_spec, cfg)
    reference.push_imu(t, imu.accel[0], imu.gyro[0])
    reference.push_gnss(*fix)
    assert nav.get_state().t == t
    np.testing.assert_array_equal(nav.get_state().position, reference.get_state().position)
    np.testing.assert_array_equal(nav.get_state().covariance, reference.get_state().covariance)


@pytest.mark.parametrize("timestamp", [np.nan, np.inf, -np.inf])
def test_stream_rejects_nonfinite_sensor_timestamps(timestamp):
    truth, imu_spec, gnss_spec, imu, _, cfg = _data()
    nav = StreamingNavigator.from_truth(truth, imu_spec, gnss_spec, cfg)
    with pytest.raises(ValueError, match="finite GNSS timestamp"):
        nav.push_gnss(timestamp, truth.p[0], 1.)
    with pytest.raises(ValueError, match="finite IMU timestamp"):
        nav.push_imu(timestamp, imu.accel[0], imu.gyro[0])
    nav.push_imu(truth.t[0], imu.accel[0], imu.gyro[0])
    assert nav.get_state().t == truth.t[0]


@pytest.mark.parametrize("current", [False, True])
@pytest.mark.parametrize("pos,cov,message", [
    ([np.nan, 0., 0.], 1., "finite GNSS position"),
    ([0., 0., 0.], [1., np.inf, 1.], "finite GNSS position"),
    ([0., 0., 0.], [[1., .1, 0.], [0., 1., 0.], [0., 0., 1.]], "symmetric"),
    ([0., 0., 0.], [1., -1., 1.], "positive-semidefinite"),
])
def test_invalid_gnss_payload_can_be_retried(current, pos, cov, message):
    truth, ims, gs, imu, gnss, cfg = _data()
    nav = StreamingNavigator.from_truth(truth, ims, gs, cfg)
    reference = StreamingNavigator.from_truth(truth, ims, gs, cfg)
    epoch = truth.t[1]
    for stream in (nav, reference):
        stream.push_imu(truth.t[0], imu.accel[0], imu.gyro[0])
        if current:
            stream.push_imu(epoch, imu.accel[1], imu.gyro[1])
    with pytest.raises(ValueError, match=message):
        nav.push_gnss(epoch, pos, cov)
    for stream in (nav, reference):
        stream.push_gnss(epoch, gnss.pos[0], gnss.sigma**2)
        if not current:
            stream.push_imu(epoch, imu.accel[1], imu.gyro[1])
    np.testing.assert_array_equal(nav.get_state().position, reference.get_state().position)
    np.testing.assert_array_equal(nav.get_state().covariance, reference.get_state().covariance)


def test_buffered_sensor_samples_are_snapshotted():
    truth, ims, gs, imu, gnss, cfg = _data()
    nav = StreamingNavigator.from_truth(truth, ims, gs, cfg)
    reference = StreamingNavigator.from_truth(truth, ims, gs, cfg)
    acc, gyro, pos = imu.accel[0].copy(), imu.gyro[0].copy(), gnss.pos[0].copy()
    for stream in (nav, reference):
        stream.push_imu(truth.t[0], acc, gyro)
        stream.push_gnss(truth.t[1], pos, gnss.sigma**2)
        if stream is reference:
            stream.push_imu(truth.t[1], imu.accel[1], imu.gyro[1])
    acc.fill(999.)
    gyro.fill(999.)
    pos.fill(999.)
    nav.push_imu(truth.t[1], imu.accel[1], imu.gyro[1])
    np.testing.assert_array_equal(nav.get_state().position, reference.get_state().position)
    np.testing.assert_array_equal(nav.get_state().attitude, reference.get_state().attitude)


def test_invalid_imu_payload_leaves_valid_interval_available_for_retry():
    truth, ims, gs, imu, _, cfg = _data()
    nav = StreamingNavigator.from_truth(truth, ims, gs, cfg)
    nav.push_imu(truth.t[0], imu.accel[0], imu.gyro[0])
    with pytest.raises(ValueError, match="finite IMU acceleration"):
        nav.push_imu(truth.t[1], [np.inf, 0., 0.], imu.gyro[1])
    assert nav.get_state().t == truth.t[0]
    nav.push_imu(truth.t[1], imu.accel[1], imu.gyro[1])
    assert nav.get_state().t == truth.t[1]


def test_base_stream_accepts_rank_deficient_gnss_covariance():
    truth, ims, gs, imu, gnss, cfg = _data()
    nav = StreamingNavigator.from_truth(truth, ims, gs, cfg)
    nav.push_imu(truth.t[0], imu.accel[0], imu.gyro[0])
    nav.push_gnss(truth.t[0], gnss.pos[0], [0., 1., 1.])
    assert np.isfinite(nav.get_state().covariance).all()
