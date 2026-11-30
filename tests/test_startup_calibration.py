from copy import deepcopy

import numpy as np
import pytest

from scripts.audit_startup_calibration import evaluate


def payload(seeds, scale=1.):
    rng = np.random.default_rng(12)
    return dict(config={'same': True}, coordinates='physical', rows=[
        dict(seed=s, status='scored', error=(scale*rng.standard_normal(15)).tolist(),
             prior=np.eye(15).tolist()) for s in seeds])


def test_model_train_only_and_manual_test_score():
    train, test = payload(range(32)), payload(range(100, 132), 2.)
    result = evaluate(train, test)
    z = np.asarray([r['error'] for r in train['rows']])
    model = .5*np.eye(15)+.5*z.T@z/32
    np.testing.assert_allclose(result['standardized_second_moment_model'], model)
    e = np.asarray([r['error'] for r in test['rows']])
    q = np.einsum('ni,ni->n', e, np.linalg.solve(model, e.T).T)
    expected = .5*(q-(e*e).sum(axis=1)+np.linalg.slogdet(model)[1])
    np.testing.assert_allclose(result['test_negative_log_score_delta_per_run'], expected)
    test['rows'][0]['error'] = [100.]*15
    changed = evaluate(train, test)
    assert changed['standardized_second_moment_model'] == result['standardized_second_moment_model']
    assert changed['mean_test_negative_log_score_delta'] != result['mean_test_negative_log_score_delta']


def test_refusals_in_denominators_and_disjointness():
    train, test = payload(range(3)), payload(range(100, 103))
    test['rows'].append(dict(seed=200, status='unavailable_before_scoring'))
    result = evaluate(train, test)
    assert result['test_attempts'] == 4 and result['test_available'] == 3
    train['rows'].append(dict(seed=200, status='unavailable_before_scoring'))
    with pytest.raises(ValueError, match='disjoint'):
        evaluate(train, test)


@pytest.mark.parametrize('bad', ['duplicate', 'status', 'nonfinite', 'indefinite', 'asymmetric', 'config', 'coordinates', 'too_few'])
def test_corrupt_split_refused(bad):
    train, test = payload(range(3)), payload(range(100, 103))
    if bad == 'duplicate':
        test['rows'].append(deepcopy(test['rows'][0]))
    elif bad == 'status':
        test['rows'][0]['status'] = 'unknown'
    elif bad == 'nonfinite':
        test['rows'][0]['error'][0] = float('nan')
    elif bad == 'indefinite':
        test['rows'][0]['prior'][0][0] = -1.
    elif bad == 'asymmetric':
        test['rows'][0]['prior'][0][1] = 1.
    elif bad in ('config', 'coordinates'):
        test[bad] = 'different'
    else:
        test['rows'] = test['rows'][:1]
    with pytest.raises(ValueError):
        evaluate(train, test)
