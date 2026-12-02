"""Analytic controls for the three HTT receivers and regression on the pinned outputs."""
import json
from pathlib import Path
import unittest
import numpy as np
from numpy.testing import assert_allclose
from scripts.r161.producer_observation import real_quadrupole, shape_readout, rec_readout, rei_readout

class ReceiverTest(unittest.TestCase):
    def test_harmonic_reality_and_reordering(self):
        lm = np.array([(2, m) for m in [1,-1,-2,2,0]])
        c = np.diag([2.,2.,3.,3.,1.]).astype(complex)
        r = real_quadrupole(c,lm)
        assert_allclose(r,np.diag([1.,2.,2.,3.,3.]),atol=1e-12)
        q = shape_readout(r)
        k = shape_readout(.25*r)
        assert_allclose(k['kl_to_isotropic_same_power_nats'], q['kl_to_isotropic_same_power_nats'])
        assert_allclose(k['energy_variance'],q['energy_variance']/16)

    def test_rec_constant_and_nonmonotonic(self):
        d = np.array([(-7.,.25),(-6.99,.25),(-6.97,.25)],dtype=[('u','f8'),('x','f8')])
        assert_allclose(rec_readout(d)['normalized_column'],.25)
        with self.assertRaises(ValueError):
            rec_readout(d[::-1])

    def test_rei_constant_proper_rate(self):
        a = np.linspace(1/21,.2,11)
        t = np.linspace(0.,1e15,11)
        d = np.zeros(11,dtype=[('a','f8'),('time_s','f8'),('xe','f8')])
        d['a'],d['time_s'],d['xe'] = a,t,0.5*a**3
        rate = 2.99792458e10 * 6.6524587321e-25 * 1.8981984532788196e-7 * .5
        out = rei_readout(d)
        assert_allclose(out['interval_tau'], rate*t[-1])

    def test_pinned_source_regression(self):
        d=json.loads((Path(__file__).resolve().parents[2]/'docs/research_program/observational_publication_20261015/R161_FRG_FIELD_INFERENCE_20261202/PRODUCER_OBSERVATION.json').read_text())
        self.assertEqual(len(d['sha256']),9)
        control=d['bass_stochastic_temperature_quadrupole']['FLRW_GEOMETRY_CONTROL']
        bi=d['bass_stochastic_temperature_quadrupole']['BI_FINITE_SHEAR']
        assert_allclose(control['effective_dof'],5)
        assert_allclose(bi['kl_to_isotropic_same_power_nats'],.38043273)
        assert_allclose(d['rei_finite_screen']['ZERO_8192']['interval_tau'],.03218079963)
        shifts=d['rec_numerical_column_shifts']
        self.assertLess(abs(shifts['time']),abs(shifts['group_grid']))
        self.assertLess(abs(shifts['group_grid']),abs(shifts['atomic_shell']))
        assert_allclose(d['rei_screen_on_prescribed_bass_covariance']['shape_kl_shift_nats'],0,atol=2e-14)

if __name__ == '__main__':
    unittest.main()
