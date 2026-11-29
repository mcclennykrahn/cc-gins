from dataclasses import replace

import numpy as np
import pytest

from ccgins.pipeline import Config, run
from ccgins.sim import GnssSpec, ImuSpec, generate_trajectory, simulate_gnss, simulate_imu


@pytest.mark.parametrize(
    ("indices", "timestamps", "message"),
    [
        ([0, 0, 200], [0., 0., 2.], "must be unique"),
        ([0, 100, 200], [0., 1.01, 2.], "must align"),
        ([0, 100, 201], [0., 1., 2.], "must identify"),
        ([0., 100.5, 200.], [0., 1., 2.], "must identify"),
    ],
)
def test_batch_rejects_ambiguous_gnss_epochs(indices, timestamps, message):
    truth = generate_trajectory(2., seed=1)
    imu_spec, gnss_spec = ImuSpec(), GnssSpec()
    imu = simulate_imu(truth, imu_spec, seed=1)
    gnss = simulate_gnss(truth, gnss_spec, seed=1)
    gnss = replace(gnss, idx=np.asarray(indices), t=np.asarray(timestamps))
    with pytest.raises(ValueError, match=message):
        run(truth, imu, gnss, imu_spec, gnss_spec, Config())


def test_batch_imu_interval_contract():
    truth = generate_trajectory(2., seed=1)
    spec, gs = ImuSpec(), GnssSpec()
    imu = simulate_imu(truth, spec, seed=1)
    gnss = simulate_gnss(truth, gs, seed=1)
    def navigate(reference, samples):
        return run(reference, samples, gnss, spec, gs, Config())

    for bad, message in [(replace(imu, t=imu.t + .01), "interval starts"),
                         (replace(imu, dt=.02), "periods"),
                         (replace(imu, gyro=imu.gyro[:-1]), "per timestamp")]:
        with pytest.raises(ValueError, match=message):
            navigate(truth, bad)
    jittered = truth.t.copy()
    jittered[10] += .001
    with pytest.raises(ValueError, match="uniform"):
        navigate(replace(truth, t=jittered), imu)
    interval_samples = replace(imu, t=imu.t[:-1], accel=imu.accel[:-1], gyro=imu.gyro[:-1])
    np.testing.assert_array_equal(navigate(truth, interval_samples).p_est, navigate(truth, imu).p_est)
