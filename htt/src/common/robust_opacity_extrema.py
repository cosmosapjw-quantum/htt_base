"""Global finite box-section maximum of bounded nuisance distance.

Exact dyadic feasibility of sign patterns; floating reconstructed coordinates,
matrix products and numerical primal/dual bounds (not interval arithmetic).
"""
import numpy as np
from common.bounded_nuisance import solve_bounded

def vertices(t,h):
    t=np.asarray(t,float);h=float(h)
    if t.ndim!=1 or not 2<=len(t)<=16 or not np.isfinite(t).all() or min(t)<=0 or not np.isfinite(h) or h<=0:raise ValueError("invalid box section")
    n=len(t);rat=[float(x).as_integer_ratio() for x in t];den=max(d for _,d in rat);w=[p*(den//d) for p,d in rat]
    bits=np.arange(1<<(n-2),dtype=np.uint32)
    signs=np.column_stack((np.ones(len(bits),dtype=np.int8),2*((bits[:,None]>>np.arange(n-2,dtype=np.uint32))&1).astype(np.int8)-1))
    rows=[];inds=[];counts=[]
    for i in range(n):
        js=[j for j in range(n) if j!=i]
        sums=signs.astype(object)@np.asarray([w[j] for j in js],dtype=object)
        ok=np.asarray([abs(x)<=w[i] for x in sums],bool)
        a=np.empty((int(ok.sum()),n));a[:,js]=h*signs[ok]
        a[:,i]=h*np.asarray([-int(x)/w[i] for x in sums[ok]])
        rows.append(a);inds.extend([i]*len(a));counts.append(len(a))
    a=np.vstack(rows)
    return {"alpha":a,"free_index":np.asarray(inds,int),"candidates":n*(1<<(n-2)),"accepted":len(a),"accepted_by_free":counts,"h":h,"depth":t.copy(),"max_depth_residual":float(np.max(abs(a@t)))}

def support(a,t,h):
    a=np.asarray(a,float);t=np.asarray(t,float)
    if a.shape!=t.shape or not np.isfinite(a).all() or not np.isfinite(t).all() or min(t)<=0:raise ValueError("invalid support")
    r=a/t;order=np.argsort(r);lam=r[order[np.searchsorted(np.cumsum(t[order]),t.sum()/2)]]
    z=h*np.sign(r-lam);tie=np.flatnonzero(r==lam)
    remain=-float(t@z)
    for i in tie:
        v=np.clip(remain/t[i],-h,h);z[i]=v;remain-=t[i]*v
    return {"alpha":z,"value":float(a@z),"dual":float(h*np.sum(abs(a-lam*t))),"lambda":float(lam)}

def batch_upper(T,B,rho):
    # B rows = targets. Every returned point is feasible; approximation affects
    # tightness only. Log-secular bisection avoids tiny active roots.
    if rho==0:return np.linalg.norm(B,axis=1)
    U,s,Vh=np.linalg.svd(T,full_matrices=False);scale=float(s[0]);keep=s>np.finfo(float).eps*max(T.shape)*scale
    if not keep.any():return np.linalg.norm(B,axis=1)
    ss=s[keep]/scale;v=Vh[keep];beta=B@U[:,keep];g=(beta/scale)*ss;den=ss*ss
    z=-g/den;cn=np.linalg.norm(z,axis=1);active=cn>rho
    if np.any(active):
        gg=g[active];hi=np.linalg.norm(gg,axis=1)/rho
        hi=np.maximum(hi,np.finfo(float).tiny)
        lo=np.minimum(hi,den.min()*1e-15)
        for _ in range(48):
            mid=np.sqrt(lo)*np.sqrt(hi)
            nrm=np.linalg.norm(gg/(den+mid[:,None]),axis=1)
            lo=np.where(nrm>rho,mid,lo);hi=np.where(nrm>rho,hi,mid)
        z[active]=-gg/(den+hi[:,None])
    c=z@v;cn=np.linalg.norm(c,axis=1)
    c*=np.minimum(1.,rho/np.maximum(cn,np.finfo(float).tiny))[:,None]
    return np.linalg.norm(B+c@T.T,axis=1)

def global_extremum(Z,T,t,V,rho):
    Z=np.asarray(Z,float);T=np.asarray(T,float);t=np.asarray(t,float);rho=float(rho);a=V["alpha"]
    if Z.ndim!=2 or T.ndim!=2 or Z.shape!=(T.shape[0],len(t)) or not np.array_equal(t,V["depth"]) or rho<0 or not np.isfinite(Z).all() or not np.isfinite(T).all():raise ValueError("invalid extremum inputs")
    # Evaluate all half representatives in bounded chunks.
    vals=np.concatenate([batch_upper(T,x@Z.T,rho) for x in np.array_split(a,max(1,(len(a)+4095)//4096))])
    ids=np.argsort(vals)[-min(8,len(vals)):][::-1];best=None
    for i in ids:
        r=solve_bounded(T,Z@a[i],rho)
        if best is None or (r["lower"],r["upper"])>(best[1]["lower"],best[1]["upper"]):best=(int(i),r)
    i,r=best;b=Z@a[i];res=r["residual"];nr=np.linalg.norm(res);q=res/nr if nr else np.zeros_like(res)
    sp=support(Z.T@q,t,V["h"]);dual_support=max(0.,sp["value"]-rho*np.linalg.norm(T.T@q))
    # The support witness is itself a feasible box point (up to reconstruction
    # roundoff); solve it as an additional lower witness.
    rs=solve_bounded(T,Z@sp["alpha"],rho)
    alpha=a[i].copy();which="vertex"
    if rs["lower"]>r["lower"]:alpha=sp["alpha"];r=rs;which="support"
    allowance=8*np.finfo(float).eps*V["h"]*np.sqrt(len(t))*np.linalg.norm(Z,ord=2)
    upper=max(float(vals.max())+allowance,r["upper"])
    lower=max(0.,r["lower"]-allowance)
    return {"alpha":alpha,"c":r["c"],"residual":r["residual"],"vertex_upper":float(vals.max()),"lower":lower,"upper":upper,"gap":upper-lower,"selected":which,"vertex_index":i,"vertex_count":len(a),"support_dual":float(dual_support),"support_LP_gap":abs(sp["value"]-sp["dual"]),"reconstruction_allowance":float(allowance),"raw_norm":float(np.linalg.norm(Z@alpha)),"depth_residual":float(t@alpha),"fit_lower":r["lower"],"fit_upper":r["upper"],"fit_gap":r["gap"],"c_norm":r["c_norm"]}
