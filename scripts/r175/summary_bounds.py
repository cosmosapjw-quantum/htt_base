"""Attained scatter bounds from contraction vectors and individual norms alone.

The mechanism is the established polygon-resultant inequality in the R32
four-dimensional kernel. This is not a new general probability inequality.
"""
import numpy as np
from scipy.linalg import solve
from scripts.r175.qo_fibre import metric,_unit_q


def reduced_scatter_bounds(q,v,norms,weights=None):
    _unit_q(q);v=np.asarray(v,float);norms=np.asarray(norms,float)
    if v.ndim!=2 or v.shape[1]!=3 or norms.shape!=(len(v),) or not np.all(np.isfinite(v)) or not np.all(np.isfinite(norms)) or np.any(norms<0):
        raise ValueError('finite contractions and nonnegative norms required')
    m=len(v)
    if m==0:raise ValueError('nonempty products required')
    w=np.full(m,1/m) if weights is None else np.asarray(weights,float)
    if w.shape!=(m,) or np.any(w<0) or not np.all(np.isfinite(w)) or not np.isclose(w.sum(),1,rtol=0,atol=1e-12):
        raise ValueError('fixed nonnegative weights summing to1 required')
    w=w/w.sum()
    scale=np.max(abs(q));qq=np.asarray(q)/scale;vv=v/scale
    inverse_v=solve(metric(qq),vv.T,assume_a='pos').T
    lift2=np.einsum('ai,ai->a',vv,inverse_v);norm2=norms**2
    if not np.all(np.isfinite(lift2)) or not np.all(np.isfinite(norm2)):
        raise FloatingPointError('squared input scale exceeds floating-point range')
    r2=norm2-lift2
    # Each row must be feasible on its own scale: a large unrelated product
    # cannot license clipping an impossible small/zero-norm product.
    tolerance=1e-11*np.maximum(np.maximum(norm2,lift2),np.finfo(float).tiny)
    if np.any(r2 < -tolerance):raise ValueError('individually infeasible contraction and norm')
    clipped=int(np.sum(r2<0));r=np.sqrt(np.maximum(r2,0));ell=w*r
    smin=max(2*np.max(ell)-np.sum(ell),0.);smax=float(ell.sum())
    # Center before applying the metric; subtracting second moments erases
    # small dispersion around a large common contraction.
    dv=(v-v[0])/scale;cv=dv-w@dv
    visible=float(np.einsum('a,ai,ai',w,cv,solve(metric(qq),cv.T,assume_a='pos').T))
    dr=r-r[0];cr=dr-w@dr
    lower=float(w@(cr*cr))
    hidden=np.array([lower,lower+(smax-smin)*(smax+smin)])
    return {'visible_scatter':visible,'hidden_scatter_bounds':hidden,'total_scatter_bounds':hidden+visible,
            'kernel_radii':r,'weighted_resultant_norm_bounds':[smin,smax],
            'roundoff_clipped_radius_count':clipped,'radius_feasibility_tolerances':tolerance,
            'claim':'attained deterministic bounds conditional on fixed Q, v, norms, weights; no sampling law'}
