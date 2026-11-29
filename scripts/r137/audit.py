"""Audit original source/checkpoint identity, all numerical receipts and targeted reruns."""
import argparse,json,shutil
from pathlib import Path
import numpy as np
from common.multistep_spectral_owner import owner_budget,initial_representations
from scripts.r137.verify_sources import DOC,inspect
from scripts.r137.run_restart import J,reference,saved_builds,get,parallel,FHE,FIELDS
from scripts.r137.study import compare,CHARGE
from scripts.r137.refinement import analyze,optical_rate,integral
from scripts.r134.owner_sources import shafile
from scripts.r135.owner_lock import locked
from scripts.r137.plan import make

def main(scratch):
    assert inspect()==J("SOURCE_IDENTITY.json")
    l,ref=reference();design=make();assert design==J("DESIGN.json")
    prior=DOC.parent/"R136_THRESHOLD_SPECTRAL_REMAP_20261129"
    assert shafile(prior/"OWNER_LOCK.json")==l["R136_owner_lock_sha256"]
    hist=locked()
    assert hist==json.loads((prior/"OWNER_LOCK.json").read_text())["historical_owner_lock"]
    for w,v in l["windows"].items():
        for j,r in v["additional_checkpoints"].items():
            cp=Path(r["path"]);assert shafile(cp)==r["sha256"]
            data=cp.read_text().splitlines()
            np.testing.assert_array_equal(np.array([float(x) for x in data[3].split()]),ref[w+"_cp"+j+"_ledger"])
            np.testing.assert_array_equal(np.array([float(x) for x in data[4].split()]),ref[w+"_cp"+j+"_photons"])
        cp=Path(v["checkpoint_path"])
        assert shafile(cp)==v["checkpoint_sha256"] and shafile(cp.parent.parent/"config.cfg")==v["config_sha256"] and shafile(cp.parent.parent/"source_identity.txt")==v["source_identity_sha256"]
        assert shafile(scratch/(w+"_endpoints.txt"))==v["endpoint_sha256"]
    c6,c7,c8=[J(n+".json") for n in ("C6_BASELINE","C7_RESTART","C8_REFINEMENT")]
    b=saved_builds(scratch)
    for v in b.values():
        assert shafile(Path("scripts/r137/restart_impl.rs"))==v["probe_impl_sha256"] and shafile(Path("scripts/r137/restart_probe.rs"))==v["probe_example_sha256"]
    runs={**c6["runs"],**c7["runs"],**c8["runs"]}
    rows={};payloads={}
    maxima={"species":0.,"charge":0.,"photon":0.,"absorption":0.,"N_residual":0.,"U_residual_eV":0.,"relative_J1":0.}
    for k,v in runs.items():
        a=get(scratch,v);payloads[k]=a;row=a["rows"];rows[k]=row
        assert row.shape==(v["steps"]+1,len(FIELDS)) and np.isfinite(row).all()
        assert shafile(scratch/(k+".tsv"))==v["stdout_sha256"]
        np.testing.assert_array_equal(row[:,:3],ref[v["window"]+"_history"][:len(row),:3])
        L=row[:,22:46];budget=owner_budget(row[:,3:6],row[:,7],L,FHE)
        assert budget==v["budget"]
        for key in ("species","charge","photon","absorption"):maxima[key]=max(maxima[key],budget["max_"+key+"_abs"])
        for key in ("N_residual","U_residual_eV","relative_J1"):maxima[key]=max(maxima[key],v["max_"+key])
        assert np.min(row[:,14])>=0 and np.max(row[:,4]+row[:,5])<=1
        np.testing.assert_allclose(row[:,46::2].sum(1),row[:,7],rtol=2e-13,atol=1e-14)
        np.testing.assert_allclose(row[:,47::2].sum(1),row[:,8],rtol=2e-13,atol=1e-14)
        if v["native_saved_state_exact"]:
            np.testing.assert_array_equal(row[:,:9],ref[v["window"]+"_history"][:len(row)])
            np.testing.assert_array_equal(L[1:17,18:21],ref[v["window"]+"_R135_photo16"])
            for j in (0,60,120,180,240):
                np.testing.assert_array_equal(a["stock_"+str(j)],ref[v["window"]+"_cp"+str(j)+"_photons"])
                np.testing.assert_array_equal(L[j],ref[v["window"]+"_cp"+str(j)+"_ledger"])
    for name,receipt in (("C6_BASELINE",c6),("C7_RESTART",c7),("C8_REFINEMENT",c8)):
        p=DOC/(name+".npz");assert shafile(p)==receipt["npz_sha256"]
        with np.load(p,allow_pickle=False) as z:
            for k in receipt["runs"]:
                np.testing.assert_array_equal(z[k+"_rows"],rows[k])
    for tag in design["windows"]:
        def X(v):return rows[f"{tag}__{v}__s1__n256"]
        n=X("native")
        for v in design["fixed_variants"]:
            np.testing.assert_array_equal(X(v)[:,22:24],n[:,22:24])
            assert compare(X(v),n,design["endpoints"])==c7["comparisons"][tag][v+"_minus_native"]
        for v,u in (("guard4","guard1"),("guard8","guard4"),("centroid_control","guard4"),("centroid_reconstruct","centroid_control")):
            assert compare(X(v),X(u),design["endpoints"])==c7["comparisons"][tag][v+"_minus_"+u]
    m=rows[c7["moving"]["key"]];tag="ZERO_z6.0"
    for v in design["fixed_variants"]:
        assert compare(rows[f"{tag}__{v}__s1__n256"][:len(m)],m,[16])==c7["comparisons"][tag][v+"_minus_moving"]
    fresh,arr=analyze(scratch,c8["runs"])
    assert fresh=={k:v for k,v in c8.items() if k!="npz_sha256"}
    with np.load(DOC/"C8_REFINEMENT.npz",allow_pickle=False) as z:
        assert set(z.files)==set(arr)
        for k,v in arr.items():np.testing.assert_array_equal(z[k],v)
    # Replay risk-selected cases covering moving, threshold correction, boundary ambiguity,
    # signed geometries and highest time refinement. Not a second full campaign.
    keys=["ZERO_z6.0__moving__s1__n16","ZERO_z6.0__guard8__s1__n256","ZERO_z6.0__centroid_control__s1__n256","ZERO_z6.0__centroid_reconstruct__s1__n256","SHEAR_PLUS_z6.0__guard4__s1__n256","SHEAR_MINUS_z6.0__guard4__s1__n256","ZERO_z6.0__native__s2__n256","ZERO_z6.0__guard4__s4__n256"]
    d=scratch/"audit";d.mkdir(exist_ok=False)
    for w in design["windows"]:shutil.copyfile(scratch/(w+"_endpoints.txt"),d/(w+"_endpoints.txt"))
    jobs=[]
    for k in keys:
        v=runs[k];w=v["window"];e=payloads[f"{w}__native__s1__n256"]["energy"]
        jobs.append((d,l,ref,b,w,v["variant"],v["split"],v["steps"],True,e))
    reruns=parallel(jobs,3)
    for k,v in reruns.items():
        x=get(d,v);y=payloads[k];assert set(x)==set(y)
        for key in x:np.testing.assert_array_equal(x[key],y[key])
    out={"unique_runs_verified":len(runs),"C7_restarts":len(c7["runs"]),"C8_time_refinement_runs":len(c8["runs"]),"historical_baseline_steps":1280,"checkpoint_stock_ledger_matches":25,"all_comparison_receipts_recalculated":True,"same_clock_source_NU_byte_equal":True,"maxima":maxima,"targeted_replays":keys,"targeted_replay_count":len(reruns),"targeted_replay_array_exact":True,"scope":"same-host audit, all saved rows and comparisons; eight targeted reexecutions, not full campaign or fresh-context reviewer"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("AUDIT",json.dumps(out),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
