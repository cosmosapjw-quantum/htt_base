"""Run R141 candidates, emit actual owner source cells and preserve stage evidence."""
import json,time,subprocess as sp
from pathlib import Path
import numpy as np
from scripts.r140.native import Native as Parent,arrays,same
from scripts.r141.build import DOC
from scripts.r134.owner_sources import shafile
class Native(Parent):
    def __init__(self,window,order,q,tag,l,b,scratch):
        super().__init__(window,order,q,tag,l,b,scratch)
        self.source=self.read("SOURCE").reshape(-1,4);self.kt=self.read("KT")
        assert len(self.kt)==1 and len(self.source)==48*q
    def finish(self):
        r=super().finish()
        p=self.logpath.with_suffix(".npz")
        with np.load(p,allow_pickle=False) as z:a={k:z[k] for k in z.files}
        np.savez_compressed(p,**a,source=self.source,kt=self.kt)
        r["sha256"]=shafile(p);return r
def read(n):return json.loads((DOC/n).read_text())
def load():
    l=read("INPUT_LOCK.json");b=read("C5_BUILD.json");return l,b,Path(b["scratch"])
def endpoint(epoch):
    r=read("R7_EXACT.json")["windows"][epoch];return r["a0"],r["a1"]
def fixed(window,method,order,q,steps,l,b,scratch,tag="fixed",span=None):
    epoch=window.split("_")[-1];a,end=endpoint(epoch)
    if span is not None:end=float(a*np.exp(span))
    n=Native(window,order,q,tag+f"_{method}_o{order}_q{q}_n{steps}",l,b,scratch)
    try:
        assert n.row[0]==a
        h=np.log(end/a)
        for j in range(1,steps+1):n.fixed(end if j==steps else float(a*np.exp(h*j/steps)))
        r=n.finish();r.update({"window":window,"method":method,"order":order,"q":q,"steps":steps})
        print("RUN",window,method,order,q,steps,"rhs",r["rhs_all"],"nodes",r["max_nodes"],"s",round(r["elapsed_s"],3),flush=True)
        return r
    finally:n.close()
