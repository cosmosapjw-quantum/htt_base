"""All-type R177 geometry and radiative time-jet checks (pytest or unittest)."""
import math
import unittest
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose

from scripts.r177 import bianchi_geometry as bg
from scripts.r68.fiveview_geometry import stf_matrix
from scripts.r69.fiveview_response import kinetic_flux_stress_gauge

REF = {"c": 1., "G": 1/(8*math.pi)}  # Explicit c=8*pi*G=1 reference system.
ZERO = np.zeros(3)
ZERO3 = np.zeros((3,3))
I = np.eye(3)
D = np.diag([-3.,1.,2.])


def rotation(rng):
    q, _ = np.linalg.qr(rng.normal(size=(3,3)))
    q[:,0] *= np.linalg.det(q)
    return q


def directions(rng,n=48):
    k = rng.normal(size=(n,3))
    return k/np.linalg.norm(k,axis=1)[:,None]


class Geometry(unittest.TestCase):
    def test_numerical_contracts_and_tiny_dimensional_inputs(self):
        asymmetric = np.array([[0,1,0],[0,0,0],[0,0,0.]])
        for a,N in [([1,0],I),(ZERO,np.ones((2,2))),(ZERO,asymmetric),
                    (ZERO,asymmetric*1e-50),([np.inf,0,0],I),([0,0,1e-35],1e-40*I),
                    (ZERO,I*1j),(ZERO,np.full((3,3),np.nan))]:
            with self.subTest(a=a,N=N),self.assertRaises(ValueError):
                bg.LieGeometry(a,N)
        g = bg.representatives()["I"]
        for sigma in [I,1e-80*I,asymmetric,np.zeros(5)]:
            with self.subTest(sigma=sigma),self.assertRaises(ValueError):
                g.codazzi(sigma)
        with self.assertRaises(ValueError):
            bg.scalar_stream(g,1,ZERO3,[0,0,2],c=1.)
        with self.assertRaises(ValueError):
            bg.constraint_sources(g,np.nan,ZERO3,**REF)
        with self.assertRaises(ValueError):
            bg.construct_dust(g,1,1,ZERO,c=0,G=1)
        with self.assertRaises(ValueError):
            bg.observer_boost([1,0,0])
        with self.assertRaises(ValueError):
            bg.timejet_radiation(g,ZERO3,0,ZERO,**REF)

    def test_independent_koszul_analytic_and_orientation(self):
        rng = np.random.default_rng(177001)
        rank = [0,2,3,3,2,3,2,3,2,0,3,3,3,3,2,3]
        cases = bg.representatives(2.)
        self.assertEqual(len(cases),16)
        assert_allclose(cases["IX-round"].ricci(),8*I,atol=0)
        assert_allclose(cases["V"].ricci(),-8*I,atol=0)
        for (name,g),expect in zip(cases.items(),rank):
            with self.subTest(name=name):
                s = stf_matrix(rng.normal(size=5))
                O = rotation(rng)
                geom = bg.LieGeometry(O@g.a,O@g.N@O.T)
                sigma = O@s@O.T
                C,gamma = geom.structure_constants(),geom.connection()
                # Metric compatibility, zero torsion, cyclic Jacobi.
                assert_allclose(gamma+gamma.swapaxes(1,2),0,atol=5e-15)
                assert_allclose(gamma-gamma.swapaxes(0,1),C,atol=5e-15)
                jac = np.einsum("jkm,iml->ijkl",C,C)
                assert_allclose(jac+jac.transpose(2,0,1,3)+jac.transpose(1,2,0,3),0,atol=6e-14)
                assert_allclose(geom.ricci_koszul(),geom.ricci(),atol=4e-14)
                assert_allclose(geom.ricci(),O@g.ricci()@O.T,atol=4e-14)
                assert_allclose(np.trace(geom.ricci()),geom.scalar_curvature(),atol=4e-14)
                direct = np.einsum("jmj,mi->i",gamma,sigma)-np.einsum("jim,jm->i",gamma,sigma)
                assert_allclose(geom.codazzi(sigma),direct,atol=2e-14)
                space = geom.codazzi_space()
                self.assertEqual(space.rank,expect)
                assert_allclose(space.image_projector,O@g.codazzi_space().image_projector@O.T,atol=1e-13)
                assert_allclose(space.matrix@space.kernel_basis,0,atol=5e-14)

    def test_exceptional_image_and_roundoff_cutoff(self):
        g = bg.representatives()["VI-1/9"]
        space = g.codazzi_space()
        normal = np.array([0.,1,1])/math.sqrt(2)
        assert_allclose(space.image_projector,I-np.outer(normal,normal),atol=4e-15)
        self.assertFalse(bg.construct_dust(g,10.,5.,normal,**REF).feasible)
        split = bg.LieGeometry([1,0,0],np.diag([0,3.,-3.+1e-5]))
        self.assertEqual(split.codazzi_space().rank,3)
        for s in [1e-40,1.,1e30]:
            ge = bg.LieGeometry(ZERO,s*np.diag([1,1,3.]))
            self.assertEqual(ge.codazzi_space().rank,2)
            assert_allclose(ge.codazzi_space().image_projector,np.diag([1,1,0.]),atol=4e-15)

    def test_arbitrary_admissible_class_ab_and_frobenius_minimum(self):
        rng = np.random.default_rng(177002)
        for i in range(60):
            a = rng.uniform(.2,2) if i%2 else 0.
            d = rng.normal(size=3)
            if a:
                d[0] = 0.
            O = rotation(rng)
            g = bg.LieGeometry(O@np.array([a,0,0.]),O@np.diag(d)@O.T)
            sigma = stf_matrix(rng.normal(scale=.3,size=5))
            H,Lambda = rng.uniform(2,6), rng.uniform(-1,1)
            const = {"c":2.3,"G":.07}
            rho,j = bg.constraint_sources(g,H,sigma,Lambda=Lambda,**const)
            # For large negative curvature choose a denser expanding slice.
            if rho <= math.hypot(*j):
                H += 8
                rho,j = bg.constraint_sources(g,H,sigma,Lambda=Lambda,**const)
            sol = bg.construct_dust(g,H,rho,j,Lambda=Lambda,**const)
            self.assertTrue(sol.feasible,sol)
            assert_allclose(np.sum(sol.sigma**2),np.sum(sigma**2),atol=9e-13)
            s = g.codazzi_space()
            m = s.pseudoinverse @ g.codazzi(sigma)
            assert_allclose(s.kernel_basis.T@m,0,atol=6e-14)
            self.assertAlmostEqual(np.sum(stf_matrix(m)**2),sol.minimum_shear_squared,places=12)
            rr,jj = bg.constraint_sources(g,H,sol.sigma,Lambda=Lambda,**const)
            assert_allclose(rr,rho,rtol=1e-12)
            assert_allclose(jj,j,atol=1e-12)
            dust = bg.perfect_fluid(sol.rest_energy,0,sol.beta)
            assert_allclose(dust.energy,rho,rtol=1e-12)
            assert_allclose(dust.j,j,atol=1e-12)

    def test_dust_boundaries_and_type_i_counterflow(self):
        g = bg.representatives()["I"]
        sol = bg.construct_dust(g,1.,3.,ZERO,**REF)
        self.assertTrue(sol.feasible)
        assert_allclose(sol.sigma,ZERO3,atol=0)
        self.assertFalse(bg.construct_dust(g,.9,3.,ZERO,**REF).feasible)
        self.assertFalse(bg.construct_dust(g,3.,2.,[.01,0,0],**REF).feasible)
        self.assertFalse(bg.construct_dust(g,0.,0.,ZERO,**REF).feasible)
        v = bg.representatives()["V"]
        self.assertFalse(bg.construct_dust(v,9.,1.,[1,0,0],**REF).feasible)
        b = np.array([.3,-.15,.2])
        fluid = bg.perfect_fluid(1.,0.,b)
        pair = fluid+bg.perfect_fluid(1.,0.,-b)
        assert_allclose(pair.j,0.,atol=0)
        self.assertGreater(np.linalg.norm(pair.pi),.1)
        self.assertTrue(bg.construct_dust(g,3.,pair.energy,pair.j,**REF).feasible)
        arbitrary = np.array([-.1,.12,.2])
        obs = bg.observed_stress(pair,arbitrary)
        self.assertGreater(np.linalg.norm(obs.j),.1)
        assert_allclose(pair.j,0.,atol=0)
        assert_allclose(bg.observed_stress(fluid,b).tensor(),np.diag([1,0,0,0]),atol=5e-16)
        L = bg.observer_boost(arbitrary)
        eta = np.diag([-1.,1,1,1])
        u = np.r_[1.,b]/math.sqrt(1-b@b)
        n = np.array([1.,0,0,0])
        assert_allclose(L.T@eta@L,eta,atol=1e-15)
        assert_allclose((L@u)@eta@(L@n),u@eta@n,atol=5e-16)
        assert_allclose(bg.observed_stress(obs,-arbitrary).tensor(),pair.tensor(),atol=1e-15)
        vacuum = bg.perfect_fluid(2.,-2.,b)
        assert_allclose(vacuum.tensor(),np.diag([2,-2,-2,-2]),atol=0)


