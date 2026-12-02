from unittest import TestCase

import numpy as np

from scripts.r162.cf4_correlation_threshold import critical_correlation


class CorrelationThresholdTests(TestCase):
    def test_scalar_solution_and_unattainable_target(self):
        # q(rho) = 9 / (1 + 4 + 4 rho) for scalar X-Y.
        d, a, b = [3.0], [[1.0]], [[4.0]]
        result = critical_correlation(d, a, b, 1.5)
        self.assertAlmostEqual(result["rho"], .25)
        self.assertAlmostEqual(result["whitened_witness_norm"], .25)
        self.assertAlmostEqual(result["quadratic"], 1.5)
        self.assertAlmostEqual(result["directional_lower_bound"], .25)
        self.assertEqual(critical_correlation(d, a, b, 2)["rho"], 0)
        self.assertIsNone(critical_correlation(d, a, b, .9)["rho"])
        self.assertAlmostEqual(critical_correlation(d, a, b, 1)["rho"], 1)

    def test_zero_residual_zero_reference(self):
        result = critical_correlation([0.], [[1.]], [[1.]], 0.)
        self.assertEqual(result["rho"], 0.)
        self.assertEqual(result["directional_lower_bound"], 0.)

    def test_basis_change_preserves_threshold(self):
        d = np.array([2., 1.])
        a = np.array([[1., .2], [.2, 2.]])
        b = np.diag([1., 2.])
        m = np.array([[2., .4], [1., .6]])
        before = critical_correlation(d, a, b, 1.5)
        after = critical_correlation(m @ d, m @ a @ m.T, m @ b @ m.T, 1.5)
        self.assertTrue(0 < before["rho"] < 1)
        self.assertAlmostEqual(after["rho"], before["rho"])
        self.assertAlmostEqual(after["rho"], after["directional_lower_bound"])
