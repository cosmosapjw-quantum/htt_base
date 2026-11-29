"""Independent endpoint, interpolation, and optical-depth checks."""
import math

import numpy as np
import unittest

from scripts.r150 import lateionization as li


ANCHORS = {
    "z_emit": 1600.,
    "h_emit_s": 9.513811410961976e-14,
    "n_h0_m3": .18971712352134673,
    "n_h_emit_m3": 778539276.2839901,
    "omega_radiation_emit": .31861247857809205,
    "omega_matter_emit": .6813875210608791,
    "omega_lambda_emit": 3.610288143119805e-10,
}
X4 = 1.083394352319165
E4 = math.log(1601 / 5)


def source(x4=X4):
    # Include a sign-bit-carrying zero and irregular inherited knots.
    return np.array([[-0., .99], [.3, .8], [1., .2], [4.3, .0004], [E4, x4]], dtype=np.float64)


class TestLateIonization(unittest.TestCase):
    def test_prior_rows_bits_endpoints_monotonicity_and_no_alias(self):
        for tail in tuple(li.TAILS):
            with self.subTest(tail=tail):
                src = source()
                before = src.copy()
                out, meta = li.extend_to_present(src, tail, n_tail=257)
                np.testing.assert_array_equal(out[:len(src)].view(np.uint64), before.view(np.uint64))
                np.testing.assert_array_equal(src.view(np.uint64), before.view(np.uint64))
                assert not np.shares_memory(out, src)
                assert len(out) == len(src) + 257
                assert np.all(np.diff(out[:, 0]) > 0)
                assert out[-1, 0] == math.log1p(1600)
                assert out[-1, 1] == (X4 if tail == "hold" else li.electron_ceiling())
                assert np.all(np.diff(out[len(src)-1:, 1]) >= 0)
                assert np.all(out[len(src):, 1] >= X4)
                assert np.all(out[len(src):, 1] <= li.electron_ceiling())
                assert meta["source_rows_bitwise_preserved"]
                assert meta["tail"]["width"] == (None if tail == "hold" else .3)
                assert meta["tail_owner"] == "htt_base_conditional_lowz_electron_completion"

    def test_nearby_stored_join_ulp_is_preserved_and_becomes_formula_anchor(self):
        src = source()
        src[-1, 0] = np.nextafter(src[-1, 0], np.inf)
        out, meta = li.extend_to_present(src, "he30", n_tail=10)
        np.testing.assert_array_equal(out[:len(src)].view(np.uint64), src.view(np.uint64))
        assert meta["eta_join"] == src[-1, 0]
        assert li.tail_electron_fraction(meta["z_join_realized"], X4, "he30",
                                        z_join=meta["z_join_realized"]) == X4

    def test_normalized_tanh_against_independent_logistic_formula_and_bound(self):
        for tail in ('he25', 'he30', 'he35'):
            with self.subTest(tail=tail):
                spec = li.TAILS[tail]
                z = np.linspace(0., 4., 513)
                # Logistic form is algebraically independent of the implementation's tanh.
                s = lambda t: 1 / (1 + np.exp(2 * (t - spec.z_mid) / spec.width))
                expected = X4 + (li.electron_ceiling() - X4) * (s(z) - s(4.)) / (s(0.) - s(4.))
                got = li.tail_electron_fraction(z, X4, tail)
                np.testing.assert_allclose(got, expected, rtol=0, atol=5e-16)
                assert got[0] == li.electron_ceiling()
                assert got[-1] == X4
                eta = np.log(1601 / (1 + z))
                slopes = np.abs(np.diff(got) / np.diff(eta))
                assert slopes.max() < li.tail_lipschitz_eta(X4, tail)

    def test_already_complete_electrons_remain_constant(self):
        x = li.electron_ceiling()
        for tail in li.TAILS:
            got = li.tail_electron_fraction(np.linspace(0., 4., 20), x, tail)
            np.testing.assert_array_equal(got, np.full(20, x))
            assert li.tail_lipschitz_eta(x, tail) == 0

    def test_invalid_sources_refuse_without_modifying_input(self):
        for bad in ['float32', 'nan', 'negative_x', 'overcount', 'duplicate_eta', 'nonzero_start', 'wrong_end', 'one_row', 'three_columns']:
            with self.subTest(bad=bad):
                s = source()
                if bad == "float32":
                    s = s.astype(np.float32)
                elif bad == "nan":
                    s[1, 1] = np.nan
                elif bad == "negative_x":
                    s[1, 1] = -1e-30
                elif bad == "overcount":
                    s[1, 1] = np.nextafter(li.electron_ceiling(), np.inf)
                elif bad == "duplicate_eta":
                    s[1, 0] = s[0, 0]
                elif bad == "nonzero_start":
                    s[0, 0] = .01
                elif bad == "wrong_end":
                    s[-1, 0] += .01
                elif bad == "one_row":
                    s = s[:1]
                elif bad == "three_columns":
                    s = np.column_stack((s, s[:, 1]))
                before = s.tobytes()
                with self.assertRaises(ValueError):
                    li.extend_to_present(s, "he30")
                assert s.tobytes() == before

    def test_invalid_extension_arguments(self):
        for kwargs in [{'n_tail': 1}, {'n_tail': True}, {'n_tail': 4.5}, {'z_emit': 4.0}, {'z_join': -1.0}, {'helium_mass_fraction': 1.0}, {'source_owner': ''}]:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    li.extend_to_present(source(), "he30", **kwargs)
                with self.assertRaises(ValueError):
                    li.extend_to_present(source(), "unknown")

    def test_tail_has_no_extrapolation(self):
        for z in [-1e-15, 4.00001, np.nan, np.inf]:
            with self.subTest(z=z):
                with self.assertRaises(ValueError):
                    li.tail_electron_fraction(z, X4, "he30")

    def test_reference_depth_matches_analytic_cosmology(self):
        for matter in [False, True]:
            with self.subTest(matter=matter):
                # Pure matter: H(z)=H_emit[(1+z)/(1+z_emit)]^(3/2).
                # Pure Lambda: H(z)=H_emit. Both integrals are elementary.
                a = dict(ANCHORS, omega_radiation_emit=0.,
                         omega_matter_emit=1. if matter else 0.,
                         omega_lambda_emit=0. if matter else 1.)
                got = li.reference_tail_depth(a, X4, "hold")
                pref = li.C_SIGMA_T_M3_S * a["n_h0_m3"] * X4 / a["h_emit_s"]
                integral = (1601**1.5 * 2/3 * (5**1.5 - 1)) if matter else ((5**3 - 1)/3)
                assert math.isclose(got["tau"], pref * integral, rel_tol=2e-13, abs_tol=1e-20)

    def test_adaptive_reference_reproduces_prior_gauss_witness_and_bracket(self):
        target = {"hold": .02115740502206009, "he25": .02196334003462599,
                  "he30": .022194135879004154, "he35": .022430672979742074}
        for tail, old_gauss in target.items():
            got = li.reference_tail_depth(ANCHORS, X4, tail)
            assert math.isclose(got["tau"], old_gauss, rel_tol=2e-13)
            assert got["monotone_lower_depth"] - 1e-16 <= got["tau"] <= got["monotone_upper_depth"] + 1e-16
            assert got["quad_abs_error_estimate"] < 1e-12

    def test_eta_table_integral_refines_to_analytic_z_integral_inside_bound(self):
        errors = []
        for n in (32, 64, 128):
            out, meta = li.extend_to_present(source(), "he30", n_tail=n)
            analytic = li.reference_tail_depth(ANCHORS, X4, "he30", z_join=meta["z_join_realized"])
            actual = li.reference_table_depth(out, ANCHORS, eta_min=meta["eta_join"])
            error = abs(actual["tau"] - analytic["tau"])
            bound = meta["linear_interpolation_sup_bound_exact_real"] * analytic["unit_electron_depth"]
            assert error < bound
            errors.append(error)
        assert 3.8 < errors[0] / errors[1] < 4.2
        assert 3.8 < errors[1] / errors[2] < 4.2

    def test_constant_tail_table_integral_is_independent_of_sampling(self):
        a = li.reference_tail_depth(ANCHORS, X4, "hold")
        for n in (2, 31):
            out, meta = li.extend_to_present(source(), "hold", n_tail=n)
            b = li.reference_table_depth(out, ANCHORS, eta_min=E4)
            assert math.isclose(b["tau"], a["tau"], rel_tol=3e-14)
            assert meta["linear_interpolation_sup_bound_exact_real"] == 0

    def test_invalid_reference_anchors(self):
        for change in [{'h_emit_s': 0.0}, {'n_h0_m3': -1.0}, {'n_h_emit_m3': 100.0}, {'omega_matter_emit': -1.0}, {'omega_lambda_emit': 1.0}, {'z_emit': 1599.0}]:
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    li.reference_tail_depth(dict(ANCHORS, **change), X4, "he30")

    def test_no_reference_table_extrapolation(self):
        out, _ = li.extend_to_present(source(), "he30")
        for kw in ({"eta_min": -1.}, {"eta_max": out[-1, 0] + .1},
                   {"eta_min": 3., "eta_max": 2.}, {"eta_min": float("nan")}):
            with self.assertRaises(ValueError):
                li.reference_table_depth(out, ANCHORS, **kw)


if __name__ == "__main__":
    unittest.main()