class StreamAndTimeJet(unittest.TestCase):
    def test_inverse_characteristics_and_direct_koszul_drift(self):
        rng = np.random.default_rng(177003)
        k = directions(rng)
        for name in ["III=VI-1","VII0-degenerate","IX","V","I"]:
            g = bg.representatives(1e-12)[name]
            O = rotation(rng)
            g = bg.LieGeometry(O@g.a,O@g.N@O.T)
            sigma = stf_matrix(rng.normal(scale=1e-4,size=5))
            H,c = -2e-4,bg.C_SI
            dr,V = bg.scalar_stream(g,H,sigma,k,c=c)
            force = np.einsum("ijm,ni,nj->nm",g.connection(),k,k)
            s = np.einsum("ni,ij,nj->n",k,sigma,k)
            assert_allclose(V,-k@sigma+s[:,None]*k-c*force,atol=2e-18)
            assert_allclose(np.sum(k*V,axis=1),0,atol=2e-18)
            fit = bg.invert_scalar_stream(k,dr,V,c=c)
            assert_allclose(fit.H,H,atol=1e-18)
            assert_allclose(fit.sigma,sigma,atol=1e-18)
            assert_allclose(fit.a,g.a,atol=2e-26)
            assert_allclose(fit.N0,bg.tracefree(g.N),atol=2e-26)
            if np.any(g.a):
                assert_allclose(bg.jacobi_trace(fit.a,fit.N0,atol=2e-26),np.trace(g.N)/3,atol=2e-26)
        with self.assertRaises(ValueError):
            bg.invert_scalar_stream(k[:3],dr[:3],V[:3],c=c)
        bad = V.copy()
        bad[0] += k[0]
        with self.assertRaises(ValueError):
            bg.invert_scalar_stream(k,dr,bad,c=c)
        with self.assertRaises(ValueError):
            bg.jacobi_trace([1.,1,0],D)

    def test_viii_ix_identical_stream_unequal_curvature_and_r69_selection(self):
        plus,minus = [bg.LieGeometry(ZERO,D+t*I) for t in (2.5,-2.5)]
        self.assertEqual(list(np.sign(np.linalg.eigvalsh(plus.N))),[-1.,1.,1.])
        self.assertTrue(np.all(np.linalg.eigvalsh(minus.N)<0))
        k = directions(np.random.default_rng(177004))
        a,A = bg.scalar_stream(plus,1,ZERO3,k,c=1)
        b,B = bg.scalar_stream(minus,1,ZERO3,k,c=1)
        assert_allclose(a,b,atol=0)
        assert_allclose(A,B,atol=0)
        assert_allclose(plus.ricci()-minus.ricci(),5*D,atol=0)
        self.assertEqual(plus.scalar_curvature(),minus.scalar_curvature())
        # Check the transverse connection change and absence in the ray contraction.
        dg = plus.connection()-minus.connection()
        assert_allclose(dg,2.5*bg.EPSILON,atol=0)
        assert_allclose(np.einsum("ijm,ni,nj->nm",dg,k,k),0,atol=5e-16)
        with patch.object(bg,"kinetic_flux_stress_gauge",wraps=kinetic_flux_stress_gauge) as original:
            w = bg.timejet_witness(**REF)
            self.assertEqual(original.call_count,2)
        self.assertEqual(w["energy"],11/16)
        assert_allclose(np.diag(w["minus_P"]),np.array([731,-229,-469])/48)
        self.assertEqual(w["plus_gauge"],0)
        self.assertAlmostEqual(w["minus_gauge"],480/11,places=12)
        self.assertTrue(w["plus_admissible"])
        self.assertFalse(w["minus_admissible"])
        assert_allclose(w["pre_Gauss_interval"],[229/96,371/144],atol=2e-15)
        self.assertEqual(w["signed_Gauss_roots"],[-2.5,2.5])
        Y = bg.shear_jet(1,ZERO3,-bg.tracefree(plus.ricci()),c=1)
        assert_allclose(Y,w["Y"],atol=0)
        self.assertEqual(bg.class_a_trace_candidates(D,-15),())
        self.assertEqual(bg.class_a_trace_candidates(D,-14),(0.,))

    def test_dimensionful_scaling_and_rotated_timejet(self):
        ell = 2.3e18
        w = bg.timejet_witness(length=ell)
        self.assertAlmostEqual(w["kappa_energy_length_squared"],11/16,places=13)
        assert_allclose(np.array(w["signed_Gauss_roots"])*ell,[-2.5,2.5])
        assert_allclose(np.array(w["pre_Gauss_interval"])*ell,[229/96,371/144],rtol=1e-13)
        assert_allclose(np.diag(w["minus_P"])*w["kappa"]*ell**2,np.array([731,-229,-469])/48)
        self.assertAlmostEqual(w["minus_gauge"],480/11,places=11)
        w = bg.timejet_witness(**REF)
        O = rotation(np.random.default_rng(177005))
        lo,hi = bg.class_a_timejet_interval(O@D@O.T,O@w["Y"]@O.T,w["energy"],ZERO,**REF)
        assert_allclose([lo,hi],[229/96,371/144],rtol=2e-13)

    def test_psd_interval_empty_unbounded_singleton_common_kernel(self):
        self.assertEqual(bg.class_a_timejet_interval(ZERO3,ZERO3,1,ZERO,**REF),(-math.inf,math.inf))
        self.assertIsNone(bg.class_a_timejet_interval(ZERO3,ZERO3,1,[.8,0,0],**REF))
        N0 = np.diag([-1.,0.,1.])
        f = np.array([1.,0,0])
        base = np.outer(f,f)-I/3
        Y = base-2*bg.tracefree(N0@N0)
        assert_allclose(bg.class_a_timejet_interval(N0,Y,1.,f,**REF),[0,0],atol=2e-15)
        self.assertIsNone(bg.class_a_timejet_interval(N0,Y,1.,[4,0,0],**REF))
        P = np.diag([.4,0.,.6])
        Y = P-I/3-2*bg.tracefree(N0@N0)
        assert_allclose(bg.class_a_timejet_interval(N0,Y,1,ZERO,**REF),[-.6,.4],atol=3e-15)

    def test_random_affine_radiation_cones(self):
        rng = np.random.default_rng(177006)
        for _ in range(40):
            f = rng.uniform(-.15,.15,size=3)
            X = rng.normal(size=(3,3))
            positive = X@X.T+I/10
            P = np.outer(f,f)+(1-f@f)*positive/np.trace(positive)
            N0 = stf_matrix(rng.normal(size=5))
            center = rng.uniform(-3.,3.)
            Y = P-I/3-2*bg.tracefree(N0@N0)-center*N0
            lo,hi = bg.class_a_timejet_interval(N0,Y,1,f,**REF)
            self.assertLess(lo,center)
            self.assertGreater(hi,center)
            # Independent generalized-eigenvalue oracle with a known interior point.
            W = np.linalg.inv(np.linalg.cholesky(P-np.outer(f,f)))
            ev = np.linalg.eigvalsh(W@N0@W.T)
            assert_allclose([lo,hi],center-1/ev[[-1,0]],atol=3e-13)
            for t in [lo,hi]:
                ev = np.linalg.eigvalsh(P-np.outer(f,f)+(t-center)*N0)
                self.assertLess(abs(ev[0]),2e-12)
            h = 1e-4*(hi-lo)
            for t in [lo-h,hi+h]:
                gg = bg.LieGeometry(ZERO,N0+t*I)
                _,q = bg.timejet_radiation(gg,Y,1,f,**REF)
                self.assertGreater(q["Q_kinetic_moment_body"],1)


if __name__ == "__main__":
    unittest.main()
