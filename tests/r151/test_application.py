"""Independent finite-mixture, units, signed-response and route regressions."""
from __future__ import annotations

import json
import math
import unittest
from types import SimpleNamespace
import numpy as np

from scripts.r151.analyze import analyze, screen_hankel_diagnostics, FREQUENCIES_GHZ, PAIRS
from scripts.r151.bandpasses import integrate_bandpass, H_PLANCK, K_BOLTZMANN


def quadrature(nt=10, np_=20):
    mu, wm = np.polynomial.legendre.leggauss(nt)
    phi = 2*np.pi*np.arange(np_)/np_
    z = np.repeat(mu, np_)
    p = np.tile(phi, nt)
    radius = np.sqrt(1-z*z)
    n = np.column_stack((radius*np.cos(p), radius*np.sin(p), z))
    w = np.repeat(wm, np_)*(2*np.pi/np_)
    return n, w


def fixture(log_temperatures=(0.,), node_stokes=((1., 0., 0.),), *, nt=4, np_=8):
    """Build native tables from explicit PSD screen atoms, independently of moments kernels."""
    n, w = quadrature(nt, np_)
    phi = np.arctan2(n[:, 1], n[:, 0])
    az = np.column_stack((-np.sin(phi), np.cos(phi), np.zeros(len(n))))
    mer = np.cross(az, n)
    screen_atoms = []
    for i, q, u in node_stokes:
        screen_atoms.append(.5*((i+q)*np.einsum("ni,nj->nij", mer, mer)
                               +(i-q)*np.einsum("ni,nj->nij", az, az)
                               +u*(np.einsum("ni,nj->nij", mer, az)+np.einsum("ni,nj->nij", az, mer))))
    atoms = np.asarray(screen_atoms)
    logt = np.asarray(log_temperatures)
    fields = ["e_x", "e_y", "e_z", "weight"]
    fields += [carrier+"_"+label for carrier in ("B3", "B4")+tuple(f"M{k}" for k in range(7)) for _, _, label in PAIRS]
    table = np.empty(len(n), dtype=[(name, float) for name in fields])
    for k, component in enumerate("xyz"):
        table["e_"+component] = -n[:, k]
    table["weight"] = w
    for carrier in ("B3", "B4")+tuple(f"M{k}" for k in range(7)):
        factor = np.exp(int(carrier[1:])*logt) if carrier[0] == "B" else logt**int(carrier[1:])
        screen = np.einsum("j,jnab->nab", factor, atoms)
        for a, b, label in PAIRS:
            table[carrier+"_"+label] = screen[:, a, b]
    history = np.array([(0., 0.), (math.log(1601), .003)], dtype=[("eta", float), ("proper_depth", float)])
    arrays = {"normal": table.copy(), "observer": table.copy(), "history": history.copy(), "diagnostics": history.copy()}
    native = {"observer_frame": "host", "observer_beta_used": [0., 0., 0.], "log_moment_order": "6", "spectral_route": "rays", "spectral_grid": f"{nt}x{np_}"}
    job = {"T_emit_K": 4363.49348, "eta_end": math.log(1601), "T_reference_K": 4363.49348/1601, "spectral_route": "rays"}
    return arrays, native, job


def response():
    # Includes ν=0, a signed calibrated response sample and a far-Wien tail.
    return SimpleNamespace(frequency_hz=np.array([0., 30., 70., 110., 150., 190., 230., 3000.])*1e9,
                           transmission=np.array([-.003, .04, .25, -.02, .8, .6, .05, 0.]),
                           flags=np.arange(8), metadata={"source": "independent synthetic complete response"})


