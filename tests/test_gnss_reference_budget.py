"""Physical reference scoring at sparse antenna epochs, without gap filling."""
from types import SimpleNamespace

import numpy as np
import pytest

from scripts.audit_scheme import gnss_reference_budget, pure_ins_budget


@pytest.mark.parametrize('terminal_fix', [False, True])
def test_reference_preserves_intervals_and_antenna_point(terminal_fix):
    t = np.arange(11.)
    # A rotated lever arm catches accidental scoring at the IMU origin.
    rotation = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
    truth = SimpleNamespace(t=t, p=np.zeros((11, 3)), R=np.tile(rotation, (11, 1, 1)))
    gs = SimpleNamespace(lever_arm=np.array([2., 0., 1.]), outages=[(4., 2.), (8., 2.)])
    idx = np.array([1, 2, 3, 4, 6, 7, 8, 10])
    error = np.tile([3., 4., 2.], (len(idx), 1))
    valid = np.array([True, True, True, False, True, True, False, terminal_fix])
    # Poison invalid payloads: they must never enter the metrics.
    error[~valid] = np.nan
    gnss = SimpleNamespace(t=t[idx], idx=idx, valid=valid,
                           pos=rotation @ gs.lever_arm + error)
    rows = gnss_reference_budget(truth, gnss, gs, 2.)
    assert rows['overall']['n'] == 4 + terminal_fix
    assert rows['overall']['rmse_h'] == 5.
    assert rows['overall']['rmse_v'] == 2.
    assert rows['available_2_4']['n'] == rows['available_6_8']['n'] == 2
    assert not any(k.startswith('outage_') for k in rows)
    assert ('terminal_available' in rows) == terminal_fix
    if terminal_fix:
        assert rows['terminal_available']['n'] == 1


def test_reference_without_scored_fixes_is_unavailable():
    gnss = SimpleNamespace(t=np.array([1., 2.]), valid=np.array([True, False]))
    assert gnss_reference_budget(None, gnss, None, 2.) is None


def test_pure_ins_vertical_rmse_integrates_all_steps():
    t = np.arange(5.)
    truth = SimpleNamespace(t=t, dt=1., R=np.tile(np.eye(3), (5, 1, 1)),
                            p=np.zeros((5, 3)), v=np.zeros((5, 3)),
                            v_body=np.zeros((5, 3)))
    imu = SimpleNamespace(gyro=np.zeros((5, 3)), accel=np.tile([0., 0., 2.], (5, 1)))
    rows = pure_ins_budget(truth, imu, [(0., 4.)],
                           earth={'w_ie': None, 'g': np.zeros(3)})
    # Constant vertical acceleration 2 gives z(t)=t² at t=1,2,3,4.
    assert rows[0]['rmse_v'] == pytest.approx(np.sqrt(np.mean(np.arange(1., 5.)**4)))
    assert rows[0]['end_v'] == 16.
