import numpy as np
import pytest
from ccgins.zupt import OdometryData
from scripts.audit_wheel_cadence import subsample


def test_subsampling_preserves_sensor_errors_and_missing_epochs():
    w = OdometryData(np.arange(1,21)/10, np.arange(20.)+7,
                     np.linspace(.05,.1,20), np.eye(3), np.array([-1.,0.,0.]),
                     np.arange(20) % 3 != 0)
    out = subsample(w, 10)
    for name in ('t','speed','sigma','valid'):
        np.testing.assert_array_equal(getattr(out,name),getattr(w,name)[::10])
    np.testing.assert_array_equal(out.lever_b,w.lever_b)
    np.testing.assert_array_equal(out.C_vb,w.C_vb)
    out.speed[0] = -99
    assert w.speed[0] == 7
    for stride in (True,0,-1,1.5):
        with pytest.raises(ValueError):
            subsample(w,stride)
