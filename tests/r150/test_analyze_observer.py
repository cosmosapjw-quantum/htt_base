"""End-to-end observer reduction contracts using explicit toy coherencies."""
import json
import unittest
import numpy as np

from scripts.r150.analyze_observer import analyze_observer


PAIRS = ((0,0,'xx'), (1,1,'yy'), (2,2,'zz'), (0,1,'xy'), (0,2,'xz'), (1,2,'yz'))


def angular_grid(nt=12, np_=24):
    z, w = np.polynomial.legendre.leggauss(nt)
    phi = np.arange(np_)*2*np.pi/np_
    zz, pp = np.meshgrid(z, phi, indexing='ij')
    r = np.sqrt(1-zz*zz)
    n = np.column_stack((r.ravel()*np.cos(pp).ravel(), r.ravel()*np.sin(pp).ravel(), zz.ravel()))
    return n, np.repeat(w, np_)*2*np.pi/np_


def transverse_screen(n, i, q, u):
    phi = np.arctan2(n[:,1], n[:,0])
    az = np.column_stack((-np.sin(phi), np.cos(phi), np.zeros(len(n))))
    mer = np.cross(az, n)
    outer = lambda a,b: np.einsum('ni,nj->nij', a,b)
    return ((i+q)[:,None,None]*outer(mer,mer)
            +(i-q)[:,None,None]*outer(az,az)
            +u[:,None,None]*(outer(mer,az)+outer(az,mer)))/2


def moment_table(e, w, carriers):
    names = ['e_x','e_y','e_z','weight','b3','b4','m0','mean_log_t','variance','y_m',
             'min_primary_eigenvalue','min_log_gram_eigenvalue']
    names += [c+'_'+p for c in ('B3','B4','M0','M1','M2') for _,_,p in PAIRS]
    table = np.zeros(len(e), dtype=[(n,float) for n in names])
    for j, k in enumerate('xyz'):
        table['e_'+k] = e[:,j]
    table['weight'] = w
    for c, m in carriers.items():
        for i,j,label in PAIRS:
            table[c+'_'+label] = m[:,i,j]
    for c,k in [('B3','b3'),('B4','b4'),('M0','m0')]:
        table[k] = np.trace(carriers[c],axis1=1,axis2=2)
    table['mean_log_t'] = np.trace(carriers['M1'],axis1=1,axis2=2)/table['m0']
    table['variance'] = np.trace(carriers['M2'],axis1=1,axis2=2)/table['m0']-table['mean_log_t']**2
    table['y_m'] = np.log(table['b4']/table['m0'])/4-np.log(table['b3']/table['m0'])/3
    return table


def fixture(kind='isotropic'):
    n,w = angular_grid()
    e = -n
    zero = np.zeros(len(n))
    one = np.ones(len(n))
    beta = np.zeros(3)
    i = 1 + .15*(3*n[:,2]**2-1)/2 if kind == 'polarized' else one
    q = .3*(1-n[:,2]**2) if kind == 'polarized' else zero
    u = .11*n[:,0]*n[:,1] if kind == 'polarized' else zero
    b4 = transverse_screen(n,i,q,u)
    m0 = b4/i[:,None,None]
    mu = np.log(i)/4
    carriers = {'B4':b4, 'B3':m0*i[:,None,None]**.75, 'M0':m0,
                'M1':m0*mu[:,None,None], 'M2':m0*(mu**2)[:,None,None]}
    normal = moment_table(e,w,carriers)
    observer = normal.copy()
    if kind == 'boost':
        beta = np.array([.12,-.07,.03])
        b2 = beta@beta
        gamma = 1/np.sqrt(1-b2)
        # Independent full four-vector Lorentz matrix, not the analyzer's
        # three-vector expression for aberration.
        boost = np.eye(4)
        boost[0,0] = gamma
        boost[0,1:] = boost[1:,0] = -gamma*beta
        boost[1:,1:] += ((gamma-1)/b2)*np.outer(beta,beta)
        photons = np.column_stack((one,e))@boost.T
        d = photons[:,0]
        ep = photons[:,1:]/d[:,None]
        p = (np.eye(3)[None,:,:]-np.einsum('ni,nj->nij',ep,ep))/2
        ld = np.log(d)
        boosted = {'B3':p*d[:,None,None]**3, 'B4':p*d[:,None,None]**4, 'M0':p,
                   'M1':p*ld[:,None,None], 'M2':p*(ld*ld)[:,None,None]}
        observer = moment_table(ep,w/d**2,boosted)
    hnames = ['eta','number_comoving','energy_comoving','mean_variance','min_variance',
              'max_variance','mean_y_m','min_y_m','max_m0_defect',
              'min_primary_eigenvalue','min_log_gram_eigenvalue']
    history = np.zeros(2,dtype=[(k,float) for k in hnames])
    history['eta'] = [0,1]
    history['number_comoving'] = history['energy_comoving'] = 1
    dnames = ['eta','proper_depth','gauss','codazzi_x','codazzi_y','codazzi_z',
              'jacobi_norm','min_screen_eigenvalue','max_screen_leak','collision_energy_defect']
    diagnostics = np.zeros(2,dtype=[(k,float) for k in dnames])
    diagnostics['eta'] = [0,1]
    diagnostics['proper_depth'] = [0,.03]
    diagnostics['min_screen_eigenvalue'] = .5
    arrays = {'normal':normal,'observer':observer,'history':history,'diagnostics':diagnostics,
              'alm':np.zeros((81,3),complex),'cl':np.zeros((9,6))}
    native = {'observer_frame':'host','observer_beta_used':json.dumps(beta.tolist()),
              'spectral_center':'log(T/T_emit)+eta', 'spectral_sampled_necessary_checks':'true'}
    return arrays,native


