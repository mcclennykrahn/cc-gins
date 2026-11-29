"""Flat, constant-speed unaided endpoint scales, never an aided-filter forecast."""
import numpy as np

from ccgins.sim import DEG


def endpoint_prior(spec, duration, dt, speed):
    """One horizontal axis, zero initial navigation error, independent IMU axes.

    Continuous linearized kernels: acceleration integrates twice; gyro tilt
    couples gravity and integrates three times. Bias random walks begin at zero
    at outage entry. Turn-on biases are unestimated priors, not posterior biases.
    Vibration follows the simulator's *sum* of sample standard deviations.
    Finite-step mechanization, maneuvers, yaw/speed coupling and accumulated
    pre-outage bias random walk are intentionally outside this approximation.
    """
    spec.validate()
    if (not np.isfinite([duration, dt, speed]).all() or duration <= 0
            or dt <= 0 or speed < 0):
        raise ValueError('finite positive duration/dt and nonnegative speed required')
    d = spec.densities()
    g = 9.81
    qa = d['accel'] + spec.vib_accel_per_mps * speed * np.sqrt(dt)
    qg = d['gyro'] + spec.vib_gyro_per_mps * DEG * speed * np.sqrt(dt)
    T = duration
    std = dict(
        accel_turn_on=spec.accel_bias_sigma * 1e-3 * g * T**2 / 2,
        gyro_turn_on=g * spec.gyro_bias_sigma * DEG / 3600 * T**3 / 6,
        accel_white=qa * np.sqrt(T**3 / 3),
        gyro_white=g * qg * np.sqrt(T**5 / 20),
        accel_bias_walk=d['accel_bias_rw'] * np.sqrt(T**5 / 20),
        gyro_bias_walk=g * d['gyro_bias_rw'] * np.sqrt(T**7 / 252),
    )
    variance = sum(x*x for x in std.values())
    return dict(duration=T, dt=dt, constant_speed=speed,
                accel_density=qa, gyro_density=qg,
                endpoint_std_one_axis_m=std,
                endpoint_rms_horizontal_m=float(np.sqrt(2 * variance)),
                variance_fraction={k: v*v/variance if variance else None
                                   for k, v in std.items()})
