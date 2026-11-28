"""Re-read owner histories, all numerical ledgers, transfer receipts and native LOS."""
import argparse,gzip,io,json
from pathlib import Path
import numpy as np
import pandas as pd
from common.native_morphology_atlas import decode_signed_modes
from common.morphology_manifold import lie_text
from common.fixed_tau_shapes import source_metrics
from common.opacity_memory_kernel import NodalWindows
from common.physical_memory_budget import metric_weights
from common.bounded_nuisance import solve_bounded
from common.owner_kinetic_bridge import depth_project
from scripts.r127.plan import groups
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r128.spectra import sha,norm,read
from scripts.r129.profile_maps import arrays
from scripts.r134.verify_sources import DOC,inspect
from scripts.r134.owner_sources import inspect as inspect_owner,blob,FIFTH,CASES,shafile
from scripts.r134.owner_audit import process
from scripts.r134.transfer import RAW,sky_columns,sky_vec
from scripts.r134.locked import prior
from scripts.r134.analyze_native import analyze,load_native
from scripts.r134.plan import make

def load(name):return json.loads((DOC/name).read_text())

def main(scratch):
    assert inspect()==load("SOURCE_IDENTITY.json")
    lock=load("OWNER_INPUT_LOCK.json");assert inspect_owner()==lock
    receipt=load("C6_OWNER.json");assert sha((DOC/"C6_OWNER_SAMPLE.npz").read_bytes())==receipt["sample_sha256"]
    public=pd.read_csv(io.BytesIO(gzip.decompress(blob(FIFTH+"/results_five/five_case_abundances.csv.gz"))),float_precision="round_trip")
    sa=arrays(DOC/"C6_OWNER_SAMPLE.npz");aud=scratch/"audit_owner";aud.mkdir(exist_ok=False)
    exe=scratch/"owner_scan";assert shafile(exe)==receipt["rate_build"]["binary_sha256"]
    nrows=nledger=0
    for case in CASES:
        actual,s=process(aud,case,lock["cases"][case],exe,public)
        orig=receipt["cases"][case]
        for k in actual:
            if k!="wall_s":assert actual[k]==orig[k],(case,k)
        for k,v in s.items():np.testing.assert_array_equal(v,sa[case+"_"+k])
        nrows+=actual["history_rows"];nledger+=actual["ledger_records"]
    assert nrows==1561190 and nledger==42152130
    for mode,v in receipt["comparisons"].items():
        b=blob(FIFTH+"/results_five/responses_"+mode+".csv.gz");assert sha(b)==v["sha256"]
        d=pd.read_csv(io.BytesIO(gzip.decompress(b)),float_precision="round_trip")
        assert len(d)==v["rows"]
        for field,r in v["sample_max_abs"].items():
            for key,val in r.items():assert float(np.max(abs(d[field+"_"+key])))==val
    inp=inputs(scratch);tab=inp["table"];gr=groups(tab);w=NodalWindows(tab,gr)
    r=load("SHAPE_TABLES.json");z=arrays(DOC/"C7_DIRECTIONS.npz")
    assert r["npz_sha256"]==sha((DOC/"C7_DIRECTIONS.npz").read_bytes())
    np.testing.assert_array_equal(tab,np.column_stack([z["eta"],z["xe"]]))
    i0,i1=r["owner_rows"];D=z["raw_delta"]
    for i,case in enumerate(RAW):
        name={"SHEAR_PLUS":"native_plus","SHEAR_MINUS":"native_minus"}.get(case,case)
        data=gzip.decompress((DOC/(name+".tsv.gz")).read_bytes());assert sha(data)==r["tables"][name]["sha256"]
        arr=np.loadtxt(io.BytesIO(data),skiprows=1);np.testing.assert_array_equal(arr[:,0],tab[:,0])
        np.testing.assert_array_equal(arr[:,1]-tab[:,1],D[:,i])
        assert np.all(D[:i0,i]==0)
        q=public[public.case==case].reset_index(drop=True)
        np.testing.assert_array_equal(arr[i0:i1,1],q.xe_per_H.to_numpy())
    for j in range(2):
        np.testing.assert_array_equal((D[:,2*j]+D[:,2*j+1])/2,z["even"][:,j])
        np.testing.assert_array_equal((D[:,2*j]-D[:,2*j+1])/2,z["odd"][:,j])
    np.testing.assert_allclose(z["linear_parts"][:,:5].sum(1),z["even"][:,1],rtol=1e-13,atol=1e-21)
    np.testing.assert_allclose(z["linear_parts"][:,5:].sum(1),z["odd"][:,1],rtol=1e-13,atol=1e-28)
    maxdepth=0.
    for fam in ("VII0","VIIh"):
        c=context(inp,fam,0,20);d=source_metrics(c,w)["nodal"]/tab[:,1];cond=z[fam+"_conditional"]
        np.testing.assert_array_equal(d,z[fam+"_depth_per_xe"])
        for j,k in enumerate(("even","odd")):np.testing.assert_array_equal(depth_project(z[k][:,1]*z["taper"],d,z["template"]),cond[:,j])
        assert np.all(cond[:i0]==0) and np.all(cond[i1-1:]==0) and np.min(tab[:,1,None]+cond)>0
        maxdepth=max(maxdepth,float(np.max(abs(d@cond))))
        np.testing.assert_array_equal(d@D,r["geometry"][fam]["raw_depth_change"])
    data=gzip.decompress((DOC/"conditional_even.tsv.gz").read_bytes());assert sha(data)==r["tables"]["conditional_even"]["sha256"]
    np.testing.assert_array_equal(np.loadtxt(io.BytesIO(data),skiprows=1)[:,1],tab[:,1]+z["VIIh_conditional"][:,0])
    p,maps,g,paths=prior();trans=load("C7_TRANSFER.json");runs=trans["runs"]
    expected={f"{fam}_m{m}_L{L}" for fam in ("VII0","VIIh") for m in range(3) for L in (12,20)}|{"aligned"}
    assert set(runs)==expected
    stored={};maxreplay=0.;profiles=0;direct=0
    for key,rec in runs.items():
        a=read(DOC,rec);stored[key]=a;fam,m,L=(rec[k] for k in ("family","m","L"));c=context(inp,fam,m,L);s=c["system"]
        v,names=seed_matrix(c,fam);v=v[:,1 if rec["aligned"] else 0];np.testing.assert_array_equal(v,a["weights"])
        np.testing.assert_array_equal(s["basis"]@v,a["initial"])
        size=float(np.vdot(a["initial"],metric_weights(c,0.)[0]*a["initial"]).real);assert size==rec["initial_size"];scale=np.sqrt(size)
        for key2,skey,ampl in (("raw","raw_scaled","raw_amplitude"),("even","pair_scaled_even","pair_even_scale"),("odd","pair_scaled_odd","pair_odd_scale")):
            calc=sky_columns(c,a[skey]*a[ampl]);np.testing.assert_array_equal(calc,a[key2])
            nr=np.linalg.norm(calc.reshape(-1,calc.shape[-1]),axis=0)/scale
            np.testing.assert_allclose(nr,rec[key2+"_norm"],rtol=1e-14,atol=0.)
            maxreplay=max(maxreplay,norm(calc-a[key2]))
        for band,rs in rec.get("baseline_IC_profile",{}).items():
            T=maps[f"{fam}_m{m}_{band}"+("_T" if L==20 else "_TL")]
            for rr,(label,b) in zip(rs,[("full_even",a["even"][:,:,1]),("full_odd",a["odd"][:,:,1]),("fixed_depth_even",a["raw"][:,:,4]),("fixed_depth_odd",a["raw"][:,:,5])]):
                assert rr["direction"]==label
                b=sky_vec(b,m,band=="high")/scale;fit=solve_bounded(T,b,.005)
                np.testing.assert_allclose([norm(b),fit["upper"],fit["lower"],fit["c_norm"],fit["gap"]],[rr[k] for k in ("raw_norm","residual","dual_lower","IC_norm","gap")],rtol=1e-12,atol=1e-30)
                profiles+=1
        for i,rr in rec["direct_subtraction_check"].items():
            i=int(i);diff=a[f"direct_{i}"]-a["direct_base"];err=norm(diff-a["raw"][:,:,i])
            np.testing.assert_allclose([err/scale,err/max(norm(a["raw"][:,:,i]),1e-300)],[rr["absolute_over_initial_norm"],rr["relative_over_difference"]],rtol=1e-13,atol=1e-30)
            direct+=1
    for key,cmp in trans["cross_resolution"].items():
        a,b=stored[key+"_L20"],stored[key+"_L12"];scale=np.sqrt(runs[key+"_L20"]["initial_size"])
        for k,v in cmp.items():
            d=np.linalg.norm((a[k]-b[k]).reshape(-1,a[k].shape[-1]),axis=0)
            np.testing.assert_array_equal(d/scale,v["absolute_over_initial_norm"])
            np.testing.assert_array_equal(d/np.maximum(np.linalg.norm(a[k].reshape(-1,a[k].shape[-1]),axis=0),1e-300),v["relative"])
    n=load("C8_NATIVE.json");assert n["npz_sha256"]==sha((DOC/"C8_NATIVE.npz").read_bytes())
    replay,ar=analyze();assert replay=={k:v for k,v in n.items() if k!="npz_sha256"}
    for k,v in arrays(DOC/"C8_NATIVE.npz").items():np.testing.assert_array_equal(v,ar[k])
    plan=load("SCAN_PLAN.json");pts={v["name"]:v for v in plan["points"]};rawcount=0;nr=0
    for mode in ("base","fine"):
        rec,_=load_native(mode)
        for name,t in rec.items():
            d=DOC/"raw"/mode/name
            assert sha((d/"point.lie").read_bytes())==t["lie_sha256"] and (d/"point.lie").read_text()==lie_text(pts[name],inp["anchors"]["omega_lambda_emit"])
            assert set(t["hashes"])=={"los_modes.tsv","los_cl.tsv","run.txt","diagnostics.tsv"}
            data={}
            for k,h in t["hashes"].items():
                raw=gzip.decompress((d/(k+".gz")).read_bytes()) if k=="diagnostics.tsv" else (d/k).read_bytes()
                assert sha(raw)==h;data[k]=raw;rawcount+=1
            _,cl=decode_signed_modes(data["los_modes.tsv"],8)
            np.testing.assert_allclose(cl,np.loadtxt(io.BytesIO(data["los_cl.tsv"]),skiprows=1)[:,1:],rtol=2e-11,atol=1e-24)
            dg=np.genfromtxt(io.BytesIO(data["diagnostics.tsv"]),names=True);assert np.min(dg["min_screen_eigenvalue"])>=0.
            np.testing.assert_allclose(dg["proper_depth"][-1],t["depth"],rtol=1e-13)
            nr+=1
    assert nr==16 and rawcount==64 and n["smoke_LOS_byte_replay"]
    out={"owner_histories_replayed":len(CASES),"owner_rows_replayed":nrows,"ledger_records_replayed":nledger,"owner_rate_evaluations_replayed":nrows,"transfer_batches_verified":len(runs),"profile_fits_replayed":profiles,"direct_subtraction_comparisons_replayed":direct,"max_projected_depth_abs":maxdepth,"max_sky_replay_difference":maxreplay,"native_runs_verified":nr,"native_raw_verified":rawcount,"smoke_LOS_byte_replay":n["smoke_LOS_byte_replay"],"scope":"same-host source/ledger numerical replay and state-to-LOS checks; independent fresh reviewer NOT_RUN; no new source IVP or physical odd-resolution claim"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print(json.dumps(out,indent=2),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
