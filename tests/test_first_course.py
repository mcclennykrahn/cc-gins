from types import SimpleNamespace

import numpy as np

from scripts.audit_first_course import first_course


def test_first_course_waits_for_straight_motion_and_valid_fix():
    t = np.arange(12.)
    gnss = SimpleNamespace(t=t, valid=t != 8, pos=np.column_stack((4*t, 0*t, 0*t)))
    gyro = np.zeros((len(t), 3))
    gyro[:3, 2] = 1.
    imu = SimpleNamespace(t=t, gyro=gyro, dt=1.)
    # Fix 8 would be first after all turning samples leave the trailing window.
    assert first_course(imu, gnss) == (9, 0., 0.)
    gnss.pos[10:] = np.nan
    imu.gyro[9:] = 100.
    assert first_course(imu, gnss) == (9, 0., 0.)
    gnss.valid[9:] = False
    assert first_course(imu, gnss) is None
