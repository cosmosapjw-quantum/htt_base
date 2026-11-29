"""R143 independent evidence audit and bounded follow-up of C8."""
import json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r143.native import load,read,arrays,endpoint,CASES
from scripts.r143.campaign import execute,paired,key
from scripts.r143.build import DOC
from scripts.r142.oracle import validate
from scripts.r140.campaign import constants,get_output,scalar
from scripts.r140.oracle import scale,sub,norm
from scripts.r139.oracle import moments
from scripts.r137.run_restart import FHE
from scripts.r134.owner_sources import shafile
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def extra():
    l,b,s=load();ext=s/"extension";ext.mkdir();spec=[]
    for ep in ("early","late"):
        for n in (512,1024,2048):spec.append((key(ep,"slab",n),"ZERO_"+ep,"slab","g4",n,2))
        for n in (512,1024):spec.append((key(ep,"age",n),"ZERO_"+ep,"age","g4",n,2))
    with ThreadPoolExecutor(max_workers=2) as p:
        j=p.submit(execute,spec,l,b["builds"],ext,"fine")
        a=p.submit(paired,"early","slab",3e-4,l,b["builds"],ext,DOC/"SCALE_early.txt",640,"goal")
        fixed=j.result();relax=a.result()
    out={"fixed":fixed,"early_goal_extended":relax,"decision":"after 512-trial goal policy cap at ~98% span, extend only cap to 640; full-output criterion remains different; additional slab/age references for ablation"}
    write("C9_EXTRA.json",out);return out
