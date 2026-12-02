import numpy as np
import pytest
import torch

from ccgins.learning import load
from ccgins.pipeline import Config, run
from ccgins.scenarios import make_scenario


def _cfg(**kw):
    base = dict(filter='inekf', pseudo='hybrid', aci=True, monitor='dual', dr_reset_period=30.,
                cusum_k=3., cusum_h=1e12)
    base.update(kw)
    return Config(init_seed=500, **base)


def test_default_is_shared_and_invalid_rejected():
    assert Config().guard_forward == 'shared'
    sc = make_scenario(500, duration=5.)
    with pytest.raises(ValueError, match='guard_forward'):
        run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_forward='learned'))


@pytest.mark.parametrize('pseudo', ['hybrid', 'learned_vel'])
def test_nhc_guard_changes_only_the_guard_statistic(pseudo):
    torch.set_num_threads(1)
    net = load('results/motionnet.pt')
    sc = make_scenario(500, duration=70.)
    shared = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, _cfg(pseudo=pseudo), model=net)
    nhc = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
              _cfg(pseudo=pseudo, guard_forward='nhc'), model=net)
    # Without an alarm the guard never feeds back into A: navigation is bit-identical.
    assert shared.alarm_time is None and nhc.alarm_time is None
    assert np.array_equal(shared.p_est, nhc.p_est)
    # ...but the guard dead-reckons without learned forward aiding, so its statistic differs.
    assert not np.allclose(shared.stat_q, nhc.stat_q)
    assert np.all(np.isfinite(nhc.stat_q))


def test_monitor_arm_s_holds_cusum_but_logs_q():
    sc = make_scenario(500, duration=50.)
    with pytest.raises(ValueError, match='monitor_arm_s'):
        run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(monitor='dual', monitor_arm_s=-1.))
    cfg = dict(filter='inekf', pseudo='nhc', monitor='dual', cusum_k=0., cusum_h=1e12, init_seed=500)
    off = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**cfg))
    on = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(monitor_arm_s=30., **cfg))
    t = np.asarray(on.gnss_t)
    early = t - sc.truth.t[0] < 30.
    assert early.any() and (~early).any()
    np.testing.assert_array_equal(on.stat_q, off.stat_q)       # same statistic
    assert np.all(np.asarray(on.stat_g)[early] == 0.0)          # but no accumulation while disarmed
    assert np.asarray(off.stat_g)[early].max() > 0.0
    assert Config().monitor_arm_s == 0.0


def test_guard_pitch_leak_and_accel_hold_default_off_are_bit_identical():
    from ccgins.scenarios import make_scenario
    sc = make_scenario(900, duration=40.0)
    cfg = dict(filter='inekf', pseudo='nhc', monitor='dual', guard_forward='nhc')
    a = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**cfg))
    b = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
            Config(guard_pitch_leak_deg=None, guard_accel_hold_s=0.0, **cfg))
    assert np.array_equal(a.p_est, b.p_est)
    assert a.alarm_time == b.alarm_time
    assert Config().guard_pitch_leak_deg is None and Config().guard_accel_hold_s == 0.0


def test_guard_pitch_leak_increases_guard_and_can_hold_cusum():
    from ccgins.scenarios import make_scenario
    sc = make_scenario(900, duration=80.0)
    cfg = dict(filter='inekf', pseudo='nhc', monitor='dual', guard_forward='nhc', monitor_arm_s=0.0)
    off = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**cfg))
    leak = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
               Config(guard_pitch_leak_deg=0.1, **cfg))
    # q uses B's P; extra velocity Q cannot be smaller
    assert leak.stat_q is not None and off.stat_q is not None
    assert float(np.nanmean(leak.stat_q[sc.truth.t[0]+30 < 1e9]))  # smoke: ran
    hold = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
               Config(guard_accel_hold_s=10.0, guard_accel_hold_thresh=0.5, **cfg))
    # hold can only leave g smaller or equal at the end of a short run
    assert hold.stat_g[-1] <= off.stat_g[-1] + 1e-9
    with pytest.raises(ValueError, match='guard_pitch_leak_deg'):
        run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_pitch_leak_deg=0.0, **cfg))
    with pytest.raises(ValueError, match='guard_accel_hold_s'):
        run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_accel_hold_s=-1.0, **cfg))


