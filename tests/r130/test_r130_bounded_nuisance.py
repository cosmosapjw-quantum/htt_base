import numpy as np
import pytest
from scipy.optimize import minimize
from common.bounded_nuisance import solve_bounded, discrepancy_bound

def test_scalar_exact_and_zero():
    for rho in (0.,.1,1.,2.,3.):
        r=solve_bounded([[2.]],[3.],rho)
        np.testing.assert_allclose(r["c"],[-min(1.5,rho)],atol=1e-13)
        assert r["gap"]<1e-12
    r=solve_bounded(np.zeros((3,2)),[1.,2.,3.],.1)
    np.testing.assert_array_equal(r["c"],[0.,0.])
    assert abs(r["upper"]-np.sqrt(14))<1e-14
    assert solve_bounded(np.ones((3,2)),np.zeros(3),.1)["upper"]==0

def test_rank_deficient_minimum_norm():
    T=np.array([[1.,1.,0.],[0.,0.,0.],[0.,0.,1e-12]])
    b=np.array([1.,.1,.2])
    r=solve_bounded(T,b,.2)
    assert r["active"] and np.linalg.norm(r["c"])<=.2+1e-14
    np.testing.assert_allclose(r["c"][0],r["c"][1],atol=1e-14)
    assert r["gap"]<1e-12

def test_dual_and_independent_optimizer():
    rng=np.random.default_rng(130);ok=0
    for _ in range(30):
        T=rng.normal(size=(7,4));b=rng.normal(size=7);rho=.3
        r=solve_bounded(T,b,rho)
        assert r["gap"]<2e-11
        assert r["stationarity"]<2e-10
        q=minimize(lambda c:.5*np.linalg.norm(b+T@c)**2,np.zeros(4),
          jac=lambda c:T.T@(b+T@c),constraints=[{"type":"ineq","fun":lambda c:rho**2-c@c,"jac":lambda c:-2*c}],method="SLSQP",options={"ftol":1e-11,"maxiter":300})
        if q.success:
            ok+=1
            np.testing.assert_allclose(r["upper"],np.linalg.norm(b+T@q.x),rtol=1e-8,atol=1e-8)
    assert ok>=15

def test_monotonic_and_perturbation():
    T=np.diag([1.,1e-6]);b=np.array([.1,.1]);vals=[solve_bounded(T,b,r)["upper"] for r in (0,.01,.1,.5,1.)]
    assert np.all(np.diff(vals)<=1e-13)
    for rho in (.01,.2):
        U=T+np.eye(2)*1e-5;d=b+1e-4
        r=solve_bounded(T,b,rho);s=solve_bounded(U,d,rho)
        assert abs(r["upper"]-s["upper"])<=discrepancy_bound(T,b,U,d,rho)+1e-13
    r=solve_bounded(T,b,.1,cutoff=1e-4)
    assert r["lower"]<=solve_bounded(T,b,.1)["upper"]+1e-13<=r["upper"]+1e-13

def test_invalid():
    with pytest.raises(ValueError):solve_bounded([[1.]],[1.],-1.)
    with pytest.raises(ValueError):solve_bounded([[1.]],[1.,2.],1.)

def test_cancellation_sensitive_source_dual():
    from scripts.r130.grid import prior,direction
    p,a,_,_=prior();key="VIIh_m2";pre=key+"_full"
    f,_=direction(p,a,key,"full","M_clock","raw")
    r=solve_bounded(a[pre+"_TL"],.001*(a[pre+"_ZL"]@f),.1)
    assert r["gap"]<2e-11
