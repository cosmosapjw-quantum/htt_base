"""Build and run source-bound analysis jobs for the immutable R78 science graph.

``plan`` is read-only apart from its explicitly requested JSON output. ``run``
executes only jobs from that saved plan. Each execution receives a fresh output
directory, and successful runs are reused only after source/input/output identity
checks. Execution completion and scientific acceptance remain separate fields.
"""
from __future__ import annotations

import argparse
import ast
from collections import defaultdict, deque
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


PAPER = Path('docs/research_program/observational_publication_20261015')
DAG_PATH = PAPER / 'R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json'
R105 = PAPER / 'R105_RESEARCH_20261124/NODE60_EXECUTION.json'
R108 = PAPER / 'R108_LOS_ATLAS_DATA_20261124/R108_RESULTS.json'
R148 = PAPER / 'R148_LOCALIZED_RESPONSE_ATLAS_20261129'
ORIGINAL = 'e3264e105cabf78ddac37addc36cacc3cfa05ee942e33e54b431b22e3e87de0d'
DAG_SHA = '90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11'
SCHEMA = 'htt.r149.analysis_plan/1'
SAFE_ID = re.compile(r'^[a-z0-9_]+$')


def sha_file(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_new(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def graph_index(dag):
    """Use authority edges; original payload depends_on omits SQ overlays."""
    nodes = {n['id']: n for n in dag['nodes']}
    if len(nodes) != len(dag['nodes']):
        raise ValueError('duplicate science node')
    parents = {key: set() for key in nodes}
    children = {key: set() for key in nodes}
    seen = set()
    for edge in dag['edges']:
        a, b = edge['from'], edge['to']
        if a not in nodes or b not in nodes or a == b:
            raise ValueError(f'invalid authority edge {a} -> {b}')
        if (a, b) in seen:
            raise ValueError(f'duplicate authority edge {a} -> {b}')
        seen.add((a, b))
        parents[b].add(a)
        children[a].add(b)
    for key, node in nodes.items():
        if not set(node.get('depends_on', ())) <= parents[key]:
            raise ValueError(f'payload dependency absent from authority edges: {key}')
    degree = {key: len(value) for key, value in parents.items()}
    queue = deque(sorted(key for key, value in degree.items() if value == 0))
    order = []
    while queue:
        key = queue.popleft()
        order.append(key)
        for child in sorted(children[key]):
            degree[child] -= 1
            if degree[child] == 0:
                queue.append(child)
    if len(order) != len(nodes):
        raise ValueError('science graph has a cycle')
    ancestors = {}
    for key in order:
        ancestors[key] = set(parents[key])
        for parent in parents[key]:
            ancestors[key].update(ancestors[parent])
    return nodes, parents, ancestors, order


def resolve_module(root, name):
    rel = Path(*name.split('.'))
    for prefix in (root, root / 'htt', root / 'htt/src'):
        for candidate in (prefix / rel.with_suffix('.py'), prefix / rel / '__init__.py'):
            if candidate.is_file():
                return candidate.resolve()
    return None


def source_closure(root, module):
    """Fingerprint statically reachable repository Python imports, no imports run."""
    root = Path(root).resolve()
    first = resolve_module(root, module)
    if first is None:
        return {}, [f'entrypoint not installed: {module}']
    seen, queue, errors = {}, [(module, first)], []
    while queue:
        name, path = queue.pop()
        if str(path) in seen:
            continue
        if not path.is_relative_to(root):
            errors.append(f'source escapes repository: {path}')
            continue
        try:
            code = path.read_bytes()
            tree = ast.parse(code, filename=str(path))
        except (OSError, SyntaxError, UnicodeError) as exc:
            errors.append(f'unreadable source {path}: {exc}')
            continue
        seen[str(path)] = hashlib.sha256(code).hexdigest()
        # Package initialization runs before a submodule, even when imports name
        # only that submodule. Namespace packages simply have no init file.
        parts = name.split('.')
        for length in range(1, len(parts)):
            parent_name = '.'.join(parts[:length])
            parent_file = resolve_module(root, parent_name)
            if parent_file is not None:
                queue.append((parent_name, parent_file))
        for item in ast.walk(tree):
            imports = []
            if isinstance(item, ast.Import):
                imports = [alias.name for alias in item.names]
            elif isinstance(item, ast.ImportFrom):
                prefix = item.module or ''
                if item.level:
                    package = name if path.name == '__init__.py' else name.rsplit('.', 1)[0]
                    pieces = package.split('.')
                    base = '.'.join(pieces[:len(pieces) - item.level + 1])
                    prefix = '.'.join(x for x in (base, prefix) if x)
                imports = [prefix] + [prefix + '.' + alias.name for alias in item.names
                                      if alias.name != '*']
            for imported in imports:
                if imported:
                    target = resolve_module(root, imported)
                    if target is not None:
                        queue.append((imported, target))
    return seen, errors


def file_identity(path):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f'missing input file: {path}')
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha_file(path)}


