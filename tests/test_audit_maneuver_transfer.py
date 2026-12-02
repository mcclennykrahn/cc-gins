import numpy as np
import pytest

from ccgins.sim import generate_trajectory
from scripts.audit_ins_components import integrate
from scripts.audit_maneuver_transfer import maneuver


@pytest.mark.parametrize('starts', [(30.,), (90.,), (30., 90.)])
def test_translated_pulse_preserves_gap_kinematics_and_exact_imu(starts):
    truth = generate_trajectory(180., .1, 900)
    changed = maneuver(truth, starts)
    gap = ((truth.t >= 60.) & (truth.t <= 90.)) | (truth.t >= 120.)
    np.testing.assert_array_equal(changed.t, truth.t)
    np.testing.assert_allclose(changed.R[gap], truth.R[gap], atol=1e-14)
    np.testing.assert_allclose(changed.v[gap], truth.v[gap], atol=1e-14)
    np.testing.assert_array_equal(changed.v_body[:, 1:], truth.v_body[:, 1:])
    # Full route propagation detects incorrect time shifting and pulse joins.
    _, error = integrate(changed, changed.gyro, changed.accel, 0., 180.)
    assert np.max(np.linalg.norm(error, axis=1)) < 1e-8
    before = truth.t < min(starts)
    np.testing.assert_allclose(changed.p[before], truth.p[before], atol=1e-10)


def test_schedule_rejects_unfrozen_or_duplicate_windows():
    for starts in [(), (60.,), (30., 30.)]:
        with pytest.raises(ValueError):
            maneuver(None, starts)
