"""R139 independent common functionals; stocks photons/H, energies eV."""
import numpy as np
from common.threshold_spectral_remap import verner,THRESHOLDS
BIND=np.array([13.598434599702,24.587389011,54.41776])
def moments(e,n):
    e=np.asarray(e,dtype=float);n=np.asarray(n,dtype=float)
    if e.ndim!=1 or not len(e) or n.ndim!=2 or n.shape[1]!=len(e) or not n.shape[0] or not np.isfinite(e).all() or not np.isfinite(n).all() or min(e)<=0 or np.any(np.diff(e)<=0) or np.any(n<0):raise ValueError("invalid spectrum")
    x=e/100.;sig=verner(e)/1e-18
    f=np.column_stack([np.ones(len(e)),x,x*x,sig,sig*(e[:,None]-BIND)/100.])
    b=np.searchsorted(THRESHOLDS,e,side="right")
    return np.stack([n[:,b==j]@f[b==j] for j in range(4)],axis=1)
def scores(a,b,ga,gb):
    a,b,ga,gb=map(lambda x:np.asarray(x,float),(a,b,ga,gb))
    if a.shape!=b.shape or a.ndim!=3 or a.shape[1:]!=(4,9) or ga.shape!=(4,) or gb.shape!=(4,) or not all(np.isfinite(x).all() for x in (a,b,ga,gb)):raise ValueError("shape/domain")
    s=lambda v:np.abs(v).sum(axis=(0,1))
    return np.r_[s(a-b)/np.maximum(np.maximum(s(a),s(b)),1e-8),np.abs(ga-gb)/np.maximum(np.maximum(abs(ga),abs(gb)),[1e-5]*3+[1e-6])]
