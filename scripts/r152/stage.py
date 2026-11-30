"""Path-scoped, sequential publication of the owner-authorized R152 cycle."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / 'docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130'
BASE = '88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d'
BRANCH = 'research/r69-observable-physics-bridges-20261118'
JOURNAL = Path('/home/cosmosapjw/htt_r152_stage_pushes.jsonl')
MODULES = ('law_completion.py', 'law_diagram.py', 'physical_identifiability.py', 'moment_realization.py', 'frg_observations.py')
ALLOWED = ('scripts/r152/', 'tests/r152/', str(DOC.relative_to(ROOT))+'/') + tuple('htt/obsstat/'+n for n in MODULES)
ORDER = [f'R{i}' for i in range(1,11)] + [f'C{i}' for i in range(1,11)]


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True).strip()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def publish(stage, expected, message, paths):
    rows = [json.loads(s) for s in JOURNAL.read_text().splitlines()] if JOURNAL.exists() else []
    if len(rows)>=len(ORDER) or stage!=ORDER[len(rows)] or [r['stage'] for r in rows]!=ORDER[:len(rows)]:
        raise ValueError('theory ten must precede coding ten; duplicate or skipped stage')
    if expected != (rows[-1]['commit'] if rows else BASE):
        raise ValueError('stage parent differs from verified journal')
    paths=[str((ROOT/p).resolve().relative_to(ROOT)) for p in paths]
    if not paths or len(set(paths))!=len(paths) or not all(p.startswith(ALLOWED) for p in paths):
        raise ValueError('only exact R152-owned paths may be published')
    if git('branch','--show-current')!=BRANCH or git('rev-parse','HEAD')!=expected:
        raise RuntimeError('local branch or HEAD changed')
    if git('ls-remote','origin','refs/heads/'+BRANCH).split()[0]!=expected:
        raise RuntimeError('remote HEAD changed')
    git('diff','--check','--',*paths)
    git('add','--',*paths)
    git('commit','--only','-m',f'R152 {stage}: {message}','--',*paths)
    head=git('rev-parse','HEAD')
    subprocess.run(['git','-C',str(ROOT),'push','origin','HEAD:refs/heads/'+BRANCH],check=True)
    if git('ls-remote','origin','refs/heads/'+BRANCH).split()[0]!=head:
        raise RuntimeError('remote publication verification failed')
    row={'stage':stage,'parent':expected,'commit':head,'tree':git('rev-parse','HEAD^{tree}'),
         'paths':paths,'verified_utc':datetime.now(timezone.utc).isoformat()}
    with JOURNAL.open('a') as f:f.write(json.dumps(row)+'\n')
    print(json.dumps({'stage':stage,'commit':head,'scoped_paths':len(paths)}),flush=True)
    return head
