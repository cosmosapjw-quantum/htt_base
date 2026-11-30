"""Bounded self-check of the C10 hard-link reader, without native runs."""
import hashlib
import io
import os
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest

from scripts.r151.closeout import _verified_run_reader, verify_archive_stream, RUN
import json


PAYLOAD = b'R151 exact archive payload\x00\xff\n'


def identity(payload=PAYLOAD):
    return {'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()}


def archive(entries):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w') as out:
        for name, kind, value in entries:
            member = tarfile.TarInfo(name)
            member.type, member.mode = kind, 0o751
            if kind == tarfile.REGTYPE:
                member.size = len(value)
                out.addfile(member, io.BytesIO(value))
            else:
                member.linkname = value
                out.addfile(member)
    buffer.seek(0)
    return tarfile.open(fileobj=buffer, mode='r:')


class RestoreReaderTests(unittest.TestCase):
    def test_actual_default_tar_hard_link_materializes_regular_files(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            original = root/'original'; original.write_bytes(PAYLOAD)
            alias = root/'alias'; os.link(original, alias)
            path = root/'fixture.tar.gz'
            with tarfile.open(path, 'w:gz') as out:
                out.add(original, arcname='analysis_runs/native_build/original', recursive=False)
                out.add(alias, arcname='analysis_runs/native_build/alias', recursive=False)
            manifest = {f'native_build/{name}': identity() for name in ('original', 'alias')}
            destination = root/'restored'; destination.mkdir()
            with tarfile.open(path, 'r:gz') as inp:
                self.assertTrue(inp.getmember('analysis_runs/native_build/alias').islnk())
                read = _verified_run_reader(inp, manifest)
                for name in manifest:
                    content, mode = read(name)
                    target = destination/name; target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open('xb') as output:
                        output.write(content)
                    target.chmod(mode)
            restored = [destination/name for name in manifest]
            self.assertNotEqual(restored[0].stat().st_ino, restored[1].stat().st_ino)
            for target in restored:
                self.assertTrue(stat.S_ISREG(target.lstat().st_mode))
                self.assertEqual(target.stat().st_nlink, 1)
                self.assertEqual(identity(target.read_bytes()), identity())

    def test_internal_chain_and_empty_regular_file(self):
        with archive([('analysis_runs/a', tarfile.LNKTYPE, 'analysis_runs/b'),
                      ('analysis_runs/b', tarfile.LNKTYPE, 'analysis_runs/c'),
                      ('analysis_runs/c', tarfile.REGTYPE, PAYLOAD),
                      ('analysis_runs/empty', tarfile.REGTYPE, b'')]) as inp:
            read = _verified_run_reader(inp, {**{n: identity() for n in 'abc'}, 'empty': identity(b'')})
            self.assertEqual(read('a'), (PAYLOAD, 0o751))
            self.assertEqual(read('empty'), (b'', 0o751))

    def test_rejects_external_and_noncanonical_link_targets(self):
        targets = ['/analysis_runs/b', '../analysis_runs/b', 'repo/b',
                   'analysis_runs/../repo/b', 'analysis_runs/./b',
                   'analysis_runs//b', 'analysis_runs/b/../../outside',
                   'analysis_runs/\\b', 'analysis_runs/b\x00suffix']
        # Tar fields truncate NUL; exercise that target through the in-memory TarInfo.
        for target in targets:
            with self.subTest(target=target), archive([
                    ('analysis_runs/a', tarfile.LNKTYPE, 'analysis_runs/b'),
                    ('analysis_runs/b', tarfile.REGTYPE, PAYLOAD)]) as inp:
                inp.getmember('analysis_runs/a').linkname = target
                read = _verified_run_reader(inp, {'a': identity(), 'b': identity()})
                with self.assertRaises(ValueError):
                    read('a')

    def test_rejects_link_outside_manifest_at_any_hop(self):
        for target in ['analysis_runs/unlisted', 'repo/external']:
            with self.subTest(target=target), archive([
                    ('analysis_runs/a', tarfile.LNKTYPE, 'analysis_runs/b'),
                    ('analysis_runs/b', tarfile.LNKTYPE, target)]) as inp:
                read = _verified_run_reader(inp, {'a': identity(), 'b': identity()})
                with self.assertRaises(ValueError):
                    read('a')

    def test_rejects_symlink_directory_and_fifo(self):
        for kind in [tarfile.SYMTYPE, tarfile.DIRTYPE, tarfile.FIFOTYPE]:
            with self.subTest(kind=kind), archive([('analysis_runs/a', kind, 'analysis_runs/a')]) as inp:
                read = _verified_run_reader(inp, {'a': identity()})
                with self.assertRaises(ValueError):
                    read('a')

    def test_rejects_cycles(self):
        for target in ['analysis_runs/a', 'analysis_runs/b']:
            with self.subTest(target=target), archive([
                    ('analysis_runs/a', tarfile.LNKTYPE, target),
                    ('analysis_runs/b', tarfile.LNKTYPE, 'analysis_runs/a')]) as inp:
                read = _verified_run_reader(inp, {'a': identity(), 'b': identity()})
                with self.assertRaises(ValueError):
                    read('a')

    def test_rejects_wrong_size_and_hash_before_write(self):
        for row in [{'bytes': len(PAYLOAD)+1, 'sha256': identity()['sha256']},
                    {'bytes': len(PAYLOAD), 'sha256': '0'*64}]:
            with self.subTest(row=row), tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
                target = Path(directory)/'must_not_be_written'
                with archive([('analysis_runs/a', tarfile.REGTYPE, PAYLOAD)]) as inp:
                    read = _verified_run_reader(inp, {'a': row})
                    with self.assertRaises(ValueError):
                        content, _ = read('a')
                        target.write_bytes(content)
                self.assertFalse(target.exists())

    def test_rejects_wrong_intermediate_manifest_identity(self):
        with archive([('analysis_runs/a', tarfile.LNKTYPE, 'analysis_runs/b'),
                      ('analysis_runs/b', tarfile.LNKTYPE, 'analysis_runs/c'),
                      ('analysis_runs/c', tarfile.REGTYPE, PAYLOAD)]) as inp:
            manifest = {n: identity() for n in 'abc'}
            manifest['b']['sha256'] = '0'*64
            with self.assertRaises(ValueError):
                _verified_run_reader(inp, manifest)('a')

    def test_rejects_duplicate_missing_and_unlisted_members(self):
        cases = [[('analysis_runs/a', tarfile.REGTYPE, PAYLOAD)]*2,
                 [], [('analysis_runs/a', tarfile.REGTYPE, PAYLOAD),
                      ('analysis_runs/unlisted', tarfile.REGTYPE, PAYLOAD)]]
        for entries in cases:
            with self.subTest(entries=entries), archive(entries) as inp:
                with self.assertRaises(ValueError):
                    _verified_run_reader(inp, {'a': identity()})

    def test_rejects_noncanonical_manifest_paths(self):
        for name in ['', '/a', '../a', 'x/../a', 'x/./a', 'x//a', 'x\\a', 'a\x00b']:
            with self.subTest(name=name), archive([]) as inp:
                with self.assertRaises(ValueError):
                    _verified_run_reader(inp, {name: identity()})

    def test_rejects_bad_manifest_identities(self):
        for row in [{'bytes': -1, 'sha256': '0'*64},
                    {'bytes': True, 'sha256': '0'*64},
                    {'bytes': 1, 'sha256': 'not-a-digest'}]:
            with self.subTest(row=row), archive([]) as inp:
                with self.assertRaises(ValueError):
                    _verified_run_reader(inp, {'a': row})


class StreamReadbackTests(unittest.TestCase):
    def check_fixture(self, payload=PAYLOAD, link='analysis_runs/a'):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'archive.tar.gz'
            manifest = {name: identity() for name in ('analysis_runs/a', 'analysis_runs/b')}
            metadata = {'schema': 'htt.r151.archive_members.1', 'run_root': str(RUN), 'members': manifest}
            header = json.dumps(metadata).encode()
            with tarfile.open(path, 'w:gz') as out:
                m = tarfile.TarInfo('SNAPSHOT_MANIFEST.json'); m.size = len(header)
                out.addfile(m, io.BytesIO(header))
                m = tarfile.TarInfo('analysis_runs/a'); m.size = len(payload)
                out.addfile(m, io.BytesIO(payload))
                m = tarfile.TarInfo('analysis_runs/b'); m.type = tarfile.LNKTYPE; m.linkname = link
                out.addfile(m)
            return verify_archive_stream(path)

    def test_stream_reads_payload_and_checks_hardlink_identity(self):
        metadata, payload, result = self.check_fixture()
        self.assertEqual(json.loads(payload), metadata)
        self.assertEqual(result['regular_members'], 1)
        self.assertEqual(result['hard_link_members'], 1)
        self.assertEqual(result['payload_bytes'], 2*len(PAYLOAD))

    def test_stream_rejects_changed_payload(self):
        with self.assertRaises(ValueError):
            self.check_fixture(payload=b'x'*len(PAYLOAD))

    def test_stream_rejects_escaping_hardlink(self):
        with self.assertRaises(ValueError):
            self.check_fixture(link='../outside')


if __name__ == '__main__':
    unittest.main(verbosity=2)
