"""Verified archive and guarded cleanup of this cycle's own analysis-run directory."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import io
import json
from pathlib import Path
import shutil
import tarfile

from scripts.r150.stage import ROOT, DOC, sha, write_json, git

RUN = Path.home() / 'htt-r150-analysis'
BACKUPS = Path.home() / 'research_cycle_backups'
EXCLUDE = {'C10_BACKUP.json', 'C10_CLEANUP.json', 'C10_FINAL_CHECK.json'}


def owned_run_inventory():
    if RUN != Path('/home/cosmosapjw/htt-r150-analysis') or RUN.is_symlink() or not RUN.is_dir():
        raise ValueError('expected this cycle\'s exact ordinary run directory')
    for item in RUN.iterdir():
        if item.name not in {'R7_pilot', 'binaries', 'campaign'}:
            raise ValueError(f'unrecognized run-root entry must be preserved: {item}')
    files = {}
    for p in RUN.rglob('*'):
        if p.is_symlink():
            raise ValueError(f'run tree contains symlink: {p}')
        if p.is_file():
            files[str(p.relative_to(RUN))] = {'bytes':p.stat().st_size,'sha256':sha(p)}
    return files


def archive_locked():
    if (DOC/'C10_BACKUP.json').exists():
        raise FileExistsError('archive record already exists; inspect before any repeat')
    runs = owned_run_inventory()
    sources = {}
    for directory in (DOC,ROOT/'scripts/r150',ROOT/'tests/r150'):
        for p in sorted(directory.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.name not in EXCLUDE:
                if p.is_symlink():
                    raise ValueError('source symlink outside archive contract')
                sources['repo/'+str(p.relative_to(ROOT))] = p
    for n in ('spectral_observables.py',):
        p=ROOT/'htt/obsstat'/n
        sources['repo/'+str(p.relative_to(ROOT))]=p
    for relative in runs:
        sources['analysis_runs/'+relative]=RUN/relative
    manifest={n:{'sha256':sha(p),'bytes':p.stat().st_size} for n,p in sources.items()}
    metadata={'schema':'htt.r150.archive_members.1','before_C10_head':git('rev-parse','HEAD'),
              'members':manifest,'run_root':str(RUN),'run_files':runs,
              'excluded_self_describing_records':sorted(EXCLUDE)}
    payload=(json.dumps(metadata,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    BACKUPS.mkdir(parents=True,exist_ok=True)
    target=BACKUPS/('htt_r150_late_observer_spectral_'+git('rev-parse','--short=10','HEAD')+'_20261130.tar.gz')
    with target.open('xb') as fileobj, tarfile.open(fileobj=fileobj,mode='w:gz') as out:
        info=tarfile.TarInfo('SNAPSHOT_MANIFEST.json');info.size=len(payload)
        out.addfile(info,io.BytesIO(payload))
        for name,p in sorted(sources.items()): out.add(p,arcname=name,recursive=False)
    with tarfile.open(target,'r:gz') as inp:
        if set(inp.getnames()) != set(manifest)|{'SNAPSHOT_MANIFEST.json'}:
            raise ValueError('archive member set changed')
        if inp.extractfile('SNAPSHOT_MANIFEST.json').read()!=payload:
            raise ValueError('archive manifest mismatch')
        for name,row in manifest.items():
            content=inp.extractfile(name).read()
            if len(content)!=row['bytes'] or hashlib.sha256(content).hexdigest()!=row['sha256']:
                raise ValueError(f'archive readback failed: {name}')
    if owned_run_inventory()!=runs:
        raise ValueError('run files changed during archive; preserve current files')
    record={'schema':'htt.r150.verified_archive.1','archive':str(target),'bytes':target.stat().st_size,
            'sha256':sha(target),'verified_members':len(manifest)+1,'verified_member_bytes':sum(r['bytes'] for r in manifest.values()),
            'manifest_sha256':hashlib.sha256(payload).hexdigest(),'run_root':str(RUN),'run_files':runs,
            'run_regular_files':len(runs),'run_regular_bytes':sum(r['bytes'] for r in runs.values()),
            'archive_head':metadata['before_C10_head'],'created_utc':datetime.now(timezone.utc).isoformat(),
            'scope':'R150 source, compact inputs, present-observer and spectral results, final handoff and this-cycle run attempts. The self-describing backup/cleanup/final-check records are subsequently git-published. No R148 directory or unique historical backup is removed.'}
    write_json(DOC/'C10_BACKUP.json',record)
    print(json.dumps({k:record[k] for k in ['archive','bytes','sha256','verified_members','run_regular_files','run_regular_bytes']}),flush=True)


def archive():
    # The same native dispatcher lock excludes any new job during snapshot.
    with (RUN/'campaign/.campaign.lock').open('r+') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        archive_locked()


def restore():
    """Restore only this cycle's run tree from the exact verified archive."""
    record=json.loads((DOC/'C10_BACKUP.json').read_text())
    source=Path(record['archive'])
    if source.parent!=BACKUPS or sha(source)!=record['sha256']:
        raise ValueError('backup identity mismatch')
    if RUN.exists() or RUN.is_symlink():
        raise FileExistsError('the exact run root must be absent before restore')
    staging=RUN.with_name(RUN.name+'-restore-staging')
    if staging.exists() or staging.is_symlink():
        raise FileExistsError('prior restoration staging must be inspected')
    staging.mkdir()
    with tarfile.open(source,'r:gz') as inp:
        for name,row in record['run_files'].items():
            relative=Path(name)
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('invalid archived relative run path')
            member=inp.getmember('analysis_runs/'+name)
            if not member.isfile():
                raise ValueError('only regular run files can be restored')
            content=inp.extractfile(member).read()
            if len(content)!=row['bytes'] or hashlib.sha256(content).hexdigest()!=row['sha256']:
                raise ValueError('archive member identity mismatch')
            target=staging/relative;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as output:output.write(content)
            target.chmod(member.mode & 0o777)
    staging.rename(RUN)
    if owned_run_inventory()!=record['run_files']:
        raise ValueError('restored tree verification failed')
    print(json.dumps({'status':'restored_exact_run_tree','files':len(record['run_files']),
                      'run_root':str(RUN),'archive_sha256':record['sha256']}),flush=True)


