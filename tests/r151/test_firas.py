"""FIRAS source/units/reference and explicitly conditional nuisance checks."""
import math
from pathlib import Path
import unittest
import numpy as np

from scripts.r151.firas import (load_firas, diagnose_monopole, FIRAS_SHA256, C_LIGHT,
                   H_PLANCK, K_BOLTZMANN, RELEASE_TEMPERATURE_K)
from scripts.r151.analyze import analyze
from test_application import fixture
from scripts.r151.stage import DOC


class FirasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = DOC / "OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt"
        if not path.exists():
            raise FileNotFoundError("required identity-locked official FIRAS fixture missing")
        cls.metadata, cls.table = load_firas(path)

    def test_actual_release_identity_and_si_units(self):
        self.assertEqual(self.metadata["sha256"], FIRAS_SHA256)
        self.assertEqual(self.metadata["bytes"], 2388)
        self.assertEqual(len(self.table["frequency_Hz"]), 43)
        self.assertAlmostEqual(self.table["frequency_Hz"][0], 2.27*100*C_LIGHT)
        self.assertEqual(self.table["residual_kJy_sr"][0], 5)
        self.assertEqual(self.table["galactic_template_kJy_sr"][2], -1)
        self.assertEqual(self.metadata["MJy_sr_to_SI"], 1e-20)
        self.assertEqual(self.metadata["kJy_sr_to_SI"], 1e-23)
        # Independent retained residual is not silently reconstructed from
        # the separately rounded monopole column using modern SI constants.
        self.assertGreater(self.metadata["column2_current_SI_identity_max_abs_kJy_sr"], 7.)

    def test_reference_offset_is_exactly_separate(self):
        _, d = analyze(*fixture())
        tref = 4363.49348/1601
        summary, curves = diagnose_monopole(d["moments_IQU"], d["angular_weights"], tref, self.table)
        nu = self.table["frequency_Hz"]
        factor = 2*H_PLANCK*nu**3/(C_LIGHT**2*1e-23)
        direct = factor*(1/np.expm1(H_PLANCK*nu/(K_BOLTZMANN*tref))
                         -1/np.expm1(H_PLANCK*nu/(K_BOLTZMANN*RELEASE_TEMPERATURE_K)))
        np.testing.assert_allclose(curves["declared_reference_temperature_offset_kJy_sr"], direct, rtol=2e-11, atol=4e-10)
        self.assertLess(np.max(abs(curves["model_native_reference_residual_kJy_sr"])), 1e-8)
        self.assertGreater(np.max(abs(curves["declared_reference_temperature_offset_kJy_sr"])), 100)
        self.assertFalse(summary["nuisance_fit"]["performed"])

    def test_conditional_nuisance_coefficients_recovered_without_likelihood(self):
        _, d = analyze(*fixture())
        tref = 4363.49348/1601
        _, base = diagnose_monopole(d["moments_IQU"], d["angular_weights"], tref, self.table, fit_nuisance=True)
        injected = np.array([2e-5, -3e-6, .07])
        table = {key: value.copy() for key, value in self.table.items()}
        table["residual_kJy_sr"] = base["model_released_reference_residual_kJy_sr"]+base["nuisance_design_kJy_sr"]@injected
        summary, curves = diagnose_monopole(d["moments_IQU"], d["angular_weights"], tref, table, fit_nuisance=True)
        np.testing.assert_allclose(curves["nuisance_coefficients"], injected, rtol=2e-12, atol=1e-15)
        self.assertLess(np.max(abs(curves["released_minus_model_minus_nuisance_kJy_sr"])), 1e-10)
        self.assertNotIn("chi_square", summary)
        self.assertNotIn("p_value", summary)


if __name__ == "__main__":
    unittest.main(verbosity=2)
