from types import SimpleNamespace

import numpy as np

from scripts.audit_course_error_budget import decompose, fitted_course


def test_course_components_and_truth_cannot_change_selection():
    t = np.arange(12.)
    p = np.column_stack((4*t, 0*t, 0*t))
    truth = SimpleNamespace(p=p.copy(), R=np.tile(np.eye(3), (len(t), 1, 1)))
    gnss = SimpleNamespace(t=t, idx=np.arange(len(t)), valid=np.ones(len(t), bool),
                           pos=p + np.column_stack((0*t, .2*t, 0*t)))
    imu = SimpleNamespace(t=t, gyro=np.zeros((len(t), 3)), dt=1.)
    row = decompose(truth, imu, gnss, np.array([.5, 0., 1.2]))
    assert row['time_s'] == 3.
    np.testing.assert_allclose(row['noise_increment_deg'], np.degrees(np.arctan(.05)))
    assert row['origin_yaw_error_deg'] == row['lever_increment_deg'] == 0.
    np.testing.assert_allclose(row['observed_yaw_error_deg'],
                               row['noise_increment_deg'] + row['lever_increment_deg']
                               + row['origin_yaw_error_deg'])
    # Reverse truth is evaluation only, even though the candidate would be wrong.
    truth.p *= -1
    assert decompose(truth, imu, gnss, np.zeros(3))['time_s'] == 3.
    gnss.valid[:] = False
    assert decompose(truth, imu, gnss, np.zeros(3))['status'] == 'unavailable'


def test_degenerate_truth_course_is_explicit():
    assert fitted_course(np.arange(4.), np.ones((4, 3))) is None
