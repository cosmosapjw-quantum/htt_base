import numpy as np
import pytest
from scripts.r173.transport import models,moments,add_moments,training_operator,fit,loss,noise_terms,Model


def fixture():
    rng=np.random.default_rng(173055)
    u=rng.normal(size=(120,4))*np.array([10.,3.,2.,50.])
    y=u@np.array([.1,.4,.5,.002])+rng.normal(size=120)
    return rng,u,y


@pytest.mark.parametrize('model',models(),ids=lambda x:x.name)
def test_direct_svd_predictions_and_losses(model):
    _,u,y=fixture();tr=np.arange(80);te=np.arange(80,120)
    a=moments(u[tr],y[tr]);b=moments(u[te],y[te]);op,diag=training_operator(u[tr],model)
    beta,w=fit(a,op,model)
    ref=np.linalg.lstsq(u[tr]@model.mixing,y[tr]-u[tr]@model.offset,rcond=None)[0]
    np.testing.assert_allclose(beta,ref,atol=1e-12,rtol=1e-11)
    np.testing.assert_allclose(loss(b,w),np.sum((y[te]-u[te]@w)**2),atol=2e-10,rtol=1e-11)
    assert diag['rank']==model.mixing.shape[1]


def test_noise_operator_primary_auxiliary_and_direct_perturbation():
    rng,u,y=fixture();n=rng.normal(size=120)+rng.normal()*np.linspace(-1,2,120)
    tr=np.arange(80);te=np.arange(80,120);model=models()[3]
    train=moments(u[tr],y[tr]);test=moments(u[te],y[te]);op,_=training_operator(u[tr],model)
    _,w=fit(train,op,model);nt={'g':u[tr].T@n[tr]};nh={'g':u[te].T@n[te],'y2':n[te]@n[te],'yn':y[te]@n[te]}
    result=noise_terms(test,nt,nh,op,model,w)
    bn=np.linalg.lstsq(u[tr]@model.mixing,n[tr],rcond=None)[0]
    pred=u[te]@model.mixing@bn;rn=n[te]-pred
    np.testing.assert_allclose(result['primary_bias'],n[te]@n[te]-2*n[te]@pred,atol=1e-10)
    np.testing.assert_allclose(result['auxiliary_bias'],rn@rn,atol=1e-10)
    np.testing.assert_allclose(result['auxiliary_bias']-result['primary_bias'],pred@pred,atol=1e-10)
    _,wp=fit(moments(u[tr],(y+n)[tr]),op,model)
    direct=loss(moments(u[te],(y+n)[te]),wp)-loss(test,w)
    np.testing.assert_allclose(result['plugin_loss_increment'],direct,atol=2e-10)


def test_cmb_preservation_and_stokes_basis_rotation():
    rng,u,y=fixture();p=u.reshape(60,2,4);v=y.reshape(60,2)
    ang=.73;rot=np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])
    ur=np.einsum('ij,pjk->pik',rot,p).reshape(120,4);yr=(v@rot.T).reshape(120)
    for model in models()[1:4]:
        op,_=training_operator(u,model);_,w=fit(moments(u,y),op,model)
        opr,_=training_operator(ur,model);_,wr=fit(moments(ur,yr),opr,model)
        np.testing.assert_allclose(w.sum(),1.,atol=2e-15)
        np.testing.assert_allclose(wr,w,atol=2e-12)
        # The same arbitrary common sky vector is preserved exactly.
        cmb=rng.normal(size=120)
        np.testing.assert_allclose((u+cmb[:,None])@w-u@w,cmb,atol=2e-14)


def test_rank_failure_is_not_silently_regularized():
    _,u,_=fixture();u[:,1]=u[:,0]
    with pytest.raises(ValueError,match='rank-deficient'):
        training_operator(u,models()[-1])


def test_nonfinite_and_empty_training_fail_closed():
    _,u,y=fixture();u[3,1]=np.nan
    with pytest.raises(ValueError,match='finite'):
        moments(u,y)
    with pytest.raises(ValueError,match='nonempty'):
        add_moments([])


def test_prediction_risk_trace_for_correlated_train_test_noise():
    rng,u,y=fixture();tr=np.arange(80);te=np.arange(80,120);model=models()[3]
    x=u@model.mixing;H=x[te]@np.linalg.pinv(x[tr])
    # Fixed nonlocal covariance with positive training/test cross-block.
    b=rng.normal(size=(120,5));cov=b@b.T/5+np.eye(120)
    nt=cov[np.ix_(tr,tr)];nh=cov[np.ix_(te,te)];nth=cov[np.ix_(tr,te)]
    full=np.trace(nh)+np.trace(H@nt@H.T)-2*np.trace(H@nth)
    primary=np.trace(nh)-2*np.trace(H@nth)
    assert abs(np.trace(H@nth))>1e-3
    np.testing.assert_allclose(full-primary,np.trace(H@nt@H.T),rtol=1e-13)
    # Direct rectangular residual operator, independent of sufficient-stat code.
    L=np.zeros((len(te),120));L[:,te]=np.eye(len(te));L[:,tr]=-H
    np.testing.assert_allclose(np.trace(L@cov@L.T),full,rtol=1e-13)
