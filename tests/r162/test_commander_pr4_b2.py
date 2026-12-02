import unittest

import numpy as np
from scripts.r162.commander_pr4_b2 import real_quadrupole, evaluate


class TestCommanderPR4(unittest.TestCase):
    def test_packed_harmonic_norm(self):
        a = np.arange(15, dtype=complex) * (1 + 0.3j)
        a[:5] = a[:5].real
        q = real_quadrupole(a)
        self.assertAlmostEqual(q@q / 1e12, abs(a[2])**2 + 2*(abs(a[6])**2+abs(a[9])**2))
        a[2] += 1j
        with self.assertRaises(ValueError):
            real_quadrupole(a)

    def test_common_linear_leakage_cancels_in_residual_scores(self):
        rng = np.random.default_rng(311)
        e = rng.normal(size=(101,5))
        b = rng.normal(size=(101,5))
        train = np.r_[False, np.arange(100) % 2 == 0]
        ordinary = evaluate(e,b,train)
        shifted = evaluate(e,b+e@rng.normal(size=(5,5))+4,train)
        for k in ("observation_d2","heldout_mean_squared_norm_uK2"):
            self.assertAlmostEqual(ordinary["E2_linear_residual"][k], shifted["E2_linear_residual"][k])
        with self.assertRaises(ValueError):
            evaluate(0*e,b,train)