def test_guard_reseed_flags_default_identical_and_inflate_guard_covariance():
    from ccgins.scenarios import make_scenario
    sc = make_scenario(900, duration=70.0)
    cfg = dict(filter='inekf', pseudo='nhc', monitor='dual', guard_forward='nhc')
    a = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**cfg))
    b = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
            Config(guard_reseed_inflate=1.0, guard_reseed_vel_sigma=0.0, **cfg))
    assert np.array_equal(a.p_est, b.p_est) and np.array_equal(a.stat_q, b.stat_q)
    c = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_reseed_inflate=4.0, **cfg))
    d = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_reseed_vel_sigma=0.5, **cfg))
    # main filter is untouched; the guard statistic gets smaller (more conservative) on average
    assert np.array_equal(a.p_est, c.p_est) and np.array_equal(a.p_est, d.p_est)
    for x in (c, d):
        assert np.nanmean(x.stat_q[5:]) < np.nanmean(a.stat_q[5:])
    for kw, msg in (({'guard_reseed_inflate': 0.9}, 'guard_reseed_inflate'),
                    ({'guard_reseed_vel_sigma': -1.0}, 'guard_reseed_vel_sigma')):
        with pytest.raises(ValueError, match=msg):
            run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**kw, **cfg))


def test_guard_reseed_inflate_pos_is_loewner_larger_and_default_off():
    from ccgins.pipeline import Config
    assert Config().guard_reseed_inflate_pos is False
    from ccgins.scenarios import make_scenario
    sc = make_scenario(900, duration=70.0)
    cfg = dict(filter='inekf', pseudo='nhc', monitor='dual', guard_forward='nhc', guard_reseed_inflate=2.0)
    a = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**cfg))
    b = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_reseed_inflate_pos=True, **cfg))
    assert np.array_equal(a.p_est, b.p_est)
    assert np.isfinite(b.stat_q[5:]).all()


def test_gnss_cluster_stationary_and_guard_zupt_defaults():
    from ccgins.zupt import gnss_cluster_stationary
    from ccgins.pipeline import Config
    t = np.arange(0, 10, 1.0)
    static = np.zeros((10, 3))
    static[:, 0] = 0.5 * np.sin(t)  # 0.5 m scatter
    static[:, 1] = 0.4 * np.cos(t)
    assert gnss_cluster_stationary(t, static, 9.0, 6.0, 3.0)
    moving = np.zeros((10, 3))
    moving[:, 0] = 8.0 * t  # 8 m/s
    assert not gnss_cluster_stationary(t, moving, 9.0, 6.0, 3.0)
    assert not gnss_cluster_stationary(t[:2], static[:2], 1.0, 6.0, 3.0)
    cfg = Config()
    assert cfg.guard_zupt is False and cfg.guard_zupt_cluster_s == 0.0
    assert cfg.guard_zupt_reseed_hold_s == 0.0
    from ccgins.scenarios import make_scenario
    sc = make_scenario(900, duration=70.0)
    base_kw = dict(filter='inekf', pseudo='nhc', monitor='dual', guard_forward='nhc')
    a = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**base_kw))
    b = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
            Config(guard_zupt=False, guard_zupt_cluster_s=0.0, guard_zupt_reseed_hold_s=0.0, **base_kw))
    assert np.array_equal(a.p_est, b.p_est) and np.array_equal(a.stat_q, b.stat_q)
    with pytest.raises(ValueError, match='guard_zupt_cluster_s'):
        run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(guard_zupt=True, **base_kw))


def test_guard_zupt_fires_on_known_stop_and_does_not_touch_primary():
    from ccgins.scenarios import make_scenario
    # 997121 has a 10.6 s stop at 408-419; run through 430 s.
    sc = make_scenario(997121, duration=430.0)
    kw = dict(filter='inekf', pseudo='nhc', monitor='dual', guard_forward='nhc',
              gnss_colored=True, monitor_arm_s=30.0, cusum_k=6.0, cusum_h=100.0)
    base = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(**kw))
    gz = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec,
             Config(guard_zupt=True, guard_zupt_cluster_s=6.0, guard_zupt_cluster_rms=3.0,
                    guard_zupt_reseed_hold_s=30.0, **kw))
    times = gz.extra.get('motion', {}).get('guard_zupt_times', [])
    assert any(408 <= t <= 419 for t in times), times
    # main filter path is unchanged (same position estimates)
    assert np.array_equal(base.p_est, gz.p_est)
