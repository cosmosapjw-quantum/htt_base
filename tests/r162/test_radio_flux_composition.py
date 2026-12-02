import unittest

import numpy as np
from scipy.special import expit

from scripts.r162.radio_flux_composition import fit_composition, paired_summary, ring_fit


class RadioFluxCompositionTests(unittest.TestCase):
    def test_common_exposure_cancels_and_flux_dependent_exposure_reappears(self):
        z = np.linspace(-1,1,17)
        x = np.column_stack((np.ones(len(z)),z,z*z))
        b = np.array([-.3,.16,.07])
        n = 300+80*z
        k = n*expit(x@b)
        np.testing.assert_allclose(fit_composition(k,n,x),b,atol=1e-11)
        common = np.exp(1.8*z)
        np.testing.assert_allclose(fit_composition(common*k,common*n,x),b,atol=1e-11)
        bright = k * np.exp(.13*z)
        np.testing.assert_allclose(fit_composition(bright,bright+(n-k),x),b+[0,.13,0],atol=1e-11)

    def test_paired_delete_shared_systematic_cancels(self):
        rng=np.random.default_rng(8)
        noise=rng.normal(size=(9,3))
        common=rng.normal(size=(9,3))
        s=paired_summary(np.array([.1,.2,.3]),noise+common-common)
        np.testing.assert_allclose(s["jackknife_cov_xyz"],np.cov(noise.T,ddof=1)*64/9)
        np.testing.assert_allclose(paired_summary(np.zeros(3),common-common)["jackknife_cov_xyz"],0.)

    def test_invalid_counts(self):
        with self.assertRaises(ValueError):
            fit_composition([2,3],[1,1],np.eye(2))

    def test_ring_projection_recovers_signal_under_large_ring_selection_bias(self):
        rng=np.random.default_rng(33)
        ring=np.repeat(np.array([5,12,14,90]),30)
        x=rng.normal(size=(120,2))
        b=np.array([.021,-.17]); n=np.full(120,300.)
        k=n*expit(x@b+np.repeat([-1.3,.8,1.2,-.4],30))
        np.testing.assert_allclose(ring_fit(k,n,x,ring),b,atol=1e-10)
        np.testing.assert_allclose(ring_fit(k+0,n,np.column_stack([x[:,1],x[:,0]]),ring),b[::-1],atol=1e-10)
