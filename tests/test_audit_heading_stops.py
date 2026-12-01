import copy

from scripts.audit_heading_stops import stops, summarize


def test_heading_stop_audit_finds_the_initial_stop():
    import ccgins.cli as cli
    raw = copy.deepcopy(cli.load_config('configs/example_sim_wheel_stop.yaml'))
    raw['scenario']['duration'] = 40.0
    raw['gnss']['outages'] = [{'start': 30.0, 'duration': 5.0}]
    rows = stops(raw, 900, min_stop_s=3.0)
    assert rows and rows[0]['at_start'] and rows[0]['t1'] - rows[0]['t0'] >= 3.0
    s = summarize(rows)
    assert s['startup_stops']['n'] == len([r for r in rows if r['at_start']])
    assert all(r['sig0'] > 0 and r['sig1'] > 0 for r in rows)
