"""Audit regressions: sampled noise and scoring boundaries."""
from types import SimpleNamespace
import numpy as np
import pytest
from ccgins.filters import NoiseParams
from ccgins.metrics import summarize
from ccgins.sim import ImuSpec, simulate_imu


@pytest.mark.parametrize('dt', [.005, .02])
def test_noise_density_matches_simulated_samples(dt):
    # Many independent white samples, fixed speed, biases disabled.
    n = 80000
    spec = ImuSpec(gyro_bias_sigma=0, accel_bias_sigma=0,
                   gyro_bias_rw=0, accel_bias_rw=0)
    truth = SimpleNamespace(t=np.arange(n)*dt, dt=dt,
        gyro=np.zeros((n,3)), accel=np.zeros((n,3)),
        v_body=np.tile([12.,0.,0.], (n,1)))
    imu = simulate_imu(truth, spec, seed=71)
    noise = NoiseParams.from_spec(spec, dt=dt)
    assert np.std(imu.gyro) == pytest.approx(noise.gyro/np.sqrt(dt), rel=.01)
    assert np.std(imu.accel) == pytest.approx(noise.accel/np.sqrt(dt), rel=.01)


def test_outage_metrics_respect_scoring_start_and_repeated_durations():
    t = np.arange(1., 11.)
    error = np.zeros((10,3))
    error[:,0] = [100,100,1,2,3,4,5,6,7,8]
    log = SimpleNamespace(t=t, p_est=error, p_true=np.zeros_like(error),
                          P_pos=np.tile(np.eye(3),(10,1,1)), runtime_per_step_us=0.)
    m = summarize(log, [(1.,3.),(6.,3.),(20.,2.)], t_start=3.)
    assert m['max_err_outage_3s_start_1s'] == 1.
    assert m['end_err_outage_3s_start_6s'] == 6.
    assert m['max_err_outage_2s'] is None
    assert m['anees_pos_outage'] == pytest.approx((1+16+25+36)/4/3)


@pytest.mark.parametrize('outages,t,expected', [
    ([(1., 1.2), (1., 1.8)], [1., 2.1, 2.5, 3.], [2., 9.]),
    ([(1.0000001, .1), (1.0000004, .1)],
     [1.0000001, 1.0000002, 1.0000004, 1.2], [9., 1.]),
    ([(1., 1.), (1., 1.)], [1., 1.5, 2., 3.], [2., 2.]),
])
def test_colliding_outage_keys_keep_every_window(outages, t, expected):
    # Distinct physical windows can share integer duration and compact start.
    error = np.zeros((4, 3))
    error[:, 0] = [2., 9., 1., 0.] if t[0] > 1 else [1., 2., 9., 0.]
    log = SimpleNamespace(t=np.array(t), p_est=error, p_true=np.zeros_like(error),
                          P_pos=np.tile(np.eye(3), (4, 1, 1)), runtime_per_step_us=0.)
    metrics = summarize(log, outages, t_start=0.)
    maxima = {k: v for k, v in metrics.items() if k.startswith('max_err_outage_')}
    assert len(maxima) == len(outages)
    assert list(maxima.values()) == expected
    assert all(k.endswith(f'_window_{i}') for i, k in enumerate(maxima))


def test_audit_segment_labels_preserve_close_boundaries():
    from scripts.audit_scheme import budget, segment_masks
    t = np.array([1.0000001, 1.0000002, 1.0000004, 1.2])
    outages = [(1.0000001, .1), (1.0000004, .1)]
    masks = segment_masks(t, outages, t_start=0.)
    a, b = [m for k, m in masks.items() if k.startswith('outage_')]
    np.testing.assert_array_equal(a, [True, True, True, False])
    np.testing.assert_array_equal(b, [False, False, True, False])
    error = np.zeros((4, 3))
    error[:, 0] = [2., 9., 1., 0.]
    rows = budget(t, error, outages, t_start=0.)
    assert [v['max_h'] for k, v in rows.items() if k.startswith('outage_')] == [9., 1.]


