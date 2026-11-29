import unittest
from types import SimpleNamespace
import numpy as np
from scipy.integrate import quad
from scripts.r150.bandpass import (Bandpass,prepare_mixture,integrate_bandpass,select_hdu,
    apply_moment_bandpass,C_LIGHT,H_PLANCK,K_BOLTZMANN)
from test_analyze_mixture import fixture


def response(n=1001,scale=1.):
    nu=np.linspace(0,240e9,n);r=scale*np.exp(-((nu-140e9)/45e9)**2)
    return Bandpass(nu/(100*C_LIGHT),r,np.full((n,1),'T'),{'test':'synthetic bounded response'})


class BandpassTests(unittest.TestCase):
    def test_independent_adaptive_quadrature_two_temperature(self):
        t=np.array([.97,1.02]);w=np.array([.3,.7]);T=2.7255
        bp=response(8001);p=prepare_mixture(fixture(t,w),0,T);s,a=integrate_bandpass(p,bp)
        # Independent continuous scipy.quad, integration variable in GHz.
        def R(v):return np.exp(-((v-140)/45)**2)
        def n(x):return 1/np.expm1(x)
        def num(v):
            if v==0:return 0.
            x=H_PLANCK*v*1e9/(K_BOLTZMANN*T)
            return R(v)*v**3*(sum(w*n(x/t))-n(x))
        def den(v):
            if v==0:return 0.
            x=H_PLANCK*v*1e9/(K_BOLTZMANN*T);e=np.exp(-x)
            return R(v)*v**3*x*e/(1-e)**2
        expected=T*quad(num,0,240,epsabs=1e-8,epsrel=1e-12)[0]/quad(den,0,240,epsabs=1e-8,epsrel=1e-12)[0]
        np.testing.assert_allclose(a['bandpass_uK_IQU'][0,0]/1e6,expected,rtol=2e-9,atol=1e-12)
        self.assertEqual(s['zero_frequency_rows'],1)

    def test_infinitesimal_blackbody_and_normalization_invariance(self):
        T=2.7255;d=1e-6;bp=response()
        values=[]
        for z in (-d,d):values.append(integrate_bandpass(prepare_mixture(fixture([1+z],[1]),0,T),bp)[1]['bandpass_uK_IQU'][0,0]/1e6)
        np.testing.assert_allclose((values[1]-values[0])/(2*d),T,rtol=2e-10)
        p=prepare_mixture(fixture([1.02],[1]),0,T)
        a=integrate_bandpass(p,bp)[1]['bandpass_uK_IQU'];b=integrate_bandpass(p,response(scale=17.3),chunk_size=7)[1]['bandpass_uK_IQU']
        np.testing.assert_allclose(a,b,rtol=2e-14,atol=1e-9)

    def test_IQU_basis_and_signed_response_retained(self):
        data=fixture([1.],[1]);data['temperature_nodes']['q_xx']=.75;data['temperature_nodes']['q_yy']=.25
        bp=response();bp.transmission[10:15]*=-1
        p=prepare_mixture(data,0,2.7255);s,a=integrate_bandpass(p,bp)
        self.assertEqual(s['negative_response_rows'],5);self.assertLess(s['negative_response_calibration_fraction'],0)
        self.assertGreater(a['bandpass_uK_IQU'][0,1],0);self.assertEqual(a['bandpass_uK_IQU'][0,0],0)
        # 45-degree dyad rotation: Q -> U with our chosen screen sign.
        data['temperature_nodes']['q_xx']=data['temperature_nodes']['q_yy']=.5;data['temperature_nodes']['q_xy']=.25
        b=integrate_bandpass(prepare_mixture(data,0,2.7255),bp)[1]['bandpass_uK_IQU']
        np.testing.assert_allclose(b[0,2],a['bandpass_uK_IQU'][0,1],rtol=2e-15)
        np.testing.assert_array_equal(a['bandpass_flags'],bp.flags)

    def test_duplicate_identity_and_explicit_selection(self):
        dtype=[('WAVENUMBER','f4'),('TRANSMISSION','f4'),('FLAG','U1')]
        d=np.array([(0.,0.,'F'),(1.,1.,'T')],dtype=dtype)
        hs=[SimpleNamespace(name='BANDPASS_F100',data=d.copy()) for _ in range(2)]
        i,m=select_hdu(hs,'BANDPASS_F100');self.assertEqual(i,0);self.assertTrue(m['duplicate_data_bytes_equal'])
        hs[1].data['TRANSMISSION'][1]=2
        with self.assertRaises(ValueError):select_hdu(hs,'BANDPASS_F100')
        self.assertEqual(select_hdu(hs,'BANDPASS_F100',1)[0],1)

    def test_bad_frequency_calibration_and_zero_screen_contract(self):
        with self.assertRaises(ValueError):Bandpass([1,1],[1,2],['T','T'],{})
        p=prepare_mixture(fixture([1.],[1]),0,2.7255);bp=response();bp.transmission*=-1
        with self.assertRaises(ValueError):integrate_bandpass(p,bp)
        with self.assertRaises(ValueError):integrate_bandpass(p,response(),chunk_size=65)
        data=fixture([1.,1.],[1.,0.]);data['temperature_nodes']['q_xy'][1]=1e-32
        with self.assertRaises(ValueError):prepare_mixture(data,0,2.7255)

    def test_second_order_moment_coefficients_and_cubic_remainder(self):
        bp=response();T=2.7255;errors=[]
        for eps in (1e-3,5e-4):
            coeff,pred=apply_moment_bandpass([[1,0,0]],[[eps,0,0]],[[eps*eps,0,0]],bp,T)
            exact=integrate_bandpass(prepare_mixture(fixture([np.exp(eps)],[1.]),0,T),bp)[1]['bandpass_uK_IQU']/1e6
            errors.append(abs(exact[0,0]-pred[0,0]))
            self.assertEqual(coeff['k1_K'],T)
        self.assertTrue(7.9<errors[0]/errors[1]<8.1)
        _,pol=apply_moment_bandpass([[1,0,0]],[[0,2e-5,-3e-5]],[[0,0,0]],bp,T)
        np.testing.assert_allclose(pol,[[0,2e-5*T,-3e-5*T]],rtol=1e-15)

if __name__=='__main__':unittest.main()
