import numpy as np
import pytest

from scripts.audit_reacquisition import recovery


def test_recovery_needs_ten_consecutive_epochs_within_scoring_window():
    t = 90. + np.arange(301) / 10.
    error = np.zeros((len(t), 3))
    error[:, 0] = 2.
    error[:9, 0] = 1.
    error[291:, 0] = 1.  # Includes the first unavailable epoch at 120 s.
    assert recovery(t, error)['first_window_start_delay_s'] is None
    error[290, 0] = 1.
    assert recovery(t, error)['first_window_start_delay_s'] == 29.


def test_missing_epoch_cannot_form_a_recovery_window():
    t = 90. + np.arange(299) / 10.
    with pytest.raises(ValueError, match='complete'):
        recovery(t, np.zeros((len(t), 3)))
