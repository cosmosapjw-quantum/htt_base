import numpy as np
from scripts.r146.common import allocation,union_tables,JOIN,END,summarize
def test_factorial():
    x=np.array([[2,5],[7,13.]])
    a=allocation(x)
    assert a=={"geometry":6.5,"source":4.5,"interaction":3.,"total":11.}
    assert a["geometry"]+a["source"]==a["total"]
def test_union():
    r=np.array([[0.,1.],[JOIN/2,.5],[JOIN,.001],[END,.0001]])
    t={"I":np.array([[0.,0],[JOIN/3,.001],[JOIN,0]]),"VIIh":np.array([[0.,0],[JOIN/4,.002],[JOIN,0]])}
    z=union_tables(r,t)
    for v in z.values():np.testing.assert_array_equal(v[:,0],z["raw"][:,0])
    assert z["raw"][-2,0]==JOIN-1e-5
def test_rms():
    a=np.zeros((77,3),complex);a[0,0]=1
    np.testing.assert_allclose(summarize(a)["joint_rms"],1/np.sqrt(4*np.pi))