def cleanup():
    record=json.loads((DOC/'C10_BACKUP.json').read_text())
    if (DOC/'C10_CLEANUP.json').exists():
        raise FileExistsError('cleanup already has an outcome; do not repeat')
    archive_path=Path(record['archive'])
    if archive_path.parent!=BACKUPS or sha(archive_path)!=record['sha256']:
        raise ValueError('verified backup absent or changed')
    if record['run_root']!=str(RUN) or owned_run_inventory()!=record['run_files']:
        raise ValueError('run files changed after archive; preserve all current files')
    with ExitStack() as stack:
        for lock in [RUN/'campaign/.campaign.lock']:
            f=stack.enter_context(lock.open('r+'))
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if owned_run_inventory()!=record['run_files']:
            raise ValueError('run inputs changed while acquiring locks')
        # Only this exact newly created directory is removed. Every regular file
        # has a hash-verified tar copy and every job lock is held by this process.
        shutil.rmtree(RUN)
    result={'schema':'htt.r150.cleanup.1','status':'completed','removed_run_root':str(RUN),
            'removed_regular_files':record['run_regular_files'],'removed_regular_bytes':record['run_regular_bytes'],
            'archive':record['archive'],'archive_sha256':record['sha256'],
            'path_absent_after_cleanup':not RUN.exists(),'R148_scratch_retained':True,
            'R148_reason':'Prior automatic approval review required further confirmation; no repeat deletion attempted.',
            'existing_user_worktree_and_unique_backups_retained':True,'completed_utc':datetime.now(timezone.utc).isoformat()}
    write_json(DOC/'C10_CLEANUP.json',result)
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['archive','cleanup','restore'])
    args=parser.parse_args()
    {'archive':archive,'cleanup':cleanup,'restore':restore}[args.action]()
