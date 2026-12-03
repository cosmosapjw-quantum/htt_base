"""Behavioral falsifiers for R165 cross-data estimands; no external data download."""
import numpy as np
import pandas as pd
import pytest
from scipy.stats import multivariate_normal
from scripts.r165.radio_cross import spectral_contrast,unit,reciprocal_match,matrix
from scripts.r165.pantheon_cross import velocity_endpoint,folds,C_KMS
from scripts.r165.planck_cross import score,validate_pair
from scripts.r162.pantheon_flow import comoving
from scripts.r163.pantheon_window_optics import conditional_log_predictive
from scripts.r164.cf4_gp_w1tf_manticore import trilinear_cube

def test_radio_power_law_cancellation_and_common_units():
    nu=np.array([887.5,1367.5,1655.5,1400.])
    amp=np.array([10.,30.,500.]);alpha=np.array([-.9,-.2,.7])
    flux=amp[:,None]*(nu/1000.)**alpha[:,None]
    np.testing.assert_allclose(spectral_contrast(flux),0.,atol=2e-15)
    np.testing.assert_allclose(spectral_contrast(flux*1000.,nu/1000.),0.,atol=3e-15)

def test_radio_contrast_is_not_tautology():
    flux=np.full((2,4),100.);flux[0,1]*=np.exp(.02);flux[1,3]*=np.exp(.03)
    np.testing.assert_allclose(spectral_contrast(flux),[.02,-.03],atol=1e-15)
    with pytest.raises(ValueError):spectral_contrast(np.zeros((2,4)))

def test_radio_curvature_term():
    x=np.log(np.array([887.5,1367.5,1655.5,1400.])/1000.)
    k=np.array([-.4,.2,1.])
    flux=np.exp(4.-.7*x[None,:]+k[:,None]*x[None,:]**2/2)
    expected=k/2*(x[1]-x[3])*(x[1]+x[3]-x[2]-x[0])
    np.testing.assert_allclose(spectral_contrast(flux),expected,atol=2e-15)

def test_reciprocal_matching_rejects_many_to_one_and_ra_wrap():
    a=unit(np.array([359.9999,0.0002,100.]),np.zeros(3))
    b=unit(np.array([0.,100.0001,200.]),np.zeros(3))
    ix,separation,second,mutual=reciprocal_match(a,b)
    assert ix.tolist()==[0,0,1]
    assert mutual.tolist()==[True,False,True]
    np.testing.assert_allclose(separation,[.36,.72,.36],atol=1e-8)
    assert np.all(second>1000)
    with pytest.raises(ValueError):reciprocal_match(a*2,b)

def test_outer_controls_do_not_use_mid_or_nvss_flux():
    rng=np.random.default_rng(66);n=40
    d={"vec":unit(rng.uniform(0,360,n),rng.uniform(-30,30,n)),
       "logf":rng.normal(size=(n,4)),"beta":rng.normal(size=n),"ratio":np.exp(rng.normal(size=(n,4)))}
    keep=np.ones(n,dtype=bool)
    before=matrix(d,keep,"outer")
    d["logf"][:,[1,3]]+=rng.normal(size=(n,2))*5
    d["ratio"][:,[1,3]]*=np.exp(rng.normal(size=(n,2)))
    np.testing.assert_allclose(matrix(d,keep,"outer"),before,rtol=0,atol=0)

def test_velocity_endpoint_zero_sign_and_derivative():
    z=np.array([.024,.05,.09])
    zz,g=velocity_endpoint(z,np.zeros(3))
    np.testing.assert_allclose(zz,z,rtol=0,atol=8e-17)
    np.testing.assert_allclose(g,0.,atol=8e-15)
    _,gpos=velocity_endpoint(z,np.full(3,100.));assert np.all(gpos<0)
    eps=.01
    _,plus=velocity_endpoint(z,np.full(3,eps));_,minus=velocity_endpoint(z,np.full(3,-eps))
    expected=-5/np.log(10)*(1+z)/(C_KMS*np.sqrt(.3*(1+z)**3+.7)*comoving(z))
    np.testing.assert_allclose((plus-minus)/(2*eps),expected,rtol=2e-8,atol=1e-12)
    with pytest.raises(ValueError):velocity_endpoint(z,np.full(3,-C_KMS))

