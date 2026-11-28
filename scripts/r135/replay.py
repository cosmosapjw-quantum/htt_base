"""Rebuild historical source corpus in scratch and replay actual checkpoint windows."""
import argparse,subprocess,json,io,tarfile,time
from pathlib import Path
import numpy as np
from common.stage_clock_decomposition import stage_gap
from scripts.r134.owner_sources import blob,shafile,sha,REPO,REV
from scripts.r135.owner_lock import COMPONENTS,locked
from scripts.r135.verify_sources import DOC
from scripts.r135.plan import make

def build(scratch,root,identity):
    ident=Path(root)/"source_identity.txt";assert shafile(ident)==identity
    dest=scratch/("replay_"+identity[:12])
    dest.mkdir(exist_ok=False)
    include=COMPONENTS[-3:]
    args=["git","-C",str(REPO),"archive",REV,"rust/rei_microphysics",*include]
    archive=subprocess.check_output(args)
    with tarfile.open(fileobj=io.BytesIO(archive),mode="r:") as t:t.extractall(dest,filter="data")
    orig=ident.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n")
    assert len(orig)==len(COMPONENTS)
    for n,b in zip(COMPONENTS,orig):
        p=dest/n;p.write_bytes(b);assert p.read_bytes()==b
    assert sha(b"\nAXBI_SOURCE_BOUNDARY\n".join((dest/n).read_bytes() for n in COMPONENTS))==identity
    crate=dest/"rust/rei_microphysics"
    im=Path("scripts/r135/stage_probe_impl.rs").read_bytes();ex=Path("scripts/r135/stage_probe.rs").read_bytes()
    (crate/"src/r135_probe.rs").write_bytes(im);(crate/"examples/r135_stage_probe.rs").write_bytes(ex)
    p=crate/"src/axbi_driver.rs";p.write_bytes(p.read_bytes()+b'\ninclude!("r135_probe.rs");\n')
    cmd=["cargo","build","--offline","--release","--manifest-path",str(crate/"Cargo.toml"),"--example","r135_stage_probe"]
    result=subprocess.run(cmd,capture_output=True,text=True);(scratch/("build_"+identity[:12]+".log")).write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(result.stderr[-6000:])
    exe=crate/"target/release/examples/r135_stage_probe"
    return exe,{"source_identity_sha256":identity,"historical_git_rev":REV,"instrumented_driver_sha256":shafile(p),"probe_impl_sha256":sha(im),"probe_example_sha256":sha(ex),"binary_sha256":shafile(exe),"cargo_version":subprocess.check_output(["cargo","--version"],text=True).strip(),"rustc_version":subprocess.check_output(["rustc","--version"],text=True).strip(),"scope":"source-corpus exact overlay, instrumented scratch only; no original binary byte equivalence"}

