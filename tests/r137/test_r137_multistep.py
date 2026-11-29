import numpy as np
import pytest
from common.threshold_spectral_remap import deposit
from common.multistep_spectral_owner import initial_representations, below_threshold_bounds, owner_budget

def test_same_moments_distinct_escape():
    e=np.array([13.6,14.6,24.59,54.42,100.]);n=np.array([[.25,.75,.1,.2,.3],[.5,.5,.3,.1,.1]])
    variants=initial_representations(e,n)
    g,c=variants["centroid_control"];g2,r=variants["centroid_reconstruct"]
    np.testing.assert_array_equal(g,g2)
    np.testing.assert_allclose(c.sum(1),r.sum(1),atol=1e-15)
    np.testing.assert_allclose(c@g,r@g,rtol=1e-15)
    assert np.all(c[:,0]>0) and np.all(r[:,0]==0)
    z=np.broadcast_to(.999*g,c.shape)
    assert deposit(g,z,c)["escape_N"]>deposit(g,z,r)["escape_N"]
def test_identity_and_degenerate_pair():
    e=np.array([13.6,14.,24.59,54.42,100.]);n=np.array([[1.,0,0,0,0],[0,0,1.,0,0]])
    v=initial_representations(e,n)
    for g,a in v.values():
        np.testing.assert_allclose(a.sum(1),n.sum(1))
        np.testing.assert_allclose(a@g,n@e)
    np.testing.assert_array_equal(v["native"][1],n)
    np.testing.assert_array_equal(v["centroid_control"][1],v["centroid_reconstruct"][1])
def test_bounds_and_invalid():
    assert below_threshold_bounds(0.,1.,.5,.75)==(0.,.5)
    assert below_threshold_bounds(0.,1.,.5,.25)==(.5,1.)
    with pytest.raises(ValueError):below_threshold_bounds(0,1,.5,1.1)
def test_owner_budget_exact():
    # Native cumulative ledger layout; H/He photo edges P0,P1,P2.
    l=np.zeros((2,24));l[1,0]=.2;l[1,2]=.05;l[1,4]=.01;l[1,18:21]=[.02,.02,.01]
    f=.08;x=np.array([[.2,.3,.1],[.22,.425,.225]])
    r=owner_budget(x,np.array([.1,.24]),l,f)
    assert max(r["max_species_abs"],r["max_charge_abs"],r["max_photon_abs"],r["max_absorption_abs"])<1e-15
