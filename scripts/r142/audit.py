"""Independent R142 readback, alternate Gauss construction and fine reference extension."""
import json,hashlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r142.native import load,read,arrays,endpoint,CASES
from scripts.r142.campaign import execute,paired,key
from scripts.r142.build import DOC
from scripts.r142.oracle import source_audit,validate
from scripts.r140.campaign import constants,get_output,scalar
from scripts.r140.oracle import scale,sub,norm
from scripts.r139.oracle import moments
from scripts.r137.run_restart import FHE
from scripts.r134.owner_sources import shafile
from common.threshold_spectral_remap import verner
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def jacobi_rule(parent,kt,subcells):
    zz,ww=np.polynomial.legendre.leggauss(32);rows=[]
    for lo,hi,m,N in parent:
        edges=np.geomspace(lo,hi,subcells+1);edges[[0,-1]]=[lo,hi];child=[]
        for a,b in zip(edges[:-1],edges[1:]):
            E=(a+b)/2+(b-a)/2*zz;w=ww*(b-a)/2*E**2/np.expm1(E/kt);mass=w.sum()
            w/=mass;mu=w@zz;t=zz-mu;v=w@(t**2);k=(w@(t**3))/v
            nodes,vec=np.linalg.eigh([[0,np.sqrt(v)],[np.sqrt(v),k]])
            for x,f in zip(nodes,vec[0]**2):child.append([a,b,(a+b)/2+(b-a)/2*(mu+x),mass*f])
        a=np.array(child);a[:,3]*=N/a[:,3].sum();a[:,2]+=m-(a[:,2]@a[:,3])/a[:,3].sum()
        rows.extend(a)
    return np.array(rows)
def extra():
    l,b,s=load();spec=[]
    for ep in ("early","late"):
        for n in (1024,2048):spec.append((key(ep,"g4",n),"ZERO_"+ep,"g4",n,2))
        spec.append((key(ep,"g2",512),"ZERO_"+ep,"g2",512,2))
    # Independently run a finer fixed reference and the preregistered post-cap relaxed budget.
    with ThreadPoolExecutor(max_workers=2) as p:
        jobs=p.submit(execute,spec,l,b["builds"],s,"audit_fine")
        relax=p.submit(paired,"early",3e-3,l,b["builds"],s,DOC/"SCALE_early.txt","g4")
        fixed=jobs.result();relaxed=relax.result()
    out={"fixed":fixed,"relaxed_early":relaxed,"decision":"B=3e-3 selected after initial 3e-4 and 1e-4 caps; no change to physical equations or initial caps; 1024/2048 same-source finite reference refinement"}
    write("C9_EXTRA.json",out);return out