def run(scratch):
    plan=make();lock=json.loads((DOC/"OWNER_LOCK.json").read_text());assert lock==locked()
    records={};arrays={};builds={};start=time.monotonic()
    for case in plan["replay_cases"]:
        dat=np.load(scratch/(case+"_native.npz"),allow_pickle=False);a=dat["a"];vals=dat["vals"];P=dat["P"];p=dat["p"];gap=dat["gap"];N=dat["N"];t=dat["t"]
        options={}
        for r in lock["checkpoint_roots"][case]:
            root=Path(r["root"]);assert shafile(root/"source_identity.txt")==r["source_identity_sha256"] and shafile(root/"config.cfg")==r["config_sha256"]
            for cp in sorted((root/"checkpoints").glob("*.txt")):
                i=int(cp.stem)
                if i+plan["macro_steps_per_window"]<len(a):options[i]=(cp,r)
        ii=np.array(sorted(options))
        for z in plan["replay_z"]:
            target=int(np.argmin(abs(1/a-1-z)));i=int(ii[np.searchsorted(ii,target,side="right")-1]);cp,r=options[i]
            identity=r["source_identity_sha256"];root=cp.parent.parent
            if identity not in builds:builds[identity]=build(scratch,root,identity)
            exe,bld=builds[identity];n=plan["macro_steps_per_window"];ids=np.arange(i+1,i+n+1)
            # Checkpoint index and exact saved state before replay.
            lines=cp.read_text().splitlines();assert int(lines[2].split()[0])==i
            initial=np.array([float(v) for v in lines[1].split()]);assert initial[0]==a[i] and initial[1]==t[i]
            tag=case+"_z"+str(z);q=scratch/(tag+"_endpoints.txt");q.write_text("".join(format(x,".17e")+"\n" for x in a[ids]))
            result=subprocess.run([str(exe),str(root/"config.cfg"),str(cp),str(q),"1" if z==plan["local_refinement_z"] else "0"],capture_output=True,text=True,timeout=120)
            if result.returncode:raise RuntimeError(tag+" "+result.stderr[-4000:])
            raw=[v.split("\t") for v in result.stdout.splitlines()];init=np.array(raw[0][1:],float);assert raw[0][0]=="initial"
            np.testing.assert_array_equal(init[:4],np.r_[a[i],vals[i,:3]])
            np.testing.assert_allclose(init[4:],np.r_[N[i],P[i]],rtol=1e-13,atol=1e-15)
            mat=np.array([v[1:] for v in raw if v[0]=="macro"],float);assert mat.shape==(n,60) # 2*26+8
            sub=mat[:,:52].reshape(n,2,26);post=mat[:,52:];end=post[:,:3];temp=post[:,3];stock=post[:,4];event=post[:,5:8]
            np.testing.assert_array_equal(sub[:,1,1],a[ids])
            np.testing.assert_allclose(sub[:,0,0],a[ids-1],rtol=0,atol=0)
            state_err=np.max(abs(end-vals[ids,:3]));temp_err=np.max(abs(temp-vals[ids,4]));stock_err=np.max(abs(stock-N[ids]));event_err=np.max(abs(event-P[ids]))
            # Numerical replay of historical source, not byte identical executable.
            assert state_err<1e-9 and temp_err<1e-3 and stock_err<1e-7 and event_err<1e-7
            decomposition={k:[] for k in ("ledger","macro_trapezoid","geometry","rectangle","midpoint","gap","density","spectral","stage_event_gap","actual_gap")}
            for j,s in enumerate(sub):
                h=s[:,3];ps=np.stack([s[0,8:11],s[0,14:17],s[1,14:17]]);gs=s[:,11:14];d=stage_gap(h,ps,gs)
                np.testing.assert_allclose(ps[0],p[i+j],rtol=1e-5,atol=1e-25)
                np.testing.assert_allclose(ps[2],p[i+j+1],rtol=1e-5,atol=1e-25)
                assert np.max(abs(d["gap"]-d["geometry"]-d["rectangle"]-d["midpoint"]))<1e-15
                d["density"]=s[:,20:23].sum(0);d["spectral"]=s[:,23:26].sum(0)
                d["stage_event_gap"]=s[:,17:20].sum(0)-d["ledger"];d["actual_gap"]=gap[i+j]
                np.testing.assert_allclose(d["geometry"],d["density"]+d["spectral"],atol=1e-15,rtol=1e-10)
                for k,v in d.items():decomposition[k].append(v)
            dec={k:np.asarray(v) for k,v in decomposition.items()}
            replay_err=float(np.max(abs(dec["gap"]-dec["actual_gap"])))
            assert replay_err<1e-10
            stage_res=float(np.max(abs(dec["stage_event_gap"])));assert stage_res<1e-12
            refin=np.array([v[1:] for v in raw if v[0]=="refine"],float)
            if z==plan["local_refinement_z"]:assert refin.shape==(4,17) and list(refin[:,0])==plan["local_subdivisions"]
            for k,v in dec.items():arrays[tag+"_"+k]=v
            arrays[tag+"_macro"]=mat;arrays[tag+"_indices"]=ids
            if refin.size:arrays[tag+"_refine"]=refin
            sums={k:v.sum(0).tolist() for k,v in dec.items()}
            records[tag]={"case":case,"target_z":z,"checkpoint_index":i,"checkpoint_path":str(cp),"checkpoint_sha256":shafile(cp),"config_sha256":r["config_sha256"],"source_identity_sha256":identity,"initial_z":float(1/a[i]-1),"last_z":float(1/a[ids[-1]]-1),"macro_steps":n,"source_steps":ids.tolist(),"first_macro_uninstrumented_bit_equal":True,"max_gas_abs":float(state_err),"max_T_abs_K":float(temp_err),"max_stock_abs":float(stock_err),"max_cumulative_photo_abs":float(event_err),"max_gap_replay_abs":replay_err,"max_stage_event_abs":stage_res,"sum":sums,"refinement":refin.tolist() if refin.size else None}
            print("REPLAY",tag,i,"H",[(k,sums[k][0]) for k in ("gap","geometry","density","spectral","rectangle","midpoint","actual_gap")],"state",state_err,"event",event_err,flush=True)
    path=DOC/"C7_REPLAY.npz";np.savez_compressed(path,**arrays)
    out={"windows":records,"builds":{k:v[1] for k,v in builds.items()},"counts":{"windows":len(records),"macro_steps":sum(v["macro_steps"] for v in records.values()),"half_stages":sum(v["macro_steps"]*2 for v in records.values()),"local_refinement_cases":sum(v["refinement"] is not None for v in records.values())*4},"npz_sha256":shafile(path),"wall_s":time.monotonic()-start,"scope":"historical checkpoint selected windows; exact first macro instrumented/uninstrumented parity; no full trajectory replay or global stage attribution"}
    (DOC/"C7_REPLAY.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("REPLAY TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();run(a.scratch)
