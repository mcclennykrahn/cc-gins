import numpy as np

from ccgins.startup import StartupConfig
from scripts.audit_startup_multiscale import multiscale_window


def test_multiscale_earliest_then_shortest_and_retains_gates():
    seen = []
    cfg = StartupConfig()
    t = np.arange(31.)
    def original(ts, gyro, dt, gnss, candidate, sig):
        assert ts is t and dt == 1. and sig == 1.2
        assert candidate.steady_max_accel == cfg.steady_max_accel
        assert candidate.steady_max_turn_deg == cfg.steady_max_turn_deg
        assert candidate.deadline_s == cfg.deadline_s
        seen.append(candidate.steady_window_s)
        return {8.: None, 10.: (10, 20, .2), 15.: (4, 19, .1), 20.: (0, 20, .05)}[candidate.steady_window_s]
    assert multiscale_window(original, t, None, 1., None, cfg, 1.2) == (4, 19, .1)
    assert seen == [8., 10., 15., 20.]
    assert cfg.steady_window_s == 10.


def test_multiscale_refuses_when_every_window_refuses():
    assert multiscale_window(lambda *a: None, np.arange(5.), None, 1., None,
                             StartupConfig(), 1.) is None
