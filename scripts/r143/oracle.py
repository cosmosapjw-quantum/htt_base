"""Independent scalar survival/redshift and two-slab photon balances."""
import numpy as np
from scipy.integrate import quad
from scripts.r141.oracle import affine
def phi(z):
    if not np.isfinite(z) or z<0:raise ValueError("depth")
    return 1. if z==0 else -np.expm1(-z)/z
def ratio(z,eta):
    if eta<0 or not np.isfinite(eta):raise ValueError("redshift")
    return phi(z+eta)/phi(z)
def slab(A,B1,B2,z,d1,d2):
    if min(A,B1,B2,z,d1,d2)<0 or not np.isfinite([A,B1,B2,z,d1,d2]).all():raise ValueError("domain")
    n,m=affine(A,B1,z*d1/2)
    e,m2=affine(n,B2,z*d2/2)
    return e,(d1*m+d2*m2)/2
def parts(A,B1,B2,z,d1,d2):
    z1=z*d1/2;z2=z*d2/2
    return np.array([A*np.exp(-z1)*np.exp(-z2),B1*phi(z1)*np.exp(-z2),B2*phi(z2)])
def quad_ratio(z,eta):
    return quad(lambda u:np.exp(-(z+eta)*u),0,1,epsabs=1e-13)[0]/quad(lambda u:np.exp(-z*u),0,1,epsabs=1e-13)[0]
