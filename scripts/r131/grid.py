"""Global vertex bounds for nested fixed-depth opacity boxes."""
import json,time
import numpy as np
from common.robust_opacity_extrema import vertices,global_extremum
from common.bounded_nuisance import solve_bounded
from common.profiled_opacity_shapes import aggregation
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r131.verify_sources import DOC
from scripts.r131.plan import make
from scripts.r130.grid import direction

def prior():
    lock=json.loads((DOC/"C2_CONSTANTS.json").read_text())["prior_receipts"];paths={}
    for name,v in lock.items():
        p=DOC.parent/v["path"];assert sha(p.read_bytes())==v["sha256"];paths[name]=p
    p=json.loads(paths["R129_C7_PROFILE.json"].read_text());a=arrays(paths["R129_C7_PROFILE.npz"]);g=arrays(paths["R129_C6_METRIC.npz"])
    assert sha(paths["R129_C7_PROFILE.npz"].read_bytes())==p["npz_sha256"]
    return p,a,g,paths
def meta(r):return {k:v for k,v in r.items() if k not in ("alpha","c","residual")}
def main():
    design=make();assert design==json.loads((DOC/"DESIGN.json").read_text())
    p,a,g,paths=prior();h=design["amplitude"];cache={};arr={};vmeta={};rows=[]
    for fam in design["families"]:
        for n in design["levels"]:
            E=aggregation(n);t=E.T@g[fam+"_t"];V=vertices(t,h);cache[fam,n]=V;name=f"{fam}_{n}"
            for k in ("alpha","free_index","depth"):arr[name+"_"+k]=V[k]
            vmeta[name]={k:v for k,v in V.items() if k not in ("alpha","free_index","depth")}
            print("VERTICES",name,V["candidates"],V["accepted"],V["max_depth_residual"],flush=True)
    total=0
    for fam in design["families"]:
        for m in design["m"]:
            key=f"{fam}_m{m}"
            for band in design["bands"]:
                prefix=f"{key}_{band}";T=a[prefix+"_T"];TL=a[prefix+"_TL"]
                for n in design["levels"]:
                    E=aggregation(n);Z=a[prefix+"_Z"]@E;ZL=a[prefix+"_ZL"]@E;V=cache[fam,n];t=V["depth"]
                    for rho in design["radii"]:
                        start=time.monotonic();idx=len(rows)
                        f=global_extremum(Z,T,t,V,rho);l=global_extremum(ZL,TL,t,V,rho);total+=2*len(V["alpha"])
                        bd=h*np.sqrt(n)*opnorm(Z-ZL)+rho*opnorm(T-TL)
                        excess=max(0.,f["lower"]-l["upper"]-bd,l["lower"]-f["upper"]-bd)
                        assert excess<1e-12
                        for r in (f,l):
                            assert r["gap"]<1e-10 and abs(r["depth_residual"])<1e-12 and r["c_norm"]<=rho+1e-13
                        for tag,r in (("fine",f),("coarse",l)):
                            for k in ("alpha","c","residual"):arr[f"{idx}_{tag}_{k}"]=r[k]
                        row={"id":idx,"key":key,"band":band,"groups":n,"h":h,"rho":rho,"fine":meta(f),"coarse":meta(l),"cross_L_bound":float(bd),"cross_L_excess":float(excess),"above_empirical_proxy":bool(f["lower"]>bd),"wall_s":time.monotonic()-start}
                        if n==16:
                            base={}
                            for met in ("M_tau","M_clock"):
                                for kind in ("raw","profiled"):
                                    x,_=direction(p,a,key,band,met,kind);r=solve_bounded(T,h*(Z@x),rho);base[met+"_"+kind]=r["upper"]
                            row["R130_direction_values"]=base
                            assert max(base.values())<=f["upper"]+1e-11
                        rows.append(row)
                    if n==16:print("EXTREMUM",key,band,[(r["rho"],r["fine"]["lower"],r["fine"]["upper"],r["cross_L_bound"]) for r in rows[-3:]],flush=True)
    assert len(rows)==108
    # Nesting and radius monotonicity checked with numerical intervals.
    lookup={(r["key"],r["band"],r["groups"],r["rho"]):r for r in rows};violation=0.
    for r in rows:
        for n in (4,8,16):
            if n>r["groups"]:
                q=lookup[r["key"],r["band"],n,r["rho"]]
                violation=max(violation,r["fine"]["lower"]-q["fine"]["upper"])
        for rho in design["radii"]:
            if rho>r["rho"]:
                q=lookup[r["key"],r["band"],r["groups"],rho]
                violation=max(violation,q["fine"]["lower"]-r["fine"]["upper"])
    assert violation<1e-12
    path=DOC/"C6_EXTREMA.npz";np.savez_compressed(path,**arr)
    out={"cases":rows,"vertex_populations":vmeta,"counts":{"paired_cases":len(rows),"fine_coarse_vertex_evaluations":total},"max_global_gap":max(max(r[k]["gap"] for k in ("fine","coarse")) for r in rows),"max_cross_L_excess":max(r["cross_L_excess"] for r in rows),"max_nesting_or_radius_violation":violation,"npz_sha256":sha(path.read_bytes()),"scope":"complete dyadic sign enumeration; numerical finite-map upper/lower, not directed rounding or continuum bounds"}
    (DOC/"C6_EXTREMA.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],"max_gap",out["max_global_gap"],"monotonic_violation",violation,flush=True)
if __name__=="__main__":main()