def interpreter_path(path):
    """Preserve the venv invocation path: resolving its symlink loses the venv."""
    return os.path.abspath(os.path.expanduser(os.fspath(path)))


def render(text, variables):
    try:
        return text.format_map(variables)
    except KeyError as exc:
        raise ValueError(f'unbound input: {exc.args[0]}') from exc


def evidence_inventory(root, nodes):
    evidence = defaultdict(list)
    if (root / R105).is_file():
        old = read(root / R105)
        for row in old.get('nodes', []):
            if row['id'] not in nodes:
                raise ValueError('R105 evidence contains unknown node')
            evidence[row['id']].append({'path': str(R105), 'sha256': sha_file(root / R105),
                                        'section': row['id'], 'kind': 'historical_source_bound_result'})
    if (root / R108).is_file():
        old = read(root / R108)
        for label, receipts in old.get('nodes', {}).items():
            ids = [word for word in re.split(r'[ /()]+', label) if word in nodes]
            for item in receipts:
                relative = R108.parent / item['file']
                path = root / relative
                current = sha_file(path) if path.is_file() else None
                record = {'path': str(relative), 'historical_sha256': item.get('sha256'),
                          'current_sha256': current,
                          'identity_state': ('missing' if current is None else
                                             'same_as_historical_receipt' if current == item.get('sha256') else
                                             'changed_local_source_requires_adoption')}
                for key in ids:
                    evidence[key].append(record)
    for name in ('C6_ATLAS.json', 'C7_PROBES.json', 'C8_ANALYSIS.json', 'C9_AUDIT.json'):
        path = root / R148 / name
        if path.is_file():
            for key in ('B02', 'SQ-NATIVE', 'SQ-PHOTON-FLUX', 'PHY-02', 'PHY-06'):
                evidence[key].append({'path': str(R148 / name), 'sha256': sha_file(path),
                                      'kind': 'actual_native_finite_domain_result'})
    return evidence


