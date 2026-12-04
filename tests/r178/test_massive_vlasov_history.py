"""Unit, ODE, limit, and witness tests for the R178 massive Vlasov extension."""
from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "htt/src"), str(ROOT / "htt")]

from scripts.r68.fiveview_geometry import stf_matrix
from scripts.r177 import bianchi_geometry as bg
from scripts.r177 import coasting_history as ch
from scripts.r178 import massive_vlasov_history as mvh


class MassiveVlasovHistoryTests(unittest.TestCase):
    def test_all_type_massive_kinematics_and_shell_inverse(self):
        kin = mvh.verify_all_type_massive_kinematics()
        self.assertEqual(kin["strata_checked"], 16)
        self.assertEqual(kin["max_rest_locus_drift_norm"], 0.0)
        self.assertLess(kin["max_class_a_tau_shift_drift_diff"], 1e-14)
        self.assertLess(kin["max_cartesian_vs_sphere_dlnE_diff"], 1e-14)
        self.assertLess(kin["max_cartesian_vs_sphere_dk_diff"], 1e-14)
        self.assertLess(kin["max_massless_limit_vs_r177_diff"], 1e-14)
        self.assertLess(kin["max_fixed_mass_shell_inverse_error"], 1e-12)

    def test_energy_momentum_mass_shell_invariance_and_si_scaling(self):
        geom = bg.LieGeometry(np.array([0.0, 0.0, 0.0]), np.diag([-1.0, 2.0, 3.0]) * 1e-26)
        H = 2.2e-18
        sigma = stf_matrix(np.array([1.0, -0.5, 0.25, 0.4, -0.3])) * 1e-19
        mass = 9.1093837015e-31
        q = np.array([[1.2, -0.7, 2.1], [-0.4, 1.5, 0.8]]) * (mass * bg.C_SI)
        dq = mvh.massive_cartesian_drift(geom, H, sigma, q, mass, c=bg.C_SI)
        E = np.sqrt((mass * bg.C_SI**2) ** 2 + (bg.C_SI**2) * np.sum(q * q, axis=1))
        # On mass shell E^2 - c^2 |q|^2 = m^2 c^4 => E dE/dt = c^2 q . dq/dt
        dE_dt = (bg.C_SI**2 * np.sum(q * dq, axis=1)) / E
        k = q / np.linalg.norm(q, axis=1)[:, None]
        dlnE_sph, _, dk_sph = mvh.massive_sphere_stream(geom, H, sigma, k, E, mass, c=bg.C_SI)
        self.assertLess(float(np.max(np.abs(dE_dt / E - dlnE_sph))), 1e-14 * H)
        dk_cart = bg._project(k, dq) / np.linalg.norm(q, axis=1)[:, None]
        self.assertLess(float(np.max(np.abs(dk_cart - dk_sph))), 1e-14 * max(H, bg.C_SI * 1e-26))

    def test_stieltjes_derivatives_and_asymptotic_c0_limit(self):
        masses = np.array([0.8, 2.1])
        u_shells = np.array([0.5, 1.7])
        weights = np.array([1.3, -0.9])
        c0 = 0.42
        x0 = 2.5
        h = 1e-5

        f_p = mvh.radial_casimir_stieltjes(x0 + h, masses, u_shells, weights, massless_c0=c0, c=1.0)
        f_m = mvh.radial_casimir_stieltjes(x0 - h, masses, u_shells, weights, massless_c0=c0, c=1.0)
        f_0 = mvh.radial_casimir_stieltjes(x0, masses, u_shells, weights, massless_c0=c0, c=1.0)
        d1_num = (f_p - f_m) / (2.0 * h)
        d2_num = (f_p - 2.0 * f_0 + f_m) / (h * h)

        d1_ana = mvh.radial_casimir_derivative(x0, masses, u_shells, weights, order=1, c=1.0)
        d2_ana = mvh.radial_casimir_derivative(x0, masses, u_shells, weights, order=2, c=1.0)
        self.assertAlmostEqual(d1_num, d1_ana, places=8)
        self.assertAlmostEqual(d2_num, d2_ana, places=5)

        # Dominated convergence limit as x -> +inf equals c0
        val_big = mvh.radial_casimir_stieltjes(1e12, masses, u_shells, weights, massless_c0=c0, c=1.0)
        self.assertLess(abs(val_big - c0), 1e-5)

        # Uniform bound |L_kin(x)| <= |c0| + sum |w_k|
        xs = np.geomspace(1e-3, 1e6, 50)
        vals = mvh.radial_casimir_stieltjes(xs, masses, u_shells, weights, massless_c0=c0, c=1.0)
        self.assertTrue(np.all(np.abs(vals) <= abs(c0) + float(np.sum(np.abs(weights))) + 1e-12))

    def test_ode_vs_stieltjes_and_v4_zero_flux(self):
        ode = mvh.verify_massive_ode_vs_casimir(scale_end=3.0, mass=1.0)
        self.assertEqual(ode["n_rays_integrated"], 36)
        self.assertLess(ode["max_VIII_vs_IX_momentum_diff"], 1e-13)
        self.assertLess(ode["max_ODE_vs_Stieltjes_abs_error"], 1e-10)
        self.assertLess(ode["max_normal_flux_norm"], 1e-14)
        self.assertLess(ode["max_comoving_momentum_norm_error"], 1e-11)
        self.assertLess(ode["max_D_casimir_error"], 1e-10)
        self.assertGreater(ode["max_differential_shell_precession_radians"], 0.05)
        self.assertGreater(ode["A4_B_perp_colon_pi_span"], 1.0)
        # Exact triaxial B_perp(diag(-3,1,2)) = diag(20/21, -100/21, 80/21)
        np.testing.assert_allclose(
            ode["B_perp_diag"], [20.0 / 21.0, -100.0 / 21.0, 80.0 / 21.0], rtol=1e-12, atol=1e-12
        )
        # m -> 0+ convergence to massless constant c0
        self.assertLess(ode["mass_to_zero_limit_scan"]["m=1e-05"]["max_abs_diff_from_massless_c0"], 1e-8)

    def test_positive_three_shell_collocation_counterexamples(self):
        for s_wrong, expected_C in ((2.5, -1.0), (-2.5, -71.0)):
            res = mvh.finite_grid_collocation_counterexample(
                ch.D, s_wrong, scale_factors=(1.0, 2.0, 3.0), u_shells=(0.5, 2.0, 8.0), mass=1.0
            )
            self.assertAlmostEqual(res["C_target"], expected_C, places=12)
            self.assertAlmostEqual(res["s_necessary"], 18.0 / 7.0, places=12)
            self.assertTrue(res["all_weights_strictly_positive"])
            self.assertTrue(res["tv_bound_satisfied"])
            self.assertEqual(res["max_normal_flux_norm"], 0.0)
            self.assertLess(res["max_on_grid_abs_residual"], 1e-11)
            self.assertGreater(res["min_off_grid_abs_residual"], 0.1)

    def test_lrs_flat_massive_vlasov_sharpness_realization(self):
        lrs = mvh.lrs_flat_massive_vlasov_realization(
            d_scale=1.0, u_shells=(0.5, 1.5), weights=(1.0, 0.75), mass=1.0, t_span=(1.0, 3.0)
        )
        self.assertAlmostEqual(lrs["s_necessary"], 2.0, places=12)
        self.assertEqual(lrs["max_spatial_ricci_abs"], 0.0)
        self.assertEqual(lrs["max_B_perp_abs"], 0.0)
        self.assertTrue(lrs["all_weights_strictly_positive"])
        self.assertLess(lrs["max_gauss_constraint_residual"], 1e-11)
        self.assertLess(lrs["max_raychaudhuri_pressure_residual"], 1e-11)
        self.assertLess(lrs["max_anisotropic_stress_norm"], 1e-11)
        self.assertLess(lrs["max_codazzi_flux_residual"], 1e-14)
        self.assertGreater(lrs["max_differential_shell_precession_radians"], 0.2)

    def test_orthogonal_ricci_obstruction_vanishes_iff_lrs(self):
        self.assertAlmostEqual(
            float(np.max(np.abs(mvh.orthogonal_ricci_obstruction(np.diag([-2.0, 1.0, 1.0]))))),
            0.0,
            places=14,
        )
        B_tri = mvh.orthogonal_ricci_obstruction(ch.D)
        self.assertAlmostEqual(float(np.sum(ch.D * B_tri)), 0.0, places=12)
        self.assertGreater(float(np.linalg.norm(B_tri)), 1.0)


if __name__ == "__main__":
    unittest.main()
