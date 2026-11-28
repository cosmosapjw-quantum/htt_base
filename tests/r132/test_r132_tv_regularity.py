import numpy as np
from scipy.optimize import linprog
from common.tv_opacity_shapes import AnchoredHats,hat_matrix,variation,tv_vertices,tv_extremum
from common.bounded_nuisance import solve_bounded
def test_hat_nesting_and_weighted_interpolation():
    t=np.linspace(0,5,101);g=np.repeat(np.arange(5),[20,20,20,20,21]);tab=np.c_[t,1+.3*np.cos(t)]
    w=AnchoredHats(tab,g)
    assert w.F.shape==(101,15) and w.E.shape==(15,7)
    assert np.all(w.F[g==4]==0) and np.all(w.F[[0,w.indices[-1]]]==0)
    np.testing.assert_allclose(w.F@w.E,hat_matrix(t,w.knots[::2]),atol=2e-15)
    a=np.sin(np.arange(15));f=w.F@a;q=np.linspace(0,5,1001)
    rel=np.interp(q,t,tab[:,1]*f)/np.interp(q,t,tab[:,1])
    np.testing.assert_allclose(w.ratios(q)[:,:15]@a,rel,atol=1e-15)
    np.testing.assert_allclose(np.sum(abs(np.diff(f))),variation(a),atol=1e-14)
def test_triples_exact_and_support():
    rng=np.random.default_rng(132)
    for n in (2,4,7,15):
        t=rng.uniform(.001,4,n);V=tv_vertices(t,.06);a=V["alpha"]
        assert len(a)==(n+1)*n*(n-1)//6
        np.testing.assert_allclose(a@t,0,atol=1e-14)
        np.testing.assert_allclose(variation(a),.06,atol=1e-14)
        assert np.max(abs(a))<=.03+1e-14
        for _ in range(3):
            v=rng.normal(size=n);w=np.r_[np.cumsum(t[::-1])[::-1],0.];b=np.r_[np.cumsum(v[::-1])[::-1],0.]
            E=np.stack([np.ones(n+1),w]);r=linprog(-np.r_[b,-b],A_ub=np.ones((1,2*(n+1))),b_ub=[.06],A_eq=np.c_[E,-E],b_eq=[0.,0.],bounds=(0,None),method="highs")
            assert r.success
            np.testing.assert_allclose(np.max(abs(a@v)),-r.fun,atol=1e-12)
def test_global_tv():
    rng=np.random.default_rng(133);t=rng.uniform(.1,3,7);Z=rng.normal(size=(9,7));T=rng.normal(size=(9,4));V=tv_vertices(t,.06)
    for rho in (0.,.005,.05,1.):
        r=tv_extremum(Z,T,t,V,rho)
        actual=max(solve_bounded(T,Z@v,rho)["upper"] for v in V["alpha"])
        assert r["lower"]<=actual+1e-12<=r["upper"]+2e-12
        assert r["gap"]<1e-10
