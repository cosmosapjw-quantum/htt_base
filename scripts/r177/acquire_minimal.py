"""Acquire two small public, non-observational R177 reference inputs.

No credentials, archive extraction, bulk survey download or inferred covariance.
Run from htt_base: python -m scripts.r177.acquire_minimal --cache PATH --receipt PATH.
Provider ETags are recorded as HTTP metadata, never treated as checksums.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import tempfile
import time
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    filename: str
    kind: str
    exact_bytes: int
    max_bytes: int
    sha256: str | None
    git_blob_sha1: str | None
    version: str
    role: str


SOURCES = (
    Source('planck_pr3_fiducial',
           'https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/cosmoparams/COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt',
           'planck_pr3_fiducial_Dl.txt', 'fiducial_dl', 205647, 250000,
           '50eecd4422e22026070bdacf9fa8a7e7ef3badf4fa50fffea040df669715cf51', None, 'Planck PR3 R3.01', 'fiducial theoretical sky, not noise or a measured sky'),
    Source('bianchi_vii_h_fixture',
           'https://raw.githubusercontent.com/astro-informatics/bianchi/1c90b9867b96eedf93983e33de72b3394f39d58e/test/sky_bianchi_test_mK.fits',
           'bianchi_vii_h_fixture_mK.fits', 'healpix_mK', 204480, 250000,
           '0f7fea380c064e27e9b1faea4a12b2a6a3617226a1eb15ba9f4fd9bed59e5213', '9c99cd6c0a44a45987bf09e2d75fedf60dd7ba59',
           'astro-informatics/bianchi 1c90b9867b96eedf93983e33de72b3394f39d58e',
           'one deterministic VII_h simulation fixture, not an observed Bianchi signal'),
)
ALLOWED_HOSTS = frozenset(('irsa.ipac.caltech.edu', 'raw.githubusercontent.com'))


def validate_identity(data: bytes, source: Source) -> dict:
    if len(data) != source.exact_bytes or len(data) > source.max_bytes:
        raise ValueError(f'{source.name}: unexpected byte length {len(data)}')
    digest = hashlib.sha256(data).hexdigest()
    blob = hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()
    if source.sha256 is not None and digest != source.sha256:
        raise ValueError(f'{source.name}: SHA-256 mismatch')
    if source.git_blob_sha1 is not None and blob != source.git_blob_sha1:
        raise ValueError(f'{source.name}: upstream Git blob identity mismatch')
    return {'bytes': len(data), 'sha256': digest, 'git_blob_sha1': blob,
            'provider_sha256': None,
            'sha256_scope': 'locally computed; pin becomes exact acquired-byte identity',
            'provider_git_blob_verified': source.git_blob_sha1 is not None}


def inspect_payload(data: bytes, source: Source) -> dict:
    if source.kind == 'fiducial_dl':
        try:
            text = data.decode('ascii')
            a = np.loadtxt(io.StringIO(text), comments='#', ndmin=2)
        except (ValueError, UnicodeError) as exc:
            raise ValueError('invalid spectrum text') from exc
        if a.ndim != 2 or a.shape[1] != 6 or a.shape[0] < 2 or not np.isfinite(a).all():
            raise ValueError('spectrum must have finite L TT TE EE BB PP columns')
        ell = a[:, 0]
        if not np.all(ell == np.floor(ell)) or not np.all(np.diff(ell) > 0) or ell[0] != 2:
            raise ValueError('invalid multipole sequence')
        if np.any(a[:, [1, 3, 4, 5]] < 0):
            raise ValueError('negative autospectrum')
        for l, expected in ((2, 1016.73), (3, 963.727)):
            row = a[ell == l]
            if len(row) != 1 or not math.isclose(float(row[0, 1]), expected, rel_tol=1e-10):
                raise ValueError('fiducial anchor mismatch')
        c = 2*np.pi*a[:, 1]/(ell*(ell+1))
        return {'rows': len(a), 'columns': ['L','TT','TE','EE','BB','PP'],
                'TT_C2_microkelvin2': float(c[0]), 'TT_C3_microkelvin2': float(c[1]),
                'temperature_conversion': 'C_l = 2*pi*D_l/(l*(l+1)); TT,TE,EE,BB in microkelvin^2',
                'PP_conversion': 'not performed; PP is not a temperature spectrum',
                'role': 'fiducial theory, not observed/noise covariance'}
    if source.kind == 'healpix_mK':
        if len(data) % 2880 != 0 or not data.startswith(b'SIMPLE  ='):
            raise ValueError('invalid FITS block/signature')
        from astropy.io import fits
        with fits.open(io.BytesIO(data), memmap=False) as hdus:
            arrays = []
            headers = []
            for hdu in hdus:
                headers.append({key:hdu.header.get(key) for key in
                                ('XTENSION','PIXTYPE','NSIDE','ORDERING','COORDSYS','TUNIT1') if key in hdu.header})
                if hdu.data is not None:
                    if hdu.data.dtype.names:
                        arrays.extend(np.asarray(hdu.data[key]).ravel() for key in hdu.data.dtype.names)
                    else:
                        arrays.append(np.asarray(hdu.data).ravel())
            maps = [x for x in arrays if x.size == 12*64**2 and np.issubdtype(x.dtype, np.number)]
            if len(maps) != 1 or not np.isfinite(maps[0]).all():
                raise ValueError('expected one finite NSIDE64 scalar temperature map')
            for h in headers:
                if 'NSIDE' in h and h['NSIDE'] != 64:
                    raise ValueError('unexpected NSIDE')
            return {'npix': len(maps[0]), 'nside': 64, 'headers': headers,
                    'map_min_mK': float(maps[0].min()), 'map_max_mK': float(maps[0].max()),
                    'units_authority': 'fixed-commit MILLIK test filename and author documentation; header retained',
                    'role': 'deterministic model fixture; no likelihood or detector noise'}
    raise ValueError('unknown input kind')


def fetch(source: Source, cache: Path, *, opener=urllib.request.urlopen) -> dict:
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    target = cache/source.filename
    if target.parent != cache or Path(source.filename).name != source.filename:
        raise ValueError('registry filename must be a basename')
    hit = target.exists()
    headers = {}
    final_url = source.url
    if hit:
        if target.stat().st_size > source.max_bytes:
            raise ValueError('cached input exceeds budget')
        data = target.read_bytes()
    else:
        req = urllib.request.Request(source.url, headers={'User-Agent':'HTT-R177-minimal-scientific-input/1.0'})
        start = time.monotonic()
        with opener(req, timeout=20) as response:
            final_url = response.geturl()
            p = urllib.parse.urlparse(final_url)
            if p.scheme != 'https' or p.hostname not in ALLOWED_HOSTS:
                raise ValueError('unapproved redirect destination')
            headers = {k:response.headers.get(k) for k in ('Content-Length','ETag','Last-Modified','Content-Type')}
            if headers['Content-Length'] is not None and int(headers['Content-Length']) > source.max_bytes:
                raise ValueError('server input exceeds budget')
            chunks=[]; size=0
            while True:
                chunk = response.read(min(65536, source.max_bytes+1-size))
                if not chunk:
                    break
                size += len(chunk)
                if size > source.max_bytes or time.monotonic()-start > 60:
                    raise ValueError('input download exceeded bounded byte/time budget')
                chunks.append(chunk)
            data = b''.join(chunks)
    ident = validate_identity(data, source)
    schema = inspect_payload(data, source)
    if not hit:
        tmpname = None
        try:
            with tempfile.NamedTemporaryFile(dir=cache, prefix='.r177-', delete=False) as temp:
                tmpname=temp.name;temp.write(data);temp.flush();os.fsync(temp.fileno())
            os.replace(tmpname,target)
        finally:
            if tmpname and os.path.exists(tmpname):
                os.unlink(tmpname)
    return {'source':asdict(source), 'path':str(target.resolve()), 'cache_hit':hit,
            'retrieved_utc':datetime.now(timezone.utc).isoformat(), 'final_url':final_url,
            'http_metadata':headers, 'identity':ident, 'schema':schema}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--only',choices=[s.name for s in SOURCES])
    args=parser.parse_args()
    selected=[s for s in SOURCES if args.only is None or s.name==args.only]
    records=[fetch(s,args.cache) for s in selected]
    out={'records':records,'total_bytes':sum(r['identity']['bytes'] for r in records),
         'new_bytes':sum(r['identity']['bytes'] for r in records if not r['cache_hit']),
         'claim':'Two small non-observational reference inputs; no new sky or joint noise covariance.'}
    args.receipt.parent.mkdir(parents=True,exist_ok=True)
    args.receipt.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'receipt':str(args.receipt),'total_bytes':out['total_bytes'],'new_bytes':out['new_bytes']}))


if __name__=='__main__':
    main()
