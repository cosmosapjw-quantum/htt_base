"""Actual producer-conditioned finite sky responses and latest REI local response."""
import json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r145.common import *
from scripts.r145.campaign import load,key,rec_visibility,native_sky
from common.native_morphology_atlas import decode_signed_modes
def summarize(x):
    return {"joint_rms":rms(x),"TEB_rms":[rms(x[:,i]) for i in range(3)]}
def difference(x,y):return summarize(x-y)
def stable_mass_delta(base):
    d,near,_,m,dd,dn,_,_=base.T
    return m*np.expm1(-dn)+np.exp(-near-d-dn)*(-np.expm1(-dd))
def full():
    l,b,s=load();c=read("C7_SKIES.json");p=read("C6_PREPARE.json");assert c["success"]==c["planned"]==50
    assert sha(DOC/"C7_SKIES.npz")==c["compact_sha256"]
    with np.load(DOC/"C7_SKIES.npz",allow_pickle=False) as z:A={k:z[k+"_alm"][4:].copy() for k in c["runs"]}
    tables={k:table(s/r["path"]) for k,r in p["tables"].items()}
    for k,r in p["tables"].items():assert sha(s/r["path"])==r["sha256"]
    out={};arr={};vis={}
    # Every group is paired on the exact same input grid within that resolution.
    for g in ("I","VIIh"):
        for n in (800,1600):
            label=f"{g}_{n}";group={}
            for pol in ("raw","exclusive"):
                x={case:A[key(g,n,pol,case)] for case in CASES};d=signed(x);k0=key(g,n,pol,"ZERO");t=tables[k0]
                group[pol]={"base":summarize(x["ZERO"]),"signed":{k:summarize(v) for k,v in d.items()},"depth_response":{c0:c["runs"][key(g,n,pol,c0)]["depth"]-c["runs"][k0]["depth"] for c0 in CASES}}
                for k,v in d.items():arr[label+"_"+pol+"_"+k]=v
                for case in CASES:
                    k=key(g,n,pol,case);v=tables[k];np.testing.assert_array_equal(t[:,0],v[:,0])
                    dx=v[:,1]-t[:,1]
                    r,m=rec_visibility(s,b,l,t[:,0],t[:,1],dx,"full_"+k)
                    r["stable_finite_REI_mass_delta"]=float(stable_mass_delta(m)[t[:-1,0]>=JOIN].sum())
                    r["linearization_mass_L1"]=float(np.sum(abs(stable_mass_delta(m)-m[:,7])))
                    r["max_direct_dxe"]=float(max(abs(dx)))
                    vis[k]=r;arr["vis_"+k]=m
            raw={case:A[key(g,n,"raw",case)] for case in CASES};ex={case:A[key(g,n,"exclusive",case)] for case in CASES}
            xrec=ex["ZERO"]-raw["ZERO"];cross={case:(ex[case]-ex["ZERO"])-(raw[case]-raw["ZERO"]) for case in CASES}
            for case in CASES:
                assert np.linalg.norm((raw["ZERO"]+xrec+(raw[case]-raw["ZERO"])+cross[case])-ex[case])<=1e-15*max(1.,np.linalg.norm(ex[case]))
                arr[label+"_interaction_"+case]=cross[case]
            arr[label+"_REC"]=xrec
            leak=A[key(g,n,"carry","ZERO")]-ex["ZERO"];arr[label+"_carry"]=leak
            group["REC_at_ZERO"]=summarize(xrec);group["cross"]={k:summarize(v) for k,v in cross.items()};group["carry"]=summarize(leak)
            group["carry_depth"]=c["runs"][key(g,n,"carry","ZERO")]["depth"]-c["runs"][key(g,n,"exclusive","ZERO")]["depth"]
            if n==1600:
                w=A[key(g,n,"wide","ZERO")]-ex["ZERO"];arr[label+"_wide"]=w;group["seam_width_response"]=summarize(w)
                group["seam_depth"]=c["runs"][key(g,n,"wide","ZERO")]["depth"]-c["runs"][key(g,n,"exclusive","ZERO")]["depth"]
            out[label]=group
            print("FULL",label,"REC",group["REC_at_ZERO"],"REI",group["exclusive"]["signed"],"interaction",group["cross"]["SHEAR_PLUS"],"carry",group["carry"],"seam",group.get("seam_width_response"),flush=True)
    ref={}
    for g in ("I","VIIh"):
        z={}
        for pol in ("raw","exclusive"):
            a=key(g,800,pol,"ZERO");bb=key(g,1600,pol,"ZERO");z[pol]={"base_resolution_rms":rms(A[bb]-A[a])}
            for k in ("even","odd","even_half","odd_half","even_scaling_defect","odd_scaling_defect"):
                x=arr[f"{g}_800_{pol}_{k}"];y=arr[f"{g}_1600_{pol}_{k}"];gap=rms(y-x)
                z[pol][k]={"fine_rms":rms(y),"resolution_gap_rms":gap,"fine_over_gap":rms(y)/gap if gap>0 else None}
        for k in ("REC","carry","interaction_SHEAR_PLUS"):
            x=arr[f"{g}_800_{k}"];y=arr[f"{g}_1600_{k}"];gap=rms(y-x);z[k]={"fine_rms":rms(y),"resolution_gap_rms":gap,"fine_over_gap":rms(y)/gap if gap else None}
        ref[g]=z
        print("REFINEMENT",g,json.dumps(z),flush=True)
    flrw={}
    for n in (800,1600):
        a=A[key("FLRW",n,"raw","ZERO")];v=A[key("FLRW",n,"exclusive","ZERO")]
        flrw[str(n)]={"raw":summarize(a),"exclusive":summarize(v),"REC_response":difference(v,a)}
    return out,ref,flrw,vis,arr
