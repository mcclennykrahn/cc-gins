import numpy as np
import pytest

from scripts.audit_fitted_navigation import calibrated_prior, freeze_model


def training():
    return dict(config={'fixed': True},
                coordinates='truth minus estimate: log(R_true R_est.T), v,p,bg,ba; SI',
                rows=[dict(seed=i, status='scored', error=(np.ones(15)*i).tolist(),
                           prior=np.eye(15).tolist()) for i in (1, 2)])


def test_frozen_model_uses_only_training_and_disjoint_replay_ids():
    t = training()
    expected = .5*np.eye(15)+1.25*np.ones((15, 15))
    assert np.allclose(freeze_model(t, [3, 4], t['config']), expected)
    assert np.array_equal(freeze_model(t, [3], t['config']), freeze_model(t, [999], t['config']))
    for seeds in ([1], [3, 3], []):
        with pytest.raises(ValueError):
            freeze_model(t, seeds, t['config'])
    with pytest.raises(ValueError):
        freeze_model(t, [3], {})
    t['coordinates'] = 'invariant'
    with pytest.raises(ValueError):
        freeze_model(t, [3], t['config'])


def test_prior_mapping_preserves_correlations_and_physical_units():
    L = np.diag(np.arange(1., 16.))
    L[3, 0] = .4
    model = np.eye(15)
    model[0, 3] = model[3, 0] = .3
    actual = calibrated_prior(L @ L.T, model)
    assert np.allclose(actual, L @ model @ L.T)
    assert np.allclose(calibrated_prior(L @ L.T, np.eye(15)), L @ L.T)
    np.linalg.cholesky(actual)


@pytest.mark.parametrize('bad', ['nan', 'indefinite', 'asymmetric', 'shape'])
def test_invalid_model_rejected(bad):
    m = np.eye(15)
    if bad == 'nan':
        m[0, 0] = np.nan
    elif bad == 'indefinite':
        m[0, 0] = -1
    elif bad == 'asymmetric':
        m[0, 1] = .5
    else:
        m = np.eye(3)
    with pytest.raises(ValueError):
        calibrated_prior(np.eye(15), m)
