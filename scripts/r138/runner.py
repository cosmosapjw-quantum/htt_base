"""Native fixed-clock and adaptive packet/source experiments."""
import argparse,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from common.multistep_spectral_owner import owner_budget
from common.threshold_spectral_remap import refined_grid,verner
from common.conservative_spectral_packets import source_split
from scripts.r134.owner_sources import shafile
from scripts.r137.run_restart import FHE,FIELDS
from scripts.r138.verify_sources import DOC
from scripts.r138.build import build
from scripts.r138.plan import make
def J(n):return json.loads((DOC/n).read_text())
def reference():
    l=J("OWNER_LOCK.json");p=DOC/"C2_REFERENCE.npz";assert shafile(p)==l["reference_sha256"]
    with np.load(p,allow_pickle=False) as a:return l,{k:a[k] for k in a.files}
def build_all(scratch,l):
    b={}
    for v in l["windows"].values():
        ident=v["source_identity_sha256"]
        if ident not in b:
            exe,r=build(scratch,Path(v["source_root"]),ident);b[ident]={**r,"path":str(exe),"r137_impl_sha256":shafile(Path("scripts/r137/restart_impl.rs"))}
    return b
def saved_builds(scratch):
    b=J("C6_BASELINE.json")["builds"]
    for r in b.values():
        e=Path(r["path"]);assert e.is_relative_to(scratch) and shafile(e)==r["binary_sha256"]
    return b
def key(s):return f'{s["window"]}__{s["variant"]}__s{s["split"]}__q{s["source_split"]}__n{s["steps"]}'+("__adaptive" if s["adaptive"] else "")+("__resume_caps" if s.get("resume_caps",False) else "")
def spec(w,v,n,s=1,q=1,adaptive=False):return {"window":w,"variant":v,"steps":n,"split":s,"source_split":q,"adaptive":adaptive}
def job(scratch,l,ref,b,s,energy=None):
    w,v,steps,split,q,ad=(s[k] for k in ("window","variant","steps","split","source_split","adaptive"))
    r=l["windows"][w];root=Path(r["source_root"]);ident=r["source_identity_sha256"];cp=r["checkpoint_path"]
    assert shafile(root/"source_identity.txt")==ident and shafile(root/"config.cfg")==r["config_sha256"]
    if cp:assert shafile(Path(cp))==r["checkpoint_sha256"]
    ep=scratch/(w+"_endpoints.txt");assert shafile(ep)==r["endpoint_sha256"]
    exe=Path(b[ident]["path"]);assert shafile(exe)==b[ident]["binary_sha256"]
    n=key(s);gridfile="-"
    if v not in ("native","moving"):
        k=4 if "4" in v else 8
        g=refined_grid(energy,k,v.startswith("guard"))
        path=scratch/(n+"_grid.txt");data=" ".join(format(x,".17e") for x in g)+"\n"
        if path.exists():assert path.read_text()==data
        else:path.write_text(data)
        gridfile=str(path)
    cfg=root/"config.cfg";cap_override=None
    if s.get("resume_caps",False):
        assert ad and cp
        counts=[int(x) for x in Path(cp).read_text().splitlines()[2].split()]
        original=cfg.read_text();params=dict(x.split("=",1) for x in original.splitlines() if x and not x.startswith("#"))
        caps={"max_steps":max(int(params["max_steps"]),counts[0]+steps+1),
              "max_attempts":max(int(params["max_attempts"]),counts[1]+3*(steps*20+100))}
        assert counts[4]+1000000<int(params["max_rhs"])
        new="".join((k+"="+str(caps[k]) if k in caps else line)+"\n" for line in original.splitlines() for k in [line.split("=",1)[0]])
        cfg=scratch/(n+"_config.cfg")
        if cfg.exists():assert cfg.read_text()==new
        else:cfg.write_text(new)
        qparams=dict(x.split("=",1) for x in new.splitlines() if x and not x.startswith("#"))
        assert {k for k in params if params[k]!=qparams[k]}=={k for k in caps if str(caps[k])!=params[k]}
        cap_override={"original_sha256":r["config_sha256"],"new_sha256":shafile(cfg),"changes":{k:[int(params[k]),x] for k,x in caps.items()},"initial_counters":counts}
    cmd=[str(exe),str(cfg),cp or "-",str(ep),v,str(split),str(q),str(steps),"adaptive" if ad else "fixed",gridfile]
    start=time.monotonic()
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
    log=scratch/(n+".tsv");log.write_text(result.stdout);(scratch/(n+".err")).write_text(result.stderr)
    if result.returncode:raise RuntimeError(n+" "+str(result.returncode)+" "+result.stderr[-3000:])
    rows=[];extra={}
    for line in result.stdout.splitlines():
        parts=line.split("\t");tag=parts[0];i=int(parts[1]);a=np.array(parts[2:],float)
        if tag=="row":assert i==len(rows);rows.append(a)
        else:
            k=tag+"_"+str(i);assert k not in extra;extra[k]=a
    a=np.stack(rows);assert a.shape==(steps+1,len(FIELDS)) and np.isfinite(a).all()
    assert np.all(np.diff(a[:,0])>0) and np.all(np.diff(a[:,1])>0)
    r0=ref[w+"_history"];np.testing.assert_array_equal(a[0,:7],r0[0,:7])
    if not ad:np.testing.assert_array_equal(a[:,:3],r0[:steps+1,:3])
    # native row0 and exact baseline parity
    native=v=="native" and split==q==1 and not ad
    if native:
        np.testing.assert_array_equal(a[:,:9],r0[:steps+1])
        for j,rec in r["checkpoints"].items():
            if int(j)<=steps:
                np.testing.assert_array_equal(extra["stock_"+j],ref[w+"_cp"+j+"_photons"])
                np.testing.assert_array_equal(a[int(j),22:46],ref[w+"_cp"+j+"_ledger"])
    if ad and v=="native":
        # Exact historical schedule may start with the same accepted adaptive state.
        np.testing.assert_array_equal(a[:,:9],r0[:steps+1])
    L=a[:,22:46];bud=owner_budget(a[:,3:6],a[:,7],L,FHE)
    assert max(bud["max_species_abs"],bud["max_charge_abs"])<2e-8
    assert bud["max_photon_abs"]<1e-10 and bud["max_absorption_abs"]<1e-10
    assert np.max(abs(a[:,9]))<1e-8*max(1.,np.max(L[:,0])) and np.max(abs(a[:,10]))<1e-8*max(1.,np.max(L[:,1]))
    assert np.max(abs(a[:,12])/np.maximum(a[:,11],1e-30))<=1e-12
    assert np.min(a[:,14])>=0 and np.max(a[:,15])<=1.01e-11 and np.min(a[:,3:6])>=0 and np.max(a[:,3])<=1 and np.max(a[:,4]+a[:,5])<=1
    E=extra["energy_"+str(steps)];N=extra["stock_"+str(steps)].reshape(8,-1)
    assert N.shape[1]==len(E)==int(a[-1,17]) and np.min(N)>=0
    np.testing.assert_allclose(N.sum(1),a[-1,46::2],rtol=1e-13,atol=1e-30)
    np.testing.assert_allclose(N@E,a[-1,47::2],rtol=1e-13,atol=1e-30)
    # independent terminal cross-section and ray reflection check
    sig=N.sum(0)@verner(E)
    np.testing.assert_allclose(sig,a[-1,19:22],rtol=3e-13,atol=1e-300)
    parity=float(np.max(abs(N-N[::-1]))/max(np.max(N),1e-300))
    au=extra["audit_"+str(steps)];assert len(au)==9 and np.max(au[4:7])<=1e-12
    if v.startswith("packet"):assert au[0]==4*steps*split
    elif not ad:assert au[0]==0
    assert extra["source_0"].shape==(48*q*4,)
    path=scratch/(n+".npz");np.savez_compressed(path,rows=a,**extra)
    out={**s,"npz_path":path.name,"npz_sha256":shafile(path),"stdout_sha256":shafile(log),"source_identity_sha256":ident,"native_saved_state_exact":native or (ad and v=="native"),"budget":bud,
         "max_N_residual":float(np.max(abs(a[:,9]))),"max_U_residual_eV":float(np.max(abs(a[:,10]))),"max_relative_J1":float(np.max(abs(a[:,12])/np.maximum(a[:,11],1e-30))),"terminal_ray_stock_relative":parity,
         "max_accepted_nodes":int(a[:,17].max()),"packet_audit":au.tolist(),"rhs_evaluations":int(a[-1,16]-a[0,16]),"elapsed_s":time.monotonic()-start,"z_range":(1/a[[0,-1],0]-1).tolist(),
         "chemistry_stages":steps*2*split if not ad else None}
    if cap_override is not None:out["resource_cap_override"]=cap_override
    print("RUN",n,"z",out["z_range"][-1],"nodes",out["max_accepted_nodes"],"audit",au[:7].tolist(),"s",round(out["elapsed_s"],2),flush=True)
    return n,out
