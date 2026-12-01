import copy
import dataclasses

import numpy as np
import pytest

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import NoiseParams
from ccgins.pipeline import run
from ccgins.sim import ImuSpec


def test_at_speed_matches_from_spec_and_simulator_sample_sigma():
    spec, dt = ImuSpec(), 0.01
    assert NoiseParams.at_speed(spec, 12.0, dt) == NoiseParams.from_spec(spec, dt=dt)
    d = spec.densities()
    for v in (0.0, 5.0, 19.0):
        n = NoiseParams.at_speed(spec, v, dt)
        # simulator sample sigma = d/sqrt(dt) + vib*speed  ->  density = sigma*sqrt(dt)
        assert n.accel == pytest.approx((d['accel'] / np.sqrt(dt) + spec.vib_accel_per_mps * v) * np.sqrt(dt))
        assert n.gyro == pytest.approx((d['gyro'] / np.sqrt(dt) + spec.vib_gyro_per_mps * np.pi / 180 * v) * np.sqrt(dt))
    assert NoiseParams.at_speed(spec, 0.0, dt).accel < NoiseParams.at_speed(spec, 19.0, dt).accel
    with pytest.raises(ValueError):
        NoiseParams.at_speed(spec, -1.0, dt)


def test_pipeline_speed_scheduled_q_is_opt_in_and_changes_only_when_enabled():
    raw = copy.deepcopy(load_config('configs/example_sim.yaml'))
    raw['scenario']['duration'] = 60.0
    raw['gnss']['outages'] = [{'start': 40.0, 'duration': 10.0}]
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    cfg = _filter_config(raw)
    assert cfg.speed_scheduled_q is False
    a = run(truth, imu, gnss, spec, gs, cfg)
    b = run(truth, imu, gnss, spec, gs, cfg)
    c = run(truth, imu, gnss, spec, gs, dataclasses.replace(cfg, speed_scheduled_q=True))
    np.testing.assert_array_equal(a.p_est, b.p_est)
    assert not np.allclose(a.P_pos, c.P_pos)
    assert np.isfinite(c.p_est).all()
