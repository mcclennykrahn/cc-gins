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


def test_pipeline_wheel_scale_requires_odometry():
    truth, imu, gnss, spec, gs, odo = _scenario()
    cfg = Config(pseudo='nhc', wheel_scale_state=True)
    with pytest.raises(ValueError):
        run(truth, imu, gnss, spec, gs, cfg)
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


def test_wheel_geometry_is_independent_of_inertial_earth_rate():
    # Identical physical motion, different inertial sensor reference. A wheel
    # attached to the vehicle must measure identical motion in both worlds.
    earth = dict(g=np.array([0., 0., -9.81]), w_ie=np.array([0., 7.292115e-5, 0.]))
    spec = WheelSpec(sigma=1e-12, scale_sigma=0., scale_rw=0., slip_per_mps2=0.,
                     lever_arm=np.array([0., .3, 1.]))
    flat = generate_trajectory(3., seed=19, vmax=0.)
    rotating = generate_trajectory(3., seed=19, vmax=0., earth=earth)
    np.testing.assert_array_equal(flat.R, rotating.R)
    assert np.max(abs(flat.gyro - rotating.gyro)) > 1e-5
    np.testing.assert_array_equal(simulate_wheel(flat, spec).speed,
                                  simulate_wheel(rotating, spec).speed)


def test_wheel_turning_geometry_and_terminal_hold():
    from ccgins.geometry import so3_exp
    from ccgins.sim import Truth
    t = np.arange(101) * .01
    rate = .4
    R = np.array([so3_exp(np.array([0., 0., rate * epoch])) for epoch in t])
    vb = np.tile([8., 0., 0.], (len(t), 1))
    zeros = np.zeros_like(vb)
    # Deliberately unrelated inertial gyro: wheel geometry must come from R.
    truth = Truth(t, R, np.einsum('nij,nj->ni', R, vb), zeros, vb,
                  np.tile([0., 0., 100.], (len(t), 1)), zeros, .01)
    spec = WheelSpec(sigma=1e-12, scale_sigma=0., scale_rw=0., slip_per_mps2=0.,
                     lever_arm=np.array([0., 2., 0.]))
    wheel = simulate_wheel(truth, spec)
    assert wheel.t[-1] == 1.
    np.testing.assert_allclose(wheel.speed, 8.-rate*2., atol=1e-10, rtol=0)


@pytest.mark.parametrize('kind', ['eskf', 'inekf'])
@pytest.mark.parametrize('colored', [False, True])
def test_stream_calibrated_wheel_full_state_parity(kind, colored):
    truth = generate_trajectory(25., seed=998103)
    spec = ImuSpec()
    gs = GnssSpec(outages=[(12., 10.)])
    imu = simulate_imu(truth, spec, seed=998103)
    gnss = simulate_gnss(truth, gs, seed=998103)
    wheel = simulate_wheel(truth, WheelSpec(), seed=998103)
    wheel.valid[::7] = False  # missing wheel rows are not held as fresh aiding
    cfg = Config(filter=kind, pseudo='nhc', gnss_colored=colored,
                 wheel_scale_state=True)
    batch = run(truth, imu, gnss, spec, gs, cfg, odometry=wheel, log_covariance=True)
    nav = StreamingNavigator.from_truth(truth, spec, gs, cfg)
    fixes = {int(k): j for j, k in enumerate(gnss.idx) if gnss.valid[j]}
    wheels = {int(k): j for j, k in enumerate(np.rint(wheel.t / truth.dt).astype(int))}
    snapshots = []
    for k, epoch in enumerate(truth.t):
        if k in fixes:
            j = fixes[k]
            nav.push_gnss(epoch, gnss.pos[j], np.diag(gnss.sigma**2))
        if k in wheels:
            j = wheels[k]
            nav.push_odometry(epoch, wheel.speed[j], wheel.sigma[j],
                              wheel.C_vb, wheel.lever_b, bool(wheel.valid[j]))
        nav.push_imu(epoch, imu.accel[k], imu.gyro[k])
        if k > 0 and k % 10 == 0:
            snapshots.append(nav.get_state())
    assert snapshots[-1].covariance.shape == ((19, 19) if colored else (16, 16))
    np.testing.assert_allclose([s.position for s in snapshots], batch.p_est, atol=1e-9, rtol=0)
    np.testing.assert_allclose([s.velocity for s in snapshots], batch.v_est, atol=1e-9, rtol=0)
    np.testing.assert_allclose([s.covariance for s in snapshots],
                              batch.extra['covariance'], atol=1e-9, rtol=0)
    np.testing.assert_allclose([np.r_[s.gyro_bias, s.accel_bias] for s in snapshots],
                              batch.extra['bias_est'], atol=1e-10, rtol=0)
    assert nav.motion['odometry_accepted'] == batch.extra['motion']['odometry_accepted']


@pytest.mark.parametrize('kwargs', [dict(wheel_scale_sigma=0.), dict(wheel_scale_rw=-1.),
                                    dict(wheel_scale_sigma=np.nan)])
def test_stream_wheel_scale_rejects_invalid_prior(kwargs):
    truth = generate_trajectory(1., seed=3)
    with pytest.raises(ValueError, match='wheel scale'):
        StreamingNavigator.from_truth(truth, ImuSpec(), GnssSpec(),
                                     Config(wheel_scale_state=True, **kwargs))


def test_learned_stream_scale_state_stays_explicitly_unsupported():
    from ccgins.stream_learning import LearnedStreamingNavigator
    with pytest.raises(ValueError, match='wheel scale-factor state'):
        LearnedStreamingNavigator(model=None,
            motion_cfg=Config(pseudo='learned_vel', wheel_scale_state=True))