def test_audit_available_intervals_keep_colliding_compact_labels():
    from scripts.audit_scheme import segment_masks
    t = np.array([1.0000001, 1.0000003, 1.0000005, 1.0000007, 1.0000009])
    masks = segment_masks(t, [(1.0000002, .0000002), (1.0000006, .0000002)],
                          t_start=1.0000001, scenario_end=1.000001)
    available = [m for k, m in masks.items() if k.startswith('available_')]
    assert len(available) == 3
    np.testing.assert_array_equal(np.sum(available, axis=0), masks['available'])


def test_multipath_uses_actual_rounded_epoch_spacing():
    from ccgins.sim import GnssSpec, simulate_gnss
    truth = SimpleNamespace(dt=.1, t=np.arange(101)*.1,
                            p=np.zeros((101,3)), R=np.tile(np.eye(3),(101,1,1)))
    # Both requests round to the same .3s epochs; same physical GM process.
    g1 = simulate_gnss(truth, GnssSpec(rate_hz=3., mp_tau=2.), seed=7)
    g2 = simulate_gnss(truth, GnssSpec(rate_hz=1/.3, mp_tau=2.), seed=7)
    np.testing.assert_array_equal(g1.t, g2.t)
    np.testing.assert_array_equal(g1.pos, g2.pos)


def test_logged_gnss_age_matches_posterior_and_ignores_rejected_fixes():
    from ccgins.pipeline import Config, run
    from ccgins.sim import GnssSpec, generate_trajectory, simulate_gnss

    truth = generate_trajectory(5., dt=.01, seed=900)
    spec = ImuSpec()
    gs = GnssSpec(outages=[(2., 1.)])
    imu = simulate_imu(truth, spec, seed=900)
    gnss = simulate_gnss(truth, gs, seed=900)
    gnss.pos[gnss.t == 3., 0] += 1e6

    log = run(truth, imu, gnss, spec, gs, Config(pseudo="nhc"))
    epochs = [1., 2., 3., 4., 4.1]
    idx = np.searchsorted(log.t, epochs)
    np.testing.assert_allclose(log.t[idx], epochs)
    # A missing fix at 2 s and a rejected fix at 3 s preserve the 1 s reference.
    np.testing.assert_allclose(log.extra["since_gnss"][idx], [0., 1., 2., 0., .1])


@pytest.mark.parametrize("rate", [10.1, 15., 100.])
def test_gnss_rate_above_grid_rejected(rate):
    from ccgins.sim import GnssSpec, simulate_gnss
    truth = SimpleNamespace(dt=.1)
    with pytest.raises(ValueError, match='grid'):
        simulate_gnss(truth, GnssSpec(rate_hz=rate))


@pytest.mark.parametrize("rate", [0., -1., np.nan, np.inf])
def test_invalid_gnss_rate_rejected(rate):
    from ccgins.sim import GnssSpec, simulate_gnss
    with pytest.raises(ValueError, match="finite and positive"):
        simulate_gnss(SimpleNamespace(dt=.1), GnssSpec(rate_hz=rate))


def test_gnss_rate_at_grid_limit():
    from ccgins.sim import GnssSpec, simulate_gnss
    truth = SimpleNamespace(dt=.1, t=np.arange(4)*.1,
                            p=np.zeros((4, 3)), R=np.tile(np.eye(3), (4, 1, 1)))
    gnss = simulate_gnss(truth, GnssSpec(rate_hz=10.))
    np.testing.assert_array_equal(gnss.idx, [1, 2, 3])


