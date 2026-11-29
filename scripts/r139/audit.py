"""Independent receipt checks, native trial replay, and opt-in sparse evaluation ablation."""
import json,subprocess as sp
from pathlib import Path
import numpy as np
from scripts.r134.owner_sources import shafile
from scripts.r139.runner import DOC,load,Native,endpoint,paired,moving,diff,CASES,STAGE,init_check
from scripts.r139.oracle import moments,scores
from scripts.r139.build import build
def read(n):return json.loads((DOC/n).read_text())
def arr(s,r):
    p=s/r["path"];assert shafile(p)==r["sha256"]
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def same(s,r,t,q):
    a=arr(s,r);b=arr(t,q)
    assert a.keys()==b.keys()
    for k in a:np.testing.assert_array_equal(a[k],b[k],err_msg=k)
def receipts(s,c,f,sm):
    old=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129";ref=np.load(old/"C2_REFERENCE.npz",allow_pickle=False)
    items=[]
    for ep,r in sm["runs"].items():items.append(("ZERO_"+ep,r))
    for rs in [c["runs"],f["fine"]]:
        for ep,r in rs.items():
            assert r["status"]=="ENDPOINT_REACHED";assert all(d["max_score"]<=r["tol"] for d in r["decisions"] if d["accept"])
            assert all(d["max_score"]>r["tol"] for d in r["decisions"] if not d["accept"])
            for i,k in enumerate(CASES):
                q=r["runs"][k];assert q["rhs_all"]==sum(d["rhs"][i] for d in r["decisions"])
                items.append((k+"_"+ep,q))
            z,p,m=[arr(s,r["runs"][k])["stages"] for k in CASES]
            direct=arr(s,r["direct"]);np.testing.assert_array_equal(direct["odd"],(p[:,4:16]-m[:,4:16])/2)
            np.testing.assert_array_equal(direct["even"],(p[:,4:16]+m[:,4:16])/2-z[:,4:16])
            assert r["direct"]["sum_odd"]==direct["odd"].sum(0).tolist()
            assert r["direct"]["sum_even"]==direct["even"].sum(0).tolist()
    for ep,rr in f["moving"].items():
        for r in rr.values():items.append(("ZERO_"+ep,r))
    residual=np.zeros(4);closure=np.zeros(12);stocks=0;stages=0;work=0;max_mom=0.
    ix=[22,23,40,41,42,34,35,36,37,38,39,31]
    for w,r in items:
        a=arr(s,r);row=a["rows"];st=a["stages"];np.testing.assert_array_equal(row[0,:9],ref[w+"_history"][0])
        mo=moments(a["energy"],a["stock"]);np.testing.assert_allclose(a["mom"],mo,rtol=3e-12,atol=1e-24)
        max_mom=max(max_mom,float(np.max(abs(a["mom"]-mo))))
        np.testing.assert_allclose(a["stock"].sum(1),row[-1,46::2],rtol=3e-12,atol=1e-24)
        np.testing.assert_allclose(a["stock"]@a["energy"],row[-1,47::2],rtol=3e-12,atol=1e-24)
        ds=st[:,4:16].sum(0);delta=row[-1,ix]-row[0,ix]
        # Ledger subtraction is an audit only; direct stage events are the primary evidence.
        scale=np.maximum(np.maximum(abs(row[0,ix]),abs(row[-1,ix])),np.maximum(abs(ds),1e-300))
        tol=1000*np.finfo(float).eps*max(1,len(st))*scale
        assert np.all(abs(ds-delta)<=tol),(w,ds-delta,tol)
        closure=np.maximum(closure,abs(ds-delta));residual=np.maximum(residual,np.max(abs(st[:,16:20]),axis=0))
        stocks+=int(a["stock"].size);stages+=len(st);work+=r["rhs_all"]
    ref.close()
    return {"run_receipts":len(items),"exact_initial_history_matches":len(items),"direct_stages":stages,"all_rhs_evaluations":work,"terminal_slots_audited":stocks,"max_abs_moment_oracle_difference":max_mom,"max_abs_direct_vs_cumulative_ledger":closure.tolist(),"max_abs_implicit_residual_components":residual.tolist()}
def trial_oracle(ep,l,b,s):
    w="ZERO_"+ep;a,to=endpoint(ep);mid=(a*to)**.5
    n=Native(w,2,"trial_native",l,b,s)
    try:
        v=n.trial(to);n.reject()
    finally:n.close()
    def fixed(tag,ends):
        n=Native(w,2,tag,l,b,s)
        try:
            for a in ends:n.fixed(a)
            return n.finish()
        finally:n.close()
    x=fixed("trial_full",[to]);y=fixed("trial_half",[mid,to]);z=diff(x,y,s)
    np.testing.assert_allclose(v[:13],z["groups"],atol=3e-13,rtol=3e-8)
    assert int(v[13])==x["rhs_all"]+y["rhs_all"]
    return {"native_groups":v[:13].tolist(),"oracle_groups":z["groups"],"rhs":int(v[13]),"full":x,"half":y}
def main():
    l,b,s=load();c=read("C7_PAIRED.json");f=read("C8_REFINEMENT.json");sm=read("C6_SMOKE.json")
    result={"receipt_audit":receipts(s,c,f,sm)}
    rdir=s/"audit";rdir.mkdir();result["trial_oracle"]={e:trial_oracle(e,l,b,rdir) for e in ["early","late"]}
    spdir=s/"sparse";spdir.mkdir();sb={}
    for r in l["windows"].values():
        i=r["source_identity_sha256"]
        if i not in sb:sb[i]=build(spdir,r,sparse=True);print("SPARSE_BUILD",i,sb[i]["binary_sha256"],flush=True)
    b2={**b,"builds":sb};result["sparse_builds"]=sb
    sparse_replays={}
    for ep in ["early","late"]:
        r=paired(ep,1e-5,l,b2,spdir);base=c["runs"][ep];assert r["status"]==base["status"]=="ENDPOINT_REACHED"
        assert r["decisions"]==base["decisions"]
        for k in CASES:same(s,base["runs"][k],spdir,r["runs"][k])
        same(s,base["direct"],spdir,r["direct"])
        sparse_replays[ep]={"exact_arrays":True,"exact_decisions":True,"runs":r["runs"],"direct":r["direct"]}
        print("SPARSE_PAIRED_EXACT",ep,flush=True)
    result["sparse_paired"]=sparse_replays
    timing={}
    for ep in ["early","late"]:
        rows=[]
        for j in range(2):
            a=rdir/f"timing_{ep}_{j}_dense";a.mkdir();q=spdir/f"timing_{ep}_{j}_sparse";q.mkdir()
            x=moving(ep,64,l,b,a);y=moving(ep,64,l,b2,q);same(a,x,q,y)
            rows.append({"dense_s":x["elapsed_s"],"sparse_s":y["elapsed_s"],"dense_slots":x["terminal_dense_slots"],"active_slots":x["terminal_nonzero"],"rhs":x["rhs_all"],"dense_path":str(a.relative_to(s)/x["path"]),"dense_sha256":x["sha256"],"sparse_path":str(q.relative_to(s)/y["path"]),"sparse_sha256":y["sha256"]})
        timing[ep]=rows;print("SPARSE_TIMING",ep,rows,flush=True)
    result["sparse_timings"]=timing
    result["scope"]="Exact zero-stock skip ablation, same equations and dense state allocation; no production storage rewrite or general speed guarantee. All direct stages re-evaluate original converged implicit RHS. No full-history or AX11 claim."
    (DOC/"C9_AUDIT.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main()