def build_plan(root, cycle, run_root, catalogue, bindings=None, python=None):
    root, cycle, run_root = (Path(p).expanduser().resolve() for p in (root, cycle, run_root))
    if not cycle.is_relative_to(root):
        raise ValueError('cycle evidence must be inside the existing repository')
    if sha_file(root / DAG_PATH) != DAG_SHA:
        raise ValueError('R78 authority bytes changed; review the graph before preparing a new plan')
    dag = read(root / DAG_PATH)
    if dag.get('original_42_payload_sha256') != ORIGINAL:
        raise ValueError('original science payload identity mismatch')
    original_payload = json.dumps(dag['nodes'][:42], sort_keys=True).encode()
    if hashlib.sha256(original_payload).hexdigest() != ORIGINAL:
        raise ValueError('actual original42 payload differs from its recorded identity')
    nodes, parents, ancestors, order = graph_index(dag)
    if len(nodes) != 60 or len(dag['edges']) != 129:
        raise ValueError('expected authoritative 60 nodes and 129 edges')
    variables = {'repo': str(root), 'cycle': str(cycle), 'home': str(Path.home()),
                 **(bindings or {})}
    executable = interpreter_path(python or root / '.venv/bin/python')
    jobs, job_ids = [], set()
    for spec in catalogue['jobs']:
        key = spec['id']
        if not SAFE_ID.fullmatch(key) or key in job_ids:
            raise ValueError(f'invalid or duplicate job ID: {key}')
        job_ids.add(key)
        if set(spec['nodes']) - nodes.keys():
            raise ValueError(f'{key}: job references unknown science node')
        errors, inputs = [], []
        if not Path(executable).is_file() or not os.access(executable, os.X_OK):
            errors.append(f'Python executable unavailable: {executable}')
        code, source_errors = source_closure(root, spec['module'])
        errors.extend(source_errors)
        for required in spec.get('bindings_required', []):
            if required not in variables:
                errors.append(f'unbound input: {required}')
        for pattern in spec.get('input_files', []):
            try:
                inputs.append(file_identity(render(pattern, variables)))
            except ValueError as exc:
                errors.append(str(exc))
        if not spec.get('launchable', False):
            errors.append(spec.get('required_modification', 'job not enabled for execution'))
        try:
            # Preserve {out} until an exclusive attempt directory is allocated.
            argv = [render(arg, {**variables, 'out': '{out}'}) for arg in spec.get('argv', [])]
        except ValueError as exc:
            errors.append(str(exc)); argv = []
        contract = {'id': key, 'module': spec['module'], 'argv': argv,
                    'source_sha256': code, 'inputs': inputs,
                    'python': executable,
                    'output_files': spec.get('output_files', []),
                    'root': str(root), 'kind': spec['kind'],
                    'reuse_enabled': bool(spec.get('reuse_inputs_complete', False))}
        jobs.append({**contract, 'contract_sha256': digest(contract), 'nodes': spec['nodes'],
                     'status': 'analysis_ready' if not errors else 'blocked_preflight',
                     'blocking_reasons': sorted(set(errors)),
                     'scientific_scope': spec['scientific_scope'],
                     'input_contract': spec.get('input_contract'),
                     'reuse_reason': ('all data dependencies explicitly reviewed in input_files' if contract['reuse_enabled']
                                      else 'transitive data inputs are not exhaustively frozen; fresh attempts only'),
                     'scientific_acceptance': 'unresolved_original_gate'})
    evidence = evidence_inventory(root, nodes)
    rows = []
    terminal = set(catalogue.get('terminal_research_decisions', []))
    for key in order:
        node = nodes[key]
        supported = [j for j in jobs if key in j['nodes']]
        rows.append({'id': key, 'paper': node['paper'], 'objective': node['objective'],
                     'canonical_state': node['state'], 'canonical_acceptance': node['acceptance'],
                     'hard_dependencies': sorted(parents[key]),
                     'overlay_dependencies': sorted(parents[key] - set(node.get('depends_on', []))),
                     'ancestors_outside_inherited_completion': sorted(
                         n for n in ancestors[key] if nodes[n]['state'] != 'completed_scoped'),
                     'analysis_jobs': [j['id'] for j in supported],
                     'analysis_ready_jobs': [j['id'] for j in supported if j['status'] == 'analysis_ready'],
                     'latest_evidence': evidence[key],
                     'remaining_source_obligations': node.get('external_missing', []) or
                         [node.get('physics_goal', node.get('next_action', node['acceptance']))],
                     'work_kind': ('research_and_manuscript_decision' if key in terminal else
                                   'analysis_or_source_preparation' if supported else 'evidence_reuse_and_research'),
                     'new_scientific_acceptance': False})
    return {'schema': SCHEMA, 'root': str(root), 'cycle': str(cycle), 'run_root': str(run_root),
            'r78_path': str(DAG_PATH), 'r78_sha256': sha_file(root / DAG_PATH),
            'original_42_payload_sha256': ORIGINAL, 'next_id': dag['next_action_id'],
            'edges': dag['edges'], 'nodes': rows, 'jobs': jobs,
            'counts': {'nodes': len(rows), 'edges': len(dag['edges']), 'jobs': len(jobs),
                       'analysis_ready_jobs': sum(j['status'] == 'analysis_ready' for j in jobs),
                       'new_scientific_acceptances': 0},
            'semantics': 'Analysis jobs can run conditionally with their source contracts. Original science acceptances remain independent.',
            'runtime': {'python': executable,
                        'environment': {'PYTHONPATH': '.:htt:htt/src', 'OPENBLAS_NUM_THREADS': '1',
                                        'OMP_NUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1'}}}


