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


@pytest.fixture
def batch():
    truth = generate_trajectory(3., seed=1)
    spec, gs = ImuSpec(), GnssSpec(outages=[(2., 1.)])
    imu = simulate_imu(truth, spec, seed=1)
    gnss = simulate_gnss(truth, gs, seed=1)
    gnss = replace(gnss, sigma_ep=np.tile(gnss.sigma, (len(gnss.t), 1)))

    def navigate(imu_data=imu, fixes=gnss, floor=.1):
        return run(truth, imu_data, fixes, spec, gs,
                   Config(use_epoch_sigma=True, gnss_sigma_floor=floor))

    return imu, gnss, navigate


@pytest.mark.parametrize(("field", "value"), [("gyro", np.inf), ("accel", np.nan)])
def test_batch_rejects_nonfinite_propagated_imu(batch, field, value):
    imu, _, navigate = batch
    samples = getattr(imu, field).copy()
    samples[10, 0] = value
    with pytest.raises(ValueError, match="finite IMU"):
        navigate(imu_data=replace(imu, **{field: samples}))


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [("pos", np.nan, "finite GNSS position"),
     ("sigma", -1., "nominal sigma"),
     ("sigma", 1e200, "nominal sigma"),
     ("sigma_ep", np.inf, "epoch sigma"),
     ("sigma_ep", -1., "epoch sigma")],
)
def test_batch_rejects_invalid_fix_payload(batch, field, value, message):
    _, gnss, navigate = batch
    samples = getattr(gnss, field).copy()
    samples.flat[0] = value
    with pytest.raises(ValueError, match=message):
        navigate(fixes=replace(gnss, **{field: samples}))


def test_batch_rejects_nonfinite_epoch_sigma_floor(batch):
    _, _, navigate = batch
    with pytest.raises(ValueError, match="epoch sigma and floor"):
        navigate(floor=np.nan)


def test_batch_ignores_unused_payloads(batch):
    imu, gnss, navigate = batch
    accel, pos, sigma = imu.accel.copy(), gnss.pos.copy(), gnss.sigma_ep.copy()
    accel[-1] = np.nan
    pos[~gnss.valid] = sigma[~gnss.valid] = np.nan
    log = navigate(imu_data=replace(imu, accel=accel),
                   fixes=replace(gnss, pos=pos, sigma_ep=sigma))
    np.testing.assert_array_equal(log.p_est, navigate().p_est)


@pytest.mark.parametrize("field", ["sigma", "sigma_ep", "pos", "gyro", "accel"])
def test_batch_rejects_complex_sensor_payload(batch, field):
    imu, gnss, navigate = batch
    owner = imu if field in {"gyro", "accel"} else gnss
    payload = getattr(owner, field).astype(complex)
    payload[...] += 1j
    updates = {"imu_data" if owner is imu else "fixes": replace(owner, **{field: payload})}
    with pytest.raises(ValueError, match="IMU|GNSS"):
        navigate(**updates)
