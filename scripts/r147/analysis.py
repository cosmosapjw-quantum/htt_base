"""R147 finite response allocation and latest C4AE actual partial application."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r147.common import *
from scripts.r147.restore import load
from scripts.r146.native import run,arrays
from scripts.r145.campaign import rec_visibility
def main():
    l,b,s=load();p=read("C5_INPUTS.json");vis=read("C6_VISIBILITY.json")["runs"];c=read("C6_MAIN.json");d=read("C7_REFINE.json");rs={**c["runs"],**d["runs"]};A={}
    for stem,r in (("C6_MAIN",c),("C7_REFINE",d)):
        f=DOC/(stem+".npz");assert sha(f)==r["compact_sha256"]
        with np.load(f,allow_pickle=False) as z:
            for k in r["runs"]:
                if r["runs"][k]["status"]=="validated_scoped":A[k]=z[k+"_alm"][4:].copy()
    out={};compact={}
    for g,n in [(g,1600) for g in GEOS]+[(g,3200) for g in ("I","VIIh")]:
        label=f"{g}_{n}";out[label]={}
        def a(k):return A[label+"_"+k]
        for k in ("REC","REI",* (("REC_alt","REI_alt") if g=="VIIh" else ())):
            phase=k.split("_")[0];keys=["raw",k+"_depth",k+"_shape",phase+"_full"]
            if not all(label+"_"+t in A for t in keys):out[label][k]={"status":"BLOCKED_EXECUTION"};continue
            vals,cos=response(*[a(t) for t in keys])
            for t,x in vals.items():compact[label+"_"+k+"_"+t]=x
            o={t:{**summarize(x),"byell_TEB":byell(x)} for t,x in vals.items()}
            o["cos_allocated"]=cos;o["shape_over_full"]=rms(vals["shape"])/rms(vals["full"]) if rms(vals["full"]) else None
            o["proper_depth_changes"]={t:rs[label+"_"+t]["depth"]-rs[label+"_raw"]["depth"] for t in keys[1:]}
            o["proper_depth_full_minus_depth"]=rs[label+"_"+phase+"_full"]["depth"]-rs[label+"_"+k+"_depth"]["depth"]
            o["status"]="validated_scoped";out[label][k]=o
            print("RESPONSE",label,k,"full",o["full"]["joint_rms"],"depth",o["depth"]["joint_rms"],"shape",o["shape"]["joint_rms"],"interaction",o["interaction"]["joint_rms"],"cos",cos,"proper_depth_diff",o["proper_depth_full_minus_depth"],flush=True)
    ref={}
    for g in ("I","VIIh"):
        ref[g]={}
        for phase in ("REC","REI",*(("REC_alt","REI_alt") if g=="VIIh" else ())):
            ref[g][phase]={}
            for k in ("depth","shape","full","interaction","equal_depth_pair"):
                a=f"{g}_1600_{phase}_{k}";b0=f"{g}_3200_{phase}_{k}"
                if a in compact and b0 in compact:ref[g][phase][k]={"fine":rms(compact[b0]),"drift":rms(compact[b0]-compact[a])}
    own={};null={};even={}
    for g in ("V","VIh"):
        a=f"{g}_1600_own_raw";b0=f"{g}_1600_own_REC"
        own[g]={"status":"validated_scoped","response":summarize(A[b0]-A[a]),"actual_delta_xe_max":p["early"][g]["REC_delta_max"]} if a in A and b0 in A else {"status":"BLOCKED_PREREQUISITE"}
    for g,n in (("I",1600),("I",3200),("FLRW",1600)):
        label=f"{g}_{n}";z=A[label+"_raw"];null[label]={k:summarize(A[label+"_"+k]-z) for k in ("I_actual","FLRW_trace","I_minus_FLRW") if label+"_"+k in A}
        if g=="I":
            null[label]["I_actual_minus_FLRW_sky"]=summarize(A[label+"_I_actual"]-A[label+"_FLRW_trace"])
    for g in ("I","VIIh"):
        label=f"{g}_1600";z=A[label+"_raw"];pl=A[label+"_REI_PLUS"];mi=A[label+"_REI_MINUS"]
        ev=((pl-z)+(mi-z))/2;od=(pl-mi)/2;mean=A[label+"_REI_full"]-z
        even[g]={"actual_even_sky":summarize(ev),"actual_odd_sky":summarize(od),"mean_yield_vs_even_sky":summarize(mean-ev)}
        compact[g+"_actual_even"]=ev;compact[g+"_actual_odd"]=od
    parity={}
    with np.load(P146/"C7_CROSSED.npz",allow_pickle=False) as z:
        for g in ("I","VIIh"):
            for k,h in (("raw","raw"),("REC_full","VIIh")):
                k0=f"new_high_1600_{g}_{h}_ZERO_alm"
                assert k0 in z
                parity[g+"_"+k]=bool(np.array_equal(A[f"{g}_1600_{k}"],z[k0][4:]));assert parity[g+"_"+k]
    # Verify current C4AE partial source arrays against reported source statistics;
    # source is in-progress C7, not a producer scientific admission.
    assert sha(s/"OVERLAP.npz")==l["overlap_sha256"] and sha(s/"OVERLAP.json")==l["overlap_json_sha256"] and sha(s/"RUN.json")==l["run_sha256"]
    oj=json.loads((s/"OVERLAP.json").read_text());rj=json.loads((s/"RUN.json").read_text())
    for r in rj["rows"]:
        ss=r["summary"];assert ss["scientific_endpoint_reached"] is False and ss["delta_counts"]["accepted"]==65536
    with np.load(s/"OVERLAP.npz",allow_pickle=False) as z:
        u=z["a"].copy();eta=np.log(1601*u);loc=np.log(u/u[0]);loc[0]=0.
        fields=("x_HII","x_HeII","x_HeIII","temperature_K","photon_n_per_H","photon_u_eV_per_H")
        stat={}
        for row in oj["rows"]:
            cl=row["clock"];grid=z[cl];assert len(grid)==row["samples"] and np.all(np.diff(grid)>0)
            np.testing.assert_allclose([grid[0],grid[-1]],[row["lo"],row["hi"]],rtol=3e-15)
            for field in fields:
                v={k+"_"+c:z[f"{cl}_{field}_{k}_{c}"] for k in ("T1","T2") for c in ("ZERO","PLUS")}
                dd=(v["T2_PLUS"]-v["T2_ZERO"])-(v["T1_PLUS"]-v["T1_ZERO"])
                np.testing.assert_array_equal(dd,z[f"{cl}_{field}_D12"])
                x=float(max(abs(dd)));np.testing.assert_allclose(x,row["observables"][field]["max_abs_D12"],rtol=3e-15,atol=1e-30);stat[cl+"_"+field]=x
        data={k+"_"+c:z[f"a_x_HII_{k}_{c}"]+FHE*(z[f"a_x_HeII_{k}_{c}"]+2*z[f"a_x_HeIII_{k}_{c}"]) for k in ("T1","T2") for c in ("ZERO","PLUS")}
    dd=s/"overlap_tables";dd.mkdir();localvis={}
    for k,x in data.items():save_table(dd/(k+".tsv"),np.c_[loc,x])
    for k in ("T1","T2"):
        x,y=data[k+"_ZERO"],data[k+"_PLUS"];r,m=rec_visibility(s,b,l,eta,x,y-x,"current_"+k+"_ZERO");q,n=rec_visibility(s,b,l,eta,y,np.zeros_like(y),"current_"+k+"_PLUS")
        fd=stable_mass_delta(m);np.testing.assert_allclose(fd,n[:,3]-m[:,3],rtol=2e-6,atol=2e-20)
        localvis[k]={"zero":r,"plus":q,"direct_d_tau":r["d_tau"],"finite_d_mass":float(fd.sum()),"linearization_L1":float(np.sum(abs(fd-m[:,7])))}
        compact["overlap_"+k+"_vis"]=m
    aa=l["anchors"];x=eta[0];mr=aa["omega_matter_emit"]*np.exp(-3*x);rad=aa["omega_radiation_emit"]*np.exp(-4*x);lam=aa["omega_lambda_emit"];h2=mr+rad+lam
    anchor={**aa,"h_emit_s":float(aa["h_emit_s"]*np.sqrt(h2)),"n_h_emit_m3":float(aa["n_h_emit_m3"]*np.exp(-3*x)),"omega_lambda_emit":float(lam/h2),"dust_fraction":float(mr/(mr+rad)),"omega_matter_emit":float(mr/h2),"omega_radiation_emit":float(rad/h2),"z_emit":float(1/u[0]-1),"duration":float(loc[-1])}
    ll={**l,"anchors":anchor}
    def call(q):
        g,n,k=q;tag=f"local_{g}_{n}_{k}";return tag,run(s,b,ll,g,n,dd/(k+".tsv"),tag,"high",duration=float(loc[-1]))
    with ThreadPoolExecutor(max_workers=3) as pool:lr=dict(pool.map(call,[(g,n,k) for g in ("I","VIIh") for n in (128,256) for k in data]))
    for k,r in lr.items():
        if r["status"]!="validated_scoped":continue
        x,cl=arrays(s,r);compact[k+"_alm"]=x;compact[k+"_cl"]=cl
    local={}
    for g in ("I","VIIh"):
        for n in (128,256):
            if not all(f"local_{g}_{n}_{k}_alm" in compact for k in data):continue
            for k in ("T1","T2"):
                z=compact[f"local_{g}_{n}_{k}_PLUS_alm"][4:]-compact[f"local_{g}_{n}_{k}_ZERO_alm"][4:]
                compact[f"local_{g}_{n}_{k}_response"]=z
            compact[f"local_{g}_{n}_contrast"]=compact[f"local_{g}_{n}_T2_response"]-compact[f"local_{g}_{n}_T1_response"]
        local[g]={k:{"fine":summarize(compact[f"local_{g}_256_{k}"]),"drift":rms(compact[f"local_{g}_256_{k}"]-compact[f"local_{g}_128_{k}"])} for k in ("T1_response","T2_response","contrast") if f"local_{g}_256_{k}" in compact and f"local_{g}_128_{k}" in compact}
    f=DOC/"C8_RESPONSES.npz";np.savez_compressed(f,**compact)
    write("C8_ANALYSIS.json",{"responses":out,"refinement":ref,"own_sources":own,"I_null_controls":null,"even_vs_mean_yield":even,"R146_exact_parity":parity,"latest_C4AE":{"domain_z":[float(1/u[0]-1),float(1/u[-1]-1)],"reported_statistics_checked":stat,"source_scope":"exact committed C7 partial overlap, no producer C9 admission assumed","native_REC":localvis,"local_BASS":local,"local_anchors":anchor,"runs":lr,"source_tables":{k:{"path":str((dd/(k+".tsv")).relative_to(s)),"sha256":sha(dd/(k+".tsv"))} for k in data}},"compact_sha256":sha(f),"scope":"conditional deterministic z4 sky, same reference depth not automatically same actual BASS proper depth"})
    print("REFINEMENT",json.dumps(ref),flush=True);print("OWN_NULL_EVEN",json.dumps({"own":own,"null":null,"even":even}),flush=True);print("LATEST",json.dumps({"native":{k:v["direct_d_tau"] for k,v in localvis.items()},"local":local}),flush=True)
if __name__=="__main__":main()