def test_bias_diagnostics_are_optional_and_do_not_change_navigation():
    from ccgins.pipeline import Config, run
    from ccgins.sim import GnssSpec, generate_trajectory, simulate_gnss
    truth = generate_trajectory(2., dt=.02, seed=9)
    spec, gs = ImuSpec(), GnssSpec()
    imu = simulate_imu(truth, spec, seed=9)
    gnss = simulate_gnss(truth, gs, seed=9)
    plain = run(truth, imu, gnss, spec, gs, Config(pseudo='nhc'))
    diag = run(truth, imu, gnss, spec, gs, Config(pseudo='nhc'), log_covariance=True)
    assert plain.extra['bias_est'] is None
    assert plain.extra['rotation_est'] is None
    assert diag.extra['rotation_est'].shape == (len(diag.t), 3, 3)
    np.testing.assert_allclose(
        np.einsum('nji,nj->ni', diag.extra['rotation_est'], diag.v_est),
        diag.extra['vb_est'], atol=1e-12)
    assert diag.extra['bias_est'].shape == (len(diag.t), 6)
    assert np.all(np.isfinite(diag.extra['bias_est']))
    np.testing.assert_array_equal(plain.p_est, diag.p_est)
    np.testing.assert_array_equal(plain.P_pos, diag.P_pos)
    # First logged state is before any GNSS epoch; this guards against
    # accidentally logging simulator bias truth as the estimated state.
    assert not np.array_equal(diag.extra['bias_est'][0,:3], imu.gyro_bias[10])


def test_fractional_outage_boundaries_agree_between_simulator_and_metrics():
    from ccgins.cli import _extend_metrics
    from ccgins.sim import GnssSpec, simulate_gnss
    from scripts.audit_scheme import segment_masks

    t = np.arange(22) * .03
    outages = [(.33, .27)]
    assert t[11] < .33
    assert t[20] < sum(outages[0])
    truth = SimpleNamespace(dt=.03, t=t, p=np.zeros((22, 3)),
                            R=np.tile(np.eye(3), (22, 1, 1)))
    gnss = simulate_gnss(truth, GnssSpec(rate_hz=1 / truth.dt, outages=outages))
    np.testing.assert_array_equal(gnss.idx[~gnss.valid], np.arange(11, 20))

    error = np.zeros((22, 3))
    error[[11, 19, 20], 0] = [7, 4, 100]
    log = SimpleNamespace(t=t, p_est=error, p_true=truth.p, P_pos=truth.R,
                          runtime_per_step_us=0.)
    metrics = _extend_metrics(log, outages, t_start=.33)
    assert metrics['n_metrics_epochs'] == 11
    assert metrics['max_err_outage_0s'] == metrics['outage_metrics'][0]['max_err_h'] == 7
    assert metrics['end_err_outage_0s'] == metrics['outage_metrics'][0]['end_err_h'] == 4
    masks = segment_masks(t, outages, t_start=.33)
    np.testing.assert_array_equal(np.flatnonzero(masks['outage_0.33_0.6']), np.arange(11, 20))
    np.testing.assert_array_equal(np.flatnonzero(masks['available_0.6_0.63']), [20])


def test_off_grid_outage_is_not_rounded_to_nearest_epoch():
    from ccgins.timing import in_window

    t = np.arange(22) * .03
    np.testing.assert_array_equal(np.flatnonzero(in_window(t, .331, .601)), np.arange(12, 21))


def test_timing_preserves_nonfinite_ordered_comparisons():
    from ccgins.timing import at_or_after, in_window

    t = np.array([1., np.finfo(float).max, np.inf, np.nan])
    np.testing.assert_array_equal(at_or_after(t, np.inf), [False, False, True, False])
    np.testing.assert_array_equal(in_window(t, 0., np.inf), [True, True, False, False])
    assert not in_window(t, 0., np.nan).any()


@pytest.mark.parametrize('bounds,actual', [((.331, .27), (.36, .6)),
                                         ((.33, .27), (.33, .6))])
