"""Tail intervals must count independent runs and preserve boundary uncertainty."""
import numpy as np
import pytest
from scripts.audit_outage_tails import success_interval, summarize_runs, TARGETS, CHECKPOINTS


def test_exact_binomial_boundaries_and_symmetry():
    assert success_interval(0, 32)[0] == 0
    assert success_interval(32, 32)[1] == 1
    assert success_interval(32, 32)[0] == pytest.approx(.025**(1/32))
    assert success_interval(0, 32)[1] == pytest.approx(1-.025**(1/32))
    np.testing.assert_allclose(success_interval(7, 32), 1-np.array(success_interval(25, 32))[::-1])


@pytest.mark.parametrize('k,n', [(0, 0), (-1, 3), (4, 3), (1.5, 3)])
def test_invalid_binomial_counts(k, n):
    with pytest.raises(ValueError):
        success_interval(k, n)


def test_independent_run_thresholds_and_checkpoint_coverage():
    rows = []
    for seed, scale in enumerate((.5, 1., 2.)):
        rows.append(dict(seed=seed,
            segments={k: dict(rmse_h=target*scale, horizontal_sse_fraction=.6)
                      for k, target in TARGETS.items()},
            checkpoints=[dict(t=t, error_enu=[float(seed)*2, 0., 0.],
                              covariance=np.eye(3).tolist()) for t in CHECKPOINTS]))
    result = summarize_runs(rows)
    assert result['n_independent_runs'] == 3
    for row in result['targets'].values():
        assert row['successes'] == 2  # inclusive threshold
        assert row['success_probability_95_interval'] == success_interval(2, 3)
    for row in result['checkpoints'].values():
        assert row['horizontal_coverage_count'] == 2
        assert row['vertical_coverage_count'] == 3
    with pytest.raises(ValueError, match='distinct'):
        summarize_runs(rows + [rows[0]])
