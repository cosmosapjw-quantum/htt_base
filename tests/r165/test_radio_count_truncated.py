"""Independent quadrature, likelihood-gradient and probability-law validation."""
import unittest
from scripts.r165 import radio_count_truncated as target


class TruncatedGaussianValidation(unittest.TestCase):
    def test_independent_quadrature_gradient_and_survival(self):
        checks = target.validation_checks()
        self.assertEqual(checks['status'], 'passed')
        self.assertEqual(len(checks['log_cdf_quadrature']), 9)
        self.assertEqual(len(checks['analytic_gradient']), 3)
        self.assertEqual(checks['probability_symmetry_monotonicity'], 'passed')


if __name__ == '__main__':
    unittest.main()
