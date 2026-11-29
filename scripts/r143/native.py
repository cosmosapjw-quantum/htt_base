"""R143 four-way native modes, reusing original transactional protocol."""
import json,time,subprocess as sp
from pathlib import Path
import numpy as np
from scripts.r142.native import Native as Parent, arrays, CASES
from scripts.r139.runner import Native as Reader
from scripts.r143.build import DOC
from scripts.r134.owner_sources import shafile
PREV=DOC.parent/"R142_POSITIVE_GAUSS_SOURCE_20261129"
MODES={"base":0,"age":1,"slab":2,"both":3}
def read(n):return json.loads((DOC/n).read_text())
def load():
    l=read("INPUT_LOCK.json");b=read("C5_BUILD.json");return l,b,Path(b["scratch"])
def endpoint(ep):
    r=read("R7_WITNESS.json")["windows"][ep];return r["a0"],r["a1"]
class Native(Parent):
    def __init__(self,window,mode,rule,tag,l,b,scratch,order=2,scale=None):
        r=l["windows"][window];d=Path(r["source_root"]);exe=Path(b[r["source_identity_sha256"]]["path"])
        assert shafile(exe)==b[r["source_identity_sha256"]]["binary_sha256"]
        assert shafile(d/"source_identity.txt")==r["source_identity_sha256"] and shafile(d/"config.cfg")==r["config_sha256"]
        cp=r["checkpoint_path"];assert cp is None or shafile(Path(cp))==r["checkpoint_sha256"]
        p=PREV/("SOURCE_"+rule+".tsv");assert shafile(p)==l["source_sha256" if rule=="g4" else "source_g2_sha256"];arg=str(p.resolve())
        sc="-" if scale is None else str(scale.resolve())
        self.logpath=scratch/(tag+"__"+window+".tsv");self.errpath=scratch/(tag+"__"+window+".err")
        self.log=self.logpath.open("x");self.err=self.errpath.open("x")
        self.p=sp.Popen([str(exe),str(d/"config.cfg"),cp or "-",str(order),arg,sc,str(MODES[mode])],stdin=sp.PIPE,stdout=sp.PIPE,stderr=self.err,text=True,bufsize=1)
        self.rows=[];self.stages=[];self.trials=[];self.cross=[np.zeros(6)];self.failures=[];self.t0=time.monotonic()
        self.row=self.read("READY");self.rows.append(self.row.copy());self.start_rhs=self.row[16]
        self.source=self.read("SOURCE").reshape(-1,4);self.kt=self.read("KT")
        np.testing.assert_array_equal(self.source,np.loadtxt(arg))
def fixed(window,mode,rule,steps,l,b,scratch,tag="fixed",order=2,span=None):
    ep=window.split("_")[-1];a,end=endpoint(ep)
    if span is not None:end=float(a*np.exp(span))
    n=Native(window,mode,rule,tag+f"_{mode}_{rule}_n{steps}_o{order}",l,b,scratch,order)
    try:
        assert n.row[0]==a
        h=np.log(end/a)
        for j in range(1,steps+1):n.fixed(end if j==steps else float(a*np.exp(h*j/steps)))
        r=n.finish();r.update({"window":window,"mode":mode,"rule":rule,"order":order,"steps":steps})
        print("RUN",window,mode,rule,order,steps,"rhs",r["rhs_all"],"cross",r["crossings"][:3],"s",round(r["elapsed_s"],3),flush=True)
        return r
    finally:n.close()
