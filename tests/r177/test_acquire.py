import io
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from scripts.r177.acquire_minimal import Source, inspect_payload, validate_identity, fetch


class Response(io.BytesIO):
    def __init__(self, payload, url, headers=None):
        super().__init__(payload)
        self.url = url
        self.headers = headers or {}
    def geturl(self):
        return self.url


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.payload = b'# L TT TE EE BB PP\n2 1016.73 1 1 1 1\n3 963.727 1 1 1 1\n'
        self.source = Source('small', 'https://irsa.ipac.caltech.edu/example.txt', 'theory.txt', 'fiducial_dl', len(self.payload), 1000, None, None, 'test', 'theory only')
    def test_dl_to_cl_units(self):
        meta = inspect_payload(self.payload, self.source)
        self.assertAlmostEqual(meta['TT_C2_microkelvin2'], 1064.717166269235, places=5)
        self.assertEqual(meta['role'], 'fiducial theory, not observed/noise covariance')
    def test_checksum_and_size_fail_closed(self):
        with self.assertRaises(ValueError):
            validate_identity(self.payload, replace(self.source, sha256='0'*64))
        with self.assertRaises(ValueError):
            validate_identity(self.payload+b'X', self.source)
    def test_invalid_schema_not_caching(self):
        data = b'<html>not an input</html>'
        src = replace(self.source, exact_bytes=len(data))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                fetch(src, Path(d), opener=lambda *a, **k: Response(data, src.url))
            self.assertFalse((Path(d)/src.filename).exists())
    def test_existing_cache_verified_and_no_network(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/self.source.filename;p.write_bytes(self.payload)
            rec=fetch(self.source,Path(d),opener=lambda *a,**k: self.fail('network used'))
            self.assertTrue(rec['cache_hit'])
            p.write_bytes(b'x'*len(self.payload))
            with self.assertRaises(ValueError):
                fetch(self.source,Path(d),opener=lambda *a,**k: self.fail('network used'))
    def test_download_budget_and_redirect(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                fetch(self.source,Path(d),opener=lambda *a,**k: Response(self.payload,self.source.url,{'Content-Length':'1001'}))
            with self.assertRaises(ValueError):
                fetch(self.source,Path(d),opener=lambda *a,**k: Response(self.payload,'http://bad.example/a'))


if __name__ == '__main__':
    unittest.main()
