"""Endpoint-locked source hats and exact combinatorial TV extremal reduction.

Numerical finite-map primal/dual bounds, not directed-rounding certificates.
"""
import itertools, numpy as np
from common.robust_opacity_extrema import batch_upper
from common.bounded_nuisance import solve_bounded

def hat_matrix(t,knots):
    t=np.asarray(t,float);k=np.asarray(knots,float)
    if k.ndim!=1 or len(k)<4 or np.any(np.diff(k)<=0):raise ValueError("invalid anchors")
    return np.column_stack([np.interp(t,k,np.eye(len(k))[i],left=0.,right=0.) for i in range(1,len(k)-1)])

class AnchoredHats:
    def __init__(self,table,g):
        a=np.asarray(table,float);g=np.asarray(g)
        if a.ndim!=2 or a.shape[1]!=2 or len(a)!=len(g) or not np.isfinite(a).all() or np.any(a[:,1]<=0) or a[0,0]!=0 or np.any(np.diff(a[:,0])<=0):raise ValueError("positive ordered source required")
        if not np.array_equal(np.unique(g),np.arange(5)) or np.any(np.diff(g)<0):raise ValueError("invalid source groups")
        t=a[:,0];ends=[0]+[int(np.flatnonzero(g==i)[0]) for i in (1,2,3)]+[int(np.flatnonzero(g==3)[-1])]
        inds=[ends[0]]
        for lo,hi in zip(ends[:-1],ends[1:]):
            targets=np.linspace(t[lo],t[hi],5)[1:-1]
            for x in targets:inds.append(lo+int(np.argmin(abs(t[lo:hi+1]-x))))
            inds.append(hi)
        if len(inds)!=17 or np.any(np.diff(inds)<=0):raise ValueError("insufficient distinct source knots")
        self.table=a.copy();self.indices=np.asarray(inds);self.knots=t[self.indices].copy()
        self.F=hat_matrix(t,self.knots);self.E=hat_matrix(self.knots[1:-1],self.knots[::2])
        self.components=np.c_[self.F,np.zeros(len(t))]*a[:,1,None]
        if np.max(self.F.sum(axis=1))>1+1e-14 or np.any(self.F<0):raise ArithmeticError("hat partition")
        if not np.all(self.F[g==4]==0):raise ArithmeticError("tail")
    def ratios(self,t):
        t=np.asarray(t,float);x=np.interp(t,self.table[:,0],self.table[:,1])
        return np.stack([np.interp(t,self.table[:,0],self.components[:,i])/x for i in range(16)],axis=-1)

def variation(alpha):
    a=np.asarray(alpha,float);z=np.zeros(a.shape[:-1]+(1,));return np.sum(abs(np.diff(np.concatenate([z,a,z],axis=-1),axis=-1)),axis=-1)

def tv_vertices(t,V):
    t=np.asarray(t,float);V=float(V)
    if t.ndim!=1 or len(t)<2 or not np.isfinite(t).all() or min(t)<=0 or not np.isfinite(V) or V<=0:raise ValueError("invalid TV section")
    n=len(t);rat=[float(x).as_integer_ratio() for x in t];den=max(d for _,d in rat);weights=[p*(den//d) for p,d in rat]
    w=[sum(weights[j:]) for j in range(n+1)]
    rows=[];triples=[]
    for i,j,k in itertools.combinations(range(n+1),3):
        # All w strictly decrease. Sum zero and weighted sum zero exactly.
        a=w[j]-w[k];b=w[k]-w[i];c=w[i]-w[j];s=abs(a)+abs(b)+abs(c)
        z=np.zeros(n+1);z[[i,j,k]]=V*np.array([a/s,b/s,c/s])
        row=np.cumsum(z)[:-1]
        rows.append(row);triples.append((i,j,k))
    arr=np.stack(rows)
    return {"alpha":arr,"triples":np.asarray(triples),"depth":t.copy(),"TV":V,"accepted":len(arr),"max_depth_residual":float(np.max(abs(arr@t))),"max_TV_error":float(np.max(abs(variation(arr)-V)))}

def tv_extremum(Z,T,t,V,rho):
    Z=np.asarray(Z,float);T=np.asarray(T,float);t=np.asarray(t,float);rho=float(rho);a=V["alpha"]
    if Z.shape!=(T.shape[0],len(t)) or not np.array_equal(t,V["depth"]) or not np.isfinite(Z).all() or not np.isfinite(T).all() or not np.isfinite(rho) or rho<0:raise ValueError("invalid TV extremum")
    vals=batch_upper(T,a@Z.T,rho);ids=np.argsort(vals)[-min(8,len(vals)):][::-1];best=None
    for i in ids:
        r=solve_bounded(T,Z@a[i],rho)
        if best is None or (r["lower"],r["upper"])>(best[1]["lower"],best[1]["upper"]):best=(int(i),r)
    i,r=best
    allowance=32*np.finfo(float).eps*V["TV"]*np.sqrt(len(t))*np.linalg.norm(Z,ord=2)
    upper=max(float(vals.max())+allowance,r["upper"]);lower=max(0.,r["lower"]-allowance)
    return {"alpha":a[i].copy(),"c":r["c"],"residual":r["residual"],"lower":lower,"upper":upper,"gap":upper-lower,
       "vertex_upper":float(vals.max()),"vertex_count":len(a),"vertex_index":i,"triple":V["triples"][i].tolist(),"reconstruction_allowance":float(allowance),
       "depth_residual":float(t@a[i]),"TV":float(variation(a[i])),"maxabs":float(np.max(abs(a[i]))),"raw_norm":float(np.linalg.norm(Z@a[i])),"fit_upper":r["upper"],"fit_lower":r["lower"],"fit_gap":r["gap"],"c_norm":r["c_norm"]}
