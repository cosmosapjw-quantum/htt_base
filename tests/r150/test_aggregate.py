"""Synthetic comparison/receipt contracts; these fixtures are not native results."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

from scripts.r150.aggregate import aggregate,load_latest_completed,write_report


def job(name,**changes):
    d=dict(id=name,geometry='VIh',z_observer=0,arm='actual',tail='he30',steps=2048,
           harmonic_lmax=12,ntheta=15,nphi=30,tail_cells=256,mixture_bins=0,
           mixture_extent=.5,mixture_ntheta=4,mixture_nphi=8,group='synthetic_fixture')
    d.update(changes)
    return d


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def attempt(root,j,amplitude=1.,index=0,status='completed',direction_change=False):
    p=Path(root)/j['id']/f'attempt_{index:04d}'
    p.mkdir(parents=True)
    if status!='completed':
        (p/'RUN.json').write_text(json.dumps({'job':j,'status':status,'fixture':True}))
        return p
    alm=np.zeros((81,3),complex);alm[6]=amplitude*np.array([1.,2.,3.])
    fields={'matrix_alm':alm,'native_alm':.8*alm,'los_alm':.7*alm,
            'y_log':np.full(3,.001*amplitude),'variance':np.full(3,.002*amplitude)}
    s={'eta_end':7.3783837129967145,'proper_depth_end':.03*amplitude,
       'observer_moments':{'y_log':{'mean':.001*amplitude,'min':.001*amplitude},
                           'y_energy':{'mean':.0011*amplitude}},
       'observer_variance':{'mean':.002*amplitude,'min':.002*amplitude},
       'geometry_diagnostics':{'gauss':{'max_abs':1e-4},'codazzi_norm_max':1e-9,
                               'jacobi_norm':{'max_abs':1e-20},'min_screen_eigenvalue':{'min':.1}},
       'moment_necessary_diagnostics':{'observer_min_primary_eigenvalue':-.001,
                                      'observer_min_log_gram_eigenvalue':-.002}}
    if j['mixture_bins']:
        n=np.eye(3)
        if direction_change:n[[0,1]]=n[[1,0]]
        f=np.arange(18,dtype=float).reshape(2,3,3)/100+1
        fields.update(mixture_outward=n,mixture_angular_weights=np.full(3,4*np.pi/3),
                      mixture_frequency_GHz=np.array([30.,143.]),
                      mixture_occupation_IQU=amplitude*f,
                      mixture_monochromatic_uK_IQU=amplitude*100*f,
                      mixture_y_log=np.full(3,amplitude*.001),
                      mixture_variance_log=np.full(3,amplitude*.002))
        m={'moment_comparison':{'b3_node_vs_independent_ray_reference_relative_max':.0001*amplitude},
           'native_temperature_metadata':{'temperature_escape_number':'0',
                                           'temperature_escape_energy':'0',
                                           'temperature_tail_number_bound':'1e-30',
                                           'temperature_tail_energy_bound':'2e-30',
                                           'temperature_second_moment_spread':str(.01*amplitude)},
           'minimum_screen_psd_slack':0.,'second_order_bound_excess_after_roundoff_max':0.}
        (p/'MIXTURE.json').write_text(json.dumps(m))
    np.savez_compressed(p/'FIELDS.npz',**fields)
    np.savez_compressed(p/'NATIVE.npz',synthetic_only=np.array([0.]))
    (p/'OBSERVER.json').write_text(json.dumps(s))
    artifacts={f.name:{'bytes':f.stat().st_size,'sha256':sha(f)} for f in p.iterdir()}
    r={'job':j,'status':status,'artifacts':artifacts,'native':{},'argv':['synthetic_fixture'],
       'wall_s':.01,'fixture':True}
    (p/'RUN.json').write_text(json.dumps(r))
    return p


class AggregateTests(unittest.TestCase):
    def test_source_tail_and_all_four_refinement_pairs(self):
        jobs=[job('base'),job('raw',arm='raw'),job('rei',arm='actual_rei'),
              job('tail',tail='he25'),job('time',steps=4096),
              job('angular',steps=4096,harmonic_lmax=16,ntheta=19,nphi=38),
              job('fine',steps=8192,harmonic_lmax=16,ntheta=19,nphi=38),
              job('tailfine',steps=4096,harmonic_lmax=16,ntheta=19,nphi=38,tail_cells=512)]
        with tempfile.TemporaryDirectory() as d:
            for i,j in enumerate(jobs):attempt(d,j,amplitude=float(i+1))
            report=aggregate(d,{'jobs':jobs})
        self.assertEqual(report['completed_jobs'],8)
        pairs={p['kind']:p for p in report['comparisons']}
        self.assertEqual(set(pairs),{'REC_source','REI_source','late_tail',
            'time_2048_4096_l12','angular_l12_l16_s4096','time_4096_8192_l16','tail_table_256_512'})
        self.assertEqual(pairs['REC_source']['first'],'base')
        self.assertEqual(pairs['REC_source']['second'],'raw')
        self.assertAlmostEqual(pairs['REC_source']['y_log_mean_difference'],-.001)
        self.assertAlmostEqual(pairs['REI_source']['y_log_mean_difference'],.002)
        np.testing.assert_allclose(pairs['REC_source']['matrix_alm_difference']['channel_rms'],
                                   np.array([1,2,3])/np.sqrt(4*np.pi),rtol=1e-15)
        self.assertIn('AND',pairs['angular_l12_l16_s4096']['scope'])

    def test_never_compare_source_arms_with_mismatched_numerical_scope(self):
        jobs=[job('base'),job('wrong_raw',arm='raw',steps=4096),
              job('wrong_endpoint',arm='actual_rei',z_observer=4,tail='none',steps=1600)]
        with tempfile.TemporaryDirectory() as d:
            for j in jobs:attempt(d,j)
            report=aggregate(d,{'jobs':jobs})
        self.assertEqual(report['comparisons'],[])

    def test_latest_completed_attempt_is_used_with_later_failure_preserved(self):
        j=job('base')
        with tempfile.TemporaryDirectory() as d:
            attempt(d,j,amplitude=1,index=0)
            attempt(d,j,amplitude=2,index=9)
            attempt(d,j,index=10,status='timeout')
            r,h=load_latest_completed(d,j)
            self.assertEqual(r['attempt'],'attempt_0009')
            self.assertEqual(h[-1]['status'],'timeout')
            self.assertEqual(r['fields']['matrix_alm'][6,0],2)

    def test_corrupt_latest_completed_never_silently_falls_back(self):
        j=job('base')
        with tempfile.TemporaryDirectory() as d:
            attempt(d,j,index=0)
            p=attempt(d,j,index=1)
            (p/'NATIVE.npz').write_bytes(b'changed native source')
            with self.assertRaisesRegex(ValueError,'identity mismatch'):
                load_latest_completed(d,j)

    def test_changed_planned_job_and_artifact_path_are_rejected(self):
        j=job('base')
        with tempfile.TemporaryDirectory() as d:
            p=attempt(d,j)
            other=dict(j,steps=4096)
            with self.assertRaisesRegex(ValueError,'differs from plan'):
                load_latest_completed(d,other)
            r=json.loads((p/'RUN.json').read_text())
            r['artifacts']['../outside.json']={'sha256':'x','bytes':1}
            (p/'RUN.json').write_text(json.dumps(r))
            with self.assertRaises(ValueError):load_latest_completed(d,j)

    def test_missing_result_stays_uncomputed_and_failed_attempt_is_retained(self):
        jobs=[job('base'),job('raw',arm='raw')]
        with tempfile.TemporaryDirectory() as d:
            attempt(d,jobs[0]);attempt(d,jobs[1],status='failed')
            report=aggregate(d,{'jobs':jobs})
        self.assertEqual(report['not_completed_jobs'],1)
        self.assertEqual(report['comparisons'][0]['status'],'missing_completed_input')
        self.assertEqual(report['comparisons'][0]['missing'],['raw'])
        self.assertEqual(report['attempt_states'][1]['attempt_history'][0]['status'],'failed')

    def test_zero_denominator_is_null_and_flrw_has_absolute_floor(self):
        jobs=[job('base'),job('raw',arm='raw'),job('flrw',geometry='FLRW')]
        with tempfile.TemporaryDirectory() as d:
            attempt(d,jobs[0],amplitude=1)
            attempt(d,jobs[1],amplitude=0)
            attempt(d,jobs[2],amplitude=1e-15)
            report=aggregate(d,{'jobs':jobs})
        c=report['comparisons'][0]['matrix_alm_difference']
        self.assertIsNone(c['relative_joint'])
        self.assertEqual(c['relative_channel_rms'],[None,None,None])
        row=next(x for x in report['job_summary'] if x['geometry']=='FLRW')
        self.assertIsNone(row['matrix_minus_old_E_relative'])
        self.assertEqual(len(report['FLRW_absolute_controls']),1)
        self.assertGreater(report['FLRW_absolute_controls'][0]['matrix_channel_absolute_rms'][0],0)
        json.dumps(report,allow_nan=False)

    def test_temperature_bin_comparison_checks_grid_and_frequency_stokes(self):
        jobs=[job('coarse',mixture_bins=64),job('fine',mixture_bins=128)]
        with tempfile.TemporaryDirectory() as d:
            attempt(d,jobs[0],amplitude=1)
            attempt(d,jobs[1],amplitude=1.5)
            report=aggregate(d,{'jobs':jobs})
        pair=report['comparisons'][0]
        self.assertEqual(pair['first'],'fine')
        m=pair['mixture']
        self.assertEqual(m['pointwise_status'],'matched_ray_grid')
        np.testing.assert_allclose(m['mixture_occupation_IQU']['relative_weighted_rms'],.5,rtol=1e-15)
        self.assertAlmostEqual(m['mixture_y_log_weighted_mean_difference'],.0005)
        self.assertEqual(m['first_audit']['escape_and_spread']['temperature_tail_energy_bound'],2e-30)
        self.assertIn('b3_node_vs_independent_ray_reference_relative_max',m['first_audit']['moment_comparison'])
        with tempfile.TemporaryDirectory() as d:
            attempt(d,jobs[0]);attempt(d,jobs[1],direction_change=True)
            m=aggregate(d,{'jobs':jobs})['comparisons'][0]['mixture']
        self.assertEqual(m['pointwise_status'],'unmatched_ray_grid')
        self.assertNotIn('mixture_occupation_IQU',m)

    def test_writes_csv_json_once_without_mutating_attempts(self):
        j=job('base')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'results';p=attempt(root,j)
            before={f.name:sha(f) for f in p.iterdir()}
            report=aggregate(root,{'jobs':[j]})
            outputs=write_report(report,Path(d)/'report')
            self.assertEqual(set(outputs),{'AGGREGATE.json','SUMMARY.csv'})
            self.assertIn('matrix_minus_old_E_rms',(Path(d)/'report/SUMMARY.csv').read_text())
            self.assertEqual(json.loads((Path(d)/'report/AGGREGATE.json').read_text())['completed_jobs'],1)
            with self.assertRaises(FileExistsError):write_report(report,Path(d)/'report')
            self.assertEqual(before,{f.name:sha(f) for f in p.iterdir()})


if __name__=='__main__':unittest.main()
