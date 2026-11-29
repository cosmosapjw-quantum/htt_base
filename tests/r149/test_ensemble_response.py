"""Independent refits, finite-rank identities and degeneracies."""
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

try:
    from htt.obsstat import ensemble_response as er
except ModuleNotFoundError as exc:
    if exc.name != "htt":
        raise
    import ensemble_response as er


def direct_refits(x):
    scores = []
    for i, row in enumerate(x):
        other = np.delete(x,i,axis=0)
        delta = row - other.mean(axis=0)
        covariance = np.atleast_2d(np.cov(other,rowvar=False,ddof=1))
        scores.append(delta @ np.linalg.solve(covariance,delta))
    return np.array(scores)


class TestMahalanobis(unittest.TestCase):
    def test_multivariate_refits_and_affine_invariance(self):
        rng = np.random.default_rng(1149)
        b = rng.normal(size=(5,5)) + 3*np.eye(5)
        x = rng.normal(size=(43,5))
        x[:,3] += .81*x[:,0]
        original = er.loo_mahalanobis(x)
        assert_allclose(original,direct_refits(x),rtol=3e-14,atol=2e-14)
        transformed = (x @ b + np.arange(5)) * np.geomspace(1e-16,1e12,5)
        assert_allclose(er.loo_mahalanobis(transformed),original,rtol=6e-14,atol=4e-14)

    def test_one_dimensional_closed_form(self):
        x = np.arange(-3,4,dtype=float)
        # Center zero, scalar scatter 28. For x=3: h=9/28, denominator=5/8.
        scores = er.loo_mahalanobis(x[:,None])
        assert_allclose(scores[[0,6]], [3.5,3.5],rtol=2e-15)
        assert_allclose(scores[3],0.,atol=1e-28)
        assert_allclose(scores,direct_refits(x[:,None]),atol=1e-14)

    def test_minimum_deletion_sample_size(self):
        x = np.array([[0.],[1.],[3.]])
        assert_allclose(er.loo_mahalanobis(x), [2.,1/18,25/2],rtol=6e-15)
        # Enough rows and SPD pooled scatter, but one omission leaves two zeros.
        with self.assertRaisesRegex(ValueError, "leave-one-out scatter"):
            er.loo_mahalanobis([[0.],[0.],[1.]])
        with self.assertRaisesRegex(ValueError, "N>=p"):
            er.loo_mahalanobis([[0.],[1.]])

    def test_heldout_fixed_training(self):
        rng = np.random.default_rng(36)
        z = rng.normal(size=(60,4))
        train,test = z[:35],z[35:]
        covariance = np.cov(train,rowvar=False)
        delta = test-train.mean(axis=0)
        expected = np.sum(delta*np.linalg.solve(covariance,delta.T).T,axis=1)
        assert_allclose(er.fixed_training_scores(train,test),expected,rtol=1e-14)
        assert_array_equal(er.fixed_training_scores(train[::-1],test),er.fixed_training_scores(train,test))

    def test_failures_are_explicit(self):
        rng = np.random.default_rng(429)
        x = rng.normal(size=(20,3))
        for bad in [x[:4], x*1j, x[:,0], np.zeros((16,2)), np.empty((0,2)),
                    np.column_stack((x,x[:,0]+x[:,1])),
                    np.column_stack((x,x[:,0]+x[:,1]+1e-13*x[:,2])),
                    np.full_like(x,np.nan)]:
            with self.subTest(shape=bad.shape), self.assertRaises(ValueError):
                er.loo_mahalanobis(bad)
        # The pooled sample is SPD; only removing row 0 destroys its rank.
        exceptional = np.column_stack((np.arange(14.),np.eye(14)[:,0]))
        with self.assertRaisesRegex(ValueError,"leave-one-out scatter"):
            er.loo_mahalanobis(exceptional)
        with self.assertRaises(ValueError):
            er.fixed_training_scores(x,x[:,:1])
        with self.assertRaises(ValueError):
            er.fixed_training_scores(x[:3],x)


class TestConformalRanks(unittest.TestCase):
    def test_duplicate_rows_permutation_and_finite_sample_bound(self):
        rng = np.random.default_rng(53)
        x = rng.normal(size=(39,15))
        x[[2,7,12]] = x[0]
        scan = er.pooled_view_scan(x)
        perm = rng.permutation(len(x))
        changed = er.pooled_view_scan(x[perm])
        for key in ("scores","local_counts","global_scores","global_counts"):
            assert_array_equal(getattr(changed,key),getattr(scan,key)[perm])
        for key in ("scores","local_counts","global_counts"):
            a = getattr(scan,key)
            assert_array_equal(a[[2,7,12]],np.repeat(a[[0]],3,axis=0))
        for ranks in (*scan.local_counts.T,scan.global_counts):
            for k in range(1,len(x)+1):
                self.assertLessEqual(np.count_nonzero(ranks <= k),k)
        for j in range(7):
            brute = [np.count_nonzero(scan.scores[:,j] >= t) for t in scan.scores[:,j]]
            assert_array_equal(brute,scan.local_counts[:,j])
        for i,s in enumerate(scan.global_scores):
            self.assertEqual(scan.global_counts[i], np.count_nonzero(scan.global_scores >= s))

    def test_predeclared_projection_and_duplicate_view(self):
        rng = np.random.default_rng(83)
        x = rng.normal(size=(75,5))
        proj = rng.normal(size=(5,3))
        views = {"first":[0,1], "other":proj}
        scan = er.pooled_view_scan(x,views)
        assert_allclose(scan.scores[:,1],direct_refits(x@proj),rtol=3e-14)
        repeated = er.pooled_view_scan(x,dict(views, first_copy=[0,1]))
        assert_array_equal(repeated.global_counts,scan.global_counts)
        only = er.pooled_view_scan(x,{"one":[1,0]})
        assert_array_equal(only.local_counts[:,0],only.global_counts)

    def test_tail_ties_and_view_validation(self):
        assert_array_equal(er.upper_tail_counts([1.,2.,2.,7.,7.,7.]),[6,5,5,3,3,3])
        assert_array_equal(er.upper_tail_counts(np.ones((6,2))),np.full((6,2),6))
        x = np.random.default_rng(36).normal(size=(18,4))
        for bad in [{}, {"out":[5]}, {"duplicate":[1,1]}, {"negative":[-1]},
                    {"nonintegral":[1.,2.]}, {"empty":[]}, {"matrix":np.ones((3,1))}]:
            with self.assertRaises(ValueError):
                er.pooled_view_scan(x,bad)
        with self.assertRaises(ValueError):
            er.pooled_view_scan(x)
        with self.assertRaises(ValueError):
            er.upper_tail_counts([1,np.inf])


if __name__ == "__main__":
    unittest.main()
