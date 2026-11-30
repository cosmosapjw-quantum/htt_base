"""Materialize the R9 33-job application contract using byte-checked inputs."""
import json
import math
from pathlib import Path
from scripts.r151.stage import ROOT, DOC, sha, write_json
from scripts.r151.prepare import RUN, verify

GROUPS = ('main', 'refine', 'paired_source', 'paired_tail', 'spectral_angle', 'ray_reference')


def checked_job(job):
    import re
    if not re.fullmatch(r'[A-Za-z0-9_]+', job['id']):
        raise ValueError('unsafe job identifier')
    if job['geometry'] not in ('VIh', 'VIIh', 'FLRW') or job['group'] not in GROUPS:
        raise ValueError('unknown geometry or group')
    if job['arm'] not in ('raw', 'actual', 'actual_rei') or job['tail'] not in ('he30', 'he25', 'he35'):
        raise ValueError('unknown source intervention')
    for name in ('steps', 'harmonic_lmax', 'spectral_lmax', 'ntheta', 'nphi', 'spectral_ntheta', 'spectral_nphi'):
        if type(job[name]) is not int or job[name] <= 0:
            raise ValueError('positive integer native resolution required')
    if job['steps'] not in (2048, 4096, 8192) or job['harmonic_lmax'] not in (12, 16):
        raise ValueError('outside declared native time/background-angular contract')
    if job['spectral_lmax'] not in (12, 16, 20) or job['spectral_route'] not in ('harmonic', 'rays'):
        raise ValueError('outside declared spectral contract')
    if (job['ntheta'], job['nphi']) != (job['harmonic_lmax']+3, 2*(job['harmonic_lmax']+3)):
        raise ValueError('background angular quadrature mismatch')
    expected = (4, 8) if job['spectral_route'] == 'rays' else (job['spectral_lmax']+3, 2*(job['spectral_lmax']+3))
    if (job['spectral_ntheta'], job['spectral_nphi']) != expected:
        raise ValueError('spectral angular quadrature mismatch')
    if not math.isfinite(job['eta_end']) or abs(job['eta_end']-math.log(1601)) > 1e-14:
        raise ValueError('observer endpoint differs from contract')
    if job['T_emit_K'] != 4363.49348 or not math.isclose(job['T_reference_K'], job['T_emit_K']*math.exp(-job['eta_end']), rel_tol=1e-15):
        raise ValueError('spectral temperature reference mismatch')
    return job


def build():
    path = DOC / 'PLAN.json'
    if path.exists():
        raise FileExistsError('fixed R151 plan already exists')
    lock = verify(include_prior=True)
    build_path = RUN / 'native_build/BUILD_RECEIPT.json'
    native = json.loads(build_path.read_text())
    if native['status'] != 'completed' or native['build']['exit_code'] != 0 or native['tests']['exit_code'] != 0:
        raise ValueError('successful native build and tests required')
    binary = native['binary']
    if sha(binary['path']) != binary['sha256']:
        raise ValueError('new native binary changed')
    theory_path = DOC / 'R9_EXPECTED_JOBS.json'
    theory = json.loads(theory_path.read_text())
    jobs = []
    for specified in theory['jobs']:
        j = dict(specified)
        l, s = j['harmonic_lmax'], j['spectral_lmax']
        j.update(ntheta=l+3, nphi=2*(l+3), eta_end=math.log(1601), z_observer=0,
                 T_emit_K=4363.49348, T_reference_K=4363.49348/1601)
        j['spectral_ntheta'], j['spectral_nphi'] = (4, 8) if j['spectral_route']=='rays' else (s+3, 2*(s+3))
        j['table_key'] = f"{j['geometry']}_{j['arm']}_{j['tail']}_t256"
        if j['table_key'] not in lock['tables']:
            raise ValueError('fixed source table not available')
        candidates = []
        for key, old in lock['prior_native_comparators'].items():
            r = old['job']
            if (r['geometry'], r['arm'], r['tail'], r['steps'], r['harmonic_lmax'], r['tail_cells']) == (j['geometry'], j['arm'], j['tail'], j['steps'], l, 256):
                candidates.append(key)
        if len(candidates) > 1:
            raise ValueError('ambiguous prior native comparator')
        j['prior_id'] = candidates[0] if candidates else None
        j['parity_scope'] = ('full' if j['spectral_route']=='harmonic' and s==l else 'geometry_only') if candidates else None
        jobs.append(checked_job(j))
    if len(jobs) != 33 or len({j['id'] for j in jobs}) != 33:
        raise ValueError('theory/coding job population mismatch')
    plan = {'schema':'htt.r151.experiment.1', 'jobs':jobs, 'tables':lock['tables'],
            'source_lock_sha256':sha(DOC/'SOURCE_LOCK.json'), 'theory_contract_sha256':sha(theory_path),
            'binary':binary, 'native_build_receipt_sha256':sha(build_path),
            'run_root':str(RUN/'campaign'), 'results_root':str((DOC/'RESULTS').relative_to(ROOT)),
            'max_workers':2, 'rayon_threads':2, 'timeout_per_job_s':600,
            'scope':'direct native higher-moment application on fixed named source model; no native science-gate promotion'}
    write_json(path, plan)
    return plan


if __name__ == '__main__':
    p = build()
    print(json.dumps({'jobs':len(p['jobs']), 'groups':{g:sum(j['group']==g for j in p['jobs']) for g in GROUPS},
                      'comparators':sum(j['prior_id'] is not None for j in p['jobs']),
                      'native_runs_started':0, 'binary_sha256':p['binary']['sha256']}))
