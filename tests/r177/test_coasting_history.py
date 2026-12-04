"""Independent rational targets and scope for the named full-history witness."""
import math
import unittest
import numpy as np
from numpy.testing import assert_allclose
from scripts.r177 import bianchi_geometry as bg
from scripts.r177 import coasting_history as ch

REF = {'c': 1., 'G': 1/(8*math.pi)}


class CoastingHistory(unittest.TestCase):
    def test_massless_trace_condition_rotates_and_scales(self):
        q,_ = np.linalg.qr(np.random.default_rng(177006).normal(size=(3,3)))
        for scale in (1e-100, 1., 1e100):
            actual = ch.massless_history_trace(scale*q@ch.D@q.T)/scale
            self.assertAlmostEqual(actual, 18/7, places=12)
        near_max = 5e307*(np.ones((3,3))-np.eye(3))
        self.assertEqual(ch.massless_history_trace(near_max), -1e308)
        for invalid in (np.zeros((3,3)), np.eye(3), 1j*ch.D):
            with self.assertRaises(ValueError):
                ch.massless_history_trace(invalid)

    def test_exact_einstein_projections_over_history(self):
        expected = {'VIII': [-113/16, -209/16, -73/16],
                    'IX': [127/16, -289/16, -233/16]}
        for ell in (1., 2.7):
            for A in (1., 2., 20.):
                for branch in expected:
                    state = ch.coasting_background(ell*A/3, branch, ell0=ell, **REF)
                    scale = ell**2*A**2
                    self.assertAlmostEqual(state.source.energy*scale, 395/16)
                    assert_allclose(np.diag(state.source.pressure)*scale, expected[branch], atol=1e-12)
                    e,j = bg.constraint_sources(state.geometry, state.H, np.zeros((3,3)), **REF)
                    self.assertAlmostEqual(e, state.source.energy)
                    assert_allclose(j, 0, atol=1e-14)
                    self.assertAlmostEqual(np.trace(state.source.pressure), -state.source.energy)
                    # Conservation with p=-energy/3 and energy proportional A^-2.
                    self.assertAlmostEqual(-2*state.H*e+state.H*(3*e+np.trace(state.source.pressure)), 0)

    def test_identical_reduced_generator_and_distinct_curvature(self):
        rays = np.random.default_rng(177005).normal(size=(21,3))
        rays /= np.linalg.norm(rays, axis=1)[:,None]
        for A in (1., 2., 20.):
            plus = ch.coasting_background(A/3, 'VIII', **REF)
            minus = ch.coasting_background(A/3, 'IX', **REF)
            streams = [bg.scalar_stream(s.geometry, s.H, np.zeros((3,3)), rays, c=1.)
                       for s in (plus, minus)]
            for x,y in zip(*streams):
                assert_allclose(x,y, atol=1e-13)
            self.assertAlmostEqual(plus.geometry.scalar_curvature(), minus.geometry.scalar_curvature())
            self.assertGreater(abs(np.sum(plus.geometry.ricci()**2)-np.sum(minus.geometry.ricci()**2)), 1e-6)
        control = ch.characteristic_control()
        self.assertLess(control['max_branch_trajectory_difference'], 2e-10)
        self.assertLess(control['max_D_quadratic_invariant_error'], 2e-10)

    def test_DEC_remainder_and_massless_anisotropic_obstruction(self):
        for branch, contraction in [('VIII', -1.), ('IX', -71.)]:
            for A in (1., 1.5, 20.):
                state = ch.coasting_background(A/3, branch, **REF)
                for stress in (state.source, state.remainder):
                    self.assertGreater(stress.energy-np.max(np.abs(np.linalg.eigvalsh(stress.pressure))), 0)
                self.assertLess(np.trace(state.source.pressure), 0)
                self.assertAlmostEqual(A**4*state.radiation.energy, 1.)
                self.assertAlmostEqual(A**2*np.sum(ch.D*state.source.pi), contraction)

    def test_domain_and_explicit_units(self):
        for t,branch,kw in [(.1,'VIII',REF),(1.,'I',REF),(float('nan'),'IX',REF),
                            (1+0j,'IX',REF),(1.,'IX',{'c':0.,'G':1.})]:
            with self.assertRaises(ValueError):
                ch.coasting_background(t,branch,**kw)
        state = ch.coasting_background(1., 'VIII', ell0=6., c=2., G=2/math.pi)
        self.assertAlmostEqual(state.scale, 1.)
        self.assertAlmostEqual(state.kappa, 1.)
        self.assertAlmostEqual(state.source.energy*36, 395/16)


if __name__ == '__main__':
    unittest.main()