def validate_contract(plan, job):
    root = Path(plan['root'])
    if sha_file(root / plan['r78_path']) != plan['r78_sha256']:
        raise ValueError('science authority changed since plan')
    if job['status'] != 'analysis_ready':
        raise ValueError(f"{job['id']}: " + '; '.join(job['blocking_reasons']))
    contract_keys = ('id', 'module', 'argv', 'source_sha256', 'inputs', 'python',
                     'output_files', 'root', 'kind', 'reuse_enabled')
    if digest({key: job[key] for key in contract_keys}) != job['contract_sha256']:
        raise ValueError('job contract was modified after preparation')
    for name, expected in job['source_sha256'].items():
        if not Path(name).is_file() or sha_file(name) != expected:
            raise ValueError(f'source changed after plan: {name}')
    current_sources, errors = source_closure(root, job['module'])
    if errors or current_sources != job['source_sha256']:
        raise ValueError('repository source import resolution changed after plan')
    for record in job['inputs']:
        if file_identity(record['path']) != record:
            raise ValueError(f"input changed after plan: {record['path']}")
    if not Path(job['python']).is_file() or not os.access(job['python'], os.X_OK):
        raise ValueError('prepared Python executable is absent')


def verify_completed(receipt):
    for record in receipt['outputs']:
        if file_identity(record['path']) != record:
            raise ValueError(f"completed output changed: {record['path']}")


def execute_job(plan, job, timeout=1800.0):
    """No shell, no source writes; retain every failed attempt and its logs."""
    if not (0 < timeout <= 86400):
        raise ValueError('timeout must be positive and at most one day')
    validate_contract(plan, job)
    run_root = Path(plan['run_root'])
    if run_root.is_symlink():
        raise ValueError('run root must not be a symlink')
    run_root.mkdir(parents=True, exist_ok=True)
    directory = run_root / job['id']
    if directory.is_symlink():
        raise ValueError('job directory must not be a symlink')
    directory.mkdir(exist_ok=True)
    lock = directory / 'RUNNING.lock'
    stream = lock.open('a+', encoding='utf-8')
    try:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError(f"analysis job already running: {job['id']}") from exc
        stream.seek(0); stream.truncate(); stream.write(str(os.getpid())); stream.flush()
        # Recheck after acquiring the kernel lock: another process may have
        # finished between the initial preflight and this acquisition.
        validate_contract(plan, job)
        if job['reuse_enabled']:
            for old in sorted(directory.glob('attempt-*/EXECUTION.json')):
                receipt = read(old)
                if receipt.get('status') == 'completed' and receipt.get('contract_sha256') == job['contract_sha256']:
                    verify_completed(receipt)
                    return {**receipt, 'reused': True}
        attempt = Path(tempfile.mkdtemp(prefix='attempt-', dir=directory))
        args = [job['python'], '-m', job['module'],
                *[arg.replace('{out}', str(attempt)) for arg in job['argv']]]
        env = {**os.environ, **plan['runtime']['environment']}
        start = time.monotonic()
        status, exit_code, error = 'failed', None, None
        with (attempt / 'stdout.log').open('x') as out, (attempt / 'stderr.log').open('x') as err:
            try:
                proc = subprocess.run(args, cwd=plan['root'], env=env, stdout=out,
                                      stderr=err, timeout=timeout, check=False)
                exit_code = proc.returncode
                if exit_code == 0:
                    missing = [name for name in job['output_files'] if not (attempt / name).is_file()]
                    if missing:
                        error = f'missing declared outputs: {missing}'
                    else:
                        status = 'completed'
            except subprocess.TimeoutExpired:
                error = 'job timeout; exact failed attempt and logs retained'
        try:
            validate_contract(plan, job)
        except (ValueError, OSError) as exc:
            status = 'failed'
            error = f'source/input identity changed during execution: {exc}'
        outputs = [file_identity(path) for path in sorted(attempt.rglob('*')) if path.is_file()]
        receipt = {'schema': 'htt.r149.analysis_execution/1', 'job_id': job['id'],
                   'contract_sha256': job['contract_sha256'], 'status': status, 'exit_code': exit_code,
                   'error': error, 'command': args, 'cwd': plan['root'],
                   'environment': plan['runtime']['environment'], 'seconds': time.monotonic() - start,
                   'outputs': outputs, 'reused': False,
                   'reuse_enabled': job['reuse_enabled'],
                   'scientific_acceptance': 'not_inferred_from_execution_status'}
        write_new(attempt / 'EXECUTION.json', receipt)
        return receipt
    finally:
        fcntl.flock(stream, fcntl.LOCK_UN)
        stream.close()


