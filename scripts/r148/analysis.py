"""R148 finite real response operator and geometry-conditioned actual observables."""
from concurrent.futures import ThreadPoolExecutor
from scripts.r148.common import *
from scripts.r148.restore import load
from scripts.r146.native import run,arrays
from scripts.r145.campaign import rec_visibility
def main():
    l,b,s=load();p=read("C5_INPUTS.json");a=read("C6_ATLAS.json");c=read("C7_PROBES.json");A={};rs={**a["runs"],**c["runs"]}
    for stem,r in (("C6_ATLAS",a),("C7_PROBES",c)):
        f=DOC/(stem+".npz");assert sha(f)==r["compact_sha256"]
        with np.load(f,allow_pickle=False) as z:
            for k,v in r["runs"].items():
                if v["status"]=="validated_scoped":A[k]=z[k+"_alm"][4:].copy()
    assert sha(DOC/"C5_DIRECTIONS.npz")==p["compact_sha256"]
    z=np.load(DOC/"C5_DIRECTIONS.npz",allow_pickle=False);w=z["weights"]
    compact={};atlas={}
    def tag(g,k):return f"{g}_1600_high_{k}"
    def at(g,k):return A[tag(g,k)]
    pts={q["name"]:q for q in json.loads((R120/"SCAN_PLAN.json").read_text())["points"]}
    for g in CHARTS:
        keys=[tag(g,k) for k in ("raw","REC_full","REI_full")]
        if not all(k in A for k in keys):atlas[g]={"status":"BLOCKED_EXECUTION"};continue
        x=at(g,"raw");q=rs[keys[0]];dg=np.genfromtxt(s/q["path"]/"diagnostics.tsv",names=True);bt=np.c_[dg["host_beta_x"],dg["host_beta_y"],dg["host_beta_z"]];r={"status":"validated_scoped","baseline":summarize(x),"initial_geometry":q["initial_geometry"],"host_beta_initial":bt[0].tolist(),"host_beta_final":bt[-1].tolist(),"host_beta_max":float(np.linalg.norm(bt,axis=1).max()),"raw_proper_depth":q["depth"],"chart":pts[g]}
        for phase in PHASES:
            d=at(g,phase+"_full")-x;compact[g+"_"+phase+"_response"]=d;dt=rs[tag(g,phase+"_full")]["depth"]-q["depth"]
            r[phase]={**summarize(d),"byell_TEB":byell(d),"per_reference_depth":rms(d)/abs(p["projection"][phase]["target_depth"]),"relative_to_baseline":rms(d)/rms(x) if rms(x) else None,"native_scalar_depth_delta":dt}
            alpha=float(np.vdot(x,d).real/np.vdot(x,x).real)
            orth=d-alpha*x
            r[phase]["baseline_amplitude_projection"]={"signed_coefficient":alpha,"orthogonal_RMS":rms(orth),"orthogonal_fraction":rms(orth)/rms(d),"cosine":float(np.vdot(x,d).real/(np.linalg.norm(x)*np.linalg.norm(d)))}
            compact[g+"_"+phase+"_amplitude_orthogonal"]=orth
            if tag(g,phase+"_shape") in A:
                d=at(g,phase+"_shape")-x;compact[g+"_"+phase+"_shape"]=d;r[phase]["shape"]=summarize(d)
        atlas[g]=r
        print("ATLAS",g,r["REC"]["joint_rms"],r["REI"]["joint_rms"],r["baseline"]["joint_rms"],r["host_beta_max"],flush=True)
    local_deriv={}
    if atlas["VIh"]["status"]=="validated_scoped":
        for ax in AXES:
            minus=f"VIh_{ax}_04_minus";plus=f"VIh_{ax}_04_plus";mid=atlas["VIh"]
            if not all(atlas[k]["status"]=="validated_scoped" for k in (minus,plus)):continue
            o={}
            for ph in PHASES:
                x=compact["VIh_"+ph+"_response"];m=compact[minus+"_"+ph+"_response"];q=compact[plus+"_"+ph+"_response"]
                o[ph]={"log_norm_slope":float((np.log(rms(q))-np.log(rms(m)))/.08),"vector_derivative_rms":rms((q-m)/.08),"relative_centered_curvature":rms(q+m-2*x)/rms(x),"minus_over_base":rms(m)/rms(x),"plus_over_base":rms(q)/rms(x)}
                compact[ax+"_"+ph+"_chart_derivative"]=(q-m)/.08
            local_deriv[ax]=o
    kernels={};preds={}
    for g in GEOS:
        if tag(g,"raw") not in A:continue
        x=at(g,"raw");kernels[g]={};preds[g]={}
        for phase in PHASES:
            eps=z[phase+"_eps"];G=z[phase+"_gram"]
            if not all(tag(g,f"{phase}_{j}_{sign}") in A for j in range(len(eps)) for sign in ("plus","minus")):kernels[g][phase]={"status":"BLOCKED_EXECUTION"};continue
            cols=[];mid=[];dt=[]
            for j,e in enumerate(eps):
                plus=f"{phase}_{j}_plus";minus=f"{phase}_{j}_minus";P=at(g,plus);N=at(g,minus)
                m=(P-N)/(2*e);cols.append(m);d=(P+N)/2-x
                mid.append(rms(d));dt.append((rs[tag(g,plus)]["depth"]-rs[tag(g,minus)]["depth"])/(2*e))
            M=np.stack(cols,axis=-1);sv=kernel_svd(M,G);compact[g+"_"+phase+"_M"]=M
            K={"status":"validated_scoped","singular_values":sv.tolist(),"column_RMS_per_depth":[rms(m) for m in cols],"column_TEB":[summarize(m)["TEB_rms"] for m in cols],"column_midpoint_even_RMS":mid,"native_depth_derivative":dt,"probe_amplitudes":eps.tolist(),"rank_at_relative_1e-3":int(np.count_nonzero(sv>sv[0]*1e-3)),"rank_at_relative_1e-5":int(np.count_nonzero(sv>sv[0]*1e-5))}
            if g=="VIh":
                j=2;e=eps[j];pp=f"{phase}_{j}_half_plus";nn=f"{phase}_{j}_half_minus"
                if all(tag(g,k) in A for k in (pp,nn)):
                    h=(at(g,pp)-at(g,nn))/e
                    K["half_amplitude"]={"index":j,"relative_column_change":rms(h-M[:,:,j])/rms(M[:,:,j]),"half_midpoint_even_RMS":rms((at(g,pp)+at(g,nn))/2-x),"full_midpoint_even_RMS":mid[j]}
            kernels[g][phase]=K
            for held in (phase,*(("VIh",) if phase=="REC" else ())):
                actual=held+"_actual" if held=="VIh" else held+"_full";proj=held+"_projected"
                if not all(tag(g,k) in A for k in (actual,proj)):preds[g][held]={"status":"BLOCKED_EXECUTION"};continue
                da=at(g,actual)-x;dp=at(g,proj)-x;pred=np.einsum("ijk,k->ij",M,z[held+"_coeff"]);err=da-pred;basis_err=da-dp;linear_err=dp-pred
                np.testing.assert_allclose(err,basis_err+linear_err,rtol=1e-13,atol=1e-24)
                for k,y in (("actual",da),("projected",dp),("prediction",pred),("basis_error",basis_err),("linear_error",linear_err),("total_error",err)):compact[g+"_"+held+"_"+k]=y
                denom=rms(da)
                preds[g][held]={"status":"validated_scoped","actual":summarize(da),"projected":summarize(dp),"prediction":summarize(pred),"relative_total_error":rms(err)/denom,"relative_basis_error":rms(basis_err)/denom,"relative_linear_error":rms(linear_err)/denom,"projected_vs_prediction_rel":rms(linear_err)/rms(dp),"actual_byell":byell(da),"prediction_byell":byell(pred),"actual_native_depth_delta":rs[tag(g,actual)]["depth"]-rs[tag(g,"raw")]["depth"],"projected_native_depth_delta":rs[tag(g,proj)]["depth"]-rs[tag(g,"raw")]["depth"],"predicted_native_depth_delta":float(np.dot(dt,z[held+"_coeff"]))}
                print("HELD_OUT",g,held,json.dumps({k:v for k,v in preds[g][held].items() if k.startswith("relative") or k in ("actual","prediction","projected_vs_prediction_rel")}),flush=True)
            print("KERNEL",g,phase,json.dumps({"sv":K["singular_values"],"column":K["column_RMS_per_depth"],"half":K.get("half_amplitude")}),flush=True)
    z.close()
    # Recheck exact prior base outputs for each tested arm (same input and native bytes).
    parity={}
    with np.load(P147/"C6_MAIN.npz",allow_pickle=False) as old:
        for g in GEOS:
            for k in ("raw","REC_full","REI_full","REC_shape","REI_shape"):
                name=tag(g,k)
                if name not in A:continue
                parity[g+"_"+k]=bool(np.array_equal(A[name],old[f"{g}_1600_{k}_alm"][4:]));assert parity[g+"_"+k]
    # Latest C4AF actual source overlap verified against committed producer statistics and exact hashes.
    assert sha(s/"OVERLAP.npz")==l["overlap_sha256"] and sha(s/"OVERLAP.json")==l["overlap_json_sha256"]
    oj=json.loads((s/"OVERLAP.json").read_text())
    with np.load(s/"OVERLAP.npz",allow_pickle=False) as zz:
        aa=zz["a"].copy();eta=np.log(1601*aa);loc=np.log(aa/aa[0]);loc[0]=0.;stat={}
        for row in oj["rows"]:
            cl=row["clock"];grid=zz[cl];assert len(grid)==row["samples"] and np.all(np.diff(grid)>0)
            np.testing.assert_allclose([grid[0],grid[-1]],[row["lo"],row["hi"]],rtol=3e-15)
            for field in row["observables"]:
                k0=f"{cl}_{field}_"
                if k0+"D12" not in zz:continue
                d=(zz[k0+"T2_PLUS"]-zz[k0+"T2_ZERO"])-(zz[k0+"T1_PLUS"]-zz[k0+"T1_ZERO"])
                np.testing.assert_array_equal(d,zz[k0+"D12"]);v=float(max(abs(d)));np.testing.assert_allclose(v,row["observables"][field]["max_abs_D12"],rtol=3e-15,atol=1e-30);stat[cl+"_"+field]=v
        data={k+"_"+c:zz[f"a_x_HII_{k}_{c}"]+FHE*(zz[f"a_x_HeII_{k}_{c}"]+2*zz[f"a_x_HeIII_{k}_{c}"]) for k in ("T1","T2") for c in ("ZERO","PLUS")}
    dd=s/"overlap_tables";dd.mkdir();lv={}
    for k,x in data.items():save_table(dd/(k+".tsv"),np.c_[loc,x])
    for k in ("T1","T2"):
        x,y=data[k+"_ZERO"],data[k+"_PLUS"];r,m=rec_visibility(s,b,l,eta,x,y-x,"current_"+k+"_ZERO");q,n=rec_visibility(s,b,l,eta,y,np.zeros_like(y),"current_"+k+"_PLUS")
        fd=stable_mass_delta(m);np.testing.assert_allclose(fd,n[:,3]-m[:,3],rtol=2e-6,atol=2e-20)
        lv[k]={"zero":r,"plus":q,"direct_d_tau":r["d_tau"],"finite_d_mass":float(fd.sum()),"linearization_L1":float(np.sum(abs(fd-m[:,7])))}
        compact["overlap_"+k+"_vis"]=m
    p0=l["anchors"];x=eta[0];mr=p0["omega_matter_emit"]*np.exp(-3*x);rad=p0["omega_radiation_emit"]*np.exp(-4*x);lam=p0["omega_lambda_emit"];h2=mr+rad+lam
    anchor={**p0,"h_emit_s":float(p0["h_emit_s"]*np.sqrt(h2)),"n_h_emit_m3":float(p0["n_h_emit_m3"]*np.exp(-3*x)),"omega_lambda_emit":float(lam/h2),"dust_fraction":float(mr/(mr+rad)),"omega_matter_emit":float(mr/h2),"omega_radiation_emit":float(rad/h2),"z_emit":float(1/aa[0]-1),"duration":float(loc[-1])}
    ll={**l,"anchors":anchor}
    def call(q):
        g,n,k=q;tag=f"local_{g}_{n}_{k}";return tag,run(s,b,ll,g,n,dd/(k+".tsv"),tag,"high",duration=float(loc[-1]))
    with ThreadPoolExecutor(max_workers=4) as pool:lr=dict(pool.map(call,[(g,n,k) for g in GEOS for n in (128,256) for k in data]))
    for k,r in lr.items():
        if r["status"]!="validated_scoped":continue
        x,cl=arrays(s,r);compact[k+"_alm"]=x;compact[k+"_cl"]=cl
    local={}
    for g in GEOS:
        for n in (128,256):
            if not all(f"local_{g}_{n}_{k}_alm" in compact for k in data):continue
            for k in ("T1","T2"):compact[f"local_{g}_{n}_{k}_response"]=compact[f"local_{g}_{n}_{k}_PLUS_alm"][4:]-compact[f"local_{g}_{n}_{k}_ZERO_alm"][4:]
            compact[f"local_{g}_{n}_contrast"]=compact[f"local_{g}_{n}_T2_response"]-compact[f"local_{g}_{n}_T1_response"]
        local[g]={k:{"fine":summarize(compact[f"local_{g}_256_{k}"]),"drift":rms(compact[f"local_{g}_256_{k}"]-compact[f"local_{g}_128_{k}"])} for k in ("T1_response","T2_response","contrast") if f"local_{g}_256_{k}" in compact and f"local_{g}_128_{k}" in compact}
    f=DOC/"C8_RESPONSES.npz";np.savez_compressed(f,**compact)
    write("C8_ANALYSIS.json",{"atlas":atlas,"chart_derivatives":local_deriv,"kernels":kernels,"held_out":preds,"R147_exact_parity":parity,"latest_C4AF":{"domain_z":[float(1/aa[0]-1),float(1/aa[-1]-1)],"reported_statistics_checked":stat,"native_REC":lv,"local_BASS":local,"local_anchors":anchor,"runs":lr,"source_tables":{k:{"path":str((dd/(k+".tsv")).relative_to(s)),"sha256":sha(dd/(k+".tsv"))} for k in data}},"compact_sha256":sha(f),"scope":"finite deterministic geometry-conditioned response; source projection errors distinguished from linearization; no physical covariance/Fisher"})
    print("CHART_DERIVATIVES",json.dumps(local_deriv),flush=True);print("LATEST",json.dumps({"depth":{k:v["direct_d_tau"] for k,v in lv.items()},"local":local}),flush=True)
if __name__=="__main__":main()