class ObserverAnalysisTests(unittest.TestCase):
    def test_isotropic_blackbody_has_zero_fields_and_serializable_report(self):
        a,n = fixture()
        s,f = analyze_observer(a,n)
        np.testing.assert_allclose(f['native_tqu'],0,atol=4e-16)
        np.testing.assert_allclose(f['matrix_tqu'],0,atol=4e-16)
        np.testing.assert_allclose(f['y_log'],0,atol=1e-16)
        np.testing.assert_allclose(f['variance'],0,atol=0)
        self.assertLess(s['matrix_reconstruction']['before_monopole_rescaling']['max_abs'],2e-15)
        json.dumps(s,allow_nan=False)

    def test_matrix_temperature_uses_one_common_monopole_and_eigen_reconstruction(self):
        a,n = fixture('polarized')
        s,f = analyze_observer(a,n)
        raw = f['B4_normalized_stokes']
        m = np.empty((len(raw),2,2))
        m[:,0,0] = raw[:,0]+raw[:,1]
        m[:,1,1] = raw[:,0]-raw[:,1]
        m[:,0,1] = m[:,1,0] = raw[:,2]
        ev,v = np.linalg.eigh(m)
        root = np.einsum('nij,nj,nkj->nik',v,ev**.25,v)
        ti = np.trace(root,axis1=1,axis2=2)/2
        tq = (root[:,0,0]-root[:,1,1])/2
        tu = root[:,0,1]
        w = f['observer_weights']
        t0 = w@ti/w.sum()
        expected = np.column_stack((ti/t0-1,tq/t0,tu/t0))
        np.testing.assert_allclose(f['matrix_tqu'],expected,rtol=2e-12,atol=9e-16)
        self.assertLess(abs(w@f['matrix_tqu'][:,0]/w.sum()),4e-16)
        # Dividing only T but not Q/U would produce a measurable wrong field.
        self.assertGreater(np.max(abs(f['matrix_tqu'][:,1]-tq)),1e-5)
        self.assertLess(s['matrix_reconstruction']['after_common_monopole_rescaling']['relative_l2'],1e-14)

    def test_native_bolometric_field_matches_explicit_scalar_definition(self):
        a,n = fixture('polarized')
        _,f = analyze_observer(a,n)
        iq = f['B4_stokes'];w=f['observer_weights']
        mean_i=w@iq[:,0]/w.sum()
        roots=iq[:,0]**.25
        expected=np.column_stack((roots/(w@roots/w.sum())-1,iq[:,1:]/(4*mean_i)))
        np.testing.assert_allclose(f['native_tqu'],expected,rtol=0,atol=5e-16)

    def test_finite_lorentz_boost_matches_paired_moments_and_weights(self):
        a,n = fixture('boost')
        s,f = analyze_observer(a,n)
        for name in ['propagation_direction','solid_angle_weights','B3_scalar','B4_scalar',
                     'M0_scalar','mean_log_temperature_shift','variance_invariance','y_log_invariance']:
            with self.subTest(name=name):
                self.assertLess(s['lorentz'][name]['max_abs'],5e-15)
        np.testing.assert_allclose(f['matrix_tqu'],f['native_tqu'],atol=1e-15,rtol=0)
        self.assertGreater(s['harmonics']['observer_grid_native_minus_native_LOS']['difference_joint_rms'],1e-4)

    def test_disagreement_and_negative_necessary_diagnostics_are_reported(self):
        a,n = fixture()
        a['observer']['weight'] *= 1.01
        a['observer']['variance'] = -3e-12
        a['observer']['min_primary_eigenvalue'] = -7e-13
        a['history']['min_variance'][-1] = -3e-12
        a['history']['max_m0_defect'][-1] = 1e-7
        s,f = analyze_observer(a,n)
        self.assertGreater(s['lorentz']['solid_angle_weights']['max_abs'],1e-5)
        self.assertEqual(s['moment_necessary_diagnostics']['observer_variance_negative_count'],len(a['observer']))
        self.assertEqual(s['moment_necessary_diagnostics']['history_ranges']['min_variance']['min'],-3e-12)
        self.assertEqual(s['moment_necessary_diagnostics']['observer_min_primary_eigenvalue'],-7e-13)
        np.testing.assert_array_equal(f['variance'],np.full(len(a['observer']),-3e-12))

    def test_all_runs_emit_same_array_schema_and_do_not_modify_native_input(self):
        keys=[]
        for kind in ['isotropic','boost','polarized']:
            a,n=fixture(kind)
            before={k:v.tobytes() for k,v in a.items()}
            s,f=analyze_observer(a,n)
            keys.append(set(f))
            self.assertEqual(before,{k:v.tobytes() for k,v in a.items()})
            self.assertEqual(f['native_alm'].shape,(81,3))
            self.assertEqual(f['native_byell_rms'].shape,(7,3))
            self.assertTrue(all(np.isfinite(v).all() for v in f.values()))
            json.dumps(s,allow_nan=False)
        self.assertEqual(keys[0],keys[1])
        self.assertEqual(keys[1],keys[2])

    def test_invalid_frame_velocity_ray_count_and_harmonic_layout(self):
        for case in ['frame','beta','rays','alm','missing']:
            with self.subTest(case=case):
                a,n=fixture()
                if case=='frame':n['observer_frame']='normal'
                if case=='beta':n['observer_beta_used']='[1,0,0]'
                if case=='rays':a['normal']=a['normal'][:-1]
                if case=='alm':a['alm']=a['alm'][:77]
                if case=='missing':del a['history']
                with self.assertRaises(ValueError):analyze_observer(a,n)


if __name__ == '__main__':
    unittest.main()
