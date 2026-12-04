"""Conventional odd-L pointwise harmonic-product baseline for fixed Q.

This differs from bilocal BipoSH, whose full (2,3) Clebsch–Gordan product also
contains L2 and L4. The L1 channel is proportional to the R32 contraction.
"""
import numpy as np
from scipy.special import sph_harm_y
from scripts.r175.qo_fibre import _unit_q


def quadrature(nz=16,nphi=32):
    z,w=np.polynomial.legendre.leggauss(nz);phi=2*np.pi*np.arange(nphi)/nphi
    zz,pp=np.meshgrid(z,phi,indexing='ij');theta=np.arccos(zz.ravel());p=pp.ravel()
    n=np.column_stack([np.sin(theta)*np.cos(p),np.sin(theta)*np.sin(p),np.cos(theta)])
    weights=np.repeat(w,nphi)*2*np.pi/nphi
    return n,theta,p,weights


def harmonics(ell,theta,phi):
    columns=[sph_harm_y(ell,0,theta,phi).real]
    for m in range(1,ell+1):
        y=sph_harm_y(ell,m,theta,phi);columns.extend([np.sqrt(2)*y.real,np.sqrt(2)*y.imag])
    return np.column_stack(columns)


def channel_operators(q,nz=16,nphi=32):
    # Reject zero/invalid reference, but retain its physical amplitude.
    _unit_q(q);q=np.asarray(q,float);n,t,p,w=quadrature(nz,nphi)
    qfield=np.einsum('ni,ij,nj->n',n,q,n);y3=harmonics(3,t,p)
    return {ell:(harmonics(ell,t,p).T*(w*qfield))@y3 for ell in (1,3,5)}
