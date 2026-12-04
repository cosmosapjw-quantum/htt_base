import numpy as np
import healpy as hp
from scripts.r175.run_joint import fit_maps,coarse_nested
from scripts.observed_runs.rebuild_mes_tensor_carriers import project_carrier


def test_tensor_injection_through_masked_pixel_fit():
    nside=8;d=np.column_stack(hp.pix2vec(nside,np.arange(hp.nside2npix(nside)),nest=True))
    q=np.array([[2.,3.,-1.],[3.,-1.,2.],[-1.,2.,-1.]])
    # P3(cos theta) = (5z³-3z)/2, represented by STF cubic with zzz=1.
    o=np.zeros((3,3,3));o[2,2,2]=1.
    for x in [(0,0,2),(0,2,0),(2,0,0),(1,1,2),(1,2,1),(2,1,1)]:o[x]=-.5
    sky=17.+d@np.array([3.,1.,-8.])+np.einsum('ni,ij,nj->n',d,q,d)+np.einsum('ni,nj,nk,ijk->n',d,d,d,o)
    mask=abs(d[:,2])>.3;arr={'pmask8':mask,'wmask8':np.ones(len(d),bool)}
    for i in range(5):arr[f'map{i}_8']=sky;arr[f'valid{i}_8']=np.ones(len(d),bool)
    rows,meta=fit_maps(arr,nside,5,'intersection',qr_oracle=True);qr,orr,_=project_carrier(rows)
    np.testing.assert_allclose(qr,np.repeat(q[None],5,axis=0),atol=2e-12)
    np.testing.assert_allclose(orr,np.repeat(o[None],5,axis=0),atol=2e-12)
    assert meta['qr_rank']==36
    assert meta['normal_vs_qr_max_microK']<2e-12


def test_nested_coarsening_preserves_constant_and_child_mean():
    arr=np.arange(hp.nside2npix(8),dtype=float)
    np.testing.assert_array_equal(coarse_nested(arr,4),arr.reshape(-1,4).mean(axis=1))
    np.testing.assert_array_equal(coarse_nested(np.ones_like(arr),4),np.ones(hp.nside2npix(4)))
