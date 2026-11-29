from pathlib import Path
import subprocess as sp,json,hashlib
from scripts.r145.common import DOC,ROOT,read,write,sha
BRANCH="research/r69-observable-physics-bridges-20261118"
def git(*a):return sp.check_output(["git",*a],text=True).strip()
def publish(stage,msg,paths,expected):
    assert git("branch","--show-current")==BRANCH and git("rev-parse","HEAD")==expected and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==expected
    rel=[str(Path(p).resolve().relative_to(ROOT)) for p in paths]
    assert all(x.startswith(("scripts/r145/","tests/r145/",str(DOC.relative_to(ROOT))+"/")) for x in rel)
    git("add","--",*rel);git("commit","--only","-m",f"R145 {stage}: {msg}","--",*rel)
    rev=git("rev-parse","HEAD");sp.run(["git","push","origin","HEAD:refs/heads/"+BRANCH],check=True)
    assert git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==rev
    print("VERIFIED_PUSH",stage,rev,flush=True);return rev
