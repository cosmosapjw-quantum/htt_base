"""Execute actual native BASS + REC + REI from htt_base; finite z=4 receiver."""
import csv,io,json,os,subprocess as sp,time,traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r145.common import *
from common.morphology_manifold import initial_geometry,lie_text
from common.native_morphology_atlas import decode_signed_modes
ENV=dict(os.environ,RAYON_NUM_THREADS="2",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
def design():
    runs=[]
    for n in (800,1600):
        for g in ("I","VIIh"):
            for r in ("raw","exclusive"):
                for c in CASES:runs.append({"geo":g,"n":n,"policy":r,"donor":c})
            runs.append({"geo":g,"n":n,"policy":"carry","donor":"ZERO"})
        for r in ("raw","exclusive"):runs.append({"geo":"FLRW","n":n,"policy":r,"donor":"ZERO"})
    for g in ("I","VIIh"):runs.append({"geo":g,"n":1600,"policy":"wide","donor":"ZERO"})
    return {"early":[{"geo":g,"n":n,"rec_steps":round(n*JOIN/END)} for g in GEOMS for n in (800,1600)],"runs":runs,"harmonic_lmax":8,"ell_max":8,"los_grid":[16,32],"workers":3,"seam_width":1e-5,"wide_width":1e-3,"eta_join":JOIN,"eta_receiver":END}
def key(g,n,p,c):return f"{g}_{n}_{p}_{c}"
def ident(spec):return key(spec["geo"],spec["n"],spec["policy"],spec["donor"])
def load():
    b=read("C5_BUILD.json");s=Path(b["scratch"])
    for ex,r in b["binaries"].items():assert sha(r["path"])==r["sha256"]
    return read("INPUT_LOCK.json"),b,s
def read_donors(s):
    d={}
    with (s/"AX08.csv").open() as f:
        for r in csv.DictReader(f):d.setdefault(r["case"],[]).append([float(r["a"]),float(r["xe_per_H"])])
    out={k:np.array(d[k]) for k in CASES}
    for k,x in out.items():assert x.shape==(1001,2) and np.all(np.diff(x[:,0])>0)
    for k,x in out.items():np.testing.assert_array_equal(x[:,0],out["ZERO"][:,0])
    return out
def native_sky(s,b,l,geo,steps,tab,tag,early=False,duration=None):
    root=s/"skies";root.mkdir(exist_ok=True);out=root/tag;assert not out.exists()
    a=l["anchors"];p=next(p for p in json.loads((R120/"SCAN_PLAN.json").read_text())["points"] if p["name"]==geo)
    geom=initial_geometry(p,a["omega_lambda_emit"]);lie=root/(tag+".lie");lie.write_text(lie_text(p,a["omega_lambda_emit"]))
    dur=(JOIN if early else END) if duration is None else float(duration)
    args=[b["binaries"]["homogeneous_sky"]["path"],"--out",str(out),"--lie-ic",str(lie),"--duration",repr(dur),"--steps",str(steps),"--feedback","recoil","--collision","sdirk2","--lie-update","congruence","--omega-lambda",repr(a["omega_lambda_emit"]),"--dust-fraction",repr(a["dust_fraction"]),"--baryon-fraction","0.157","--neutrino-fraction",repr(l["neutrino_fraction"]),"--ionization",str(tab),"--n-h-emit-m3",repr(a["n_h_emit_m3"]),"--h-emit-s",repr(a["h_emit_s"]),"--observer-frame","host","--route","harmonic","--harmonic-lmax","8","--nmu","8","--nphi","16","--lmax","4","--los-lmax","8","--los-ntheta","16","--los-nphi","32","--recombination","matched" if early else "table"]
    if early:args+=["--t-unit-k",repr(2.72548*1601)]
    if geo=="FLRW":
        j=args.index("--lie-ic");args[j:j+2]=["--family","FLRW","--shear","0"]
    r={"tag":tag,"geo":geo,"steps":steps,"early":early,"argv":args,"input_sha256":sha(tab),"lie_sha256":sha(lie),"initial_geometry":geom,"path":str(out.relative_to(s))}
    t=time.monotonic()
    try:
        a=sp.run(args,capture_output=True,text=True,env=ENV,timeout=240)
        (root/(tag+".log")).write_text(a.stdout+a.stderr);r["exit_code"]=a.returncode
        if a.returncode:raise RuntimeError(a.stderr[-3500:])
        alm,cl=decode_signed_modes((out/"los_modes.tsv").read_bytes(),8)
        v=np.loadtxt(out/"los_cl.tsv",skiprows=1);assert v.shape==(9,7)
        np.testing.assert_allclose(v[:,1:],cl,rtol=2e-11,atol=1e-24)
        dg=np.genfromtxt(out/"diagnostics.tsv",names=True)
        assert all(np.isfinite(dg[k]).all() for k in dg.dtype.names)
        assert abs(dg["eta"][0])<1e-14 and abs(dg["eta"][-1]-dur)<1e-11 and np.all(np.diff(dg["eta"])>0)
        assert np.all(np.diff(dg["proper_depth"])>=-1e-12)
        rt=dict(z.split("=",1) for z in (out/"run.txt").read_text().splitlines() if "=" in z)
        assert rt["lie_type_initial"]==rt["lie_type_final"]==p["expected_type"] and rt["observer_frame"]=="host"
        assert np.min(dg["min_screen_eigenvalue"])>=0
        if early:
            trace=np.loadtxt(out/"recombination.tsv",skiprows=1)
            assert trace.shape[1]==4 and len(trace)==len(dg) and np.isfinite(trace).all()
            np.testing.assert_allclose(trace[:,1]+trace[:,2],trace[:,3],rtol=2e-15,atol=1e-18)
            assert abs(trace[-1,0]-JOIN)<1e-12
            r["REC_delta_final"]=float(trace[-1,2]);r["REC_delta_max_abs"]=float(max(abs(trace[:,2])))
        else:assert not (out/"recombination.tsv").exists()
        files=["los_modes.tsv","los_cl.tsv","diagnostics.tsv","run.txt"]+(["recombination.tsv"] if early else [])
        r.update(status="validated_scoped",eta_end=float(dg["eta"][-1]),depth=float(dg["proper_depth"][-1]),max_gauss=float(max(abs(dg["gauss"]))),max_codazzi=float(max(np.sqrt(sum(dg[k]**2 for k in ("codazzi_x","codazzi_y","codazzi_z"))))),max_jacobi=float(max(abs(dg["jacobi_norm"]))),min_screen=float(min(dg["min_screen_eigenvalue"])),rms=rms(alm[4:]),channel_rms=[rms(alm[4:,i]) for i in range(3)],observer_beta=rt["observer_beta_used"],hashes={f:sha(out/f) for f in files})
    except Exception as e:r.update(status="BLOCKED_EXECUTION",error=repr(e),trace=traceback.format_exc())
    r["wall_s"]=time.monotonic()-t;print("SKY",tag,r["status"],r.get("depth"),r.get("REC_delta_final"),r.get("error",""),flush=True)
    return r
def early_run(s,b,l,plan):
    def run(p):
        tag=f"early_{p['geo']}_{p['n']}"
        return tag,native_sky(s,b,l,p["geo"],p["rec_steps"],s/"hyrec_xe_1600.tsv",tag,True)
    with ThreadPoolExecutor(max_workers=3) as pool:rs=dict(pool.map(run,plan["early"]))
    return rs
def native_merge(s,b,early,donors,case,tag):
    d=s/"tables";d.mkdir(exist_ok=True);rec=d/(tag+"_rec.tsv");raw=d/(tag+"_merged_raw.tsv");out=d/(tag+".tsv")
    # Interface coverage guard: endpoint extended by 1e-12 in the input only,
    # native merge discards every REC knot at or beyond donor start.
    e=early.copy();e[-1,0]=JOIN+1e-12;save_table(rec,e)
    cmd=[b["binaries"]["bass_ionization"]["path"],str(rec),str(s/"AX08.csv"),case,"--z-emit","1600"]
    p=sp.run(cmd,capture_output=True,text=True,env=ENV,timeout=30)
    (d/(tag+"_join.log")).write_text(p.stderr)
    if p.returncode:raise RuntimeError(p.stderr[-4000:])
    report=json.loads(p.stderr);assert report["z_below_low_is_conditional_placeholder"] and abs(report["z_low"]-4)<1e-12 and report["z_high"]==20
    raw.write_text(p.stdout);x=finite_table(table(raw),donors[case]);save_table(out,x)
    return {"path":str(out.relative_to(s)),"sha256":sha(out),"raw_merge_sha256":sha(raw),"rec_sha256":sha(rec),"join_report":report,"eta_receiver":END,"row_count":len(x),"seam_left_width":JOIN-x[np.flatnonzero(x[:,0]<JOIN)[-1],0],"donor_exact_after_join":True,"argv":cmd}
def rec_visibility(s,b,l,eta,x,dx,tag):
    d=s/"visibility";d.mkdir(exist_ok=True);t,n=clock(eta,l["anchors"])
    inp=d/(tag+".txt");out=d/(tag+".tsv");np.savetxt(inp,np.c_[t,n,x,dx],fmt="%.17e")
    cmd=[b["binaries"]["htt_r145_visibility"]["path"],str(inp)]
    r=sp.run(cmd,capture_output=True,text=True,env=ENV,timeout=30)
    (d/(tag+".log")).write_text(r.stderr)
    if r.returncode:raise RuntimeError(r.stderr[-4000:])
    cs=float(r.stderr.strip().split("=")[-1]);out.write_text(r.stdout);a=np.loadtxt(out,skiprows=1,ndmin=2)
    z=independent_visibility(t,n,x,dx,cs)
    np.testing.assert_allclose(a,z,rtol=3e-12,atol=1e-18)
    assert np.all(a[:,0]>=0) and np.all(a[:,3]>=0)
    mass=float(a[:,3].sum());surv=float(np.exp(-a[0,2]));assert abs(mass+surv-1)<3e-13
    tangent_balance=float(a[:,7].sum()-surv*a[0,6]);assert abs(tangent_balance)<2e-12*max(1.,np.sum(abs(a[:,7])))
    info={"tag":tag,"argv":cmd,"input_sha256":sha(inp),"output_sha256":sha(out),"c_sigma_T_m3_s":cs,"nodes":len(eta),"tau":float(a[0,2]),"mass":mass,"survival":surv,"d_tau":float(a[0,6]),"d_mass_sum":float(a[:,7].sum()),"max_independent_abs":float(np.max(abs(a-z))),"max_tangent_independent_abs":float(np.max(abs(a[:,4:]-z[:,4:]))),"tangent_balance":tangent_balance}
    if eta[0]==0 and eta[-1]==END:
        cut=eta[:-1]>=JOIN;info.update(REI_depth=float(a[cut,0].sum()),REC_depth=float(a[~cut,0].sum()),REI_mass=float(a[cut,3].sum()),REC_mass=float(a[~cut,3].sum()),REI_d_tau=float(a[cut,4].sum()),REI_d_mass=float(a[cut,7].sum()))
    return info,a
def prepare_tables():
    l,b,s=load();plan=read("C4_PLAN.json");assert plan==design();rec=table(s/"hyrec_xe_1600.tsv");don=read_donors(s)
    er=early_run(s,b,l,plan)
    assert all(r["status"]=="validated_scoped" for r in er.values()),er
    tables={};earlydata={}
    for p in plan["early"]:
        g,n=p["geo"],p["n"];rr=er[f"early_{g}_{n}"];v=np.loadtxt(s/rr["path"]/"recombination.tsv",skiprows=1)
        trace=v[:,[0,2]].copy();trace[-1,0]=JOIN;earlydata[f"{g}_{n}"]=trace
    for p in plan["runs"]:
        g,n,pol,case=p["geo"],p["n"],p["policy"],p["donor"];tag=ident(p);tr=earlydata[f"{g}_{n}"]
        if pol=="carry":
            k=key(g,n,"exclusive",case);x=table(s/tables[k]["path"]);y=carry_table(x,float(tr[-1,1]));out=s/"tables"/(tag+".tsv");save_table(out,y)
            z={"path":str(out.relative_to(s)),"sha256":sha(out),"parent":k,"added_post_join_delta":float(tr[-1,1]),"eta_receiver":END,"row_count":len(y)}
        else:
            # All primary treatments share a node mesh (union including actual REC nodes).
            # raw supplies zero delta on the same nodes.
            ztr=tr.copy()
            if pol=="raw":ztr[:,1]=0
            e=early_table(rec,ztr,1e-3 if pol=="wide" else 1e-5);z=native_merge(s,b,e,don,case,tag)
        tables[tag]={**p,**z}
    # Smoke native REC on actual current historical raw table; JVP for real signed donor.
    k=key("I",800,"raw","ZERO");q=key("I",800,"raw","SHEAR_PLUS");x=table(s/tables[k]["path"]);y=table(s/tables[q]["path"])
    np.testing.assert_array_equal(x[:,0],y[:,0]);v,_=rec_visibility(s,b,l,x[:,0],x[:,1],y[:,1]-x[:,1],"smoke_actual")
    # Exact donor, no carry in all exclusive cases; checks in native_merge.
    write("C6_PREPARE.json",{"early":er,"tables":tables,"visibility_smoke":v,"scope":"actual matched REC through BASS on pre-REI interval, REI native merge and truncation; conditional independently generated source"})
    np.savez_compressed(DOC/"C6_REC_TRACES.npz",**earlydata)
    print("C6_PREPARED",len(er),len(tables),"REC_SMOKE",v,flush=True)
def fixed():
    l,b,s=load();q=read("C6_PREPARE.json")["tables"];plan=read("C4_PLAN.json")
    def run(p):
        tag=ident(p);r=q[tag];tab=s/r["path"];assert sha(tab)==r["sha256"]
        return tag,native_sky(s,b,l,p["geo"],p["n"],tab,tag,False)
    with ThreadPoolExecutor(max_workers=3) as pool:rs=dict(pool.map(run,plan["runs"]))
    compact={}
    for k,r in rs.items():
        if r["status"]!="validated_scoped":continue
        p=s/r["path"];a,cl=decode_signed_modes((p/"los_modes.tsv").read_bytes(),8);dg=np.genfromtxt(p/"diagnostics.tsv",names=True)
        compact[k+"_alm"]=a;compact[k+"_cl"]=cl;compact[k+"_eta_depth"]=np.c_[dg["eta"],dg["proper_depth"]]
    p=DOC/"C7_SKIES.npz";np.savez_compressed(p,**compact)
    write("C7_SKIES.json",{"runs":rs,"planned":len(rs),"success":sum(r["status"]=="validated_scoped" for r in rs.values()),"compact_sha256":sha(p),"scope":"actual native BASS finite observer deterministic all-m TEB, independent supplied ionization intervention"})
    print("C7_SKIES",sum(r["status"]=="validated_scoped" for r in rs.values()),len(rs),flush=True)
if __name__=="__main__":
    import sys
    {"prepare":prepare_tables,"fixed":fixed}[sys.argv[1]]()
