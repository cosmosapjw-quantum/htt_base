"""R146 physical interpretation from crossed native skies and latest REI overlap."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r146.common import *
from scripts.r146.restore import load
from scripts.r146.native import run,arrays,LEVELS
from scripts.r145.campaign import rec_visibility
def main():
    l,b,s=load();c=read("C6_ANGULAR.json");d=read("C7_CROSSED.json");p=read("C5_INPUTS.json");assert c["success"]==c["planned"]==24 and d["success"]==d["planned"]==22
    A={}
    for stem,info in (("C6_ANGULAR",c),("C7_CROSSED",d)):
        f=DOC/(stem+".npz");assert sha(f)==info["compact_sha256"]
        with np.load(f,allow_pickle=False) as z:
            for k in info["runs"]:A[k]=z[k+"_alm"][4:].copy()
    def a(gen,lev,n,g,h,c="ZERO"):return A[f"{gen}_{lev}_{n}_{g}_{h}_{c}"]
    def D(gen,lev,n,g,h):return a(gen,lev,n,g,h)-a(gen,lev,n,g,"raw")
    fact={};compact={}
    for gen,lev in (("old","base"),("old","high"),("new","high")):
        k=gen+"_"+lev;v=np.array([[rms(D(gen,lev,1600,g,h)) for h in GEOS] for g in GEOS])
        cc=np.array([[summarize(D(gen,lev,1600,g,h))["TEB_rms"] for h in GEOS] for g in GEOS])
        at=allocation(v);assert abs(at["geometry"]+at["source"]-at["total"])<1e-24
        fact[k]={"matrix":v.tolist(),"TEB":cc.tolist(),"allocation_rms":at,"allocation_rms_squared":allocation(v*v),"source_fraction":at["source"]/at["total"],"source_transfer_ratio":[float(v[1,j]/v[0,j]) for j in range(2)]}
        for g in GEOS:
            for h in GEOS:compact[k+"_"+g+"_"+h+"_REC"]=D(gen,lev,1600,g,h)
        print("FACTORIAL",k,v.tolist(),at,flush=True)
    angular={};signedout={};generation={}
    for g in GEOS:
        angular[g]={}
        for low,hi in zip(("base","los","quad"),("los","quad","high")):
            angular[g][low+"_"+hi]={"base_sky_drift":rms(a("old",hi,1600,g,"raw")-a("old",low,1600,g,"raw")),"REC_response_drift":rms(D("old",hi,1600,g,g)-D("old",low,1600,g,g))}
        generation[g]={h:{"old":summarize(D("old","high",1600,g,h)),"new":summarize(D("new","high",1600,g,h)),"source_generation_drift":rms(D("new","high",1600,g,h)-D("old","high",1600,g,h))} for h in GEOS}
        generation[g]["fixed_new_time_drift"]=rms(D("new","high",3200,g,g)-D("new","high",1600,g,g))
        for gen,lev,n in (("old","base",1600),("old","high",1600),("new","high",1600),("new","high",3200)):
            k=f"{g}_{gen}_{lev}_{n}";z=a(gen,lev,n,g,g);plus=a(gen,lev,n,g,g,"SHEAR_PLUS");minus=a(gen,lev,n,g,g,"SHEAR_MINUS")
            e=((plus-z)+(minus-z))/2;o=(plus-minus)/2
            compact[k+"_even"]=e;compact[k+"_odd"]=o
            signedout[k]={"even":summarize(e),"odd":summarize(o)}
        for k1,k2 in (("old_base_1600","old_high_1600"),("old_high_1600","new_high_1600"),("new_high_1600","new_high_3200")):
            signedout[g+"_"+k1+"_to_"+k2]={k:rms(compact[g+"_"+k2+"_"+k]-compact[g+"_"+k1+"_"+k]) for k in ("even","odd")}
    # Exact native baseline replay. Input is byte-identical R145 source.
    with np.load(P/"C7_SKIES.npz",allow_pickle=False) as z:
        for g in GEOS:
            for h in ("raw",g):
                key=f"{g}_1600_{'raw' if h=='raw' else 'exclusive'}_ZERO_alm"
                np.testing.assert_array_equal(a("old","base",1600,g,h),z[key][4:])
    vis={};tbl={k:table(s/r["path"]) for k,r in p["tables"].items()}
    for gen in ("old","new"):
        z=tbl[gen+"_raw_ZERO"]
        for h in GEOS:
            x=tbl[f"{gen}_{h}_ZERO"];np.testing.assert_array_equal(z[:,0],x[:,0])
            v,m=rec_visibility(s,b,l,z[:,0],z[:,1],x[:,1]-z[:,1],"rec_source_"+gen+"_"+h)
            v["finite_delta_mass_L1"]=float(np.sum(abs(stable_mass_delta(m))))
            v["linearization_L1"]=float(np.sum(abs(stable_mass_delta(m)-m[:,7])))
            vis[gen+"_"+h]=v;compact["vis_"+gen+"_"+h]=m
            for cc in ("SHEAR_PLUS","SHEAR_MINUS"):
                y=tbl[f"{gen}_{h}_{cc}"];np.testing.assert_array_equal(x[:,0],y[:,0])
                v,m=rec_visibility(s,b,l,x[:,0],x[:,1],y[:,1]-x[:,1],f"rei_source_{gen}_{h}_{cc}")
                v["finite_delta_mass_L1"]=float(np.sum(abs(stable_mass_delta(m))))
                v["linearization_L1"]=float(np.sum(abs(stable_mass_delta(m)-m[:,7])))
                vis[gen+"_"+h+"_"+cc]=v;compact["vis_"+gen+"_"+h+"_"+cc]=m
    # Current C4AD exact overlap, not a splice into full donor.
    assert sha(s/"OVERLAP.npz")==l["overlap_sha256"]
    with np.load(s/"OVERLAP.npz",allow_pickle=False) as z:
        u=z["a"].copy();eta=np.log(1601*u);loc=np.log(u/u[0]);loc[0]=0.
        data={k+"_"+c:z[f"a_x_HII_{k}_{c}"]+FHE*(z[f"a_x_HeII_{k}_{c}"]+2*z[f"a_x_HeIII_{k}_{c}"]) for k in ("T1","T2") for c in ("ZERO","PLUS")}
        time={}
        for k in ("T1","T2"):
            x={c:z[f"time_s_x_HII_{k}_{c}"]+FHE*(z[f"time_s_x_HeII_{k}_{c}"]+2*z[f"time_s_x_HeIII_{k}_{c}"]) for c in ("ZERO","PLUS")}
            time[k]=float(max(abs(x["PLUS"]-x["ZERO"])))
    localvis={};dd=s/"overlap_tables";dd.mkdir()
    for k,x in data.items():save_table(dd/(k+".tsv"),np.c_[loc,x])
    for k in ("T1","T2"):
        x=data[k+"_ZERO"];y=data[k+"_PLUS"];r,m=rec_visibility(s,b,l,eta,x,y-x,"current_"+k+"_ZERO")
        q,n=rec_visibility(s,b,l,eta,y,np.zeros_like(y),"current_"+k+"_PLUS")
        fd=stable_mass_delta(m);np.testing.assert_allclose(fd,n[:,3]-m[:,3],rtol=2e-6,atol=2e-20)
        localvis[k]={"zero":r,"plus":q,"direct_d_tau":r["d_tau"],"finite_d_mass":float(fd.sum()),"linearization_L1":float(np.sum(abs(fd-m[:,7])))}
        compact["overlap_"+k+"_vis"]=m
    aa=l["anchors"];x=eta[0];mr=aa["omega_matter_emit"]*np.exp(-3*x);rad=aa["omega_radiation_emit"]*np.exp(-4*x);lam=aa["omega_lambda_emit"];h2=mr+rad+lam
    anchor={**aa,"h_emit_s":float(aa["h_emit_s"]*np.sqrt(h2)),"n_h_emit_m3":float(aa["n_h_emit_m3"]*np.exp(-3*x)),"omega_lambda_emit":float(lam/h2),"dust_fraction":float(mr/(mr+rad)),"omega_matter_emit":float(mr/h2),"omega_radiation_emit":float(rad/h2),"z_emit":float(1/u[0]-1),"duration":float(loc[-1])}
    ll={**l,"anchors":anchor}
    def call(q):
        g,n,k=q;tag=f"local_{g}_{n}_{k}";return tag,run(s,b,ll,g,n,dd/(k+".tsv"),tag,"high",duration=float(loc[-1]))
    with ThreadPoolExecutor(max_workers=3) as pool:runs=dict(pool.map(call,[(g,n,k) for g in GEOS for n in (128,256) for k in data]))
    assert all(r["status"]=="validated_scoped" for r in runs.values())
    for k,r in runs.items():
        x,cl=arrays(s,r);compact[k+"_alm"]=x;compact[k+"_cl"]=cl
    local={}
    for g in GEOS:
        for n in (128,256):
            for k in ("T1","T2"):
                z=compact[f"local_{g}_{n}_{k}_PLUS_alm"][4:]-compact[f"local_{g}_{n}_{k}_ZERO_alm"][4:]
                compact[f"local_{g}_{n}_{k}_response"]=z
            v=compact[f"local_{g}_{n}_T2_response"]-compact[f"local_{g}_{n}_T1_response"];compact[f"local_{g}_{n}_contrast"]=v
        local[g]={k:{"fine":summarize(compact[f"local_{g}_256_{k}"]),"drift":rms(compact[f"local_{g}_256_{k}"]-compact[f"local_{g}_128_{k}"])} for k in ("T1_response","T2_response","contrast")}
    f=DOC/"C8_RESPONSES.npz";np.savez_compressed(f,**compact)
    write("C8_ANALYSIS.json",{"factorial":fact,"angular":angular,"generation":generation,"signed":signedout,"native_visibility":vis,"latest_C4AD":{"domain_z":[float(1/u[0]-1),float(1/u[-1]-1)],"native_REC":localvis,"fixed_time_yield_only":time,"local_BASS":local,"local_anchors":anchor,"runs":runs,"source_tables":{k:{"path":str((dd/(k+".tsv")).relative_to(s)),"sha256":sha(dd/(k+".tsv"))} for k in data}},"prior_base_exact":True,"compact_sha256":sha(f),"scope":"conditional source attribution and fixed-angular paired response; newest C4AD partial input only on local exact domain"})
    print("ANGULAR",json.dumps(angular),flush=True);print("GENERATION",json.dumps(generation),flush=True);print("SIGNED",json.dumps(signedout),flush=True);print("LATEST",json.dumps({"vis":{k:{"d_tau":v["direct_d_tau"],"finite_d_mass":v["finite_d_mass"]} for k,v in localvis.items()},"local":local}),flush=True)
if __name__=="__main__":main()
