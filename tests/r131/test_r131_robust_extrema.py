import numpy as np
from scipy.optimize import linprog
from common.bounded_nuisance import solve_bounded
from common.robust_opacity_extrema import vertices,support,global_extremum

def test_exact_boundary_and_symmetry():
    r=vertices(np.ones(4),.03)
    # Six vertices of the octahedral section; each has four free-index representations.
    assert r["candidates"]==16 and r["accepted"]==12
    a=r["alpha"];assert len(np.unique(np.vstack([a,-a]),axis=0))==6
    np.testing.assert_allclose(a@np.ones(4),0,atol=1e-16)

def test_support_exact_and_lp():
    a=np.array([1.,2.,-1.]);t=np.array([2.,3.,4.])
    s=support(a,t,1.)
    assert abs(s["value"]-3.5)<1e-14
    np.testing.assert_allclose(s["alpha"],[.5,1.,-1.])
    rng=np.random.default_rng(131)
    for _ in range(20):
        a=rng.normal(size=7);t=rng.uniform(.01,3,7);r=support(a,t,.03)
        lp=linprog(-a,A_eq=t[None,:],b_eq=[0.],bounds=[(-.03,.03)]*len(t),method="highs")
        assert lp.success
        np.testing.assert_allclose(r["value"],-lp.fun,atol=1e-12)
        assert abs(t@r["alpha"])<1e-12

def test_global_matches_all_scalar_solves():
    rng=np.random.default_rng(132)
    for _ in range(4):
        t=rng.uniform(.1,2,5);Z=rng.normal(size=(7,5));T=rng.normal(size=(7,3));V=vertices(t,.03)
        for rho in (0.,.005,.05,1.):
            s=global_extremum(Z,T,t,V,rho)
            exact=max(solve_bounded(T,Z@v,rho)["upper"] for v in V["alpha"])
            assert s["lower"]<=exact+1e-12<=s["upper"]+2e-12
            assert s["upper"]-s["lower"]<1e-10

def test_zero_and_exact_degeneracy():
    t=np.array([2.,1.]);V=vertices(t,.03);Z=np.array([[1.,0.]]);T=np.array([[1.]])
    r=global_extremum(Z,T,t,V,.1)
    assert r["upper"]<1e-12 and r["lower"]==0.
    r=global_extremum(np.zeros_like(Z),T,t,V,0.)
    assert r["upper"]==0.
