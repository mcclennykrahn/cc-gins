import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from ccgins.filters import NoiseParams, make_filter
from ccgins.pipeline import Config, initial_state, run
from ccgins.sim import GnssSpec, ImuSpec, generate_trajectory, simulate_gnss, simulate_imu
from ccgins.stream import StreamingNavigator
from ccgins.wheel import WheelSpec, simulate_wheel
from ccgins.zupt import mounted_odometry_update

ROOT = Path(__file__).resolve().parents[1]


def test_ideal_wheel_reproduces_true_point_speed():
    truth = generate_trajectory(40.0, seed=5)
    spec = WheelSpec(sigma=1e-12, scale_sigma=0., scale_rw=0., slip_per_mps2=0.,
                     lever_arm=np.array([-1.2, .3, -.4]))
    odo = simulate_wheel(truth, spec, seed=5)
    idx = np.round(odo.t / truth.dt).astype(int)
    expected = (truth.v_body[idx] + np.cross(truth.gyro[idx], spec.lever_arm))[:, 0]
    np.testing.assert_allclose(odo.speed, expected, atol=1e-9)
    assert odo.t[0] == pytest.approx(0.1) and np.all(np.diff(idx) == 10)


def test_wheel_scale_factor_is_applied_and_hidden_from_filter_inputs():
    truth = generate_trajectory(20.0, seed=6)
    spec = WheelSpec(sigma=1e-12, scale_sigma=.02, scale_rw=0., slip_per_mps2=0.,
                     lever_arm=np.zeros(3))
    odo = simulate_wheel(truth, spec, seed=6)
    idx = np.round(odo.t / truth.dt).astype(int)
    s = odo.true_scale[0]
    assert s != 0
    np.testing.assert_allclose(odo.speed, (1 + s) * truth.v_body[idx, 0], atol=1e-9)


@pytest.mark.parametrize('kw', [dict(rate_hz=0.), dict(sigma=0.), dict(scale_sigma=-1.),
                                dict(slip_per_mps2=np.nan), dict(lever_arm=np.zeros(2))])
def test_invalid_wheel_spec_rejected(kw):
    with pytest.raises(ValueError):
        simulate_wheel(generate_trajectory(5.0, seed=1), WheelSpec(**kw))


def test_scale_state_jacobian_and_convergence():
    truth = generate_trajectory(5.0, seed=3)
    R, v, p, P = initial_state(truth, 0)
    f = make_filter('inekf', np.eye(3), np.array([10., 0., 0.]), np.zeros(3), np.eye(15) * 1e-8,
                    NoiseParams.from_spec(ImuSpec(), dt=.01))
    f.enable_colored_gnss(.5, 30.)
    f.enable_wheel_scale(.01, 0.)
    assert f.P.shape == (19, 19) and f.wheel_scale_index == 18
    for _ in range(200):
        mounted_odometry_update(f, 10.2, .05, np.zeros(3), np.eye(3), np.zeros(3), gate=None)
    assert f.wheel_scale == pytest.approx(.02, abs=1e-3)
    with pytest.raises(ValueError):
        f.enable_wheel_scale(.01)
    g = make_filter('inekf', R, v, p, P, NoiseParams.from_spec(ImuSpec(), dt=.01))
    g.enable_wheel_scale(.01)
    with pytest.raises(ValueError):
        g.enable_colored_gnss(.5, 30.)  # colored block must come first


def _scenario():
    truth = generate_trajectory(70.0, seed=8)
    spec, gs = ImuSpec(), GnssSpec(outages=[(40., 25.)])
    return (truth, simulate_imu(truth, spec, seed=8), simulate_gnss(truth, gs, seed=8), spec, gs,
            simulate_wheel(truth, WheelSpec(), seed=8))


def test_pipeline_wheel_scale_requires_odometry_and_stream_rejects_it():
    truth, imu, gnss, spec, gs, odo = _scenario()
    cfg = Config(pseudo='nhc', wheel_scale_state=True)
    with pytest.raises(ValueError):
        run(truth, imu, gnss, spec, gs, cfg)
    with pytest.raises(ValueError):
        StreamingNavigator.from_truth(truth, spec, gs, cfg)
    log = run(truth, imu, gnss, spec, gs, cfg, odometry=odo, log_covariance=True)
    assert log.extra['covariance'].shape[1:] == (16, 16)
    assert log.extra['motion']['odometry_accepted'] > 0.99 * log.extra['motion']['odometry_attempted']
    base = run(truth, imu, gnss, spec, gs, dataclasses.replace(cfg, wheel_scale_state=False))
    m = (log.t >= 40.) & (log.t < 65.)
    h = lambda L: np.sqrt(np.mean(np.sum((L.p_est - L.p_true)[m, :2]**2, axis=1)))
    assert h(log) < h(base)


def test_cli_runs_separate_wheel_configuration(tmp_path):
    raw = yaml.safe_load((ROOT / 'configs/example_sim_wheel.yaml').read_text())
    raw['scenario']['duration'] = 45.0
    raw['gnss']['outages'] = [{'start': 35.0, 'duration': 8.0}]
    config = tmp_path / 'wheel.yaml'
    config.write_text(yaml.safe_dump(raw))
    env = dict(os.environ, PYTHONPATH=str(ROOT) + os.pathsep + os.environ.get('PYTHONPATH', ''))
    out = tmp_path / 'out'
    proc = subprocess.run([sys.executable, '-m', 'ccgins.cli', 'run', '--config', str(config),
                           '--out', str(out)], cwd=ROOT, env=env, capture_output=True,
                          text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    payload = json.loads((out / 'metrics.json').read_text())
    assert payload['scenario']['extra_sensors'] == [
        'simulated wheel odometer (separate configuration)']
    raw['wheel']['bogus'] = 1
    config.write_text(yaml.safe_dump(raw))
    proc = subprocess.run([sys.executable, '-m', 'ccgins.cli', 'run', '--config', str(config),
                           '--out', str(out)], cwd=ROOT, env=env, capture_output=True,
                          text=True, timeout=120)
    assert proc.returncode != 0
