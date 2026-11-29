"""Run actual historical native owner in a transactional synchronized protocol."""
import json,time,subprocess as sp,contextlib
from pathlib import Path
import numpy as np
from scripts.r134.owner_sources import shafile
from scripts.r137.run_restart import FHE,FIELDS
from common.multistep_spectral_owner import owner_budget
from scripts.r139.oracle import moments,scores
from scripts.r139.build import DOC
NAMES=["N","U_scaled","M2_scaled","sigma_HI","sigma_HeI","sigma_HeII","heat_HI","heat_HeI","heat_HeII","xHII","xHeII","xHeIII","w"]
STAGE=["a0","a_mid","a1","dt_s","source_N","source_U_eV","P0","P1","P2","RR0","RR1","RR2","CI0","CI1","CI2","DR","res0","res1","res2","res3","absorption_residual","reevaluation_stock_L1"]
CASES=["ZERO","SHEAR_PLUS","SHEAR_MINUS"]
def load():
    l=json.loads((DOC/"INPUT_LOCK.json").read_text());b=json.loads((DOC/"C5_BUILD.json").read_text());return l,b,Path(b["scratch"])
class Native:
    def __init__(self,window,order,tag,l,b,scratch):
        r=l["windows"][window];d=Path(r["source_root"]);exe=Path(b["builds"][r["source_identity_sha256"]]["path"]);assert shafile(exe)==b["builds"][r["source_identity_sha256"]]["binary_sha256"]
        assert shafile(d/"source_identity.txt")==r["source_identity_sha256"] and shafile(d/"config.cfg")==r["config_sha256"]
        cp=r["checkpoint_path"];assert cp is None or shafile(Path(cp))==r["checkpoint_sha256"]
        self.logpath=scratch/(tag+"__"+window+".tsv");self.errpath=scratch/(tag+"__"+window+".err")
        self.log=self.logpath.open("x");self.err=self.errpath.open("x")
        self.p=sp.Popen([str(exe),str(d/"config.cfg"),cp or "-",str(order)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=self.err,text=True,bufsize=1)
        self.rows=[];self.stages=[];self.trials=[];self.t0=time.monotonic();self.row=self.read("READY");self.rows.append(self.row.copy());self.start_rhs=self.row[16]
    def read(self,tag):
        line=self.p.stdout.readline()
        if not line:raise RuntimeError(f"{self.logpath.name} EOF: {self.p.poll()} {self.errpath.read_text()[-2000:]}")
        self.log.write(line);self.log.flush();a=line.rstrip("\n").split("\t");assert a[0]==tag,(a[0],tag)
        v=np.array(a[1:],float);assert np.isfinite(v).all();return v
    def send(self,line):
        self.log.write("# "+line+"\n");self.log.flush();self.p.stdin.write(line+"\n");self.p.stdin.flush()
    def trial(self,to):
        self.send("T "+format(to,".17g"));v=self.read("TRIAL");assert len(v)==16 and np.all(v>=0)
        self.trials.append(v);return v
    def reject(self):
        self.send("R");v=self.read("REJECT");np.testing.assert_array_equal(v,self.row)
    def accept(self,to):
        self.send("A");v=self.read("ACCEPT");assert v[0]==to
        self.row=v;self.rows.append(v);self.stages.extend([self.read("STAGE"),self.read("STAGE")])
    def fixed(self,to):
        self.send("S "+format(to,".17g"));v=self.read("ACCEPT");assert v[0]==to
        self.row=v;self.rows.append(v);self.stages.append(self.read("STAGE"))
    def finish(self):
        self.send("F");v=self.read("FINAL");np.testing.assert_array_equal(v,self.row)
        m=self.read("MOM").reshape(-1,4,9);e=self.read("ENERGY");n=self.read("STOCK").reshape(len(m),len(e));rhs=int(self.read("RHS")[0])
        self.p.stdin.close();assert self.p.wait(timeout=5)==0
        np.testing.assert_allclose(m,moments(e,n),rtol=3e-12,atol=1e-24)
        a=np.array(self.rows);s=np.array(self.stages).reshape(-1,len(STAGE));t=np.array(self.trials).reshape(-1,16)
        assert a.shape[1]==len(FIELDS) and np.all(np.diff(a[:,0])>0) and np.all(np.diff(a[:,1])>0)
        assert n.min()>=0 and np.min(a[:,3:6])>=0 and np.max(a[:,3])<=1 and np.max(a[:,4]+a[:,5])<=1
        B=owner_budget(a[:,3:6],a[:,7],a[:,22:46],FHE)
        assert max(B["max_species_abs"],B["max_charge_abs"])<2e-8
        assert B["max_photon_abs"]<1e-10 and B["max_absorption_abs"]<1e-10
        assert np.max(abs(a[:,9]))<1e-8*max(1.,np.max(a[:,22])) and np.max(abs(a[:,10]))<1e-8*max(1.,np.max(a[:,23]))
        assert np.max(abs(a[:,12])/np.maximum(a[:,11],1e-30))<=1e-12 and np.max(a[:,15])<=1.01e-11
        p=self.logpath.with_suffix(".npz");np.savez_compressed(p,rows=a,stages=s,trials=t,mom=m,energy=e,stock=n)
        out={"path":p.name,"sha256":shafile(p),"stdout_sha256":shafile(self.logpath),"a_range":a[[0,-1],0].tolist(),"accepted":len(a)-1,"rhs_all":rhs-int(self.start_rhs),"rhs_accepted_state":int(a[-1,16]-self.start_rhs),"max_nodes":int(a[:,17].max()),"terminal_dense_slots":int(n.size),"terminal_nonzero":int(np.count_nonzero(n)),"stage_count":len(s),"stage_max_abs_residual":float(np.max(abs(s[:,16:20]))) if len(s) else 0.,"stage_max_absorption_residual":float(np.max(abs(s[:,20]))) if len(s) else 0.,"stage_max_reevaluation_stock_gap":float(np.max(s[:,21])) if len(s) else 0.,"budget":B,"elapsed_s":time.monotonic()-self.t0}
        self.close();return out
    def close(self):
        if self.p.poll() is None:self.p.kill();self.p.wait(timeout=5)
        self.log.close();self.err.close()
def endpoint(epoch):
    r=json.loads((DOC/"R7_THEORY.json").read_text());a=r["history"]["ZERO_"+epoch]["a0"];return a,a*np.exp(2e-8)
def init_check(native,window):
    r=json.loads((DOC/"R7_THEORY.json").read_text())
    assert native.row[0]==r["history"][window]["a0"]
def smoke(epoch,l,b,scratch):
    w="ZERO_"+epoch;n=Native(w,2,"smoke",l,b,scratch)
    try:
        init_check(n,w);a,to=endpoint(epoch);to=a*np.exp(2e-10)
        first=n.trial(to);n.reject();second=n.trial(to);np.testing.assert_array_equal(first,second)
        n.accept(to);r=n.finish();r["trial_score"]=float(max(first[:13]));r["forced_transaction_test"]=True;return r
    finally:n.close()
def paired(epoch,tol,l,b,scratch):
    tag="paired_"+epoch+"_"+format(tol,".0e");natives=[];decisions=[]
    try:
        for c in CASES:
            w=c+"_"+epoch;n=Native(w,2,tag,l,b,scratch);natives.append(n);init_check(n,w)
        a,end=endpoint(epoch);h=np.log(end/a);start=a
        for k in range(512):
            if a==end:break
            to=min(end,a*np.exp(h))
            if not (to>a and (a*to)**.5>a and (a*to)**.5<to):
                return {"status":"BLOCKED_STAGNATION","a":a,"target":end,"decisions":decisions,"runs":{c:n.finish() for c,n in zip(CASES,natives)}}
            ts=[n.trial(to) for n in natives];e=max(float(max(t[:13])) for t in ts);accept=e<=tol
            decisions.append({"a0":a,"a1":to,"max_score":e,"accept":accept,"case_scores":[t[:13].tolist() for t in ts],"rhs":[int(t[13]) for t in ts]})
            if accept:
                for n in natives:n.accept(to)
                a=to
                if e<tol/4:h*=2
            else:
                for n in natives:n.reject()
                h*=.5
        status="ENDPOINT_REACHED" if a==end else "BLOCKED_TRIAL_CAP"
        runs={c:n.finish() for c,n in zip(CASES,natives)}
        result={"status":status,"tol":tol,"a0":start,"target":end,"decisions":decisions,"runs":runs}
        # Direct signed increments on identical accepted endpoints, not cumulative ledger differences.
        data=[np.load(scratch/runs[c]["path"],allow_pickle=False) for c in CASES]
        try:
            stages=[d["stages"] for d in data];rows=[d["rows"] for d in data]
            for x in rows[1:]:np.testing.assert_array_equal(rows[0][:,0],x[:,0])
            for x in stages[1:]:np.testing.assert_array_equal(stages[0][:,[0,1,2]],x[:,[0,1,2]])
            if len(stages[0]):
                z,p,m=[x[:,4:16] for x in stages]
                odd=(p-m)/2;even=(p+m)/2-z
                path=scratch/(tag+"_direct.npz");np.savez_compressed(path,odd=odd,even=even,scale=stages[0][:,[0,1,2]])
                result["direct"]={"path":path.name,"sha256":shafile(path),"fields":STAGE[4:16],"sum_odd":odd.sum(0).tolist(),"sum_even":even.sum(0).tolist(),"stage_count":len(odd)}
        finally:
            for d in data:d.close()
        return result
    finally:
        for n in natives:n.close()
def moving(epoch,count,l,b,scratch):
    w="ZERO_"+epoch;n=Native(w,0,"moving_"+str(count),l,b,scratch)
    try:
        init_check(n,w);a,end=endpoint(epoch);h=np.log(end/a)
        for j in range(1,count+1):n.fixed(end if j==count else a*np.exp(h*j/count))
        r=n.finish();r["count"]=count;return r
    finally:n.close()
def diff(a,b,scratch):
    with np.load(scratch/a["path"],allow_pickle=False) as x,np.load(scratch/b["path"],allow_pickle=False) as y:
        rx=x["rows"][-1];ry=y["rows"][-1];assert rx[0]==ry[0]
        d=scores(x["mom"],y["mom"],rx[[3,4,5,18]],ry[[3,4,5,18]])
        return {"score":float(max(d)),"groups":d.tolist(),"xHII_abs":float(abs(rx[3]-ry[3])),"rhs_ratio":a["rhs_all"]/max(b["rhs_all"],1)}
