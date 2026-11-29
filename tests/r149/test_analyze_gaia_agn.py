"""Independent parameter-space deletion checks for the narrowly scoped R149 path."""
import copy
import unittest

import numpy as np
from numpy.testing import assert_allclose

try:
    from scripts.r149 import analyze_gaia_agn as adapter
except ModuleNotFoundError as exc:
    if exc.name != "scripts":
        raise
    import analyze_gaia_agn as adapter


class TestDeleteOne(unittest.TestCase):
    def test_direct_gls_after_removing_rows(self):
        rng = np.random.default_rng(14907)
        X = rng.normal(size=(4,12,8,5))
        y = rng.normal(size=(4,12,8))
        f = np.einsum("spia,spib->spab",X,X)
        s = np.einsum("spia,spi->spa",X,y)
        full,one = adapter.delete_one_refits(f,s)
        for shell in range(4):
            for omitted in range(-1,12):
                keep = np.arange(12)!=omitted
                target = 1000*np.linalg.lstsq(X[shell,keep].reshape(-1,5),y[shell,keep].ravel(),rcond=None)[0]
                observed = full[shell] if omitted<0 else one[omitted,shell]
                assert_allclose(observed,target,rtol=2e-13,atol=3e-12)

    def test_rejects_singular_full_and_singular_used_deletion(self):
        f = np.array([[[[1.,0.],[0.,1.]],[[1.,0.],[0.,0.]],[[1.,0.],[0.,0.]]]])
        s = np.ones((1,3,2))
        with self.assertRaises(np.linalg.LinAlgError):
            adapter.delete_one_refits(f,s)
        f[:,:,:,1] = 0.
        with self.assertRaises(np.linalg.LinAlgError):
            adapter.delete_one_refits(f,s)
        with self.assertRaises(ValueError):
            adapter.delete_one_refits(f,np.zeros((1,4,2)))

    def test_tail_counts_selected_pairs_and_identity_must_match(self):
        expected = {"draws":200,"seed":3,"input_sha256":{"flags":"test"},
                    "splits":{"ruwe":{"selected_pair":[8,47],"q":1.23,"draws_ge_observed":72}},
                    "membership":{},"agn_vs_non_agn":"fixed","schema":"fixture","units":"fixture",
                    "calibrated_p":None,"physical_Pi":None,"physical_GF":None,"estimator_replay":{"e":1e-15}}
        adapter.compare_reference(expected,expected)
        for key,other in [("selected_pair",[8,46]),("draws_ge_observed",73),("q",1.24)]:
            r = copy.deepcopy(expected)
            r["splits"]["ruwe"][key]=other
            with self.assertRaises((AssertionError,ValueError)):
                adapter.compare_reference(r,expected)
        r = copy.deepcopy(expected)
        r["input_sha256"]["flags"]="elsewhere"
        with self.assertRaises(ValueError):
            adapter.compare_reference(r,expected)


if __name__=="__main__":
    unittest.main()
