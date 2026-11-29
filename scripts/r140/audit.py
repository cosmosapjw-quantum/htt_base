"""Independent finite factorial identities, exact source owner readback and transport ablation."""
import json
from pathlib import Path
import numpy as np
from scripts.r140.native import load,read,arrays,fixed,same,endpoint
from scripts.r140.build import DOC
from scripts.r139.oracle import moments
from scripts.r134.owner_sources import shafile
from scripts.r137.run_restart import FHE
from scipy.integrate import trapezoid
def main():
    l,b,s=load();sd=s/"direct";u=s/"union";c=read("C7_FACTOR.json");f=read("C8_ANALYSIS.json");sm=read("C6_PARITY.json")
    assert c["completed"]==c["planned"]==20
    assert len(f["signed_runs"])==8 and all("path" in x for x in f["signed_runs"].values())
    assert shafile(DOC/"C7_ENDPOINTS.npz")==c["compact_sha256"] and shafile(DOC/"C8_FACTORS.npz")==f["compact_sha256"]
    refp=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129"/"C2_REFERENCE.npz";assert shafile(refp)==l["reference_sha256"]
    ref=np.load(refp,allow_pickle=False)
    items=[(sd,r) for r in list(c["runs"].values())+list(f["signed_runs"].values())]
    for x in sm["cases"].values():
        same(u,x["union"],sd,x["direct"]);items.extend([(u,x["union"]),(sd,x["direct"])])
    maxima={"moment_abs":0.,"implicit_residual_abs":0.,"species_abs":0.,"charge_abs":0.,"photon_abs":0.,"source_direct_cumulative_abs":0.}
    stage_count=rhs=0
    for directory,r in items:
        a=arrays(directory,r);w=r["window"];row=a["rows"];st=a["stages"]
        np.testing.assert_array_equal(row[0,:9],ref[w+"_history"][0]);start,end=endpoint(w.split("_")[-1])
        assert row[0,0]==start and row[-1,0]==end and len(st)==r["steps"] and len(row)==len(st)+1
        np.testing.assert_array_equal(st[:,0],row[:-1,0]);np.testing.assert_array_equal(st[:,2],row[1:,0])
        mo=moments(a["energy"],a["stock"]);np.testing.assert_allclose(a["mom"],mo,rtol=3e-12,atol=1e-24)
        maxima["moment_abs"]=max(maxima["moment_abs"],float(np.max(abs(a["mom"]-mo))))
        maxima["implicit_residual_abs"]=max(maxima["implicit_residual_abs"],float(np.max(abs(st[:,16:20]))))
        for k in ["species_abs","charge_abs","photon_abs"]:maxima[k]=max(maxima[k],r["budget"]["max_"+k])
        ix=[22,23,40,41,42,34,35,36,37,38,39,31]
        ds=st[:,4:16].sum(0);de=row[-1,ix]-row[0,ix]
        sc=np.maximum(np.maximum(abs(row[0,ix]),abs(row[-1,ix])),np.maximum(abs(ds),1e-300))
        assert np.all(abs(ds-de)<=1000*np.finfo(float).eps*len(st)*sc),(w,ds-de)
        maxima["source_direct_cumulative_abs"]=max(maxima["source_direct_cumulative_abs"],float(max(abs(ds[:2]-de[:2]))))
        stage_count+=len(st);rhs+=r["rhs_all"]
    ref.close()
    nh=f["constants"]["nh0_cm3"];cs=f["constants"]["c_sigma_T_m3_s"]
    alt={}
    for ep,x in f["factorial"].items():
        a={k:arrays(sd,c["runs"][ep+"_"+k]) for k in ["000","001","010","011","100","101","110","111","ref1","ref2"]}
        def vec(k):
            z=a[k];return np.r_[z["mom"].ravel(),z["rows"][-1,[3,4,5,18]]]
        def n(v):
            m=v[:-4].reshape(a["ref2"]["mom"].shape)
            return float(max(np.r_[abs(m).sum((0,1)),abs(v[-4:])]/np.array(x["scale"])))
        chain=[vec(i)-vec(j) for i,j in [("111","011"),("011","001"),("001","000"),("000","ref2")]]
        assert n(sum(chain)-(vec("111")-vec("ref2")))<1e-12
        np.testing.assert_allclose(n(vec("111")-vec("ref2")),x["total_norm"],rtol=1e-12,atol=1e-15)
        for k,v in x["candidate"].items():
            np.testing.assert_allclose(n(vec(k)-vec("ref2")),v["norm_vs_ref2"],rtol=1e-12,atol=1e-15)
            rows=a[k]["rows"];xe=rows[:,3]+FHE*(rows[:,4]+2*rows[:,5]);integrand=cs*nh*1e6*xe/(rows[:,0]**3*rows[:,2])
            tau=np.sum((integrand[:-1]+integrand[1:])*np.diff(np.log(rows[:,0]))/2)
            np.testing.assert_allclose(tau,v["physical"][2],rtol=2e-14,atol=1e-24)
        alt[ep]={"chain_norms":[n(v) for v in chain],"total":n(vec("111")-vec("ref2")),"closure":n(sum(chain)-(vec("111")-vec("ref2"))),"candidate_count":len(x["candidate"])}
        # q1 vs q2 direct source injection N/U, same original source and matched a.
        for p in ("0","1"):
            for t in ("0","1"):
                x0=a[p+t+"0"]["stages"][:,4:6];x1=a[p+t+"1"]["stages"][:,4:6]
                np.testing.assert_allclose(x0,x1,rtol=5e-14,atol=1e-26)
    # Exact parity on 64-step moving examples: repeated interleaved baseline and direct.
    timing={}
    for window,q in [("ZERO_early",1),("SHEAR_MINUS_late",2)]:
        times=[]
        for j in range(2):
            if j==0:
                a=fixed(window,0,q,64,l,b["variants"]["union"],u,"audit0")
                z=fixed(window,0,q,64,l,b["variants"]["direct"],sd,"audit0")
            else:
                z=fixed(window,0,q,64,l,b["variants"]["direct"],sd,"audit1")
                a=fixed(window,0,q,64,l,b["variants"]["union"],u,"audit1")
            same(u,a,sd,z);times.append({"union":a,"direct":z,"exact_arrays":True,"speedup":a["elapsed_s"]/z["elapsed_s"]})
        timing[window]=times
        print("TIMING",window,[x["speedup"] for x in times],flush=True)
    out={"original_receipts":len(items),"factor_and_signed_runs":28,"direct_stages":stage_count,"all_rhs":rhs,"maxima":maxima,"alternate_chain":alt,"parent_source_NU_same_clock":True,"timing":timing,"scope":"same-host independent oracle and alternate telescoping, 4 paired timing comparisons; native subagent unavailable; finite represented state only"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("AUDIT",len(items),stage_count,rhs,maxima,flush=True)
if __name__=="__main__":main()
