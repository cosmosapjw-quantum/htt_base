"""Independent receipt checks and matched native replay of selected R141 claims."""
import json
import numpy as np
from scipy.integrate import trapezoid
from scripts.r141.native import load,read,arrays,fixed,endpoint
from scripts.r141.build import DOC
from scripts.r139.oracle import moments
from scripts.r134.owner_sources import shafile
from scripts.r137.run_restart import FHE
from scripts.r140.campaign import constants
from scripts.r141.oracle import source_check
def main():
    l,b,s=load();c=read("C7_TIME_SOURCE.json");f=read("C8_ANALYSIS.json");sm=read("C6_SMOKE.json")
    assert c["completed"]==c["planned"]==30 and len(f["signed_runs"])==8
    assert shafile(DOC/"C7_TIME_SOURCE.npz")==c["compact_sha256"] and shafile(DOC/"C8_SIGNED.npz")==f["signed_sha256"]
    rp=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129"/"C2_REFERENCE.npz";assert shafile(rp)==l["reference_sha256"]
    ref=np.load(rp,allow_pickle=False)
    items=list(c["runs"].values())+list(f["signed_runs"].values())+list(sm["runs"].values())
    maxima={k:0. for k in ["moment_abs","implicit_residual_abs","species_abs","charge_abs","photon_abs","absorption_abs","direct_source_cumulative_abs","stage_absorption_abs","reevaluation_gap"]}
    stages=rhs=0
    for r in items:
        assert "path" in r
        p=s/r["method"];a=arrays(p,r);w=r["window"];row=a["rows"];st=a["stages"]
        assert shafile((p/r["path"]).with_suffix(".tsv"))==r["stdout_sha256"]
        np.testing.assert_array_equal(row[0,:9],ref[w+"_history"][0])
        assert len(st)==r["steps"]==r["accepted"] and len(row)==len(st)+1
        np.testing.assert_array_equal(st[:,0],row[:-1,0]);np.testing.assert_array_equal(st[:,2],row[1:,0])
        assert np.all(np.diff(row[:,0])>0) and np.min(a["stock"])>=0
        assert row[0,0]==r["a_range"][0] and row[-1,0]==r["a_range"][1]
        if not (r["method"]=="be" and r["q"]==2):assert (row[0,0],row[-1,0])==endpoint(w.split("_")[-1])
        mo=moments(a["energy"],a["stock"]);np.testing.assert_allclose(a["mom"],mo,rtol=3e-12,atol=1e-24)
        maxima["moment_abs"]=max(maxima["moment_abs"],float(np.max(abs(a["mom"]-mo))))
        maxima["implicit_residual_abs"]=max(maxima["implicit_residual_abs"],float(np.max(abs(st[:,16:20]))))
        maxima["stage_absorption_abs"]=max(maxima["stage_absorption_abs"],float(np.max(abs(st[:,20]))))
        maxima["reevaluation_gap"]=max(maxima["reevaluation_gap"],float(np.max(abs(st[:,21]))))
        for k in ["species_abs","charge_abs","photon_abs","absorption_abs"]:maxima[k]=max(maxima[k],r["budget"]["max_"+k])
        ix=[22,23,40,41,42,34,35,36,37,38,39,31]
        ds=st[:,4:16].sum(0);de=row[-1,ix]-row[0,ix]
        sc=np.maximum(np.maximum(abs(row[0,ix]),abs(row[-1,ix])),np.maximum(abs(ds),1e-300))
        assert np.all(abs(ds-de)<=1000*np.finfo(float).eps*len(st)*sc),(w,ds-de)
        maxima["direct_source_cumulative_abs"]=max(maxima["direct_source_cumulative_abs"],float(max(abs(ds[:2]-de[:2]))))
        stages+=len(st);rhs+=r["rhs_all"]
    ref.close()
    nh,cs=constants()
    checks={}
    for ep,e in f["epochs"].items():
        assert e["status"]=="COMPLETE"
        a={k:arrays(s/r["method"],r) for k,r in c["runs"].items() if k.startswith(ep+"_")}
        def vec(k):
            z=a[k];return np.r_[z["mom"].ravel(),z["rows"][-1,[3,4,5,18]]]
        def n(v):
            m=v[:-4].reshape(8,4,9)
            return float(max(np.r_[abs(m).sum((0,1)),abs(v[-4:])]/np.array(e["scale"])))
        key=e["reference"];sameq=e["same_q4_reference"]
        for k,v in e["candidates"].items():
            np.testing.assert_allclose(n(vec(k)-vec(key)),v["norm_vs_q8exp512"],rtol=2e-12,atol=1e-15)
            rows=a[k]["rows"];xe=rows[:,3]+FHE*(rows[:,4]+2*rows[:,5]);g=cs*nh*1e6*xe/(rows[:,0]**3*rows[:,2])
            tau=np.sum((g[:-1]+g[1:])*np.diff(np.log(rows[:,0]))/2)
            np.testing.assert_allclose(tau,v["goal_values"][2],rtol=3e-14,atol=1e-24)
        for m,rows in e["time_source_chain"].items():
            for v in rows:
                k=f"{ep}_{m}_q4_n{v['steps']}_o2";x=vec(k)-vec(sameq);y=vec(sameq)-vec(key)
                assert n((x+y)-(vec(k)-vec(key)))<1e-12
                np.testing.assert_allclose(n(x),v["same_q4_finite_error"],rtol=2e-12,atol=1e-15)
        for m,rows in e["successive_differences"].items():
            for v in rows:
                n0=v["n"];k1=f"{ep}_{m}_q4_n{n0}_o2";k2=f"{ep}_{m}_q4_n{2*n0}_o2"
                np.testing.assert_allclose(n(vec(k1)-vec(k2)),v["diff"],rtol=2e-12,atol=1e-15)
        tbl={q:a[f"{ep}_exp_q{q}_n128_o2"]["source"] for q in (1,2,4,8)}
        q8=source_check(tbl,float(a[f"{ep}_exp_q8_n128_o2"]["kt"][0]))
        assert q8==e["source_audit"]
        checks[ep]={"finite_discrepancies":len(e["candidates"]),"q8_heat_HeII_relative":q8["rules"]["8"]["relative_to_GL64"][-1],"q8_parent_N_rel":q8["rules"]["8"]["parent_N_rel"],"q8_parent_U_rel":q8["rules"]["8"]["parent_U_rel"]}
    # Recompute direct paired arrays independently.
    with np.load(DOC/"C8_SIGNED.npz",allow_pickle=False) as signed:
        for ep in ("early","late"):
            for q in (4,8):
                z=c["runs"][f"{ep}_exp_q{q}_n128_o2"];p=f["signed_runs"][f"{ep}_SHEAR_PLUS_q{q}"];m=f["signed_runs"][f"{ep}_SHEAR_MINUS_q{q}"]
                A,B,C=[arrays(s/r["method"],r)["stages"] for r in (z,p,m)]
                np.testing.assert_array_equal(A[:,:3],B[:,:3]);np.testing.assert_array_equal(A[:,:3],C[:,:3])
                ev=((B[:,4:16]-A[:,4:16])+(C[:,4:16]-A[:,4:16]))/2;od=(B[:,4:16]-C[:,4:16])/2
                tag=f"{ep}_q{q}";np.testing.assert_array_equal(ev,signed[tag+"_even_stages"]);np.testing.assert_array_equal(od,signed[tag+"_odd_stages"])
    # Fresh deterministic native replay for both owner identities.
    replay=[]
    for ep,w,m,q,n0,tag in [("early","ZERO_early","exp",4,32,"refine"),("late","SHEAR_MINUS_late","exp",8,128,"signed")]:
        orig=c["runs"]["early_exp_q4_n32_o2"] if ep=="early" else f["signed_runs"]["late_SHEAR_MINUS_q8"]
        rr=fixed(w,m,2,q,n0,l,b["variants"][m],s/m,"audit")
        A=arrays(s/m,orig);B=arrays(s/m,rr)
        assert A.keys()==B.keys()
        for k in A:np.testing.assert_array_equal(A[k],B[k],err_msg=k)
        replay.append({"original":orig["path"],"replay":rr,"exact_arrays":True})
    out={"original_receipts":len(items),"time_source_runs":30,"signed_runs":8,"smokes":5,"direct_stages":stages,"rhs":rhs,"maxima":maxima,"independent_finite_output_checks":checks,"fresh_exact_replays":replay,"scope":"same-host independent raw-array audit; native subagent NOT_RUN; finite comparisons only"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("AUDIT",len(items),stages,rhs,maxima,checks,flush=True)
if __name__=="__main__":main()
