"""Autonomous gas/stock restart on prescribed owner clock, finite spectral alternatives."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from scripts.r137.run_restart import J,reference,saved_builds,job,get,parallel,FHE,FIELDS
from scripts.r137.verify_sources import DOC
from scripts.r137.plan import make
from scripts.r134.owner_sources import shafile
CHARGE=np.array([1.,FHE,2*FHE])
def deltas(a,b):
    """Signed contrasts a-b on identical endpoint scale factors."""
    np.testing.assert_array_equal(a[:,:3],b[:,:3])
    d=a-b
    xe=d[:,3:6]@CHARGE
    return {"species":d[:,3:6],"xe":xe,"T_K":d[:,6],"N":d[:,7],"U_eV":d[:,8],"boundary_N_increment":d[:,26]-d[0,26],"source_N_increment":d[:,22]-d[0,22],"source_U_increment":d[:,23]-d[0,23],"photoevent_increment":d[:,40:43]-d[0,40:43],"sigma_moment":d[:,19:22],"J2":d[:,13]}
def compare(a,b,ends):
    d=deltas(a,b);rec={}
    for j in ends:
        rec[str(j)]={k:{"endpoint":np.asarray(v[j]).tolist(),"max_abs":float(np.max(abs(v[:j+1])))} for k,v in d.items()}
    return rec
def main(scratch,workers):
    design=make();assert design==J("DESIGN.json")
    l,ref=reference();b=saved_builds(scratch);base=J("C6_BASELINE.json");runs={}
    for tag in design["windows"]:
        r=base["runs"][f"{tag}__native__s1__n256"];runs[f"{tag}__native__s1__n256"]=r
    args=[]
    for tag in design["windows"]:
        e=get(scratch,runs[f"{tag}__native__s1__n256"])["energy"]
        for var in design["fixed_variants"]:
            if var!="native":args.append((scratch,l,ref,b,tag,var,1,256,True,e))
    runs.update(parallel(args,workers))
    # Separate exact moving atom reference. No full-history continuum claim.
    moving={"status":"not_run"}
    for spec in design["moving"]:
        tag=spec["window"];steps=spec["steps"];split=spec["time_split"]
        try:
            name,r=job(scratch,l,ref,b,tag,"moving",split,steps,True,None)
            runs[name]=r;moving={"status":"executed","key":name,"steps":steps}
        except (RuntimeError,subprocess.TimeoutExpired,AssertionError,ValueError) as e:
            moving={"status":"unresolved","error":str(e),"window":tag,"steps":steps}
            print("MOVING UNRESOLVED",moving,flush=True)
    rows={k:get(scratch,r)["rows"] for k,r in runs.items()}
    arrays={k+"_rows":v for k,v in rows.items()}
    records={};grid_max=0.;source_max=0.
    for tag in design["windows"]:
        def X(var):return rows[f"{tag}__{var}__s1__n256"]
        native=X("native");rec={}
        for var in design["fixed_variants"]:
            a=X(var)
            np.testing.assert_array_equal(a[:,22:24],native[:,22:24])
            np.testing.assert_array_equal(a[:,3:6][0],native[:,3:6][0])
            np.testing.assert_allclose(a[0,46:62],native[0,46:62],rtol=5e-14,atol=1e-15)
            rec[var+"_minus_native"]=compare(a,native,design["endpoints"])
        for var,v0 in (("guard4","guard1"),("guard8","guard4"),("centroid_control","guard4"),("centroid_reconstruct","centroid_control")):
            rec[var+"_minus_"+v0]=compare(X(var),X(v0),design["endpoints"])
        if moving["status"]=="executed" and tag==design["moving"][0]["window"]:
            m=rows[moving["key"]];n=len(m)-1
            np.testing.assert_array_equal(m[:,22:24],native[:n+1,22:24])
            rec["moving_minus_native"]=compare(m,native[:n+1], [n])
            for var in design["fixed_variants"]:rec[var+"_minus_moving"]=compare(X(var)[:n+1],m,[n])
        records[tag]=rec
        print("COMPARE",tag,"xe guard4/native",rec["guard4_minus_native"]["256"]["xe"],"guard8/4",rec["guard8_minus_guard4"]["256"]["xe"],"centroid/control",rec["centroid_reconstruct_minus_centroid_control"]["256"]["xe"],flush=True)
    # Smoke is the prefix of exactly the same executed fixed schedule.
    smoke=get(scratch,base["runs"]["ZERO_z6.0__guard4__s1__n16"])
    full=rows["ZERO_z6.0__guard4__s1__n256"]
    np.testing.assert_array_equal(smoke["rows"],full[:17])
    p=DOC/"C7_RESTART.npz";np.savez_compressed(p,**arrays)
    out={"runs":runs,"comparisons":records,"moving":moving,"columns":FIELDS,"npz_sha256":shafile(p),"counts":{"fixed_variants":len(design["windows"])*len(design["fixed_variants"]),"new_fixed_restarts":len(args),"moving_restarts":int(moving["status"]=="executed"),"macro_steps":sum(r["steps"] for r in runs.values()),"chemistry_stages":sum(r["chemistry_stages"] for r in runs.values())},"same_clock_source_NU_byte_equal":True,"guard_smoke_prefix_exact":True,
        "scope":"actual evolved material and photon stocks on fixed historical accepted endpoints; centroid pair nonunique same initial N/U; moving atoms exact for represented particles and original source centroids, no full continuum or AX11 claim"}
    (DOC/"C7_RESTART.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],moving,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);p.add_argument("--workers",type=int,default=3);a=p.parse_args();main(a.scratch,a.workers)
