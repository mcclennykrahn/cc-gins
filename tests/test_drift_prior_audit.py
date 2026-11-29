"""Validate the analytical prior against independent integration kernels."""
import numpy as np
import pytest
from scipy.integrate import quad
from ccgins.sim import ImuSpec, DEG
from scripts.audit_drift_prior import endpoint_prior


@pytest.mark.parametrize('T', [30., 60.])
def test_prior_against_impulse_response_integrals(T):
    spec = ImuSpec()
    row = endpoint_prior(spec, T, .01, 20.)
    std = row['endpoint_std_one_axis_m']
    # Unit acceleration impulse -> position T-t; gyro impulse -> g(T-t)^2/2.
    # Bias-driving impulses add one integral to the corresponding response.
    g = 9.81
    densities = dict(accel_white=.1/60 + .02*20*.1,
                     gyro_white=.3*DEG/60 + .002*DEG*20*.1,
                     accel_bias_walk=.05*.001*g,
                     gyro_bias_walk=3*DEG/3600/60)
    kernels = dict(accel_white=lambda t: T-t,
                   gyro_white=lambda t: g*(T-t)**2/2,
                   accel_bias_walk=lambda t: (T-t)**2/2,
                   gyro_bias_walk=lambda t: g*(T-t)**3/6)
    for key, kernel in kernels.items():
        variance = densities[key]**2 * quad(lambda t: kernel(t)**2, 0, T)[0]
        assert std[key]**2 == pytest.approx(variance)
    assert std['accel_turn_on'] == pytest.approx(.04905*T*T/2)
    assert std['gyro_turn_on'] == pytest.approx(g*30*DEG/3600*T**3/6)
    assert row['endpoint_rms_horizontal_m']**2 == pytest.approx(2*sum(v*v for v in std.values()))
    assert sum(row['variance_fraction'].values()) == pytest.approx(1)


@pytest.mark.parametrize('duration,dt,speed', [(0,.01,1),(30,0,1),(30,.01,-1),(float('nan'),.01,1)])
def test_reject_invalid_inputs(duration, dt, speed):
    with pytest.raises(ValueError):
        endpoint_prior(ImuSpec(), duration, dt, speed)


def test_zero_noise_has_no_variance_fractions():
    from dataclasses import fields
    spec = ImuSpec(**{f.name: 0. for f in fields(ImuSpec)})
    result = endpoint_prior(spec, 60., .01, 20.)
    assert result['endpoint_rms_horizontal_m'] == 0
    assert all(v is None for v in result['variance_fraction'].values())
