"""Exact R32 common-fibre geometry, in ordered-index Frobenius convention.

This module describes processed tensor information. No cosmological likelihood,
independent-map assumption, or causal interpretation is supplied here.
"""
from __future__ import annotations
import itertools
import numpy as np
from scipy.linalg import solve, cholesky


def _stf(a, rank):
    a=np.asarray(a,dtype=float)
    if a.shape[-rank:]!=(3,)*rank or not np.all(np.isfinite(a)):
        raise ValueError('finite STF tensor with spatial dimensions3 required')
    scale=float(np.max(np.abs(a))) if a.size else 0.
    if not a.size: raise ValueError('empty tensor input')
    tol=5e-11*max(scale,np.finfo(float).tiny)
    start=a.ndim-rank
    for i in range(start,a.ndim-1):
        if np.max(np.abs(a-np.swapaxes(a,i,i+1)))>tol:
            raise ValueError('tensor is not symmetric')
    if np.max(np.abs(np.trace(a,axis1=-1,axis2=-2)))>3*tol:
        raise ValueError('tensor is not tracefree')
    return a


def _unit_q(q):
    q=_stf(q,2)
    if q.shape!=(3,3):raise ValueError('one common reference quadrupole required')
    scale=float(np.max(np.abs(q)))
    if scale==0:raise ValueError('zero quadrupole has no rank3 reference projector')
    scaled=q/scale
    return scaled/np.linalg.norm(scaled)


def metric(q):
    q=_stf(q,2)
    if q.shape!=(3,3):raise ValueError('single quadrupole required')
    return np.sum(q*q)/3*np.eye(3)+.4*q@q


def adjoint(q,w):
    q=_stf(q,2); w=np.asarray(w,dtype=float)
    if q.shape!=(3,3) or w.shape[-1:]!=(3,) or not np.all(np.isfinite(w)):
        raise ValueError('finite3-vector(s) and one STF2 required')
    qw=np.einsum('ij,...j->...i',q,w); eye=np.eye(3)
    out=(np.einsum('...i,jk->...ijk',w,q)+np.einsum('...j,ik->...ijk',w,q)+np.einsum('...k,ij->...ijk',w,q))/3
    out-=2/15*(np.einsum('ij,...k->...ijk',eye,qw)+np.einsum('ik,...j->...ijk',eye,qw)+np.einsum('jk,...i->...ijk',eye,qw))
    return out


def mixed_operator(p,q):
    p=_stf(p,2);q=_stf(q,2)
    if p.shape!=(3,3) or q.shape!=(3,3):raise ValueError('two single STF2 tensors required')
    return np.sum(p*q)/3*np.eye(3)+2/3*q@p-4/15*p@q


def split(q,o):
    """Orthogonal visible/hidden tensors; normalize Q to avoid amplitude loss."""
    q=_unit_q(q);o=_stf(o,3)
    v=np.einsum('...ijk,jk->...i',o,q)
    w=solve(metric(q),v.reshape(-1,3).T,assume_a='pos').T.reshape(v.shape)
    visible=adjoint(q,w)
    return visible,o-visible


def _frame(q):
    q=_unit_q(q); L=cholesky(metric(q),lower=True)
    return adjoint(q,solve(L,np.eye(3),assume_a='gen')).reshape(3,27).T


def projector_distance(p,q):
    """Largest sine principal angle, computed without 1-sigma_min**2 cancellation."""
    a,b=_frame(p),_frame(q)
    return float(np.linalg.norm(a-b@(b.T@a),2))


