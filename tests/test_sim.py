import subprocess
import sys

import numpy as np
import pytest

from ccgins.filters import mechanize
from ccgins.sim import generate_trajectory


def test_coarse_grid_segments_include_initial_stop_and_finish():
    # Bound the test even if a segment loop stops advancing again.
    subprocess.run([sys.executable, "-c", """
import numpy as np
from ccgins.sim import generate_trajectory

truth = generate_trajectory(duration=60., dt=30., seed=900)
np.testing.assert_array_equal(truth.t, [0., 30., 60.])
np.testing.assert_array_equal(truth.v[0], [0., 0., 0.])
assert np.isfinite(truth.gyro).all()
assert np.isfinite(truth.accel).all()
"""], check=True, timeout=10)


def test_trajectory_requires_one_full_grid_step():
    for duration in (.01, .75):
        with pytest.raises(ValueError, match="at least one IMU interval"):
            generate_trajectory(duration=duration, dt=1.)


def test_off_grid_end_cannot_create_a_post_outage_fix():
    from ccgins.sim import GnssSpec, simulate_gnss

    truth = generate_trajectory(duration=2.96, dt=.1)
    gnss = simulate_gnss(truth, GnssSpec(outages=[(1., 2.)]))
    np.testing.assert_allclose(truth.t[-1], 2.9)
    np.testing.assert_array_equal(gnss.t, [1., 2.])
    assert not gnss.valid.any()


def test_decimal_grid_endpoint_is_included_despite_roundoff():
    truth = generate_trajectory(duration=.3, dt=.1)
    np.testing.assert_array_equal(truth.t, np.arange(4) * .1)


def test_coarse_grid_imu_reconstructs_near_half_turn():
    truth = generate_trajectory(duration=150., dt=25., seed=3506)
    k = 4
    R, v, p = mechanize(truth.R[k], truth.v[k], truth.p[k],
                        truth.gyro[k], truth.accel[k], truth.dt,
                        earth={"w_ie": None, "g": np.array([0., 0., -9.81])})
    np.testing.assert_allclose(R, truth.R[k + 1], atol=2e-14, rtol=0)
    np.testing.assert_allclose(v, truth.v[k + 1], atol=1e-12, rtol=0)
    np.testing.assert_allclose(p, truth.p[k + 1], atol=1e-11, rtol=0)


@pytest.mark.parametrize("kwargs", [
    {"duration": 0.},
    {"dt": 0.},
    {"dt": float("nan")},
    {"vmax": -1.},
    {"vmax": float("inf")},
])
def test_trajectory_rejects_invalid_grid_inputs(kwargs):
    with pytest.raises(ValueError, match="trajectory requires"):
        generate_trajectory(**kwargs)


@pytest.mark.parametrize('field,value', [
    ('mp_tau', 0.), ('mp_tau', -1.), ('mp_tau', np.inf), ('mp_tau', np.nan),
    ('sigma_h', -1.), ('sigma_h', np.inf), ('sigma_v', np.nan),
    ('mp_sigma', -1.), ('mp_sigma', np.inf),
])
def test_gnss_rejects_invalid_noise_model(field, value):
    from ccgins.sim import GnssSpec, simulate_gnss
    truth = generate_trajectory(duration=3., dt=.1)
    with pytest.raises(ValueError, match='GNSS noise'):
        simulate_gnss(truth, GnssSpec(**{field: value}))


def test_gnss_zero_noise_keeps_exact_antenna_positions():
    from ccgins.sim import GnssSpec, simulate_gnss
    truth = generate_trajectory(duration=3., dt=.1)
    spec = GnssSpec(sigma_h=0., sigma_v=0., mp_sigma=0.)
    gnss = simulate_gnss(truth, spec)
    expected = truth.p[gnss.idx] + np.einsum('nij,j->ni', truth.R[gnss.idx], spec.lever_arm)
    np.testing.assert_array_equal(gnss.pos, expected)


@pytest.mark.parametrize("options, diagnostic", [
    ({"outages": [(float("nan"), 1.)]}, "outage"),
    ({"outages": [(1., float("inf"))]}, "outage"),
    ({"outages": [(1., 1e-20)]}, "outage"),
    ({"lever_arm": [0., float("nan"), 1.]}, "lever arm"),
    ({"lever_arm": [0., 1.]}, "lever arm"),
])
def test_gnss_rejects_invalid_schedule_or_antenna(options, diagnostic):
    from ccgins.sim import GnssSpec, simulate_gnss

    truth = generate_trajectory(duration=3., dt=.1)
    with pytest.raises(ValueError, match=diagnostic):
        simulate_gnss(truth, GnssSpec(**options))


@pytest.mark.parametrize("field", [
    "gyro_arw", "accel_vrw", "gyro_bias_sigma", "accel_bias_sigma",
    "gyro_bias_rw", "accel_bias_rw", "vib_accel_per_mps", "vib_gyro_per_mps",
])
@pytest.mark.parametrize("value", [-1., np.nan, np.inf])
def test_imu_rejects_invalid_error_parameters(field, value):
    from ccgins.sim import ImuSpec, simulate_imu
    from ccgins.filters import NoiseParams

    spec = ImuSpec(**{field: value})
    truth = generate_trajectory(duration=.1, dt=.01)
    for operation in (lambda: simulate_imu(truth, spec),
                      lambda: simulate_imu(truth, spec, noise=False),
                      lambda: NoiseParams.from_spec(spec)):
        with pytest.raises(ValueError, match="IMU error parameters"):
            operation()


def test_zero_imu_error_model_preserves_exact_samples():
    from dataclasses import fields
    from ccgins.sim import ImuSpec, simulate_imu

    spec = ImuSpec(**{f.name: 0. for f in fields(ImuSpec)})
    truth = generate_trajectory(duration=.1, dt=.01)
    imu = simulate_imu(truth, spec)
    np.testing.assert_array_equal(imu.gyro, truth.gyro)
    np.testing.assert_array_equal(imu.accel, truth.accel)
