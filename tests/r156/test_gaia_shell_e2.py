import numpy as np

from scripts.r156 import gaia_shell_e2 as e2


def test_e2_columns_span_the_tangent_tensor_field():
    to_s, residual, outside = e2.tensor_map()
    assert residual < 1e-12
    assert outside < 1e-12
    # Orthonormal tensors keep the Frobenius norm up to the constant of the template basis.
    g = to_s.T @ to_s
    assert np.allclose(g, g[0, 0] * np.eye(5), atol=1e-10)
