import numpy as np
from common.stage_clock_decomposition import stage_gap,clock_loss_fraction,clock_path,windowed_difference
from common.physical_memory_budget import build_context
from common.opacity_memory_kernel import NodalWindows
from common.fixed_tau_shapes import source_metrics
def test_unequal_stage_identity():
    h=np.array([1.,2.]);p=np.array([[1.,3.],[2.,5.],[4.,7.]]);g=np.array([[2.5,6.],[5.,8.]])
    d=stage_gap(h,p,g)
    np.testing.assert_allclose(d["gap"],h@g-h.sum()*(p[0]+p[-1])/2)
    np.testing.assert_allclose(d["gap"],d["geometry"]+d["rectangle"]+d["midpoint"])
def test_clock_tiny_and_exact_path():
    k=np.array([.1,1.,10.]);q=1e-9
    np.testing.assert_allclose(clock_loss_fraction(q,k),.5*q*q*k,rtol=1e-15)
    u=np.linspace(0,1,21);t=u;v=u**2;x=2*u**2
    r=clock_path(u,t,v,u,.9*t,x,np.linspace(0,.9,101))
    np.testing.assert_allclose(r["total"],r["chemistry"]+r["clock"],atol=2e-16)
    np.testing.assert_allclose(r["total"],r["alternate_chemistry"]+r["alternate_clock"],atol=2e-16)
    assert np.all(r["delta_u"]>=-1e-15)
def test_windowed_scalar_B():
    eta=np.linspace(0,.5,31);tab=np.c_[eta,np.full(len(eta),.9)]
    inp=dict(anchors={"duration":.5,"dust_fraction":.7,"omega_lambda_emit":.1,"n_h_emit_m3":1e8,"h_emit_s":1e-13},f_nu=.4,f_b=.157,table=tab,c_sigma=2e-20,k0=.1,a0=0.,m=0,L=8)
    c=build_context(**inp);s=c["system"];y=s["basis"][:,s["labels"].index("B")];inds=np.arange(6,25)
    # Piecewise window constant relative opacity: compare independent GL integral.
    d=np.full((len(inds),2),.9)*np.array([.03,1e-10])
    q=windowed_difference(c,tab,inds,d,y,rtol=1e-11)
    from scipy.integrate import quad
    tau=quad(lambda t:float(s["coeff"](t)[5]),eta[inds[0]],eta[inds[-1]],epsabs=1e-13)[0]
    for i,h in enumerate((.03,1e-10)):
        np.testing.assert_allclose(q["difference"][:,i],q["base"]*np.expm1(-h*tau),rtol=1e-9,atol=1e-17*h)
