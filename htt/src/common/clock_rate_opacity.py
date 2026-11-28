"""Exact-dyadic increment-box enumeration and directional second-order opacity jet.

Stored binary64 covectors/caps are treated as exact for sign feasibility only.
Numerical reconstruction and primal/dual intervals are not interval arithmetic.
"""
import itertools,math
import numpy as np
from scipy.integrate import solve_ivp
from common.robust_opacity_extrema import batch_upper
from common.bounded_nuisance import solve_bounded
from common.physical_memory_budget import collision_action
from common.opacity_memory_kernel import _initial
from common.tv_opacity_shapes import variation

def slope_geometry(w,V=.06):
    if not np.isfinite(V) or V<=0:raise ValueError("invalid TV budget")
    x=w.table[:,1];rat=np.maximum(x[1:]/x[:-1],x[:-1]/x[1:])
    K=np.array([rat[i:j].max() for i,j in zip(w.indices[:-1],w.indices[1:])])
    dt=np.diff(w.knots);eff=dt/K
    # slight inward rounding to guarantee total budget in binary64
    shrink=1-16*np.finfo(float).eps
    u=shrink*V*eff/eff.sum()
    e=np.concatenate([shrink*(V/4)*v/v.sum() for v in np.split(eff,4)])
    assert u.sum()<=V and e.sum()<=V
    return {"K":K,"dt":dt,"effective":eff,"uniform":u,"epoch":e,"uniform_rate":u/eff,"epoch_rate":e/eff}
def actual_cell_slopes(table,nodes):
    x=np.asarray(table,float);f=np.asarray(nodes,float)
    if x.shape!=(len(f),2) or np.min(x[:,1])<=0 or np.any(np.diff(x[:,0])<=0):raise ValueError("invalid source")
    return abs(np.diff(f))/np.diff(x[:,0])*np.maximum(x[1:,1]/x[:-1,1],x[:-1,1]/x[1:,1])

