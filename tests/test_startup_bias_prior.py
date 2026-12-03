"""Configured sensor grade must bound unobserved startup bias uncertainty."""
from dataclasses import replace

import numpy as np
import pytest

from ccgins.cli import _build_inputs, load_config
from ccgins.startup import sensor_startup


@pytest.mark.parametrize('earth_enabled', [False, True])
def test_poorer_bias_grade_is_not_hidden_by_startup_defaults(earth_enabled):
    raw = load_config('configs/example_sim.yaml')
    raw['scenario']['duration'] = 25.
    _, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    earth = dict(g=np.array([0., 0., -9.81]), w_ie=np.zeros(3)) if earth_enabled else None
    ref = sensor_startup(imu, gnss, gs.lever_arm, spec, gs, earth=earth)
    poor = replace(spec, gyro_bias_sigma=400., accel_bias_sigma=50.)
    res = sensor_startup(imu, gnss, gs.lever_arm, poor, gs, earth=earth)
    assert ref.status == res.status == 'ok'
    assert res.info['leveling'] == 'static'
    sig = np.sqrt(np.diag(res.P0))
    # These axes have no startup bias measurement. Increasing the supplied
    # turn-on distribution must not leave them ten times overconfident.
    assert np.all(sig[9:11] >= poor.gyro_bias_sigma * np.pi / 180 / 3600)
    assert np.all(sig[12:15] >= poor.accel_bias_sigma * 1e-3 * 9.81)
    if earth_enabled:
        assert sig[11] >= poor.gyro_bias_sigma * np.pi / 180 / 3600
    else:
        # A measured static z-rate supersedes the turn-on prior.
        assert res.P0[11, 11] == ref.P0[11, 11]
    np.testing.assert_array_equal(res.R, ref.R)
    np.testing.assert_array_equal(res.v, ref.v)
    np.testing.assert_array_equal(res.p, ref.p)
    np.testing.assert_array_equal(res.bg, ref.bg)


def test_default_startup_keeps_legacy_conservative_bias_floors():
    raw = load_config('configs/example_sim.yaml')
    raw['scenario']['duration'] = 25.
    _, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    # Legacy floors are the zero-diffusion limit; elapsed walk is additional.
    spec = replace(spec, gyro_bias_rw=0., accel_bias_rw=0.)
    res = sensor_startup(imu, gnss, gs.lever_arm, spec, gs)
    assert res.status == 'ok'
    np.testing.assert_allclose(np.diag(res.P0)[9:11], (40*np.pi/180/3600)**2)
    np.testing.assert_allclose(np.diag(res.P0)[12:15], (8e-3*9.81)**2)
