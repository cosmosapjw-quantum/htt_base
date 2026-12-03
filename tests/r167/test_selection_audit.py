import numpy as np
from scripts.r167 import selection_audit as a
def test_spectral_moments_and_boost_invariance():
    x=a.XNU
    np.testing.assert_allclose([a.C1@x**j for j in range(2)],0,atol=2e-15)
    np.testing.assert_allclose([a.C2@x**j for j in range(3)],0,atol=2e-15)
    for shift in [-.1,0.,.1]:
        logf=2.-.8*(x-shift)+.4*(x-shift)**2
        assert abs(a.C2@logf)<2e-15
def test_curvature_and_peak_decomposition():
    rng=np.random.default_rng(4)
    flux=np.exp(rng.normal(size=(100,4)))
    ratio=np.exp(rng.normal(size=(100,4)))
    y=a.contrasts(flux,ratio)
    np.testing.assert_allclose(y[:,2],y[:,0]-y[:,1],atol=1e-14)
    np.testing.assert_allclose(y[:,5],y[:,0]-a.A*y[:,1],atol=1e-14)
    np.testing.assert_allclose(y[:,4],np.log(ratio)@a.C1,atol=1e-14)
def test_mark_decomposition_exhaustive_binary_inputs():
    from itertools import product
    z=np.array(list(product([False,True],repeat=4)))
    y=a.paired_marks(*z.T)
    np.testing.assert_array_equal(y[:,2],y[:,3:].sum(1))
    np.testing.assert_array_equal(y[:,0],z[:,0]&z[:,2])
    np.testing.assert_array_equal(y[:,1],z[:,1]&z[:,3])
def test_paired_covariance_and_same_design_linear_identity():
    rng=np.random.default_rng(9)
    v=rng.normal(size=(1000,3));v/=np.linalg.norm(v,axis=1)[:,None]
    X=np.column_stack((np.ones(len(v)),v))
    y=rng.normal(size=(len(v),2));Y=np.column_stack((y,y[:,0]-y[:,1]))
    s=a.summarize(X,Y,v)
    C=np.array(s['z_cross_cov_cr1'])
    np.testing.assert_allclose(C[2,2],C[0,0]+C[1,1]-2*C[0,1],rtol=2e-13)
    np.testing.assert_allclose(np.array(s['xyz'])[2],np.array(s['xyz'])[0]-np.array(s['xyz'])[1],atol=2e-14)
