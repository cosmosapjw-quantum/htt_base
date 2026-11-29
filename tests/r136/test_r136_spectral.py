import numpy as np
from common.threshold_spectral_remap import verner,deposit,refined_grid,decompose,transport
def test_conservation_and_crossing():
    e=np.array([13.6,20.,24.59,40.,54.42,100.])
    n=np.array([[.2,0.,.4,0.,.1,.3]])
    z=e[None,:]*.99
    d=deposit(e,z,n)
    np.testing.assert_allclose(d["stock"].sum()+d["escape_N"],n.sum(),atol=1e-15)
    np.testing.assert_allclose(d["stock"]@e+d["escape_U"],np.sum(z*n),atol=1e-13)
    assert d["escape_N"]==.2
    m=decompose(e,n,z,e)
    np.testing.assert_allclose(m["loss"],m["threshold"]+m["surviving_shift"]+m["projection"],rtol=1e-13,atol=1e-34)
    assert m["threshold"][0]>0 and m["threshold"][1]>0
    assert m["projection"][1]<0 # positive leakage into HeI threshold node
def test_threshold_guard():
    e=np.array([13.6,20.,24.59,40.,54.42,100.])
    g=refined_grid(e,4,True);n=np.array([[1.]])
    x=np.array([[24.58]])
    assert verner(x)[0,0,1]==0.
    assert (deposit(e,x,n)["stock"]@verner(e))[0,1]>0
    assert (deposit(g,x,n)["stock"]@verner(g))[0,1]==0.
def test_exact_node_and_identity():
    e=np.array([13.6,24.59,54.42,100.]);n=np.arange(8,dtype=float).reshape(2,4)
    d=deposit(e,np.broadcast_to(e,n.shape),n)
    np.testing.assert_array_equal(d["stock"],n)
    for k in (1,2,4,8):
        q=transport(e,n,np.ones(2),e,k)
        np.testing.assert_array_equal(q["stock"],n)
def test_verner_thresholds():
    t=np.array([13.6,24.59,54.42])
    assert np.all(np.diag(verner(t))>0)
    assert np.all(np.diag(verner(np.nextafter(t,-np.inf)))==0.)
