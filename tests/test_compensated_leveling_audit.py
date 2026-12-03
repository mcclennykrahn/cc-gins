"""Physical and causality controls for the unpromoted moving-start trial."""
from types import SimpleNamespace

import numpy as np

from ccgins.startup import StartupConfig, _steady_window
from scripts.audit_compensated_leveling import compensated_window, compensation
import ccgins.startup as startup


def drive(acceleration=.8):
    t = np.arange(1001)*.01
    gt = np.arange(11.)
    x = 5*gt + .5*acceleration*gt**2
    gnss = SimpleNamespace(t=gt, pos=np.column_stack([x, 0*x, 0*x]), valid=np.ones(11, bool))
    return t, np.zeros((len(t), 3)), gnss


def test_compensation_removes_sustained_acceleration_tilt():
    t, gyro, gnss = drive()
    cfg = StartupConfig()
    assert _steady_window(t, gyro, .01, gnss, cfg, .1) is None
    candidate = compensated_window(t, gyro, .01, gnss, cfg, .1)
    assert candidate is not None
    k0, k1, uncertainty, a = candidate
    assert np.isclose(a, .8)
    assert 0 < uncertainty < .1
    accel = np.tile([.8, 0, 9.81], (len(t), 1))
    original = startup._leveling_mean
    with compensation():
        assert startup._steady_window(t, gyro, .01, gnss, cfg, .1) is not None
        level = startup._leveling_mean(accel, gyro, np.zeros(3), .01, k0, k1, 500)
        # The correction belongs to one selected attempt, never a later static path.
        repeated = startup._leveling_mean(accel, gyro, np.zeros(3), .01, k0, k1, 500)
        np.testing.assert_allclose(repeated, [.8, 0, 9.81], atol=1e-10)
    np.testing.assert_allclose(level, [0, 0, 9.81], atol=1e-10)
    assert startup._leveling_mean is original


def test_future_fixes_cannot_change_first_completed_window():
    t, gyro, gnss = drive()
    expected = compensated_window(t, gyro, .01, gnss, StartupConfig(), .1)
    gnss.t = np.r_[gnss.t, 11., 12.]
    gnss.pos = np.vstack([gnss.pos, [1e8, 1e8, 0], [-1e8, 0, 0]])
    gnss.valid = np.ones(len(gnss.t), bool)
    assert compensated_window(t, gyro, .01, gnss, StartupConfig(), .1) == expected


def test_opposite_turns_and_excessive_acceleration_are_refused():
    t, gyro, gnss = drive()
    gyro[:500, 2] = .02
    gyro[500:1000, 2] = -.02
    assert compensated_window(t, gyro, .01, gnss, StartupConfig(), .1) is None
    t, gyro, gnss = drive(3.)
    assert compensated_window(t, gyro, .01, gnss, StartupConfig(), .1) is None


def test_cropped_recording_keeps_physical_epochs_and_sample_indices():
    from ccgins.cli import _build_inputs, load_config
    from scripts.audit_compensated_leveling import crop_inputs
    truth, imu, gnss, _, _ = _build_inputs(load_config('configs/example_sim.yaml'), seed_override=900)
    cropped, samples, fixes = crop_inputs(truth, imu, gnss, 6.)
    assert cropped.t[0] == samples.t[0] == 6.
    np.testing.assert_array_equal(samples.gyro, imu.gyro[600:])
    np.testing.assert_array_equal(cropped.t[fixes.idx], fixes.t)
    np.testing.assert_array_equal(fixes.pos, gnss.pos[gnss.t >= 6.])
    np.testing.assert_array_equal(cropped.p, truth.p[600:])
