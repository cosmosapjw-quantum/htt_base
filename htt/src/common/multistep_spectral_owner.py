"""Positive finite spectral alternatives for actual AX08 checkpoint restarts.

Centroid reconstruction is a deliberately nonunique same-N/U initial-state
perturbation, not a reconstructed physical continuum.
"""
import numpy as np
from common.threshold_spectral_remap import refined_grid,deposit
from common.owner_kinetic_bridge import ledger_closure

def below_threshold_bounds(a,b,t,m):
    if not a<t<b or not a<=m<=b:raise ValueError("support/mean/threshold")
    return max(0.,(t-m)/(t-a)),min(1.,(b-m)/(b-t))

def initial_representations(E,N):
    e=np.asarray(E,float);n=np.asarray(N,float)
    if e.ndim!=1 or n.ndim!=2 or n.shape[1]!=len(e) or len(e)<3 or not np.isfinite(e).all() or not np.isfinite(n).all() or np.any(np.diff(e)<=0) or np.min(n)<0:
        raise ValueError("invalid source atoms")
    out={"native":(e.copy(),n.copy())}
    for k in (1,4,8):
        g=refined_grid(e,k,True);a=deposit(g,np.broadcast_to(e,n.shape),n)["stock"]
        out["guard"+str(k)]=(g,a)
    mass=n[:,:2].sum(1);m=np.full(len(n),e[0]);nz=mass>0
    # Stable convex combination; exact preservation at degenerate pairs.
    m[nz]=e[0]+(e[1]-e[0])*n[nz,1]/mass[nz]
    m=np.clip(m,e[0],e[1])
    g=np.unique(np.r_[refined_grid(e,4,True),m[nz]])
    c=deposit(g,np.broadcast_to(e,n.shape),n)["stock"]
    r=c.copy()
    for i in np.flatnonzero(nz):
        r[i,np.searchsorted(g,e[:2])]=0.
        r[i,np.searchsorted(g,m[i])]+=mass[i]
    out["centroid_control"]=(g,c);out["centroid_reconstruct"]=(g,r)
    for g,a in out.values():
        np.testing.assert_allclose(a.sum(1),n.sum(1),rtol=5e-15,atol=1e-30)
        np.testing.assert_allclose(a@g,n@e,rtol=5e-15,atol=1e-30)
        if np.min(a)<0:raise ArithmeticError("negative reconstruction")
    return out

def owner_budget(x,N,l,fhe):
    l=np.asarray(l,float);x=np.asarray(x,float);N=np.asarray(N,float)
    if l.shape!=(len(x),24) or x.shape!=(len(N),3):raise ValueError("ledger shape")
    return ledger_closure(x,fhe,l[:,18:21],l[:,15:18],l[:,12:15],l[:,9],N,l[:,0],l[:,2],l[:,4])
