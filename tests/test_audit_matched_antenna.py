import numpy as np

from scripts.audit_matched_antenna import rms


def test_rms_splits_horizontal_and_vertical():
    error = np.array([[3., 4., 1.], [0., 0., -3.]])
    row = rms(error)
    assert row['n'] == 2
    assert row['rmse_h'] == np.sqrt((25. + 0.) / 2)
    assert row['rmse_v'] == np.sqrt((1. + 9.) / 2)
