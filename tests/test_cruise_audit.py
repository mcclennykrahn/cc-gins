import numpy as np
import pytest
from ccgins.filters import mechanize
from scripts.audit_cruise import cruise_truth, flat_earth
from ccgins.cli import load_config, _filter_config


def test_cruise_truth_mechanization_and_distance():
    truth = cruise_truth(np.arange(0, 31, .01), 20.)
    R, v, p = truth.R[0], truth.v[0], truth.p[0]
    for k in range(len(truth.t)-1):
        R, v, p = mechanize(R, v, p, truth.gyro[k], truth.accel[k], truth.dt)
    np.testing.assert_allclose(p, truth.p[-1], atol=1e-9)
    np.testing.assert_allclose(v, truth.v[-1], atol=1e-10)
    assert abs(p[0] - (20 * truth.t[-1] - 20**2 / 3)) < .0001
    np.testing.assert_array_equal(truth.v_body[truth.t >= 30, 0], 20.)
    np.testing.assert_array_equal(truth.v_body[:, 1:], 0.)


def test_example_config_flat_earth():
    cfg = _filter_config(load_config('configs/example_sim.yaml'))
    earth = flat_earth(cfg)
    assert earth['w_ie'] is None
    np.testing.assert_array_equal(earth['g'], [0, 0, -9.81])


@pytest.mark.parametrize('t,speed', [([0, 1, 3], 20), ([1, 2], 20),
                                    ([0, 0], 20), ([0, 1], -1),
                                    ([0, np.nan], 20), ([0, 1], np.inf)])
def test_cruise_rejects_invalid_controls(t, speed):
    with pytest.raises(ValueError):
        cruise_truth(t, speed)
