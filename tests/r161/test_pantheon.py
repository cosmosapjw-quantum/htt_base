import json
from pathlib import Path
import numpy as np
from numpy.testing import assert_allclose
from scipy.linalg import cholesky, block_diag
from scipy.stats import multivariate_normal
from scripts.r161.gaussian_response import extreme_radius, score, whiten, nuisance_basis
from scripts.r161.pantheon import forecast

def test_ellipsoid_hard_case_and_adjacent_eigenvalues():
    eps=np.finfo(float).eps
    cov=np.diag([1-4*eps,1.])
    for delta in (np.array([eps**2,0.]), np.zeros(2),np.array([.3,.0])):
        out=extreme_radius(delta,cov,1.)
        w=np.array(out['witness_mag'])-delta
        assert_allclose(w@np.linalg.solve(cov,w),1.,atol=1e-12)
        assert abs(out['duality_gap_mag2'])<1e-12
    answer=extreme_radius(np.array([.1,0.]),np.diag([1.,4.]),1.)
    assert_allclose(answer['upper_mag']**2,4+.01+.01/3)

def test_rotated_bound_mixed_coordinates():
    rng=np.random.default_rng(421)
    A=rng.normal(size=(5,5)); delta=rng.normal(size=5)
    C=A@A.T+.1*np.eye(5)
    Q=np.linalg.qr(rng.normal(size=(5,5)))[0]
    for r in (.5,3.327):
        a,b=extreme_radius(delta,C,r),extreme_radius(Q@delta,Q@C@Q.T,r)
        assert_allclose(a['upper_mag'],b['upper_mag'])
        assert_allclose(Q@a['witness_mag'],b['witness_mag'],rtol=1e-10,atol=2e-12)

def test_predictive_against_dense_gaussians_with_correlated_shells():
    rng=np.random.default_rng(2823)
    n=24; lo=np.arange(n)<12
    h=np.column_stack((np.ones(n),rng.normal(size=n)))
    d=rng.normal(size=(n,5)); y=rng.normal(size=n)
    a=rng.normal(size=(n,n)); c=a@a.T/n+.3*np.eye(n); tau=.3
    report=forecast(y,h,d,c,lo,(tau,))['scores'][0]
    qq=[nuisance_basis(h[i],full=True).T for i in (lo,~lo)]
    q=block_diag(*qq); v=q@y; cc=q@c@q.T
    common=q@d; split=block_diag(qq[0]@d[lo],qq[1]@d[~lo])
    def loglike(x,cov):return multivariate_normal.logpdf(x,cov=cov)
    for model,name in ((common,'common'),(split,'split')):
        alt=cc+tau*tau*(model@model.T)
        joint=loglike(v,alt)-loglike(v,cc)
        for idx,direction in ((slice(0,len(qq[0])),'high_given_low'),(slice(len(qq[0]),None),'low_given_high')):
            train=loglike(v[idx],alt[idx,idx])-loglike(v[idx],cc[idx,idx])
            assert_allclose(joint-train,report[f'{direction}_{name}_minus_null_nats'],atol=2e-12)

def test_published_pantheon_result():
    p=Path(__file__).resolve().parents[2]/'docs/research_program/observational_publication_20261015/R161_FRG_FIELD_INFERENCE_20261202/PANTHEON.json'
    d=json.loads(p.read_text())
    assert abs(d['ellipsoid95']['upper_mag']-.25331465)<1e-7
    assert d['ellipsoid95']['central_zero_included']
    assert 0<d['forecast']['cross_covariance_frobenius_mag2']
