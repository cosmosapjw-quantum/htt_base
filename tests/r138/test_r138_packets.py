import numpy as np
import pytest
from common.conservative_spectral_packets import compress,source_split
def test_two_atom_quadrature():
    e=np.array([14.,14.1,14.6,14.8,25.,25.2,25.4,26.])
    n=np.array([.1,.2,.3,.4,.1,.3,.4,.5])
    edges=np.array([13.6,24.59,54.42,100.])
    z,w=compress(e,n,edges,2)
    assert len(z)==4
    for l,h in zip(edges[:-1],edges[1:]):
        a=(e>=l)&(e<h);b=(z>=l)&(z<h)
        for k in (0,1,2):np.testing.assert_allclose(np.dot(n[a],e[a]**k),np.dot(w[b],z[b]**k),rtol=2e-14,atol=1e-30)
    assert z.min()>=e.min() and z.max()<=e.max() and w.min()>0
def test_centroid_and_threshold_ownership():
    e=np.array([24.58,np.nextafter(24.59,-np.inf),24.59,24.60,54.42,100.]);n=np.ones(len(e))
    z,w=compress(e,n,[13.6,24.59,54.42,100.],1)
    assert len(z)==3 and z[0]<24.59 and z[1]>=24.59 and z[2]>=54.42
    np.testing.assert_allclose([w.sum(),w@z],[n.sum(),n@e])
def test_degenerate_empty_invalid():
    z,w=compress(np.array([14.,14.,14.]),np.array([1.,0.,3.]),[13.6,24.59,100.],2)
    np.testing.assert_allclose(w@z,56.)
    assert sum(w)==4.
    assert not len(compress(np.array([14.]),np.array([0.]),[13.6,100.],1)[0])
    with pytest.raises(ValueError):compress([12.],[1.],[13.6,100.],2)
def test_source_parent_moments():
    parent=np.array([[13.6,14.6,14.07,.12],[14.6,16.,15.1,.08]])
    fine=np.array([[13.6,14.1,13.83,.07],[14.1,14.6,14.34,.052],[14.6,15.3,14.91,.051],[15.3,16.,15.61,.031]])
    out=source_split(parent,fine,2)
    for j,p in enumerate(parent):
        a=out[2*j:2*j+2];assert np.all(a[:,2]>=a[:,0]) and np.all(a[:,2]<=a[:,1])
        np.testing.assert_allclose([a[:,3].sum(),a[:,2]@a[:,3]],[p[3],p[2]*p[3]],rtol=1e-15)
