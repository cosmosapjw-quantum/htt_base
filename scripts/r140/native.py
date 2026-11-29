"""Run historical R139 stage equations with q-aware source and explicit shared endpoints."""
import json,time,subprocess as sp
from pathlib import Path
import numpy as np
from scripts.r139.runner import Native as Parent,CASES
from scripts.r140.build import DOC
from scripts.r134.owner_sources import shafile
class Native(Parent):
    def __init__(self,window,order,q,tag,l,b,scratch):
        r=l["windows"][window];d=Path(r["source_root"]);exe=Path(b[r["source_identity_sha256"]]["path"])
        assert shafile(exe)==b[r["source_identity_sha256"]]["binary_sha256"]
        assert shafile(d/"source_identity.txt")==r["source_identity_sha256"] and shafile(d/"config.cfg")==r["config_sha256"]
        cp=r["checkpoint_path"];assert cp is None or shafile(Path(cp))==r["checkpoint_sha256"]
        self.logpath=scratch/(tag+"__"+window+".tsv");self.errpath=scratch/(tag+"__"+window+".err")
        self.log=self.logpath.open("x");self.err=self.errpath.open("x")
        self.p=sp.Popen([str(exe),str(d/"config.cfg"),cp or "-",str(order),str(q)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=self.err,text=True,bufsize=1)
        self.rows=[];self.stages=[];self.trials=[];self.t0=time.monotonic();self.row=self.read("READY");self.rows.append(self.row.copy());self.start_rhs=self.row[16]
def read(n):return json.loads((DOC/n).read_text())
def load():
    l=read("INPUT_LOCK.json");b=read("C5_BUILD.json");return l,b,Path(b["scratch"])
def endpoint(epoch):
    z=read("R7_EXACT.json")["windows"][epoch];return z["a0"],z["a1"]
def fixed(window,order,q,steps,l,b,scratch,tag="fixed"):
    epoch=window.split("_")[-1];a,end=endpoint(epoch)
    n=Native(window,order,q,tag+f"_o{order}_q{q}_n{steps}",l,b,scratch)
    try:
        assert n.row[0]==a
        h=np.log(end/a)
        for j in range(1,steps+1):n.fixed(end if j==steps else float(a*np.exp(h*j/steps)))
        r=n.finish();r.update({"window":window,"order":order,"q":q,"steps":steps})
        print("RUN",window,order,q,steps,"rhs",r["rhs_all"],"nodes",r["max_nodes"],"s",round(r["elapsed_s"],3),flush=True)
        return r
    finally:n.close()
def arrays(s,r):
    p=s/r["path"];assert shafile(p)==r["sha256"]
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def same(s,r,t,q):
    a=arrays(s,r);b=arrays(t,q);assert a.keys()==b.keys()
    for k in a:np.testing.assert_array_equal(a[k],b[k],err_msg=k)
