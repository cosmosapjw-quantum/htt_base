"""Independent formula tests for the R150 observer bridge."""
import json
from pathlib import Path

import numpy as np
import unittest

from htt.obsstat.spectral_observables import (
    logmoment_remainder_bound, logmoment_spectrum, lorentz_direction,
    matrix_bolometric_temperature, moment_temperatures, native_bolometric_sky,
    planck_kernels, screen_stokes, thermodynamic_calibration,
)


def as_matrix(stokes):
    i, q, u = stokes
    return np.array([[i+q,u],[u,i-q]])


class SpectralObserverTests(unittest.TestCase):
    def test_exact_root_against_independent_symmetric_eigensolver(self):
        rng = np.random.default_rng(150)
        for _ in range(80):
            i = np.exp(rng.uniform(-7,7))
            p = rng.uniform(0,1)*i
            angle = rng.uniform(-np.pi,np.pi)
            row = np.array([i,p*np.cos(angle),p*np.sin(angle)])
            eig, vectors = np.linalg.eigh(as_matrix(row))
            reference = (vectors*eig**0.25)@vectors.T-np.eye(2)
            got = as_matrix(matrix_bolometric_temperature(row))
            np.testing.assert_allclose(got,reference,atol=8e-14,rtol=3e-13)
    
    
    def test_root_unpolarized_fully_polarized_and_tiny_polarization(self):
        np.testing.assert_allclose(matrix_bolometric_temperature([16,0,0]),[1,0,0])
        np.testing.assert_allclose(matrix_bolometric_temperature([8,8,0]),[0,1,0],atol=2e-15)
        p = 1e-9
        t = matrix_bolometric_temperature([1,p,0])
        np.testing.assert_allclose(t[0],-3*p*p/32,rtol=2e-15,atol=0)
        np.testing.assert_allclose(t[1],p/4,rtol=2e-15,atol=0)
        with self.assertRaisesRegex(ValueError,"positive-semidefinite"):
            matrix_bolometric_temperature([1,1.0001,0])
        with self.assertRaises(ValueError):
            matrix_bolometric_temperature([0,0,0])
    
    
    def test_polarization_rotation_equivariance(self):
        row = np.array([1.2,0.15,-0.07])
        psi = 0.237
        rot = np.array([[np.cos(2*psi),np.sin(2*psi)],[-np.sin(2*psi),np.cos(2*psi)]])
        rotated = row.copy(); rotated[1:] = rot@row[1:]
        expected = matrix_bolometric_temperature(row); expected[1:] = rot@expected[1:]
        np.testing.assert_allclose(matrix_bolometric_temperature(rotated),expected,atol=3e-17)
    
    
    def test_screen_dyad_trace_and_stokes(self):
        n = np.array([1.,0,0])
        # e_theta=(0,0,-1), e_phi=(0,1,0).
        s = np.array([[0.,0.,0.],[0.,0.4,-0.05],[0.,-0.05,0.6]])
        np.testing.assert_allclose(screen_stokes(s,n),[1,0.2,0.1],atol=1e-15)
        with self.assertRaisesRegex(ValueError,"transverse"):
            screen_stokes(s+0.1*np.eye(3),n)
    
    
    def test_native_mean_root_differs_from_root_mean(self):
        s = np.array([[1,0,0],[16,0,0]])
        native = native_bolometric_sky(s,np.ones(2))
        np.testing.assert_allclose(native[:,0],[-1/3,1/3],atol=1e-15)
        assert abs(native[:,0].mean()) < 1e-15
        alternate = (s[:,0]/s[:,0].mean())**0.25-1
        assert np.max(abs(native[:,0]-alternate)) > 0.1
        np.testing.assert_allclose(1+native[:,0],(1+alternate)/np.mean(1+alternate))
    
    
    def test_number_energy_moments_scaling_and_exact_log_energy_relation(self):
        t = np.array([0.8,1.2]); w = np.array([0.5,0.5])
        a = moment_temperatures(w@t**3,w@t**4)
        b = moment_temperatures(7*w@(3*t)**3,7*w@(3*t)**4,7)
        assert a["y_log"] >= 0
        np.testing.assert_allclose(b["y_log"],a["y_log"],rtol=1e-13,atol=0)
        np.testing.assert_allclose(b["number_temperature"],3*a["number_temperature"],rtol=1e-14,atol=0)
        np.testing.assert_allclose(b["energy_temperature"],3*a["energy_temperature"],rtol=1e-14,atol=0)
        np.testing.assert_allclose(a["y_energy"],np.expm1(4*a["y_log"])/4,rtol=1e-15,atol=0)
    
    
    def test_equal_energy_distinct_spectra_witness(self):
        temp = np.array([0.8,1.2]); temp /= np.mean(temp**4)**0.25
        x = np.array([1.,3.,6.])
        mixture = np.mean(1/np.expm1(x[:,None]/temp),axis=1)
        pure = 1/np.expm1(x)
        np.testing.assert_allclose(np.mean(temp**4),1,rtol=5e-16,atol=0)
        assert np.max(abs(mixture-pure)) > 0.01
        assert np.mean(temp**3) < 1
    
    
    def test_frequency_kernel_derivatives_and_temperature_calibration(self):
        import mpmath as mp
        mp.mp.dps = 55
        for x in [0.001,0.2,1.,3.,10.,100.]:
            xx = mp.mpf(x)
            f = lambda z: 1/mp.expm1(xx*mp.exp(-z))
            k = planck_kernels(x)
            np.testing.assert_allclose(k["G"],float(mp.diff(f,0,1)),rtol=5e-14,atol=0)
            np.testing.assert_allclose(k["D2"],float(mp.diff(f,0,2)),rtol=5e-14,atol=0)
            occupation = np.array([k["n"]+2e-5*k["G"],3e-5*k["G"],-4e-5*k["G"]])
            np.testing.assert_allclose(thermodynamic_calibration(occupation,x),[2e-5,3e-5,-4e-5],atol=1e-15,rtol=1e-11)
    
    
    def test_positive_mixture_taylor_remainder_and_width_bounds(self):
        rng = np.random.default_rng(151)
        for _ in range(35):
            logt = rng.uniform(-0.08,0.08,9)
            weights = rng.dirichlet(np.ones(9))
            m1, m2 = weights@logt, weights@(logt**2)
            x = np.array([0.05,0.3,1.,3.,8.,20.])
            direct = (1/np.expm1(x[:,None]*np.exp(-logt)))@weights
            estimate = logmoment_spectrum([1,0,0],[m1,0,0],[m2,0,0],x)[:,0]
            bound = logmoment_remainder_bound(x,max(abs(logt)),weights@abs(logt)**3)
            assert np.all(abs(direct-estimate) <= bound)
            moment = moment_temperatures(weights@np.exp(3*logt),weights@np.exp(4*logt))
            width = np.ptp(logt)
            assert -2e-16 <= moment["y_log"] <= width**2/8+2e-16
            assert abs(moment["y_log"]-0.5*(m2-m1*m1)) <= 7*width**3/24+2e-16
    
    
    def test_lorentz_inverse_and_D_solid_angle_conventions(self):
        rng = np.random.default_rng(152)
        e = rng.normal(size=(40,3)); e /= np.linalg.norm(e,axis=1)[:,None]
        b = np.array([0.12,-0.23,0.04])
        moved,d,area = lorentz_direction(e,b)
        restored,dback,areaback = lorentz_direction(moved,-b)
        np.testing.assert_allclose(restored,e,atol=3e-16)
        np.testing.assert_allclose(d*dback,1,atol=4e-16)
        np.testing.assert_allclose(area*areaback,1,atol=8e-16)
        np.testing.assert_allclose(lorentz_direction(e,np.zeros(3))[0],e,atol=0)
        # Photon seen coming toward an observer moving toward the outward source
        # has e antiparallel beta and D>1.
        _,d,_ = lorentz_direction([-1,0,0],[0.1,0,0])
        assert d > 1
    
    
    def test_nonrealizable_moment_is_reported_without_clipping(self):
        m = moment_temperatures(1,0.9)
        assert m["y_log"] < 0 and m["y_energy"] < 0
        with self.assertRaises(ValueError):
            planck_kernels(0)
        with self.assertRaises(ValueError):
            thermodynamic_calibration([1,0,0],1000)
    

if __name__ == "__main__":
    unittest.main()