def scatter(q,os,weights=None):
    os=_stf(os,3)
    if os.ndim!=4:raise ValueError('stack of product STF3 tensors required')
    m=len(os)
    w=np.full(m,1/m) if weights is None else np.asarray(weights,dtype=float)
    if w.shape!=(m,) or not np.all(np.isfinite(w)) or np.any(w<0) or not np.isclose(w.sum(),1.,rtol=0,atol=1e-12):
        raise ValueError('nonnegative fixed weights summing to1 required')
    # Subtract an actual row first to make exactly identical products exactly zero.
    delta=os-os[0];center=delta-np.einsum('a,aijk->ijk',w,delta)
    visible,hidden=split(q,center)
    total=float(np.einsum('a,aijk,aijk',w,center,center))
    sv=float(np.einsum('a,aijk,aijk',w,visible,visible))
    sh=float(np.einsum('a,aijk,aijk',w,hidden,hidden))
    flat=os.reshape(m,27);pv,kh=split(q,os)
    gram=flat@flat.T; vg=pv.reshape(m,27)@pv.reshape(m,27).T;kg=kh.reshape(m,27)@kh.reshape(m,27).T
    return {'total':total,'visible':sv,'hidden':sh,'hidden_fraction':sh/total if total>0 else None,
            'gram':gram,'visible_gram':vg,'hidden_gram':kg,'hidden_eigenvalues':np.linalg.eigvalsh(kg),
            'closure_relative':float(np.linalg.norm(gram-vg-kg)/max(np.linalg.norm(gram),np.finfo(float).tiny))}


def gram_completion(q,v,s,rtol=1e-10):
    """Floating feasibility diagnostic; no PSD repair or interval certification."""
    _unit_q(q);v=np.asarray(v,float);s=np.asarray(s,float)
    if v.ndim!=2 or v.shape[1]!=3 or s.shape!=(len(v),len(v)) or not np.all(np.isfinite(v)) or not np.all(np.isfinite(s)):
        raise ValueError('finite m×3 contractions and symmetric m×m Gram required')
    if not np.allclose(s,s.T,rtol=rtol,atol=rtol*max(np.max(abs(s)),np.finfo(float).tiny)):
        raise ValueError('Gram must be symmetric')
    if not np.isfinite(rtol) or rtol<=0:raise ValueError('positive finite numerical tolerance required')
    qscale=float(np.max(np.abs(q)));qn=np.asarray(q)/qscale;vn=v/qscale
    b=vn@solve(metric(qn),vn.T,assume_a='pos'); e=(s+s.T)/2-b
    eigen=np.linalg.eigvalsh(e);scale=max(np.linalg.norm(s,2),np.linalg.norm(b,2),np.finfo(float).tiny);tol=rtol*scale
    rank=int(np.count_nonzero(eigen>tol))
    return {'feasible':bool(eigen.min()>=-tol and rank<=4),'residual_gram':e,
            'eigenvalues':eigen,'positive_rank':rank,'tolerance':tol}


def chirality(q,o):
    """R32 bounded dimensionless chi; undefined at zero Q or O."""
    q=_unit_q(q);o=_stf(o,3)
    if o.shape!=(3,3,3):raise ValueError('single octupole required')
    scale=float(np.max(np.abs(o)))
    if scale==0:return None
    o=o/scale;o=o/np.linalg.norm(o)
    v=np.einsum('ijk,jk->i',o,q)
    return float(135/(4*np.sqrt(2))*np.linalg.det(np.stack([v,q@v,q@q@v],axis=1)))


def power_tensor(tensor):
    """Normalized angular momentum dispersion tensor from SO3 generators.

    This is a conventional full-multipole baseline, not the new fibre statistic.
    """
    tensor=np.asarray(tensor,float);rank=tensor.ndim
    if rank not in (2,3):raise ValueError('rank2 or rank3 required')
    tensor=_stf(tensor,rank);norm=np.linalg.norm(tensor)
    if norm==0:raise ValueError('zero multipole has no normalized power tensor')
    tensor=tensor/norm; gs=np.zeros((3,3,3))
    gs[0,2,1]=gs[1,0,2]=gs[2,1,0]=1
    gs[0,1,2]=gs[1,2,0]=gs[2,0,1]=-1
    deriv=[]
    for g in gs:
        d=np.zeros_like(tensor)
        for axis in range(rank):d+=np.moveaxis(np.tensordot(g,tensor,axes=(1,axis)),0,axis)
        deriv.append(d.ravel())
    d=np.asarray(deriv);a=d@d.T
    return a/np.trace(a)
