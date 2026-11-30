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

from scripts.r151.stage import ROOT, DOC, sha, write_json, git

RUN = Path.home() / 'htt-r151-analysis'
BACKUPS = Path.home() / 'research_cycle_backups'
EXCLUDE = {'C10_BACKUP.json', 'C10_CLEANUP.json', 'C10_FINAL_CHECK.json'}


def owned_run_inventory():
    if RUN != Path('/home/cosmosapjw/htt-r151-analysis') or RUN.is_symlink() or not RUN.is_dir():
        raise ValueError('expected this cycle\'s exact ordinary run directory')
    for item in RUN.iterdir():
        if item.name not in {'reference', 'native_build', 'campaign'}:
            raise ValueError(f'unrecognized run-root entry must be preserved: {item}')
    files = {}
    for p in RUN.rglob('*'):
        if p.is_symlink():
            raise ValueError(f'run tree contains symlink: {p}')
        if p.is_file():
            files[str(p.relative_to(RUN))] = {'bytes':p.stat().st_size,'sha256':sha(p)}
    return files


def verify_archive_stream(target):
    """Hash each stored payload once; verify hard links against prior members."""
    seen = {}
    hard_links = 0
    with tarfile.open(target, 'r|gz') as inp:
        first = inp.next()
        if first is None or first.name != 'SNAPSHOT_MANIFEST.json' or not first.isfile():
            raise ValueError('archive must begin with its ordinary manifest')
        payload = inp.extractfile(first).read()
        metadata = json.loads(payload)
        if metadata.get('schema') != 'htt.r151.archive_members.1' or metadata.get('run_root') != str(RUN):
            raise ValueError('unexpected archive identity')
        manifest = metadata['members']
        while (member := inp.next()) is not None:
            relative = Path(member.name)
            if relative.is_absolute() or '..' in relative.parts or member.name not in manifest or member.name in seen:
                raise ValueError('unknown, duplicate or unsafe archive member')
            expected = manifest[member.name]
            if member.isfile():
                digest = hashlib.sha256(); size = 0
                source = inp.extractfile(member)
                for block in iter(lambda: source.read(1048576), b''):
                    digest.update(block); size += len(block)
                actual = {'bytes': size, 'sha256': digest.hexdigest()}
            elif member.islnk():
                link = Path(member.linkname)
                if link.is_absolute() or '..' in link.parts or member.linkname not in seen:
                    raise ValueError('hard link must reference an already verified member')
                actual = seen[member.linkname]
                hard_links += 1
            else:
                raise ValueError('symlinks and special archive members are forbidden')
            if actual != expected:
                raise ValueError(f'archive readback failed: {member.name}')
            seen[member.name] = actual
        if set(seen) != set(manifest):
            raise ValueError('archive member set changed')
    return metadata, payload, {'mode': 'sequential_stream', 'regular_members': len(seen)-hard_links,
                               'hard_link_members': hard_links, 'payload_bytes': sum(v['bytes'] for v in seen.values())}


def publish_archive_record(target, metadata, payload, verification):
    runs = metadata['run_files']
    if owned_run_inventory() != runs:
        raise ValueError('run files changed during archive; preserve current files')
    manifest = metadata['members']
    record={'schema':'htt.r151.verified_archive.1','archive':str(target),'bytes':target.stat().st_size,
            'sha256':sha(target),'verified_members':len(manifest)+1,'verified_member_bytes':sum(r['bytes'] for r in manifest.values()),
            'manifest_sha256':hashlib.sha256(payload).hexdigest(),'run_root':str(RUN),'run_files':runs,
            'run_regular_files':len(runs),'run_regular_bytes':sum(r['bytes'] for r in runs.values()),
            'archive_head':metadata['before_C10_head'],'created_utc':datetime.now(timezone.utc).isoformat(),
            'verification':verification,
            'archived_closeout_sha256':manifest['repo/scripts/r151/closeout.py']['sha256'],
            'verification_closeout_sha256':sha(ROOT/'scripts/r151/closeout.py'),
            'scope':'R151 pre-C10 snapshot: source, compact inputs, direct higher-moment and frequency results, handoff and this-cycle run attempts. Final delivery-helper corrections and self-describing runtime records are subsequently git-published. No R148 directory or unique historical backup is removed.'}
    write_json(DOC/'C10_BACKUP.json',record)
    print(json.dumps({k:record[k] for k in ['archive','bytes','sha256','verified_members','run_regular_files','run_regular_bytes','verification']}),flush=True)


