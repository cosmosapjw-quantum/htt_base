"""Convex norm-constrained signed response fitting, physical whitened IC.

The dual certificate is for the original finite matrix, also when a spectral
cutoff is requested. Numerical model discrepancies are not continuum bounds.
"""
import numpy as np
from scipy.optimize import brentq

def solve_bounded(T,b,rho,cutoff=0.):
    T=np.asarray(T);b=np.asarray(b)
    if not np.isrealobj(T) or not np.isrealobj(b):raise ValueError("real coordinates required")
    T=np.asarray(T,float);b=np.asarray(b,float);rho=float(rho);cutoff=float(cutoff)
    if T.ndim!=2 or b.shape!=(T.shape[0],) or min(T.shape)<1 or not np.isfinite(T).all() or not np.isfinite(b).all() or not np.isfinite([rho,cutoff]).all() or min(rho,cutoff)<0:raise ValueError("invalid bounded fit")
    u,s,vh=np.linalg.svd(T,full_matrices=False);scale=float(s[0]);floor=np.finfo(float).eps*max(T.shape)*scale
    keep=s>max(cutoff,floor);sv=s[keep];V=vh[keep].T;beta=u[:,keep].T@b
    c=np.zeros(T.shape[1]);mu=0.;active=False
    if rho>0 and len(sv):
        z=-beta/sv
        if np.linalg.norm(z)<=rho:
            c=V@z
        else:
            active=True
            # lambda=mu/scale^2, normalized singular values.
            ss=sv/scale;bb=beta/scale;g=ss*bb
            norm_at=lambda x:np.linalg.norm(g/(ss*ss+x))
            upper=float(np.linalg.norm(g)/rho)
            if upper<=0 or not np.isfinite(upper):raise ArithmeticError("secular bracket")
            # roundoff-safe upper end; exact norm decreases monotonically.
            while norm_at(upper)>rho:upper*=2
            lam=brentq(lambda x:norm_at(x)-rho,0.,upper,xtol=5e-324,rtol=1e-14,maxiter=256)
            c=-V@(g/(ss*ss+lam));mu=float(lam*scale*scale)
    cn=float(np.linalg.norm(c))
    if cn>rho:
        c*=rho/cn;cn=float(np.linalg.norm(c))
    if cn>rho+1e-14*max(1.,rho):raise ArithmeticError("infeasible")
    r=b+T@c;up=float(np.linalg.norm(r));q=r/up if up>0 else np.zeros_like(r)
    lo=float(max(0.,q@b-rho*np.linalg.norm(T.T@q)))
    if rho>0 and len(sv):
        # An alternative dual vector avoids cancellation in b+T c for a
        # small residual with ill-conditioned inactive compensation.
        Q=u[:,keep];z=b-Q@beta
        z-=Q@(Q.T@z);z-=Q@(Q.T@z)
        if mu>0:z+=Q@(beta*mu/(sv*sv+mu))
        nz=np.linalg.norm(z)
        if nz>0:
            q2=z/nz
            lo=max(lo,float(q2@b-rho*np.linalg.norm(T.T@q2)))
    # Near a zero residual, cancellation can make the chosen dual direction noisy.
    # Feasible c and any unit q still give a valid numerical certificate.
    lo=min(lo,up) if lo-up<=1e-13*(1+np.linalg.norm(b)) else lo
    if lo>up:raise ArithmeticError("dual lower exceeds feasible upper")
    return {"c":c,"residual":r,"upper":up,"lower":lo,"gap":up-lo,"mu":mu if rho>0 else None,
        "active":active,"radius":rho,"c_norm":cn,"cutoff":max(cutoff,floor),"rank_used":int(keep.sum()),
        "stationarity":float(np.linalg.norm(T.T@r+mu*c)) if rho>0 else None,
        "complementarity":float(abs(mu*(cn*cn-rho*rho))) if rho>0 else None}

def discrepancy_bound(T,b,U,d,rho):
    return float(np.linalg.norm(np.asarray(b)-np.asarray(d))+rho*np.linalg.norm(np.asarray(T)-np.asarray(U),ord=2))
