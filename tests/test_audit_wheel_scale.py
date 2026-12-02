import numpy as np
import pytest
from ccgins.zupt import OdometryData
from scripts.audit_wheel_scale import marginal_scale_uncertainty


def test_scale_variance_preserves_measurements_and_missing_flags():
    w = OdometryData([.1,.2,.3], [-20.,0.,20.], .05, np.eye(3), [1.,0.,0.], [True,False,True])
    out = marginal_scale_uncertainty(w)
    np.testing.assert_allclose(out.sigma**2, [.0425,.0025,.0425])
    for name in ('t','speed','valid','C_vb','lever_b'):
        np.testing.assert_array_equal(getattr(out,name),getattr(w,name))
    out.speed[0] = 0
    assert w.speed[0] == -20
    for bad in (-1,np.nan,np.inf):
        with pytest.raises(ValueError):
            marginal_scale_uncertainty(w,bad)
