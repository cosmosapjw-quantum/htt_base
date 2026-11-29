"""Numerical counterexamples and independent checks for the split-noise subspace."""
import unittest

import numpy as np
from numpy.testing import assert_allclose

try:
    from scripts.r149.analyze_splits import support_geometry
except ModuleNotFoundError as exc:
    if exc.name not in {"scripts","scripts.r149","scripts.r149.analyze_splits"}:
        raise
    from analyze_splits import support_geometry


class TestSplitSupport(unittest.TestCase):
    def test_rank_deficient_sample_against_covariance_pseudoinverse(self):
        rng = np.random.default_rng(14903)
        y = rng.normal(size=(7,15))
        x = rng.normal(size=15)
        r,a = support_geometry(x,y)
        cov = np.cov(y,rowvar=False,ddof=1)
        precision = np.linalg.pinv(cov,hermitian=True)
        d = x-np.mean(y,axis=0)
        assert_allclose(r["support_pseudoinverse_quadratic"],d@precision@d,rtol=2e-14)
        assert_allclose(a["support_observed_uK"], cov@precision@d,atol=5e-14)
        assert_allclose((y-y.mean(axis=0))@a["orthogonal_residual_uK"],0.,atol=1e-13)
        self.assertEqual(r["centered_rank"],6)
        self.assertEqual(r["complement_dimension"],9)
        q,_ = np.linalg.qr(rng.normal(size=(15,15)))
        rotated,_ = support_geometry(x@q,y@q)
        for key in ("support_pseudoinverse_quadratic","orthogonal_residual_norm_uK"):
            assert_allclose(r[key],rotated[key],rtol=3e-14)

    def test_unseen_direction_and_duplicates(self):
        y = [[-1.,0.,0.],[0.,0.,0.],[1.,0.,0.]]
        first,_ = support_geometry([2.,0.,0.],y)
        second,_ = support_geometry([2.,0.,7.],y)
        self.assertEqual(second["centered_rank"],1)
        assert_allclose(first["support_pseudoinverse_quadratic"],4.)
        assert_allclose(second["support_pseudoinverse_quadratic"],4.)
        assert_allclose(second["orthogonal_residual_norm_uK"],7.)
        zero,_ = support_geometry([1.,2.],np.zeros((7,2)))
        self.assertEqual(zero["centered_rank"],0)
        self.assertEqual(zero["support_pseudoinverse_quadratic"],0.)
        self.assertEqual(zero["orthogonal_fraction_of_centered_squared_norm"],1.)
        repeated,_ = support_geometry([.1,.1],np.full((7,2),.1))
        self.assertEqual(repeated["centered_rank"],0)
        self.assertIsNone(repeated["orthogonal_fraction_of_centered_squared_norm"])

    def test_invalid_arguments(self):
        for x,y in [([1.,2.],[[1.,2.]]),([1.],[[1.,2.],[4.,5.]]),
                    ([np.nan],[[1.],[2.]]),([1.],[[np.inf],[2.]])]:
            with self.assertRaises(ValueError):
                support_geometry(x,y)


if __name__=="__main__":
    unittest.main()
