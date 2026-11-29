"""The colored-noise control must preserve every other sensor input."""
import numpy as np

from ccgins.sim import GnssSpec, generate_trajectory
from scripts.audit_joint_noise_controls import paired_gnss


def test_multipath_control_preserves_white_draws_geometry_and_outages():
    truth = generate_trajectory(duration=6., dt=.1, seed=19)
    spec = GnssSpec(mp_sigma=.5, outages=[(2., 2.)])
    arms = paired_gnss(truth, spec, 19)
    native, zero = arms['native_mp'], arms['zero_mp']
    for name in ('t', 'idx', 'valid', 'sigma', 'spoofed'):
        np.testing.assert_array_equal(getattr(native, name), getattr(zero, name))
    antenna = truth.p[zero.idx] + np.einsum('nij,j->ni', truth.R[zero.idx], spec.lever_arm)
    rng = np.random.default_rng(20019)
    white = rng.standard_normal(zero.pos.shape) * zero.sigma
    expected_mp = np.zeros_like(white)
    a = np.exp(-1. / spec.mp_tau)
    for k in range(1, len(white)):
        expected_mp[k] = a*expected_mp[k-1] + np.sqrt(1-a*a)*.5*rng.standard_normal(3)
    np.testing.assert_allclose(zero.pos-antenna, white, atol=1e-14)
    np.testing.assert_allclose(native.pos-zero.pos, expected_mp, atol=1e-14)
    assert spec.mp_sigma == .5  # the scenario contract is never mutated
