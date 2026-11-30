"""Verify and consolidate only this cycle's owned artifacts and transient run."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from scripts.r152.stage import ROOT,DOC,BASE,BRANCH,JOURNAL,MODULES,ORDER,sha,write_json,git
from scripts.r152.validate import check_sources

RUN=Path('/home/cosmosapjw/htt-r152-analysis')
BACKUPS=Path('/home/cosmosapjw/research_cycle_backups')
INITIAL=DOC/'INITIAL_STATE.json'
EXCLUDED={'C10_BACKUP.json','C10_CLEANUP.json','C10_PREPUBLICATION_CHECK.json','FINAL_REPORT.json','FINAL_REPORT.md','C10.md'}


def inventory_run():
    if RUN.is_symlink() or RUN.resolve()!=RUN or not RUN.is_dir():
        raise ValueError('only the exact ordinary owned R152 run directory is eligible')
    if {p.name for p in RUN.iterdir()}!={'literature','handoff_chunks.b64','theory'}:
        raise ValueError('unrecognized owned-root entries; preserve rather than delete')
    rows={}
    for p in sorted(RUN.rglob('*')):
        if p.is_symlink() or not(p.is_dir() or p.is_file()):
            raise ValueError('symlink/special file requires preservation: '+str(p))
        if p.is_file():rows[str(p.relative_to(RUN))]={'bytes':p.stat().st_size,'sha256':sha(p)}
    return rows


def is_owned_status(line):
    path=line[3:].lstrip('"')
    prefixes=('scripts/r152/','tests/r152/',str(DOC.relative_to(ROOT))+'/')
    return path.startswith(prefixes) or path in {'htt/obsstat/'+m for m in MODULES}


def check_state(expected_count,require_clean_owned=False):
    initial=json.loads(INITIAL.read_text())
    status=subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain=v1','--untracked-files=all'],text=True)
    lines=status.splitlines(keepends=True)
    unrelated=''.join(line for line in lines if not is_owned_status(line.rstrip('\n')))
    owned=[line.rstrip('\n') for line in lines if is_owned_status(line.rstrip('\n'))]
    if unrelated!=initial['unrelated_status']:raise ValueError('unrelated user work changed; preserve and inspect')
    if require_clean_owned and owned:raise ValueError('unpublished R152 paths remain')
    rows=[json.loads(line) for line in JOURNAL.read_text().splitlines()]
    if len(rows)!=expected_count or [r['stage'] for r in rows]!=ORDER[:expected_count]:
        raise ValueError('stage journal count/order mismatch')
    previous=BASE
    for row in rows:
        if row['parent']!=previous or git('rev-parse',row['commit']+'^')!=previous:
            raise ValueError('stage ancestry mismatch')
        previous=row['commit']
    head=git('rev-parse','HEAD');remote=git('ls-remote','origin','refs/heads/'+BRANCH).split()[0]
    if head!=previous or remote!=head or git('branch','--show-current')!=BRANCH:
        raise ValueError('canonical branch/local/remote journal head differs')
    worktrees=subprocess.check_output(['git','-C',str(ROOT),'worktree','list','--porcelain'],text=True)
    def without_head(s):return [line for line in s.splitlines() if line and not line.startswith('HEAD ')]
    if without_head(worktrees)!=without_head(initial['worktrees']):raise ValueError('worktree inventory changed')
    protected={'AGENTS.md':initial['agents_sha256'],
               'docs/research_program/observational_publication_20261015/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json':initial['canonical_dag_sha256'],
               str((DOC/'INPUT_HANDOFF.zip').relative_to(ROOT)):initial['attachment_zip_sha256']}
    for path,digest in protected.items():
        if sha(ROOT/path)!=digest:raise ValueError('protected input changed: '+path)
    return {'schema':'htt.r152.state_verification.1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'local_head':head,'remote_head':remote,'branch':BRANCH,'verified_stages':expected_count,
            'unrelated_status_rows':len(unrelated.splitlines()),'unrelated_status_sha256':hashlib.sha256(unrelated.encode()).hexdigest(),
            'unrelated_status_unchanged':True,'worktree_inventory_unchanged_except_HEAD':True,
            'owned_unpublished_status_rows':len(owned),'protected_inputs':protected,'source_check':check_sources()}


def archive():
    if (DOC/'C10_BACKUP.json').exists():raise FileExistsError('preserve the existing verified archive')
    check_state(19)
    runs=inventory_run();sources={}
    for folder in (DOC,ROOT/'scripts/r152',ROOT/'tests/r152'):
        for p in sorted(folder.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and not(p.parent==DOC and p.name in EXCLUDED):
                if p.is_symlink():raise ValueError('archive source symlink requires explicit treatment')
                sources['repo/'+str(p.relative_to(ROOT))]=p
    for name in MODULES:sources['repo/htt/obsstat/'+name]=ROOT/'htt/obsstat'/name
    for relative in runs:sources['owned_run/'+relative]=RUN/relative
    sources['receipts/stage_pushes_pre_C10.jsonl']=JOURNAL
    if any(p.is_symlink() or not p.is_file() for p in sources.values()):
        raise ValueError('archive sources must be ordinary files')
    manifest={name:{'bytes':p.stat().st_size,'sha256':sha(p)} for name,p in sources.items()}
    metadata={'schema':'htt.r152.archive_members.1','before_C10_head':git('rev-parse','HEAD'),
              'run_root':str(RUN),'run_files':runs,'members':manifest,'excluded_self_describing_records':sorted(EXCLUDED)}
    payload=(json.dumps(metadata,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if BACKUPS.is_symlink():raise ValueError('backup location must be an ordinary directory')
    BACKUPS.mkdir(parents=True,exist_ok=True)
    target=BACKUPS/('htt_r152_frg_'+metadata['before_C10_head'][:10]+'_20261130.tar.gz')
    with target.open('xb') as stream,tarfile.open(fileobj=stream,mode='w:gz',dereference=True) as tf:
        member=tarfile.TarInfo('SNAPSHOT_MANIFEST.json');member.size=len(payload)
        tf.addfile(member,io.BytesIO(payload))
        for name,p in sorted(sources.items()):tf.add(p,arcname=name,recursive=False)
    # Independently restore every ordinary file into a fresh owned directory.
    # Do not extract archive-controlled paths or link targets automatically.
    restored=0
    with tempfile.TemporaryDirectory(prefix='htt-r152-restore-',dir='/home/cosmosapjw') as temporary:
        restore=Path(temporary)
        with tarfile.open(target,'r:gz') as tf:
            members=tf.getmembers()
            if len({m.name for m in members})!=len(members):raise ValueError('duplicate archive member')
            if {m.name for m in members}!={'SNAPSHOT_MANIFEST.json',*manifest}:raise ValueError('archive inventory differs')
            if tf.extractfile('SNAPSHOT_MANIFEST.json').read()!=payload:raise ValueError('manifest readback differs')
            for name,expected in manifest.items():
                member=tf.getmember(name);relative=Path(name)
                if not member.isfile() or relative.is_absolute() or '..' in relative.parts:
                    raise ValueError('nonordinary or unsafe archive payload')
                destination=restore/relative;destination.parent.mkdir(parents=True,exist_ok=True)
                with tf.extractfile(member) as inp,destination.open('xb') as out:shutil.copyfileobj(inp,out)
                if destination.stat().st_size!=expected['bytes'] or sha(destination)!=expected['sha256']:
                    raise ValueError('restored payload differs: '+name)
                restored+=1
    if inventory_run()!=runs:raise ValueError('owned run changed during backup; preserve it')
    record={'schema':'htt.r152.verified_archive.1','archive':str(target),'archive_head':metadata['before_C10_head'],
            'bytes':target.stat().st_size,'sha256':sha(target),'verified_restored_files':restored,
            'verified_payload_bytes':sum(x['bytes'] for x in manifest.values()),'manifest_sha256':hashlib.sha256(payload).hexdigest(),
            'run_root':str(RUN),'run_files':runs,'run_regular_files':len(runs),
            'run_regular_bytes':sum(x['bytes'] for x in runs.values()),'temporary_restore_removed':not restore.exists(),
            'scope':'R152 source/results and its own transient run only; no R148/prior archive removal'}
    write_json(DOC/'C10_BACKUP.json',record)
    print(json.dumps({k:v for k,v in record.items() if k!='run_files'}),flush=True)


def cleanup():
    if (DOC/'C10_CLEANUP.json').exists():raise FileExistsError('cleanup receipt already exists')
    record=json.loads((DOC/'C10_BACKUP.json').read_text())
    target=Path(record['archive'])
    if target.parent!=BACKUPS or target.is_symlink() or sha(target)!=record['sha256']:
        raise ValueError('verified backup changed')
    if inventory_run()!=record['run_files']:raise ValueError('owned files differ; preserve them')
    shutil.rmtree(RUN)
    if RUN.exists():raise RuntimeError('owned run removal incomplete')
    result={'schema':'htt.r152.owned_cleanup.1','removed_run':str(RUN),'removed_files':record['run_regular_files'],
            'removed_regular_bytes':record['run_regular_bytes'],'verified_archive':str(target),'archive_sha256':record['sha256'],
            'restore_verified_before_removal':True,'created_worktrees':0,'removed_existing_worktrees':0,
            'prior_unique_backups_and_R148_preserved':True,'repository_source_or_user_data_removed':False}
    write_json(DOC/'C10_CLEANUP.json',result);print(json.dumps(result),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['archive','cleanup','precheck','postcheck'])
    a=p.parse_args()
    if a.action=='archive':archive()
    elif a.action=='cleanup':cleanup()
    elif a.action=='precheck':write_json(DOC/'C10_PREPUBLICATION_CHECK.json',check_state(19))
    else:
        result=check_state(20,require_clean_owned=True)
        result['stage_pushes']=[json.loads(line) for line in JOURNAL.read_text().splitlines()]
        result['cleanup']=json.loads((DOC/'C10_CLEANUP.json').read_text())
        result['archive_verified_again']=sha(Path(result['cleanup']['verified_archive']))==result['cleanup']['archive_sha256']
        result['owned_run_absent']=not RUN.exists()
        if not result['archive_verified_again'] or not result['owned_run_absent']:raise ValueError('final cleanup evidence differs')
        write_json('/home/cosmosapjw/htt_r152_final_verification.json',result)
        print(json.dumps({k:v for k,v in result.items() if k!='stage_pushes'}),flush=True)


if __name__=='__main__':main()
