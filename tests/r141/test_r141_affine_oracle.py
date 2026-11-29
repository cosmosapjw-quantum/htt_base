import numpy as np,pytest
from scripts.r141.oracle import affine,direct_mean
@pytest.mark.parametrize("z",[0.,1e-12,1e-8,1e-4,.001,.1,1.,2.,10.,100.,1000.])
def test_balance(z):
    a,b=1.3,.7;n,m=affine(a,b,z)
    assert n>=0 and m>=0
    assert abs(a+b-n-z*m)<1e-12
    assert abs(m-direct_mean(a,b,z))<1e-12
def test_limits_and_birth():
    assert affine(2,4,0)==(6,4)
    n,m=affine(0,1,100)
    assert n>0 and m>0 and n<1
    assert affine(0,0,1000)==(0,0)
def test_invalid():
    for t in [(-1,0,0),(0,0,-1),(0,float("nan"),1)]:
        with pytest.raises(ValueError):affine(*t)
