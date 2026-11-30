import copy

import pytest

from scripts.audit_startup_service import SCREENS_H_M, summarize


def row(seed, causal=1.):
    segments = {s: dict(n=10, rmse_h=1., rmse_v=.5, max_h=2.) for s in SCREENS_H_M}
    r = dict(seed=seed, baseline=dict(segments=segments),
             causal=dict(status='unavailable_before_scoring'))
    if causal is not None:
        r['causal'] = dict(status='diagnostic', segments=copy.deepcopy(segments))
        for record in r['causal']['segments'].values():
            record['rmse_h'] = causal
            record['max_h'] = max(2., causal)
    return r


def test_refusal_stays_in_service_denominator_without_inventing_errors():
    result = summarize([row(1), row(2, None), row(3, 6.)])
    assert (result['attempted'], result['available'], result['unavailable']) == (3, 2, 1)
    short = result['segments']['outage_60_90']
    assert short['causal_conditional_pass_fraction'] == .5
    assert short['causal_service_pass_fraction'] == pytest.approx(1/3)
    assert short['paired_h_rmse_delta_m'] == dict(min=0., median=2.5, max=5.)
    assert result['all_screens_service_passes'] == 1


def test_all_refused_has_no_conditional_or_paired_accuracy():
    result = summarize([row(1, None), row(2, None)])
    for segment in result['segments'].values():
        assert segment['causal_conditional_pass_fraction'] is None
        assert segment['causal_service_pass_fraction'] == 0
        assert segment['paired_h_rmse_delta_m'] is None


@pytest.mark.parametrize('bad', ['duplicate', 'unknown', 'nan', 'mismatch'])
def test_unusable_evidence_fails_instead_of_changing_denominators(bad):
    rows = [row(1), row(2)]
    if bad == 'duplicate':
        rows[1]['seed'] = 1
    elif bad == 'unknown':
        rows[0]['causal']['status'] = 'failed'
    elif bad == 'nan':
        rows[0]['causal']['segments']['available']['rmse_h'] = float('nan')
    else:
        rows[0]['causal']['segments']['available']['n'] = 9
    with pytest.raises(ValueError):
        summarize(rows)
