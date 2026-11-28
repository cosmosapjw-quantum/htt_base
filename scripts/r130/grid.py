"""Physically bounded fixed-depth response grid on exact R129 map bytes."""
import json,numpy as np
from common.bounded_nuisance import solve_bounded,discrepancy_bound
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r130.verify_sources import DOC
from scripts.r130.plan import make

def prior():
    lock=json.loads((DOC/"C2_CONSTANTS.json").read_text())["prior_receipts"];paths={}
    for name,v in lock.items():
        p=DOC.parent/v["path"];assert sha(p.read_bytes())==v["sha256"];paths[name]=p
    p=json.loads(paths["R129_C7_PROFILE.json"].read_text())
    a=arrays(paths["R129_C7_PROFILE.npz"]);g=arrays(paths["R129_C6_METRIC.npz"])
    assert sha(paths["R129_C7_PROFILE.npz"].read_bytes())==p["npz_sha256"]
    return p,a,g,paths

def direction(p,a,key,band,met,kind):
    prefix=f"{key}_{band}_{met}_16"
    r=p["sectors"][key]["bands"][band]["metrics"][met]["16"]
    if kind=="raw":v=np.asarray(r["raw"]["leading_coordinates"]);selection="leading_raw"
    elif r["profiles"]["factor10"]["retained_fraction"]<1e-12:
        _,_,vh=np.linalg.svd(a[prefix+"_S"],full_matrices=False);v=vh[1];selection="second_raw_when_profile_vanishes"
    else:v=np.asarray(r["profiles"]["factor10"]["leading_coordinates"]);selection="leading_factor10_profiled"
    f=a[prefix+"_N"]@v;f/=np.max(abs(f))
    return f,selection
def meta(r):return {k:v for k,v in r.items() if k not in ("c","residual")}

def main():
    p,a,g,paths=prior();design=make();assert json.loads((DOC/"DESIGN.json").read_text())==design
    records=[];arr={};summ={};maximum={"dual_gap":0.,"discrepancy_excess":0.,"radius_excess":0.,"monotonic_increase":0.}
    for fam in design["families"]:
        for m in design["m"]:
            key=f"{fam}_m{m}"
            for band in design["bands"]:
                prefix=f"{key}_{band}";T=a[prefix+"_T"];TL=a[prefix+"_TL"];Z=a[prefix+"_Z"];ZL=a[prefix+"_ZL"]
                cut=10*p["sectors"][key]["bands"][band]["initial"]["cutoff_base"]
                for met in design["metrics"]:
                    for kind in design["directions"]:
                        name=f"{prefix}_{met}_{kind}";f,sel=direction(p,a,key,band,met,kind);arr[name+"_f"]=f
                        dep=float(g[fam+"_t"]@f);assert abs(dep)<1e-12
                        vals=[]
                        for h in design["amplitudes"]:
                            last=None
                            for rho in design["radii"]:
                                i=len(records);b=h*(Z@f);bl=h*(ZL@f)
                                r=solve_bounded(T,b,rho);l=solve_bounded(TL,bl,rho);cutr=solve_bounded(T,b,rho,cutoff=cut)
                                bound=discrepancy_bound(T,b,TL,bl,rho);excess=max(0.,r["lower"]-l["upper"]-bound,l["lower"]-r["upper"]-bound)
                                assert excess<1e-12 and max(r["gap"],l["gap"])<2e-11*(1+norm(b))
                                assert r["c_norm"]<=rho+1e-13
                                if last is not None:maximum["monotonic_increase"]=max(maximum["monotonic_increase"],r["upper"]-last)
                                last=r["upper"];maximum["dual_gap"]=max(maximum["dual_gap"],r["gap"],l["gap"]);maximum["discrepancy_excess"]=max(maximum["discrepancy_excess"],excess);maximum["radius_excess"]=max(maximum["radius_excess"],r["c_norm"]-rho)
                                for tag,v in (("fine",r),("coarse",l),("cut",cutr)):
                                    arr[f"{i}_{tag}_c"]=v["c"];arr[f"{i}_{tag}_residual"]=v["residual"]
                                arr[f"{i}_b"]=b;arr[f"{i}_bl"]=bl
                                rec={"id":i,"direction_id":name,"key":key,"band":band,"metric":met,"direction":kind,"selection":sel,"h":h,"rho":rho,"depth_residual":dep,"max_node_change":float(np.max(abs(h*f))),"min_multiplier":float(np.min(1-np.abs(h*f))),"raw_norm":norm(b),"fine":meta(r),"coarse":meta(l),"cutoff_fit":meta(cutr),"matrix_difference_bound":bound,
                                     "fine_retained":r["upper"]/norm(b),"coarse_retained":l["upper"]/norm(bl),"finite_map_intervals_consistent":True,"above_empirical_proxy":bool(r["lower"]>bound)}
                                records.append(rec)
                                if met=="M_tau" and kind=="raw" and band=="full" and h==.03:vals.append([rho,rec["fine_retained"],r["c_norm"],bound/norm(b)])
                        if vals:summ[key]=vals
            print(key, json.dumps(summ[key]),flush=True)
    assert len(records)==864 and maximum["monotonic_increase"]<1e-12
    np.savez_compressed(DOC/"C6_BOUNDED.npz",**arr)
    out={"cases":records,"counts":{"paired_cases":len(records),"total_solves":3*len(records)},"summary_Mtau_raw_full_h03":summ,"maxima":maximum,"npz_sha256":sha((DOC/"C6_BOUNDED.npz").read_bytes()),"scope":"finite matrix certificates; L12/L20 difference is empirical, not a continuum bound"}
    (DOC/"C6_BOUNDED.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],maximum,flush=True)
if __name__=="__main__":main()
