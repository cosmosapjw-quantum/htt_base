"""Apply the exact HTT R151 native consumer delta to a private crate export."""
from pathlib import Path
import hashlib
import json
import re
import subprocess


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def apply(crate, directory=None):
    crate = Path(crate).resolve()
    directory = Path(directory or Path(__file__).with_name('native')).resolve()
    identity = json.loads((directory/'PATCH_IDENTITIES.json').read_text())
    patch = directory/'higher_moments.patch'
    if sha(patch) != identity['patch_sha256']:
        raise ValueError('native patch bytes do not match identity')
    paths = re.findall(r'^\+\+\+ b/(.+)$', patch.read_text(), flags=re.MULTILINE)
    if sorted(paths) != sorted(identity['files']):
        raise ValueError('native patch file set differs from identity')
    for rel, row in identity['files'].items():
        path = (crate/rel).resolve()
        if not path.is_relative_to(crate) or sha(path) != row['before_sha256']:
            raise ValueError(f'native patch original source mismatch: {rel}')
    subprocess.run(['git','apply','--check',str(patch)],cwd=crate,check=True)
    subprocess.run(['git','apply',str(patch)],cwd=crate,check=True)
    for rel, row in identity['files'].items():
        if sha(crate/rel) != row['after_sha256']:
            raise ValueError(f'native patch output mismatch: {rel}')
    return identity