def local():
    l,b,s=load();ov=s/"OVERLAP.npz";assert sha(ov)==l["current_REI_overlap_sha256"]
    with np.load(ov,allow_pickle=False) as z:
        a=z["a"].copy();eta=np.log(1601*a);loc=np.log(a/a[0]);loc[0]=0.
        data={k+"_"+c:z[f"a_x_HII_{k}_{c}"]+FHE*(z[f"a_x_HeII_{k}_{c}"]+2*z[f"a_x_HeIII_{k}_{c}"]) for k in ("T1","T2") for c in ("ZERO","PLUS")}
        time_contrast={}
        for k in ("T1","T2"):
            y={c:z[f"time_s_x_HII_{k}_{c}"]+FHE*(z[f"time_s_x_HeII_{k}_{c}"]+2*z[f"time_s_x_HeIII_{k}_{c}"]) for c in ("ZERO","PLUS")}
            time_contrast[k]=float(max(abs(y["PLUS"]-y["ZERO"])))
    vd={};arr={};d=s/"overlap_tables";d.mkdir(exist_ok=False)
    for k in ("T1","T2"):
        x=data[k+"_ZERO"];y=data[k+"_PLUS"];v,m=rec_visibility(s,b,l,eta,x,y-x,"overlap_"+k+"_ZERO")
        w,p=rec_visibility(s,b,l,eta,y,np.zeros_like(y),"overlap_"+k+"_PLUS")
        delta=stable_mass_delta(m)
        np.testing.assert_allclose(m[:,4],p[:,0]-m[:,0],rtol=2e-7,atol=2e-20)
        np.testing.assert_allclose(delta,p[:,3]-m[:,3],rtol=2e-6,atol=2e-20)
        vd[k]={"zero":v,"plus":w,"direct_depth_contrast":v["d_tau"],"subtracted_depth_contrast":w["tau"]-v["tau"],"last_collision_mass_contrast":float(delta.sum()),"linearization_L1":float(np.sum(abs(delta-m[:,7])))}
        arr["overlap_"+k+"_rec"]=m
        print("CURRENT_REI_NATIVE_REC",k,json.dumps(vd[k]),flush=True)
    for k,x in data.items():save_table(d/(k+".tsv"),np.c_[loc,x])
    # Controlled local BASS initial slice at a_lo; NOT a restart of the full sky.
    p=l["anchors"];u=eta[0];mr=p["omega_matter_emit"]*np.exp(-3*u);rad=p["omega_radiation_emit"]*np.exp(-4*u);lam=p["omega_lambda_emit"];h2=mr+rad+lam
    anchors={**p,"h_emit_s":float(p["h_emit_s"]*np.sqrt(h2)),"n_h_emit_m3":float(p["n_h_emit_m3"]*np.exp(-3*u)),"omega_lambda_emit":float(lam/h2),"dust_fraction":float(mr/(mr+rad)),"omega_matter_emit":float(mr/h2),"omega_radiation_emit":float(rad/h2),"z_emit":float(1/a[0]-1),"duration":float(loc[-1])}
    ll={**l,"anchors":anchors}
    specs=[(g,n,k) for g in ("I","VIIh") for n in (64,128) for k in data]
    def run(sp):
        g,n,k=sp;tag=f"overlap_{g}_{n}_{k}"
        return tag,native_sky(s,b,ll,g,n,d/(k+".tsv"),tag,False,duration=float(loc[-1]))
    with ThreadPoolExecutor(max_workers=3) as pool:rs=dict(pool.map(run,specs))
    alms={}
    for k,r in rs.items():
        if r["status"]!="validated_scoped":continue
        q=s/r["path"];a0,cl=decode_signed_modes((q/"los_modes.tsv").read_bytes(),8);alms[k]=a0[4:];arr[k+"_alm"]=a0;arr[k+"_cl"]=cl
    info={}
    for g in ("I","VIIh"):
        for n in (64,128):
            k0=f"overlap_{g}_{n}_"
            if not all(k0+k in alms for k in data):info[f"{g}_{n}"]={"status":"BLOCKED_EXECUTION"};continue
            a1=alms[k0+"T1_PLUS"]-alms[k0+"T1_ZERO"];a2=alms[k0+"T2_PLUS"]-alms[k0+"T2_ZERO"]
            arr[k0+"T1_response"]=a1;arr[k0+"T2_response"]=a2;arr[k0+"contrast"]=a2-a1
            info[f"{g}_{n}"]={"status":"validated_scoped","T1_pair":summarize(a1),"T2_pair":summarize(a2),"T2_minus_T1_pair":summarize(a2-a1),"depth_pair":{k:rs[k0+k+"_PLUS"]["depth"]-rs[k0+k+"_ZERO"]["depth"] for k in ("T1","T2")}}
    for g in ("I","VIIh"):
        if all(f"overlap_{g}_{n}_T2_response" in arr for n in (64,128)):
            info[g+"_refinement"]={k:rms(arr[f"overlap_{g}_128_{k}"]-arr[f"overlap_{g}_64_{k}"]) for k in ("T1_response","T2_response","contrast")}
    print("CURRENT_REI_BASS",json.dumps(info),flush=True)
    return {"common_a":a.tolist(),"domain_z":[float(1/a[0]-1),float(1/a[-1]-1)],"native_REC":vd,"fixed_time_yield_only":time_contrast,"local_anchors":anchors,"local_BASS":info,"runs":rs,"source_tables":{k:{"path":str((d/(k+".tsv")).relative_to(s)),"sha256":sha(d/(k+".tsv"))} for k in data},"scope":"latest exact producer overlap, shared FLRW clock REC and controlled local BASS initial state, no full-history splice or physical family identification"},arr
def main():
    a,b,c,d,arr=full();q,ar=local();arr.update(ar);p=DOC/"C8_RESPONSES.npz";np.savez_compressed(p,**arr)
    write("C8_ANALYSIS.json",{"full":a,"refinement":b,"FLRW_controls":c,"native_visibility":d,"latest_REI_application":q,"compact_sha256":sha(p),"scope":"finite deterministic native signed response, actual producer histories; no ensemble covariance, no extrapolation, no physical Pi/F/G_F"})
if __name__=="__main__":main()
