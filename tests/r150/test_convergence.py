"""Synthetic paired responses: common offsets, zero limits and scope changes."""
import copy
import unittest
import numpy as np

from scripts.r150.convergence import paired_response


def record(arm,high=False,baseline=2**20,response=0.):
    j={'id':arm+('_high' if high else '_low'),'geometry':'VIh','z_observer':0,
       'arm':arm,'tail':'he30','steps':4096 if high else 2048,
       'harmonic_lmax':16 if high else 12,'ntheta':19 if high else 15,
       'nphi':38 if high else 30,'tail_cells':256,'mixture_bins':0,
       'mixture_extent':.5,'mixture_ntheta':4,'mixture_nphi':8,'table_key':'VIh_'+arm+'_he30_t256'}
    a=np.zeros((81,3),complex)
    a[6]=(baseline+response)*np.array([1.,2.,3.])
    return {'job':j,'attempt':'attempt_0000','receipt_sha256':'synthetic',
            'fields':{'matrix_alm':a,'native_alm':a.copy()},
            'observer':{'observer_moments':{'y_log':{'mean':response}},
                        'observer_variance':{'mean':2*response}}}


class PairedConvergenceTests(unittest.TestCase):
    def test_paired_signal_survives_large_common_resolution_offset(self):
        d=2**-10
        lb=record('raw');lt=record('actual',response=d)
        hb=record('raw',True,baseline=2**20+256)
        ht=record('actual',True,baseline=2**20+256,response=1.5*d)
        before=[r['fields']['matrix_alm'].tobytes() for r in (lb,lt,hb,ht)]
        s,a=paired_response(lb,lt,hb,ht,response='REC')
        np.testing.assert_array_equal(a['matrix_response_low'][6],d*np.array([1,2,3]))
        np.testing.assert_array_equal(a['matrix_response_high'][6],1.5*d*np.array([1,2,3]))
        np.testing.assert_allclose(s['matrix_response']['relative_to_high_channels'],1/3,rtol=1e-15)
        self.assertAlmostEqual(s['matrix_response']['real_inner_correlation_joint'],1.)
        self.assertGreater(s['matrix_whole_baseline_resolution_gap']['high_minus_low_joint_rms'],100)
        self.assertLess(s['matrix_response']['high_minus_low_joint_rms'],.001)
        self.assertNotIn('accepted',s)
        self.assertEqual(before,[r['fields']['matrix_alm'].tobytes() for r in (lb,lt,hb,ht)])

    def test_zero_high_response_has_absolute_difference_but_no_ratio_or_correlation(self):
        lb=record('actual');lt=record('actual_rei',response=2**-10)
        hb=record('actual',True);ht=record('actual_rei',True)
        s,_=paired_response(lb,lt,hb,ht,response='REI')
        self.assertGreater(s['matrix_response']['high_minus_low_joint_rms'],0)
        self.assertIsNone(s['matrix_response']['relative_to_high_joint'])
        self.assertEqual(s['matrix_response']['relative_to_high_channels'],[None]*3)
        self.assertIsNone(s['matrix_response']['real_inner_correlation_joint'])
        self.assertIsNone(s['y_log_response']['relative_difference_to_high'])

    def test_scope_guards_distinguish_source_numerics_and_physics(self):
        original=[record('raw'),record('actual'),record('raw',True),record('actual',True)]
        for which,key,value in [(1,'nphi',31),(3,'tail','he25'),(2,'geometry','VIIh'),
                                (3,'table_key','changed_source'),(3,'arm','raw')]:
            with self.subTest(key=key):
                rs=copy.deepcopy(original);rs[which]['job'][key]=value
                with self.assertRaises(ValueError):paired_response(*rs,response='REC')


if __name__=='__main__':unittest.main()
