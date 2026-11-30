"""Build the pinned HTT nine-carrier consumer; never modifies producer checkouts."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import time

try:
    from .native_patch import apply as apply_patch, sha
except ImportError:
    from native_patch import apply as apply_patch, sha

DEFAULT_REPO = Path('/home/cosmosapjw/Dropbox/bianchi/htt_base')
DEFAULT_OUTPUT = Path('/home/cosmosapjw/htt-r151-analysis/native_build')
PRODUCER_LOCK = 'docs/research_program/observational_publication_20261015/R148_LOCALIZED_RESPONSE_ATLAS_20261129/INPUT_LOCK.json'
R120 = 'docs/research_program/observational_publication_20261015/R120_NATIVE_FAMILY_MANIFOLD_20261128'
OVERLAY_HASHES = {
    'BASS_CARGO_ORIGINAL.toml':'45f9d4ee54d4a8b9e4e931b7f36dcb5e4acbd46df4f474819be8ce8d0027a496',
    'BASS_CARGO_OVERLAY.toml':'c4a1ead34b24d275909f17b14fc09247941125835e227a344cf5ac908f1c19f9',
    'BASS_LOCK_ORIGINAL.lock':'4d1524befe4f97193b12fcd1bba611ffdae2ec2393778d011dbb5ae69f41b481',
    'BASS_LOCK_OVERLAY.lock':'9caa013245a62ac205df218b922d457267e30c91d0aa428e70f7c2fbcf367f7d',
}


def write(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    temporary.replace(path)


def git(repo, *args):
    return subprocess.check_output(['git','-C',str(repo),*args])


def export(raw, directory):
    directory.mkdir(parents=True,exist_ok=False)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        archive.extractall(directory,filter='data')


def source_inventory(output):
    result = {}
    for prefix in ('bass_repo','rec','rei_repo'):
        for path in sorted((output/prefix).rglob('*')):
            if path.is_symlink():
                raise ValueError('source extraction contains symlink')
            if path.is_file():
                result[str(path.relative_to(output))] = sha(path)
    return result


def prepare(repo, output, patch_dir, resume=False, replace_patch=False):
    lock_path = repo/PRODUCER_LOCK
    producers = json.loads(lock_path.read_text())['producers']
    paths = {'bass':output/'bass_repo/_rustcore',
             'rec':output/'rec', 'rei':output/'rei_repo/rust/rei_microphysics'}
    marker = output/'PREPARED.json'
    if marker.exists():
        if not resume:
            raise FileExistsError('native extraction already exists; use --resume')
        existing = json.loads(marker.read_text())
        if source_inventory(output) != existing['source_inventory']:
            raise ValueError('prepared source files changed outside declared patch repair')
        if sha(lock_path) != existing['producer_lock_sha256']:
            raise ValueError('producer lock changed')
        requested = json.loads((patch_dir/'PATCH_IDENTITIES.json').read_text())
        if requested['patch_sha256'] != existing['patch']['patch_sha256']:
            if not replace_patch:
                raise ValueError('patch revision changed; use explicit --replace-patch repair')
            before = output/('PREPARED_BEFORE_REPAIR_'+str(len(list(output.glob('PREPARED_BEFORE_REPAIR_*'))))+'.json')
            write(before, existing)
            for rel in existing['patch']['files']:
                row = producers['bass']
                (paths['bass']/rel).write_bytes(git(row['repo'],'show',row['commit']+':'+row['crate']+'/'+rel))
            existing['patch'] = apply_patch(paths['bass'],patch_dir)
            existing['source_inventory'] = source_inventory(output)
            existing['repaired_utc'] = datetime.now(timezone.utc).isoformat()
            existing['previous_prepared'] = str(before)
            write(marker,existing)
        return paths, existing
    if resume or replace_patch:
        raise ValueError('cannot resume or replace an absent prepared extraction')
    for name,path in paths.items():
        if path.exists():
            raise FileExistsError(f'nonempty undeclared native source path: {path}')
    for name,row in producers.items():
        tree = git(row['repo'],'rev-parse',row['commit']+':'+row['crate']).decode().strip()
        if tree != row['crate_tree']:
            raise ValueError(f'producer crate tree mismatch: {name}')
        export(git(row['repo'],'archive',row['commit']+':'+row['crate']),paths[name])
        for rel,expected in row.get('extra_trees',{}).items():
            actual = git(row['repo'],'rev-parse',row['commit']+':'+rel).decode().strip()
            if actual != expected:
                raise ValueError(f'producer extra tree mismatch: {rel}')
            # Extract the prefixed generated/runtime paths beside the crate.
            with tarfile.open(fileobj=io.BytesIO(git(row['repo'],'archive',row['commit'],rel))) as archive:
                archive.extractall(output/'bass_repo',filter='data')
        for rel,expected in row.get('external_includes',{}).items():
            raw = git(row['repo'],'show',row['commit']+':'+rel)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f'producer include mismatch: {rel}')
            target = output/'rei_repo'/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
    overlays = {}
    for filename,expected in OVERLAY_HASHES.items():
        path = repo/R120/filename
        if sha(path) != expected:
            raise ValueError(f'Cargo overlay source changed: {filename}')
        overlays[filename] = expected
    for filename,stem,extension in [('Cargo.toml','BASS_CARGO','.toml'),('Cargo.lock','BASS_LOCK','.lock')]:
        target = paths['bass']/filename
        original = repo/R120/(stem+'_ORIGINAL'+extension)
        if target.read_bytes() != original.read_bytes():
            raise ValueError(f'original Cargo file changed: {filename}')
        target.write_bytes((repo/R120/(stem+'_OVERLAY'+extension)).read_bytes())
    patch = apply_patch(paths['bass'],patch_dir)
    receipt = {'schema':'htt.r151.native_preparation.1',
        'prepared_utc':datetime.now(timezone.utc).isoformat(),
        'producer_lock':str(lock_path),'producer_lock_sha256':sha(lock_path),
        'producers':{k:{key:v[key] for key in ['repo','commit','crate','crate_tree','extra_trees','external_includes'] if key in v} for k,v in producers.items()},
        'Cargo_overlays':overlays,'patch':patch,
        'source_inventory':source_inventory(output),
        'scope':'private crate export; exact producer sources plus declared HTT spectral patch and existing dependency overlay',
        'producer_working_files_modified':False}
    write(marker,receipt)
    return paths,receipt


def run_logged(argv, output, stem, environment, timeout=1800):
    stdout = output/(stem+'.stdout')
    stderr = output/(stem+'.stderr')
    started = time.monotonic()
    receipt = {'argv':argv,'started_utc':datetime.now(timezone.utc).isoformat()}
    with stdout.open('xb') as out, stderr.open('xb') as err:
        try:
            process = subprocess.run(argv,stdout=out,stderr=err,env=environment,timeout=timeout)
            receipt['exit_code'] = process.returncode
        except subprocess.TimeoutExpired:
            receipt['exit_code'] = None
            receipt['failure'] = 'timeout'
    receipt.update(wall_s=time.monotonic()-started,stdout=str(stdout),stderr=str(stderr),
                   stdout_sha256=sha(stdout),stderr_sha256=sha(stderr))
    return receipt


def build(repo, output, patch_dir, resume=False, replace_patch=False):
    output = output.resolve()
    if output != DEFAULT_OUTPUT:
        raise ValueError('this execution contract only authorizes the R151 native_build directory')
    output.mkdir(parents=True,exist_ok=True)
    index = len(list(output.glob('BUILD_ATTEMPT_*.json')))
    receipt_path = output/f'BUILD_ATTEMPT_{index:04d}.json'
    receipt = {'schema':'htt.r151.native_build.1','status':'preparing',
               'attempt':index,'output':str(output),'started_utc':datetime.now(timezone.utc).isoformat()}
    write(receipt_path,receipt)
    try:
        paths, preparation = prepare(repo,output,patch_dir,resume,replace_patch)
        receipt['preparation_sha256'] = sha(output/'PREPARED.json')
        receipt['patch'] = preparation['patch']
        receipt['rustc'] = subprocess.check_output(['rustc','--version'],text=True).strip()
        receipt['cargo'] = subprocess.check_output(['cargo','--version'],text=True).strip()
        environment = dict(os.environ,CARGO_BUILD_JOBS='2',RAYON_NUM_THREADS='2',
                           OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
        receipt['environment_overrides'] = {k:environment[k] for k in
            ['CARGO_BUILD_JOBS','RAYON_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS']}
        common = ['--offline','--locked','--release','--manifest-path',str(paths['bass']/'Cargo.toml'),
                  '--target-dir',str(output/'target')]
        receipt['status'] = 'compiling';write(receipt_path,receipt)
        receipt['build'] = run_logged(['cargo','build',*common,'--example','homogeneous_sky'],
                                     output,f'BUILD_{index:04d}',environment)
        write(receipt_path,receipt)
        if receipt['build']['exit_code'] != 0:
            raise RuntimeError('native build failed; see preserved stderr')
        binary = output/'target/release/examples/homogeneous_sky'
        destination = output/'binaries/homogeneous_sky_m6'
        destination.parent.mkdir(exist_ok=True)
        if destination.exists():
            previous = destination.with_name(f'homogeneous_sky_m6_attempt_{index-1:04d}')
            if previous.exists():
                raise FileExistsError(previous)
            destination.rename(previous)
            receipt['previous_binary'] = {'path':str(previous),'sha256':sha(previous)}
        shutil.copy2(binary,destination)
        receipt['binary'] = {'path':str(destination),'sha256':sha(destination),'bytes':destination.stat().st_size}
        receipt['status'] = 'testing';write(receipt_path,receipt)
        receipt['tests'] = run_logged(['cargo','test',*common,'--lib','r151_tests','--','--test-threads=1','--nocapture'],
                                     output,f'TEST_{index:04d}',environment)
        write(receipt_path,receipt)
        if receipt['tests']['exit_code'] != 0:
            raise RuntimeError('native targeted tests failed; see preserved stdout/stderr')
        if source_inventory(output) != preparation['source_inventory']:
            raise ValueError('native sources changed during build/test')
        receipt['status'] = 'completed'
        receipt['source_inventory_sha256'] = hashlib.sha256(json.dumps(preparation['source_inventory'],sort_keys=True).encode()).hexdigest()
        receipt['completed_utc'] = datetime.now(timezone.utc).isoformat()
        write(receipt_path,receipt);write(output/'BUILD_RECEIPT.json',receipt)
        return receipt
    except Exception as error:
        receipt['status'] = 'failed'
        receipt['error'] = repr(error)
        write(receipt_path,receipt)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=DEFAULT_REPO)
    parser.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument('--patch-directory',type=Path,default=Path(__file__).with_name('native'))
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--replace-patch',action='store_true')
    args = parser.parse_args()
    result = build(args.repo.resolve(),args.output,args.patch_directory.resolve(),args.resume,args.replace_patch)
    print(json.dumps({'status':result['status'],'binary':result['binary'],
        'build_exit':result['build']['exit_code'],'test_exit':result['tests']['exit_code'],
        'receipt':str(args.output/'BUILD_RECEIPT.json')},indent=2),flush=True)


if __name__ == '__main__':
    main()
