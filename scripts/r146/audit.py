"""Independent R146 raw audit and source-generation time/angular separation."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r146.common import *
from scripts.r146.restore import load
from scripts.r146.native import run
from scripts.r145.campaign import native_merge,read_donors,rec_visibility
from scripts.r145.audit import audit_sky

def main():
    l,b,s=load();p=read("C5_INPUTS.json");c=read("C6_ANGULAR.json");d=read("C7_CROSSED.json");v=read("C8_ANALYSIS.json")
    assert c["success"]==24 and d["success"]==22 and len(v["latest_C4AD"]["runs"])==16 and len(p["early"])==3
    for stem,r in (("C5_TRACES",{"compact_sha256":p["trace_sha256"]}),("C6_ANGULAR",c),("C7_CROSSED",d),("C8_RESPONSES",v)):
        assert sha(DOC/(stem+".npz"))==r["compact_sha256"]
    don=read_donors(s);tbl={}
    for k,r in p["tables"].items():
        f=s/r["path"];assert sha(f)==r["sha256"];x=table(f);check_support(x)
        gen,h,case=k.split("_",2)
        np.testing.assert_array_equal(x[x[:,0]>=JOIN,1],don[case][:,1]);assert abs(JOIN-x[x[:,0]<JOIN,0][-1]-1e-5)<1e-12
        tbl[k]=x
    A={}
    for stem,rs in (("C6_ANGULAR",c["runs"]),("C7_CROSSED",d["runs"]),("C8_RESPONSES",v["latest_C4AD"]["runs"])):
        with np.load(DOC/(stem+".npz"),allow_pickle=False) as z:
            for k,r in rs.items():
                x,cl=audit_sky(s,r)
                np.testing.assert_array_equal(x,z[k+"_alm"]);np.testing.assert_allclose(cl,z[k+"_cl"],rtol=2e-11,atol=1e-24)
                A[k]=x[4:]
                # Independent physical band Parseval per channel.
                weights=(2*np.arange(2,9)+1)/(4*np.pi)
                for j,jc in enumerate((0,3,5)):
                    np.testing.assert_allclose(np.sum(abs(x[4:,j])**2)/(4*np.pi),weights@cl[2:,jc],rtol=2e-14,atol=1e-32)
    for r in p["early"].values():audit_sky(s,r)
    for k,r in v["factorial"].items():
        gen,lev=k.split("_");x=np.array([[rms(A[f"{gen}_{lev}_1600_{g}_{h}_ZERO"]-A[f"{gen}_{lev}_1600_{g}_raw_ZERO"]) for h in GEOS] for g in GEOS])
        np.testing.assert_array_equal(x,r["matrix"]);assert allocation(x)==r["allocation_rms"]
    vis=[*v["native_visibility"].values(),*(v["latest_C4AD"]["native_REC"][k][q] for k in ("T1","T2") for q in ("zero","plus"))]
    mx=mb=mj=0.
    for r in vis:
        tag=r["tag"];f=s/"visibility"/(tag+".txt");o=s/"visibility"/(tag+".tsv");assert sha(f)==r["input_sha256"] and sha(o)==r["output_sha256"]
        t,n,x,dx=np.loadtxt(f).T;y=np.loadtxt(o,skiprows=1);z=independent_visibility(t,n,x,dx,r["c_sigma_T_m3_s"])
        np.testing.assert_allclose(y,z,rtol=3e-12,atol=1e-18);mx=max(mx,float(np.max(abs(y-z))));mb=max(mb,abs(float(y[:,3].sum()+np.exp(-y[0,2])-1)));mj=max(mj,float(np.max(abs(y[:,4:]-z[:,4:]))))
    with np.load(s/"OVERLAP.npz",allow_pickle=False) as z:
        for k,r in v["latest_C4AD"]["source_tables"].items():
            q,c0=k.split("_");x=table(s/r["path"]);assert sha(s/r["path"])==r["sha256"];np.testing.assert_array_equal(x[:,1],z[f"a_x_HII_{q}_{c0}"]+FHE*(z[f"a_x_HeII_{q}_{c0}"]+2*z[f"a_x_HeIII_{q}_{c0}"]))
    print("RAW_AUDIT",len(A)+len(p["early"]),len(tbl),len(vis),mx,mb,mj,flush=True)
    # Actual I source-generation 2x2: isolate clock resolution and angular configuration.
    # Old and new diagonal traces already obtained. Two off-diagonals regenerate on identical HYREC.
    rec=table(s/"hyrec_xe_1600.tsv")
    n0=round(1600*JOIN/END);n1=round(3200*JOIN/END)
    def early(spec):
        k,n,lev=spec;return k,run(s,b,l,"I",n,s/"hyrec_xe_1600.tsv","source_sep_"+k,lev,True)
    specs=[("oldtime_highang",n0,"high"),("newtime_baseang",n1,"base")]
    with ThreadPoolExecutor(max_workers=2) as pool:er=dict(pool.map(early,specs))
    assert all(r["status"]=="validated_scoped" for r in er.values())
    tr={}
    with np.load(DOC/"C5_TRACES.npz",allow_pickle=False) as z:
        tr["oldtime_baseang"]=z["old_I"].copy();tr["newtime_highang"]=z["new_I"].copy()
    for k,r in er.items():
        audit_sky(s,r);x=np.loadtxt(s/r["path"]/"recombination.tsv",skiprows=1)[:,[0,2]].copy();x[-1,0]=JOIN;tr[k]=x
    # All four on common knot union, including old/new time node sets; actual full sky same high angular/time.
    uts=union_tables(rec,tr);ts={}
    for k,x in uts.items():ts[k]=native_merge(s,b,x,don,"ZERO","sep_"+k)
    def call(k):
        r=run(s,b,l,"I",1600,s/ts[k]["path"],"sep_"+k,"high");return k,r
    with ThreadPoolExecutor(max_workers=3) as pool:rr=dict(pool.map(call,ts))
    assert all(r["status"]=="validated_scoped" for r in rr.values())
    Z={k:audit_sky(s,r)[0][4:] for k,r in rr.items()};compact={}
    data={}
    for k,x in tr.items():
        e=Z[k]-Z["raw"];data[k]={"max_delta_xe":float(max(abs(x[:,1]))),"end_delta_xe":float(x[-1,1]),"response":summarize(e)}
        compact["trace_"+k]=x;compact["sky_"+k]=Z[k];compact["response_"+k]=e
    compact["sky_raw"]=Z["raw"]
    matrix=np.array([[data[k]["response"]["joint_rms"] for k in ("oldtime_baseang","oldtime_highang")],[data[k]["response"]["joint_rms"] for k in ("newtime_baseang","newtime_highang")]])
    # allocation rows clock, cols angular; rename only.
    f=allocation(matrix);sep={"matrix":matrix.tolist(),"time":f["geometry"],"angular":f["source"],"interaction":f["interaction"],"total":f["total"]}
    contrasts={"time_baseang":rms(compact["response_newtime_baseang"]-compact["response_oldtime_baseang"]),"time_highang":rms(compact["response_newtime_highang"]-compact["response_oldtime_highang"]),"angular_oldtime":rms(compact["response_oldtime_highang"]-compact["response_oldtime_baseang"]),"angular_newtime":rms(compact["response_newtime_highang"]-compact["response_newtime_baseang"])}
    # This isolates finite numerical changes in source production, not a physical null subtraction.
    f=DOC/"C9_SOURCE_SEPARATION.npz";np.savez_compressed(f,**compact)
    write("C9_AUDIT.json",{"original_sky_audited":len(A)+len(p["early"]),"tables_audited":len(tbl),"native_visibility_audited":len(vis),"max_independent_abs":mx,"max_mass_balance":mb,"max_tangent_abs":mj,"source_generation_I":{"cases":data,"factorial":sep,"vector_contrasts":contrasts,"early_steps":[n0,n1],"additional_early_runs":er,"additional_sky_runs":rr,"tables":ts,"compact_sha256":sha(f)},"scope":"actual time vs angular source-generation ablation, common grid, fixed high transfer; no source convergence or physical null claim"})
    print("SOURCE_SEPARATION",json.dumps({"cases":data,"factorial":sep,"contrasts":contrasts}),flush=True)
if __name__=="__main__":main()
