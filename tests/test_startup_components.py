from types import SimpleNamespace

import numpy as np

from ccgins.geometry import euler_to_rot
from scripts import audit_startup_components as audit


def test_frozen_course_and_oracle_closure(monkeypatch):
    t = np.arange(1001) * .01
    R = euler_to_rot(.03, -.04, .7)
    gyro = np.zeros((len(t), 3))
    accel = np.tile(9.81 * R[2], (len(t), 1))
    bg = np.tile([.001, -.002, .001], (len(t), 1))
    ba = np.tile([.05, -.03, .01], (len(t), 1))
    truth = SimpleNamespace(R=np.tile(R, (len(t), 1, 1)), gyro=gyro, accel=accel)
    imu = SimpleNamespace(t=t, dt=.01, gyro=gyro+bg, accel=accel+ba,
                          gyro_bias=bg, accel_bias=ba)
    gnss = SimpleNamespace(t=np.array([10.]), idx=np.array([1000]))
    calls = []

    def select(i, g):
        assert i is imu and g is gnss
        calls.append(1)
        return 0, .8, 0.

    monkeypatch.setattr(audit, 'first_course', select)
    row = audit.components(truth, imu, gnss)
    assert len(calls) == 1
    assert row['time_s'] == 10.
    assert abs(row['signed_course_error_deg'] - np.rad2deg(.1)) < 1e-12
    variants = row['variants']
    for name in ['ideal', 'remove_both_biases']:
        assert variants[name]['tilt_deg'] < 1e-10
        assert variants[name]['true_heading_attitude_deg'] < 1e-10
        assert abs(variants[name]['attitude_deg'] - np.rad2deg(.1)) < 1e-10
    assert variants['measured']['tilt_deg'] > .1


def test_unavailable_course_does_not_access_truth(monkeypatch):
    monkeypatch.setattr(audit, 'first_course', lambda i, g: None)
    assert audit.components(None, None, None) == dict(status='unavailable')