def test_constant_and_linear_cube_frame_interpolation():
    n=6;side=60.;nodes=(np.arange(n)+.5)*side/n-side/2
    x,y,z=np.meshgrid(nodes,nodes,nodes,indexing="ij")
    arr=np.stack([2*x+3*y-z,x-y+4*z,np.ones_like(x)*7])
    points=np.array([[1.,2.,3.],[-12.,4.,-3.],[10.,-6.,4.]])
    vals,ok=trilinear_cube(arr,points,side)
    expected=np.column_stack([2*points[:,0]+3*points[:,1]-points[:,2],
                              points[:,0]-points[:,1]+4*points[:,2],np.full(3,7.)])
    assert ok.all();np.testing.assert_allclose(vals,expected,atol=2e-14)
    _,ok=trilinear_cube(arr,np.array([[100.,0,0]]),side);assert not ok[0]

def test_gaussian_conditional_logscore_includes_cross_block():
    cov=np.array([[2.,.5,.4,.2],[.5,1.5,.7,.1],[.4,.7,1.7,.3],[.2,.1,.3,1.]])
    X=np.column_stack([np.ones(4),np.arange(4)/3.]);prior=np.array([.5,.2])
    y=np.array([.5,-.8,1.,-.2]);tr=np.array([0,2]);te=np.array([1,3])
    full=cov+(X*prior)@X.T
    expected=multivariate_normal.logpdf(y,cov=full)-multivariate_normal.logpdf(y[tr],cov=full[np.ix_(tr,tr)])
    actual=conditional_log_predictive(y,cov,X,prior,tr,te)
    assert abs(actual["log_predictive"]-expected)<1e-12

def test_cid_and_sky_folds_partition_exactly():
    n=30;cid=np.array([f"s{k//2}" for k in range(n)])
    d={"rows":pd.DataFrame({"CID":cid,"zHD":np.repeat(np.linspace(.025,.09,15),2),
          "RA":np.repeat(np.linspace(5,340,15),2),"DEC":np.repeat(np.linspace(-40,50,15),2)})}
    f=folds(d)
    for tr,te in f.values():assert not(set(cid[tr])&set(cid[te]))
    for family in ("cid5","sky5"):
        allte=np.concatenate([f[f"{family}_{k}"][1] for k in range(5)])
        assert sorted(allte.tolist())==list(range(n))

def _bundle(seed):
    rng=np.random.default_rng(seed);s=rng.normal(size=(300,15));n=rng.normal(size=(300,15))*.01
    return dict(indices=np.array([f"{i:05d}" for i in range(300)]),
                observed=np.zeros(15),signal=s,noise=n,paired=s+n)

def test_paired_id_and_linearity_guard():
    a,b=_bundle(2),_bundle(3);assert len(validate_pair(a,b))==300
    b["indices"][[0,1]]=b["indices"][[1,0]]
    with pytest.raises(ValueError):validate_pair(a,b)
    b=_bundle(3);b["indices"][1]=b["indices"][0]
    with pytest.raises(ValueError):validate_pair(a,b)
    b=_bundle(3);b["paired"][0,0]+=.001
    with pytest.raises(ValueError):validate_pair(a,b)

def test_common_signal_cancels_and_score_uses_only_training():
    rng=np.random.default_rng(10);common=rng.normal(size=(120,5))*100
    a=rng.normal(size=(120,5));b=rng.normal(size=(120,5))
    np.testing.assert_allclose((a+common)-(b+common),a-b,atol=6e-14)
    train=a[:60]-b[:60];test=a[60:]-b[60:]
    q,mu,cov=score(train,test)
    test2=test.copy();test2[1:]*=100
    q2,mu2,cov2=score(train,test2)
    np.testing.assert_array_equal(mu,mu2);np.testing.assert_array_equal(cov,cov2)
    assert q[0]==q2[0]
    with pytest.raises(ValueError):score(np.zeros((20,5)),test)
