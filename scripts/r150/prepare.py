"""Materialize the exact previous REC/REI source and native BASS receiver."""
from pathlib import Path
import json
import shutil
import subprocess
from scripts.r150.stage import ROOT, DOC, sha, write_json

PREVIOUS = DOC.parent/'R148_LOCALIZED_RESPONSE_ATLAS_20261129'
RUN = Path('/home/cosmosapjw/htt-r150-analysis')


def prepare():
    target = DOC/'INPUTS'
    if target.exists():
        raise FileExistsError('R150 inputs already exist; verify instead of overwriting')
    restore = json.loads((PREVIOUS/'C2_RESTORE.json').read_text())
    old = Path(restore['scratch'])
    tables = json.loads((PREVIOUS/'C5_INPUTS.json').read_text())['tables']
    atlas = json.loads((PREVIOUS/'C6_ATLAS.json').read_text())['runs']
    a = json.loads((DOC.parent/'R145_NATIVE_THREE_OWNER_OBSERVABLE_20261129/INPUT_LOCK.json').read_text())
    target.mkdir()
    (RUN/'binaries').mkdir(exist_ok=False)
    inputs = {}
    for name in ('raw','VIh_actual','REC_full','REI_full'):
        row = tables[name]
        src = old/row['path']
        if sha(src) != row['sha256']:
            raise ValueError(f'previous source changed: {src}')
        dst = target/(name+'.tsv')
        shutil.copyfile(src,dst)
        if sha(dst) != row['sha256']:
            raise ValueError('source copy mismatch')
        inputs[name] = {'path':str(dst.relative_to(ROOT)), 'sha256':sha(dst),
                        'origin':str(src), 'source_scope':row['scope']}
    geometries = {}
    for name in ('VIh','VIIh'):
        row = atlas[f'{name}_1600_high_raw']
        src = Path(row['argv'][row['argv'].index('--lie-ic')+1])
        if sha(src) != row['lie_sha256']:
            raise ValueError('Lie initial data changed')
        dst = target/(name+'.lie')
        shutil.copyfile(src,dst)
        geometries[name] = {'path':str(dst.relative_to(ROOT)), 'sha256':sha(dst),
                            'initial_geometry':row['initial_geometry']}
    binary = restore['binaries']['homogeneous_sky']
    if sha(binary['path']) != binary['sha256']:
        raise ValueError('native executable changed')
    dst = RUN/'binaries/homogeneous_sky'
    shutil.copy2(binary['path'],dst)
    if sha(dst) != binary['sha256']:
        raise ValueError('binary copy mismatch')
    lock = {'schema':'htt.r150.sources.1','tables':inputs,'geometries':geometries,
            'binary':{'path':str(dst),'sha256':sha(dst),'origin':binary['path']},
            'anchors':a['anchors'],'neutrino_fraction':a['neutrino_fraction'],
            'baseline_for_geometry':{'VIh':'VIh_actual','VIIh':'REC_full','FLRW':'raw'},
            'scope':'exact source copies; separate conditional late completion',
            'prior_input_index_sha256':sha(PREVIOUS/'C5_INPUTS.json'),
            'R146_VIIh_baseline_sha256':json.loads((DOC.parent/'R146_GEOMETRY_SOURCE_FACTORIZATION_20261129/C5_INPUTS.json').read_text())['tables']['new_VIIh_ZERO']['sha256']}
    if lock['R146_VIIh_baseline_sha256'] != inputs['REC_full']['sha256']:
        raise ValueError('geometry-specific VIIh REC source mismatch')
    write_json(DOC/'SOURCE_LOCK.json',lock)
    return lock


def verify(lock=None):
    lock = lock or json.loads((DOC/'SOURCE_LOCK.json').read_text())
    for row in [*lock['tables'].values(),*lock['geometries'].values(),lock['binary']]:
        p=Path(row['path'])
        if not p.is_absolute():p=ROOT/p
        if not p.is_file() or sha(p)!=row['sha256']:
            raise ValueError(f'locked input missing/changed: {p}')
    return lock


if __name__=='__main__':
    lock=verify(prepare())
    print(json.dumps({'status':'copied_and_byte_verified','source_tables':len(lock['tables']),
                      'Lie_geometries':len(lock['geometries']),'binary':lock['binary']}))
