import numpy as np

from ccgins.zupt import OdometryData
from scripts.audit_wheel_slip_compensation import compensate


def test_compensation_uses_causal_contiguous_wheel_support():
    t = np.arange(21) / 10
    t[13:] += 0.1  # Omitted sensor epoch breaks the fit independently of validity.
    speed = 10 + 2 * t
    valid = np.ones(len(t), dtype=bool)
    valid[6] = False

    def data(times, speeds, mask):
        return OdometryData(times, speeds, 0.05, np.eye(3), np.zeros(3), mask)

    raw = data(t, speed.copy(), valid)
    result = compensate(raw, 0.003, 0.1)
    expected = speed.copy()
    fitted = [5, 12, 18, 19, 20]
    expected[fitted] /= 1 + 0.003 * 2
    np.testing.assert_allclose(result.speed, expected, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(result.valid, valid)
    np.testing.assert_array_equal(result.sigma, raw.sigma)
    np.testing.assert_array_equal(raw.speed, speed)

    prefix = compensate(data(t[:15], speed[:15], valid[:15]), 0.003, 0.1)
    np.testing.assert_array_equal(prefix.speed, result.speed[:15])
