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
