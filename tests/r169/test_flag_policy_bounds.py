import itertools
import numpy as np
from scipy.spatial import ConvexHull
from scripts.r169.flag_policy_bounds import sharp_bounds, optional_bounds, weights, event

def test_exhaustive_nested_binary_events_and_joint_support():
    w=np.array([-.25,.40,.12])
    M=np.array([True,False,True]); N=np.array([False,True,True])
    b=np.array([.1,-.2])
    c=np.r_[w[M],-w[N]]
    T=np.array([[0,0],[1,0],[1,1]])
    pts=np.array([b+c@T[list(k)] for k in itertools.product(range(3),repeat=len(c))])
    a=sharp_bounds(b,w,M,N)
    np.testing.assert_allclose(a["marginal_bounds"],np.column_stack((pts.min(0),pts.max(0))),atol=1e-15)
    hull=np.array(a["joint_convex_hull_vertices"])
    for d in np.random.default_rng(12).normal(size=(50,2)):
        np.testing.assert_allclose((hull@d).max(),(pts@d).max(),atol=1e-15)

def test_optional_measured_events_exhaustive():
    w=np.array([-.25,.40,.12]); b=np.array([.1,-.2])
    delta=np.array([[1,0],[1,1],[0,0]])
    pts=np.array([b+(w*np.array(k))@delta for k in itertools.product([0,1],repeat=3)])
    got=optional_bounds(b,w,delta)
    np.testing.assert_allclose(got["marginal_bounds"],np.column_stack((pts.min(0),pts.max(0))))
    np.testing.assert_allclose(got["all_optional_on"],pts[-1])

def test_fwl_and_weights_signed():
    x=np.random.default_rng(28).normal(size=(100,4))
    X=np.column_stack((np.ones(100),x))
    w,err=weights(X)
    y=np.random.default_rng(31).normal(size=(100,2))
    np.testing.assert_allclose(w@y,np.linalg.lstsq(X,y,rcond=None)[0][3],atol=1e-14)
    np.testing.assert_allclose(w@X,np.eye(X.shape[1])[3],atol=1e-14)
    assert err<1e-12 and np.any(w<0) and np.any(w>0)

def test_threshold_nesting_and_empty_bounds():
    np.testing.assert_array_equal(event(np.array([True,False,True,True]),np.array([200,500,99,100])),
                                   [[True,True],[False,False],[False,False],[True,False]])
    b=np.array([.1,.2]); w=np.array([1.,-1.]); zero=np.zeros(2,bool)
    res=sharp_bounds(b,w,zero,zero)
    np.testing.assert_array_equal(res['marginal_bounds'],[[.1,.1],[.2,.2]])
    np.testing.assert_array_equal(res['joint_convex_hull_vertices'],[b])

def test_minimal_cardinality_matches_exhaustive_search():
    w = np.array([-.22, .4, .3, .12, .08])
    base = np.array([.1, -.62])
    delta = np.array([[1,0],[1,1],[1,1],[0,0],[1,0]])
    got = optional_bounds(base,w,delta)
    for j in range(2):
        possible = []
        for k in itertools.product([0,1],repeat=len(w)):
            value = base[j] + (w*np.array(k))@delta[:,j]
            if value*np.sign(base[j])<=0:
                possible.append(sum(k))
        assert got["min_toggles_to_reach_or_cross_zero"][j] == (min(possible) if possible else None)
