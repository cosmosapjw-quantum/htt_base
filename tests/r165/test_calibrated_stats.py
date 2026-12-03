"""Meaningful algebra, calibration, and optional R161 integration checks."""

import itertools
import unittest
from types import SimpleNamespace

import numpy as np
from scipy.stats import chi2, f, t

from scripts.r165.calibrated_stats import (
    SyntheticEigenEnvelope,
    directional_gaussian_test,
    envelope_lower_bound,
    known_covariance_gaussian_test,
    paired_block_covariance,
    wishart_quadratic_test,
)


def spd_sqrt(matrix):
    values, vectors = np.linalg.eigh(matrix)
    return (vectors * np.sqrt(values)) @ vectors.T


class CalibratedStatsTests(unittest.TestCase):
    def setUp(self):
        self.c1 = np.array([[2.0, 0.6], [0.6, 1.0]])
        self.c2 = np.array([[1.0, -0.4], [-0.4, 3.0]])
        self.d = np.array([1.2, -0.7])

    def test_scalar_and_proportional_exact(self):
        for rho in (0.0, 0.6, 1.0):
            engine = SyntheticEigenEnvelope(self.c1, 4.0 * self.c1, rho)
            q, scale = engine.evaluate(self.d)
            expected = self.d @ np.linalg.solve((5.0 + 4.0 * rho) * self.c1, self.d)
            self.assertAlmostEqual(float(q), expected, places=13)
            if rho:
                self.assertAlmostEqual(float(scale), 2.0, places=13)

    def test_zero_cross_covariance_exact(self):
        q, _ = SyntheticEigenEnvelope(self.c1, self.c2, 0.0).evaluate(self.d)
        expected = self.d @ np.linalg.solve(self.c1 + self.c2, self.d)
        self.assertAlmostEqual(float(q), expected, places=13)

    def test_noncommuting_primal_dual_witness(self):
        rho = 0.6
        q, scale = SyntheticEigenEnvelope(self.c1, self.c2, rho).evaluate(self.d)
        self.assertAlmostEqual(float(q), 0.3964412884422061, places=13)
        self.assertAlmostEqual(float(scale), 1.1432895410130888, places=12)
        h = (1 + rho * scale) * self.c1 + (1 + rho / scale) * self.c2
        w = np.linalg.solve(h, self.d)
        a, b = w @ self.c1 @ w, w @ self.c2 @ w
        first, second = spd_sqrt(self.c1), spd_sqrt(self.c2)
        k = -rho * np.outer(first @ w, second @ w) / np.sqrt(a * b)
        cross = first @ k @ second
        difference_cov = self.c1 + self.c2 - cross - cross.T
        self.assertLessEqual(np.linalg.norm(k, 2), rho + 2e-14)
        self.assertGreater(np.linalg.eigvalsh(np.block([[self.c1, cross], [cross.T, self.c2]])).min(), 0)
        np.testing.assert_allclose(difference_cov @ w, self.d, rtol=2e-13, atol=2e-13)
        self.assertAlmostEqual(float(q), self.d @ np.linalg.solve(difference_cov, self.d), places=12)

    def test_lower_bound_valid_without_optimizer_convergence(self):
        rho = 0.6
        q, _ = SyntheticEigenEnvelope(self.c1, self.c2, rho).evaluate(self.d)
        for scale in (0.02, 0.3, 1.0, 2.0, 100.0):
            self.assertLessEqual(envelope_lower_bound(self.d, self.c1, self.c2, rho, scale), float(q) + 2e-14)
        rng = np.random.default_rng(701)
        first, second = spd_sqrt(self.c1), spd_sqrt(self.c2)
        for _ in range(40):
            k = rng.normal(size=(2, 2))
            k *= rho * rng.uniform() / np.linalg.norm(k, 2)
            cross = first @ k @ second
            true_cov = self.c1 + self.c2 - cross - cross.T
            self.assertLessEqual(float(q), self.d @ np.linalg.solve(true_cov, self.d) + 2e-13)

    def test_congruence_and_scale_invariance(self):
        q, _ = SyntheticEigenEnvelope(self.c1, self.c2, 0.6).evaluate(self.d)
        transform = np.array([[2.0, 0.4], [-0.3, 1.1]])
        qt, _ = SyntheticEigenEnvelope(transform @ self.c1 @ transform.T,
                                      transform @ self.c2 @ transform.T, 0.6).evaluate(transform @ self.d)
        qu, _ = SyntheticEigenEnvelope(1e6 * self.c1, 1e6 * self.c2, 0.6).evaluate(1e3 * self.d)
        self.assertAlmostEqual(float(q), float(qt), places=12)
        self.assertAlmostEqual(float(q), float(qu), places=12)

    def test_directional_bound_is_attained(self):
        rho, direction = 0.6, np.array([0.2, -1.0])
        result = directional_gaussian_test(self.d, self.c1, self.c2, direction, rho=rho)
        first, second = spd_sqrt(self.c1), spd_sqrt(self.c2)
        u, v = first @ direction, second @ direction
        for sign, target in ((-1, result.maximum_variance), (1, result.minimum_variance)):
            k = sign * rho * np.outer(u, v) / (np.linalg.norm(u) * np.linalg.norm(v))
            cross = first @ k @ second
            actual = direction @ (self.c1 + self.c2 - cross - cross.T) @ direction
            self.assertAlmostEqual(actual, target, places=12)

    def test_wishart_scalar_matches_student_t(self):
        result = wishart_quadratic_test([2.0], [[3.0]], covariance_df=9)
        self.assertAlmostEqual(result.p_value, 2.0 * t.sf(2.0 / np.sqrt(3.0), 9), places=14)
        mean_case = wishart_quadratic_test([2.0 * np.sqrt(1.1)], [[3.0]],
                                          covariance_df=9, estimated_mean_n=10)
        self.assertAlmostEqual(mean_case.p_value, result.p_value, places=14)

    def test_analytic_invalid_calibrations(self):
        cut = chi2.isf(0.05, 1)
        self.assertAlmostEqual(f.sf(cut, 1, 2), 0.1890624114684614, places=13)
        self.assertAlmostEqual(chi2.sf(cut - np.log(4.0), 1), 0.1171388994969429, places=13)
        self.assertAlmostEqual(chi2.sf(cut, 20), 0.9999666906858335, places=13)

    def test_paired_multiplier_covariance_by_complete_sign_enumeration(self):
        h1 = np.array([[1., 2.], [-2., .5], [0., -1.], [1., -1.5]]) / 4
        h2 = np.array([[2., 1.], [-1., -1.], [-1., 2.], [0., -2.]]) / 4
        estimate = paired_block_covariance(h1, h2)
        signs = np.array(list(itertools.product((-1., 1.), repeat=4)))
        a = np.sqrt(estimate["factor"]) * signs @ h1
        b = np.sqrt(estimate["factor"]) * signs @ h2
        np.testing.assert_allclose(a.T @ b / len(signs), estimate["X"], atol=1e-15)
        np.testing.assert_allclose((a-b).T @ (a-b) / len(signs), estimate["S"], atol=1e-15)
        np.testing.assert_allclose(estimate["C1"]+estimate["C2"]-estimate["X"]-estimate["X"].T,
                                   estimate["S"], atol=1e-15)
        joint = np.block([[estimate["C1"], estimate["X"]], [estimate["X"].T, estimate["C2"]]])
        self.assertGreaterEqual(np.linalg.eigvalsh(joint).min(), -1e-14)

    def test_adapter_does_not_calibrate_an_arbitrary_reported_minimum(self):
        def deliberately_inexact_solver(d, c1, c2, rho):
            return SimpleNamespace(minimum=1e6, dual_direction=np.array([1.0, 1.0]),
                                   cross_block=np.zeros((2, 2)), witness_relative_residual=0.2)
        result = known_covariance_gaussian_test(self.d, self.c1, self.c2, rho=0.6,
                                               minimum_discrepancy_fn=deliberately_inexact_solver)
        optimum, _ = SyntheticEigenEnvelope(self.c1, self.c2, 0.6).evaluate(self.d)
        self.assertLessEqual(result.q_lower, float(optimum) + 2e-14)
        self.assertGreaterEqual(result.p_upper, chi2.sf(float(optimum), 2) - 2e-14)
        self.assertNotEqual(result.q_lower, result.production_minimum)

    def test_r161_integration_when_available(self):
        try:
            from scripts.r161.cross_covariance import minimum_discrepancy
        except ModuleNotFoundError:
            self.skipTest("R161 source is remote; rerun this check in repository after integration")
        for rho in (0.0, 0.2, 0.6, 1.0):
            result = known_covariance_gaussian_test(self.d, self.c1, self.c2, rho=rho,
                                                   minimum_discrepancy_fn=minimum_discrepancy)
            q, _ = SyntheticEigenEnvelope(self.c1, self.c2, rho).evaluate(self.d)
            self.assertAlmostEqual(result.q_lower, float(q), places=11)
            self.assertAlmostEqual(result.production_minimum, float(q), places=11)

    def test_input_rejections_and_zero(self):
        q, _ = SyntheticEigenEnvelope(self.c1, self.c2, 1.0).evaluate(np.zeros(2))
        self.assertEqual(float(q), 0.0)
        for bad in (np.zeros((2, 2)), np.array([[1., 2.], [0., 1.]]), np.diag([1., -1.])):
            with self.assertRaises(ValueError):
                SyntheticEigenEnvelope(bad, self.c2, .5)
        with self.assertRaises(ValueError):
            SyntheticEigenEnvelope(self.c1, self.c2, 1.1)
        with self.assertRaises(ValueError):
            directional_gaussian_test(self.d, self.c1, self.c2, [0., 0.], rho=.6)
        with self.assertRaises(ValueError):
            wishart_quadratic_test(self.d, self.c1, covariance_df=1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
