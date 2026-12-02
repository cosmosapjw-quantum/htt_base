import unittest

import numpy as np
from numpy.testing import assert_allclose
from scipy.linalg import block_diag, solve_triangular
from scipy.optimize import minimize_scalar

from scripts.r161.cross_covariance import minimum_discrepancy, variance_cancellation_witness
from scripts.r161.r160_cross_application import evaluate


class CrossCovarianceTests(unittest.TestCase):

    def test_scalar_and_proportional(self):
        for rho in (0, 0.125, 0.5, 1):
            value = minimum_discrepancy([4], [[4]], [[9]], rho)
            self.assertAlmostEqual(value.minimum, 16 / (13 + 12 * rho), places=13)
            assert_allclose(value.cross_block, [[-6 * rho]])
            matrix = np.array([[3., -.4], [-.4, 1.]])
            d = np.array([2., 1.])
            actual = minimum_discrepancy(d, matrix, 4 * matrix, rho)
            self.assertAlmostEqual(actual.minimum, d @ np.linalg.solve(matrix, d) / (5 + 4 * rho))

    def test_witness_and_independent_scalar_search(self):
        first = np.array([[4., 1.5], [1.5, 1.]])
        second = np.array([[.75, -.3], [-.3, 2.]])
        d = np.array([-2., 3.])
        for rho in (0, .2, .7, 1):
            result = minimum_discrepancy(d, first, second, rho)
            cross = result.cross_block
            joint = np.block([[first, cross], [cross.T, second]])
            self.assertGreaterEqual(np.linalg.eigvalsh(joint)[0], -1e-13)
            l1, l2 = map(np.linalg.cholesky, (first, second))
            k = solve_triangular(l1, cross, lower=True)
            k = solve_triangular(l2, k.T, lower=True).T
            self.assertAlmostEqual(np.linalg.norm(k, 2), rho)
            cov = first + second - cross - cross.T
            assert_allclose(cov @ result.dual_direction, d, rtol=1e-12)
            self.assertAlmostEqual(result.minimum, d @ np.linalg.solve(cov, d))
            self.assertLess(result.witness_relative_residual, 1e-12)

            def negative_ratio(angle):
                v = np.array([np.cos(angle), np.sin(angle)])
                a, b = v @ first @ v, v @ second @ v
                return -(v @ d)**2 / (a + b + 2 * rho * np.sqrt(a * b))

            edges = np.linspace(0, np.pi, 33)
            optimum = min(minimize_scalar(negative_ratio, bounds=(a, b), method="bounded").fun
                          for a, b in zip(edges[:-1], edges[1:]))
            self.assertAlmostEqual(result.minimum, -optimum, places=8)

    def test_basis_invariance_and_random_competitors(self):
        rng = np.random.default_rng(46378)
        p = 5
        a, b = [rng.normal(size=(p, p)) for _ in range(2)]
        c1, c2 = a @ a.T + np.eye(p), b @ b.T + np.eye(p)
        d = rng.normal(size=p)
        basis = rng.normal(size=(p, p)) + 3 * np.eye(p)
        l1, l2 = map(np.linalg.cholesky, (c1, c2))
        scores = []
        for rho in (0., .2, .5, .9, 1.):
            result = minimum_discrepancy(d, c1, c2, rho)
            transformed = minimum_discrepancy(basis @ d, basis @ c1 @ basis.T, basis @ c2 @ basis.T, rho)
            swapped = minimum_discrepancy(-d, c2, c1, rho)
            self.assertAlmostEqual(result.minimum, transformed.minimum)
            self.assertAlmostEqual(result.minimum, swapped.minimum)
            assert_allclose(transformed.cross_block, basis @ result.cross_block @ basis.T, atol=1e-11)
            for _ in range(30):
                k = rng.normal(size=(p, p))
                cross = l1 @ (k * rho / np.linalg.norm(k, 2)) @ l2.T
                score = d @ np.linalg.solve(c1 + c2 - cross - cross.T, d)
                self.assertLessEqual(result.minimum, score + 1e-10)
            scores.append(result.minimum)
        self.assertTrue(np.all(np.diff(scores) <= 0))

    def test_unbounded_upper_witness(self):
        a = np.array([[2., .4], [.4, 1.]])
        b = np.array([[.6, -.2], [-.2, 3.]])
        d = np.array([1., -2.])
        cert = variance_cancellation_witness(d, a, b)
        w = np.array(cert["normalized_direction"])
        assert_allclose([w @ a @ w, w @ b @ w], [1., 1.], atol=1e-12)
        for rho in (.5, .999, .999999):
            x = rho * np.outer(a @ w, b @ w)
            score = d @ np.linalg.solve(a + b - x - x.T, d)
            self.assertGreaterEqual(score + 1e-5, cert["divergence_coefficient"] / (1 - rho))
        self.assertIsNone(variance_cancellation_witness(d, a, 2 * a))

    def test_input_contract_and_zero(self):
        c = np.eye(2)
        result = minimum_discrepancy(np.zeros(2), c, c)
        self.assertEqual(result.minimum, 0.)
        assert_allclose(result.cross_block, 0.)
        for second in (block_diag(1., 0.), np.array([[1., .5], [.2, 1.]]), [[np.nan]], [[1., 0.]]):
            with self.assertRaises(ValueError):
                minimum_discrepancy([1., 2.], c, second)
        for rho in (-.1, 1.1, np.nan):
            with self.assertRaises(ValueError):
                minimum_discrepancy([1., 2.], c, c, rho)

    def test_application_schema_and_fixed_order(self):
        blocks = dict(
            schema="htt.r161.r160-stf-input/1", map="2MPP_redshift", conditional_coras_realizations=256,
            stf_indices=[9 * k + s for k in range(4) for s in range(4, 9)],
            residual=np.ones(20), measurement_covariance=np.eye(20), map_proxy_covariance=np.eye(20),
            n_groups=100, group_id_order_sha256="fixture",
        )
        rows = evaluate(blocks, [0., 1.])["curve"]
        assert_allclose([row["minimum_quadratic"] for row in rows], [10., 5.])
        with self.assertRaises(ValueError):
            evaluate(dict(blocks, stf_indices=blocks["stf_indices"][::-1]), [1.])
        with self.assertRaises(ValueError):
            evaluate(dict(blocks, conditional_coras_realizations=0), [1.])


if __name__ == "__main__":
    unittest.main()
