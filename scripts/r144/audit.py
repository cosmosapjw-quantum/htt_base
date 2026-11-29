"""R144 independent receipt/ledger audit and narrowly scoped moving-atom repair."""
import json,hashlib,subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r144.native import load,read,arrays,endpoint,fixed,CASES
from scripts.r144.campaign import key,execute
from scripts.r144.build import DOC,build
from scripts.r144.repair import apply_repair
from scripts.r142.oracle import validate
from scripts.r140.campaign import constants,get_output,scalar
from scripts.r140.oracle import sub,norm
from scripts.r139.oracle import moments
from scripts.r137.run_restart import FHE
from scripts.r134.owner_sources import shafile
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def repair():
    l,b,s=load();dest=s/"repair";dest.mkdir();p=Path("scripts/r144/energy.rs")
    old=p.read_text();oldhash=shafile(p);assert old==sp.check_output(["git","show","675a3d7b092acadbea6c72bb1e32b6c46e5a850a:scripts/r144/energy.rs"],text=True)
    diag=json.loads((s/"diag"/"diagnosis.json").read_text())
    assert "R144_DIAG" in diag["stderr"] and "b=[0.0, 0.0]" in diag["stderr"]
    assert 0<6.49408731139123245e-315<np.finfo(float).tiny
    assert 6.49388437392720316e-315/6.49408731139123245e-315 < .9999687504882762-3e-13
    p.write_text(apply_repair(old));newhash=shafile(p);assert oldhash!=newhash
    bk={}
    for r in l["windows"].values():
        ident=r["source_identity_sha256"]
        if ident not in bk:bk[ident]=build(dest,r);print("REPAIR_BUILD",ident,bk[ident]["binary_sha256"],flush=True)
    spec=[]
    for ep in ("early","late"):
        spec.extend([(key(ep,"energy",32,"g4",0),"ZERO_"+ep,"energy","g4",32,0),
                     (key(ep,"energy",128),"ZERO_"+ep,"energy","g4",128,2)])
    rr=execute(spec,l,bk,dest,"repair")
    oldruns=read("C7_FIXED.json")["runs"];parity={}
    for ep in ("early","late"):
        k=key(ep,"energy",128)
        if "path" not in rr[k]:continue
        x=arrays(s,oldruns[k]);y=arrays(dest,rr[k])
        parity[ep]={f:bool(np.array_equal(x[f],y[f])) for f in x}
        # Preserve exact previous physical path when it did not encounter subnormal pure cohort.
        assert all(parity[ep][f] for f in ("rows","stages","mom","source","kt","cross","event")),parity[ep]
    out={"original_energy_rs_sha256":oldhash,"repaired_energy_rs_sha256":newhash,"diagnosis":diag,"builds":bk,"runs":rr,"packet128_parity":parity,"scope":"analytic ratio only for birth-free subnormal endpoint; no enlarged envelope tolerance; failed original moving retained"}
    write("C9_REPAIR.json",out);return out
