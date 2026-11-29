import numpy as np,pytest
from scripts.r142.oracle import pair,gauss,validate,budget,next_h
@pytest.mark.parametrize("v,k",[(1/3,0),(.1,-.2),(.01,.4)])
def test_pair(v,k):
    x,w=pair(v,k);assert np.all(w>0) and x[0]<0<x[1]
    np.testing.assert_allclose([w@(x**j) for j in range(4)],[1,0,v,k*v],atol=2e-16)
def test_shifted_parent():
    p=np.array([[13.6,14,13.79,.6],[24.59,25,24.79,.4]])
    a=gauss(p,4.3,2);r=validate(p,a);assert r["nodes"]==8 and r["parent_U_rel"]<1e-14
    a[0,2]=0
    with pytest.raises(ValueError):validate(p,a)
def test_budget():
    h=np.array([.1,.2,.7]);assert sum(budget(x,1,1e-4) for x in h)==pytest.approx(1e-4)
    assert next_h(.1,0,1e-4)==.2
    assert next_h(.1,1,1e-4)<.1
