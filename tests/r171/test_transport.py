import numpy as np
import pytest
from scipy.linalg import cho_factor,cho_solve
from scripts.r171.transport import (A_MAG,C_KMS,directions,stf,chi,response,weighted_fit,
    balanced_precision,profiled_template,predictive_scores,cid_folds,score_surface,
    gaussian_model_scores,contrast_calibration_radius)


def fixture(seed=171):
    r=np.random.default_rng(seed);n=r.normal(size=(72,3));n/=np.linalg.norm(n,axis=1)[:,None]
    z=r.uniform(.023,.05,len(n));X=np.column_stack((np.ones(len(n)),z-z.mean()))
    D=response(z,n,'endpoint');M=r.normal(size=(len(n),5))*.02
    C=np.diag(r.uniform(.01,.03,len(n)))+M@M.T
    return r,n,z,X,D,C


def test_response_sign_and_dimensional_lowz():
    z=np.array([1e-5]);n=np.array([[1.,0,0]])
    assert response(z,n,'cf4')[0,0]>0
    assert response(z,n,'endpoint')[0,0]<0
    assert np.isclose(response(z,n,'endpoint')[0,0],-A_MAG*300/(C_KMS*z[0]),rtol=2e-5)
    assert np.isclose(chi(z)[0],z[0],rtol=1e-5)


def test_stf_basis_is_frobenius_orthonormal_and_rotates():
    r,n,z,X,D,C=fixture();s=r.normal(size=5)
    T=np.array([[s[0]/np.sqrt(2)-s[1]/np.sqrt(6),s[2]/np.sqrt(2),s[3]/np.sqrt(2)],
        [s[2]/np.sqrt(2),-s[0]/np.sqrt(2)-s[1]/np.sqrt(6),s[4]/np.sqrt(2)],
        [s[3]/np.sqrt(2),s[4]/np.sqrt(2),2*s[1]/np.sqrt(6)]])
    assert abs(np.trace(T))<1e-14
    assert np.isclose(np.sum(T*T),s@s)
    assert np.allclose(stf(n)@s,np.einsum('bi,ij,bj->b',n,T,n),atol=1e-14)
    R,_=np.linalg.qr(r.normal(size=(3,3)))
    assert np.allclose(np.einsum('bi,ij,bj->b',n,T,n),np.einsum('bi,ij,bj->b',n@R.T,R@T@R.T,n@R.T))


def test_injection_recovery_and_weighted_covariance():
    r,n,z,X,D,C=fixture();v=np.diag(C);w=r.uniform(.1,2,len(z))/v
    b=np.arange(8)*.13-.4;y=X@np.array([3.,-2.])+D@b
    f=weighted_fit(y,X,D,v,w)
    assert np.allclose(f['beta'],b,atol=1e-10)
    eps=r.normal(size=(len(z),20000))*np.sqrt(v[:,None]);obs=f['amap']@eps
    assert np.allclose(np.diag(np.cov(obs)),np.diag(f['cov']),rtol=.04)


def test_balancing_matches_geometry_mass_and_not_precision_variance():
    cell=np.array([0,0,0,1,1]);v=np.array([1.,2,4,5,6]);w=balanced_precision(cell,v,{0:.2,1:.8})
    assert np.isclose(w[cell==0].sum(),.2)
    assert np.isclose(w[cell==1].sum(),.8)
    assert np.isclose(w[0]/w[1],2)


def test_fixed_template_in_full_nuisance_span():
    r,n,z,X,D,C=fixture();b=r.normal(size=8)
    q=profiled_template(r.normal(size=len(z)),C,np.column_stack((X,D)),D@b)
    assert q['status']=='in_nuisance_span'


