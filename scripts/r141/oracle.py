"""Independent affine photon absorption and source quadrature checks."""
import numpy as np
from scipy.integrate import quad
from scripts.r138.refinement import bb_moments, atomic_moments
from common.conservative_spectral_packets import source_split
def affine(a,b,z):
    a,b,z=map(float,(a,b,z))
    if not np.isfinite([a,b,z]).all() or min(a,b,z)<0:raise ValueError("domain")
    if z==0:p,q=1.,.5
    else:
        p=-np.expm1(-z)/z
        q=.5+z*(-1/6+z*(1/24+z*(-1/120+z*(1/720-z/5040)))) if z<1e-3 else (1-p)/z
    return a*np.exp(-z)+b*p,a*p+b*q
def direct_mean(a,b,z):
    return quad(lambda t:a*np.exp(-z*t)+b*(t if z==0 else -np.expm1(-z*t)/z),0,1,epsabs=1e-13)[0]
def source_check(tables,kt):
    p=tables[1];_,g64=bb_moments(p,kt,1,64);_,g32=bb_moments(p,kt,1,32)
    out={}
    for q,x in sorted(tables.items()):
        assert x.shape==(len(p)*q,4)
        high,_=bb_moments(p,kt,q,64);ref=source_split(p,high,q)
        np.testing.assert_allclose(x[:,:2],ref[:,:2],atol=2e-13,rtol=5e-15)
        assert np.all(x[:,2]>=x[:,0]) and np.all(x[:,2]<=x[:,1]) and np.all(x[:,3]>0)
        n=x[:,3].reshape(-1,q).sum(1);u=(x[:,2]*x[:,3]).reshape(-1,q).sum(1)
        np.testing.assert_allclose(n,p[:,3],rtol=5e-14,atol=0)
        np.testing.assert_allclose(u,p[:,2]*p[:,3],rtol=5e-14,atol=0)
        mm=atomic_moments(x);err=(mm-g64)/g64
        out[str(q)]={"nodes":len(x),"relative_to_GL64":err.tolist(),"parent_N_rel":float(np.max(abs(n/p[:,3]-1))),"parent_U_rel":float(np.max(abs(u/(p[:,2]*p[:,3])-1))),"centroid_oracle_abs_eV":float(np.max(abs(x[:,2]-ref[:,2])))}
    return {"rules":out,"GL64":g64.tolist(),"GL32_64_max_rel":float(np.max(abs(g32/g64-1))),"kt_eV":float(kt),"fields":["N","U","sigma_HI","sigma_HeI","sigma_HeII","heat_HI","heat_HeI","heat_HeII"]}
