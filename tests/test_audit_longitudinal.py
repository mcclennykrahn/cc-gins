"""Independent discrete closure and paired-noise checks for changed speed."""
import numpy as np
from ccgins.filters import mechanize
from ccgins.sim import G_NAV, ImuSpec, generate_trajectory, simulate_imu
from scripts.audit_longitudinal import excite


def test_longitudinal_closure_and_standardized_noise():
    a = generate_trajectory(duration=180., dt=.1, seed=900)
    b = excite(a)
    outside = (a.t <= 90.) | (a.t >= 120.)
    np.testing.assert_array_equal(a.R, b.R)
    np.testing.assert_array_equal(a.v_body[outside], b.v_body[outside])
    assert np.max(np.abs(a.v_body-b.v_body)) > 1.
    R, v, p = b.R[0], b.v[0], b.p[0]
    for k in range(len(b.t)-1):
        R, v, p = mechanize(R, v, p, b.gyro[k], b.accel[k], b.dt,
                            dict(w_ie=None, g=G_NAV))
        np.testing.assert_allclose(R, b.R[k+1], atol=1e-11)
        np.testing.assert_allclose(v, b.v[k+1], atol=1e-10)
        np.testing.assert_allclose(p, b.p[k+1], atol=1e-8)
    spec = ImuSpec()
    ia, ib = simulate_imu(a, spec, 900), simulate_imu(b, spec, 900)
    np.testing.assert_array_equal(ia.accel_bias, ib.accel_bias)
    np.testing.assert_array_equal(ia.gyro_bias, ib.gyro_bias)
    for tr, im in [(a, ia), (b, ib)]:
        scale = spec.densities()['accel']/np.sqrt(tr.dt) + spec.vib_accel_per_mps*np.abs(tr.v_body[:, :1])
        z = (im.accel-tr.accel-im.accel_bias)/scale
        if tr is a:
            za = z
        else:
            np.testing.assert_allclose(za, z, atol=1e-12)
