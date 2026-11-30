"""Check publication continuity and preservation of unrelated work after R151."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from scripts.r151.stage import ROOT, DOC, sha, write_json


def git(*args):
    return subprocess.run(['git','-C',str(ROOT),*args],capture_output=True,text=True,check=True).stdout


def check(after_push=False):
    initial=json.loads((DOC/'INITIAL_STATE.json').read_text())
    stages=[json.loads(line) for line in Path('/home/cosmosapjw/htt_r151_stage_pushes.jsonl').read_text().splitlines()]
    expected=[f'R{k}' for k in range(1,11)]+[f'C{k}' for k in range(1,11 if after_push else 10)]
    if [r['stage'] for r in stages] != expected:
        raise ValueError('stage receipt sequence incomplete or changed')
    parent=initial['base']
    for row in stages:
        if row['parent']!=parent or git('rev-parse',row['commit']+'^').strip()!=parent:
            raise ValueError('stage commit parent chain mismatch')
        if git('rev-parse',row['commit']+'^{tree}').strip()!=row['tree']:
            raise ValueError('stage committed tree differs from push receipt')
        parent=row['commit']
    head=git('rev-parse','HEAD').strip()
    branch=git('branch','--show-current').strip()
    remote=git('ls-remote','origin','refs/heads/'+branch).split()[0]
    if head!=parent or remote!=head or branch!=initial['branch']:
        raise ValueError('current local and remote publication heads differ')
    status=git('status','--porcelain=v1','--untracked-files=all')
    prefixes=('scripts/r151/','tests/r151/',str(DOC.relative_to(ROOT))+'/',
              'htt/obsstat/spectral_moments.py')
    own=[line for line in status.splitlines() if line[3:].startswith(prefixes)]
    other=''.join(line+'\n' for line in status.splitlines() if not line[3:].startswith(prefixes))
    if other!=initial['unrelated_status']:
        raise ValueError('unrelated status changed; inspect rather than reset')
    if sha(ROOT/'AGENTS.md')!=initial['agents_sha256']:
        raise ValueError('project authority changed')
    worktrees=git('worktree','list','--porcelain')
    paths=[line[9:] for line in worktrees.splitlines() if line.startswith('worktree ')]
    original=[line[9:] for line in initial['worktrees'].splitlines() if line.startswith('worktree ')]
    if paths!=original:
        raise ValueError('worktree population changed; preserve unknown worktrees')
    aggregate=json.loads((DOC/'C8_AGGREGATE/AGGREGATE.json').read_text())
    if aggregate['status']!='complete' or aggregate['completed_jobs']!=33:
        raise ValueError('final campaign incomplete')
    mapping=json.loads((DOC/'PROGRAM_MAPPING.json').read_text())
    if len(mapping['nodes'])!=60 or len(mapping['edges'])!=129 or mapping['canonical_dag']['new_node_acceptances']!=0:
        raise ValueError('science graph preservation failed')
    if after_push and own:
        raise ValueError('owned R151 files remain uncommitted')
    result={'schema':'htt.r151.final_publication_check.1','after_C10_push':after_push,
        'status':'verified','branch':branch,'local_head':head,'github_head':remote,
        'stage_count':len(stages),'stages':[{k:r[k] for k in ('stage','parent','commit','tree','verified_utc')} for r in stages],
        'unrelated_status_rows':len(other.splitlines()),'unrelated_status_sha256':hashlib.sha256(other.encode()).hexdigest(),
        'unrelated_status_exactly_preserved':True,'project_authority_sha256':initial['agents_sha256'],
        'worktree_paths':paths,'new_worktrees':0,'owned_uncommitted_paths':own,
        'native_jobs_completed':33,'original_node_count':60,'original_edge_count':129,'science_acceptance_changes':0,
        'checked_utc':datetime.now(timezone.utc).isoformat()}
    target=Path('/home/cosmosapjw/htt_r151_final_check.json') if after_push else DOC/'C10_FINAL_CHECK.json'
    if target.exists():
        raise FileExistsError('preserve prior final-check record')
    write_json(target,result)
    print(json.dumps({k:result[k] for k in ('status','after_C10_push','stage_count','local_head','github_head','unrelated_status_rows','new_worktrees','native_jobs_completed')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--after-push',action='store_true')
    check(p.parse_args().after_push)
