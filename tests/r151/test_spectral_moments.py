"""Independent finite witnesses for the R151 production spectral kernel."""
import math
import unittest

import mpmath as mp
import numpy as np

try:
    from htt.obsstat import spectral_moments as sm
except ModuleNotFoundError:
    import spectral_moments as sm


def moments_of_nodes(nodes, stokes, degree=6):
    nodes, stokes = np.asarray(nodes), np.asarray(stokes)
    return np.stack([np.einsum("nr,nra->ra", nodes ** k, stokes)
                     for k in range(degree + 1)])


def exact_residual(nodes, stokes, x):
    x = np.atleast_1d(x)
    values = 1 / np.expm1(x[:, None, None] * np.exp(-nodes)[None])
    out = np.einsum("fnr,nra->fra", values, stokes)
    out[:, :, 0] -= 1 / np.expm1(x)[:, None]
    return out


class PlanckDerivativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mp.mp.dps = 65

    def test_high_precision_euler_derivatives_and_branch(self):
        x = np.array([1e-8, 1e-4, 0.1, 0.34999999, 0.35,
                      0.35000001, 0.7, 1.0, 2.0, 6.0, 20.0, 80.0])
        actual = sm.planck_derivatives(x, 7)
        expected = np.array([
            [float(mp.diff(lambda v: 1 / mp.expm1(mp.mpf(str(z)) * mp.exp(-v)), 0, k))
             for z in x] for k in range(8)
        ])
        # Wide accumulators achieve ~1e-15 here; this tolerance also covers
        # platforms whose longdouble is the same format as float64.
        scaled = np.abs(actual - expected) / np.maximum(1, np.abs(expected))
        self.assertLess(float(scaled.max()), 3e-11)

    def test_scalar_multidimensional_and_wien_tail(self):
        self.assertEqual(sm.planck_derivatives(1.5, 2).shape, (3,))
        value = sm.planck_derivatives(np.ones((2, 3)), 3)
        self.assertEqual(value.shape, (4, 2, 3))
        np.testing.assert_array_equal(sm.planck_derivatives([1000, 1e308]), np.zeros((8, 2)))
        self.assertTrue(np.isfinite(sm.planck_derivatives([700, 745, 790])).all())
        self.assertGreater(sm.planck_derivatives(745)[7], 0)

    def test_derivative_invalid_inputs_and_overflow(self):
        for bad in (0, -1, np.nan, np.inf, [1, np.nan], 1 + 1j):
            with self.subTest(x=bad), self.assertRaises(ValueError):
                sm.planck_derivatives(bad)
        for order in (-1, 8, 2.0, True, np.nan):
            with self.subTest(order=order), self.assertRaises(ValueError):
                sm.planck_derivatives(1, order)
        with self.assertRaises(ValueError):
            sm.planck_derivatives(1e-320)

    def test_stable_shift_very_small_and_both_signs(self):
        x, a = np.meshgrid([1e-6, 0.3, 1, 6, 25, 80],
                          [-0.1, -1e-6, -1e-12, 0, 1e-12, 1e-6, 0.1])
        actual = sm.planck_shift_difference(x, a)
        expected = np.array([
            float(1 / mp.expm1(mp.mpf(str(z)) * mp.exp(-mp.mpf(str(v))))
                  - 1 / mp.expm1(mp.mpf(str(z))))
            for z, v in zip(x.flat, a.flat)
        ]).reshape(x.shape)
        nonzero = expected != 0
        self.assertLess(float(np.max(np.abs(actual[nonzero] / expected[nonzero] - 1))), 2e-14)
        np.testing.assert_array_equal(actual[~nonzero], 0)
        self.assertEqual(sm.planck_shift_difference(1, 1e-12).shape, ())

    def test_shift_domain_failures(self):
        for x, a in ((0, 0), (np.inf, 0), (1, np.nan), (1, -1000), (1, 1000)):
            with self.subTest(x=x, a=a), self.assertRaises(ValueError):
                sm.planck_shift_difference(x, a)


