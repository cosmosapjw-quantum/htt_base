import unittest
import numpy as np
from numpy.testing import assert_allclose
from scipy.linalg import block_diag

from scripts.r162.pantheon_flow import gradient_study, profile_flow, residual, velocity_profile
from scripts.r161.gaussian_response import whiten


class TestPantheonFlow(unittest.TestCase):
    def test_profile_against_full_joint_gls_and_endpoint_sign(self):
        rng = np.random.default_rng(162)
        n = 37
        y, H, D, g = rng.normal(size=n), rng.normal(size=(n, 3)), rng.normal(size=(n, 5)), rng.normal(size=n)
        C = block_diag(*[np.array([[1., .2], [.2, 2.]])]*18, np.ones((1, 1)))
        X = np.column_stack((H, D, g))
        precision = np.linalg.solve(C, X)
        cov = np.linalg.inv(X.T@precision)
        coeff = cov @ (precision.T@y)
        white = whiten(C, np.column_stack((H, D, g, y)))
        eff = residual(white[:, 3:], white[:, :3])
        tested = profile_flow(eff[:, 6], eff[:, :5], eff[:, 5])
        assert_allclose(tested['profiled']['q_mag'], coeff[3:8])
        assert_allclose(tested['beta'], coeff[-1])
        assert_allclose(tested['beta_se']**2, cov[-1, -1])
        fixed = tested['nominal']['q_mag']
        assert_allclose(np.subtract(tested['cmb_endpoint']['q_mag'], fixed),
                        tested['q_shift_cmb_minus_hd_mag'])

    def test_physical_profile_and_identifiability_limit(self):
        radius = 100.
        r = np.array([50., 100., 200.])
        def potential(r):
            return .5*r**2*np.exp(-.5*(r/radius)**2)
        assert_allclose(velocity_profile(r, radius),
                        (potential(r+1e-3)-potential(r-1e-3))/(2e-3*r), atol=1e-9)
        rng=np.random.default_rng(163)
        D=rng.normal(size=(40, 5))
        g, y = rng.normal(size=(2, 40))
        H = np.ones((40, 1))
        B = D*np.linspace(-.12,.9,40)[:, None]
        study=gradient_study(y, D, g, H, B, (radius,))
        assert study['infinite']['estimable_common_rank'] == 0
        assert study['100']['estimable_common_rank'] == 5
        assert all(0 < v < 1 for v in study['100']['information_retention'])


if __name__ == "__main__":
    unittest.main()
