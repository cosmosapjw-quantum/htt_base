"""Fixed-reference factorial defect analysis, distinct from a global certificate."""
import itertools,numpy as np
from scipy.integrate import trapezoid
CORNERS=list(itertools.product((0,1),repeat=3))
NAMES=["N","U_scaled","M2_scaled","sigma_HI","sigma_HeI","sigma_HeII","heat_HI","heat_HeI","heat_HeII","xHII","xHeII","xHeIII","w"]
def output(mom,gas):
    m=np.asarray(mom,float);g=np.asarray(gas,float)
    if m.ndim!=3 or m.shape[1:]!=(4,9) or g.shape!=(4,) or not np.isfinite(m).all() or not np.isfinite(g).all():raise ValueError("output")
    return (m.copy(),g.copy())
def scale(x):
    return np.r_[np.maximum(np.abs(x[0]).sum((0,1)),1e-8),np.maximum(abs(x[1]),[1e-5]*3+[1e-6])]
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def mul(a,c):return (a[0]*c,a[1]*c)
def zero(a):return mul(a,0)
def groups(x,s):
    s=np.asarray(s,float)
    if s.shape!=(13,) or not np.isfinite(s).all() or np.any(s<=0):raise ValueError("scale")
    return np.r_[np.abs(x[0]).sum((0,1)),abs(x[1])]/s
def norm(x,s):return float(max(groups(x,s)))
def mobius(c):
    if set(c)!=set(CORNERS):raise ValueError("8 corners required")
    ans={}
    for a in CORNERS[1:]:
        v=zero(c[(0,0,0)])
        for b in CORNERS:
            if all(j<=i for i,j in zip(a,b)):v=add(v,mul(c[b],(-1)**(sum(a)-sum(b))))
        ans[a]=v
    return ans
def integrate_tau(rows,nh0_cm3,csigma_m3_s,fhe):
    a=np.asarray(rows,float)
    if a.ndim!=2 or len(a)<2 or a.shape[1]<6 or not np.isfinite(a).all() or not np.all(np.diff(a[:,0])>0) or np.any(a[:,2]<=0) or nh0_cm3<=0 or csigma_m3_s<=0 or fhe<0:raise ValueError("tau domain")
    xe=a[:,3]+fhe*(a[:,4]+2*a[:,5])
    return float(trapezoid(csigma_m3_s*nh0_cm3*1e6*xe/(a[:,0]**3*a[:,2]),x=np.log(a[:,0])))
