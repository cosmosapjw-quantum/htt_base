"""Independent two-moment frozen-signature slab solution."""
import numpy as np
from scipy.integrate import quad
from scripts.r141.oracle import affine
def guarded(E,r0,r1,thresholds=(13.6,24.59,54.42),lo=13.6,hi=100.):
    emin=E*r1;emax=E/r0
    return emin<lo or emax>hi or any(emin<t<=emax for t in thresholds)
def event(A,B1,B2,z,d1,d2,E,r0,r1,guard=True):
    if not np.isfinite([A,B1,B2,z,d1,d2,E,r0,r1]).all() or min(A,B1,B2,z)<0 or min(d1,d2,E,r0,r1)<=0 or max(r0,r1)>1:
        raise ValueError("domain")
    z1=z*d1/2;z2=z*d2/2
    n1,m1=affine(A,B1,z1);n,m2=affine(n1,B2,z2);m=(d1*m1+d2*m2)/2
    if guard and guarded(E,r0,r1):
        return n,m,m,n*r1,n*(1-r1),False
    e1,e2=-np.log(r0),-np.log(r1)
    v1,u1=affine(A/r0,B1,z1+e1);v,u2=affine(v1,B2,z2+e2)
    u=(d1*u1+d2*u2)/2
    w=e1*u1+e2*u2-A*np.expm1(e1)
    return n,m,u,v,w,True
def quad_event(A,B1,B2,z,d1,d2,E,r0,r1):
    def integrate(A,B,x):
        f=lambda t:A*np.exp(-x*t)+B*(t if x==0 else -np.expm1(-x*t)/x)
        return f(1.),quad(f,0,1,epsabs=1e-13)[0]
    eta1,eta2=-np.log(r0),-np.log(r1)
    n1,m1=integrate(A,B1,z*d1/2);n,m2=integrate(n1,B2,z*d2/2)
    v1,u1=integrate(A/r0,B1,z*d1/2+eta1);v,u2=integrate(v1,B2,z*d2/2+eta2)
    return n,(d1*m1+d2*m2)/2,(d1*u1+d2*u2)/2,v,eta1*u1+eta2*u2-A*np.expm1(eta1),True
