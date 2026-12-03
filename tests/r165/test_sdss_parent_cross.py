"""Falsifiers for grouped mock calibration, independent of the actual SDSS values."""
import numpy as np
import pytest
from scripts.r165.sdss_parent_cross import dependence,metric,rank

def test_parent_dependence_extremes_and_mean_variance_interpretation():
    rng=np.random.default_rng(144)
    common=rng.normal(size=(1200,1,3))
    exact=np.repeat(common,8,axis=1)
    d=dependence(exact,boot=12)
    assert abs(d["trace_design_effect"]-8)<1e-12
    assert abs(d["mean_effective_n_trace"]-1200)<1e-8
    # Exactly cancelling paired views yield zero grand-mean variance even though each marginal is nonzero.
    v=rng.normal(size=(1200,4,3));anti=np.concatenate([v,-v],axis=1)
    # Avoid effective-N division byzero: check the covariance mechanism directly through a small finite perturbation.
    anti+=rng.normal(size=anti.shape)*1e-3
    low=dependence(anti,boot=12)
    assert low["trace_design_effect"]<1e-5

def test_rank_ties_and_extremes():
    x=np.array([0.,1.,2.,2.])
    assert rank(x,3.)==[1,5]
    assert rank(x,2.)==[3,5]
    assert rank(x,-1.)==[5,5]

def test_frozen_training_metric_and_affine_invariance():
    rng=np.random.default_rng(1);train=rng.normal(size=(80,4));test=rng.normal(size=(30,4))
    q,mu,cov=metric(train,test)
    shift=np.array([2.,-4.,1.,7.]);A=rng.normal(size=(4,4))+np.eye(4)*4
    q2,_,_=metric(train@A+shift,test@A+shift)
    np.testing.assert_allclose(q,q2,rtol=2e-14,atol=2e-14)
    with pytest.raises(ValueError):metric(train[:4],test)
