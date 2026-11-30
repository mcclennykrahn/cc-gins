import numpy as np
import pytest

from scripts.audit_startup_prior import summarize


def test_joint_whitening_and_marginal_nees_differ_for_correlated_prior():
    p = np.eye(15)
    p[0, 3] = p[3, 0] = .8
    e = np.zeros((2, 15))
    e[:, [0, 3]] = [[1., 1.], [-1., -1.]]
    result = summarize(e, np.repeat(p[None], 2, axis=0))
    expected = np.mean(np.einsum('ni,ij,nj->n', e, np.linalg.inv(p), e))/15
    assert result['mean_nees_per_dof'] == pytest.approx(expected)
    assert result['blocks']['attitude']['mean_nees_per_dof'] == pytest.approx(1/3)
    assert result['blocks']['velocity']['mean_nees_per_dof'] == pytest.approx(1/3)
    assert result['centered_correlation'][2][2] is None


def test_systematic_offsets_are_included_in_second_moment():
    e = np.ones((3, 15))*2
    result = summarize(e, np.repeat(np.eye(15)[None], 3, axis=0))
    assert result['mean_nees_per_dof'] == 4
    assert np.array_equal(result['standardized_second_moment'], np.full((15, 15), 4))
    assert result['fraction_inside_nominal95'] == 0


@pytest.mark.parametrize('bad', ['singular', 'asymmetric', 'nonfinite'])
def test_invalid_prior_is_not_silently_dropped(bad):
    p = np.repeat(np.eye(15)[None], 2, axis=0)
    if bad == 'singular':
        p[:, 0, 0] = 0
    elif bad == 'asymmetric':
        p[:, 0, 1] = .5
    else:
        p[:, 0, 0] = np.nan
    with pytest.raises(ValueError):
        summarize(np.zeros((2, 15)), p)
