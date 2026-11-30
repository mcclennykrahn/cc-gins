from types import SimpleNamespace

import numpy as np

from ccgins.geometry import euler_to_rot
from scripts import audit_causal_navigation as audit


def sensor_fixture():
    t = np.arange(1201)*.01
    R = euler_to_rot(.02, -.03, .4)
    imu = SimpleNamespace(t=t, dt=.01, gyro=np.zeros((len(t), 3)),
                          accel=np.tile(9.81*R[2], (len(t), 1)))
    gt = np.arange(13.)
    v = np.array([4.*np.cos(.4), 4.*np.sin(.4), 0.])
    gnss = SimpleNamespace(t=gt, idx=(gt*100).astype(int),
                           pos=gt[:, None]*v, valid=np.ones(len(gt), dtype=bool),
                           sigma=np.array([1., 1., 2.]))
    return imu, gnss, R, v


def test_sensor_start_causal_and_antenna_origin(monkeypatch):
    imu, gnss, R, v = sensor_fixture()
    # Freeze selection to inspect the initialization and future independence.
    monkeypatch.setattr(audit, 'first_course', lambda i, g: (8, .4, 0.))
    lever = np.array([.5, 0., 1.2])
    first = audit.sensor_start(imu, gnss, lever)
    np.testing.assert_allclose(first['R'], R, atol=1e-12)
    np.testing.assert_allclose(first['v'], v, atol=1e-12)
    np.testing.assert_allclose(first['p'] + first['R'] @ lever, gnss.pos[8])
    # Poison future data: no future sample may enter the state or prior.
    imu.accel[800:] = np.nan
    imu.gyro[800:] = np.nan
    gnss.pos[9:] = np.nan
    second = audit.sensor_start(imu, gnss, lever)
    for key in ('R', 'v', 'p', 'P0'):
        np.testing.assert_array_equal(first[key], second[key])


def test_replay_never_reuses_initial_fixes():
    imu, gnss, _, _ = sensor_fixture()
    class Recorder:
        def __init__(self):
            self.fixes = []
        def push_gnss(self, t, p, cov):
            self.fixes.append(t)
        def push_imu(self, *args):
            pass
        def get_state(self):
            return None
    nav = Recorder()
    indices, _ = audit.replay(nav, imu, gnss, 800)
    assert nav.fixes == [9., 10., 11., 12.]
    assert indices[0] == 810


def test_sensor_start_refusal_does_not_need_truth(monkeypatch):
    monkeypatch.setattr(audit, 'first_course', lambda i, g: None)
    assert audit.sensor_start(None, None, None) is None
