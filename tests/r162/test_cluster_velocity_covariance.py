import numpy as np
import pytest
from scripts.r162.cluster_velocity_covariance import load_table, projector


def test_tensor_basis_and_monopole_bulk_projection():
    rng = np.random.default_rng(162)
    n = rng.normal(size=(18, 3))
    n /= np.linalg.norm(n, axis=1)[:, None]
    d = rng.uniform(20, 100, size=18)
    tensor = np.array([[2., .3, -.5], [.3, -3., .2], [-.5, .2, 1.]])
    radial_velocity = n @ [22., -34., 7.] + d * (4.3 + np.einsum('ni,ij,nj->n', n, tensor, n))
    coefficients = projector(n, d) @ radial_velocity
    expected = [5/np.sqrt(2), 3/np.sqrt(6), np.sqrt(2)*.3, -np.sqrt(2)*.5, np.sqrt(2)*.2]
    np.testing.assert_allclose(coefficients, expected, rtol=1e-12, atol=1e-12)


def test_degenerate_sky_or_wrong_release_fails():
    with pytest.raises(ValueError, match="rank-deficient"):
        projector(np.ones((15, 3)) / np.sqrt(3), np.arange(1., 16.))
    with pytest.raises(ValueError, match="expected"):
        load_table(b'<!doctype html>')
