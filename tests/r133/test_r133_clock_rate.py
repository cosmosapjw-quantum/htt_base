import numpy as np
from scipy.optimize import linprog
from common.tv_opacity_shapes import AnchoredHats,variation
from common.clock_rate_opacity import slope_geometry,rate_vertices,rate_extremum,actual_cell_slopes,integrate_opacity_jet
from common.bounded_nuisance import solve_bounded
from common.physical_memory_budget import build_context
from common.opacity_memory_kernel import NodalWindows,solve_state
from common.fixed_tau_shapes import perturb_nodes,source_metrics

def test_slope_geometry_and_endpoint_derivative():
    t=np.linspace(0,5,101);g=np.repeat(np.arange(5),[20,20,20,20,21]);tab=np.c_[t,1+.3*np.cos(t)];w=AnchoredHats(tab,g)
    geo=slope_geometry(w)
    assert geo["uniform"].sum()<=.06 and geo["epoch"].sum()<=.06
    a=np.sin(np.arange(15));b=np.diff(np.r_[0.,a,0.])
    act=actual_cell_slopes(tab,w.F@a)
    for k,(i,j) in enumerate(zip(w.indices[:-1],w.indices[1:])):
        np.testing.assert_allclose(act[i:j].max(),abs(b[k])*geo["K"][k]/np.diff(w.knots)[k],rtol=1e-13)
def test_exact_vertices_and_support():
    rng=np.random.default_rng(133)
    for n in (3,5,8):
        t=rng.uniform(.001,4,n-1);cap=rng.uniform(.001,.01,n);w=np.r_[np.cumsum(t[::-1])[::-1],0.];V=rate_vertices(t,cap,np.arange(n));A=np.stack([np.ones(n),w])
        assert V["candidates"]==n*(n-1)//2*2**(n-3)
        np.testing.assert_allclose(V["beta"]@A.T,0,atol=1e-13)
        assert np.all(abs(V["beta"])<=cap+1e-14)
        for _ in range(3):
            a=rng.normal(size=n-1);s=np.r_[np.cumsum(a[::-1])[::-1],0.]
            r=linprog(-s,A_eq=A,b_eq=[0,0],bounds=list(zip(-cap,cap)),method="highs")
            assert r.success;np.testing.assert_allclose(np.max(abs(V["alpha"]@a)),-r.fun,atol=1e-12)
    V=rate_vertices(np.ones(5),np.ones(6)*.01,[1,2,3]);assert np.all(V["beta"][:,[0,4,5]]==0)
def test_extremum():
    rng=np.random.default_rng(134);t=rng.uniform(.1,3,5);cap=np.full(6,.01);Z=rng.normal(size=(8,5));T=rng.normal(size=(8,4));V=rate_vertices(t,cap,np.arange(6))
    for rho in (0.,.005,.05,1.):
        r=rate_extremum(Z,T,t,V,rho)
        d=max(solve_bounded(T,Z@a,rho)["upper"] for a in V["alpha"])
        assert r["lower"]<=d+1e-12<=r["upper"]+2e-12 and r["gap"]<1e-10
def test_second_coefficient_scalar_B():
    t=np.linspace(0,.5,31);tab=np.c_[t,np.full(len(t),.9)]
    inp=dict(anchors={"duration":.5,"dust_fraction":.7,"omega_lambda_emit":.1,"n_h_emit_m3":1e8,"h_emit_s":1e-13},f_nu=.4,f_b=.157,table=tab,c_sigma=2e-20,k0=.1,a0=0.,m=0,L=8)
    c=build_context(**inp);s=c["system"];y=s["basis"][:,s["labels"].index("B")];f=np.full(len(t),.03)
    r=integrate_opacity_jet(c,tab,f,y[:,None],rtol=1e-11)
    w=NodalWindows(tab,np.repeat(np.arange(5),[6,6,6,6,7]));tau=source_metrics(c,w)["tau"];d=.03*tau
    np.testing.assert_allclose(r["first"][:,0],-d*r["end"][:,0],rtol=1e-9,atol=1e-12)
    np.testing.assert_allclose(r["second"][:,0],d*d/2*r["end"][:,0],rtol=1e-9,atol=1e-12)
