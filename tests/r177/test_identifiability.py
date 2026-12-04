import math
import unittest
import numpy as np
from scripts.r177.bianchi_geometry import tracefree
from scripts.r177.bianchi_geometry import class_a_timejet_interval
from scripts.r177.radiation_views import joint_warm
from scripts.r177.radiation_views import kasner_transport, kasner_occupancy
from scipy.integrate import quad
from scripts.r177.sheet_identifiability import kinetic_sheet_overlap, generator_jet_trace, zero_flux_dec_pressure_interval, comparison_examples


class IdentifiabilityTests(unittest.TestCase):
    def test_finite_transport_has_endpoint_jump(self):
        regular=kasner_transport(2.,3.,1.)
        integral=quad(lambda t:kasner_occupancy(t,1.)['dF_dt_per_second'],2.,3.,epsabs=1e-13)[0]
        self.assertAlmostEqual(regular['G_F_finite'],-.0618868728732677,places=14)
        self.assertAlmostEqual(integral,regular['G_F_finite'],places=13)
        singular=kasner_transport(1.,2.,1.)
        rate_integral=quad(lambda t:kasner_occupancy(t,1.)['dF_dt_per_second'],1.,2.,epsabs=1e-13)[0]
        self.assertAlmostEqual(singular['G_F_finite'],.2975856160806847,places=14)
        self.assertAlmostEqual(rate_integral,singular['regular_rate_integral'],places=13)
        self.assertAlmostEqual(singular['zero_level_jump'],1-1/math.sqrt(3),places=14)
        self.assertNotAlmostEqual(singular['G_F_finite'],rate_integral,places=3)

    def test_wide_interval_with_thin_positive_psd_margin(self):
        N=np.diag([-1.,0.,1.]);P=np.diag([.45,2e-14,.55-2e-14])
        Y=tracefree(P)-2*tracefree(N@N)
        lo,hi=class_a_timejet_interval(N,Y,1.,np.zeros(3),c=1.,G=1/(8*math.pi))
        np.testing.assert_allclose([lo,hi],[-.55+2e-14,.45],rtol=0,atol=2e-12)
        self.assertLess(lo,-.4);self.assertGreater(hi,.4)

    def test_complex_signed_input_is_rejected(self):
        with self.assertRaises(ValueError):
            joint_warm(np.array([[1+2j],[-1+3j]]),[.5,.5])

    def test_sharp_threshold_and_distinct_meaning(self):
        e=comparison_examples()
        self.assertFalse(e['low_energy']['all_jet_sets']['common_jet_exists'])
        self.assertIsNone(e['low_energy']['zero_flux_DEC_mean_pressure_interval_minus'])
        self.assertIsNotNone(e['DEC_but_not_kinetic']['zero_flux_DEC_mean_pressure_interval_minus'])
        self.assertGreater(e['DEC_but_not_kinetic']['fixed_jet_Q_minus'],1)
        for name in ['touching','overlap_interior']:
            w=e[name]['all_jet_sets']['common_jet_witness']
            self.assertLess(w['jet_equality_residual'],1e-12)
            self.assertGreaterEqual(w['minimum_schur_eigenvalue'],-1e-12)
        self.assertAlmostEqual(e['low_energy']['all_jet_sets']['Q_difference_body'],240/11)
        self.assertAlmostEqual(e['touching']['all_jet_sets']['Q_difference_body'],1.)
        # Even when some Y works for both sheets, this particular Y may not.
        self.assertGreater(e['overlap_interior']['fixed_jet_Q_minus'],1.)

    def test_random_overlap_construction_and_separation_certificate(self):
        rng=np.random.default_rng(177031)
        for _ in range(80):
            A=rng.normal(size=(3,3));N=tracefree((A+A.T)/2);t=.2+rng.random()
            delta=2*t*N;need=np.maximum(np.linalg.eigvalsh(delta),0).sum()
            # Prescribe |f|=0.3, so d=0.91 energy.
            f=np.array([.3,0,0]);energy=need/.91*1.2;j=energy*f
            out=kinetic_sheet_overlap(N,t,energy,j,c=1,G=1/(8*math.pi))
            w=out['common_jet_witness'];self.assertIsNotNone(w)
            self.assertLess(w['jet_equality_residual'],1e-11)
            Pp=np.array(w['P_plus']);Pm=np.array(w['P_minus'])
            np.testing.assert_allclose(Pp-Pm,delta,rtol=2e-12,atol=2e-12)
            energy=need/.91*.8
            out=kinetic_sheet_overlap(N,t,energy,energy*f,c=1,G=1/(8*math.pi))
            self.assertFalse(out['common_jet_exists'])

    def test_full_generator_jet_and_singular_case(self):
        N=np.diag([-3.,1.,2.]);s=np.array([[1.,.4,0],[.4,0,.1],[0,.1,-1.]])*.01;H=.2;t=-2.5
        dN=-H*N+tracefree(s@N+N@s)+2*t*s
        out=generator_jet_trace(N,H,s,dN)
        self.assertAlmostEqual(out['tau'],t,places=12)
        self.assertLess(out['unmodelled_residual_norm'],1e-14)
        with self.assertRaises(ValueError):generator_jet_trace(N,H,0*s,0*N)

    def test_empty_base_body_not_identification(self):
        x=kinetic_sheet_overlap(np.diag([-1.,0,1.]),1.,1.,[2.,0,0],c=1,G=1/(8*math.pi))
        self.assertEqual(x['classification'],'EMPTY_BASE_BODY')
        self.assertFalse(x['base_moment_body_nonempty'])
        self.assertIsNone(x['common_jet_witness'])
        for energy,scale,t in [(1e-200,1.,0.),(1.,1e100,1.)]:
            x=kinetic_sheet_overlap(scale*np.diag([-1.,0,1.]),t,energy,[2*energy,0,0],c=1,G=1/(8*math.pi))
            self.assertEqual(x['classification'],'EMPTY_BASE_BODY')
        for energy in (1e-200,1e200):
            x=kinetic_sheet_overlap(np.diag([-1.,0,1.]),0.,energy,[.3*energy,0,0],c=1,G=1/(8*math.pi))
            self.assertTrue(x['base_moment_body_nonempty'])
            self.assertAlmostEqual(x['schur_trace_budget']/energy,.91)
        for b in (np.nextafter(1.,0.),1.):
            x=kinetic_sheet_overlap(np.diag([-1.,0,1.]),5e-15,1.,[b,0,0],c=1,G=1/(8*math.pi))
            self.assertFalse(x['common_jet_exists'])
            self.assertIsNone(x['common_jet_witness'])


if __name__=='__main__':unittest.main()
