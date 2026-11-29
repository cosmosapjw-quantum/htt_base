"""Run exact-source historical restarts, preserving every selected numerical row."""
import argparse,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from common.multistep_spectral_owner import initial_representations,owner_budget
from scripts.r134.owner_sources import shafile
from scripts.r137.verify_sources import DOC
from scripts.r137.build import build
from scripts.r137.plan import make

FHE=.2454/(4*(1-.2454))
FIELDS=["a","time_s","H_per_s","xHII","xHeII","xHeIII","temperature_K","N","U_eV","N_residual","U_residual_eV","U_moment","J1","J2","min_stock","max_newton","rhs_count","nodes","w_eV","sigma_HI","sigma_HeI","sigma_HeII"]+["source_N","source_U","absorbed_N","escape_U","boundary_N","boundary_U","thermal_work","photon_work","CMB_input","DR","CE_cap","excluded_DR","RR0","RR1","RR2","CI0","CI1","CI2","P0","P1","P2","CI_floor0","CI_floor1","CI_floor2"]+[f"ray{k}_{n}" for k in range(8) for n in ("N","U")]
def J(n):return json.loads((DOC/n).read_text())
def reference():
    l=J("OWNER_LOCK.json");p=DOC/"C2_REFERENCE.npz";assert shafile(p)==l["reference_sha256"]
    with np.load(p,allow_pickle=False) as z:return l,{k:z[k] for k in z.files}
def build_all(scratch,lock):
    rec={}
    for v in lock["windows"].values():
        ident=v["source_identity_sha256"];root=Path(v["checkpoint_path"]).parent.parent
        if ident in rec:continue
        exe,b=build(scratch,root,ident);rec[ident]={**b,"path":str(exe)}
    return rec
def saved_builds(scratch):
    x=J("C6_BASELINE.json")["builds"]
    for ident,v in x.items():
        e=Path(v["path"]);assert e.is_relative_to(scratch) and shafile(e)==v["binary_sha256"]
    return x
def native_input(scratch,tag,variant,ref,energy):
    cp=ref[tag+"_cp0_photons"].reshape(8,-1)
    if variant in ("native","moving"):return "-",None,None
    g,n=initial_representations(energy,cp)[variant]
    p=scratch/(tag+"_"+variant+"_initial.txt")
    s=str(len(g))+" "+" ".join(format(x,".17e") for x in np.r_[g,n.ravel()])+"\n"
    if p.exists():assert p.read_text()==s
    else:p.write_text(s)
    return str(p),g,n
