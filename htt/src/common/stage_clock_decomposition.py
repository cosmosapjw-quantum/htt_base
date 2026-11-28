"""Stage/snapshot event budgets, matched clocks and conditional collision transfer."""
import numpy as np
from scipy.integrate import solve_ivp
from common.physical_memory_budget import collision_action
from common.opacity_memory_kernel import _initial

def stage_gap(h,p,g):
    h=np.asarray(h,float);p=np.asarray(p,float);g=np.asarray(g,float)
    if h.shape!=(2,) or p.shape[0]!=3 or g.shape!=(2,*p.shape[1:]) or min(h)<=0:raise ValueError("invalid two half-step layout")
    M=h.sum()*(p[0]+p[2])/2
    T=(h[0]*(p[0]+p[1])+h[1]*(p[1]+p[2]))/2
    R=h[0]*p[1]+h[1]*p[2]
    P=h[0]*g[0]+h[1]*g[1]
    return {"ledger":P,"macro_trapezoid":M,"geometry":P-R,"rectangle":R-T,"midpoint":T-M,"gap":P-M}

def clock_loss_fraction(q,K):
    v=q*q*np.asarray(K,float)
    if np.min(v)<0 or not np.isfinite(v).all():raise ValueError("invalid clock")
    h=np.sqrt(1+v)
    return v/(h*(1+h))

def clock_path(u0,t0,x0,uq,tq,xq,t):
    u0,t0,x0,uq,tq,xq,t=[np.asarray(v,float) for v in (u0,t0,x0,uq,tq,xq,t)]
    if min(np.diff(u0))<=0 or min(np.diff(uq))<=0 or min(np.diff(t0))<=0 or min(np.diff(tq))<=0 or min(t)<max(t0[0],tq[0]) or max(t)>min(t0[-1],tq[-1]):raise ValueError("clock outside common domain")
    a=np.interp(t,t0,u0);b=np.interp(t,tq,uq)
    if min(a)<max(u0[0],uq[0])-1e-14 or max(b)>min(u0[-1],uq[-1])+1e-14:raise ValueError("scale outside common domain")
    def I(u,x,v):
        if x.ndim==1:return np.interp(v,u,x)
        return np.column_stack([np.interp(v,u,x[:,i]) for i in range(x.shape[1])])
    f0=I(u0,x0,a);fq=I(uq,xq,b);m=I(u0,x0,b);n=I(uq,xq,a)
    return {"u0":a,"uq":b,"delta_u":b-a,"total":fq-f0,"chemistry":fq-m,"clock":m-f0,"alternate_chemistry":n-f0,"alternate_clock":fq-n}

def windowed_difference(c,table,inds,delta,Y,rtol=2e-11,max_step=.015):
    """Exactly zero collision intervention outside a contiguous source interval.
    No interpolation ramp to adjacent REC/tail nodes. Split at both endpoints.
    Fixed background A0, not a solution of varying metric or source kinetics.
    """
    tab=np.asarray(table,float);ids=np.asarray(inds,int);D=np.asarray(delta,float);s=c["system"]
    if not np.array_equal(tab,s["table"]) or D.ndim!=2 or D.shape[0]!=len(ids) or len(ids)<2 or np.any(np.diff(ids)!=1) or ids[0]<0 or ids[-1]>=len(tab) or not np.isfinite(D).all() or np.min(tab[:,1])<=0 or np.min(tab[ids,1,None]+D)<=0:raise ValueError("invalid window")
    y=_initial(c,np.asarray(Y).reshape(-1,1))[:,0];n=len(y);p=D.shape[1]
    a=np.max(abs(D/tab[ids,1,None]),axis=0);safe=np.where(a>0,a,1.);ds=D/safe
    z=np.zeros((n,p+1),complex);z[:,0]=y
    intervals=[(0.,tab[ids[0],0],False),(tab[ids[0],0],tab[ids[-1],0],True),(tab[ids[-1],0],tab[-1,0],False)]
    nfev=0;xs=tab[ids,0]
    for lo,hi,active in intervals:
        if hi<=lo:continue
        def rhs(t,flat):
            v=flat.reshape(n,p+1);b=s["rhs"](t,v)
            if active:
                xe=np.interp(t,tab[:,0],tab[:,1])
                f=np.array([np.interp(t,xs,ds[:,i])/xe for i in range(p)])
                b[:,1:]+=collision_action(c,t,v[:,[0]]+v[:,1:]*a)*f
            return b.ravel()
        sol=solve_ivp(rhs,(lo,hi),z.ravel(),method="DOP853",rtol=rtol,atol=rtol/100,max_step=max_step)
        if not sol.success or not np.isfinite(sol.y[:,-1]).all():raise RuntimeError(sol.message)
        nfev+=sol.nfev;z=sol.y[:,-1].reshape(n,p+1)
    return {"base":z[:,0],"difference":z[:,1:]*a,"scaled":z[:,1:],"amplitude":a,"nfev":nfev,"constraint":float(np.max(abs(s["constraint"](tab[-1,0],z))))}
