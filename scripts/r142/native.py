"""Native fixed and transactional runs with exact source-table and threshold-count evidence."""
import json,time,subprocess as sp
from pathlib import Path
import numpy as np
from scripts.r139.runner import Native as Parent,CASES
from scripts.r140.native import arrays
from scripts.r142.build import DOC
from scripts.r134.owner_sources import shafile
def read(n):return json.loads((DOC/n).read_text())
def load():
    l=read("INPUT_LOCK.json");b=read("C5_BUILD.json");return l,b,Path(b["scratch"])
def endpoint(ep):
    r=read("R7_EXACT.json")["windows"][ep];return r["a0"],r["a1"]
class Native(Parent):
    def __init__(self,window,order,rule,tag,l,b,scratch,scale=None):
        r=l["windows"][window];d=Path(r["source_root"]);exe=Path(b[r["source_identity_sha256"]]["path"])
        assert shafile(exe)==b[r["source_identity_sha256"]]["binary_sha256"]
        assert shafile(d/"source_identity.txt")==r["source_identity_sha256"] and shafile(d/"config.cfg")==r["config_sha256"]
        cp=r["checkpoint_path"];assert cp is None or shafile(Path(cp))==r["checkpoint_sha256"]
        arg=rule[1:]
        if rule.startswith("g"):
            p=DOC/("SOURCE_"+rule+".tsv");assert shafile(p)==read("C2_SOURCE.json")["tables"][rule]["sha256"];arg=str(p.resolve())
        sc="-"
        if scale is not None:sc=str(scale.resolve())
        self.logpath=scratch/(tag+"__"+window+".tsv");self.errpath=scratch/(tag+"__"+window+".err")
        self.log=self.logpath.open("x");self.err=self.errpath.open("x")
        self.p=sp.Popen([str(exe),str(d/"config.cfg"),cp or "-",str(order),arg,sc],stdin=sp.PIPE,stdout=sp.PIPE,stderr=self.err,text=True,bufsize=1)
        self.rows=[];self.stages=[];self.trials=[];self.cross=[np.zeros(6)];self.failures=[];self.t0=time.monotonic()
        self.row=self.read("READY");self.rows.append(self.row.copy());self.start_rhs=self.row[16]
        self.source=self.read("SOURCE").reshape(-1,4);self.kt=self.read("KT")
        assert len(self.source)==48*int(rule[1:]) and len(self.kt)==1
        if rule.startswith("g"):np.testing.assert_array_equal(self.source,np.loadtxt(arg))
    def read(self,tag):
        if tag=="FINAL":np.testing.assert_array_equal(super().read("CROSS"),self.cross[-1])
        return super().read(tag)
    def trial(self,to):
        self.send("T "+format(to,".17g"));line=self.p.stdout.readline()
        if not line:raise RuntimeError(f"{self.logpath.name} EOF: {self.p.poll()} {self.errpath.read_text()[-2000:]}")
        self.log.write(line);self.log.flush();a=line.rstrip("\n").split("\t");v=np.array(a[1:],float);assert np.isfinite(v).all() and np.all(v>=0)
        if a[0]=="TRIALFAIL":
            assert len(v)==1;self.failures.append({"to":to,"rhs":int(v[0])});return None
        assert a[0]=="TRIAL" and len(v)==16;self.trials.append(v);return v
    def reject(self):
        super().reject();np.testing.assert_array_equal(self.read("RCROSS"),self.cross[-1])
    def fixed(self,to):
        super().fixed(to);self.cross.append(self.read("ACROSS"))
    def accept(self,to):
        super().accept(to);self.cross.append(self.read("ACROSS"))
    def finish(self):
        r=super().finish();p=self.logpath.with_suffix(".npz")
        with np.load(p,allow_pickle=False) as z:a={k:z[k] for k in z.files}
        x=np.array(self.cross);assert np.all(np.diff(x,axis=0)>=0)
        np.savez_compressed(p,**a,source=self.source,kt=self.kt,cross=x);r["sha256"]=shafile(p);r["crossings"]=x[-1].tolist();r["failed_trials"]=self.failures;return r
def fixed(window,rule,steps,l,b,scratch,tag="fixed",order=2,span=None):
    ep=window.split("_")[-1];a,end=endpoint(ep)
    if span is not None:end=float(a*np.exp(span))
    n=Native(window,order,rule,tag+f"_{rule}_n{steps}_o{order}",l,b,scratch)
    try:
        assert n.row[0]==a
        h=np.log(end/a)
        for j in range(1,steps+1):n.fixed(end if j==steps else float(a*np.exp(h*j/steps)))
        r=n.finish();r.update({"window":window,"rule":rule,"order":order,"steps":steps})
        print("RUN",window,rule,order,steps,"rhs",r["rhs_all"],"cross",r["crossings"][:3],"s",round(r["elapsed_s"],3),flush=True)
        return r
    finally:n.close()