def test_pure_ins_uses_only_contained_complete_steps(bounds, actual):
    from scripts.audit_scheme import pure_ins_budget
    t = np.arange(22) * .03
    truth = SimpleNamespace(t=t, dt=.03, R=np.tile(np.eye(3), (22, 1, 1)),
                            p=np.zeros((22, 3)), v=np.zeros((22, 3)),
                            v_body=np.zeros((22, 3)))
    # Constant 2m/s² horizontal error: p(T)=T². Vertical gravity cancels.
    imu = SimpleNamespace(gyro=np.zeros((22, 3)),
                          accel=np.tile([2., 0., 9.81], (22, 1)))
    row = pure_ins_budget(truth, imu, [bounds])[0]
    assert row['actual_start'] == pytest.approx(actual[0])
    assert row['actual_end'] == pytest.approx(actual[1])
    assert row['end_h'] == pytest.approx((actual[1] - actual[0])**2)
    assert row['end_v'] == pytest.approx(0.)
    assert row['propagated_duration'] == pytest.approx(row['n_steps'] * truth.dt)


@pytest.mark.parametrize('outage', [(-.01, .3), (.5, .5), (.331, .01), (.3, 0),
                                     (.3, np.nan), (.3, np.inf)])
def test_pure_ins_rejects_unrepresentable_intervals(outage):
    from scripts.audit_scheme import pure_ins_budget
    truth = SimpleNamespace(t=np.arange(22)*.03)
    with pytest.raises(ValueError, match='pure INS outage'):
        pure_ins_budget(truth, None, [outage])


def test_budget_nondefault_scoring_start_and_empty_window():
    from scripts.audit_scheme import budget
    t = np.arange(22)*.03
    e = np.zeros((22, 3))
    e[:11, 0] = 1000.
    e[11:, 0] = 2.
    rows = budget(t, e, [(.33, .27)], t_start=.33)
    assert rows['overall']['n'] == 11
    assert rows['overall']['rmse_h'] == 2.
    assert rows['outage_0.33_0.6']['n'] == 9
    with pytest.raises(ValueError, match='no epochs'):
        budget(t, e, [], 1.)


def test_audit_cli_honors_configured_scoring_and_fractional_duration(tmp_path, monkeypatch):
    import json
    import sys
    import yaml
    from scripts.audit_scheme import main
    config = dict(scenario=dict(seed=9, duration=.63, dt=.03),
                  gnss=dict(rate_hz=1/.03, outages=[dict(start=.331, duration=.27)]),
                  metrics=dict(t_start=.33))
    path = tmp_path / 'scenario.yaml'
    path.write_text(yaml.safe_dump(config))
    out = tmp_path / 'evidence'
    monkeypatch.setattr(sys, 'argv', ['audit_scheme', '--config', str(path),
                                     '--out', str(out), '--seeds', '9'])
    main()
    result = json.loads((out / 'budget.json').read_text())
    row = result['rows'][0]
    assert 't>=0.33;' in result['scoring']
    assert row['segments']['overall']['n'] == 1  # navigation logs every tenth IMU step
    assert row['segments']['outage_0.331_0.601']['n'] == 1
    assert row['gnss_only']['n'] == 2  # .33 and .63; .60 remains in the gap
    assert len(row['bins']) == 1
    assert row['bins'][0]['start'] == .33
    assert row['bins'][0]['n'] == 1  # .60 is logged; .63 is not
    assert row['pure_ins_truth_initialized'][0]['propagated_duration'] == pytest.approx(.24)

    config['gnss']['outages'] = []
    path.write_text(yaml.safe_dump(config))
    main()
    segments = json.loads((out / 'budget.json').read_text())['rows'][0]['segments']
    assert segments['available_0.33_0.63']['n'] == 1
    assert 'terminal_available' not in segments


