"""The scenario intervention must remain dynamically and stochastically matched."""
import numpy as np
from ccgins.filters import mechanize
from ccgins.sim import G_NAV, ImuSpec, generate_trajectory, simulate_imu, simulate_gnss, GnssSpec
from scripts.audit_maneuver import excite


def test_maneuver_closure_and_matching():
    native = generate_trajectory(duration=180., dt=.1, seed=900)
    changed = excite(native)
    outside = (native.t <= 90.) | (native.t >= 120.)
    np.testing.assert_array_equal(changed.R[outside], native.R[outside])
    np.testing.assert_array_equal(changed.v_body, native.v_body)
    np.testing.assert_allclose(changed.v[outside], native.v[outside], atol=1e-14)
    assert np.max(np.abs(changed.R-native.R)) > .1
    R, v, p = changed.R[0], changed.v[0], changed.p[0]
    earth = dict(w_ie=None, g=G_NAV)
    for k in range(len(changed.t)-1):
        R, v, p = mechanize(R, v, p, changed.gyro[k], changed.accel[k], changed.dt, earth)
        np.testing.assert_allclose(R, changed.R[k+1], atol=1e-11)
        np.testing.assert_allclose(v, changed.v[k+1], atol=1e-10)
        np.testing.assert_allclose(p, changed.p[k+1], atol=1e-8)
    a, b = simulate_imu(native, ImuSpec(), 900), simulate_imu(changed, ImuSpec(), 900)
    np.testing.assert_array_equal(a.accel_bias, b.accel_bias)
    np.testing.assert_array_equal(a.gyro_bias, b.gyro_bias)
    np.testing.assert_allclose(a.accel-native.accel, b.accel-changed.accel, atol=1e-14)
    np.testing.assert_allclose(a.gyro-native.gyro, b.gyro-changed.gyro, atol=1e-14)
    gs = GnssSpec(outages=[(60., 30.), (120., 60.)])
    ga, gb = simulate_gnss(native, gs, 900), simulate_gnss(changed, gs, 900)
    def residual(g, tr):
        return g.pos-tr.p[g.idx]-np.einsum('nij,j->ni', tr.R[g.idx], gs.lever_arm)
    np.testing.assert_allclose(residual(ga, native), residual(gb, changed), atol=1e-12)
    np.testing.assert_array_equal(ga.valid, gb.valid)


def test_corrected_force_tilt_bias_cancellation():
    from ccgins.geometry import so3_exp
    from scripts.audit_maneuver import corrected_force_error
    R = so3_exp(np.array([.1, -.2, .3]))
    Rhat = R @ so3_exp(np.array([0., .01, 0.]))
    f = np.array([.5, -.1, 9.81])
    # A body bias error can cancel an attitude error in acceleration exactly.
    ba = f - Rhat.T @ R @ f
    np.testing.assert_allclose(corrected_force_error(R, Rhat, f, ba), 0., atol=1e-14)
    np.testing.assert_allclose(corrected_force_error(R, R, f, ba), -ba, atol=1e-14)
