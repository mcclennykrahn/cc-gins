"""Independent antenna velocity Jacobian and sensor-availability checks."""
import numpy as np
from ccgins.filters import InEKF, NoiseParams
from ccgins.geometry import so3_exp
from ccgins.cli import _build_inputs, load_config
from scripts.audit_doppler import antenna_velocity_model, doppler_updates, observations
from ccgins import pipeline
from ccgins.cli import _filter_config


def test_antenna_velocity_jacobian_with_colored_states():
    f = InEKF(so3_exp(np.array([.1, -.2, .4])), np.array([12., -3., .1]),
              np.array([100., 200., 3.]), np.eye(15), NoiseParams(.001,.01,.0001,.001),
              bg=np.array([.001, -.002, .003]))
    f.enable_colored_gnss(.5, 30.)
    gyro, lever = np.array([.1, .2, -.3]), np.array([.5, 0., 1.2])
    h, H = antenna_velocity_model(f, gyro, lever)
    numerical = np.zeros_like(H)
    for j in range(f.P.shape[0]):
        g = f.copy()
        dx = np.zeros(f.P.shape[0]); dx[j] = 1e-7
        g._inject(dx[:15])
        if j >= 15:
            g.cg[j-15] += dx[j]
        numerical[:, j] = (antenna_velocity_model(g, gyro, lever)[0] - h)/1e-7
    np.testing.assert_allclose(H, numerical, atol=1e-6, rtol=1e-6)


def test_doppler_sensor_validity_and_cleanup():
    raw = load_config('configs/example_sim.yaml')
    raw['scenario']['duration'] = 3.
    raw['gnss']['outages'] = [{'start': 1., 'duration': 1.}]
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    measured = observations(truth, gnss, gs.lever_arm, 900)
    factory = pipeline.make_filter
    with doppler_updates(imu, gnss, gs.lever_arm, measured) as used:
        pipeline.run(truth, imu, gnss, spec, gs, _filter_config(raw))
    assert pipeline.make_filter is factory
    assert [u['t'] for u in used] == gnss.t[gnss.valid].tolist()
    assert all(not (1 <= u['t'] < 2) for u in used)
