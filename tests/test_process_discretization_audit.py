import numpy as np
import pytest
from scipy.linalg import expm

from ccgins.filters import NavFilter
from scripts.audit_process_discretization import polynomial_discretization, second_order_propagation


def test_integrated_acceleration_noise_matches_closed_form():
    # Constant white acceleration drives velocity and integrated position.
    F = np.array([[0., 0.], [1., 0.]])
    L = np.diag([4., 0.])
    dt = .3
    Phi, Q = polynomial_discretization(F, L, dt)
    np.testing.assert_allclose(Phi, expm(F*dt))
    np.testing.assert_allclose(Q, 4*np.array([[dt, dt**2/2], [dt**2/2, dt**3/3]]))


def test_polynomial_matches_van_loan_to_third_order_and_is_psd():
    rng = np.random.default_rng(170)
    F = rng.normal(size=(6, 6))
    A = rng.normal(size=(6, 3))
    L = A @ A.T
    errors = []
    for dt in (.02, .01):
        Phi, Q = polynomial_discretization(F, L, dt)
        V = expm(np.block([[F, L], [np.zeros_like(F), -F.T]])*dt)
        exact_phi = V[:6, :6]
        exact_q = V[:6, 6:] @ exact_phi.T
        errors.append(np.linalg.norm(Phi-exact_phi)+np.linalg.norm(Q-exact_q))
        assert np.linalg.eigvalsh(Q).min() > -1e-12
    assert 7 < errors[0]/errors[1] < 9


def test_patch_restored_after_error():
    original = NavFilter.propagate
    with pytest.raises(RuntimeError):
        with second_order_propagation():
            assert NavFilter.propagate is not original
            raise RuntimeError('interrupt')
    assert NavFilter.propagate is original
