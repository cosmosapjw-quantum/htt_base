"""Bind exact existing three-code application inputs for R151, without a rerun."""
from pathlib import Path
import json
import shutil
import subprocess
from scripts.r151.stage import ROOT, DOC, sha, write_json

PREVIOUS = DOC.parent / 'R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130'
RUN = Path('/home/cosmosapjw/htt-r151-analysis')


def resolve(path):
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


def checked(row):
    path = resolve(row['path'])
    if not path.is_file() or sha(path) != row['sha256']:
        raise ValueError(f'input missing or changed: {path}')
    return dict(row, bytes=path.stat().st_size)


def establish():
    target = DOC / 'SOURCE_LOCK.json'
    if target.exists():
        raise FileExistsError('R151 source lock already exists; verify instead')
    prior = json.loads((PREVIOUS / 'SOURCE_LOCK.json').read_text())
    plan = json.loads((PREVIOUS / 'PLAN.json').read_text())
    tables = {key: checked(row) for key, row in plan['tables'].items()}
    geometries = {key: checked(row) for key, row in prior['geometries'].items()}
    original_source = checked(dict(prior['binary'], path=prior['binary']['origin']))
    original_path = RUN / 'reference/homogeneous_sky_original'
    original_path.parent.mkdir(parents=True, exist_ok=True)
    if original_path.exists():
        raise FileExistsError('R151 original native reference already exists')
    shutil.copy2(original_source['path'], original_path)
    original = checked(dict(original_source, path=str(original_path), origin=original_source['path']))
    old = {}
    for job in plan['jobs']:
        if job['z_observer'] != 0 or job['mixture_bins']:
            continue
        p = PREVIOUS / 'RESULTS' / job['id'] / 'attempt_0000'
        r = json.loads((p / 'RUN.json').read_text())
        if r['status'] != 'completed' or r['exit_code'] != 0:
            raise ValueError('uncompleted old source used as baseline')
        native = p / 'NATIVE.npz'
        a = r['artifacts']['NATIVE.npz']
        if sha(native) != a['sha256'] or native.stat().st_size != a['bytes']:
            raise ValueError('prior native baseline changed')
        old[job['id']] = {'job': job, 'native': str(native.relative_to(ROOT)),
                          'native_sha256': sha(native), 'native_bytes': native.stat().st_size,
                          'receipt': str((p / 'RUN.json').relative_to(ROOT)),
                          'receipt_sha256': sha(p / 'RUN.json'), 'argv': r['argv']}
    response = PREVIOUS / 'OBSERVATIONAL_INPUTS/HFI_RIMO_R3.00.fits'
    expected = 'deb55a5c6f76a8578e86c122f56c3f61998b803818b09c4f3e709897881fe222'
    rimo = checked({'path': str(response.relative_to(ROOT)), 'sha256': expected})
    value = {'schema': 'htt.r151.application_sources.1', 'previous_cycle': 'R150',
             'previous_source_lock': str((PREVIOUS / 'SOURCE_LOCK.json').relative_to(ROOT)),
             'previous_source_lock_sha256': sha(PREVIOUS / 'SOURCE_LOCK.json'),
             'previous_plan_sha256': sha(PREVIOUS / 'PLAN.json'),
             'tables': tables, 'geometries': geometries, 'original_binary': original,
             'anchors': prior['anchors'], 'neutrino_fraction': prior['neutrino_fraction'],
             'baseline_for_geometry': prior['baseline_for_geometry'],
             'hfi_rimo': rimo, 'prior_native_comparators': old,
             'new_native_binary_expected_path': str(RUN / 'native_build/binaries/homogeneous_sky_m6'),
             'carrier_order': ['B3', 'B4'] + [f'M{k}' for k in range(7)],
             'numerical_parity': {'rtol': 2e-12, 'atol': 3e-15,
                                  'source': 'R150 moment-definition floating-point comparison scale',
                                  'zero_fields': 'absolute errors, no zero-denominator relative claim'},
             'native_runs_started': 0,
             'input_scope': 'exact reused source histories and named conditional tails, not newly coupled chemistry'}
    write_json(target, value)
    return value


def verify(lock=None, *, include_prior=False):
    lock = lock or json.loads((DOC / 'SOURCE_LOCK.json').read_text())
    for row in [*lock['tables'].values(), *lock['geometries'].values(),
                lock['original_binary'], lock['hfi_rimo']]:
        checked(row)
    if include_prior:
        for row in lock['prior_native_comparators'].values():
            checked({'path': row['native'], 'sha256': row['native_sha256']})
            checked({'path': row['receipt'], 'sha256': row['receipt_sha256']})
    return lock


if __name__ == '__main__':
    value = verify(establish(), include_prior=True)
    print(json.dumps({'status': 'inputs_verified', 'source_tables': len(value['tables']),
                      'prior_native_comparators': len(value['prior_native_comparators']),
                      'original_binary_sha256': value['original_binary']['sha256'],
                      'new_native_runs_started': 0}))
