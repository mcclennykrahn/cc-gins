import numpy as np
import pytest

from scripts.audit_exposure import exposure_budget


def test_fractional_exposure_uses_chord_overlap_and_outage_union():
    # Speeds 2, 4 and 0 m/s, with uneven intervals and overlapping outages.
    t = [0., 1., 3., 4.]
    p = [[0., 0., 0.], [2., 0., 10.], [2., 8., 20.], [2., 8., 30.]]
    rows = exposure_budget(t, p, [(1.5, 1.), (2., 1.5)], .5)
    assert rows['overall']['duration_s'] == 3.5
    assert rows['overall']['horizontal_distance_m'] == 9.
    assert rows['overall']['slow_time_s'] == 1.
    assert rows['available']['duration_s'] == 1.5
    assert rows['available']['horizontal_distance_m'] == 3.
    assert rows['outage_1.5_2.5']['horizontal_distance_m'] == 4.
    assert rows['outage_2_3.5']['horizontal_distance_m'] == 4.
    assert rows['outage_2_3.5']['slow_time_s'] == .5
    assert rows['overall']['rms_horizontal_speed_mps'] == pytest.approx(np.sqrt(34/3.5))


def test_clipping_zero_duration_and_terminal_have_no_exposure():
    rows = exposure_budget([0., 1., 2.], [[0., 0., 0.], [3., 4., 0.], [6., 8., 0.]],
                           [(0., 1.), (2., 4.)], 1.)
    assert set(rows) == {'overall', 'available', 'available_1_2'}
    assert rows['overall']['horizontal_distance_m'] == 5.


def test_terminal_only_scoring_has_no_elapsed_exposure():
    assert exposure_budget([0., 1., 2.], np.zeros((3, 3)), [(0., 2.)], 2.) == {}


@pytest.mark.parametrize('start', [-1., 3., float('nan')])
def test_invalid_scoring_interval(start):
    with pytest.raises(ValueError):
        exposure_budget([0., 1., 2.], np.zeros((3, 3)), [], start)


def test_invalid_outage_even_outside_scenario():
    with pytest.raises(ValueError):
        exposure_budget([0., 1.], np.zeros((2, 3)), [(10., -1.)], 0.)


def test_distinct_short_available_intervals_keep_unique_labels():
    rows = exposure_budget([0., 2.], [[0., 0., 0.], [2., 0., 0.]],
                           [(0., 1.), (1.0000001, .0000001), (1.0000003, .5)], 0.)
    parts = [v for k, v in rows.items() if k.startswith('available_')]
    assert len(parts) == 3
    assert sum(x['duration_s'] for x in parts) == pytest.approx(rows['available']['duration_s'])


def test_large_finite_speeds_have_finite_rms_without_squaring_overflow():
    row = exposure_budget([0., 1.], [[0., 0., 0.], [1e200, 0., 0.]], [], 0.)['overall']
    assert row['rms_horizontal_speed_mps'] == 1e200


def test_unrepresentable_derived_speed_is_rejected():
    with pytest.raises(ValueError, match='derived horizontal speeds'):
        exposure_budget([0., 1.], [[-1e308, 0., 0.], [1e308, 0., 0.]], [], 0.)


@pytest.mark.parametrize('distance', [0., 1., 1e-200])
def test_unscored_large_speed_cannot_contaminate_segment_rms(distance):
    rows = exposure_budget([0., 1., 2.],
                           [[0., 0., 0.], [distance, 0., 0.], [distance, 1e200, 0.]],
                           [(1., 1.)], 0.)
    assert rows['available']['rms_horizontal_speed_mps'] == distance
    assert rows['available']['mean_horizontal_speed_mps'] == distance
