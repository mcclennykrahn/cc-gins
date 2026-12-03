"""Startup must account for bias diffusion before its accepted epoch."""
from dataclasses import replace

import numpy as np
import pytest

from ccgins.cli import _build_inputs, load_config
from ccgins.startup import sensor_startup


@pytest.mark.parametrize('earth_enabled', [False, True])
def test_startup_bias_variances_include_elapsed_random_walk(earth_enabled):
    raw = load_config('configs/example_sim.yaml')
    raw['scenario']['duration'] = 25.
    _, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    earth = dict(g=np.array([0., 0., -9.81]), w_ie=np.zeros(3)) if earth_enabled else None
    # Change only supplied diffusion densities; sensor observations remain fixed.
    zero = replace(spec, gyro_bias_rw=0., accel_bias_rw=0.)
    walk = replace(spec, gyro_bias_rw=3000., accel_bias_rw=5.)
    ref = sensor_startup(imu, gnss, gs.lever_arm, zero, gs, earth=earth)
    res = sensor_startup(imu, gnss, gs.lever_arm, walk, gs, earth=earth)
    assert ref.status == res.status == 'ok'
    assert ref.k == res.k
    for field in ('R', 'v', 'p', 'bg'):
        np.testing.assert_array_equal(getattr(res, field), getattr(ref, field))
    d = walk.densities()
    age = (res.k + 1) * imu.dt  # simulator draws the first walk increment at sample zero
    delta = np.diag(res.P0 - ref.P0)
    np.testing.assert_allclose(delta[9:11], d['gyro_bias_rw']**2 * age)
    np.testing.assert_allclose(delta[12:15], d['accel_bias_rw']**2 * age)
    if earth_enabled:
        np.testing.assert_allclose(delta[11], d['gyro_bias_rw']**2 * age)
    else:
        n = round(res.info['static_prefix_s'] / imu.dt)
        # Independent covariance calculation for current walk minus sample mean.
        cov = np.minimum.outer(np.arange(n) + 1, np.arange(n) + 1) * imu.dt
        expected_time = age + cov.mean() - 2 * ((np.arange(n) + 1) * imu.dt).mean()
        np.testing.assert_allclose(delta[11], d['gyro_bias_rw']**2 * expected_time)


def test_static_bias_age_variance_matches_monte_carlo():
    from ccgins.startup import _static_bias_walk_time

    rng = np.random.default_rng(78231)
    n, k, dt = 8, 15, .2
    samples = np.cumsum(rng.normal(size=(60000, k + 1)) * np.sqrt(dt), axis=1)
    error = samples[:, k] - samples[:, :n].mean(axis=1)
    assert np.var(error) == pytest.approx(_static_bias_walk_time(n, k, dt), rel=.02)
    # One sample estimates bias at that sample, then only the following walk remains.
    assert _static_bias_walk_time(1, 4, dt) == pytest.approx(4 * dt)
    assert _static_bias_walk_time(1, 0, dt) == 0.
