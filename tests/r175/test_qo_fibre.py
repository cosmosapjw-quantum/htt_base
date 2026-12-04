import itertools
import numpy as np
import pytest
from scipy.linalg import null_space
from scipy.spatial.transform import Rotation
from scripts.r175.qo_fibre import adjoint, metric, mixed_operator, split, scatter, gram_completion, projector_distance, chirality, power_tensor


def basis():
    cols=[]
    for multi in itertools.combinations_with_replacement(range(3),3):
        ix=set(itertools.permutations(multi)); t=np.zeros((3,3,3))
        for x in ix: t[x]=1/np.sqrt(len(ix))
        cols.append(t.ravel())
    b=np.stack(cols,axis=1)
    tr=np.stack([np.trace(b[:,j].reshape(3,3,3),axis1=0,axis2=1) for j in range(10)],axis=1)
    return (b@null_space(tr)).T.reshape(7,3,3,3)


def inputs(seed=175):
    r=np.random.default_rng(seed); q=r.normal(size=(3,3));q=(q+q.T)/2;q-=np.eye(3)*np.trace(q)/3
    o=np.einsum('ab,bijk->aijk',r.normal(size=(5,7)),basis())
    return q,o


def test_independent_operator_and_pythagoras():
    q,o=inputs(); b=basis();c=np.einsum('bijk,jk->ib',b,q)
    np.testing.assert_allclose(c@c.T,metric(q),rtol=1e-13,atol=1e-13)
    p,k=split(q,o)
    coefs=o.reshape(5,27)@b.reshape(7,27).T
    expected=np.einsum('ab,bijk->aijk',coefs@c.T@np.linalg.solve(c@c.T,c),b)
    np.testing.assert_allclose(p,expected,rtol=1e-12,atol=1e-12)
    np.testing.assert_allclose(np.einsum('aijk,jk->ai',k,q),0,atol=2e-13)
    s=scatter(q,o);assert abs(s['total']-s['visible']-s['hidden'])<1e-12
    v=np.einsum('aijk,jk->ai',o,q);S=o.reshape(5,-1)@o.reshape(5,-1).T
    assert gram_completion(q,v,S)['feasible']


def test_noncommuting_cross_operator():
    p,_=inputs(1);q,_=inputs(2);w=np.array([1.,-2.,3.])
    direct=np.einsum('ijk,jk->i',adjoint(q,w),p)
    np.testing.assert_allclose(direct,mixed_operator(p,q)@w,rtol=1e-13,atol=1e-13)
    np.testing.assert_allclose(mixed_operator(p,q).T,mixed_operator(q,p),atol=1e-13)


def test_rotation_scale_sign_and_repeated_spectrum():
    q,o=inputs();R=Rotation.from_rotvec([.2,-.5,.7]).as_matrix()
    qr=R@q@R.T;orr=np.einsum('ai,bj,ck,nijk->nabc',R,R,R,o)
    s=scatter(q,o);sr=scatter(qr,orr)
    assert abs(s['hidden_fraction']-sr['hidden_fraction'])<2e-13
    for scale in [-3.,1e-120,1e120]:
        np.testing.assert_allclose(split(q*scale,o)[0],split(q,o)[0],atol=2e-13)
    assert abs(chirality(q,o[0])-chirality(qr,orr[0]))<1e-13
    assert projector_distance(q,q)<2e-14
    qax=np.diag([1.,1.,-2.]); assert np.isfinite(scatter(qax,o)['hidden_fraction'])
    assert abs(chirality(qax,o[0]))<1e-13


def test_sharp_condition_and_reference_control():
    q=np.diag([1.,-.2,-.8]);assert abs(np.linalg.cond(metric(q))-5/3)<1e-14
    p,o=inputs();d=projector_distance(p,q)
    assert abs(scatter(p,o)['hidden_fraction']-scatter(q,o)['hidden_fraction'])<=d+1e-13
    delta=min(np.linalg.norm(p/np.linalg.norm(p)-q/np.linalg.norm(q)),np.linalg.norm(p/np.linalg.norm(p)+q/np.linalg.norm(q)))
    assert d<=min(1.,3/np.sqrt(5)*delta)+1e-13


def test_joint_obstructions():
    q=np.diag([-1.,0.,1.]); S=np.full((3,3),-.75);np.fill_diagonal(S,1.)
    assert not gram_completion(q,np.zeros((3,3)),S)['feasible']
    for i in range(3):
        ids=[j for j in range(3) if j!=i]
        assert gram_completion(q,np.zeros((2,3)),S[np.ix_(ids,ids)])['feasible']
    assert not gram_completion(q,np.zeros((5,3)),np.eye(5))['feasible']
    assert gram_completion(q,np.zeros((4,3)),np.eye(4))['feasible']


def test_identical_nonzero_chirality_can_hide_all_scatter():
    q=np.diag([-1.,0.,1.]);v=np.array([.1,.2,.3]); b=basis();c=np.einsum('bijk,jk->ib',b,q)
    n=null_space(c);U=null_space(np.ones((1,5)));simplex=np.sqrt(5/4)*U.T
    lift=adjoint(q,np.linalg.solve(metric(q),v));o=lift+np.einsum('ba,an,bijk->nijk',n,simplex,b)
    np.testing.assert_allclose(np.linalg.norm(o.reshape(5,-1),axis=1),np.sqrt(923/800),atol=1e-13)
    np.testing.assert_allclose([chirality(q,z) for z in o],chirality(q,o[0]),atol=1e-13)
    assert abs(scatter(q,o)['hidden_fraction']-1)<1e-13


def test_unavailable_and_invalid_inputs():
    q,o=inputs()
    assert scatter(q,np.repeat(o[:1],5,axis=0))['hidden_fraction'] is None
    for bad in [np.zeros((3,3)),np.eye(3),q+np.array([[0,1,0],[0,0,0],[0,0,0]]),q*np.nan]:
        with pytest.raises(ValueError):split(bad,o)
    with pytest.raises(ValueError):split(q,np.ones((3,3,3)))
    with pytest.raises(ValueError):scatter(q,o,weights=[1,1,1,1,-1])


def test_power_tensor_rotation():
    q,o=inputs();R=Rotation.from_rotvec([.4,.3,-.8]).as_matrix();orr=np.einsum('ai,bj,ck,ijk->abc',R,R,R,o[0])
    A=power_tensor(o[0]);Ar=power_tensor(orr)
    np.testing.assert_allclose(Ar,R@A@R.T,atol=2e-13)
    assert abs(np.trace(A)-1)<1e-14
