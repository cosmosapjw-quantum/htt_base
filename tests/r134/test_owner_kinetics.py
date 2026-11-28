import numpy as np
from scipy.integrate import solve_ivp
from common.owner_kinetic_bridge import charge,net_events,ledger_closure,point_rates,scaled_difference,depth_project
from common.physical_memory_budget import build_context
from common.opacity_memory_kernel import NodalWindows,solve_state
from common.fixed_tau_shapes import source_metrics

def test_chemical_and_photon_inventory():
    f=.08;x=np.array([[.2,.3,.1],[.25,.2,.15]])
    # per H net flux: H +.05, HeI->HeII -.004, HeII->HeIII +.004
    J=np.array([[0,0,0],[.05,-.004,.004]])
    P=np.maximum(J,0);R=np.maximum(-J,0);C=np.zeros_like(J);D=np.zeros(2)
    n=np.array([0.,.01]);absorb=P.sum(1);boundary=np.array([0.,.02]);source=n+absorb+boundary
    r=ledger_closure(x,f,P,C,R,D,n,source,absorb,boundary)
    assert max(r["max_species_abs"],r["max_charge_abs"],r["max_photon_abs"],r["max_absorption_abs"])<1e-15
    np.testing.assert_allclose(charge(x,f),[.24,.29],atol=1e-15)

def test_point_rates_units():
    x=np.array([[.2,.3,.1]]);f=.08;n=np.array([.5]);g=np.array([[1.,2.,3.]])*1e-12
    rates=np.array([[1.,2.,3.,4.,5.,6.,7.]])*1e-13
    P,C,R,D=point_rates(x,f,n,g,rates)
    np.testing.assert_allclose(P,[[.8e-12,.6*.08*2e-12,.3*.08*3e-12]])
    np.testing.assert_allclose(C,[[.5*.8e-13,.5*.6*.08*2e-13,.5*.3*.08*3e-13]])
    np.testing.assert_allclose(R,[[.5*.2*4e-13,.5*.3*.08*5e-13,.5*.1*.08*6e-13]])
    np.testing.assert_allclose(D,[.5*.3*.08*7e-13])

def test_scaled_difference_scalar_B_and_exact_tau():
    t=np.linspace(0,.5,31);tab=np.c_[t,np.full(len(t),.9)]
    inp=dict(anchors={"duration":.5,"dust_fraction":.7,"omega_lambda_emit":.1,"n_h_emit_m3":1e8,"h_emit_s":1e-13},f_nu=.4,f_b=.157,table=tab,c_sigma=2e-20,k0=.1,a0=0.,m=0,L=8)
    c=build_context(**inp);s=c["system"];y=s["basis"][:,s["labels"].index("B")]
    w=NodalWindows(tab,np.repeat(np.arange(5),[6,6,6,6,7]));q=source_metrics(c,w);tau=q["tau"]
    delta=tab[:,1,None]*np.array([[.03,1e-10]])
    r=scaled_difference(c,tab,delta,y,rtol=1e-11)
    for i,h in enumerate((.03,1e-10)):
        np.testing.assert_allclose(r["difference"][:,i],r["base"]*np.expm1(-h*tau),rtol=1e-9,atol=1e-17*h)
    f=np.sin(np.pi*t/t[-1]);f[[0,-1]]=0
    dp=depth_project(delta[:,0]*f, q["nodal"]/tab[:,1], f)
    assert abs((q["nodal"]/tab[:,1])@dp)<1e-14 and dp[0]==dp[-1]==0

def test_paired_difference_exact_tiny_odd():
    from common.owner_kinetic_bridge import paired_difference
    t=np.linspace(0,.5,31);tab=np.c_[t,np.full(len(t),.9)]
    inp=dict(anchors={"duration":.5,"dust_fraction":.7,"omega_lambda_emit":.1,"n_h_emit_m3":1e8,"h_emit_s":1e-13},f_nu=.4,f_b=.157,table=tab,c_sigma=2e-20,k0=.1,a0=0.,m=0,L=8)
    c=build_context(**inp);s=c["system"];y=s["basis"][:,s["labels"].index("B")]
    w=NodalWindows(tab,np.repeat(np.arange(5),[6,6,6,6,7]));tau=source_metrics(c,w)["tau"]
    e=np.full((len(t),1),.9*.03);o=np.full((len(t),1),.9*1e-10)
    r=paired_difference(c,tab,e,o,y,rtol=1e-11)
    # Stable closed form: odd = -y0 exp(-e*tau) sinh(o*tau).
    exp_e=np.exp(-.03*tau)
    expected_odd=-r["base"]*exp_e*np.sinh(1e-10*tau)
    expected_even=r["base"]*(np.expm1(-.03*tau)+exp_e*2*np.sinh(.5e-10*tau)**2)
    np.testing.assert_allclose(r["odd"][:,0],expected_odd,rtol=1e-9,atol=1e-22)
    np.testing.assert_allclose(r["even"][:,0],expected_even,rtol=1e-9,atol=1e-14)
