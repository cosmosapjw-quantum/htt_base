import numpy as np
import pytest
from scripts.r165.radio_count_scatter import empirical_survival,outcome_metrics,feature_matrices

def test_empirical_survival_tail_ties_and_clip():
    p,e=empirical_survival(np.array([-1.,0.,0.,1.]),np.array([-3.,0.,1.,3.]))
    np.testing.assert_allclose(p,[1-e,.75,.25,e],rtol=0,atol=1e-15)
    with pytest.raises(ValueError):empirical_survival(np.array([np.nan,0.]),np.array([0.]))

def test_proper_scores_favor_better_binary_predictions():
    y=np.array([0.,1.,1.,0.])
    good=outcome_metrics(y,np.array([.1,.9,.9,.1]))
    weak=outcome_metrics(y,np.full(4,.5))
    assert good["brier"]<weak["brier"] and good["mean_log_score"]>weak["mean_log_score"]
    assert abs(good["predicted_count"]-2)<1e-15
    with pytest.raises(ValueError):outcome_metrics(y,np.ones(4))

def test_followup_features_are_target_flux_independent():
    from scripts.r165.radio_cross import unit
    rng=np.random.default_rng(4);n=40
    d={"vec":unit(rng.uniform(0,360,n),rng.uniform(-50,50,n)),"logf":rng.normal(size=(n,4)),
       "beta":rng.normal(size=n),"ratio":np.exp(rng.normal(size=(n,4)))}
    keep=np.ones(n,bool);_,before,_=feature_matrices(d,keep)
    d["logf"][:,[1,3]]+=100;d["ratio"][:,[1,3]]*=100
    _,after,_=feature_matrices(d,keep)
    for a,b in zip(before,after):np.testing.assert_array_equal(a,b)