def main():
    l,b,s=load();c=read("C7_FIXED.json");f=read("C8_ANALYSIS.json");sm=read("C6_SMOKE.json")
    assert c["completed"]==c["planned"]==48 and len(f["signed_runs"])==8 and len(sm["runs"])==6
    assert shafile(DOC/"C7_FIXED.npz")==c["compact_sha256"] and shafile(DOC/"C8_SIGNED.npz")==f["compact_sha256"]
    ex=extra();assert all("path" in r for r in ex["fixed"].values())
    ext=s/"extension";rp=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129"/"C2_REFERENCE.npz";assert shafile(rp)==l["reference_sha256"]
    ref=np.load(rp,allow_pickle=False);prev=DOC.parent/"R142_POSITIVE_GAUSS_SOURCE_20261129";parent=np.loadtxt(prev/"SOURCE_q1.tsv")
    assert shafile(prev/"SOURCE_q1.tsv")==l["parent_source_sha256"]
    items=[(s,k,r) for k,r in {**c["runs"],**sm["runs"],**f["signed_runs"]}.items()]+[(ext,k,r) for k,r in ex["fixed"].items()]
    # no key overlap; audit all receipts incl partial accepted paths
    assert len(items)==48+6+8+10
    adap={k:(s,r) for k,r in f["adaptive"].items()};adap["early_goal_extended"]=(ext,ex["early_goal_extended"])
    for tag,(path,r) in adap.items():
        if "runs" in r:items.extend([(path,tag+"_"+k,v) for k,v in r["runs"].items()])
    maxima={k:0. for k in ["moment_abs","implicit_residual_abs","species_abs","charge_abs","photon_abs","absorption_abs","stage_absorption_abs","reevaluation_gap","cross_boundary_abs","parent_N_rel","parent_U_rel","source_rate_shape_rel","source_mean_energy_rel"]}
    stages=rhs=0;completed=0;rate_by_window={}
    for path,tag,r in items:
        assert "path" in r
        a=arrays(path,r);w=r["window"];row=a["rows"];st=a["stages"];cross=a["cross"]
        assert shafile((path/r["path"]).with_suffix(".tsv"))==r["stdout_sha256"]
        np.testing.assert_array_equal(row[0,:9],ref[w+"_history"][0])
        assert len(st)==r["steps"] and len(cross)==len(row) and r["accepted"]==len(row)-1
        assert np.all(np.diff(row[:,0])>0) and np.all(np.diff(cross,axis=0)>=0) and np.all(cross[:,:3]==np.floor(cross[:,:3])) and np.all(cross[0]==0)
        np.testing.assert_array_equal(cross[-1],r["crossings"])
        assert row[0,0]==r["a_range"][0] and row[-1,0]==r["a_range"][1]
        if row[-1,0]==endpoint(w.split("_")[-1])[1]:completed+=1
        if tag in c["runs"] or tag in ex["fixed"]:assert (row[0,0],row[-1,0])==endpoint(w.split("_")[-1])
        stride=2 if len(st)==2*(len(row)-1) else 1
        np.testing.assert_array_equal(st[::stride,0],row[:-1,0]);np.testing.assert_array_equal(st[stride-1::stride,2],row[1:,0])
        if stride==2:np.testing.assert_array_equal(st[::2,2],st[1::2,0])
        mo=moments(a["energy"],a["stock"]);np.testing.assert_allclose(a["mom"],mo,rtol=3e-12,atol=1e-24)
        maxima["moment_abs"]=max(maxima["moment_abs"],float(np.max(abs(a["mom"]-mo))))
        assert np.min(a["stock"])>=0
        v=validate(parent,a["source"])
        for k in ["parent_N_rel","parent_U_rel"]:maxima[k]=max(maxima[k],v[k])
        np.testing.assert_array_equal(a["source"],np.loadtxt(prev/("SOURCE_"+r["rule"]+".tsv")))
        for k in ["species_abs","charge_abs","photon_abs","absorption_abs"]:maxima[k]=max(maxima[k],r["budget"]["max_"+k])
        maxima["implicit_residual_abs"]=max(maxima["implicit_residual_abs"],float(np.max(abs(st[:,16:20]))))
        maxima["stage_absorption_abs"]=max(maxima["stage_absorption_abs"],float(np.max(abs(st[:,20]))))
        maxima["reevaluation_gap"]=max(maxima["reevaluation_gap"],float(np.max(abs(st[:,21]))))
        ix=[22,23,40,41,42,34,35,36,37,38,39,31]
        ds=st[:,4:16].sum(0);de=row[-1,ix]-row[0,ix]
        sc=np.maximum(np.maximum(abs(row[0,ix]),abs(row[-1,ix])),np.maximum(abs(ds),1e-300))
        assert np.all(abs(ds-de)<=1000*np.finfo(float).eps*len(st)*sc),(tag,w,ds-de)
        boundary=row[-1,26]-row[0,26];gap=abs(boundary-cross[-1,3])
        assert gap<=1000*np.finfo(float).eps*len(st)*max(abs(row[-1,26]),abs(row[0,26]),abs(cross[-1,3]),1e-300),(tag,w,gap)
        maxima["cross_boundary_abs"]=max(maxima["cross_boundary_abs"],float(gap))
        # Independent normalized rate shape (absolute prefactor derived only from common actual source).
        def sfr(a):
            zp=1/a
            return .015*zp**2.7/(1+(zp/2.9)**5.6)
        a0,am,a1=st[:,0],st[:,1],st[:,2]
        shape=(sfr(np.sqrt(a0*am))+sfr(np.sqrt(am*a1)))/2 if r["mode"] in ("slab","both") else sfr(am)
        rate=st[:,4]/(st[:,3]*shape*a["source"][:,3].sum())
        mean=(a["source"][:,2]*a["source"][:,3]).sum()/a["source"][:,3].sum()
        k0=rate_by_window.setdefault(w,float(rate[0]));err=float(np.max(abs(rate/k0-1)))
        er2=float(np.max(abs(st[:,5]/st[:,4]/mean-1)))
        assert err<1e-12 and er2<1e-12,(tag,err,er2)
        maxima["source_rate_shape_rel"]=max(maxima["source_rate_shape_rel"],err);maxima["source_mean_energy_rel"]=max(maxima["source_mean_energy_rel"],er2)
        stages+=len(st);rhs+=r["rhs_all"]
    ref.close()
    nh,cs=constants();fine={}
    for ep,e in f["epochs"].items():
        assert e["status"]=="COMPLETE"
        raw={k:arrays(s,r) for k,r in c["runs"].items() if k.startswith(ep+"_")}
        raw.update({k:arrays(ext,r) for k,r in ex["fixed"].items() if k.startswith(ep+"_")})
        sc=np.asarray(e["scale"])
        def vec(k):
            z=raw[k];return np.r_[z["mom"].ravel(),z["rows"][-1,[3,4,5,18]]]
        def n(v):
            m=v[:-4].reshape(8,4,9);return float(max(np.r_[abs(m).sum((0,1)),abs(v[-4:])]/sc))
        for k,v in e["candidates"].items():
            np.testing.assert_allclose(n(vec(k)-vec(e["reference"])),v["norm_vs_base2048"],rtol=2e-12,atol=1e-15)
            rows=raw[k]["rows"];xe=rows[:,3]+FHE*(rows[:,4]+2*rows[:,5]);g=cs*nh*1e6*xe/(rows[:,0]**3*rows[:,2])
            tau=np.sum((g[:-1]+g[1:])*np.diff(np.log(rows[:,0]))/2)
            np.testing.assert_allclose(tau,v["goal"][2],rtol=3e-14,atol=1e-24)
        refkey=key(ep,"slab",2048);d={}
        for mode in ("base","age","slab","both"):
            seq=[]
            for nn in (32,64,128,256,512,1024):
                k1=key(ep,mode,nn);k2=key(ep,mode,2*nn)
                if k1 in raw and k2 in raw:seq.append({"n":nn,"diff":n(vec(k1)-vec(k2))})
            for i in range(len(seq)-1):seq[i]["order"]=float(np.log2(seq[i]["diff"]/seq[i+1]["diff"]))
            d[mode]=seq
        fine[ep]={"successive":d,"slab2048_vs_base2048":n(vec(refkey)-vec(key(ep,"base",2048))),"slab2048_vs_both2048":n(vec(refkey)-vec(key(ep,"both",2048))),"coarse_vs_slab2048":{}}
        for m in ("base","age","slab","both"):
            fine[ep]["coarse_vs_slab2048"][m]={}
            for nn in (32,64,128,256,512,1024):
                k=key(ep,m,nn)
                if k in raw:
                    g=scalar(raw[k],nh,cs);g0=scalar(raw[refkey],nh,cs)
                    fine[ep]["coarse_vs_slab2048"][m][str(nn)]={"norm":n(vec(k)-vec(refkey)),"goal_delta":(g-g0).tolist()}
        for tag,(path,r) in adap.items():
            if not tag.startswith(ep) or "runs" not in r:continue
            dec=r["decisions"];accept=[x for x in dec if x["accept"]]
            assert len(accept)==r["accepted"] and all(x["chosen"]<=x["local_budget"] for x in accept)
            assert abs(sum(x["chosen"] for x in accept)-r["sum_chosen_indicators"])<1e-12
            assert abs(sum(x["score"] for x in accept)-r["sum_full_indicators"])<1e-12
            assert r["sum_chosen_indicators"]<=r["sum_accepted_budget"]<=r["budget"]*(1+1e-9)
            zs=[arrays(path,r["runs"][k]) for k in CASES]
            for i,x in enumerate(zs):
                assert sum(z["rhs"][i] for z in dec)==r["runs"][CASES[i]]["rhs_all"]
                np.testing.assert_array_equal(x["rows"][:,0],zs[0]["rows"][:,0]);np.testing.assert_array_equal(x["stages"][:,:3],zs[0]["stages"][:,:3])
                np.testing.assert_array_equal(x["rows"][1:,0],np.array([z["a1"] for z in accept]))
            A,B,C=[z["stages"][:,4:16] for z in zs]
            even=((B-A)+(C-A))/2;odd=(B-C)/2
            info={"status":r["status"],"span_fraction":float(np.log(r["end"]/endpoint(ep)[0])/np.log(endpoint(ep)[1]/endpoint(ep)[0])),"used_chosen":r["sum_chosen_indicators"],"used_full":r["sum_full_indicators"],"budget":r["budget"],"accepted":r["accepted"],"trials":r["trials"],"rhs_zero":r["runs"]["ZERO"]["rhs_all"],"direct_even":even.sum(0).tolist(),"direct_odd":odd.sum(0).tolist()}
            if r["status"]=="ENDPOINT_REACHED":
                x=get_output(zs[0]);info["endpoint_vs_slab2048"]=norm(sub(x,get_output(raw[refkey])),sc);info["endpoint_vs_base2048"]=norm(sub(x,get_output(raw[key(ep,"base",2048)])),sc);info["goal_delta_vs_slab2048"]=(scalar(zs[0],nh,cs)-scalar(raw[refkey],nh,cs)).tolist()
            fine[ep][tag]=info
        print("FINE",ep,json.dumps({k:v for k,v in fine[ep].items() if k!="coarse_vs_slab2048"}),flush=True)
    out={"receipts":len(items),"endpoint_reached_receipts":completed,"fixed_runs":48,"smoke_runs":6,"signed_fixed_runs":8,"fine_fixed_runs":10,"adaptive_runs":sum(len(r.get("runs",{})) for _,r in adap.values()),"stages":stages,"rhs":rhs,"maxima":maxima,"fine_comparisons":fine,"scope":"same-host independent raw array/source-shape and ledger audit; finite refs and goal policy, no global certification"}
    write("C9_AUDIT.json",out);print("AUDIT",len(items),completed,stages,rhs,maxima,flush=True)
if __name__=="__main__":main()
