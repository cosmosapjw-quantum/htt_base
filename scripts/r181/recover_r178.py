"""Recover and test the R178 Git evidence without replacing dirty working files."""
from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from scripts.r181.analysis import ROOT, R178, frozen_manifest, digest

PIN = "1b77bed3d5304fea32dde75158d283db1ac1d36c"
ZERO_PATHS = [
    "scripts/r178/__init__.py",
    "scripts/r178/build_paper.py",
    "scripts/r178/massive_vlasov_history.py",
    "scripts/r178/paper_sources.py",
    "tests/r178/test_massive_vlasov_history.py",
    "tests/r178/test_r178_paper_and_preservation.py",
    str(R178/"review/C9_INDEPENDENT_REVIEW.md"),
]

def read_blob(root, rel):
    return subprocess.check_output(["git","show",f"{PIN}:{rel}"],cwd=root)

def check(root=ROOT):
    doc=frozen_manifest(root,R178,verify_entries=False)
    data={}
    changed=[]
    for item in doc["files"]:
        rel=item["path"]
        b=read_blob(root,rel)
        if len(b)!=item["bytes"] or hashlib.sha256(b).hexdigest()!=item["sha256"]:
            raise ValueError(f"committed R178 identity mismatch: {rel}")
        p=root/rel
        if not p.is_file() or p.stat().st_size!=len(b) or digest(p)!=item["sha256"]:
            changed.append(rel)
        if rel in ZERO_PATHS:
            data[rel]=b
    if not set(changed).issubset(ZERO_PATHS) or set(data)!=set(ZERO_PATHS):
        raise RuntimeError("unexpected R178 manifest differences")
    return data,changed,len(doc["files"])

def load_from_blob(module_name, logical_path, data):
    # A subprocess-local module only. __file__ resolves existing source-relative
    # dependencies; the executed bytes are the verified Git blob, not this path.
    m=types.ModuleType(module_name)
    m.__file__=str(logical_path)
    m.__package__=module_name.rpartition(".")[0]
    sys.modules[module_name]=m
    exec(compile(data,f"git:{PIN}:{logical_path.name}","exec"),m.__dict__)
    return m

def execute(root=ROOT):
    data,changed,count=check(root)
    import scripts.r178 as pkg
    name="scripts.r178.massive_vlasov_history"
    m=load_from_blob(name,root/"scripts/r178/massive_vlasov_history.py",data["scripts/r178/massive_vlasov_history.py"])
    setattr(pkg,"massive_vlasov_history",m)
    test=load_from_blob("r181_recovered_science_test",root/"tests/r178/test_massive_vlasov_history.py",data["tests/r178/test_massive_vlasov_history.py"])
    suite=unittest.defaultTestLoader.loadTestsFromModule(test)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    return {"source_commit":PIN,"manifest_git_blobs_verified":count,
            "worktree_mismatches":changed,"tests_run":outcome.testsRun,
            "failures":len(outcome.failures),"errors":len(outcome.errors),
            "successful":outcome.wasSuccessful(),"worktree_mutated":False,
            "scope":"pinned massive-Vlasov scientific tests only; not historical preservation assertions or a new canonical CAS run"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--materialize",type=Path)
    a=p.parse_args()
    data,changed,count=check(ROOT)
    if a.materialize:
        # Extract only the damaged paths to a fresh non-repository directory.
        dest=a.materialize.resolve()
        if dest.exists() or dest.is_relative_to(ROOT):
            raise ValueError("fresh output outside the checkout required")
        dest.mkdir(parents=True,exist_ok=False)
        for rel,content in data.items():
            f=dest/rel; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(content)
            if hashlib.sha256(f.read_bytes()).digest()!=hashlib.sha256(content).digest():
                raise IOError("recovery copy mismatch")
    r=execute()
    r["materialized_path"]=str(dest) if a.materialize else None
    r["materialized_sha256"]={rel:hashlib.sha256(content).hexdigest() for rel,content in data.items()} if a.materialize else {}
    a.output.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r))
    return 0 if r["successful"] else 1

if __name__=="__main__":
    raise SystemExit(main())
