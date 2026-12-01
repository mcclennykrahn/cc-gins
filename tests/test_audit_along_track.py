import copy

from ccgins.cli import load_config
from scripts.audit_along_track import COUNTERFACTUALS, analyse


def test_unmodified_replay_reproduces_production_outage_trace():
    raw = copy.deepcopy(load_config('configs/example_sim.yaml'))
    raw['scenario']['duration'] = 70.0
    raw['gnss']['outages'] = [{'start': 40.0, 'duration': 15.0}]
    result = analyse(raw, 900)
    row, = result['rows']
    assert row['replay_max_abs_diff_m'] == 0.0
    assert set(row['counterfactual']) == {name for name, _ in COUNTERFACTUALS}
    none = row['counterfactual']['none']
    assert none['h_rmse'] == row['production']['h_rmse']
    assert row['entry']['fwd_axis_check'] > 0.99
