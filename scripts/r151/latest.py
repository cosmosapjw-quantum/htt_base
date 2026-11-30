"""Inspect current producer refs and their executed crate identities without checkout."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from scripts.r151.stage import DOC, write_json


def git(path, *args):
    return subprocess.run(['git','-C',path,*args],capture_output=True,text=True,check=True).stdout.strip()


def inspect(old):
    path, branch = old['path'], old['branch']
    lines = git(path,'ls-remote','origin','refs/heads/'+branch).splitlines()
    if len(lines) != 1:
        raise ValueError('unambiguous producer branch head required')
    head = lines[0].split()[0]
    probe = subprocess.run(['git','-C',path,'cat-file','-e',head+'^{commit}'],capture_output=True)
    if probe.returncode:
        git(path,'fetch','--no-tags','origin',head)
    tree = git(path,'rev-parse',head+':'+old['production_path'])
    changed = git(path,'diff','--name-only',old['github_head'],head).splitlines()
    return {'name':old['name'],'branch':branch,'github_head':head,
            'head_subject':git(path,'show','-s','--format=%s',head),
            'head_committer_date':git(path,'show','-s','--format=%cI',head),
            'cycle_initial_head':old['github_head'],'production_path':old['production_path'],
            'production_tree':tree,'executed_production_tree':old['production_tree'],
            'production_byte_identity':tree==old['production_tree'],
            'changed_paths_since_cycle_start':changed,
            'producer_working_files_written':False}


if __name__ == '__main__':
    target=DOC/'LATEST_PRODUCERS.json'
    if target.exists():
        raise FileExistsError('preserve earlier current-state survey')
    initial=json.loads((DOC/'INITIAL_STATE.json').read_text())
    with ThreadPoolExecutor(max_workers=3) as pool:
        values=list(pool.map(inspect,initial['producers']))
    record={'schema':'htt.r151.latest_producers.1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'producers':values,'scope':'mutable GitHub head separated from byte-identical executed crate tree; no producer checkout or source edit'}
    write_json(target,record)
    print(json.dumps({'checked_utc':record['checked_utc'],'producers':[{k:r[k] for k in ('name','github_head','head_subject','production_byte_identity')} for r in values]}))
