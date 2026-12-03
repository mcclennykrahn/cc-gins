"""Independent polynomial-motion counterexample for moving leveling qualification."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ccgins.startup import StartupConfig, _steady_window


def motion_case(amplitude=10.):
    dt = .01
    t = np.arange(1001) * dt
    gt = np.arange(11.)
    z = (gt - 5.) / 5.
    A = np.column_stack([np.ones_like(z), z, z*z])
    # Remove the sampled quadratic projection exactly. This does not remove
    # the physical acceleration of this smooth quartic displacement.
    coef = np.linalg.lstsq(A, z**4, rcond=None)[0]
    x = 10.*gt + amplitude*(z**4 - A @ coef)
    gnss = SimpleNamespace(t=gt, pos=np.column_stack([x, 0.*gt, 0.*gt]),
                           valid=np.ones(len(gt), bool))
    gyro = np.zeros((len(t), 3))  # fixed body heading, longitudinal acceleration
    # Mean acceleration is (v(10)-v(0))/10, analytically differentiated.
    mean_accel = amplitude*(8.-4.*coef[2])/50.
    residual_rms = float(np.sqrt(np.mean((amplitude*(z**4-A@coef))**2)/2.))
    return t, gyro, gnss, mean_accel, residual_rms


def measure():
    rows = []
    for amplitude in (0., 10.):
        t, gyro, gnss, mean_accel, residual = motion_case(amplitude)
        accepted = _steady_window(t, gyro, .01, gnss, StartupConfig(), .1)
        rows.append(dict(amplitude_m=amplitude, accepted_window=accepted,
                         true_mean_acceleration_mps2=float(mean_accel),
                         gnss_fit_rms_per_axis_m=residual,
                         gravity_only_tilt_error_deg=float(np.degrees(
                             np.arctan2(abs(mean_accel), 9.81)))))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(json.dumps(measure(), indent=2, allow_nan=False)+'\n')
