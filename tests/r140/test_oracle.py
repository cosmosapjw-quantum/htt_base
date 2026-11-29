import numpy as np,pytest
from scripts.r140.oracle import *
def vec(v):return output(np.full((2,4,9),v),np.full(4,v))
def test_factor_interaction():
    c={b:vec(b[0]+b[1]+3*b[0]*b[1]+2*b[2]+7*np.prod(b)) for b in CORNERS}
    d=mobius(c);assert d[(1,1,0)][1][0]==3 and d[(1,1,1)][1][0]==7
    z=zero(c[(0,0,0)])
    for v in d.values():z=add(z,v)
    np.testing.assert_array_equal(z[1],sub(c[(1,1,1)],c[(0,0,0)])[1])
def test_fixed_norm_triangle():
    s=scale(vec(2));x=vec(1);y=vec(-3)
    assert norm(add(x,y),s)<=norm(x,s)+norm(y,s)
    assert norm(x,s)>0 and norm(mul(x,2),s)==2*norm(x,s)
def test_tau():
    a=np.ones((3,6));a[:,0]=np.exp([0,.1,.2]);a[:,2]=a[:,0]**-3;a[:,3]=.5;a[:,4]=a[:,5]=0
    assert integrate_tau(a,1e-6,2,0)==pytest.approx(.2)
def test_bad():
    with pytest.raises(ValueError):mobius({})
    with pytest.raises(ValueError):groups(vec(0),np.zeros(13))
    with pytest.raises(ValueError):output(np.ones((2,3,9)),np.ones(4))