def get(scratch,r):
    p=scratch/r["npz_path"];assert shafile(p)==r["npz_sha256"]
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def parallel(jobs,workers):
    with ThreadPoolExecutor(max_workers=workers) as pool:return dict(pool.map(lambda a:job(*a),jobs))
def baseline(scratch,workers):
    l,ref=reference();b=build_all(scratch,l)
    runs=parallel([(scratch,l,ref,b,spec(w,"native",r["steps"]),None) for w,r in l["windows"].items()],workers)
    # Early/late native baseline and one real packet smoke (late, 16 steps).
    w="ZERO_late";e=get(scratch,runs[key(spec(w,"native",256))])["energy_0"]
    k,r=job(scratch,l,ref,b,spec(w,"packet4_two",16),e);runs[k]=r
    p=DOC/"C6_BASELINE.npz";np.savez_compressed(p,**{k+"_rows":get(scratch,v)["rows"] for k,v in runs.items()})
    out={"builds":b,"runs":runs,"columns":FIELDS,"npz_sha256":shafile(p),"counts":{"historical_baselines":6,"native_steps":3840,"historical_checkpoint_matches":sum(len(x["checkpoints"]) for x in l["windows"].values()),"packet_smoke":1},"scope":"actual original z20 IC and late checkpoint baseline, real native packet smoke"}
    (DOC/"C6_BASELINE.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);p.add_argument("--workers",type=int,default=3);a=p.parse_args();baseline(a.scratch,a.workers)
