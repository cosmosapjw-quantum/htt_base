"""R146 consumer-only crossed geometry/source attribution."""
import json,tarfile,hashlib,subprocess as sp,gzip,os
from pathlib import Path
import numpy as np
from scripts.r145.common import (DOC as P,ROOT,R120,CASES,FHE,JOIN,END,sha,table,save_table,check_support,early_table,finite_table,clock,independent_visibility,rms,signed)
DOC=P.parent/"R146_GEOMETRY_SOURCE_FACTORIZATION_20261129"
BASE="3dfad4e9cdc87f798ee828cf2714f749c7b9dfdd"
BRANCH="research/r69-observable-physics-bridges-20261118"
GEOS=("I","VIIh")
def read(n):return json.loads((DOC/n).read_text())
def write(n,o):
    p=DOC/n;p.write_text(json.dumps(o,indent=2,allow_nan=False)+"\n");return p
def git(*a):return sp.check_output(["git",*a],text=True).strip()
def publish(stage,msg,paths,expected):
    assert git("rev-parse","HEAD")==expected and git("branch","--show-current")==BRANCH and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==expected
    paths=[str(Path(p).resolve().relative_to(ROOT)) for p in paths]
    assert all(p.startswith(("scripts/r146/","tests/r146/",str(DOC.relative_to(ROOT))+"/")) for p in paths)
    git("add","--",*paths);git("commit","--only","-m",f"R146 {stage}: {msg}","--",*paths)
    h=git("rev-parse","HEAD");sp.run(["git","push","origin","HEAD:refs/heads/"+BRANCH],check=True);assert git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==h
    print("VERIFIED_PUSH",stage,h,flush=True);return h
def allocation(v):
    """Symmetric 2x2 factorial on scalar outcomes, rows G, cols H (I,VIIh)."""
    a,b,c,d=np.asarray(v,dtype=float).ravel()
    return {"geometry":float(((c-a)+(d-b))/2),"source":float(((b-a)+(d-c))/2),"interaction":float(d-c-b+a),"total":float(d-a)}
def summarize(x):
    return {"joint_rms":rms(x),"TEB_rms":[rms(x[:,j]) for j in range(3)]}
def union_tables(rec,traces,width=1e-5):
    """All arms share the complete early knot union including both REC traces."""
    for x in traces.values():assert x[0,0]==0 and abs(x[-1,0]-JOIN)<1e-12 and np.all(np.diff(x[:,0])>0)
    end=JOIN-width;ks=np.unique(np.r_[rec[rec[:,0]<end,0],end,JOIN,*[x[x[:,0]<end,0] for x in traces.values()]])
    base=np.interp(ks,rec[:,0],rec[:,1])
    out={"raw":np.c_[ks,base]}
    for k,x in traces.items():
        y=base+np.interp(ks,x[:,0],x[:,1]);assert np.min(y)>=0 and np.max(y)<=1+2*FHE+1e-10
        out[k]=np.c_[ks,y]
    return out
def stable_mass_delta(a):
    d,near,_,m,dd,dn,_,_=a.T
    return m*np.expm1(-dn)+np.exp(-near-d-dn)*(-np.expm1(-dd))