def integers(v):
    r=[float(x).as_integer_ratio() for x in v];d=max(b for _,b in r)
    return [a*(d//b) for a,b in r],d

def rate_vertices(t,cap,active):
    t=np.asarray(t,float);cap=np.asarray(cap,float);act=np.asarray(active,int);n=len(cap);m=len(act)
    if t.shape!=(n-1,) or not 3<=m<=16 or len(set(act))!=m or np.any((act<0)|(act>=n)) or min(t)<=0 or min(cap)<=0 or not np.isfinite(t).all() or not np.isfinite(cap).all():raise ValueError("invalid increment box")
    act=np.sort(act);tw,_=integers(t);dc,den=integers(cap);w=[sum(tw[j:]) for j in range(n)]
    bits=np.arange(1<<(m-3),dtype=np.uint32)
    signs=np.column_stack((np.ones(len(bits),np.int8),2*((bits[:,None]>>np.arange(m-3,dtype=np.uint32))&1).astype(np.int8)-1))
    signs_obj=signs.astype(object);rows=[];pairs=[]
    for i,j in itertools.combinations(act.tolist(),2):
        ids=[k for k in act if k!=i and k!=j];diff=w[i]-w[j]
        S=signs_obj@np.asarray([dc[k] for k in ids],dtype=object)
        W=signs_obj@np.asarray([w[k]*dc[k] for k in ids],dtype=object)
        ni=w[j]*S-W;nj=W-w[i]*S
        ok=np.asarray((abs(ni)<=dc[i]*diff)&(abs(nj)<=dc[j]*diff),bool)
        if not ok.any():continue
        b=np.zeros((int(ok.sum()),n));b[:,ids]=signs[ok]*cap[ids]
        b[:,i]=np.asarray([int(x)/(den*diff) for x in ni[ok]])
        b[:,j]=np.asarray([int(x)/(den*diff) for x in nj[ok]])
        rows.append(b);pairs.extend([(i,j)]*len(b))
    beta=np.vstack(rows);alpha=np.cumsum(beta,axis=1)[:,:-1]
    alpha[:,:act[0]]=0.;alpha[:,act[-1]:]=0.
    return {"alpha":alpha,"beta":beta,"pairs":np.asarray(pairs),"depth":t.copy(),"cap":cap.copy(),"active":act,"candidates":math.comb(m,2)*2**(m-3),"accepted":len(alpha),
            "max_depth_residual":float(np.max(abs(alpha@t))),"max_endpoint_residual":float(np.max(abs(beta.sum(axis=1)))),"max_cap_excess":float(max(0.,np.max(abs(beta)-cap)))}

def rate_extremum(Z,T,t,V,rho):
    Z=np.asarray(Z,float);T=np.asarray(T,float);t=np.asarray(t,float);rho=float(rho);a=V["alpha"]
    if Z.shape!=(T.shape[0],len(t)) or not np.array_equal(t,V["depth"]) or not np.isfinite(Z).all() or not np.isfinite(T).all() or not np.isfinite(rho) or rho<0:raise ValueError("invalid rate extrema")
    vals=np.concatenate([batch_upper(T,x@Z.T,rho) for x in np.array_split(a,max(1,(len(a)+4095)//4096))])
    ids=np.argsort(vals)[-min(8,len(vals)):][::-1];best=None
    for i in ids:
        r=solve_bounded(T,Z@a[i],rho)
        if best is None or (r["lower"],r["upper"])>(best[1]["lower"],best[1]["upper"]):best=(int(i),r)
    i,r=best
    allowance=64*np.finfo(float).eps*V["cap"].sum()*np.sqrt(len(t))*np.linalg.norm(Z,ord=2)
    upper=max(float(vals.max())+allowance,r["upper"]);lower=max(0.,r["lower"]-allowance)
    return {"alpha":a[i].copy(),"beta":V["beta"][i].copy(),"c":r["c"],"residual":r["residual"],"lower":lower,"upper":upper,"gap":upper-lower,
            "vertex_upper":float(vals.max()),"vertex_count":len(a),"vertex_index":i,"pair":V["pairs"][i].tolist(),"reconstruction_allowance":float(allowance),"depth_residual":float(t@a[i]),"TV":float(variation(a[i])),"maxabs":float(np.max(abs(a[i]))),"raw_norm":float(np.linalg.norm(Z@a[i])),"fit_upper":r["upper"],"fit_lower":r["lower"],"fit_gap":r["gap"],"c_norm":r["c_norm"]}

def integrate_opacity_jet(c,table,f,Y,rtol=2e-11,max_step=.015):
    table=np.asarray(table,float);f=np.asarray(f,float);s=c["system"]
    if not np.array_equal(table,s["table"]) or f.shape!=(len(table),) or not np.isfinite(f).all() or np.min(table[:,1])<=0:raise ValueError("source mismatch")
    Y=_initial(c,np.asarray(Y));n,p=Y.shape
    # Packed base, first derivative, second Taylor coefficient.
    z=np.zeros((n,3*p),complex);z[:,:p]=Y;delta=table[:,1]*f
    def rhs(t,flat):
        a=flat.reshape(n,3*p);b=s["rhs"](t,a)
        ratio=np.interp(t,table[:,0],delta)/np.interp(t,table[:,0],table[:,1])
        b[:,p:]+=ratio*collision_action(c,t,a[:,:2*p])
        return b.ravel()
    sol=solve_ivp(rhs,(0.,table[-1,0]),z.ravel(),method="DOP853",rtol=rtol,atol=rtol/100,max_step=max_step)
    if not sol.success or not np.isfinite(sol.y).all():raise RuntimeError(sol.message)
    end=sol.y[:,-1].reshape(n,3*p)
    return {"end":end[:,:p],"first":end[:,p:2*p],"second":end[:,2*p:],"nfev":int(sol.nfev),"max_endpoint_constraint":float(np.max(abs(s["constraint"](table[-1,0],end))))}
