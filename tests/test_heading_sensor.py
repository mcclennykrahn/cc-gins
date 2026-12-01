import copy

import numpy as np
import pytest

from ccgins.cli import _build_inputs, _filter_config, _heading_input, _wheel_input, load_config
from ccgins.geometry import so3_exp
from ccgins.heading import DEG, HeadingSpec, heading_model, simulate_heading, wrap, yaw_of
from ccgins.pipeline import run


def _inputs(path, duration=70.0, seed=900):
    raw = copy.deepcopy(load_config(path))
    raw['scenario']['duration'] = duration
    raw['gnss']['outages'] = [{'start': 50.0, 'duration': 10.0}]
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    return raw, truth, imu, gnss, spec, gs


def test_heading_jacobian_matches_right_invariant_perturbation():
    class Nav:
        R = so3_exp(np.array([0.05, -0.08, 2.0]))
    h, H = heading_model(Nav)
    assert H.shape == (1, 15) and np.all(H[0, 3:] == 0)
    phi = np.array([1e-4, -2e-4, 3e-4])
    pert = yaw_of(so3_exp(phi) @ Nav.R)
    assert float(wrap(pert - h)) == pytest.approx(float(H[0, :3] @ phi), abs=1e-8)
    assert H[0, 2] == pytest.approx(1.0, abs=0.01)


def test_simulated_heading_follows_gnss_validity_and_noise():
    raw, truth, imu, gnss, spec, gs = _inputs('configs/example_sim_wheel_stop_heading.yaml')
    hd = simulate_heading(truth, gnss, HeadingSpec(sigma_deg=0.3, bias_sigma_deg=0.0), seed=1)
    assert np.array_equal(hd.valid, gnss.valid) and not hd.valid.all()
    err = wrap(hd.yaw - np.array([yaw_of(truth.R[k]) for k in hd.idx]))
    assert np.std(err) == pytest.approx(0.3 * DEG, rel=0.25)
    assert hd.sigma == pytest.approx(0.3 * DEG)
    with pytest.raises(ValueError):
        HeadingSpec(sigma_deg=0.0).validate()


def test_heading_is_opt_in_and_improves_short_run_yaw():
    raw, truth, imu, gnss, spec, gs = _inputs('configs/example_sim_wheel_stop_heading.yaml')
    cfg = _filter_config(raw)
    odo = _wheel_input(raw, truth, 900)
    base = run(truth, imu, gnss, spec, gs, cfg, odometry=odo, log_covariance=True)
    again = run(truth, imu, gnss, spec, gs, cfg, odometry=odo, heading=None, log_covariance=True)
    assert np.array_equal(base.p_est, again.p_est) and 'heading_attempted' not in base.extra['motion']
    hd = _heading_input(raw, truth, gnss, 900)
    withh = run(truth, imu, gnss, spec, gs, cfg, odometry=odo, heading=hd, log_covariance=True)
    mo = withh.extra['motion']
    assert mo['heading_attempted'] == int(hd.valid[hd.idx >= 1].sum()) and mo['heading_accepted'] > 0.9 * mo['heading_attempted']
    i10 = int(np.argmin(np.abs(base.t - 10.0)))   # early: GNSS course has had little time
    yaw_sig = lambda log, i: np.sqrt(log.extra['covariance'][i][2, 2])
    assert yaw_sig(withh, i10) < 0.5 * yaw_sig(base, i10)
    assert yaw_sig(withh, -1) < yaw_sig(base, -1)
