import numpy as np,pytest
from scripts.r144.oracle import event,quad_event,guarded
@pytest.mark.parametrize("z",[0.,1e-8,.01,1.,10.,100.,1000.])
def test_balance(z):
    for eta in (1e-7,.001,.02):
        a,b,c=1.3,.2,.5;r0=r1=np.exp(-eta/2)
        n,m,u,v,w,ok=event(a,b,c,z,1.02,.98,18.,r0,r1)
        assert ok and min(n,m,u,v)>=0
        assert abs(a+b+c-n-z*m)<2e-12
        assert abs(a+b+c-v-z*u-w)<2e-12
        assert r1-1e-14<=v/n<=1+1e-14
        np.testing.assert_allclose([n,m,u,v,w],quad_event(a,b,c,z,1.02,.98,18.,r0,r1)[:5],atol=2e-12,rtol=2e-12)
def test_pure_pre():
    r0,r1=.999,.998
    n,m,u,v,w,ok=event(1,0,0,10,1,1,18,r0,r1)
    assert ok and v/n==pytest.approx(r1)
def test_guard():
    assert guarded(24.59,.999,.999)
    assert guarded(13.6001,.999,.999)
    assert not guarded(30.,.999,.999)
    n,m,u,v,w,ok=event(1,.2,.3,1,1,1,24.59,.999,.999)
    assert not ok and m==u and v==n*.999
def test_invalid():
    with pytest.raises(ValueError):event(1,0,0,-1,1,1,18,1,1)
