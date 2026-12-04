"""R177 controls for signed skies, source-qualified gauges, calibration and evolution."""
from pathlib import Path
import sys
import numpy as np
import unittest
from scipy.constants import c, Stefan_Boltzmann
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"htt"), str(ROOT/"htt"/"src")]
from scripts.r177 import radiation_views as rv
from scripts.r177.run_five_views import kasner_case
from obsstat.lorentz_sky_pullback import aberrate_sky_direction, doppler_factor_unboosted


class TestViews(unittest.TestCase):
    def test_signed_octupole_joint_and_zero(self):
        n, w = rv.sphere_grid(32, 64, Rotation.from_rotvec([.3, -.6, .05]).as_matrix())
        Y = rv.signed_design(n)
        np.testing.assert_allclose((Y.T*(w*4*np.pi))@Y, np.eye(12), atol=2e-13)
        a = np.arange(1., 8.)
        x = Y[:, 5:]@a
        event = rv.joint_warm(np.column_stack((x, x, -x, np.zeros(len(x)))), w)
        np.testing.assert_allclose(event["single"], [.5, .5, .5, 0], atol=1e-13)
        self.assertEqual(event["all"], 0)
        self.assertAlmostEqual(event["any"], 1)
        np.testing.assert_allclose(event["pair_flip"][0], [0, 0, 1, .5], atol=1e-13)
        np.testing.assert_allclose(event["zero_level_mass_on_grid"][-1], 1)
        with self.assertRaises(ValueError):
            rv.joint_warm(np.array([[np.nan]]), [1])


    def test_blackbody_stress_sign_units_and_positivity(self):
        n, w = rv.sphere_grid(20, 48)
        iso = rv.blackbody_stress(np.zeros(len(n)), n, w)
        rho = 4*Stefan_Boltzmann/c*rv.T0_K**4
        np.testing.assert_allclose(iso/rho, np.diag([1, 1/3, 1/3, 1/3]), atol=1e-15)
        T = rv.blackbody_stress(2e5*n[:, 2], n, w)
        gauge = rv.observer_gauge(T)
        assert gauge["f_future_propagation"][2] < 0
        assert gauge["physically_admissible_first_second_moments"]
        assert 0 < gauge["Q_kinetic_moment_body"] < 1
        with self.assertRaisesRegex(ValueError, "Nonpositive"):
            rv.blackbody_stress(np.full(len(n), -3e6), n, w)
        with self.assertRaisesRegex(ValueError, "Quadrature"):
            rv.blackbody_stress(np.zeros(len(n)), n, (n[:, 2]>0)*w*2)


    def test_lorentz_congruence_and_rest_frame_matches_R69(self):
        n, w = rv.sphere_grid(20, 48)
        x = 2e5*n[:, 1]+1e5*(n[:, 2]**2-1/3)
        T = rv.blackbody_stress(x, n, w)
        b = np.array([.3, -.2, .1])
        L = rv.lorentz_matrix(b)
        Tp = L@T@L.T
        np.testing.assert_allclose(L.T@rv.ETA@L, rv.ETA, atol=1e-14)
        # Independent transformed sky integral uses aberration, T'=DT, and dOmega'=D^-2 dOmega.
        m = aberrate_sky_direction(n, b)
        D = doppler_factor_unboosted(n, b)
        k = np.column_stack((np.ones(len(m)), -m))
        direct = (k.T*(w/D**2*(D*(rv.T0_K+1e-6*x))**4))@k*(4*Stefan_Boltzmann/c)
        np.testing.assert_allclose(direct, Tp, rtol=2e-13, atol=1e-28)
        initial = rv.landau_frame(T)
        boosted = rv.landau_frame(Tp)
        u = initial["four_velocity_over_c"]
        self.assertGreaterEqual(u[0], 1)
        self.assertAlmostEqual(u@rv.ETA@u, -1.)
        np.testing.assert_allclose(boosted["pressure_ratios"], initial["pressure_ratios"], atol=2e-14)
        np.testing.assert_allclose(boosted["four_velocity_over_c"], L@u, atol=2e-14)
        np.testing.assert_allclose(initial["Q_Landau"], boosted["Q_Landau"], rtol=0, atol=1e-14)
        to_rest = rv.lorentz_matrix(u[1:]/u[0])
        rest = rv.observer_gauge(to_rest@T@to_rest.T)
        np.testing.assert_allclose(rest["f_future_propagation"], 0, atol=2e-14)
        np.testing.assert_allclose(rest["Q_kinetic_moment_body"], initial["Q_Landau"], rtol=0, atol=2e-14)
        assert rv.observer_gauge(Tp)["Q_kinetic_moment_body"] > initial["Q_Landau"]


    def test_collimated_null_beams_have_no_landau_frame_and_positive_mixture_does(self):
        for d in (np.array([1., 0, 0]), np.array([0, 1, 1])/np.sqrt(2), np.array([1, 2, 3])/np.sqrt(14)):
            v = np.r_[1., d]
            beam = np.outer(v, v)
            assert rv.landau_frame(beam)["Q_Landau"] is None
            np.testing.assert_allclose(rv.observer_gauge(beam)["Q_kinetic_moment_body"], 1)
            positive = beam+1e-4*np.diag([1., 1/3, 1/3, 1/3])
            assert rv.landau_frame(positive)["status"] == "TIMELIKE_ENERGY_FRAME"
        with self.assertRaises(ValueError):
            rv.landau_frame(np.diag([1., -.1, .1, 1.]))


    def test_pure_flux_radial_Q_differs_from_schur_level_score(self):
        stress = np.diag([1., 1/3, 1/3, 1/3])
        stress[0, 1] = stress[1, 0] = .5
        g = rv.observer_gauge(stress)
        np.testing.assert_allclose(g["Q_kinetic_moment_body"], np.sqrt(3)/2)
        np.testing.assert_allclose(g["Q_Schur_unit_level_test"], .75)
        assert g["physically_admissible_first_second_moments"]


    def test_observer_area_versus_transport_of_event_and_measure(self):
        n, w = rv.sphere_grid(128, 256)
        b = .3
        s = rv.observer_occupancy(n, w, n[:, 2]*1e3, [0., 0., b])
        assert s["transported_event_pushforward_measure"] == s["original"]
        np.testing.assert_allclose(s["original"], .5, rtol=0, atol=1e-13)
        # Source hemisphere z>0 maps to z'>beta in the new canonical area measure.
        np.testing.assert_allclose(s["transported_event_canonical_primed_area"], (1-b)/2, rtol=0, atol=1e-5)
        assert abs(s["fixed_threshold_canonical_primed_area"]-(1-b)/2) > .03
        assert s["max_direction_roundtrip_error"] < 3e-15
        iso = rv.observer_occupancy(n, w, np.zeros(len(w)), [0, 0, b])
        assert iso["transported_event_pushforward_measure"] == 0


    def test_matched_ffp_joins_by_ids_and_rejects_duplicates_or_missing_partners(self):
        obs = rv.OBSERVATION_ID
        ni = [obs, "FFP10-SMICA-CMBNOISE-00002", "FFP10-SMICA-CMBNOISE-00001"]
        ci = ["FFP10-SMICA-CMB-00001", obs, "FFP10-SMICA-CMB-00002"]
        nr = [[99], [20], [10]]
        cr = [[1], [99], [2]]
        _, suf, noisy, clean = rv.match_ffp_rows(nr, ni, cr, ci)
        np.testing.assert_array_equal(suf, [1, 2])
        np.testing.assert_array_equal(noisy, clean*10)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            rv.match_ffp_rows(nr, ni, cr, [ci[0], obs, ci[0]])
        with self.assertRaisesRegex(ValueError, "mismatch"):
            rv.match_ffp_rows(nr, ni, cr, [ci[0], obs, "FFP10-SMICA-CMB-00003"])


    def test_training_only_metric_and_row_specific_quotient(self):
        rng = np.random.default_rng(1029)
        train = rng.normal(size=(50, 12))
        metric = rv.TrainingMetric.fit(train)
        H = rv.boost_tangent()
        J = np.einsum("itk,t->ik", H, rng.normal(size=21))
        for obs in (np.zeros(12), np.full(12, 100.)):
            s = metric.score(obs, J)
            z = np.linalg.solve(np.linalg.cholesky(np.cov(train.T)), obs-train.mean(axis=0))
            np.testing.assert_allclose(s["score_sqr"], z@z)
            np.testing.assert_allclose(s["score_sqr"], s["Q_stat_norm"]**2)
            assert s["template_rank"] == 3 and s["quotient_score_sqr"] <= s["score_sqr"]
            zero = metric.score(obs, np.zeros((12, 3)))
            assert zero["template_rank"] == 0 and zero["score_sqr"] == zero["quotient_score_sqr"]
        assert metric.score(train[0], J)["quotient_score_sqr"] != metric.score(train[0], np.roll(J, 1, axis=0))["quotient_score_sqr"]
        with self.assertRaisesRegex(ValueError, "support"):
            rv.TrainingMetric.fit(np.ones((50, 12)))


    def test_strict_tail_ties_and_undefined_scores(self):
        r = rv.rank_tail(1, [0, 1, 1, 3])
        assert r["Pi_strict"] == .25 and r["tie_count"] == 2
        assert r["upper_rank_inclusive"] == .8
        r = rv.rank_tail(1, [0, np.nan, 3])
        assert r["Pi_strict"] is None and r["n_undefined"] == 1


    def test_proper_time_G_and_singular_emission_surface(self):
        for t, expected in ((2., .2975856160806847), (3., .235698743207417)):
            row = kasner_case(t)
            np.testing.assert_allclose(row["F"], expected, rtol=0, atol=2e-15)
            np.testing.assert_allclose(row["dF_dt_central_per_second"], row["dF_dt_per_second"], rtol=0, atol=1e-11)
            np.testing.assert_allclose(row["R69_temperature_midpoint_F"], expected, rtol=0, atol=5.1e-6)
            scaled = rv.kasner_occupancy(3*t, 3.)
            np.testing.assert_allclose(scaled["F"], expected)
            np.testing.assert_allclose(scaled["dF_dt_per_second"], row["dF_dt_per_second"]/3)
        assert rv.kasner_occupancy(1., 1.)["dF_dt_per_second"] is None
        assert rv.kasner_occupancy(1., 1.)["F"] == 0
        with self.assertRaises(ValueError):
            rv.kasner_occupancy(.5, 1.)