def test_audit_cli_reports_terminal_outage_with_only_recorded_steps(tmp_path, monkeypatch):
    import json
    import sys
    import yaml
    from scripts.audit_scheme import main

    config = dict(scenario=dict(seed=9, duration=2.96, dt=.1),
                  gnss=dict(outages=[dict(start=1., duration=2.)]),
                  metrics=dict(t_start=1.))
    path = tmp_path / 'scenario.yaml'
    path.write_text(yaml.safe_dump(config))
    out = tmp_path / 'evidence'
    monkeypatch.setattr(sys, 'argv', ['audit_scheme', '--config', str(path), '--out',
                                     str(out), '--seeds', '9'])
    main()
    row = json.loads((out / 'budget.json').read_text())['rows'][0]
    assert row['segments']['outage_1_3']['n'] == 2
    assert 'terminal_available' not in row['segments']
    assert row['gnss_only'] is None
    replay, = row['pure_ins_truth_initialized']
    assert replay['right_censored'] is True
    assert replay['actual_end'] == pytest.approx(2.9)
    assert replay['propagated_duration'] == pytest.approx(1.9)
    assert replay['n_steps'] == 19


@pytest.mark.parametrize('start', [2.85, 2.9, 3.])
def test_censored_outage_without_full_steps_has_no_drift_metric(start):
    from scripts.audit_scheme import pure_ins_budget

    truth = SimpleNamespace(t=np.arange(30) * .1)
    rows = pure_ins_budget(truth, None, [(start, 1.)], truncate_end=True)
    assert rows == [dict(start=start, duration=1., right_censored=True, n_steps=0)]


@pytest.mark.parametrize('start', [-1., float('nan'), float('inf')])
def test_audit_cli_rejects_invalid_scoring_start(tmp_path, monkeypatch, start):
    import sys
    import yaml
    from scripts.audit_scheme import main
    config = tmp_path / 'invalid.yaml'
    config.write_text(yaml.safe_dump(dict(metrics=dict(t_start=start))))
    monkeypatch.setattr(sys, 'argv', ['audit_scheme', '--config', str(config),
                                     '--out', str(tmp_path / 'evidence')])
    with pytest.raises(ValueError, match='metrics.t_start'):
        main()


@pytest.mark.parametrize('start,duration,first,last', [
    (.331, .27, 12, 20), (.33, .27, 11, 20),
])
def test_component_replay_contains_steps_and_matches_budget(start, duration, first, last):
    from scripts.audit_ins_components import integrate, metrics
    from scripts.audit_scheme import pure_ins_budget
    t = np.arange(22)*.03
    truth = SimpleNamespace(t=t, dt=.03, R=np.tile(np.eye(3), (22, 1, 1)),
                            p=np.zeros((22, 3)), v=np.zeros((22, 3)),
                            v_body=np.zeros((22, 3)))
    gyro = np.zeros((22, 3))
    accel = np.tile([2., 0., 9.81], (22, 1))
    # Samples outside the contained interval must never enter the replay.
    accel[:first] = 1e6
    accel[last:] = 1e6
    epochs, errors = integrate(truth, gyro, accel, start, duration)
    np.testing.assert_array_equal(epochs, t[first+1:last+1])
    assert metrics(errors)['end_h'] == pytest.approx((t[last]-t[first])**2)
    row = pure_ins_budget(truth, SimpleNamespace(gyro=gyro, accel=accel), [(start, duration)])[0]
    assert metrics(errors)['rmse_h'] == row['rmse_h']
    assert metrics(errors)['end_h'] == row['end_h']


@pytest.mark.parametrize('start,duration', [(-.01, .3), (.5, .5), (.331, .01),
                                            (.3, 0), (.3, np.nan), (.3, np.inf)])
def test_component_replay_rejects_unrepresentable_interval(start, duration):
    from scripts.audit_ins_components import integrate
    truth = SimpleNamespace(t=np.arange(22)*.03, dt=.03)
    with pytest.raises(ValueError, match='pure INS outage'):
        integrate(truth, None, None, start, duration)


