"""Execute the bounded R151 native application with durable, immutable attempts.

Default is a verified dry run. Successful attempts are reused only when source,
code, binary and every portable artifact retain their recorded byte identities.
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

from scripts.r151.stage import ROOT, DOC, sha, write_json
from scripts.r151.prepare import RUN, resolve, verify
from scripts.r151.plan import GROUPS, checked_job
from scripts.r151.native_io import read_native, write_compact, lower_comparison
from scripts.r151.analyze import analyze
from scripts.r151.bandpasses import load_common_hfi
from scripts.r151.firas import load_firas, diagnose_monopole, FIRAS_SHA256, FIRAS_BYTES

CODE_FILES = (
    'scripts/r151/campaign.py', 'scripts/r151/prepare.py', 'scripts/r151/plan.py',
    'scripts/r151/native_io.py', 'scripts/r151/analyze.py', 'scripts/r151/bandpasses.py',
    'scripts/r151/firas.py',
    'htt/obsstat/spectral_moments.py', 'htt/obsstat/spectral_observables.py',
    'scripts/r150/native_io.py', 'scripts/r150/projection.py', 'scripts/r150/bandpass.py',
    'htt/src/common/native_morphology_atlas.py',
)
REQUIRED_ARTIFACTS = (
    'START.json', 'NATIVE.json', 'FIELDS.npz', 'ANALYSIS.json',
    'OBSERVABLES.npz', 'PARITY.json', 'FIRAS.json', 'FIRAS.npz',
)


def load_json(path):
    def reject(value):
        raise ValueError(f'nonfinite JSON constant: {value}')
    return json.loads(Path(path).read_text(), parse_constant=reject)


def checked_plan(plan, lock):
    if plan.get('schema') != 'htt.r151.experiment.1':
        raise ValueError('unknown native experiment schema')
    if (plan.get('max_workers'), plan.get('rayon_threads'), plan.get('timeout_per_job_s')) != (2, 2, 600):
        raise ValueError('native resource contract must remain 2 workers, 2 Rayon threads, 600 seconds')
    if Path(plan['run_root']).resolve() != (RUN/'campaign').resolve():
        raise ValueError('native run directory differs from the owned R151 root')
    if resolve(plan['results_root']).resolve() != (DOC/'RESULTS').resolve():
        raise ValueError('portable results directory differs from the R151 contract')
    if plan['tables'] != lock['tables']:
        raise ValueError('plan and locked source tables disagree')
    if plan['binary']['path'] != lock['new_native_binary_expected_path']:
        raise ValueError('unexpected new native executable path')
    if sha(DOC/'SOURCE_LOCK.json') != plan['source_lock_sha256']:
        raise ValueError('source lock changed since planning')
    if sha(DOC/'R9_EXPECTED_JOBS.json') != plan['theory_contract_sha256']:
        raise ValueError('theory job contract changed since planning')
    build_path = RUN/'native_build/BUILD_RECEIPT.json'
    if sha(build_path) != plan['native_build_receipt_sha256']:
        raise ValueError('native build receipt changed since planning')
    build = load_json(build_path)
    if (build['status'], build['build']['exit_code'], build['tests']['exit_code']) != ('completed', 0, 0):
        raise ValueError('completed native build and targeted tests required')
    if build['binary'] != plan['binary']:
        raise ValueError('plan and tested executable identities disagree')
    binary = Path(plan['binary']['path'])
    if not binary.is_file() or sha(binary) != plan['binary']['sha256'] or binary.stat().st_size != plan['binary']['bytes']:
        raise ValueError('new native executable missing or changed')
    jobs = [checked_job(j) for j in plan['jobs']]
    if len(jobs) != 33 or len({j['id'] for j in jobs}) != 33:
        raise ValueError('the complete fixed campaign must contain 33 distinct jobs')
    expected = load_json(DOC/'R9_EXPECTED_JOBS.json')['jobs']
    by_id = {job['id']:job for job in jobs}
    if len(expected) != 33 or {job['id'] for job in expected} != set(by_id):
        raise ValueError('planned job population differs from the theory contract')
    for specified in expected:
        if any(by_id[specified['id']].get(key) != value for key,value in specified.items()):
            raise ValueError('planned job changes a specified theory parameter')
    for job in jobs:
        if job['table_key'] not in plan['tables']:
            raise ValueError('unknown native source table')
        prior = job.get('prior_id')
        if prior is not None:
            if prior not in lock['prior_native_comparators'] or job.get('parity_scope') not in ('full', 'geometry_only'):
                raise ValueError('missing or untyped prior comparison')
            old = lock['prior_native_comparators'][prior]['job']
            matched = ('geometry', 'arm', 'tail', 'steps', 'harmonic_lmax')
            if any(job[key] != old[key] for key in matched) or old['tail_cells'] != 256:
                raise ValueError('prior native comparator is not the same physical/discrete job')
            expected_scope = 'full' if job['spectral_route']=='harmonic' and job['spectral_lmax']==job['harmonic_lmax'] else 'geometry_only'
            if job['parity_scope'] != expected_scope:
                raise ValueError('prior parity scope does not match the spectral representation')
        elif job.get('parity_scope') is not None:
            raise ValueError('parity scope without a prior comparator')
    return plan


def build_argv(job, plan, lock, output):
    checked_job(job)
    anchors = lock['anchors']
    argv = [plan['binary']['path'], '--out', str(output)]
    if job['geometry'] == 'FLRW':
        argv += ['--family', 'FLRW', '--shear', '0']
    else:
        argv += ['--lie-ic', str(resolve(lock['geometries'][job['geometry']]['path']))]
    flags = {
        '--duration':job['eta_end'], '--steps':job['steps'], '--feedback':'recoil',
        '--collision':'sdirk2', '--lie-update':'congruence',
        '--omega-lambda':anchors['omega_lambda_emit'], '--dust-fraction':anchors['dust_fraction'],
        '--baryon-fraction':.157, '--neutrino-fraction':lock['neutrino_fraction'],
        '--ionization':resolve(plan['tables'][job['table_key']]['path']),
        '--n-h-emit-m3':anchors['n_h_emit_m3'], '--h-emit-s':anchors['h_emit_s'],
        '--observer-frame':'host', '--route':'harmonic',
        '--harmonic-lmax':job['harmonic_lmax'], '--harmonic-ntheta':job['ntheta'],
        '--harmonic-nphi':job['nphi'], '--nmu':8, '--nphi':16, '--lmax':4,
        '--los-lmax':8, '--los-ntheta':24, '--los-nphi':48, '--recombination':'table',
        '--spectral-moments':job['spectral_route'],
        '--spectral-ntheta':job['spectral_ntheta'], '--spectral-nphi':job['spectral_nphi'],
    }
    # The actual pinned CLI rejects --spectral-lmax on the ray route.
    if job['spectral_route'] == 'harmonic':
        flags['--spectral-lmax'] = job['spectral_lmax']
    for key,value in flags.items():
        argv += [key,str(value)]
    return argv


def snapshot_inputs(job, plan, lock):
    verify(lock)
    if load_json(DOC/'PLAN.json') != plan or load_json(DOC/'SOURCE_LOCK.json') != lock:
        raise ValueError('loaded plan or source metadata no longer matches its file')
    if sha(DOC/'SOURCE_LOCK.json') != plan['source_lock_sha256']:
        raise ValueError('locked source metadata changed')
    if sha(DOC/'R9_EXPECTED_JOBS.json') != plan['theory_contract_sha256']:
        raise ValueError('theory job contract changed')
    if sha(RUN/'native_build/BUILD_RECEIPT.json') != plan['native_build_receipt_sha256']:
        raise ValueError('native build receipt changed')
    binary = Path(plan['binary']['path'])
    if sha(binary) != plan['binary']['sha256'] or binary.stat().st_size != plan['binary']['bytes']:
        raise ValueError('native binary changed')
    table = plan['tables'][job['table_key']]
    if table != lock['tables'][job['table_key']] or sha(resolve(table['path'])) != table['sha256']:
        raise ValueError('electron source table changed')
    firas_path = DOC/'OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt'
    if sha(firas_path) != FIRAS_SHA256 or firas_path.stat().st_size != FIRAS_BYTES:
        raise ValueError('released FIRAS monopole input changed')
    prior = None
    if job.get('prior_id') is not None:
        old = lock['prior_native_comparators'][job['prior_id']]
        path = resolve(old['native'])
        if sha(path) != old['native_sha256'] or path.stat().st_size != old['native_bytes'] or sha(resolve(old['receipt'])) != old['receipt_sha256']:
            raise ValueError('prior native comparison input changed')
        prior = {'id':job['prior_id'], 'native_sha256':old['native_sha256'],
                 'receipt_sha256':old['receipt_sha256'], 'scope':job['parity_scope']}
    return {
        'plan_sha256':sha(DOC/'PLAN.json'), 'source_lock_sha256':plan['source_lock_sha256'],
        'theory_contract_sha256':plan['theory_contract_sha256'],
        'native_build_receipt_sha256':plan['native_build_receipt_sha256'],
        'binary_sha256':plan['binary']['sha256'], 'table_sha256':table['sha256'],
        'geometry_sha256':None if job['geometry']=='FLRW' else lock['geometries'][job['geometry']]['sha256'],
        'hfi_rimo_sha256':lock['hfi_rimo']['sha256'], 'firas_sha256':FIRAS_SHA256,
        'prior_comparison':prior,
        'code_sha256':{name:sha(ROOT/name) for name in CODE_FILES},
    }


def read_completed(directory, inputs, job=None):
    directory = Path(directory)
    receipt = directory/'RUN.json'
    if not receipt.is_file():
        return None
    row = load_json(receipt)
    if row.get('status') != 'completed':
        return None
    if row.get('schema') != 'htt.r151.native_attempt.1' or row.get('exit_code') != 0:
        raise ValueError('invalid completed native execution receipt')
    if row.get('inputs') != inputs or row.get('inputs_after') != inputs:
        raise ValueError('completed result belongs to changed inputs or analysis code')
    if job is not None and row.get('job') != job:
        raise ValueError('completed result belongs to a different planned job')
    artifacts = row.get('artifacts', {})
    if not set(REQUIRED_ARTIFACTS).issubset(artifacts):
        raise ValueError('completed receipt is missing required portable artifacts')
    for name,item in artifacts.items():
        path = directory/name
        if Path(name).name != name or path.is_symlink() or not path.is_file() or path.stat().st_size != item['bytes'] or sha(path) != item['sha256']:
            raise ValueError('completed portable artifact missing or changed')
    return row


def _new_attempt(parent):
    attempts = []
    for path in parent.glob('attempt_*'):
        match = re.fullmatch(r'attempt_(\d{4,})', path.name)
        if not match or not path.is_dir() or path.is_symlink():
            raise ValueError('malformed native attempt directory')
        attempts.append((int(match.group(1)),path))
    attempts.sort()
    return attempts, f"attempt_{(attempts[-1][0]+1 if attempts else 0):04d}"


def run_one(job, plan, lock, retry=False, bandpasses=None, firas=None):
    checked_job(job)
    inputs = snapshot_inputs(job, plan, lock)
    parent = resolve(plan['results_root'])/job['id']
    parent.mkdir(parents=True,exist_ok=True)
    attempts,attempt = _new_attempt(parent)
    for _,previous in reversed(attempts):
        completed = read_completed(previous,inputs,job)
        if completed is not None:
            return dict(completed,reused=True)
    if attempts and not retry:
        raise RuntimeError(f"{job['id']}: previous incomplete/failed attempts retained; explicit --retry required")
    directory = parent/attempt
    raw = Path(plan['run_root'])/job['id']/attempt
    directory.mkdir(exist_ok=False)
    raw.mkdir(parents=True,exist_ok=False)
    output = raw/'native'
    argv = build_argv(job,plan,lock,output)
    environment = dict(os.environ,RAYON_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    row = {'schema':'htt.r151.native_attempt.1', 'job':job, 'inputs':inputs,
           'attempt':attempt, 'argv':argv, 'raw_directory':str(raw),
           'result_directory':str(directory.relative_to(ROOT)), 'artifacts':{},
           'started_utc':datetime.now(timezone.utc).isoformat(),
           'environment_overrides':{k:environment[k] for k in ('RAYON_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},
           'exit_code':None, 'reused':False}
    write_json(directory/'START.json',row)
    started = time.monotonic()
    phase = 'native_execution'
    try:
        with (raw/'stdout.txt').open('x') as stdout, (raw/'stderr.txt').open('x') as stderr:
            process = subprocess.run(argv,stdout=stdout,stderr=stderr,env=environment,
                                     timeout=plan['timeout_per_job_s'],check=False)
        row['exit_code'] = process.returncode
        row['native_wall_s'] = time.monotonic()-started
        if process.returncode != 0:
            raise RuntimeError('native executable exited nonzero; raw stderr is preserved')
        phase = 'native_import'
        arrays,native = read_native(output,eta_end=job['eta_end'],geometry=job['geometry'],route=job['spectral_route'])
        row['native'] = native
        write_json(directory/'NATIVE.json',native)
        write_compact(directory/'FIELDS.npz',arrays)
        phase = 'parity'
        if job.get('prior_id') is not None:
            parity = lower_comparison(arrays,lock['prior_native_comparators'][job['prior_id']],
                                      scope=job['parity_scope'],**{k:lock['numerical_parity'][k] for k in ('rtol','atol')})
            parity['status'] = 'compared'
        else:
            parity = {'schema':'htt.r151.lower_comparison.1', 'status':'not_available',
                      'scope':None, 'all_within_tolerance':None, 'all_exact_array_equal':None,
                      'columns_checked':0, 'reason':'no identical physical/discrete R150 job exists'}
        write_json(directory/'PARITY.json',parity)
        row['parity_summary'] = {key:parity[key] for key in
            ('status','scope','all_within_tolerance','all_exact_array_equal','columns_checked')}
        phase = 'analysis'
        if bandpasses is None:
            bandpasses = load_common_hfi(resolve(lock['hfi_rimo']['path']))
        summary,observable_arrays = analyze(arrays,native,job,bandpasses=bandpasses)
        # Validate JSON before publishing either analysis product.
        json.dumps(summary,allow_nan=False)
        write_json(directory/'ANALYSIS.json',summary)
        write_compact(directory/'OBSERVABLES.npz',observable_arrays)
        phase = 'firas_analysis'
        if firas is None:
            firas = load_firas(DOC/'OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt')
        source_metadata, table = firas
        firas_summary, firas_arrays = diagnose_monopole(
            observable_arrays['moments_IQU'], observable_arrays['angular_weights'],
            job['T_reference_K'], table, order=6, center='intensity', fit_nuisance=False)
        firas_summary['source'] = source_metadata
        json.dumps(firas_summary,allow_nan=False)
        write_json(directory/'FIRAS.json',firas_summary)
        write_compact(directory/'FIRAS.npz',firas_arrays)
        if parity['all_within_tolerance'] is False:
            phase = 'parity'
            raise ValueError('native lower-carrier/geometry comparator exceeds the unchanged C1 tolerances')
        row['status'] = 'completed'
    except subprocess.TimeoutExpired as error:
        row.update(status='native_execution_failed',failure_kind='timeout',error=repr(error),
                   traceback=traceback.format_exc(),native_wall_s=time.monotonic()-started)
    except Exception as error:
        row.update(status=phase+'_failed',error=repr(error),traceback=traceback.format_exc())
    try:
        row['inputs_after'] = snapshot_inputs(job,plan,lock)
        if row['inputs_after'] != inputs:
            raise ValueError('inputs or analysis code changed during the native attempt')
    except Exception as error:
        row['inputs_after_error'] = repr(error)
        if row.get('status') == 'completed':
            row.update(status='input_integrity_failed',error=repr(error),traceback=traceback.format_exc())
    row['wall_s'] = time.monotonic()-started
    row['finished_utc'] = datetime.now(timezone.utc).isoformat()
    row['native_output_sha256'] = {p.name:sha(p) for p in sorted(output.glob('*')) if p.is_file()}
    row['log_sha256'] = {p.name:sha(p) for p in sorted(raw.glob('*.txt')) if p.is_file()}
    row['artifacts'] = {p.name:{'sha256':sha(p),'bytes':p.stat().st_size}
                        for p in sorted(directory.iterdir()) if p.is_file()}
    write_json(directory/'RUN.json',row)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--group',choices=(*GROUPS,'all'),default='all')
    parser.add_argument('--job',action='append',default=[])
    parser.add_argument('--retry',action='store_true')
    args = parser.parse_args()
    lock = verify()
    plan = checked_plan(load_json(DOC/'PLAN.json'),lock)
    jobs = [j for j in plan['jobs'] if (args.group=='all' or j['group']==args.group)
            and (not args.job or j['id'] in args.job)]
    if not jobs or len(set(args.job)) != len(args.job) or (args.job and set(args.job)!={j['id'] for j in jobs}):
        raise ValueError('empty selection, duplicate/unknown job, or group/job mismatch')
    if not args.execute:
        for job in jobs:
            snapshot_inputs(job,plan,lock)
        print(json.dumps({'mode':'verified_dry_run','jobs':[j['id'] for j in jobs],
                          'workers':2,'rayon_threads':2,'timeout_per_job_s':600},allow_nan=False))
        return
    run_root = Path(plan['run_root'])
    run_root.mkdir(parents=True,exist_ok=True)
    with (run_root/'.campaign.lock').open('a') as guard:
        fcntl.flock(guard.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        bandpasses = load_common_hfi(resolve(lock['hfi_rimo']['path']))
        firas = load_firas(DOC/'OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        summary_path = DOC/'CAMPAIGNS'/f'{stamp}_{args.group}.json'
        if summary_path.exists():
            raise FileExistsError('campaign invocation receipt collision')
        rows = []
        campaign = {'schema':'htt.r151.campaign.1','selected':len(jobs),'finished':0,
                    'selected_ids':[j['id'] for j in jobs], 'workers':2,'rayon_threads':2,
                    'timeout_per_job_s':600,'started_utc':datetime.now(timezone.utc).isoformat(),
                    'plan_sha256':sha(DOC/'PLAN.json'),'runs':rows}
        write_json(summary_path,campaign)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(run_one,j,plan,lock,args.retry,bandpasses,firas):j for j in jobs}
            for future in as_completed(futures):
                job = futures[future]
                try:
                    result = future.result()
                    item = {'id':job['id'],'status':result['status'],'attempt':result['attempt'],
                            'result_directory':result['result_directory'],'wall_s':result['wall_s'],
                            'reused':result.get('reused',False)}
                    if 'error' in result:
                        item['error'] = result['error']
                except Exception as error:
                    item = {'id':job['id'],'status':'dispatch_failed','error':repr(error)}
                rows.append(item)
                print(json.dumps(item,allow_nan=False),flush=True)
                campaign.update(finished=len(rows),runs=sorted(rows,key=lambda r:r['id']))
                write_json(summary_path,campaign)
        campaign['finished_utc'] = datetime.now(timezone.utc).isoformat()
        write_json(summary_path,campaign)
        print(json.dumps({'campaign_receipt':str(summary_path),'completed':sum(r['status']=='completed' for r in rows),
                          'selected':len(jobs)},allow_nan=False),flush=True)
        if any(r['status']!='completed' for r in rows):
            raise SystemExit(2)


if __name__ == '__main__':
    main()
