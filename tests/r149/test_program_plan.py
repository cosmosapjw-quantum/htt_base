"""Semantic checks of authority overlays, identity, and idempotent analysis runs."""
import importlib.util
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest


try:
    from scripts.r149 import program_plan as p
except ImportError:
    spec = importlib.util.spec_from_file_location('program_plan', Path(__file__).with_name('program_plan.py'))
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)


class GraphTests(unittest.TestCase):
    def test_overlay_is_a_real_dependency(self):
        graph = {'nodes': [{'id': 'B03', 'depends_on': ['B02']},
                           {'id': 'B02'}, {'id': 'SQ-OPTICAL'}],
                 'edges': [{'from': 'B02', 'to': 'B03'},
                           {'from': 'SQ-OPTICAL', 'to': 'B03'}]}
        _, parents, ancestors, order = p.graph_index(graph)
        self.assertEqual(parents['B03'], {'B02', 'SQ-OPTICAL'})
        self.assertEqual(ancestors['B03'], parents['B03'])
        self.assertLess(order.index('SQ-OPTICAL'), order.index('B03'))

    def test_cycle_or_unrepresented_payload_dependency_rejected(self):
        with self.assertRaisesRegex(ValueError, 'cycle'):
            p.graph_index({'nodes': [{'id': 'A'}, {'id': 'B'}],
                           'edges': [{'from': 'A', 'to': 'B'}, {'from': 'B', 'to': 'A'}]})
        with self.assertRaisesRegex(ValueError, 'payload dependency'):
            p.graph_index({'nodes': [{'id': 'A'}, {'id': 'B', 'depends_on': ['A']}],
                           'edges': []})


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / 'fakejob.py'
        self.source.write_text(
            'import argparse\nfrom pathlib import Path\n'
            'a=argparse.ArgumentParser();a.add_argument("--output");x=a.parse_args()\n'
            'Path(x.output).write_text("measured result\\n")\n')
        self.input = self.root / 'input.txt'
        self.input.write_text('original source\n')
        self.authority = self.root / 'authority.json'
        self.authority.write_text('{}\n')
        contract = {'id': 'test_job', 'module': 'fakejob',
                    'argv': ['--output', '{out}/RESULT.txt'],
                    'source_sha256': {str(self.source): p.sha_file(self.source)},
                    'inputs': [p.file_identity(self.input)], 'python': sys.executable,
                    'output_files': ['RESULT.txt'], 'root': str(self.root), 'kind': 'data_analysis',
                    'reuse_enabled': True}
        self.job = {**contract, 'contract_sha256': p.digest(contract),
                    'status': 'analysis_ready', 'blocking_reasons': [], 'nodes': ['B03']}
        self.plan = {'root': str(self.root), 'run_root': str(self.root / 'runs'),
                     'r78_path': 'authority.json', 'r78_sha256': p.sha_file(self.authority),
                     'nodes': [{'id': 'B03'}], 'jobs': [self.job],
                     'runtime': {'environment': {'PYTHONPATH': '.', 'PYTHONDONTWRITEBYTECODE': '1'}}}

    def tearDown(self):
        self.tmp.cleanup()

    def test_completed_attempt_reused_and_original_input_unchanged(self):
        first = p.execute_job(self.plan, self.job, timeout=10)
        second = p.execute_job(self.plan, self.job, timeout=10)
        self.assertEqual(first['status'], 'completed')
        self.assertTrue(second['reused'])
        self.assertEqual(second['outputs'], first['outputs'])
        self.assertEqual(self.input.read_text(), 'original source\n')
        self.assertEqual(len(list((self.root / 'runs/test_job').glob('attempt-*'))), 1)
        self.assertEqual(second['scientific_acceptance'], 'not_inferred_from_execution_status')

    def test_changed_input_blocks_run(self):
        self.input.write_text('changed source\n')
        with self.assertRaisesRegex(ValueError, 'input changed'):
            p.execute_job(self.plan, self.job, timeout=10)
        self.assertFalse((self.root / 'runs').exists())

    def test_changed_output_blocks_false_reuse(self):
        first = p.execute_job(self.plan, self.job, timeout=10)
        output = next(Path(x['path']) for x in first['outputs'] if x['path'].endswith('RESULT.txt'))
        output.write_text('corrupted result\n')
        with self.assertRaisesRegex(ValueError, 'completed output changed'):
            p.execute_job(self.plan, self.job, timeout=10)

    def test_changed_code_blocks_run(self):
        self.source.write_text('raise RuntimeError("different algorithm")\n')
        with self.assertRaisesRegex(ValueError, 'source changed'):
            p.execute_job(self.plan, self.job, timeout=10)

    def test_venv_invocation_path_keeps_symlink(self):
        link = self.root / 'venv_python'
        link.symlink_to(sys.executable)
        self.assertEqual(p.interpreter_path(link), str(link))

    def test_stale_lock_file_does_not_block_and_live_lock_does(self):
        lock = self.root / 'runs/test_job/RUNNING.lock'
        lock.parent.mkdir(parents=True)
        lock.write_text('dead pid\n')
        with lock.open('a+') as stream:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, 'already running'):
                p.execute_job(self.plan, self.job, timeout=10)
        result = p.execute_job(self.plan, self.job, timeout=10)
        self.assertEqual(result['status'], 'completed')

    def test_package_init_change_invalidates_source_resolution(self):
        package = self.root / 'pkg'
        package.mkdir()
        (package / '__init__.py').write_text('VALUE=1\n')
        (package / 'a.py').write_text('from . import VALUE\n')
        sources, errors = p.source_closure(self.root, 'pkg.a')
        self.assertFalse(errors)
        self.assertIn(str(package / '__init__.py'), sources)
        (package / '__init__.py').write_text('VALUE=2\n')
        changed, _ = p.source_closure(self.root, 'pkg.a')
        self.assertNotEqual(changed, sources)

    def test_explicit_node_selection_and_unknown_id(self):
        self.assertEqual(p.select_jobs(self.plan, nodes=['B03']), [self.job])
        with self.assertRaisesRegex(ValueError, 'unknown requested science'):
            p.select_jobs(self.plan, nodes=['B99'])
        with self.assertRaisesRegex(ValueError, 'explicit'):
            p.select_jobs(self.plan)


if __name__ == '__main__':
    unittest.main()
