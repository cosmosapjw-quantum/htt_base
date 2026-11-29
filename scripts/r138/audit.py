"""Scope-matched same-host audit, exact stored inputs and targeted reruns."""
import argparse,json,shutil
from pathlib import Path
import numpy as np
from common.multistep_spectral_owner import owner_budget
from common.threshold_spectral_remap import verner,refined_grid
from common.conservative_spectral_packets import compress
from scripts.r138.verify_sources import DOC,inspect
from scripts.r138.runner import J,reference,saved_builds,get,parallel,key,spec,FHE,FIELDS
from scripts.r138.study import analyze as study
from scripts.r138.refinement import analyze as refinement
from scripts.r134.owner_sources import shafile
from scripts.r138.plan import make
def main(scratch):
    assert inspect()==J("SOURCE_IDENTITY.json")
    l,ref=reference();b=saved_builds(scratch);design=make();assert design==J("DESIGN.json")
    for w,r in l["windows"].items():
        root=Path(r["source_root"]);assert shafile(root/"source_identity.txt")==r["source_identity_sha256"] and shafile(root/"config.cfg")==r["config_sha256"]
        assert shafile(scratch/(w+"_endpoints.txt"))==r["endpoint_sha256"]
        for i,v in r["checkpoints"].items():
            p=Path(v["path"]);assert shafile(p)==v["sha256"];s=p.read_text().splitlines()
            np.testing.assert_array_equal(np.array([float(x) for x in s[3].split()]),ref[w+"_cp"+i+"_ledger"])
            np.testing.assert_array_equal(np.array([float(x) for x in s[4].split()]),ref[w+"_cp"+i+"_photons"])
    for v in b.values():
        assert shafile(Path("scripts/r138/packet_impl.rs"))==v["probe_impl_sha256"] and shafile(Path("scripts/r138/packet_probe.rs"))==v["probe_example_sha256"] and shafile(Path("scripts/r137/restart_impl.rs"))==v["r137_impl_sha256"]
    c6,c7,c8,rec=[J(n+".json") for n in ("C6_BASELINE","C7_PACKET","C8_REFINEMENT","C9_ADAPTIVE_RECOVERY")]
    assert not rec["retry_failures"] and len(rec["runs"])==2
    runs={**c6["runs"],**c7["runs"],**c8["runs"],**rec["runs"]};data={}
    maxima={"species":0.,"charge":0.,"photon":0.,"absorption":0.,"N_residual":0.,"U_residual_eV":0.,"relative_J1":0.,"stock_parity":0.,"moments":[0.,0.,0.],"oracle_compression_rel":[0.,0.,0.]}
    for k,r in runs.items():
        a=get(scratch,r);data[k]=a;x=a["rows"];n=r["steps"];w=r["window"]
        assert shafile(scratch/(k+".tsv"))==r["stdout_sha256"] and x.shape==(n+1,len(FIELDS))
        L=x[:,22:46];budget=owner_budget(x[:,3:6],x[:,7],L,FHE);assert budget==r["budget"]
        for t in ("species","charge","photon","absorption"):maxima[t]=max(maxima[t],budget["max_"+t+"_abs"])
        for t in ("N_residual","U_residual_eV","relative_J1"):maxima[t]=max(maxima[t],r["max_"+t])
        maxima["stock_parity"]=max(maxima["stock_parity"],r["terminal_ray_stock_relative"])
        maxima["moments"]=np.maximum(maxima["moments"],r["packet_audit"][4:7]).tolist()
        if not r["adaptive"]:np.testing.assert_array_equal(x[:,:3],ref[w+"_history"][:n+1,:3])
        if r["native_saved_state_exact"]:np.testing.assert_array_equal(x[:,:9],ref[w+"_history"][:n+1])
        E=a["energy_"+str(n)];N=a["stock_"+str(n)].reshape(8,-1)
        np.testing.assert_allclose(N.sum(1),x[-1,46::2],rtol=1e-13,atol=1e-30);np.testing.assert_allclose(N@E,x[-1,47::2],rtol=1e-13,atol=1e-30)
        np.testing.assert_allclose(N.sum(0)@verner(E),x[-1,19:22],rtol=3e-13,atol=1e-300)
        if r.get("resume_caps"):
            v=r["resource_cap_override"];p=scratch/(k+"_config.cfg");assert shafile(p)==v["new_sha256"]
            original=Path(l["windows"][w]["source_root"])/"config.cfg";assert shafile(original)==v["original_sha256"]
            cfg=lambda p:dict(t.split("=",1) for t in p.read_text().splitlines() if t and not t.startswith("#"))
            o,z=cfg(original),cfg(p);assert set(o)==set(z) and {k for k in o if o[k]!=z[k]}=={"max_steps","max_attempts"}
        # Independent Python positive two-moment compression on actual terminal
        # photon states into coarser threshold cells, not an exact native map replay.
        edges=np.array([13.6,24.59,54.42,100.])
        for nn in N:
            f,g=compress(E,nn,edges,2)
            for j in range(3):
                m0=nn@E**j;m1=g@f**j
                err=abs(m1-m0)/max(m0,1e-300)
                maxima["oracle_compression_rel"][j]=max(maxima["oracle_compression_rel"][j],float(err))
    assert max(maxima["oracle_compression_rel"])<1e-12
    for name,receipt in (("C6_BASELINE",c6),("C7_PACKET",c7),("C8_REFINEMENT",c8),("C9_ADAPTIVE_RECOVERY",rec)):
        p=DOC/(name+".npz");assert shafile(p)==receipt["npz_sha256"]
        with np.load(p,allow_pickle=False) as a:
            for k in receipt["runs"]:np.testing.assert_array_equal(a[k+"_rows"],data[k]["rows"])
    ss,sa=study(scratch,c7["runs"]);assert ss["comparisons"]==c7["comparisons"]
    with np.load(DOC/"C7_PACKET.npz",allow_pickle=False) as a:
        assert set(a.files)==set(sa)
        for k,v in sa.items():np.testing.assert_array_equal(a[k],v)
    rr,ra=refinement(scratch,c8["runs"],c8["failures"])
    assert rr=={k:v for k,v in c8.items() if k!="npz_sha256"}
    with np.load(DOC/"C8_REFINEMENT.npz",allow_pickle=False) as a:
        assert set(a.files)==set(ra)
        for k,v in ra.items():np.testing.assert_array_equal(a[k],v)
    keys=[key(spec("ZERO_early","packet4_two",1024)),key(spec("ZERO_late","moving",32)),key(spec("ZERO_late","packet4_two",256,1,4)),key(spec("SHEAR_PLUS_late","packet4_two",256)),key({**spec("ZERO_late","guard4",128,adaptive=True),"resume_caps":True})]
    d=scratch/"audit";d.mkdir(exist_ok=False)
    for w in l["windows"]:shutil.copyfile(scratch/(w+"_endpoints.txt"),d/(w+"_endpoints.txt"))
    jobs=[]
    for k in keys:
        r=runs[k];w=r["window"];e=data[key(spec(w,"native",l["windows"][w]["steps"]))]["energy_0"]
        s={k:v for k,v in r.items() if k in ("window","variant","steps","split","source_split","adaptive","resume_caps")};jobs.append((d,l,ref,b,s,e))
    rerun=parallel(jobs,3)
    for k,r in rerun.items():
        a=get(d,r);o=data[k];assert set(a)==set(o)
        for n,v in a.items():np.testing.assert_array_equal(v,o[n])
    out={"unique_run_receipts_verified":len(runs),"native_baseline_steps":3840,"historical_checkpoint_matches":27,"source_and_comparisons_recalculated":True,"targeted_exact_replays":list(rerun),"targeted_replay_count":len(rerun),"adaptive_resource_recoveries":len(rec["runs"]),"maxima":maxima,"scope":"same-host verification all saved rows and terminal spectral stocks; independent Python coarse compression, five selected actual reruns, not full campaign or fresh reviewer"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("AUDIT",json.dumps(out),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
