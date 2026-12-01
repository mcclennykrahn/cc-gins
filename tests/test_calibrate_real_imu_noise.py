import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import calibrate_real_imu_noise as C  # noqa: E402
from ccgins.filters import NoiseParams  # noqa: E402
from ccgins.i2nav_scenarios import filter_spec  # noqa: E402


def test_scaled_spec_scales_every_noise_variance_by_m():
    spec = filter_spec('ADIS16460')   # real-data specs carry no vibration term
    assert spec.vib_accel_per_mps == 0 and spec.vib_gyro_per_mps == 0
    s4 = C.scaled_spec(spec, 4.0)
    for f in C.SCALED:
        assert getattr(s4, f) == pytest.approx(2.0 * getattr(spec, f))
    n1, n4 = NoiseParams.from_spec(spec, dt=0.01), NoiseParams.from_spec(s4, dt=0.01)
    for f in ('gyro', 'accel', 'gyro_bias_rw', 'accel_bias_rw'):
        assert getattr(n4, f) == pytest.approx(2 * getattr(n1, f))
    assert C.scaled_spec(spec, 1.0) == spec


def _rows(m, nees):
    return [dict(m=m, end_h=1.0, end_nees2=x) for x in nees]


def test_select_smallest_m_reaching_095_else_largest():
    ok, bad = [1.0] * 19 + [1.0], [1.0] * 18 + [50.0] * 2   # cov95 1.00 / 0.90
    rows = _rows(1.0, bad) + _rows(2.0, bad) + _rows(4.0, ok) + _rows(8.0, ok) + _rows(16.0, ok)
    assert C.select(rows) == 4.0
    assert C.select([r for m in C.GRID for r in _rows(m, bad)]) == 16.0
    assert C.stats(_rows(1.0, bad))['cov95_end'] == pytest.approx(0.9)


def test_filter_spec_q_scale_matches_script_scaling_and_default_unchanged():
    from ccgins.i2nav_scenarios import XFIT_Q_SCALE
    for name in ('ICM20602', 'ADIS16460', 'ADIS16465', 'i300'):
        assert filter_spec(name) == filter_spec(name, 1.0)
        a, b = filter_spec(name, 4.0), C.scaled_spec(filter_spec(name), 4.0)
        for f in C.SCALED:
            assert getattr(a, f) == pytest.approx(getattr(b, f))
    assert XFIT_Q_SCALE['ADIS16460'] == 4.0 and 'ADIS16465' not in XFIT_Q_SCALE
    with pytest.raises(ValueError):
        filter_spec('ADIS16460', 0.0)