def job(scratch,lock,ref,builds,tag,variant,split,steps,save=False,energy=None):
    v=lock["windows"][tag];cp=Path(v["checkpoint_path"]);root=cp.parent.parent;ident=v["source_identity_sha256"]
    assert shafile(cp)==v["checkpoint_sha256"] and shafile(root/"source_identity.txt")==ident and shafile(root/"config.cfg")==v["config_sha256"]
    ep=scratch/(tag+"_endpoints.txt")
    assert shafile(ep)==v["endpoint_sha256"];exe=Path(builds[ident]["path"]);assert shafile(exe)==builds[ident]["binary_sha256"]
    q,g,n=native_input(scratch,tag,variant,ref,energy)
    name=f"{tag}__{variant}__s{split}__n{steps}"
    log=scratch/(name+".tsv")
    cmd=[str(exe),str(root/"config.cfg"),str(cp),str(ep),q,str(split),variant,str(steps),"stocks" if save else "none"]
    t=time.monotonic()
    # Capture stdout/stderr separately, preserve failures, no acceptance on partial output.
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
    log.write_text(r.stdout);(scratch/(name+".err")).write_text(r.stderr)
    if r.returncode:raise RuntimeError(f"{name} exit {r.returncode}: {r.stderr[-3000:]}")
    row=[];stocks={};grid=None;init=0.
    for line in r.stdout.splitlines():
        v=line.split("\t");k=v[0];i=int(v[1]);x=np.array(v[2:],float)
        if k=="row":assert i==len(row);row.append(x)
        elif k=="stock":stocks[i]=x
        elif k=="energy":assert i==0;grid=x
        elif k=="init_nu":init=float(x[0])
        else:raise ValueError(k)
    a=np.stack(row);assert a.shape==(steps+1,len(FIELDS)) and np.isfinite(a).all()
    np.testing.assert_array_equal(a[:,0],ref[tag+"_history"][:steps+1,0])
    assert grid is not None and len(grid)==int(a[0,17]) and a[:,14].min()>=0
    if g is not None:np.testing.assert_array_equal(grid,g)
    baseline=ref[tag+"_history"][:steps+1];np.testing.assert_array_equal(a[:,:3],baseline[:,:3])
    l=a[:,22:46];B=owner_budget(a[:,3:6],a[:,7],l,FHE)
    assert max(B["max_species_abs"],B["max_charge_abs"])<2e-8
    assert B["max_photon_abs"]<1e-10 and B["max_absorption_abs"]<1e-10
    assert np.max(abs(a[:,9]))<1e-8*max(1.,np.max(l[:,0]))
    assert np.max(abs(a[:,10]))<1e-8*max(1.,np.max(l[:,1]))
    assert np.max(abs(a[:,12])/np.maximum(a[:,11],1e-30))<=1e-12
    assert np.max(abs(a[:,15]))<=1.01e-11
    assert np.min(a[:,3:6])>=0 and np.max(a[:,3])<=1 and np.max(a[:,4]+a[:,5])<=1
    np.testing.assert_allclose(a[:,46::2].sum(1),a[:,7],rtol=2e-13,atol=1e-14)
    np.testing.assert_allclose(a[:,47::2].sum(1),a[:,8],rtol=2e-13,atol=1e-14)
    if variant=="native" and split==1:
        np.testing.assert_array_equal(a[:,:9],baseline)
        np.testing.assert_array_equal(l[1:17,18:21],ref[tag+"_R135_photo16"][:min(steps,16)])
        for j,s in stocks.items():
            if j%60==0:
                np.testing.assert_array_equal(s,ref[tag+"_cp"+str(j)+"_photons"])
                np.testing.assert_array_equal(l[j],ref[tag+"_cp"+str(j)+"_ledger"])
    if save:assert 0 in stocks and steps in stocks
    p=scratch/(name+".npz");payload={"rows":a,"energy":grid,**{"stock_"+str(k):s for k,s in stocks.items()}}
    np.savez_compressed(p,**payload)
    out={"window":tag,"variant":variant,"split":split,"steps":steps,"nodes_initial":len(grid),"nodes_max_accepted":int(a[:,17].max()),"npz_sha256":shafile(p),"npz_path":p.name,"stdout_sha256":shafile(log),"source_identity_sha256":ident,"initial_NU_max_abs":init,"chemistry_stages":steps*2*split,"rhs_evaluations":int(a[-1,16]-a[0,16]),"budget":B,
        "max_N_residual":float(np.max(abs(a[:,9]))),"max_U_residual_eV":float(np.max(abs(a[:,10]))),"max_relative_J1":float(np.max(abs(a[:,12])/np.maximum(a[:,11],1e-30))),
        "native_saved_state_exact":variant=="native" and split==1,"checkpoint_parity_count":sum(j%60==0 for j in stocks) if variant=="native" and split==1 else 0,
        "elapsed_s":time.monotonic()-t,"scope":"original implicit chemistry, prescribed geometry, fixed accepted endpoints"}
    print("RUN",name,"nodes",out["nodes_max_accepted"],"species",B["max_species_abs"],"rhs",out["rhs_evaluations"],"s",round(out["elapsed_s"],3),flush=True)
    return name,out
def get(scratch,r):
    p=scratch/r["npz_path"];assert shafile(p)==r["npz_sha256"]
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def parallel(jobs,workers):
    with ThreadPoolExecutor(max_workers=workers) as pool:return dict(pool.map(lambda args:job(*args),jobs))
def baseline(scratch,workers):
    l,ref=reference();b=build_all(scratch,l)
    args=[(scratch,l,ref,b,tag,"native",1,256,True,None) for tag in make()["windows"]]
    runs=parallel(args,workers)
    # Confirm actual non-native wrapper and source replay before larger sweep.
    tag="ZERO_z6.0";energy=get(scratch,runs[f"{tag}__native__s1__n256"])["energy"]
    name,v=job(scratch,l,ref,b,tag,"guard4",1,16,True,energy);runs[name]=v
    arrays={}
    for k,r in runs.items():
        a=get(scratch,r);arrays[k+"_rows"]=a["rows"];arrays[k+"_energy"]=a["energy"]
    p=DOC/"C6_BASELINE.npz";np.savez_compressed(p,**arrays)
    out={"builds":b,"runs":runs,"columns":FIELDS,"npz_sha256":shafile(p),"counts":{"historical_baselines":5,"saved_native_steps":1280,"historical_checkpoint_stock_ledger_matches":sum(v["checkpoint_parity_count"] for v in runs.values()),"guard_smoke":1},"scope":"actual historical baseline and one guard restart"}
    (DOC/"C6_BASELINE.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);p.add_argument("--workers",type=int,default=3);a=p.parse_args();baseline(a.scratch,a.workers)
