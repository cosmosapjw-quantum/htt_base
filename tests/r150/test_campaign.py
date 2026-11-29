"""Native argv semantics, artifact identity and bounded execution contract."""
import json
from pathlib import Path
import tempfile
import unittest

from scripts.r150.campaign import build_argv, checked_job, read_completed
from scripts.r150.plan import experiment_jobs
from scripts.r150.stage import sha


class CampaignTests(unittest.TestCase):
    def fixture(self, geometry='VIh', mixture=0):
        job = next(j for j in experiment_jobs() if j['geometry'] == geometry and j['mixture_bins'] == mixture)
        job.update(table_key='test', eta_end=7.3783837129967145)
        plan = {'binary': {'path': '/fake/native'}, 'tables': {'test': {'path': 'fake/table.tsv'}}}
        lock = {'anchors': {'omega_lambda_emit': 3.61e-10, 'dust_fraction': .68,
                           'n_h_emit_m3': 7.78e8, 'h_emit_s': 9.51e-14},
                'neutrino_fraction': .408, 'geometries': {'VIh': {'path': 'fake/VIh.lie'}}}
        return job, plan, lock

    def test_geometry_host_and_spectral_resolution_in_real_argv(self):
        job, plan, lock = self.fixture()
        argv = build_argv(job, plan, lock, '/fake/output')
        value = lambda flag: argv[argv.index(flag)+1]
        self.assertEqual(value('--observer-frame'), 'host')
        self.assertEqual(value('--spectral-lmax'), value('--harmonic-lmax'))
        self.assertEqual(value('--spectral-ntheta'), value('--harmonic-ntheta'))
        self.assertEqual(value('--spectral-nphi'), value('--harmonic-nphi'))
        self.assertEqual(value('--collision'), 'sdirk2')
        self.assertTrue(value('--lie-ic').endswith('VIh.lie'))
        self.assertEqual(len(argv[1::2]), len(set(argv[1::2])))

    def test_flrw_is_shear_zero_and_mixture_contract_is_explicit(self):
        job, plan, lock = self.fixture('FLRW', 64)
        argv = build_argv(job, plan, lock, '/fake/output')
        self.assertNotIn('--lie-ic', argv)
        self.assertEqual(argv[argv.index('--shear')+1], '0')
        for key, value in (('--temperature-mixture', '64'), ('--temperature-nmu', '4'), ('--temperature-nphi', '8')):
            self.assertEqual(argv[argv.index(key)+1], value)

    def test_plan_is_bounded_and_invalid_identifiers_cannot_escape(self):
        jobs = experiment_jobs()
        self.assertEqual(len(jobs), 37)
        self.assertEqual([sum(j['group'] == g for j in jobs) for g in ('main', 'refine', 'mixture')], [20, 12, 5])
        for key, value in (('id', '../escape'), ('steps', 8193), ('steps', 2.5), ('eta_end', float('nan'))):
            job, _, _ = self.fixture(); job[key] = value
            with self.assertRaises(ValueError):
                checked_job(job)

    def test_reuse_requires_input_and_output_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); p = d / 'FIELDS.npz'; p.write_bytes(b'actual artifact bytes')
            row = {'status': 'completed', 'inputs': {'hash': 'one'},
                   'artifacts': {p.name: {'sha256': sha(p), 'bytes': p.stat().st_size}}}
            (d / 'RUN.json').write_text(json.dumps(row))
            self.assertEqual(read_completed(d, row['inputs']), row)
            with self.assertRaises(ValueError):
                read_completed(d, {'hash': 'two'})
            p.write_bytes(b'different artifact!!')
            with self.assertRaises(ValueError):
                read_completed(d, row['inputs'])


if __name__ == '__main__':
    unittest.main()