def test_audit_keeps_gnss_gap_when_no_complete_imu_step_fits(tmp_path, monkeypatch):
    import json
    import sys
    import yaml
    from scripts.audit_scheme import main

    config = dict(scenario=dict(duration=4., dt=.1),
                  gnss=dict(rate_hz=1., outages=[dict(start=1.99, duration=.02)]),
                  metrics=dict(t_start=1.))
    path = tmp_path / 'scenario.yaml'
    path.write_text(yaml.safe_dump(config))
    out = tmp_path / 'evidence'
    monkeypatch.setattr(sys, 'argv', ['audit_scheme', '--config', str(path), '--out',
                                     str(out), '--seeds', '900'])
    main()
    row = json.loads((out / 'budget.json').read_text())['rows'][0]
    assert row['segments']['outage_1.99_2.01']['n'] == 1
    assert row['gnss_only']['n'] == 3
    assert row['pure_ins_truth_initialized'] == [dict(start=1.99, duration=.02, n_steps=0)]


def test_time_bin_shares_use_all_scored_epochs(tmp_path, monkeypatch):
    import json
    import sys
    import yaml
    from scripts.audit_scheme import main
    config = dict(scenario=dict(duration=22., dt=.1), metrics=dict(t_start=1.))
    path = tmp_path / 'config.yaml'
    path.write_text(yaml.safe_dump(config))
    monkeypatch.setattr(sys, 'argv', ['audit_scheme', '--config', str(path),
                                     '--out', str(tmp_path), '--seeds', '900'])
    main()
    row = json.loads((tmp_path / 'budget.json').read_text())['rows'][0]
    t, east, north, _ = np.loadtxt(tmp_path / 'errors_900.csv', delimiter=',',
                                   skiprows=1).T
    squared = east**2 + north**2
    for bin_row in row['bins']:
        start = bin_row['start']
        selected = (t >= start) & (t < min(start + 10, 22))
        if bin_row.get('terminal'):
            selected = t == 22
        expected = squared[selected].sum() / squared[t >= 1].sum()
        assert bin_row['horizontal_sse_fraction'] == pytest.approx(expected)
    assert sum(b['n'] for b in row['bins']) == row['segments']['overall']['n']
    assert sum(b['horizontal_sse_fraction'] for b in row['bins']) == pytest.approx(1.)


def test_real_drive_outage_rows_retain_both_gaps_and_exclude_recovery():
    from ccgins.metrics import summarize
    from scripts.run_i2nav_experiment import per_outage_values

    t = np.arange(8.)
    position = np.zeros((8, 3))
    position[:, 0] = [0, 3, 2, 99, 0, 4, 5, 88]
    log = SimpleNamespace(t=t, p_est=position, p_true=np.zeros_like(position),
                          P_pos=np.tile(np.eye(3), (8, 1, 1)), runtime_per_step_us=0.)
    outages = [(1., 2.), (5., 2.)]
    summary = summarize(log, outages, t_start=0.)
    assert per_outage_values(summary, outages, 'max') == [[2., 3.], [2., 5.]]
    assert per_outage_values(summary, outages, 'end') == [[2., 2.], [2., 5.]]


@pytest.mark.parametrize('kind', ['nan_error', 'inf_time', 'duplicate', 'reverse', 'shape', 'nan_start'])
@pytest.mark.parametrize('scorer', ['budget', 'bins'])
def test_audit_rejects_corrupt_scoring_history(kind, scorer):
    from scripts.audit_scheme import budget, time_bins
    t, e, start = np.array([30., 31., 32.]), np.zeros((3, 3)), 30.
    if kind == 'nan_error':
        e[1, 0] = np.nan
    elif kind == 'inf_time':
        t[1] = np.inf
    elif kind == 'duplicate':
        t[1] = t[0]
    elif kind == 'reverse':
        t = t[::-1]
    elif kind == 'shape':
        e = e[:, :2]
    else:
        start = np.nan
    with pytest.raises(ValueError, match='finite aligned'):
        if scorer == 'budget':
            budget(t, e, [], start)
        else:
            time_bins(t, e, start, 32.)


