"""Run the bounded R150 native application and preserve every actual attempt.

Default is dry-run. Execution uses two native processes, each with two Rayon
threads. Existing completed results are reused only after byte verification;
failed/incomplete attempts require --retry and are never overwritten.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import time
import traceback

from scripts.r150.stage import ROOT, DOC, sha, write_json
from scripts.r150.prepare import verify
from scripts.r150.native_io import read_native, read_temperature, write_compact
from scripts.r150.analyze_observer import analyze_observer
from scripts.r150.analyze_mixture import analyze_mixture

CODE_FILES = ('scripts/r150/campaign.py', 'scripts/r150/native_io.py',
              'scripts/r150/analyze_observer.py', 'scripts/r150/analyze_mixture.py',
              'scripts/r150/projection.py', 'htt/obsstat/spectral_observables.py')


def checked_job(job):
    if not re.fullmatch(r'[A-Za-z0-9_]+', job['id']):
        raise ValueError('unsafe job identifier')
    if job['geometry'] not in ('VIh', 'VIIh', 'FLRW') or job['group'] not in ('main', 'refine', 'mixture'):
        raise ValueError('unknown geometry or experiment group')
    if job['arm'] not in ('raw', 'actual', 'actual_rei') or job['z_observer'] not in (0, 4):
        raise ValueError('unknown source or observer endpoint')
    for key in ('steps', 'harmonic_lmax', 'ntheta', 'nphi', 'tail_cells'):
        if type(job[key]) is not int or job[key] <= 0:
            raise ValueError('positive integral native resolution required')
    if job['steps'] > 8192 or job['harmonic_lmax'] > 16 or job['mixture_bins'] not in (0, 64, 128):
        raise ValueError('job exceeds the declared finite experiment')
    if not 0 < job['eta_end'] < 8:
        raise ValueError('observer endpoint outside locked experiment')
    return job


def build_argv(job, plan, lock, output):
    checked_job(job)
    a = lock['anchors']
    argv = [plan['binary']['path'], '--out', str(output)]
    if job['geometry'] == 'FLRW':
        argv += ['--family', 'FLRW', '--shear', '0']
    else:
        argv += ['--lie-ic', str(ROOT / lock['geometries'][job['geometry']]['path'])]
    flags = {
        '--duration': job['eta_end'], '--steps': job['steps'],
        '--feedback': 'recoil', '--collision': 'sdirk2', '--lie-update': 'congruence',
        '--omega-lambda': a['omega_lambda_emit'], '--dust-fraction': a['dust_fraction'],
        '--baryon-fraction': .157, '--neutrino-fraction': lock['neutrino_fraction'],
        '--ionization': ROOT / plan['tables'][job['table_key']]['path'],
        '--n-h-emit-m3': a['n_h_emit_m3'], '--h-emit-s': a['h_emit_s'],
        '--observer-frame': 'host', '--route': 'harmonic',
        '--harmonic-lmax': job['harmonic_lmax'], '--harmonic-ntheta': job['ntheta'],
        '--harmonic-nphi': job['nphi'], '--nmu': 8, '--nphi': 16, '--lmax': 4,
        '--los-lmax': 8, '--los-ntheta': 24, '--los-nphi': 48,
        '--recombination': 'table', '--spectral-moments': 'harmonic',
        '--spectral-lmax': job['harmonic_lmax'], '--spectral-ntheta': job['ntheta'],
        '--spectral-nphi': job['nphi'],
    }
    if job['mixture_bins']:
        flags.update({'--temperature-mixture': job['mixture_bins'],
                      '--temperature-log-extent': job['mixture_extent'],
                      '--temperature-nmu': job['mixture_ntheta'],
                      '--temperature-nphi': job['mixture_nphi']})
    for key, value in flags.items():
        argv += [key, str(value)]
    return argv


def snapshot_inputs(job, plan, lock):
    verify(lock)
    if sha(DOC / 'SOURCE_LOCK.json') != plan['source_lock_sha256']:
        raise ValueError('source lock changed since planning')
    table = plan['tables'][job['table_key']]
    if sha(ROOT / table['path']) != table['sha256']:
        raise ValueError('native electron table changed')
    if plan['binary'] != lock['binary']:
        raise ValueError('plan and source executable disagree')
    return {'plan_sha256': sha(DOC / 'PLAN.json'),
            'source_lock_sha256': plan['source_lock_sha256'],
            'table_sha256': table['sha256'], 'binary_sha256': plan['binary']['sha256'],
            'code_sha256': {p: sha(ROOT / p) for p in CODE_FILES}}


def read_completed(directory, inputs):
    receipt = directory / 'RUN.json'
    if not receipt.is_file():
        return None
    row = json.loads(receipt.read_text())
    if row['status'] != 'completed':
        return None
    if row['inputs'] != inputs:
        raise ValueError('completed result belongs to different inputs or analysis code')
    for name, item in row['artifacts'].items():
        p = directory / name
        if p.parent != directory or not p.is_file() or p.stat().st_size != item['bytes'] or sha(p) != item['sha256']:
            raise ValueError('completed artifact missing or changed')
    return row


def run_one(job, plan, lock, retry=False):
    checked_job(job)
    inputs = snapshot_inputs(job, plan, lock)
    parent = ROOT / plan['results_root'] / job['id']
    parent.mkdir(parents=True, exist_ok=True)
    attempts = sorted(p for p in parent.glob('attempt_*') if p.is_dir())
    if attempts:
        completed = read_completed(attempts[-1], inputs)
        if completed is not None:
            return completed
        if not retry:
            raise RuntimeError(f"{job['id']}: failed/incomplete attempt retained; use --retry explicitly")
    attempt = f'attempt_{len(attempts):04d}'
    directory = parent / attempt
    raw = Path(plan['run_root']) / job['id'] / attempt
    directory.mkdir(exist_ok=False)
    raw.mkdir(parents=True, exist_ok=False)
    output = raw / 'native'
    argv = build_argv(job, plan, lock, output)
    row = {'schema': 'htt.r150.native_attempt.1', 'job': job, 'inputs': inputs,
           'attempt': attempt, 'argv': argv, 'raw_directory': str(raw),
           'result_directory': str(directory.relative_to(ROOT)),
           'started_utc': datetime.now(timezone.utc).isoformat(), 'artifacts': {}}
    write_json(directory / 'START.json', row)
    start = time.monotonic()
    phase = 'execution'
    try:
        env = dict(os.environ, RAYON_NUM_THREADS='2', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        with (raw / 'stdout.txt').open('w') as stdout, (raw / 'stderr.txt').open('w') as stderr:
            proc = subprocess.run(argv, stdout=stdout, stderr=stderr, env=env,
                                  timeout=plan['timeout_per_job_s'], check=False)
        row['exit_code'] = proc.returncode
        row['native_wall_s'] = time.monotonic() - start
        if proc.returncode:
            raise RuntimeError('native executable failed; stderr is retained in raw directory')
        phase = 'native_import'
        arrays, native = read_native(output, eta_end=job['eta_end'], geometry=job['geometry'])
        row['native'] = native
        if job['mixture_bins']:
            arrays.update(read_temperature(output))
        write_compact(directory / 'NATIVE.npz', arrays)
        phase = 'analysis'
        summary, fields = analyze_observer(arrays, native)
        write_json(directory / 'OBSERVER.json', summary)
        if job['mixture_bins']:
            mixture, more = analyze_mixture(arrays, native, job['eta_end'])
            if set(fields) & set(more):
                raise ValueError('duplicate observer/mixture derived field')
            fields.update(more)
            write_json(directory / 'MIXTURE.json', mixture)
        write_compact(directory / 'FIELDS.npz', fields)
        if snapshot_inputs(job, plan, lock) != inputs:
            raise ValueError('inputs changed during native execution or reduction')
        row['status'] = 'completed'
    except Exception as exc:
        row.update(status=phase + '_failed', error=repr(exc), traceback=traceback.format_exc())
    row['wall_s'] = time.monotonic() - start
    row['finished_utc'] = datetime.now(timezone.utc).isoformat()
    row['native_output_sha256'] = {p.name: sha(p) for p in sorted(output.glob('*')) if p.is_file()}
    row['log_sha256'] = {p.name: sha(p) for p in sorted(raw.glob('*.txt'))}
    row['artifacts'] = {p.name: {'sha256': sha(p), 'bytes': p.stat().st_size}
                        for p in sorted(directory.iterdir()) if p.is_file()}
    write_json(directory / 'RUN.json', row)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--group', choices=('main', 'refine', 'mixture', 'all'), default='all')
    parser.add_argument('--job', action='append', default=[])
    parser.add_argument('--retry', action='store_true')
    args = parser.parse_args()
    plan = json.loads((DOC / 'PLAN.json').read_text())
    lock = verify()
    jobs = [checked_job(j) for j in plan['jobs']
            if (args.group == 'all' or j['group'] == args.group) and (not args.job or j['id'] in args.job)]
    if not jobs or (args.job and set(args.job) != {j['id'] for j in jobs}):
        raise ValueError('no jobs, unknown job, or group/job mismatch')
    if not args.execute:
        print(json.dumps({'mode': 'dry_run', 'jobs': [j['id'] for j in jobs], 'workers': 2}))
        return
    Path(plan['run_root']).mkdir(parents=True, exist_ok=True)
    with (Path(plan['run_root']) / '.campaign.lock').open('a') as guard:
        fcntl.flock(guard.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(run_one, j, plan, lock, args.retry): j for j in jobs}
            for future in as_completed(futures):
                job = futures[future]
                try:
                    result = future.result()
                    item = {'id': job['id'], 'status': result['status'],
                            'result_directory': result['result_directory'], 'wall_s': result['wall_s']}
                    if 'error' in result:
                        item['error'] = result['error']
                except Exception as exc:
                    item = {'id': job['id'], 'status': 'dispatch_failed', 'error': repr(exc)}
                rows.append(item)
                print(json.dumps(item), flush=True)
                write_json(DOC / ('CAMPAIGN_' + args.group.upper() + '.json'),
                           {'schema': 'htt.r150.campaign.1', 'selected': len(jobs), 'finished': len(rows),
                            'workers': 2, 'runs': sorted(rows, key=lambda r: r['id'])})
        if any(r['status'] != 'completed' for r in rows):
            raise SystemExit(2)


if __name__ == '__main__':
    main()
