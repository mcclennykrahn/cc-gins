import numpy as np

from ccgins.zupt import OdometryData
from scripts.audit_wheel_fault import faulted


def test_faults_have_exact_boundaries_preserve_source_and_geometry():
    t = np.array([119.9, 120., 134.9, 135., 164.9, 165., 179.9, 180.])
    source = OdometryData(t, np.full(len(t), 10.), .05, np.eye(3), [-1.2, 0., -.4])
    slip = faulted(source, 'slip_135_165')
    flagged = faulted(source, 'flagged_slip_135_165')
    dropout = faulted(source, 'dropout_120_180')
    np.testing.assert_array_equal(slip.speed, [10., 10., 10., 10.5, 10.5, 10., 10., 10.])
    np.testing.assert_array_equal(flagged.speed, slip.speed)
    np.testing.assert_array_equal(flagged.valid, [1, 1, 1, 0, 0, 1, 1, 1])
    np.testing.assert_array_equal(dropout.valid, [1, 0, 0, 0, 0, 0, 0, 1])
    for wheel in (slip, flagged, dropout):
        np.testing.assert_array_equal(wheel.t, source.t)
        np.testing.assert_array_equal(wheel.C_vb, source.C_vb)
        np.testing.assert_array_equal(wheel.lever_b, source.lever_b)
        np.testing.assert_array_equal(wheel.sigma, source.sigma)
    slip.speed[:] = 0.
    flagged.valid[:] = False
    np.testing.assert_array_equal(source.speed, 10.)
    assert source.valid.all()


def test_existing_invalid_samples_stay_invalid():
    source = OdometryData([130., 140., 170.], [10., 10., 10.], .05,
                          np.eye(3), np.zeros(3), [False, True, False])
    assert not faulted(source, 'flagged_slip_135_165').valid.any()
    np.testing.assert_array_equal(faulted(source, 'healthy').valid, source.valid)