def test_audit_valid_scoring_history_preserves_analytic_rms():
    from scripts.audit_scheme import budget, time_bins
    t, e = [30., 31., 32.], [[3., 4., 2.]] * 3
    assert budget(t, e, [], 30.)['overall']['rmse_h'] == 5.
    assert time_bins(t, e, 30., 32.)[0]['rmse_v'] == 2.


@pytest.mark.parametrize('outage', [(1., -1.), (1., 0.), (-1., 2.),
                                     (np.nan, 1.), (1., np.inf)])
def test_audit_rejects_invalid_outage_metadata(outage):
    from scripts.audit_scheme import budget, consistency_budget
    t = np.arange(3.)
    e = np.ones((3, 3))
    covariance = np.tile(np.eye(3), (3, 1, 1))
    for score in (lambda: budget(t, e, [outage], 0.),
                  lambda: consistency_budget(t, e, covariance, [outage], 0.)):
        with pytest.raises(ValueError, match='outage'):
            score()


@pytest.mark.parametrize('end', [np.nan, np.inf, -1., 1.])
def test_audit_rejects_scenario_end_before_logged_history(end):
    from scripts.audit_scheme import budget, time_bins
    t = np.arange(3.)
    e = np.ones((3, 3))
    for score in (lambda: budget(t, e, [], 0., scenario_end=end),
                  lambda: time_bins(t, e, 0., end)):
        with pytest.raises(ValueError, match='scenario end'):
            score()


def test_sparse_reference_can_end_before_scenario_and_outages_can_extend_beyond_it():
    from scripts.audit_scheme import budget, time_bins
    t = np.array([1., 2., 3.])
    e = np.ones((3, 3))
    rows = budget(t, e, [(2., 10.)], 0., scenario_end=10.)
    assert rows['available']['n'] == 1
    assert rows['outage_2_12']['n'] == 2
    assert 'terminal_available' not in rows
    bins = time_bins(t, e, 0., 10.)
    assert len(bins) == 1 and bins[0]['n'] == 3


def _summary_log(t):
    t = np.asarray(t, dtype=float)
    error = np.column_stack([t + 1, np.zeros((len(t), 2))])
    return SimpleNamespace(t=t, p_est=error, p_true=np.zeros_like(error),
                           P_pos=np.tile(np.eye(3), (len(t), 1, 1)),
                           runtime_per_step_us=0.)


@pytest.mark.parametrize('start', [-1., np.nan, np.inf, -np.inf, 4.])
def test_summary_rejects_invalid_or_empty_scoring_window(start):
    with pytest.raises(ValueError, match='scoring'):
        summarize(_summary_log([0., 1., 2.]), [], t_start=start)


def test_summary_rejects_empty_log_and_keeps_terminal_epoch():
    with pytest.raises(ValueError, match='no epochs'):
        summarize(_summary_log([]), [], t_start=0.)
    result = summarize(_summary_log([0., 1., 2.]), [], t_start=2.)
    assert result['rmse_h'] == 3.
    assert result['anees_pos'] == 3.


def test_summary_materializes_one_shot_outages_before_repeated_traversals():
    log = _summary_log(np.arange(10.))
    outages = [(1., 2.), (6., 2.)]
    expected = summarize(log, outages, t_start=2.)
    assert expected['max_err_outage_2s_start_1s'] == 3.
    assert expected['end_err_outage_2s_start_6s'] == 8.
    assert summarize(log, iter(outages), t_start=2.) == expected


@pytest.mark.parametrize('start,duration', [
    (-1., 2.), (1., 0.), (2., -1.), (np.nan, 1.),
    (np.inf, 1.), (1., np.nan), (1., np.inf),
    (1., -np.inf), (1e308, 1e308), (1e20, 1.),
])
def test_summary_rejects_invalid_outages_even_outside_scored_epochs(start, duration):
    # The simulator and audit must not disagree with production scoring about
    # which windows exist, even for one-shot iterables and pre-score windows.
    with pytest.raises(ValueError, match='outage'):
        summarize(_summary_log([0., 1., 2.]), iter([(start, duration)]), t_start=2.)


