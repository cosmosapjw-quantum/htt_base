"""Independent kernel and geometry checks, requiring no CAMB or catalogue."""

import unittest
import numpy as np
from scipy.special import spherical_jn
from scripts.r165.linear_pv_component import covariance_from_spectrum,pair_geometry,radial_kernels


class LinearPVKernelTests(unittest.TestCase):
    def test_angular_fourier_tensor_against_quadrature(self):
        mu,weight=np.polynomial.legendre.leggauss(64)
        phi=2*np.pi*np.arange(128)/128
        khat=np.stack(np.broadcast_arrays(np.sqrt(1-mu[:,None]**2)*np.cos(phi),
                                          np.sqrt(1-mu[:,None]**2)*np.sin(phi),mu[:,None]),axis=-1)
        n1=np.array([2.**-.5,0.,2.**-.5]);n2=np.array([.3,.4,np.sqrt(.75)])
        product=(khat@n1)*(khat@n2)
        for argument in (0.,1e-6,.5,3.,10.):
            numeric=np.sum(weight[:,None]*product*np.cos(argument*mu[:,None]))/(2*len(phi))
            analytic=(spherical_jn(0,argument)+spherical_jn(2,argument))*(n1@n2)/3-spherical_jn(2,argument)*n1[2]*n2[2]
            self.assertAlmostEqual(numeric,analytic,places=13)

    def test_zero_separation_and_analytic_gaussian_spectrum(self):
        k=np.linspace(1e-6,10.,10001);power=np.exp(-k*k)
        zero,two=radial_kernels(k,power,np.array([0.]))
        self.assertAlmostEqual(float(zero[0]),np.sqrt(np.pi)/2-1e-6,places=11)
        self.assertEqual(float(two[0]),0.)
        directions=np.tile([0.,0.,1.],(2,1));positions=3*directions
        q=np.array([40.,50.])
        cov,checks=covariance_from_spectrum(positions,directions,q,k,power)
        expected=np.outer(q,q)*zero[0]/(6*np.pi**2)
        np.testing.assert_allclose(cov,expected,rtol=2e-14,atol=1e-12)
        self.assertTrue(checks['psd_within_numerical_tolerance'])

    def test_rotation_scaling_and_positive_semidefinite(self):
        rng=np.random.default_rng(543)
        directions=rng.normal(size=(12,3));directions/=np.linalg.norm(directions,axis=1)[:,None]
        positions=directions*rng.uniform(5,50,size=(12,1));q=rng.uniform(40,60,size=12)
        k=np.linspace(1e-5,1.,2049);power=np.exp(-20*k*k)
        cov,checks=covariance_from_spectrum(positions,directions,q,k,power)
        self.assertTrue(checks['psd_within_numerical_tolerance'])
        rotation=np.linalg.qr(rng.normal(size=(3,3)))[0]
        rotated,_=covariance_from_spectrum(positions@rotation,directions@rotation,q,k,power)
        scaled,_=covariance_from_spectrum(positions,directions,2*q,k,3*power)
        np.testing.assert_allclose(rotated,cov,rtol=1e-12,atol=1e-10)
        np.testing.assert_allclose(scaled,12*cov,rtol=1e-12,atol=1e-10)

    def test_invalid_geometry_rejected(self):
        with self.assertRaises(ValueError):
            pair_geometry(np.ones((3,3)),np.ones((3,3)))


if __name__=='__main__':unittest.main(verbosity=2)
