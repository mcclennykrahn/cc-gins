import numpy as np

from scripts.field_outage_tails import table, tails


def _row(src, imu, d, sp, end, nees=1.0):
    return dict(source=src, imu=imu, duration=d, mean_speed=sp, end_h=end, rms_h=end / 2,
                max_h=end, end_nees2=nees)


def test_tails_and_speed_binning():
    rows = [_row('i2nav', 'x', 60.0, 7.0, e) for e in np.arange(1, 11.0)]
    rows += [_row('sim', 'sim_spec', 60.0, 12.0, 5.0, nees=10.0)]
    t = tails(rows[:10])
    assert t['n'] == 10 and t['median_end'] == 5.5 and t['max_end'] == 10.0
    assert t['cov95_end'] == 1.0
    tab = table(rows)
    assert set(tab) == {'i2nav/x/60s/5-10mps', 'sim/sim_spec/60s/10-15mps'}
    assert tab['sim/sim_spec/60s/10-15mps']['cov95_end'] == 0.0
