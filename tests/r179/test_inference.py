"""Independent mathematical edge cases and source-interface checks for R179."""
import hashlib
import numpy as np
import pytest
from scipy.optimize import minimize
from scripts.r179.inference import (Metric,threshold,rank_p,region,maximum_norm,
                                     schur_minimum,coefficient_to_stf,distance_to_ellipsoid)
from scripts.r179.acquire import validate,FILES


def test_rank_rule_and_ties():
    t,k=threshold(np.arange(150.))
    assert (t,k)==(143.,144)
    assert rank_p(149.,np.arange(150.))==2/151
    assert rank_p(150.,np.arange(150.))==1/151
    assert rank_p(1.,np.ones(150))==1
    assert np.isinf(threshold([1.,2.],alpha=.01)[0])
    # Conditional on 151 exchangeable distinct scores, each possible held-out
    # observation is the new target once; precisely k ranks are admitted.
    scores=np.arange(151.)
    passes=[]
    for i in range(len(scores)):
        cal=np.delete(scores,i)
        passes.append(scores[i]<=threshold(cal)[0])
    assert sum(passes)==144


def test_joint_projection_schur_and_extra_unmodelled_mode():
    rng=np.random.default_rng(179)
    matrix=rng.normal(size=(24,24))
    cov=matrix@matrix.T+np.eye(24)
    metric=Metric(np.zeros(24),cov,np.linalg.cholesky(cov))
    y=rng.normal(size=24)
    A=np.r_[np.eye(12),np.zeros((12,12))]
    rr=region(metric,y,A,10.)
    direct=schur_minimum(metric,y,12)
    assert np.allclose(rr["center"],direct["center"],atol=1e-12)
    assert abs(rr["minimum_score"]-direct["minimum"])<1e-12
    A5=np.zeros((24,5));A5[:5]=np.eye(5)
    r5=region(metric,y,A5,10.)
    assert r5["minimum_score"]>rr["minimum_score"]
    check=minimize(lambda x:float(metric.score(y-A5@x)),np.zeros(5),method="BFGS",tol=1e-10)
    assert abs(check.fun-r5["minimum_score"])<1e-10


def test_rank_defect_not_finite_constraint():
    metric=Metric(np.zeros(3),np.eye(3),np.eye(3))
    A=np.array([[1.,0.],[0.,0.],[0.,0.]])
    rr=region(metric,np.array([1.,2.,3.]),A,14.)
    assert not rr["empty"] and rr["rank"]==1
    assert rr["covariance_shape"] is None
    assert np.allclose(A@rr["null_basis"],0)
    assert region(metric,np.array([1.,2.,3.]),A,12.)["empty"]


@pytest.mark.parametrize("center,shape,budget",[
    (np.array([1.,2.]),np.diag([1.,4.]),3.),
    (np.zeros(2),np.diag([1.,4.]),3.),
    (np.array([.1,0.]),np.diag([1.,4.]),3.),
    (np.array([1.,2.]),np.diag([1.,4.]),0.),
])
def test_radius_certificate_and_dense_circle(center,shape,budget):
    r=maximum_norm(center,shape,budget)
    assert abs(r["duality_gap"])<1e-8
    if budget:
        assert abs(r["boundary_norm_squared"]-1)<1e-10
        angle=np.linspace(0,2*np.pi,20001)
        points=center[:,None]+np.linalg.cholesky(budget*shape)@np.array([np.cos(angle),np.sin(angle)])
        brute=np.max(np.linalg.norm(points,axis=0))
        assert r["radius"]>=brute-1e-9
        assert r["radius"]-brute<1e-6
    else:
        assert r["radius"]==np.linalg.norm(center)


def test_minimum_systematic_budget_kkt():
    shape=np.array([[.5,.1],[.1,1.]])
    y=np.array([4.,-2.])
    r=distance_to_ellipsoid(y,shape,2.)
    e=r["compatible_vector"]
    assert abs(e@np.linalg.solve(shape,e)-2.)<1e-10
    assert np.allclose(y-e,r["lagrange_multiplier"]*np.linalg.solve(shape,e))
    assert distance_to_ellipsoid(np.zeros(2),shape,2.)["distance"]==0


@pytest.mark.parametrize("scale",[1e-8,1e-6,1.,1e6])
def test_change_of_temperature_units(scale):
    center=np.array([1.,2.]);shape=np.diag([1.,4.])
    base=maximum_norm(center,shape,3.)
    changed=maximum_norm(center*scale,shape*scale**2,3.)
    assert np.isclose(changed["radius"]/scale,base["radius"],rtol=1e-12)
    assert abs(changed["boundary_norm_squared"]-1)<1e-12
    near=distance_to_ellipsoid(np.array([4.,-2.]),shape,2.)
    rescaled=distance_to_ellipsoid(np.array([4.,-2.])*scale,shape*scale**2,2.)
    assert np.isclose(near["distance"],rescaled["distance"]/scale,rtol=1e-12)


def test_stf_signed_physical_synthesis_matches_original_carrier():
    from scripts.r177.radiation_views import sphere_grid,signed_design
    n,w=sphere_grid(20,40)
    design=signed_design(n)
    q=np.array([1.,-2.,3.,-.4,.9])
    B=coefficient_to_stf(q)
    physical=-2725500*np.einsum("ij,jk,ik->i",n,B,n)
    assert np.max(abs(physical-design[:,:5]@q))<1e-12
    assert abs(np.trace(B))<1e-20
    assert np.isclose(np.sum(B*B),15/(8*np.pi)*np.sum(q*q)/2725500**2)
    # Odd octupole under paired quadrature gives exactly half the sky.
    assert abs(w@((design[:,5:12]@np.arange(1.,8.))>0)-.5)<1e-12


def test_zero_quadrupole_occupancy_ray():
    from scripts.r177.radiation_views import sphere_grid,signed_design
    from scripts.r179.run_analysis import occupancy
    n,w=sphere_grid(64,128)
    Y=signed_design(n)
    v=np.zeros(12);v[3:5]=[np.cos(.274),np.sin(.274)]
    assert abs(occupancy(v,Y,w)[0]-.5)<1e-12
    x=np.arange(1.,13.)
    assert abs(occupancy(x-1e6*v,Y,w)[0]-.5)<.002


def test_pinned_download_fail_closed():
    b=b"trusted bounded fixture"
    h=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
    assert validate(b,len(b),h)==hashlib.sha256(b).hexdigest()
    with pytest.raises(ValueError):validate(b+b"x",len(b),h)
    with pytest.raises(ValueError):validate(b,len(b),"0"*40)
    assert sum(row[1] for row in FILES.values())==3957120
