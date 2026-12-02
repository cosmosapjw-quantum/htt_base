"""Small response-space calculations for fixed, positive-definite Gaussian experiments."""
import numpy as np
from scipy.linalg import cholesky, solve_triangular
from scipy.optimize import brentq

def whiten(cov, values):
    return solve_triangular(cholesky(cov,lower=True),values,lower=True)

def nuisance_basis(h, full=False):
    scale = np.linalg.norm(h,axis=0)
    nonzero = scale > 0
    u, s, _ = np.linalg.svd(h[:,nonzero]/scale[nonzero],full_matrices=full)
    rank = int(np.sum(s > (s[0] if s.size else 1)*max(h.shape)*np.finfo(float).eps))
    return u[:,rank:] if full else u[:,:rank]

def fit_full(x,y):
    u,s,vt = np.linalg.svd(x,full_matrices=False)
    if s.size != x.shape[1] or s[-1] <= s[0]*max(x.shape)*np.finfo(float).eps:
        raise ValueError('target design is rank deficient')
    inv = vt.T/s
    coef = inv @ (u.T @ y)
    return coef, inv@inv.T, float(np.linalg.norm(y-x@coef)**2)

def extreme_radius(delta, cov, r):
    """Max Euclidean norm in delta+sqrt(cov)*ball(r), including the hard case."""
    delta = np.asarray(delta,dtype=float)
    v,V = np.linalg.eigh(cov)
    if v[0]<=0 or r<=0 or not np.isfinite(r):
        raise ValueError('positive definite covariance and positive finite radius required')
    a = np.sqrt(v)*(V.T@delta)
    # Use the multiplier shift h=lambda-vmax to avoid cancellation near a pole.
    gaps = v[-1]-v
    top = gaps <= 8*np.finfo(float).eps*v[-1]
    u = np.zeros_like(v)
    u[~top] = a[~top]/gaps[~top]
    atop = np.linalg.norm(a[top])
    if atop == 0 and np.linalg.norm(u)<=r:
        u[np.flatnonzero(top)[-1]] = np.sqrt(max(0,r*r-u@u))
        shift=0.
    else:
        def length(h):
            if h==0 and atop>0: return np.inf
            den = h+gaps
            return np.linalg.norm(np.divide(a,den,out=np.zeros_like(a),where=den!=0))-r
        hi=max(float(np.linalg.norm(a))/r,np.finfo(float).tiny)
        while length(hi)>0: hi*=2
        shift=brentq(length,0,hi,xtol=np.nextafter(0.,1.),rtol=1e-14,maxiter=1200)
        u=np.divide(a,shift+gaps,out=np.zeros_like(a),where=shift+gaps!=0)
    witness=delta+V@(np.sqrt(v)*u)
    value=float(witness@witness)
    dual=float(delta@delta+(v[-1]+shift)*r*r+a@u)
    return dict(upper_mag=float(np.sqrt(value)),witness_mag=witness.tolist(),
                duality_gap_mag2=dual-value,whitened_radius=float(np.linalg.norm(u)),
                multiplier_mag2=float(v[-1]+shift))

def score(white_y,white_D,tau):
    if not np.isfinite(tau) or tau<=0: raise ValueError('positive finite prior width required')
    g=white_D.T@white_y
    L=cholesky(np.eye(len(g))+(tau*white_D).T@(tau*white_D),lower=True)
    shift=solve_triangular(L,tau*g,lower=True)
    return float(.5*shift@shift-np.log(L.diagonal()).sum())
