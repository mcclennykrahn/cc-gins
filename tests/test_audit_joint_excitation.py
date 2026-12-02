"""Check combined excitation preserves outage motion and discrete dynamics."""
import numpy as np
from ccgins.sim import G_NAV, generate_trajectory
from ccgins.filters import mechanize
from scripts.audit_joint_excitation import joint


def test_joint_excitation_closure_and_outage_motion():
    native = generate_trajectory(duration=180., dt=.1, seed=900)
    changed = joint(native)
    outside = (native.t <= 90.) | (native.t >= 120.)
    np.testing.assert_array_equal(changed.R[outside], native.R[outside])
    np.testing.assert_array_equal(changed.v_body[outside], native.v_body[outside])
    np.testing.assert_allclose(changed.v[outside], native.v[outside], atol=1e-14)
    assert np.max(np.abs(changed.v_body-native.v_body)) > 1.
    assert np.max(np.abs(changed.R-native.R)) > .1
    R, v, p = changed.R[0], changed.v[0], changed.p[0]
    for k in range(len(changed.t)-1):
        R, v, p = mechanize(R, v, p, changed.gyro[k], changed.accel[k], changed.dt,
                            dict(w_ie=None, g=G_NAV))
        np.testing.assert_allclose(R, changed.R[k+1], atol=1e-11)
        np.testing.assert_allclose(v, changed.v[k+1], atol=1e-10)
        np.testing.assert_allclose(p, changed.p[k+1], atol=1e-8)
