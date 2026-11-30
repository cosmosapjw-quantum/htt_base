"""Recompute frequency observables from verified native moments, without a native build."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import numpy as np

from scripts.r151.stage import ROOT, DOC, sha, write_json
from scripts.r151.prepare import resolve
from scripts.r151.native_io import validate_higher, write_compact
from scripts.r151.analyze import analyze
from scripts.r151.bandpasses import load_common_hfi
from scripts.r151.firas import load_firas, diagnose_monopole

CODE = ('scripts/r151/reanalyse.py', 'scripts/r151/analyze.py',
        'scripts/r151/bandpasses.py', 'scripts/r151/firas.py',
        'htt/obsstat/spectral_moments.py', 'htt/obsstat/spectral_observables.py',
        'scripts/r150/projection.py', 'scripts/r150/bandpass.py')


def run(job_id, output):
    plan = json.loads((DOC/'PLAN.json').read_text())
    jobs = [j for j in plan['jobs'] if j['id'] == job_id]
    if len(jobs) != 1:
        raise ValueError('exact planned job identifier required')
    job = jobs[0]
    candidates = []
    for path in sorted((DOC/'RESULTS'/job_id).glob('attempt_*/RUN.json')):
        record = json.loads(path.read_text())
        if record.get('status') == 'completed':
            candidates.append((path, record))
    if len(candidates) != 1:
        raise ValueError('one unambiguous completed native attempt required')
    receipt, record = candidates[0]
    if record['job'] != job or record['exit_code'] != 0:
        raise ValueError('native result job or execution status mismatch')
    if record['inputs'] != record['inputs_after']:
        raise ValueError('native attempt changed its inputs')
    for name, item in record['artifacts'].items():
        path = receipt.parent/name
        if Path(name).name != name or path.is_symlink() or sha(path) != item['sha256'] or path.stat().st_size != item['bytes']:
            raise ValueError('stored native or analysis artifact identity mismatch')
    lock = json.loads((DOC/'SOURCE_LOCK.json').read_text())
    if sha(DOC/'SOURCE_LOCK.json') != plan['source_lock_sha256']:
        raise ValueError('locked source metadata changed')
    hfi = resolve(lock['hfi_rimo']['path'])
    if sha(hfi) != lock['hfi_rimo']['sha256']:
        raise ValueError('HFI observation input identity changed')
    with np.load(receipt.parent/'FIELDS.npz', allow_pickle=False) as data:
        arrays = {name:data[name] for name in data.files}
    native = json.loads((receipt.parent/'NATIVE.json').read_text())
    validate_higher(arrays, native, route=job['spectral_route'])
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    before = {name:sha(ROOT/name) for name in CODE}
    start = time.perf_counter()
    summary, values = analyze(arrays, native, job, load_common_hfi(hfi))
    source, table = load_firas(DOC/'OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt')
    fs, fv = diagnose_monopole(values['moments_IQU'], values['angular_weights'],
                              job['T_reference_K'], table, order=6,
                              center='intensity', fit_nuisance=False)
    fs['source'] = source
    write_json(output/'ANALYSIS.json', summary)
    write_compact(output/'OBSERVABLES.npz', values)
    write_json(output/'FIRAS.json', fs)
    write_compact(output/'FIRAS.npz', fv)
    after = {name:sha(ROOT/name) for name in CODE}
    if before != after:
        raise ValueError('analysis code changed during replay')
    comparison = {}
    for name in ('OBSERVABLES.npz', 'FIRAS.npz'):
        with np.load(output/name, allow_pickle=False) as current, np.load(receipt.parent/name, allow_pickle=False) as previous:
            equal_keys = set(current.files) == set(previous.files)
            comparison[name] = {'keys_equal':equal_keys,
                'all_arrays_exactly_equal':equal_keys and all(np.array_equal(current[k],previous[k]) for k in current.files)}
    result = {'schema':'htt.r151.portable_reanalysis.1', 'status':'completed',
        'job':job_id, 'source_run_receipt':str(receipt.relative_to(ROOT)),
        'source_run_sha256':sha(receipt), 'code_sha256':before,
        'source_fields_sha256':record['artifacts']['FIELDS.npz']['sha256'],
        'hfi_sha256':sha(hfi), 'firas_sha256':source['sha256'],
        'native_runs_started':0, 'native_build_required':False,
        'comparison_to_published_analysis':comparison,
        'artifacts':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(output.iterdir())},
        'wall_s':time.perf_counter()-start, 'finished_utc':datetime.now(timezone.utc).isoformat()}
    write_json(output/'REANALYSIS.json', result)
    print(json.dumps(result,allow_nan=False))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.job,args.output)
