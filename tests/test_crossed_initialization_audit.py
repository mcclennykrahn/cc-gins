import pytest

from scripts.audit_crossed_initialization import summarize_crossed
from scripts.audit_crossed_initialization import summarize_heading_crossed


def cell(seed, init, value):
    return dict(seed=seed, init_seed=init, segments={'available': {'rmse_h': value}})


def test_conditional_ranges_do_not_pool_crossed_cells():
    result = summarize_crossed([cell(1, 0, 1), cell(1, 2, 3),
                                cell(4, 0, 10), cell(4, 2, 11)])
    assert result['n_scenarios'] == 2
    assert result['n_initializations'] == 2
    assert result['n_cells'] == 4
    assert result['conditional_horizontal_rmse']['1']['available'] == dict(min=1., max=3., span=2.)
    assert result['conditional_horizontal_rmse']['4']['available']['span'] == 1.


@pytest.mark.parametrize('rows', [[], [cell(1, 0, 1)]*2,
    [cell(1, 0, 1), cell(1, 2, 2), cell(2, 0, 3)],
    [cell(1, 0, float('nan'))], [cell(1, 0, -1)]])
def test_invalid_grid_or_metrics_refused(rows):
    with pytest.raises(ValueError):
        summarize_crossed(rows)


def directional_cell(init=0, along=3., across=4.):
    row = cell(900, init, 5.)
    row['segments']['available']['n'] = 2
    row['heading_error'] = {'available': dict(n=2, rmse_along=along, rmse_across=across)}
    return row


def test_directional_startup_sensitivity_preserves_cell_identity():
    result = summarize_heading_crossed([directional_cell(), directional_cell(12, 4., 3.)])
    a, b = result['900']['available']
    assert a['init_seed'] == 0 and b['init_seed'] == 12
    assert a['along_energy_fraction'] == pytest.approx(.36)
    assert b['along_energy_fraction'] == pytest.approx(.64)


@pytest.mark.parametrize('mutation', ['energy', 'count', 'names', 'nan', 'negative'])
def test_directional_evidence_rejects_misaligned_or_impossible_components(mutation):
    row = directional_cell()
    d = row['heading_error']['available']
    if mutation == 'energy':
        d['rmse_along'] = 9.
    elif mutation == 'count':
        d['n'] = 1
    elif mutation == 'names':
        row['heading_error']['other'] = row['heading_error'].pop('available')
    elif mutation == 'nan':
        d['rmse_across'] = float('nan')
    else:
        d['rmse_along'] = -3.
    with pytest.raises(ValueError):
        summarize_heading_crossed([row])


def test_directional_zero_error_has_no_energy_fraction():
    row = directional_cell(along=0., across=0.)
    row['segments']['available']['rmse_h'] = 0.
    assert summarize_heading_crossed([row])['900']['available'][0]['along_energy_fraction'] is None
