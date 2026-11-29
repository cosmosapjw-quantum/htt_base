import numpy as np,pytest
from scripts.r143.oracle import phi,ratio,slab,parts,quad_ratio
from scripts.r141.oracle import affine
@pytest.mark.parametrize("z",[0,1e-8,.01,1.,10.,100.,1000.])
def test_ratio(z):
    for e in [1e-5,.001,.01]:
        r=ratio(z,e)
        assert np.exp(-e)-1e-14<=r<=1+1e-14
        assert r==pytest.approx(quad_ratio(z,e),abs=1e-12)
@pytest.mark.parametrize("z",[0,1e-6,.2,3.,100.,1000.])
def test_slab(z):
    n,m=slab(1.3,.2,.5,z,1.02,.98)
    assert abs(2-n-z*m)<1e-12
    assert sum(parts(1.3,.2,.5,z,1.02,.98))==pytest.approx(n,abs=1e-14)
    e,g=slab(1.3,.35,.35,z,1.,1.)
    np.testing.assert_allclose([e,g],affine(1.3,.7,z),atol=1e-13,rtol=1e-13)
def test_invalid():
    with pytest.raises(ValueError):ratio(-1,.1)
    with pytest.raises(ValueError):ratio(1,-.1)
