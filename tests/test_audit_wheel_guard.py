import numpy as np
import pytest
from ccgins.zupt import OdometryData
from scripts.audit_wheel_guard import jump_guard, inject


def stream(t, speed, valid=None):
    return OdometryData(np.asarray(t,float),np.asarray(speed,float),.05,
                        np.eye(3),np.zeros(3),valid)


def test_latch_and_prefix_causality():
    w = stream([.1,.2,.3,.4],[10,10.1,11,10.2])
    out, trip = jump_guard(w)
    assert trip == .3
    assert out.valid.tolist() == [True,True,False,False]
    for n in range(1,5):
        prefix = stream(w.t[:n],w.speed[:n])
        np.testing.assert_array_equal(jump_guard(prefix)[0].valid,out.valid[:n])
    np.testing.assert_array_equal(w.valid,True)
    np.testing.assert_array_equal(out.speed,w.speed)


def test_invalid_sample_not_used_and_elapsed_time_bound():
    w = stream([.1,.2,.3],[10,100,10.5],np.array([True,False,True]))
    out, trip = jump_guard(w)
    assert trip is None
    np.testing.assert_array_equal(out.valid,w.valid)
    for v in [0,-1,float('nan')]:
        with pytest.raises(ValueError):
            jump_guard(w,max_accel=v)


def test_slow_slip_negative_control_and_fault_boundaries():
    w = stream(np.arange(134.,167.,.1), np.full(330,10.))
    step = inject(w,'step')
    ramp = inject(w,'ramp')
    assert jump_guard(ramp)[1] is None
    assert np.max(ramp.speed) == pytest.approx(10.5)
    assert np.all(step.speed[(w.t < 135.) | (w.t >= 165.)] == 10.)
    with pytest.raises(ValueError):
        inject(w,'unknown')
