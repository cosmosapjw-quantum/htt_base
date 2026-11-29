import unittest
import numpy as np
from scripts.r150.projection import ObserverProjector,spin_harmonics,project_teb,harmonic_rms


def grid(nt=20,np_=40):
    z,w=np.polynomial.legendre.leggauss(nt)
    p=np.arange(np_)*2*np.pi/np_
    zz,pp=np.meshgrid(z,p,indexing='ij')
    r=np.sqrt(1-zz*zz)
    return np.column_stack((r.ravel()*np.cos(pp).ravel(),r.ravel()*np.sin(pp).ravel(),zz.ravel())),np.repeat(w,np_)*2*np.pi/np_


class ProjectionTests(unittest.TestCase):
    def test_analytic_Y20_Y22_and_spin2Y20(self):
        n,w=grid();z=n[:,2];p=np.arctan2(n[:,1],n[:,0]);y=spin_harmonics(n,8,0)
        np.testing.assert_allclose(y[:,6],np.sqrt(5/(16*np.pi))*(3*z*z-1),atol=2e-15)
        np.testing.assert_allclose(y[:,8],np.sqrt(15/(32*np.pi))*(1-z*z)*np.exp(2j*p),atol=2e-15)
        for s in (-2,2):
            np.testing.assert_allclose(spin_harmonics(n,2,s)[:,6],np.sqrt(15/(32*np.pi))*(1-z*z),atol=2e-15)
        # Independent pure E20: Q=-sqrt(15/32pi)sin²theta, U=0.
        out=project_teb(n,w,np.column_stack((np.zeros(len(n)),-np.sqrt(15/(32*np.pi))*(1-z*z),np.zeros(len(n)))),8)
        target=np.zeros_like(out);target[6,1]=1
        np.testing.assert_allclose(out,target,atol=3e-14)
        # Independent B20: U=-sqrt(15/32pi)sin²theta, Q=0.
        out=project_teb(n,w,np.column_stack((np.zeros(len(n)),np.zeros(len(n)),-np.sqrt(15/(32*np.pi))*(1-z*z))),8)
        target=np.zeros_like(out);target[6,2]=1
        np.testing.assert_allclose(out,target,atol=3e-14)

    def test_scalar_scipy_sph_harm_y(self):
        from scipy.special import sph_harm_y
        rng=np.random.default_rng(1501);n=rng.normal(size=(73,3));n/=np.linalg.norm(n,axis=1)[:,None]
        theta=np.arccos(n[:,2]);phi=np.arctan2(n[:,1],n[:,0]);y=spin_harmonics(n,8,0)
        for ell in range(9):
            for m in range(-ell,ell+1):
                np.testing.assert_allclose(y[:,ell*(ell+1)+m],sph_harm_y(ell,m,theta,phi),atol=2e-14)

    def test_spin_quadrature_orthonormality(self):
        n,w=grid()
        for s in (0,2,-2):
            y=spin_harmonics(n,8,s)[:,abs(s)**2:]
            np.testing.assert_allclose(y.conj().T@(w[:,None]*y),np.eye(y.shape[1]),atol=3e-14)

    def test_pure_E_B_real_fields_and_batch_roundtrip(self):
        n,w=grid();rng=np.random.default_rng(1502)
        y0=spin_harmonics(n,8,0);yp=spin_harmonics(n,8,2);ym=spin_harmonics(n,8,-2)
        coefficients=np.zeros((81,3),complex)
        for ell in range(2,9):
            k=ell*(ell+1);coefficients[k]=rng.normal(size=3)
            for m in range(1,ell+1):
                coefficients[k+m]=rng.normal(size=3)+1j*rng.normal(size=3)
                coefficients[k-m]=(-1)**m*coefficients[k+m].conj()
        temperature=y0@coefficients[:,0]
        plus=yp@(-coefficients[:,1]-1j*coefficients[:,2]);minus=ym@(-coefficients[:,1]+1j*coefficients[:,2])
        q=(plus+minus)/2;u=(plus-minus)/(2j)
        assert max(np.max(abs(a.imag)) for a in (temperature,q,u))<2e-13
        field=np.column_stack((temperature.real,q.real,u.real))
        p=ObserverProjector(n,w,8);out=p.project(np.stack((field,2*field)))
        np.testing.assert_allclose(out[0],coefficients,atol=3e-13)
        np.testing.assert_allclose(out[1],2*coefficients,atol=6e-13)
        for ell in range(9):
            k=ell*(ell+1)
            for m in range(ell+1):
                np.testing.assert_array_equal(out[:,k-m],(-1)**m*out[:,k+m].conj())

    def test_raw_weights_no_monopole_renormalization(self):
        n,w=grid();field=np.column_stack((np.ones(len(n)),np.zeros((len(n),2))))
        base=project_teb(n,w,field);changed=project_teb(n,1.07*w,field)
        # Orthogonal high-l modes of a constant sky are quadrature-roundoff
        # cancellations; their absolute comparison needs an O(N*eps) bound.
        np.testing.assert_allclose(changed,1.07*base,atol=3e-14)
        self.assertAlmostEqual(base[0,0].real,np.sqrt(4*np.pi),places=13)
        np.testing.assert_allclose(harmonic_rms(base,0),[1,0,0],atol=3e-15)

    def test_poles_and_invalid_contract(self):
        n=np.array([[0,0,1],[0,0,-1]],float)
        for s in (0,2,-2):
            assert np.isfinite(spin_harmonics(n,8,s)).all()
        with self.assertRaises(ValueError):spin_harmonics(n,9)
        with self.assertRaises(ValueError):project_teb(n,[1,-1],np.zeros((2,3)))
        with self.assertRaises(ValueError):project_teb(n,[1,1],np.zeros((2,3),complex))

if __name__=='__main__':unittest.main()
