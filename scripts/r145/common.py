"""HTT R145 finite receiver, explicit producer ownership and signed responses."""
import hashlib, json, subprocess as sp
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss
ROOT=Path(__file__).resolve().parents[2]
DOC=ROOT/"docs/research_program/observational_publication_20261015/R145_NATIVE_THREE_OWNER_OBSERVABLE_20261129"
R120=DOC.parent/"R120_NATIVE_FAMILY_MANIFOLD_20261128"
CASES=("ZERO","SHEAR_HALF_PLUS","SHEAR_HALF_MINUS","SHEAR_PLUS","SHEAR_MINUS")
FHE=.2454/(4*(1-.2454))
JOIN=float(np.log(1601/21));END=float(np.log(1601/5))
GEOMS=("I","VIIh","FLRW")
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(n):return json.loads((DOC/n).read_text())
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def table(path):
    x=np.loadtxt(path,skiprows=1,ndmin=2)
    assert x.shape[1]==2 and len(x)>=2 and np.isfinite(x).all() and x[0,0]==0 and np.all(np.diff(x[:,0])>0) and np.min(x[:,1])>=0
    return x
def save_table(p,x):
    np.savetxt(p,x,fmt="%.17e",header="eta\txe_per_H",comments="",delimiter="\t")
def check_support(x):
    if x[0,0]!=0 or x[-1,0]!=END or np.any(np.diff(x[:,0])<=0) or not np.isfinite(x).all() or np.any(x[:,1]<0) or np.any(x[:,1]>1+2*FHE+1e-10):raise ValueError("finite observer support")
def early_table(rec,trace=None,width=1e-5):
    """Union of HYREC knots and computed REC delta knots, left-of-seam."""
    if not 0<width<.01:raise ValueError("seam width")
    right=JOIN-width
    knots=np.unique(np.r_[rec[rec[:,0]<right,0],right,JOIN])
    if trace is not None:
        if trace[0,0]!=0 or abs(trace[-1,0]-JOIN)>1e-12 or np.any(np.diff(trace[:,0])<=0):raise ValueError("REC clock")
        knots=np.unique(np.r_[knots,trace[trace[:,0]<right,0]])
    vals=np.interp(knots,rec[:,0],rec[:,1])
    if trace is not None:vals+=np.interp(knots,trace[:,0],trace[:,1])
    if np.any(vals<0) or np.any(vals>1+2*FHE+1e-10):raise ValueError("REC domain")
    return np.c_[knots,vals]
def finite_table(merged,donor):
    # Native join has a placeholder beyond the exact z=4 donor. Remove it.
    # Last donor eta and mathematical end differ at most a few ulps.
    t=np.log(1601*donor[:,0]);assert abs(t[0]-JOIN)<1e-13 and abs(t[-1]-END)<1e-13
    x=merged[merged[:,0]<=END+2e-14].copy()
    assert len(x)>=len(donor)
    np.testing.assert_allclose(x[-len(donor):,0],t,rtol=0,atol=3e-15)
    np.testing.assert_array_equal(x[-len(donor):,1],donor[:,1])
    x[-len(donor),0]=JOIN;x[-1,0]=END
    check_support(x)
    return x
def carry_table(x,delta):
    y=x.copy();y[y[:,0]>=JOIN,1]+=delta;check_support(y)
    return y
def clock(eta,anchors):
    eta=np.asarray(eta,float)
    if eta.ndim!=1 or len(eta)<2 or not np.isfinite(eta).all() or np.any(np.diff(eta)<=0):raise ValueError("clock")
    def H(e):return anchors["h_emit_s"]*np.sqrt(anchors["omega_radiation_emit"]*np.exp(-4*e)+anchors["omega_matter_emit"]*np.exp(-3*e)+anchors["omega_lambda_emit"])
    z,w=leggauss(8);mid=(eta[:-1]+eta[1:])/2;half=np.diff(eta)/2
    dt=half*np.sum(w[None,:]/H(mid[:,None]+half[:,None]*z[None,:]),axis=1)
    return np.r_[0.,np.cumsum(dt)],anchors["n_h_emit_m3"]*np.exp(-3*eta)
def independent_visibility(t,n,x,dx,cs):
    # REC exact model: log-linear density in proper time, linear electron yield.
    z,w=leggauss(16);u=(z+1)/2;w=w/2
    den=n[:-1,None]*np.exp(np.log(n[1:]/n[:-1])[:,None]*u[None,:])
    def integ(v):return cs*np.diff(t)*np.sum(w[None,:]*den*(v[:-1,None]*(1-u)+v[1:,None]*u),axis=1)
    d=integ(x);dd=integ(dx);near=np.r_[np.cumsum(d[:0:-1])[::-1],0.];dn=np.r_[np.cumsum(dd[:0:-1])[::-1],0.]
    v=np.exp(-near)*(-np.expm1(-d));dv=np.exp(-near-d)*dd-v*dn
    return np.c_[d,near,near+d,v,dd,dn,dn+dd,dv]
def rms(a):return float(np.linalg.norm(a)/np.sqrt(4*np.pi))
def signed(a):
    p,m,hp,hm,z=[a[k] for k in ("SHEAR_PLUS","SHEAR_MINUS","SHEAR_HALF_PLUS","SHEAR_HALF_MINUS","ZERO")]
    e=(p-z+m-z)/2;o=(p-m)/2;eh=(hp-z+hm-z)/2;oh=(hp-hm)/2
    return {"even":e,"odd":o,"even_half":eh,"odd_half":oh,"even_scaling_defect":e-4*eh,"odd_scaling_defect":o-2*oh}
