import json
import numpy as np
import pytest
from scripts.r159.baseline import OUT
from scripts.r159.scale import gls,fV,velocity_derivative
from scripts.r159.audit import decompose
from scripts.r159.covariance import growth,subset_positions,qform_batch
from scripts.r157 import sdss_mocks as sm
from scripts.r156 import pvhub_field as pf

def receipt(name):return json.loads((OUT/name).read_text())

def test_baseline():
    b=receipt('BASELINE.json')
    assert b['r98']['n']==35970 and b['r98']['max_abs_coeff_difference']<1e-12
    a=b['r158']
    assert (a['n'],a['n_map'])==(35932,21185)
    assert [round(a['stf'],1),round(a['dipole'],1),round(a['scale'],2)]==[35.8,20.6,1.35]

def test_gls_known_scale_diagonal_and_dense():
    rng=np.random.default_rng(159);n=80;z=np.linspace(.011,.065,n);x=rng.normal(size=n)
    k=np.digitize(z,[.02,.03,.045]);y=1.37*x+np.array([.3,-.7,2.,1.])[k];d=rng.uniform(.5,2,n)
    for C in (d,np.diag(d)+.05*np.ones((n,n))):
        r=gls(y,x,z*sm.C,C)
        assert abs(r['s']-1.37)<1e-12 and r['chi2']<1e-20

def test_projection_split_independently():
    rng=np.random.default_rng(16);n=90;x=rng.normal(size=n);y=rng.normal(size=n);s=rng.uniform(.2,2,n)
    A=rng.normal(size=(12,n));z=np.linspace(.011,.065,n)*sm.C
    o=decompose(A,y,x,s,z,'four')
    direct=gls(y,x,z,s*s)
    assert o['direct_s']==pytest.approx(direct['s'],abs=1e-12)
    assert o['direct_se']==pytest.approx(direct['se'],abs=1e-12)
    assert 0<o['fisher_fraction']<1 and o['closure_error']<1e-12
    assert o['direct_s']==pytest.approx(o['fisher_fraction']*o['projection_s']+(1-o['fisher_fraction'])*o['complement_s'],abs=1e-12)

def test_log_distance_derivative_and_sign():
    cz=sm.C*np.array([.011,.025,.045,.065,.095]);u=.01
    z=cz/sm.C
    plus=sm.C*((1+z)/(1+u/sm.C)-1)
    minus=sm.C*((1+z)/(1-u/sm.C)-1)
    num=(np.log(fV(minus))-np.log(fV(plus)))/(2*u)
    np.testing.assert_allclose(num,velocity_derivative(cz),rtol=1e-7)
    assert np.all(np.log(fV(cz)/fV(plus))>0)

def test_mock_centre_shift_identity():
    zo=np.array([.021,.041,.075]);zt=zo-.001;zc=zo+.002
    np.testing.assert_allclose(np.log(sm.comoving(zo)/sm.comoving(zt))+np.log(sm.comoving(zc)/sm.comoving(zo)),np.log(sm.comoving(zc)/sm.comoving(zt)),atol=1e-15)

def test_covariance_projection():
    assert growth([0])[0]==pytest.approx(1.,abs=1e-14)
    np.testing.assert_array_equal(subset_positions(np.array([3,5,8]),np.array([3,8])),[0,2])
    with pytest.raises(ValueError):subset_positions(np.array([3,5,8]),np.array([7]))
    C=np.array([[2.,.2],[.2,1.]])
    x=np.array([[1.,2.],[-1.,1.]])
    np.testing.assert_allclose(qform_batch(x,C),[v@np.linalg.solve(C,v) for v in x])

def test_pvhub_affine_interpolation_and_support(monkeypatch):
    for k,v in [('NODES',3),('LOW',-1.),('BIN',1.),('CZ_MAX',1.5)]:monkeypatch.setattr(pf,k,v)
    x,y,z=np.meshgrid(np.arange(-1,2),np.arange(-1,2),np.arange(-1,2),indexing='ij')
    grid=np.stack([x*0,x+2*y,3*z-y,x-z])
    p=np.array([[.1,.2,.3],[2.,0.,0.]])
    u,ok=pf.interpolate(grid,p)
    assert ok.tolist()==[True,False] and np.isnan(u[1]).all()
    np.testing.assert_allclose(u[0],[.5,.7,-.2],atol=1e-15)

def test_result_invariants():
    p=receipt('P4.json')
    assert p['coverage']['intersection']==21185 and p['coverage']['map_missing_coras']==0
    for v in p['samples'].values():
        assert v['conditional_synthetic']['matched_coras_growth']['expected_chi2']==pytest.approx(20,abs=1e-9)
    a=receipt('P1_PROJECTION.json')['2MPP_redshift']['all']['matched_nuisance_information_split']['four']
    assert a['direct_s']<1<a['projection_s'] and a['closure_error']<1e-12
    r=receipt('P6_ORIGIN.json')
    assert r['member_summary']['all']['fraction_changed']==0
    m=receipt('P4_SDSS_MOCKS128.json')
    assert m['bounded_raw']['n']==len(m['bounded_raw']['member_sha256'])==128
    a=m['bounded_raw']['coefficient_receipts']
    from scripts.r159.mock_audit import variance_ratio
    for k in ('individual','group'):
        v=variance_ratio(np.array(a[k]),np.array(a[k+'_mean_cov']))
        ref=m['bounded_raw']['individual_noise_ratio' if k=='individual' else 'candidate_group_noise_ratio']
        for j in ('STF','DIP'):np.testing.assert_allclose(v[j],ref[j],atol=1e-14)
