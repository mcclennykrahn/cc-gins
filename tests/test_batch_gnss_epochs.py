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