def main():
    l,b,s=load();c=read("C7_FIXED.json");f=read("C8_ANALYSIS.json");sm=read("C6_SMOKE.json")
    assert c["planned"]==42 and c["completed"]==41 and len(f["signed_runs"])==8 and len(sm["runs"])==5
    assert "R144_SURVIVOR_ENVELOPE" in c["runs"]["early_energy_g4_n32_o0"]["error"]
    assert shafile(DOC/"C7_FIXED.npz")==c["compact_sha256"] and shafile(DOC/"C8_SIGNED.npz")==f["compact_sha256"]
    ex=repair();ext=s/"repair"
    rp=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129"/"C2_REFERENCE.npz";assert shafile(rp)==l["reference_sha256"]
    ref=np.load(rp,allow_pickle=False);prev=DOC.parent/"R142_POSITIVE_GAUSS_SOURCE_20261129";parent=np.loadtxt(prev/"SOURCE_q1.tsv")
    assert shafile(prev/"SOURCE_q1.tsv")==l["parent_source_sha256"]
    items=[(s,k,r) for k,r in {**c["runs"],**sm["runs"],**f["signed_runs"]}.items() if "path" in r]+[(ext,k,r) for k,r in ex["runs"].items() if "path" in r]
    assert len(items)==41+5+8+sum("path" in r for r in ex["runs"].values())
    for tag,r in f["adaptive"].items():
        if "runs" in r:items.extend([(s,tag+"_"+k,v) for k,v in r["runs"].items()])
    maxima={k:0. for k in ["moment_abs","implicit_residual_abs","species_abs","charge_abs","photon_abs","absorption_abs","stage_absorption_abs","reevaluation_gap","cross_boundary_abs","parent_N_rel","parent_U_rel","source_rate_shape_rel","source_mean_energy_rel","event_number_abs","event_energy_abs","event_number_macro_abs","event_energy_macro_abs","atom_energy_identity_abs"]}
    stages=rhs=completed=corrected=guarded=0;rate_by_window={};events={}
    chi=np.array([13.598434599702,24.587389011,54.41776])
    for path,tag,r in items:
        a=arrays(path,r);w=r["window"];row=a["rows"];st=a["stages"];cross=a["cross"];ev=a["event"]
        assert shafile((path/r["path"]).with_suffix(".tsv"))==r["stdout_sha256"]
        np.testing.assert_array_equal(row[0,:9],ref[w+"_history"][0])
        assert len(st)==r["steps"] and len(cross)==len(row)==len(ev) and r["accepted"]==len(row)-1
        assert np.all(np.diff(row[:,0])>0) and np.all(np.diff(cross,axis=0)>=0) and np.all(cross[:,:3]==np.floor(cross[:,:3])) and np.all(cross[0]==0)
        np.testing.assert_array_equal(cross[-1],r["crossings"]);np.testing.assert_array_equal(ev[-1],r["events"]);assert np.all(ev[0]==0)
        assert np.all(np.diff(ev[:,[0,1,2,3,6,7]],axis=0)>=0)
        assert row[0,0]==r["a_range"][0] and row[-1,0]==r["a_range"][1]
        if row[-1,0]==endpoint(w.split("_")[-1])[1]:completed+=1
        if tag in c["runs"] or path==ext:assert (row[0,0],row[-1,0])==endpoint(w.split("_")[-1])
        stride=2 if len(st)==2*(len(row)-1) else 1
        np.testing.assert_array_equal(st[::stride,0],row[:-1,0]);np.testing.assert_array_equal(st[stride-1::stride,2],row[1:,0])
        if stride==2:np.testing.assert_array_equal(st[::2,2],st[1::2,0])
        mo=moments(a["energy"],a["stock"]);np.testing.assert_allclose(a["mom"],mo,rtol=3e-12,atol=1e-24)
        maxima["moment_abs"]=max(maxima["moment_abs"],float(np.max(abs(a["mom"]-mo))))
        assert np.min(a["stock"])>=0
        v=validate(parent,a["source"])
        for k in ("parent_N_rel","parent_U_rel"):maxima[k]=max(maxima[k],v[k])
        np.testing.assert_array_equal(a["source"],np.loadtxt(prev/("SOURCE_"+r["rule"]+".tsv")))
        for k in ("species_abs","charge_abs","photon_abs","absorption_abs"):maxima[k]=max(maxima[k],r["budget"]["max_"+k])
        maxima["implicit_residual_abs"]=max(maxima["implicit_residual_abs"],float(np.max(abs(st[:,16:20]))))
        maxima["stage_absorption_abs"]=max(maxima["stage_absorption_abs"],float(np.max(abs(st[:,20]))))
        maxima["reevaluation_gap"]=max(maxima["reevaluation_gap"],float(np.max(abs(st[:,21]))))
        ix=[22,23,40,41,42,34,35,36,37,38,39,31]
        ds=st[:,4:16].sum(0);de=row[-1,ix]-row[0,ix]
        sc=np.maximum(np.maximum(abs(row[0,ix]),abs(row[-1,ix])),np.maximum(abs(ds),1e-300))
        assert np.all(abs(ds-de)<=1000*np.finfo(float).eps*len(st)*sc),(tag,w,ds-de)
        boundary=row[-1,26]-row[0,26];gap=abs(boundary-cross[-1,3])
        assert gap<=1000*np.finfo(float).eps*len(st)*max(abs(row[-1,26]),abs(row[0,26]),abs(cross[-1,3]),1e-300),(tag,w,gap)
        maxima["cross_boundary_abs"]=max(maxima["cross_boundary_abs"],float(gap))
        def sfr(a):
            zp=1/a;return .015*zp**2.7/(1+(zp/2.9)**5.6)
        a0,am,a1=st[:,0],st[:,1],st[:,2];shape=(sfr(np.sqrt(a0*am))+sfr(np.sqrt(am*a1)))/2 if r["mode"] in ("slab","both","energy") else sfr(am)
        rate=st[:,4]/(st[:,3]*shape*a["source"][:,3].sum())
        mean=(a["source"][:,2]*a["source"][:,3]).sum()/a["source"][:,3].sum()
        k0=rate_by_window.setdefault(w,float(rate[0]));err=float(np.max(abs(rate/k0-1)));er2=float(np.max(abs(st[:,5]/st[:,4]/mean-1)))
        assert err<1e-12 and er2<1e-12,(tag,err,er2)
        maxima["source_rate_shape_rel"]=max(maxima["source_rate_shape_rel"],err);maxima["source_mean_energy_rel"]=max(maxima["source_mean_energy_rel"],er2)
        if r["mode"]=="energy":
            assert ev[-1,0]>0 and ev[-1,7]>=0
            assert np.all(ev[:,:2]==np.floor(ev[:,:2]))
            # Independently use native event increments and photon inventory/ledger differences.
            P=st[:,6:9].reshape(-1,stride,3).sum(1);DN=P.sum(1)
            observedN=np.diff(ev[:,2]+ev[:,3])
            U=row[:,8];DU=-np.diff(U)+np.diff(row[:,23])-np.diff(row[:,27])-np.diff(row[:,29])
            observedU=np.diff(ev[:,7])
            en=abs(ev[-1,2]+ev[-1,3]-P.sum());eu=abs(ev[-1,7]-DU.sum())
            nmacro=float(max(abs(observedN-DN)));umacro=float(max(abs(observedU-DU)))
            # Cumulative subtraction of large restart ledgers is independently bounded by
            # represented source/work magnitudes and the number of increments.
            ns=max(1e-300,float(np.max(abs(ev[:,2:4]))),float(P.sum()))
            us=max(1e-300,float(np.max(abs(row[:,[8,23,27,29]]))),float(ev[-1,7]))
            assert en<=1000*np.finfo(float).eps*len(st)*ns+1e-20,(tag,en,ns)
            assert eu<=1000*np.finfo(float).eps*len(st)*us+1e-18,(tag,eu,us)
            assert nmacro<=1000*np.finfo(float).eps*len(st)*ns+1e-20,(tag,nmacro)
            assert umacro<=1000*np.finfo(float).eps*len(st)*us+1e-18,(tag,umacro)
            Q=float(ev[-1,7]-P.sum(0)@chi);assert Q>=0
            for k,x in [("event_number_abs",en),("event_energy_abs",eu),("event_number_macro_abs",nmacro),("event_energy_macro_abs",umacro),("atom_energy_identity_abs",float(ev[-1,6]))]:maxima[k]=max(maxima[k],float(x))
            corrected+=int(ev[-1,0]);guarded+=int(ev[-1,1]);events[str(path.name)+"/"+tag]={"D_N":float(P.sum()),"D_U":float(ev[-1,7]),"Q_eV_per_H":Q,"guarded_absorbed_fraction":float(ev[-1,3]/(ev[-1,2]+ev[-1,3])),"heat_correction":float(ev[-1,4]),"additional_work":float(ev[-1,5])}
        else:assert np.all(ev==0)
        stages+=len(st);rhs+=r["rhs_all"]
    ref.close()
    nh,cs=constants();fine={}
    for ep,e in f["epochs"].items():
        assert e["status"]=="COMPLETE"
        raw={k:arrays(s,r) for k,r in c["runs"].items() if k.startswith(ep+"_") and "path" in r}
        sc=np.asarray(e["scale"])
        def vec(k):
            z=raw[k];return np.r_[z["mom"].ravel(),z["rows"][-1,[3,4,5,18]]]
        def n(v):
            m=v[:-4].reshape(8,4,9);return float(max(np.r_[abs(m).sum((0,1)),abs(v[-4:])]/sc))
        for k,v in e["candidates"].items():
            np.testing.assert_allclose(n(vec(k)-vec(e["reference"])),v["norm_vs_slab2048"],rtol=2e-12,atol=1e-15)
            rows=raw[k]["rows"];xe=rows[:,3]+FHE*(rows[:,4]+2*rows[:,5]);g=cs*nh*1e6*xe/(rows[:,0]**3*rows[:,2])
            tau=np.sum((g[:-1]+g[1:])*np.diff(np.log(rows[:,0]))/2)
            np.testing.assert_allclose(tau,v["goal"][2],rtol=3e-14,atol=1e-24)
        # Compare repaired moving32 to original packet32 with common endpoint scale.
        k=key(ep,"energy",32,"g4",0);refk=key(ep,"energy",32)
        fine[ep]={"repair_moving_status":"ENDPOINT_REACHED" if "path" in ex["runs"][k] else "BLOCKED_EXECUTION"}
        if "path" in ex["runs"][k]:
            x=arrays(ext,ex["runs"][k]);y=raw[refk]
            fine[ep]["repair_moving_vs_packet32_norm"]=norm(sub(get_output(x),get_output(y)),sc)
            fine[ep]["repair_moving_vs_packet32_goals"]=(scalar(x,nh,cs)-scalar(y,nh,cs)).tolist()
        for tag,r in f["adaptive"].items():
            if not tag.startswith(ep) or "runs" not in r:continue
            dec=r["decisions"];acc=[x for x in dec if x["accept"]]
            assert len(acc)==r["accepted"] and all(x["chosen"]<=x["local_budget"] for x in acc)
            assert abs(sum(x["chosen"] for x in acc)-r["sum_chosen_indicators"])<1e-12
            assert abs(sum(x["score"] for x in acc)-r["sum_full_indicators"])<1e-12
            assert r["sum_chosen_indicators"]<=r["sum_accepted_budget"]<=r["budget"]*(1+1e-9)
            zs=[arrays(s,r["runs"][k]) for k in CASES]
            for i,x in enumerate(zs):
                assert sum(z["rhs"][i] for z in dec)==r["runs"][CASES[i]]["rhs_all"]
                np.testing.assert_array_equal(x["rows"][:,0],zs[0]["rows"][:,0]);np.testing.assert_array_equal(x["stages"][:,:3],zs[0]["stages"][:,:3])
                np.testing.assert_array_equal(x["rows"][1:,0],np.array([z["a1"] for z in acc]))
            if r["status"]=="ENDPOINT_REACHED":
                v=norm(sub(get_output(zs[0]),get_output(raw[e["alternate_reference"]])),sc)
                np.testing.assert_allclose(v,r["endpoint_vs_energy2048"],rtol=2e-12,atol=1e-15)
            fine[ep][tag]={"status":r["status"],"accepted":r["accepted"],"rhs":r["runs"]["ZERO"]["rhs_all"],"chosen":r["sum_chosen_indicators"],"full":r["sum_full_indicators"]}
        print("FINE",ep,json.dumps(fine[ep]),flush=True)
    out={"receipts":len(items),"endpoint_reached_receipts":completed,"fixed_planned":42,"fixed_success":41,"original_moving_failure":"R144_SURVIVOR_ENVELOPE: subnormal pure-pre ratio","smokes":5,"signed_fixed_runs":8,"adaptive_runs":sum(len(r.get("runs",{})) for r in f["adaptive"].values()),"repair_success":sum("path" in r for r in ex["runs"].values()),"stages":stages,"rhs":rhs,"corrected_atom_visits":corrected,"guarded_atom_visits":guarded,"maxima":maxima,"event_balance":events,"fine_comparisons":fine,"scope":"independent raw array, photon energy/event ledger and source-shape audit; finite guarded model, no global certificate; original failure retained"}
    write("C9_AUDIT.json",out);print("AUDIT",len(items),completed,stages,rhs,corrected,guarded,maxima,flush=True)
if __name__=="__main__":main()