def select_jobs(plan, nodes=None, jobs=None):
    known_nodes = {n['id'] for n in plan['nodes']}
    requested_nodes = set(nodes or [])
    requested_jobs = set(jobs or [])
    if requested_nodes - known_nodes:
        raise ValueError('unknown requested science node')
    if requested_jobs - {j['id'] for j in plan['jobs']}:
        raise ValueError('unknown requested analysis job')
    if not requested_nodes and not requested_jobs:
        raise ValueError('explicit --node or --job selection is required')
    return [j for j in plan['jobs'] if j['id'] in requested_jobs or requested_nodes.intersection(j['nodes'])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    make = sub.add_parser('plan')
    make.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    make.add_argument('--cycle-dir', type=Path, required=True)
    make.add_argument('--run-root', type=Path, required=True)
    make.add_argument('--catalogue', type=Path, default=Path(__file__).with_name('program_jobs.json'))
    make.add_argument('--bind', action='append', default=[], metavar='NAME=VALUE')
    make.add_argument('--python', type=Path)
    make.add_argument('--output', type=Path, required=True)
    run = sub.add_parser('run')
    run.add_argument('--plan', type=Path, required=True)
    run.add_argument('--node', action='append')
    run.add_argument('--job', action='append')
    run.add_argument('--timeout', type=float, default=1800.0)
    run.add_argument('--execute', action='store_true')
    args = parser.parse_args(argv)
    if args.action == 'plan':
        bindings = {}
        for value in args.bind:
            if '=' not in value:
                parser.error('--bind requires NAME=VALUE')
            key, value = value.split('=', 1)
            if not SAFE_ID.fullmatch(key) or key in ('repo', 'cycle', 'home', 'out'):
                parser.error('reserved or invalid binding name')
            bindings[key] = value
        plan = build_plan(args.root, args.cycle_dir, args.run_root,
                          read(args.catalogue), bindings, args.python)
        write_new(args.output, plan)
        print(json.dumps({'output': str(args.output), **plan['counts']}, ensure_ascii=False))
        return 0
    plan = read(args.plan)
    if plan.get('schema') != SCHEMA:
        raise ValueError('unsupported analysis plan')
    chosen = select_jobs(plan, args.node, args.job)
    if not args.execute:
        print(json.dumps({'selected_jobs': chosen, 'executed': False}, ensure_ascii=False, indent=2))
        return 0
    results = []
    for job in chosen:
        try:
            results.append(execute_job(plan, job, args.timeout))
        except (ValueError, OSError) as exc:
            results.append({'job_id': job['id'], 'status': 'blocked_preflight', 'error': str(exc)})
    print(json.dumps({'results': results, 'new_scientific_acceptances': 0}, ensure_ascii=False, indent=2))
    return 0 if results and all(r['status'] == 'completed' for r in results) else 2


if __name__ == '__main__':
    raise SystemExit(main())
