import numpy as np
from scripts.r175.coupled_channels import channel_operators,quadrature,harmonics
from scripts.observed_runs.rebuild_mes_tensor_carriers import harmonic_stf_matrices


def test_exact_contraction_is_product_dipole():
    q=np.array([[2.,3.,-1.],[3.,-1.,2.],[-1.,2.,-1.]])
    c=np.array([.3,1.,-.5,.6,.2,-.8,.4]);o=np.einsum('b,bijk->ijk',c,harmonic_stf_matrices()[1]);v=np.einsum('ijk,jk->i',o,q)
    n,t,p,w=quadrature();dipole=harmonics(1,t,p)@(channel_operators(q)[1]@c)
    np.testing.assert_allclose(dipole,6/35*n@v,atol=3e-13,rtol=2e-13)


def test_xyz_is_invisible_to_L1_L3_but_seen_in_L5():
    q=np.diag([-1.,.3,.7]);n,t,p,w=quadrature();xyz=np.prod(n,axis=1);c=harmonics(3,t,p).T@(w*xyz)
    a=channel_operators(q)
    np.testing.assert_allclose(a[1]@c,0,atol=2e-15);np.testing.assert_allclose(a[3]@c,0,atol=2e-15)
    assert np.linalg.norm(a[5]@c)>1e-2


def test_high_channel_injectivity_and_quadrature_stability():
    for q in [np.diag([-1.,0.,1.]),np.diag([1.,1.,-2.]),np.array([[2.,3.,-1.],[3.,-1.,2.],[-1.,2.,-1.]])]:
        a=channel_operators(q);b=channel_operators(q,20,48)
        assert np.linalg.matrix_rank(a[5],tol=1e-12)==7
        assert np.linalg.matrix_rank(np.vstack([a[1],a[3]]),tol=1e-12)<=6
        for k in a:np.testing.assert_allclose(a[k],b[k],atol=2e-14,rtol=2e-13)