def archive_locked():
    if (DOC/'C10_BACKUP.json').exists():
        raise FileExistsError('archive record already exists; inspect before any repeat')
    runs = owned_run_inventory()
    sources = {}
    for directory in (DOC,ROOT/'scripts/r151',ROOT/'tests/r151'):
        for p in sorted(directory.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.name not in EXCLUDE:
                if p.is_symlink():
                    raise ValueError('source symlink outside archive contract')
                sources['repo/'+str(p.relative_to(ROOT))] = p
    for n in ('spectral_moments.py',):
        p=ROOT/'htt/obsstat'/n
        sources['repo/'+str(p.relative_to(ROOT))]=p
    for relative in runs:
        sources['analysis_runs/'+relative]=RUN/relative
    manifest={n:{'sha256':sha(p),'bytes':p.stat().st_size} for n,p in sources.items()}
    metadata={'schema':'htt.r151.archive_members.1','before_C10_head':git('rev-parse','HEAD'),
              'members':manifest,'run_root':str(RUN),'run_files':runs,
              'excluded_self_describing_records':sorted(EXCLUDE)}
    payload=(json.dumps(metadata,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    BACKUPS.mkdir(parents=True,exist_ok=True)
    target=BACKUPS/('htt_r151_higher_moment_spectral_'+git('rev-parse','--short=10','HEAD')+'_20261130.tar.gz')
    with target.open('xb') as fileobj, tarfile.open(fileobj=fileobj,mode='w:gz') as out:
        info=tarfile.TarInfo('SNAPSHOT_MANIFEST.json');info.size=len(payload)
        out.addfile(info,io.BytesIO(payload))
        for name,p in sorted(sources.items()): out.add(p,arcname=name,recursive=False)
    checked, read_payload, verification = verify_archive_stream(target)
    if read_payload != payload:
        raise ValueError('archive manifest mismatch')
    publish_archive_record(target, checked, read_payload, verification)


def archive():
    # The same native dispatcher lock excludes any new job during snapshot.
    with (RUN/'campaign/.campaign.lock').open('r+') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        archive_locked()


def resume_archive():
    """Finish verification of the preserved archive without recreating its bytes."""
    if (DOC/'C10_BACKUP.json').exists():
        raise FileExistsError('archive already verified; preserve its record')
    target=BACKUPS/('htt_r151_higher_moment_spectral_'+git('rev-parse','--short=10','HEAD')+'_20261130.tar.gz')
    if target.is_symlink() or not target.is_file():
        raise ValueError('expected this cycle\'s preserved ordinary archive')
    with (RUN/'campaign/.campaign.lock').open('r+') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        metadata, payload, verification = verify_archive_stream(target)
        if metadata['before_C10_head'] != git('rev-parse','HEAD'):
            raise ValueError('preserved archive belongs to another stage')
        publish_archive_record(target, metadata, payload, verification)


def _verified_run_reader(inp, run_files):
    """Return read(relative_name) -> (verified_bytes, original_permission_bits).

    Only canonical analysis_runs/<manifest-relative-name> members participate.
    Hard links are resolved explicitly through declared run-file members, then
    materialized by the caller as independent regular files. No archive member
    is extracted to the filesystem by this helper.
    """
    prefix = 'analysis_runs/'

    def relative_path(name):
        if (not isinstance(name, str) or not name or '\x00' in name
                or '\\' in name or any(p in ('', '.', '..') for p in name.split('/'))):
            raise ValueError('invalid archived relative run path')
        return name

    expected = {}
    for name, row in run_files.items():
        name = relative_path(name)
        size, digest = row['bytes'], row['sha256']
        if (type(size) is not int or size < 0 or not isinstance(digest, str)
                or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest)):
            raise ValueError('invalid run-file manifest identity')
        expected[prefix + name] = (size, digest)

    members = {}
    for member in inp.getmembers():
        if member.name.startswith(prefix):
            if member.name not in expected:
                raise ValueError('archive run member outside declared manifest')
            if member.name in members:
                raise ValueError('duplicate archive run member')
            members[member.name] = member
    if set(members) != set(expected):
        raise ValueError('declared run-file member missing from archive')

    linked_targets = {m.linkname for m in members.values() if m.islnk()}
    cached_link_payloads = {}

    def read(name):
        current = prefix + relative_path(name)
        if current not in expected:
            raise ValueError('requested run file outside declared manifest')
        original = members[current]
        seen, chain = set(), []
        while True:
            if current in seen:
                raise ValueError('archive hard-link cycle')
            if current not in expected or current not in members:
                raise ValueError('hard-link target outside declared run-file manifest')
            seen.add(current)
            chain.append(current)
            member = members[current]
            if member.isfile():
                break
            if not member.islnk():
                raise ValueError('only regular run files or internal hard links are allowed')
            target = member.linkname
            if not isinstance(target, str) or not target.startswith(prefix):
                raise ValueError('hard-link target outside analysis_runs')
            current = prefix + relative_path(target[len(prefix):])

        identity = expected[current]
        if any(expected[name] != identity for name in chain):
            raise ValueError('hard-link chain manifest identities disagree')
        size, digest = identity
        if member.size != size:
            raise ValueError('archive regular member size mismatch')
        if current in cached_link_payloads:
            return cached_link_payloads[current], original.mode & 0o777
        # member is already regular: never invoke tarfile's implicit link search.
        source = inp.extractfile(member)
        if source is None:
            raise ValueError('archive regular member has no readable content')
        with source:
            content = source.read(size + 1)
        if len(content) != size or hashlib.sha256(content).hexdigest() != digest:
            raise ValueError('archive member identity mismatch')
        if current in linked_targets:
            cached_link_payloads[current] = content
        return content, original.mode & 0o777

    return read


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
        read_run_member=_verified_run_reader(inp,record['run_files'])
        # The archive stores run names lexically. Read regular payloads in the
        # same order and cache only link targets to avoid backward gzip seeks.
        for name in sorted(record['run_files']):
            content,mode=read_run_member(name)
            target=staging/Path(name);target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as output:output.write(content)
            target.chmod(mode)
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
    result={'schema':'htt.r151.cleanup.1','status':'completed','removed_run_root':str(RUN),
            'removed_regular_files':record['run_regular_files'],'removed_regular_bytes':record['run_regular_bytes'],
            'archive':record['archive'],'archive_sha256':record['sha256'],
            'path_absent_after_cleanup':not RUN.exists(),'R148_scratch_retained':True,
            'R148_reason':'Prior automatic approval review required further confirmation; no repeat deletion attempted.',
            'existing_user_worktree_and_unique_backups_retained':True,'completed_utc':datetime.now(timezone.utc).isoformat()}
    write_json(DOC/'C10_CLEANUP.json',result)
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['archive','resume-archive','cleanup','restore'])
    args=parser.parse_args()
    {'archive':archive,'resume-archive':resume_archive,'cleanup':cleanup,'restore':restore}[args.action]()