def test_summary_fractional_overlapping_and_extended_outages_keep_half_open_union():
    log = _summary_log([0., .5, 1., 1.5, 2.])
    # Union [.5, 1.5) U [1., 11.) includes every epoch except zero.
    result = summarize(log, iter([(.5, 1.), (1., 10.), (20., 1.)]), t_start=0.)
    assert result['max_err_outage_1s_start_0.5s'] == 2.
    assert result['end_err_outage_1s_start_0.5s'] == 2.
    assert result['max_err_outage_1s_start_20s'] is None
    assert result['end_err_outage_10s'] == 3.
    expected_nees = np.mean(np.square([1.5, 2., 2.5, 3.])) / 3.
    assert result['anees_pos_outage'] == pytest.approx(expected_nees)


@pytest.mark.parametrize('bad', [
    np.diag([-1., 1., 1.]), np.diag([0., 1., 1.]),
    np.array([[1., .5, 0.], [0., 1., 0.], [0., 0., 1.]]),
    np.diag([np.nan, 1., 1.]), np.diag([np.inf, 1., 1.]),
])
def test_summary_rejects_invalid_covariance_including_before_scoring_start(bad):
    log = _summary_log([0., 1., 2.])
    log.P_pos[0] = bad
    with pytest.raises(ValueError, match='covariance|histories'):
        summarize(log, [], t_start=1.)


@pytest.mark.parametrize('field,value', [
    ('t', np.array([0., np.nan, 2.])), ('t', np.array([0., 0., 2.])),
    ('t', np.array([0., 2., 1.])), ('t', np.array([-1., 1., 2.])),
    ('t', np.array(1.)), ('p_est', np.zeros((3, 1))),
    ('p_true', np.zeros((2, 3))), ('P_pos', np.eye(3)),
    ('p_est', np.full((3, 3), np.nan)), ('p_true', np.full((3, 3), np.inf)),
])
def test_summary_rejects_misaligned_or_invalid_histories(field, value):
    log = _summary_log([0., 1., 2.])
    setattr(log, field, value)
    with pytest.raises(ValueError, match='histories'):
        summarize(log, [], t_start=0.)


def test_summary_correlated_covariance_matches_analytical_nees():
    log = _summary_log([0., 1.])
    log.p_est[:] = [2., 1., 3.]
    # Horizontal inverse is [[2,-1],[-1,2]]/3: H NEES=2.
    log.P_pos[:] = [[2., 1., 0.], [1., 2., 0.], [0., 0., 9.]]
    result = summarize(log, [(0., 2.)], t_start=0.)
    assert result['anees_pos'] == pytest.approx(1.)  # (2 + 9/9)/3
    assert result['coverage95_h'] == 1.
    assert result['anees_pos_outage'] == pytest.approx(1.)


def test_summary_does_not_accept_indefinite_symmetric_part_with_roundoff_asymmetry():
    log = _summary_log([0., 1.])
    # Lower triangle is Cholesky-factorable; the symmetric part is indefinite.
    log.P_pos[:] = [[1., 1.+5e-11, 0.], [1., 1.+1e-11, 0.], [0., 0., 1.]]
    log.p_est[:] = [1., -1., 0.]
    with pytest.raises(ValueError, match='positive definite'):
        summarize(log, [], t_start=0.)


def test_summary_scores_roundoff_asymmetry_using_validated_symmetric_part():
    log = _summary_log([0., 1.])
    log.P_pos[:] = [[2., 1.+5e-11, 0.], [1., 2., 0.], [0., 0., 1.]]
    asymmetric_result = summarize(log, [], t_start=0.)
    log.P_pos = .5 * log.P_pos + .5 * log.P_pos.swapaxes(1, 2)
    assert asymmetric_result == summarize(log, [], t_start=0.)