class MomentTranslationTests(unittest.TestCase):
    def setUp(self):
        self.nodes = np.array([[-0.02, -0.01], [0.005, 0.02], [0.04, 0.07]])
        self.stokes = np.array([[[0.3, 0.1, 0.01], [0.4, -0.1, 0.02]],
                                [[0.5, -0.03, 0.02], [0.5, 0.03, -0.05]],
                                [[0.2, 0.01, -0.02], [0.15, -0.01, 0.03]]])
        self.moments = moments_of_nodes(self.nodes, self.stokes)

    def test_translation_against_direct_nodes(self):
        shift = np.array([0.12, -0.09])
        actual = sm.shift_moments(self.moments, shift)
        expected = moments_of_nodes(self.nodes + shift[None], self.stokes)
        np.testing.assert_allclose(actual, expected, rtol=2e-13, atol=2e-18)
        composed = sm.shift_moments(sm.shift_moments(self.moments, shift), -shift)
        np.testing.assert_allclose(composed, self.moments, rtol=3e-10, atol=2e-18)
        identity = sm.shift_moments(self.moments, 0)
        np.testing.assert_array_equal(identity, self.moments)
        self.assertFalse(np.shares_memory(identity, self.moments))

    def test_center_keeps_polarized_first_moment(self):
        a, cm = sm.center_moments(self.moments)
        direct = moments_of_nodes(self.nodes - a[None], self.stokes)
        np.testing.assert_allclose(cm, direct, rtol=3e-13, atol=3e-18)
        self.assertLess(float(np.max(np.abs(cm[1, :, 0]))), 3e-18)
        self.assertGreater(float(np.max(np.abs(cm[1, :, 1:]))), 1e-4)
        result = sm.spectral_residual(self.moments, [0.8, 2], order=1)
        xa = np.array([0.8, 2])[:, None] * np.exp(-a)[None]
        manual = sm.planck_derivatives(xa, 1)
        expected_qu = (manual[0, :, :, None] * cm[0, None, :, 1:]
                       + manual[1, :, :, None] * cm[1, None, :, 1:])
        np.testing.assert_allclose(result[:, :, 1:], expected_qu, rtol=1e-14, atol=0)

    def test_reference_translation_preserves_central_carrier(self):
        offset = 0.14
        old_a, old_c = sm.center_moments(self.moments)
        changed = sm.shift_moments(self.moments, -offset)
        new_a, new_c = sm.center_moments(changed)
        np.testing.assert_allclose(new_a, old_a - offset, rtol=0, atol=3e-17)
        np.testing.assert_allclose(new_c, old_c, rtol=3e-8, atol=8e-18)
        x = np.array([0.8, 2, 6])
        orders = (2, 4, 6)
        old = sm.spectral_residual_orders(self.moments, x, orders)
        new = sm.spectral_residual_orders(changed, x * np.exp(-offset), orders)
        # Spectra are reference-invariant, while their chosen fiducial
        # backgrounds differ.  Restore the SAME original background here.
        correction = sm.planck_shift_difference(x, offset)
        for k in orders:
            new[k][:, :, 0] += correction[:, None]
            np.testing.assert_allclose(new[k], old[k], rtol=2e-12, atol=2e-16)

    def test_bad_moment_shapes_centers_and_overflow(self):
        for m in ([], np.zeros((3, 2)), np.zeros((7, 2, 2)), np.zeros((0, 2, 3)),
                  np.zeros((7, 0, 3)), np.full((7, 2, 3), np.nan)):
            with self.subTest(shape=np.asarray(m).shape), self.assertRaises(ValueError):
                sm.shift_moments(m, 0)
        for center in ("mean", [0, 0, 0], [[0, 0]], np.nan):
            with self.subTest(center=center), self.assertRaises(ValueError):
                sm.center_moments(self.moments, center)
        with self.assertRaises(ValueError):
            sm.center_moments(np.zeros((7, 2, 3)))
        with self.assertRaises(ValueError):
            sm.center_moments(self.moments[:1])
        with self.assertRaises(ValueError):
            sm.shift_moments(self.moments, 1e308)