def test_score_surface_equals_direct_schur_score():
    r,n,z,X,D,C=fixture();y=r.normal(size=len(z));b=r.normal(size=8)
    folds=cid_folds(np.arange(len(z)).astype(str),z,np.arange(len(z))//6)
    v=np.full(X.shape[1],25.);a,G=score_surface(y,C,X,v,D,folds)
    direct=predictive_scores(y,C,X,v,{'t':D@b},folds)['dependent_fivefold_sum']['cid5']['t']
    assert np.isclose(direct,a@b-.5*b@G@b,rtol=1e-10,atol=1e-9)


def test_conditional_scores_include_changed_logdet():
    r,n,z,X,D,C=fixture();y=r.normal(size=len(z));ids=np.arange(len(z)).astype(str)
    folds=cid_folds(ids,z,np.arange(len(z))//6)
    out=gaussian_model_scores(y,C,{'base':(X,np.ones(2)), 'same':(X,np.ones(2)),
        'larger':(X,np.ones(2)*2)},folds)
    assert out['same']['cid5']==0
    assert np.isfinite(out['larger']['cid5'])
    # Direct block log determinants independently verify one model's full score.
    from scipy.stats import multivariate_normal
    ss=[]
    for v in (1.,2.):
        S=C+v*X@X.T;total=0.
        for key,(tr,te) in folds.items():
            if not key.startswith('cid5_'):continue
            K=np.linalg.solve(S[np.ix_(tr,tr)],S[np.ix_(tr,te)]).T
            V=S[np.ix_(te,te)]-K@S[np.ix_(tr,te)]
            total+=multivariate_normal.logpdf(y[te],mean=K@y[tr],cov=V)
        ss.append(total)
    assert np.isclose(out['larger']['cid5'],ss[1]-ss[0],atol=1e-8)


def test_cid_splits_never_split_repeated_sources():
    c=np.repeat(np.arange(25).astype(str),2);z=np.repeat(np.linspace(.024,.06,25),2);pix=np.repeat(np.arange(25)//3,2)
    for tr,te in cid_folds(c,z,pix).values():assert not set(c[tr])&set(c[te])


def test_calibration_radius_has_exact_known_solution():
    I=np.eye(3);d=np.array([.2,-.4,.1]);cells=np.arange(3)
    r=contrast_calibration_radius(d,I,cells,I,cells)
    assert r['status']=='solved'
    assert np.isclose(r['radius_mag'],.2)
    assert r['max_abs_residual']<1e-12


def test_fail_closed_invalid_domain_and_rank():
    with pytest.raises(ValueError):chi(np.array([0.]))
    with pytest.raises(ValueError):response(np.array([.02]),np.array([[2.,0,0]]))
    with pytest.raises(ValueError):weighted_fit(np.ones(10),np.ones((10,1)),np.ones((10,1)),np.ones(10))


def test_nonlinear_cf4_endpoint_analytic_jacobian():
    from scripts.r171.followup import cf4_endpoint,cf4_endpoint_jacobian
    r,n,z,X,D,C=fixture();beta=r.normal(size=8)*.5
    numerical=np.column_stack([(cf4_endpoint(z,n,beta+np.eye(8)[j]*1e-5)-cf4_endpoint(z,n,beta-np.eye(8)[j]*1e-5))/2e-5 for j in range(8)])
    assert np.allclose(cf4_endpoint_jacobian(z,n,beta),numerical,atol=2e-9,rtol=2e-6)
    assert np.allclose(cf4_endpoint_jacobian(z,n,np.zeros(8)),response(z,n,'cf4'),atol=1e-12)


def test_nonzero_mean_conditional_density_and_uncertainty_limit():
    from scripts.r171.uncertainty import conditional_scores
    from scipy.stats import multivariate_normal
    r,n,z,X,D,C=fixture();y=r.normal(size=len(z));mean=D@r.normal(size=8)
    tr=np.arange(48);te=np.arange(48,len(z));fold={'single':(tr,te)}
    out=conditional_scores(y,C,mean,fold)['single']
    K=np.linalg.solve(C[np.ix_(tr,tr)],C[np.ix_(tr,te)]).T
    m=mean[te]+K@(y[tr]-mean[tr]);V=C[np.ix_(te,te)]-K@C[np.ix_(tr,te)]
    assert np.isclose(out,multivariate_normal.logpdf(y[te],mean=m,cov=V),atol=1e-9)
    zero=conditional_scores(y,C+D@np.zeros((8,8))@D.T,mean,fold)['single']
    assert zero==out
