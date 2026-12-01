import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import evaluate_refusal as E  # noqa: E402
from divergence_monitor import windowed  # noqa: E402


def _row(err, sig):
    return dict(err=list(err), sig=list(sig), err_t=list(np.arange(len(err), dtype=float)))


def test_refusal_latches_and_counts_misleading():
    # sigma crosses AL/(k*Q) at epoch 3; error crosses AL at epoch 5 -> caught with 2 s lead
    sig = [1, 1, 2, 6, 1, 1]          # latched even though sigma drops again
    err = [1, 2, 5, 10, 15, 25]
    s = E.score_outage(_row(err, sig), k=1.0)
    assert s['refused'] and s['n_avail'] == 3 and s['mi_epochs'] == 0
    assert s['caught'] and s['lead_s'] == 2.0
    s2 = E.score_outage(_row(err, [1] * 6), k=1.0)
    assert not s2['refused'] and s2['mi_epochs'] == 1 and not s2['caught']


def test_select_k_smallest_zero_mi():
    rows = [_row([1, 30], [1.0, 3.0])]   # k*3.717*3 >= 20 needs k >= 1.794 -> 2.0
    k, ok = E.select_k(rows)
    assert ok and k == 2.0
    k, ok = E.select_k([_row([30], [0.01])])
    assert not ok and k == E.K_GRID[-1]


def test_windowed_trailing_mean():
    tr = np.array([[0.0, 2.0], [0.1, 4.0], [5.0, 6.0], [20.0, 2.0]])
    t, w = windowed(tr, 0.0, 10.0, window=10.0)
    assert np.allclose(t, [0.0, 0.1, 5.0]) and np.allclose(w, [1.0, 1.5, 2.0])


def test_pseudo_trace_only_with_log_covariance():
    import copy
    from ccgins.cli import _build_inputs, _filter_config, _wheel_input, load_config
    from ccgins.pipeline import run
    raw = copy.deepcopy(load_config('configs/example_sim_wheel_stop.yaml'))
    raw['scenario']['duration'] = 40.0
    raw['gnss']['outages'] = [{'start': 20.0, 'duration': 10.0}]
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=900)
    cfg = _filter_config(raw); odo = _wheel_input(raw, truth, 900)
    off = run(truth, imu, gnss, spec, gs, cfg, odometry=odo)
    on = run(truth, imu, gnss, spec, gs, cfg, odometry=odo, log_covariance=True)
    assert off.extra['pseudo_trace'] is None
    tr = on.extra['pseudo_trace']
    assert tr.ndim == 2 and len(tr) > 0 and np.all(tr[:, 1] >= 0) and np.all(np.diff(tr[:, 0]) >= 0)
    assert np.array_equal(off.p_est, on.p_est)