def main():
    l,b,s=load();c=read("C7_FIXED.json");f=read("C8_ANALYSIS.json");sm=read("C6_SMOKE.json")
    assert c["completed"]==c["planned"]==28
    assert shafile(DOC/"C7_FIXED.npz")==c["compact_sha256"] and shafile(DOC/"C8_ADAPTIVE.npz")==f["compact_sha256"]
    for ep,r in f["reference_scales"].items():assert shafile(DOC/r["path"])==r["sha256"]
    ex=extra();assert all("path" in r for r in ex["fixed"].values())
    refp=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129"/"C2_REFERENCE.npz";assert shafile(refp)==l["reference_sha256"]
    ref=np.load(refp,allow_pickle=False);parent=np.loadtxt(DOC/"SOURCE_q1.tsv")
    items=[(k,r) for k,r in c["runs"].items()]+[(k,r) for k,r in sm["runs"].items()]+[(k,r) for k,r in ex["fixed"].items()]
    adap={**f["adaptive"],"early_relaxed":ex["relaxed_early"]}
    for tag,r in adap.items():
        if "runs" in r:items.extend([(tag+"_"+k,x) for k,x in r["runs"].items()])
    maxima={k:0. for k in ["moment_abs","implicit_residual_abs","species_abs","charge_abs","photon_abs","absorption_abs","stage_absorption_abs","reevaluation_gap","cross_boundary_abs","parent_N_rel","parent_U_rel"]}
    stages=rhs=0
    for tag,r in items:
        assert "path" in r
        a=arrays(s,r);w=r["window"];row=a["rows"];st=a["stages"];cross=a["cross"]
        assert shafile((s/r["path"]).with_suffix(".tsv"))==r["stdout_sha256"]
        np.testing.assert_array_equal(row[0,:9],ref[w+"_history"][0])
        assert len(st)==r["steps"] and len(cross)==len(row) and r["accepted"]==len(row)-1
        assert np.all(np.diff(row[:,0])>0) and np.all(np.diff(cross,axis=0)>=0) and np.all(cross[:,:3]==np.floor(cross[:,:3])) and np.all(cross[0]==0)
        np.testing.assert_array_equal(cross[-1],r["crossings"])
        assert row[0,0]==r["a_range"][0] and row[-1,0]==r["a_range"][1]
        if tag in c["runs"] or tag in ex["fixed"]:assert (row[0,0],row[-1,0])==endpoint(w.split("_")[-1])
        stride=2 if len(st)==2*(len(row)-1) else 1
        np.testing.assert_array_equal(st[::stride,0],row[:-1,0]);np.testing.assert_array_equal(st[stride-1::stride,2],row[1:,0])
        if stride==2:np.testing.assert_array_equal(st[::2,2],st[1::2,0])
        mo=moments(a["energy"],a["stock"]);np.testing.assert_allclose(a["mom"],mo,rtol=3e-12,atol=1e-24)
        maxima["moment_abs"]=max(maxima["moment_abs"],float(np.max(abs(a["mom"]-mo))))
        assert np.min(a["stock"])>=0
        v=validate(parent,a["source"])
        for k in ["parent_N_rel","parent_U_rel"]:maxima[k]=max(maxima[k],v[k])
        if r["rule"].startswith("g"):np.testing.assert_array_equal(a["source"],np.loadtxt(DOC/("SOURCE_"+r["rule"]+".tsv")))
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
        stages+=len(st);rhs+=r["rhs_all"]
    ref.close()
    jt={}
    for rule,n in [("g2",1),("g4",2)]:
        a=np.loadtxt(DOC/("SOURCE_"+rule+".tsv"));x=jacobi_rule(parent,l["kt_eV"],n)
        np.testing.assert_allclose(a,x,rtol=2e-13,atol=2e-14)
        jt[rule]={"max_node_abs_eV":float(max(abs(a[:,2]-x[:,2]))),"max_relative_weight":float(max(abs(a[:,3]/x[:,3]-1)))}
    nh,cs=constants();fine={};optical={}
    for ep,e in f["epochs"].items():
        assert e["status"]=="COMPLETE"
        raw={k:arrays(s,r) for k,r in {**c["runs"],**ex["fixed"]}.items() if k.startswith(ep+"_")}
        sc=np.asarray(e["scale"])
        def vec(k):
            z=raw[k];return np.r_[z["mom"].ravel(),z["rows"][-1,[3,4,5,18]]]
        def n(v):
            m=v[:-4].reshape(8,4,9);return float(max(np.r_[abs(m).sum((0,1)),abs(v[-4:])]/sc))
        for k,v in e["candidates"].items():
            np.testing.assert_allclose(n(vec(k)-vec(e["reference"])),v["norm_vs_q16_512"],rtol=2e-12,atol=1e-15)
            rows=raw[k]["rows"];xe=rows[:,3]+FHE*(rows[:,4]+2*rows[:,5]);g=cs*nh*1e6*xe/(rows[:,0]**3*rows[:,2])
            tau=np.sum((g[:-1]+g[1:])*np.diff(np.log(rows[:,0]))/2)
            np.testing.assert_allclose(tau,v["goal_values"][2],rtol=3e-14,atol=1e-24)
        tabs={"q1":parent};tabs.update({r:raw[key(ep,r,128)]["source"] for r in ("q2","q4","q8","q16","g2","g4")})
        assert source_audit(tabs,l["kt_eV"])==e["source_audit"]
        d=[]
        for nn in (64,128,256,512,1024):
            diff=n(vec(key(ep,"g4",nn))-vec(key(ep,"g4",nn*2)));d.append({"n":nn,"difference":diff})
        for i in range(len(d)-1):d[i]["order"]=float(np.log2(d[i]["difference"]/d[i+1]["difference"]))
        fine[ep]={"g4_successive":d,"g2_g4_same512":n(vec(key(ep,"g2",512))-vec(key(ep,"g4",512))),"q16_g4_same512":e["g4_q16_512_contrast"],"g4_512_vs2048":n(vec(key(ep,"g4",512))-vec(key(ep,"g4",2048)))}
        optical[ep]={}
        for nn in (32,64,128,256,512,1024,2048):
            a=raw[key(ep,"g4",nn)];st=a["stages"];rr=a["rows"];mid=(rr[:-1,3:6]+rr[1:,3:6])/2;N=nh/st[:,1]**3
            ab=np.c_[N*(1-mid[:,0]),FHE*N*(1-mid[:,1]-mid[:,2]),FHE*N*mid[:,1]]
            z=2.99792458e10*st[:,3,None]*(ab@verner(a["source"][:,2]).T)
            optical[ep][str(nn)]={"max_source_optical_depth":float(z.max()),"min":float(z.min())}
        for tag,r in adap.items():
            if not tag.startswith(ep) or "runs" not in r:continue
            dec=r["decisions"];accept=[x for x in dec if x["accept"]]
            assert len(accept)==r["accepted"] and all(x["score"]<=x["local_budget"] for x in accept)
            assert abs(sum(x["score"] for x in accept)-r["sum_accepted_indicators"])<1e-12
            assert abs(sum(x["local_budget"] for x in accept)-r["sum_accepted_budget"])<1e-12
            assert r["sum_accepted_indicators"]<=r["sum_accepted_budget"]<=r["budget"]*(1+1e-9)
            zs=[arrays(s,r["runs"][k]) for k in CASES]
            for i,x in enumerate(zs):
                assert sum(z["rhs"][i] for z in dec)==r["runs"][CASES[i]]["rhs_all"]
                np.testing.assert_array_equal(x["rows"][:,0],zs[0]["rows"][:,0]);np.testing.assert_array_equal(x["stages"][:,:3],zs[0]["stages"][:,:3])
                np.testing.assert_array_equal(x["rows"][1:,0],np.array([z["a1"] for z in accept]))
            if r["status"]=="ENDPOINT_REACHED":
                x=get_output(zs[0]);refg=raw[key(ep,"g4",2048)];ref0=get_output(refg)
                fine[ep][tag]={"endpoint_vs_g4_2048":norm(sub(x,ref0),sc),"endpoint_vs_g4_512":norm(sub(x,get_output(raw[key(ep,"g4",512)])),sc),"rhs_zero":r["runs"]["ZERO"]["rhs_all"],"accepted":r["accepted"],"trials":r["trials"],"budget":r["budget"],"used":r["sum_accepted_indicators"],"goal_delta_vs2048":(scalar(zs[0],nh,cs)-scalar(refg,nh,cs)).tolist()}
            else:fine[ep][tag]={"status":r["status"],"span_fraction":float(np.log(r["end"]/endpoint(ep)[0])/np.log(endpoint(ep)[1]/endpoint(ep)[0])),"used":r["sum_accepted_indicators"],"budget":r["budget"]}
        print("FINE",ep,json.dumps(fine[ep]),"OPTICAL",optical[ep],flush=True)
    out={"receipts":len(items),"fixed_runs":28,"smoke_runs":len(sm["runs"]),"fine_fixed_runs":len(ex["fixed"]),"adaptive_runs":sum(len(r.get("runs",{})) for r in adap.values()),"stages":stages,"rhs":rhs,"maxima":maxima,"independent_jacobi":jt,"fine_comparisons":fine,"source_optical_depth":optical,"scope":"native receipt readback, independent source and endpoint oracle, represented crossings vs boundary ledger; no global certificate"}
    write("C9_AUDIT.json",out);print("AUDIT",len(items),stages,rhs,maxima,jt,flush=True)
if __name__=="__main__":main()
