"""Single-writer, path-scoped stage publication for the owner-authorized R149 loop."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / 'docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130'
BASE = '20737ae2eb2a08e1cd6d40a7a5ce1f1aeadc6e73'
BRANCH = 'research/r69-observable-physics-bridges-20261118'
ALLOWED = ('scripts/r149/', 'tests/r149/', str(DOC.relative_to(ROOT)) + '/',
           'htt/obsstat/morphology_response.py', 'htt/obsstat/ensemble_response.py')

def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True).strip()

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()

def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False, ensure_ascii=False) + '\n')

def publish(stage, expected, message, paths):
    if stage not in {f'{prefix}{i}' for prefix in ('R', 'C') for i in range(1, 11)}:
        raise ValueError('unknown stage')
    paths = [str((ROOT / p).resolve().relative_to(ROOT)) for p in paths]
    if not paths or len(set(paths)) != len(paths) or not all(p.startswith(ALLOWED) for p in paths):
        raise ValueError('only exact R149-owned paths may be published')
    if git('branch', '--show-current') != BRANCH or git('rev-parse', 'HEAD') != expected:
        raise RuntimeError('branch or local HEAD drift')
    if git('ls-remote', 'origin', 'refs/heads/' + BRANCH).split()[0] != expected:
        raise RuntimeError('remote HEAD drift')
    git('diff', '--check', '--', *paths)
    git('add', '--', *paths)
    git('commit', '--only', '-m', f'R149 {stage}: {message}', '--', *paths)
    head = git('rev-parse', 'HEAD')
    subprocess.run(['git', '-C', str(ROOT), 'push', 'origin', 'HEAD:refs/heads/' + BRANCH], check=True)
    if git('ls-remote', 'origin', 'refs/heads/' + BRANCH).split()[0] != head:
        raise RuntimeError('remote push verification failed')
    row = {'stage': stage, 'parent': expected, 'commit': head,
           'tree': git('rev-parse', 'HEAD^{tree}'), 'paths': paths,
           'verified_utc': datetime.now(timezone.utc).isoformat()}
    with (Path.home() / 'htt_r149_stage_pushes.jsonl').open('a') as f:
        f.write(json.dumps(row) + '\n')
    print('VERIFIED_PUSH', json.dumps(row), flush=True)
    return head

if __name__ == '__main__':
    publish(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
