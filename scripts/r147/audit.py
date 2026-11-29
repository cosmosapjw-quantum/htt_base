"""Independent native raw audit and actual scalar proper-depth matching."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r147.common import *
from scripts.r147.restore import load
from scripts.r146.native import run,arrays
from scripts.r145.campaign import read_donors,rec_visibility
from scripts.r145.audit import audit_sky
def main():
    l,b,s=load();p=read("C5_INPUTS.json");c=read("C6_MAIN.json");d=read("C7_REFINE.json");v=read("C8_ANALYSIS.json");vis=read("C6_VISIBILITY.json")["runs"]
    assert sha(DOC/"C5_DIRECTIONS.npz")==p["compact_sha256"] and sha(DOC/"C8_RESPONSES.npz")==v["compact_sha256"]
    assert c["planned"]==28 and d["planned"]==38
    donor=read_donors(s);tbl={}
    for k,r in p["tables"].items():
        f=s/r["path"];assert sha(f)==r["sha256"];x=table(f);check_support(x);tbl[k]=x
        if k.startswith(("V_own","VIh_own")):np.testing.assert_array_equal(x[x[:,0]>=JOIN,1],donor["ZERO"][:,1])
    raw=tbl["raw"];eta=raw[:,0];t,n=clock(eta,l["anchors"]);w=weights(t,n)
    for k,x in tbl.items():
        if k.startswith(("V_own","VIh_own")):continue
        np.testing.assert_array_equal(x[:,0],eta)
        if k.startswith(("REC","I_","FLRW")):np.testing.assert_array_equal(x[eta>=JOIN,1],raw[eta>=JOIN,1])
        if k.startswith("REI"):np.testing.assert_array_equal(x[eta<JOIN,1],raw[eta<JOIN,1])
    for k in WINDOWS:
        q=p["projection"][k];phase=k.split("_")[0];f=tbl[phase+"_full"][:,1]-raw[:,1];u=tbl[k+"_depth"][:,1]-raw[:,1];z=tbl[k+"_shape"][:,1]-raw[:,1]
        assert abs(w@z)<=q["rounding_bound"] and abs(w@(f-u))<=q["rounding_bound"]
    for g,r in p["early"].items():
        if r["status"]=="validated_scoped":audit_sky(s,r)
    A={};rs={**c["runs"],**d["runs"]}
    for stem,info in (("C6_MAIN",c),("C7_REFINE",d),("C8_RESPONSES",{"compact_sha256":v["compact_sha256"],"runs":v["latest_C4AE"]["runs"]})):
        assert sha(DOC/(stem+".npz"))==info["compact_sha256"]
        with np.load(DOC/(stem+".npz"),allow_pickle=False) as z:
            for k,r in info["runs"].items():
                if r["status"]!="validated_scoped":continue
                a,cl=audit_sky(s,r);np.testing.assert_array_equal(a,z[k+"_alm"]);np.testing.assert_allclose(cl,z[k+"_cl"],rtol=2e-11,atol=1e-24)
                for j,jc in enumerate((0,3,5)):np.testing.assert_allclose(np.sum(abs(a[4:,j])**2)/(4*np.pi),(2*np.arange(2,9)+1)@cl[2:,jc]/(4*np.pi),rtol=2e-14,atol=1e-32)
                A[k]=a[4:]
    for label,qs in v["responses"].items():
        for k,o in qs.items():
            if o["status"]!="validated_scoped":continue
            phase=k.split("_")[0];r,co=response(*[A[label+"_"+j] for j in ("raw",k+"_depth",k+"_shape",phase+"_full")])
            for j,x in r.items():np.testing.assert_allclose(rms(x),o[j]["joint_rms"],rtol=2e-15,atol=1e-30)
    vr=[*vis.values(),*(v["latest_C4AE"]["native_REC"][k][q] for k in ("T1","T2") for q in ("zero","plus"))]
    def audit_vis(items):
        mx=mb=mj=0.
        for r in items:
            k=r["tag"];f=s/"visibility"/(k+".txt");q=s/"visibility"/(k+".tsv");assert sha(f)==r["input_sha256"] and sha(q)==r["output_sha256"]
            t,n,x,dx=np.loadtxt(f).T;y=np.loadtxt(q,skiprows=1);z=independent_visibility(t,n,x,dx,r["c_sigma_T_m3_s"])
            np.testing.assert_allclose(y,z,rtol=3e-12,atol=1e-18);mx=max(mx,float(np.max(abs(y-z))));mb=max(mb,abs(float(y[:,3].sum()+np.exp(-y[0,2])-1)));mj=max(mj,float(np.max(abs(y[:,4:]-z[:,4:]))))
        return mx,mb,mj
    mx,mb,mj=audit_vis(vr);print("RAW_AUDIT",len(A),len(tbl),len(vr),mx,mb,mj,flush=True)
    # Refine VIh: primary conditional response strongly larger than I/VIIh, so check actual n3200.
    def call(k):
        tag="VIh_3200_"+k;r=run(s,b,l,"VIh",3200,s/p["tables"][k]["path"],tag,"high");return tag,{**r,"arm":k}
    with ThreadPoolExecutor(max_workers=3) as pool:rr=dict(pool.map(call,MAIN))
    for k,r in rr.items():
        if r["status"]=="validated_scoped":A[k]=audit_sky(s,r)[0][4:]
    rs.update(rr);compact={};fine={}
    for k,r in rr.items():
        if k in A:
            x,cl=arrays(s,r);compact[k+"_alm"]=x;compact[k+"_cl"]=cl
    for phase in ("REC","REI"):
        k=["VIh_3200_"+x for x in ("raw",phase+"_depth",phase+"_shape",phase+"_full")]
        if all(x in A for x in k):
            r,co=response(*[A[x] for x in k]);old,_=response(*[A[x.replace("3200","1600")] for x in k])
            fine[phase]={"responses":{j:{**summarize(x),"drift":rms(x-old[j]),"byell_TEB":byell(x)} for j,x in r.items()},"cos_allocated":co}
            for j,x in r.items():compact["VIh_3200_"+phase+"_response_"+j]=x
    # Match scalar cumulative proper_depth actually reported by BASS (not all ray optical depths).
    # Native solve.rs cumulative += step.depth. Use same geometry and time/angle grid, varying only
    # template amplitude to match actual full history depth. Record finite residual and all trials.
    md=s/"matched_depth";md.mkdir();matched={};calvis=[]
    for g in ("VIIh","VIh"):
        for phase in ("REC","REI"):
            label=f"{g}_3200_";keys=[label+k for k in ("raw",phase+"_depth",phase+"_full")]
            if not all(k in A for k in keys):matched[g+"_"+phase]={"status":"BLOCKED_PREREQUISITE"};continue
            base,dep,full=[rs[k]["depth"] for k in keys];delta=full-base;dd=dep-base
            goal=max(128*np.spacing(abs(full)),5e-6*abs(delta))
            key=g+"_"+phase;info={"target":full,"base":base,"unadjusted_depth":dep,"unadjusted_gap":full-dep,"accept_abs_depth":float(goal),"runs":[],"status":"UNRESOLVED"}
            if dd==0:info["status"]="ZERO_DEPTH_SENSITIVITY";matched[key]=info;continue
            alpha=delta/dd;u=tbl[phase+"_depth"][:,1]-raw[:,1]
            aold=1.;told=dep
            for i in range(2):
                if not np.isfinite(alpha) or not .95<=alpha<=1.05:info["status"]="OUT_OF_BOUNDED_AMPLITUDE";break
                f=md/f"{key}_{i}.tsv";y=arm(raw,alpha*u);save_table(f,y);r=run(s,b,l,g,3200,f,f"match_{key}_{i}","high");r["alpha"]=float(alpha);r["table_path"]=str(f.relative_to(s));info["runs"].append(r)
                if r["status"]!="validated_scoped":info["status"]="BLOCKED_EXECUTION";break
                x,cl=audit_sky(s,r);compact[r["tag"]+"_alm"]=x;compact[r["tag"]+"_cl"]=cl
                err=r["depth"]-full
                info.update(last_gap=float(err),last_alpha=float(alpha),matched_pair=summarize(A[keys[2]]-x[4:]),unadjusted_pair=summarize(A[keys[2]]-A[keys[1]]))
                if abs(err)<=goal:
                    info["status"]="MATCHED_SCOPED"
                    z,yv=rec_visibility(s,b,l,eta,raw[:,1],y[:,1]-raw[:,1],"matched_"+key);calvis.append(z)
                    info["reference_clock_d_tau"]=z["d_tau"]
                    compact["match_"+key+"_response"]=A[keys[2]]-x[4:];break
                slope=(r["depth"]-told)/(alpha-aold) if alpha!=aold else dd
                if slope==0:break
                aold,told=alpha,r["depth"];alpha=alpha-err/slope
            matched[key]=info
            print("MATCH",key,info["status"],info.get("last_gap"),info.get("last_alpha"),info.get("matched_pair"),flush=True)
    if calvis:
        xx,bb,jj=audit_vis(calvis);mx=max(mx,xx);mb=max(mb,bb);mj=max(mj,jj)
    f=DOC/"C9_REFINEMENT.npz";np.savez_compressed(f,**compact)
    out={"original_sky_audited":len([r for r in p["early"].values() if r["status"]=="validated_scoped"])+c["success"]+d["success"]+sum(r["status"]=="validated_scoped" for r in v["latest_C4AE"]["runs"].values()),"tables_audited":len(tbl),"native_visibility_audited":len(vr)+len(calvis),"max_independent_abs":mx,"max_mass_balance":mb,"max_tangent_abs":mj,"VIh_3200_runs":rr,"VIh_refinement":fine,"actual_proper_depth_match":matched,"matched_visibility":calvis,"compact_sha256":sha(f),"scope":"scalar BASS cumulative proper_depth match only, not ray-wise depth equivalence; finite paired time refinement; no new producer research"}
    write("C9_AUDIT.json",out)
    print("VIH_FINE",json.dumps({k:{j:x for j,x in v["responses"].items() if j in ("full","depth","shape","equal_depth_pair","interaction")} for k,v in fine.items()}),flush=True)
if __name__=="__main__":main()

