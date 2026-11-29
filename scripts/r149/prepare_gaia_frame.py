"""Build a seven-column R108 Gaia frame input from locally acquired DR3 source tables."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np


FLAGS_SHA = '0f3615fe2c9d42d83401ad23e0ca4f28a98f57c2beb9161e2cc5fca8f6133289'
REFERENCE_SHA = 'e69cfff82f762c00d1d6a259c6d003fd20f805f3b1fcd4acc81d847c485120c0'
SLICE_MANIFEST_SHA = '8c684b5b8233a8eab8043883db6fabad5615fb5a0e3b16b83bf29c57fdf56364'
COLUMNS = ('ra', 'dec', 'ra_error', 'dec_error', 'ra_dec_corr')
UNITS = ('deg', 'deg', 'mas', 'mas', None)
HISTORICAL_SHA = '914013c61ced4bb544c19e5a34d82183e5d7849a3b0e76ed29150bef7867b7d7'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical_sha(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def selected_positions(flag_ids, flag_sx, ref_ids, ra, dec):
    flag_ids, flag_sx, ref_ids = map(np.asarray, (flag_ids, flag_sx, ref_ids))
    if (flag_ids.ndim != 1 or ref_ids.ndim != 1 or flag_ids.dtype.kind not in 'iu'
            or ref_ids.dtype.kind not in 'iu' or flag_sx.shape != flag_ids.shape
            or flag_sx.dtype.kind != 'b'):
        raise ValueError('Expected integral source IDs and boolean S/X flags')
    if len(np.unique(flag_ids)) != len(flag_ids) or len(np.unique(ref_ids)) != len(ref_ids):
        raise ValueError('Duplicate source ID in membership or full astrometry')
    ids = np.sort(flag_ids[flag_sx])
    order = np.argsort(ref_ids)
    loc = np.searchsorted(ref_ids[order], ids)
    if len(ids)==0 or np.any(loc==len(ref_ids)) or not np.array_equal(ref_ids[order[loc]],ids):
        raise ValueError('Missing S/X match in full astrometry')
    coords = np.column_stack((ra,dec))
    if coords.shape != (len(ref_ids),2):
        raise ValueError('Malformed reference RA/Dec')
    selected = coords[order[loc]]
    if not np.isfinite(selected).all():
        raise ValueError('Invalid reference sky position')
    return ids,selected


def slice_manifest(receipts):
    rows = [json.loads(line) for line in receipts.splitlines() if line.strip()]
    selected = [{k:r[k] for k in ('name','rows','bytes','sha256')} for r in rows
                if r.get('id')=='D10_D08G_aip' and r.get('status')=='FETCHED']
    selected.sort(key=lambda r:r['name'])
    if canonical_sha(selected) != SLICE_MANIFEST_SHA:
        raise ValueError('Changed AIP slice receipt manifest')
    return selected


def selected_slice(payload, wanted):
    """Parse one authenticated TABLEDATA slice; convert only the selected rows."""
    root = ElementTree.fromstring(payload)
    tables = root.findall('.//{*}TABLE')
    if len(tables)!=1:
        raise ValueError('Expected one AIP VOTable table')
    table = tables[0]
    fields = table.findall('./{*}FIELD')
    names = [f.get('name') for f in fields]
    required = ('source_id',*COLUMNS)
    if len(set(names)) != len(names) or any(k not in names for k in required):
        raise ValueError('Missing or duplicate required VOTable columns')
    idx = [names.index(k) for k in required]
    if fields[idx[0]].get('datatype') != 'long':
        raise ValueError('VOTable source_id must be a 64-bit integer')
    types = []
    for i,unit in zip(idx[1:],UNITS,strict=True):
        descriptor = fields[i]
        if descriptor.get('unit') != unit or descriptor.get('datatype') not in ('float','double'):
            raise ValueError('Unexpected position/covariance column unit or datatype')
        types.append(np.float32 if descriptor.get('datatype')=='float' else np.float64)
    td = table.find('./{*}DATA/{*}TABLEDATA')
    if td is None:
        raise ValueError('Expected source TABLEDATA serialization')
    out = []
    for row in td:
        sid = int(row[idx[0]].text)
        if sid in wanted:
            vals = [cast(row[i].text) if row[i].text else np.nan
                    for i,cast in zip(idx[1:],types,strict=True)]
            out.append((sid,vals))
    return len(td),out


def combine(ids, reference, rows):
    result = {}
    for sid, values in rows:
        if sid in result:
            raise ValueError(f'Duplicate S/X row among AIP slices: {sid}')
        result[sid] = values
    if set(result) != set(ids.tolist()):
        raise ValueError('Missing or unexpected S/X ID among AIP slices')
    values = np.array([result[sid] for sid in ids],dtype=float)
    if values.shape != (len(ids),5) or not np.isfinite(values).all():
        raise ValueError('Invalid selected position/covariance in AIP source')
    if np.any(values[:,2:4]<=0) or np.any(abs(values[:,4])>1):
        raise ValueError('Out-of-range selected position covariance')
    diff = np.abs(values[:,:2]-reference)
    # Degree-valued decimal exports are compared with the independent pinned FITS.
    if np.max(diff)>5e-12:
        raise ValueError('AIP positions disagree with joined full-CRF3 positions')
    return values,np.max(diff,axis=0)


def prepare(flags_path, reference_path, receipts_path, slice_dir, output_dir):
    from astropy.io import fits

    flags_path,reference_path,receipts_path,slice_dir,output_dir = map(
        Path,(flags_path,reference_path,receipts_path,slice_dir,output_dir))
    if sha(flags_path)!=FLAGS_SHA or sha(reference_path)!=REFERENCE_SHA:
        raise ValueError('Changed pinned membership or reference FITS')
    with fits.open(flags_path,memmap=True) as f, fits.open(reference_path,memmap=True) as a:
        ids,ref = selected_positions(f[1].data['source_id'],f[1].data['icrf3sx'],
                                     a[1].data['source_id'],a[1].data['ra'],a[1].data['dec'])
    if len(ids)!=3142:
        raise ValueError('Expected 3142 S/X flagged sources')
    raw_receipts = receipts_path.read_bytes()
    manifest = slice_manifest(raw_receipts.decode())
    selected = set(ids.tolist())
    rows = []
    for record in manifest:
        source = slice_dir/record['name']
        blob = source.read_bytes()
        if len(blob)!=record['bytes'] or hashlib.sha256(blob).hexdigest()!=record['sha256']:
            raise ValueError(f'Changed source slice {source.name}')
        n,partial = selected_slice(blob,selected)
        if n!=record['rows']:
            raise ValueError(f'Wrong source row count in {source.name}')
        rows.extend(partial)
    values, max_gap = combine(ids,ref,rows)
    columns = [fits.Column(name='source_id',array=ids,format='K'),
               fits.Column(name='icrf3sx',array=np.ones(len(ids),dtype=bool),format='L')]
    for i,(name,unit) in enumerate(zip(COLUMNS,UNITS,strict=True)):
        columns.append(fits.Column(name=name,array=values[:,i],format='D',unit=unit))
    output_dir.mkdir(parents=True,exist_ok=True)
    target=output_dir/'ICRF3SX_FRAME_INPUT.fits'
    receipt=output_dir/'GAIA_FRAME_INPUT_PROVENANCE.json'
    if target.exists() or receipt.exists():
        raise FileExistsError('Expected a fresh preparation output directory')
    fits.BinTableHDU.from_columns(columns).writeto(target,overwrite=False)
    with fits.open(target,memmap=True) as h:
        readback=h[1].data
        if (not np.array_equal(readback['source_id'],ids) or not readback['icrf3sx'].all()
                or any(not np.array_equal(readback[k],values[:,i]) for i,k in enumerate(COLUMNS))):
            raise ArithmeticError('FITS output did not reproduce the validated joined values')
    result={'schema':'htt.r149.gaia_frame_input.1','rows':len(ids),'sort':'ascending Gaia DR3 source_id',
            'source_flags':{'path':str(flags_path),'sha256':FLAGS_SHA},
            'reference_positions':{'path':str(reference_path),'sha256':REFERENCE_SHA},
            'acquisition_receipts':{'path':str(receipts_path),'sha256':hashlib.sha256(raw_receipts).hexdigest()},
            'slice_dir':str(slice_dir),'slice_manifest_sha256':SLICE_MANIFEST_SHA,'slices':manifest,
            'selected_id_sha256_i64_little_endian':hashlib.sha256(ids.astype('<i8').tobytes()).hexdigest(),
            'max_abs_AIP_minus_reference_ra_dec_deg':max_gap.tolist(),
            'value_sources':'S/X membership from D10F FITS. Coordinates, errors and correlation from the AIP DR3 slices. Positions checked against full CRF3 FITS for every selected ID. Error and correlation values retain the declared VOTable scalar precision.',
            'historical_D08G_sha256':HISTORICAL_SHA,'historical_comparison':'Same Gaia DR3 table join, S/X selection predicate, row count and seven inputs consumed by the frame estimator. Historical 3142 source IDs and cell values are unavailable for direct comparison. Historical bytes and exact historical estimator replay are unverified.',
            'output':{'path':str(target),'sha256':sha(target),'bytes':target.stat().st_size},
            'scope':'Fresh input preparation only. No frame fit, astrometric null calibration or physical acceptance.'}
    with receipt.open('x') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print(json.dumps({'rows':len(ids),'output':str(target),'sha256':result['output']['sha256']}))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('flags','reference','receipts','slice-dir','output-dir'):
        parser.add_argument('--'+name,required=True,type=Path)
    a=parser.parse_args(argv)
    prepare(a.flags,a.reference,a.receipts,a.slice_dir,a.output_dir)


if __name__=='__main__':
    main()