class ApplicationTests(unittest.TestCase):
    def test_flrw_zero_and_ray_route(self):
        summary, derived = analyze(*fixture())
        for rep in ("raw", "centered"):
            for order in (2, 4, 6):
                # Screen dyad construction creates only O(eps) gray roundoff.
                self.assertLess(np.max(abs(derived[f"monochromatic_{rep}_order{order}_K_IQU"])), 2e-14)
        self.assertFalse(summary["projection"]["performed"])
        self.assertFalse(any("alm" in key for key in derived))
        self.assertEqual(derived["moments_screen"].shape, (7, 32, 3, 3))
        json.dumps(summary, allow_nan=False)

    def test_gray_intensity_and_signed_polarization_not_renormalized(self):
        arrays, native, job = fixture(node_stokes=((.8, .12, -.07),))
        summary, derived = analyze(arrays, native, job)
        tref = job["T_reference_K"]
        x = H_PLANCK*FREQUENCIES_GHZ*1e9/(K_BOLTZMANN*tref)
        # n/G = (1-exp(-x))/x is independent of the production derivative code.
        expected = tref*(-np.expm1(-x)/x)[:, None, None]*np.array([-.2, .12, -.07])[None, None, :]
        for rep in ("raw", "centered"):
            for order in (2, 4, 6):
                actual = derived[f"monochromatic_{rep}_order{order}_K_IQU"]
                np.testing.assert_allclose(actual, np.broadcast_to(expected, actual.shape), rtol=3e-14, atol=4e-15)
        self.assertLess(summary["moment_diagnostics"]["M0_I_defect"]["mean"], -.19)

    def test_positive_matrix_measure_hankel_and_direct_planck(self):
        logs = (-.003, .008)
        stokes = np.array([[.45, .06, -.04], [.55, -.02, .09]])
        arrays, native, job = fixture(logs, stokes)
        summary, derived = analyze(arrays, native, job)
        tref = job["T_reference_K"]
        x = H_PLANCK*FREQUENCIES_GHZ*1e9/(K_BOLTZMANN*tref)
        occupations = 1/np.expm1(x[:, None]*np.exp(-np.asarray(logs))[None, :])
        direct = occupations@stokes
        direct[:, 0] -= 1/np.expm1(x)
        g = x*np.exp(-x)/(-np.expm1(-x))**2
        direct = tref*direct/g[:, None]
        error2 = np.max(abs(derived["monochromatic_raw_order2_K_IQU"]-direct[:, None, :]))
        error6 = np.max(abs(derived["monochromatic_raw_order6_K_IQU"]-direct[:, None, :]))
        centered_error6 = np.max(abs(derived["monochromatic_centered_order6_K_IQU"]-direct[:, None, :]))
        self.assertLess(error6, error2*1e-4)
        self.assertLess(centered_error6, 2e-10)
        self.assertGreater(np.max(abs(derived["centered_moments_IQU"][1, :, 1:])), 1e-4)
        self.assertGreater(summary["moment_diagnostics"]["hankel"]["raw"]["minimum"], -1e-14)
        self.assertGreater(summary["moment_diagnostics"]["hankel"]["centered_scaled"]["minimum"], -1e-11)
        for p in (3, 4):
            lo = summary["mellin_closure"]["raw"]["order2"][f"B{p}"]["relative_joint_rms"]
            hi = summary["mellin_closure"]["centered"]["order6"][f"B{p}"]["relative_joint_rms"]
            self.assertLess(hi, lo*1e-5)

    def test_negative_even_moment_is_preserved(self):
        arrays, native, job = fixture()
        for table in (arrays["normal"], arrays["observer"]):
            for _, _, suffix in PAIRS:
                table["M2_"+suffix] = -1e-7*table["M0_"+suffix]
        summary, derived = analyze(arrays, native, job)
        self.assertEqual(summary["moment_diagnostics"]["central_even_intensity_negative_counts"]["2"], 32)
        self.assertLess(summary["moment_diagnostics"]["hankel"]["centered"]["minimum"], -1e-8)
        self.assertTrue(np.all(derived["centered_moments_IQU"][2, :, 0] < 0))

    def test_screen_hankel_detects_polarized_defect_with_positive_scalar_trace(self):
        n = np.array([[0., 0., 1.]])
        m = np.zeros((7, 1, 3, 3))
        m[0, 0] = np.diag([.5, .5, 0.])
        # Positive trace M2 but a negative screen eigenvalue: scalar-only
        # moment checks miss this definite vector-polynomial obstruction.
        m[2, 0] = np.diag([-.1, .2, 0.])
        m[4, 0] = np.diag([.1, .1, 0.])
        m[6, 0] = np.diag([.1, .1, 0.])
        self.assertGreater(np.trace(m[2, 0]), 0)
        self.assertLess(screen_hankel_diagnostics(m, n)[0, 0], -.09)

    def test_harmonic_route_signed_all_m_and_constant_field(self):
        arrays, native, job = fixture(node_stokes=((.9, 0., 0.),), nt=10, np_=20)
        native["spectral_route"] = job["spectral_route"] = "harmonic"
        summary, derived = analyze(arrays, native, job)
        alm = derived["monochromatic_centered_order6_alm_K_TEB"]
        self.assertEqual(alm.shape, (8, 81, 3))
        self.assertLess(np.max(abs(alm[:, 1:, 0])), 3e-14)
        self.assertLess(np.max(abs(alm[:, :, 1:])), 3e-14)
        for ell in range(9):
            for mode in range(1, ell+1):
                np.testing.assert_array_equal(alm[:, ell*(ell+1)-mode], (-1)**mode*alm[:, ell*(ell+1)+mode].conj())
        self.assertTrue(summary["projection"]["performed"])

    def test_explicit_reference_and_metadata_contracts(self):
        arrays, native, job = fixture()
        bad = dict(job, T_reference_K=2.725)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            analyze(arrays, native, bad)
        missing = dict(job)
        del missing["T_reference_K"]
        with self.assertRaisesRegex(ValueError, "explicitly"):
            analyze(arrays, native, missing)
        with self.assertRaisesRegex(ValueError, "routes"):
            analyze(arrays, native, dict(job, spectral_route="harmonic"))

    def test_signed_complete_bandpass_and_zero_frequency_limit(self):
        _, derived = analyze(*fixture(node_stokes=((.8, .12, -.07),)))
        tref = 4363.49348/1601
        bp = response()
        metadata, result = integrate_bandpass(derived["moments_IQU"], bp, tref)
        nu, transmission = bp.frequency_hz, bp.transmission
        x = H_PLANCK*nu[1:]/(K_BOLTZMANN*tref)
        integrand = np.zeros(len(nu))
        calibration = np.zeros(len(nu))
        integrand[1:] = transmission[1:]*(nu[1:]/1e11)**3/np.expm1(x)
        calibration[1:] = transmission[1:]*(nu[1:]/1e11)**3*x*np.exp(-x)/(-np.expm1(-x))**2
        ratio = tref*np.trapezoid(integrand, nu)/np.trapezoid(calibration, nu)
        expected = ratio*np.array([-.2, .12, -.07])
        np.testing.assert_allclose(result["centered_order6_K_IQU"], np.broadcast_to(expected, (32, 3)), rtol=4e-14, atol=3e-15)
        self.assertEqual(metadata["response_rows"], 8)
        self.assertEqual(metadata["negative_response_rows"], 2)
        self.assertEqual(metadata["zero_frequency_rows"], 1)
        self.assertEqual(metadata["flag_values"], list(range(8)))
        self.assertLess(metadata["negative_response_calibration_fraction"], 0)
        json.dumps(metadata, allow_nan=False)

    def test_bandpass_chunk_invariance_and_full_application(self):
        arrays, native, job = fixture((-.004, .006), ((.45, .05, -.02), (.55, -.03, .07)))
        _, plain = analyze(arrays, native, job)
        bp = response()
        _, a = integrate_bandpass(plain["moments_IQU"], bp, job["T_reference_K"], chunk_size=1)
        _, b = integrate_bandpass(plain["moments_IQU"], bp, job["T_reference_K"], chunk_size=64)
        for key in a:
            np.testing.assert_allclose(a[key], b[key], rtol=2e-14, atol=1e-16)
        summary, combined = analyze(arrays, native, job, {key: bp for key in (100, 143, 217, 353)})
        np.testing.assert_array_equal(combined["hfi143_centered_order6_K_IQU"], b["centered_order6_K_IQU"])
        self.assertEqual(set(summary["hfi_responses"]), {"100", "143", "217", "353"})
        with self.assertRaisesRegex(ValueError, "exact common"):
            analyze(arrays, native, job, {143: bp})


if __name__ == "__main__":
    unittest.main(verbosity=2)
