"""Analytic consistency controls with correlated navigation covariance."""
import numpy as np
import pytest
from scripts.audit_scheme import consistency_budget


def test_correlated_covariance_and_disjoint_segment_scoring():
    # Inverse [[4,2],[2,4]] gives e^T P^-1 e = 4/3 for [2,0].
    t = np.array([29., 30., 60., 89., 90., 120., 179., 180.])
    p = np.tile([[4., 2., 0.], [2., 4., 0.], [0., 0., 9.]], (len(t), 1, 1))
    e = np.tile([2., 0., 3.], (len(t), 1))
    e[0] = 1e6  # Excluded warmup must not affect any segment statistic.
    e[2:4] *= 3
    rows = consistency_budget(t, e, p, [(60., 30.), (120., 60.)], scenario_end=180.)
    assert rows['available']['n'] == 3
    assert rows['terminal_available']['n'] == 1
    assert rows['outage_60_90']['n'] == 2
    assert rows['outage_120_180']['n'] == 2
    for name in ('available', 'outage_120_180'):
        r = rows[name]
        assert r['anees_h'] == pytest.approx(2/3)
        assert r['anees_pos'] == pytest.approx(7/9)
        assert r['rms_predicted_h'] == pytest.approx(np.sqrt(8))
        assert r['rms_predicted_v'] == 3
        assert r['coverage95_h'] == r['coverage95_v'] == 1
    assert rows['outage_60_90']['coverage95_h'] == 0
    assert rows['outage_60_90']['coverage95_v'] == 0


@pytest.mark.parametrize('bad', ['shape', 'nan', 'asymmetric', 'indefinite', 'empty', 'zero_epochs'])
def test_invalid_evidence_fails_explicitly(bad):
    t, e, p = np.array([30.]), np.zeros((1, 3)), np.eye(3)[None].copy()
    if bad == 'shape':
        e = e[:, :2]
    elif bad == 'nan':
        p[0, 0, 0] = np.nan
    elif bad == 'asymmetric':
        p[0, 0, 1] = .1
    elif bad == 'indefinite':
        p[0, 2, 2] = -1
    elif bad == 'zero_epochs':
        t, e, p = t[:0], e[:0], p[:0]
    else:
        t[:] = 29.
    with pytest.raises(ValueError):
        consistency_budget(t, e, p, [])
