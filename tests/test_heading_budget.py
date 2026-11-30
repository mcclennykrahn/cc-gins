"""Independent geometry and conservation checks for diagnostic heading scoring."""
import numpy as np
import pytest
from scripts.audit_scheme import heading_budget, budget


def test_heading_error_rotates_with_vehicle_and_conserves_horizontal_energy():
    t = np.array([30., 60., 80., 90.])
    rotations = np.tile(np.eye(3), (4, 1, 1))
    rotations[1] = [[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]]
    error = np.array([[3., 4., 100.], [3., 4., -100.], [6., 8., 0.], [0., 0., 0.]])
    rows = heading_budget(t, error, rotations, [(60., 30.)], scenario_end=90.)
    radial = budget(t, error, [(60., 30.)], scenario_end=90.)
    assert rows['outage_60_90']['rmse_along'] == pytest.approx(np.sqrt((16+36)/2))
    assert rows['outage_60_90']['rmse_across'] == pytest.approx(np.sqrt((9+64)/2))
    for key, row in rows.items():
        assert row['n'] == radial[key]['n']
        assert row['rmse_along']**2 + row['rmse_across']**2 == pytest.approx(radial[key]['rmse_h']**2)


@pytest.mark.parametrize('bad', ['reflection', 'nonorthogonal', 'vertical', 'nan', 'unaligned'])
def test_heading_diagnostic_rejects_invalid_or_undefined_frames(bad):
    rotations = np.eye(3)[None].copy()
    if bad == 'reflection':
        rotations[0, 0, 0] = -1
    elif bad == 'nonorthogonal':
        rotations[0, 0, 0] = 2
    elif bad == 'vertical':
        rotations[0] = [[0., 0., 1.], [0., 1., 0.], [-1., 0., 0.]]
    elif bad == 'nan':
        rotations[0, 0, 0] = np.nan
    else:
        rotations = np.tile(rotations, (2, 1, 1))
    with pytest.raises(ValueError):
        heading_budget([30.], [[1., 2., 3.]], rotations, [])
