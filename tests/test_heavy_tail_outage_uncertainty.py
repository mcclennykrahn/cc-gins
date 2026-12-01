import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import heavy_tail_outage_uncertainty as H  # noqa: E402


def _t_d2(n, c, nu, rng):
    # bivariate Student-t with scale c*I: e = z * sqrt(c * nu / w), w ~ chi2_nu
    z = rng.standard_normal((n, 2))
    w = rng.chisquare(nu, n)
    e = z * np.sqrt(c * nu / w)[:, None]
    return np.sum(e * e, axis=1)


def test_student_t_fit_recovers_heavy_tail_and_gaussian_limit():
    rng = np.random.default_rng(0)
    p = H.fit(_t_d2(4000, 0.5, 4.0, rng), 'student_t')
    assert p['c'] == pytest.approx(0.5, rel=0.15) and p['nu'] == pytest.approx(4.0, rel=0.3)
    g = H.fit(rng.chisquare(2, 4000) * 2.0, 'student_t')
    assert g['nu'] > 50 and g['c'] == pytest.approx(2.0, rel=0.1)
    assert H.fit(rng.chisquare(2, 4000) * 2.0, 'gauss_c')['c'] == pytest.approx(2.0, rel=0.1)


def test_thresholds_and_coverage():
    p = dict(c=1.0, nu=1000.0)
    assert H.threshold(p, 'student_t', .95) == pytest.approx(stats.chi2.ppf(.95, 2), rel=0.01)
    assert H.threshold(dict(c=1.0, nu=4.0), 'student_t', .95) > stats.chi2.ppf(.95, 2)
    rng = np.random.default_rng(1)
    d2 = _t_d2(20000, 1.0, 4.0, rng)
    s = H.score(d2, dict(c=1.0, nu=4.0), 'student_t')
    assert s['cov95'] == pytest.approx(0.95, abs=0.01) and s['cov68'] == pytest.approx(0.68, abs=0.015)
    assert H.score(d2, dict(c=1.0), 'gauss')['cov95'] < 0.93