class SpectralReconstructionTests(unittest.TestCase):
    def test_pure_blackbody_tiny_shift_and_gray_factor(self):
        nodes = np.array([[1e-12, -1e-6, 0.0]])
        stokes = np.array([[[1, 0.1, -0.03], [1.02, -0.1, 0.04], [0.9, 0, 0]]])
        moments = moments_of_nodes(nodes, stokes)
        x = np.array([0.8, 2, 6])
        output = sm.spectral_residual_orders(moments, x)
        for order, result in output.items():
            with self.subTest(order=order):
                expected_i = (sm.planck_shift_difference(x[:, None], nodes)
                              + sm.planck_derivatives(x[:, None] * np.exp(-nodes), 0)[0]
                              * (stokes[0, :, 0] - 1)[None])
                np.testing.assert_allclose(result[:, :, 0], expected_i, rtol=2e-14, atol=1e-28)
                expected_qu = (sm.planck_derivatives(x[:, None] * np.exp(-nodes), 0)[0, :, :, None]
                               * stokes[0, None, :, 1:])
                np.testing.assert_allclose(result[:, :, 1:], expected_qu, rtol=2e-14, atol=1e-28)
        self.assertGreater(abs(output[2][0, 2, 0]), 0.01)
        self.assertTrue(np.all(output[2][:, 0, 0] > 0))

    def test_exact_positive_mixture_order_convergence(self):
        nodes = np.array([[-0.018], [-0.004], [0.006], [0.021], [0.055]])
        weights = np.array([0.05, 0.4, 0.4, 0.13, 0.02])
        stokes = np.column_stack([weights, weights * np.array([0.2, -0.3, 0.1, 0.1, -0.2]),
                                 weights * np.array([-0.1, 0.2, 0.3, -0.2, 0.1])])[:, None, :]
        moments = moments_of_nodes(nodes, stokes)
        x = np.array([0.53, 1.23, 1.76, 2.52, 3.82, 6.21, 9.6, 15.1])
        output = sm.spectral_residual_orders(moments, x)
        exact = exact_residual(nodes, stokes, x)
        errors = [float(np.max(np.abs(output[k] - exact))) for k in (2, 4, 6)]
        self.assertLess(errors[1], errors[0] / 100)
        self.assertLess(errors[2], errors[1] / 100)
        self.assertLess(errors[2], 1e-12)

    def test_raw_order_two_matches_original_formula(self):
        moments = np.zeros((7, 2, 3))
        moments[0] = [[1.03, 0.02, -0.04], [0.97, -0.01, 0.03]]
        moments[1] = [[0.001, 0.0003, -0.0002], [-0.002, 0.0002, 0.0001]]
        moments[2] = [[1e-5, -1e-6, 4e-7], [1.5e-5, 2e-7, -3e-6]]
        x = np.array([0.8, 1.5, 3, 6.2])
        q = np.exp(-x)
        den = -np.expm1(-x)
        n = q / den
        g = x * q / den ** 2
        d2 = g * (x * (1 + q) / den - 1)
        expected = (n[:, None, None] * moments[0][None]
                    + g[:, None, None] * moments[1][None]
                    + 0.5 * d2[:, None, None] * moments[2][None])
        expected[:, :, 0] -= n[:, None]
        actual = sm.spectral_residual(moments, x, 2, center=0)
        np.testing.assert_allclose(actual, expected, rtol=3e-14, atol=1e-16)

    def test_shared_prefix_identical_to_separate_and_not_aliased(self):
        rng = np.random.default_rng(151)
        moments = rng.normal(size=(7, 4, 3)) * 1e-5
        moments[0, :, 0] = 1.0
        x = np.array([0.8, 2, 6])
        together = sm.spectral_residual_orders(moments, x, orders=(6, 2, 4))
        self.assertEqual(list(together), [6, 2, 4])
        for order in together:
            separate = sm.spectral_residual(moments, x, order)
            np.testing.assert_array_equal(together[order], separate)
        old = together[4].copy()
        together[2][:] = -999
        np.testing.assert_array_equal(together[4], old)
        self.assertEqual(sm.spectral_residual(moments, 1).shape, (1, 4, 3))

    def test_invalid_orders_frequencies_and_output_overflow(self):
        moments = np.zeros((7, 2, 3))
        moments[0, :, 0] = 1
        for orders in ((), (2, 2), (7,), (-1,), (2.0,), (True,), 2, None):
            with self.subTest(orders=orders), self.assertRaises(ValueError):
                sm.spectral_residual_orders(moments, 1, orders=orders)
        for x in ([], [[1, 2]], [0, 1], [1, np.inf]):
            with self.subTest(x=x), self.assertRaises(ValueError):
                sm.spectral_residual(moments, x)
        with self.assertRaises(ValueError):
            sm.spectral_residual(moments[:3], 1, order=4)
        huge = moments.copy()
        huge[6] = 1e308
        with self.assertRaises(ValueError):
            sm.spectral_residual(huge, 1e-100, center=0)


class ConditionalBoundTests(unittest.TestCase):
    def test_support_free_bound_contains_actual_positive_mixture(self):
        nodes = np.array([[-0.4, -0.03], [0.02, 0.01], [0.3, 0.04]])
        stokes = np.array([[[0.2, 0.04, -0.02], [0.3, 0.01, 0.02]],
                           [[0.6, -0.04, 0.01], [0.6, -0.02, 0.01]],
                           [[0.2, 0.01, 0.03], [0.1, 0.03, -0.01]]])
        moments = moments_of_nodes(nodes, stokes)
        b3 = np.sum(np.exp(3 * nodes) * stokes[:, :, 0], axis=0)
        x = np.array([0.5, 1.8, 3.7, 6.2, 15])
        bound = sm.support_free_second_order_bound(moments, b3, x)
        difference = abs(sm.spectral_residual(moments, x, order=2) - exact_residual(nodes, stokes, x))
        self.assertEqual(bound.shape, (5, 2))
        self.assertTrue(np.all(difference <= bound[:, :, None]))

    def test_bound_premises_reject_instead_of_clipping(self):
        moments = np.zeros((7, 2, 3))
        moments[0, :, 0] = 1
        np.testing.assert_array_equal(sm.support_free_second_order_bound(moments, 1, 1), np.zeros((1, 2)))
        moments[6, 0, 0] = -1e-30
        with self.assertRaisesRegex(ValueError, "negative centered"):
            sm.support_free_second_order_bound(moments, 1, 1)
        moments[6, 0, 0] = 1e-30
        for b3 in (0, -1, [1, 2, 3], np.inf):
            with self.subTest(b3=b3), self.assertRaises(ValueError):
                sm.support_free_second_order_bound(moments, b3, 1)
        with self.assertRaises(ValueError):
            sm.support_free_second_order_bound(moments[:6], 1, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
