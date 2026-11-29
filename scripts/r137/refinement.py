"""Temporal sensitivity and matched-a shear contrasts of actual restart histories."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scripts.r137.run_restart import J,reference,saved_builds,get,parallel,FIELDS,FHE
from scripts.r137.study import compare,CHARGE
from scripts.r137.verify_sources import DOC
from scripts.r137.plan import make
from scripts.r134.owner_sources import shafile

def optical_rate(a,nh0,csigma):
    # Proper n_H(a), eta=ln(a); x_e per H. Units cancel with H in s^-1.
    return csigma*(nh0*1e6)/a[:,0]**3/a[:,2]*(a[:,3:6]@CHARGE)

def integral(a,v):return cumulative_trapezoid(v,np.log(a[:,0]),axis=0,initial=0.)

def pair(rows,variant,split,nh0,csigma):
    z,p,m=[rows[f"{w}_z6.0__{variant}__s{split}__n256"] for w in ("ZERO","SHEAR_PLUS","SHEAR_MINUS")]
    np.testing.assert_array_equal(z[:,0],p[:,0]);np.testing.assert_array_equal(z[:,0],m[:,0])
    # Stable charge contrast: subtract species first. Time/H differ by geometry.
    de=((p[:,3:6]-z[:,3:6])+(m[:,3:6]-z[:,3:6]))/2
    do=(p[:,3:6]-m[:,3:6])/2
    even=de@CHARGE;odd=do@CHARGE
    ratez=optical_rate(z,nh0,csigma);ratep=optical_rate(p,nh0,csigma);ratem=optical_rate(m,nh0,csigma)
    # Only local window integral; no global ionization history or CMB inference.
    return {"a":z[:,0],"even_xe":even,"odd_xe":odd,"even_increment_xe":even-even[0],"odd_increment_xe":odd-odd[0],
            "even_species":de,"odd_species":do,
            "even_tau":integral(z,((ratep-ratez)+(ratem-ratez))/2),
            "odd_tau":integral(z,(ratep-ratem)/2)}

def summarize(v,ends):
    return {str(j):{k:{"endpoint":np.asarray(y[j]).tolist(),"max_abs":float(np.max(abs(y[:j+1])))} for k,y in v.items() if k!="a"} for j in ends}

def analyze(scratch,runs):
    design=make();c7=J("C7_RESTART.json");old=DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129"
    owner=json.loads((old/"C6_OWNER.json").read_text())
    nh0=owner["cases"]["ZERO"]["nh0_cm3"]
    for w in ("SHEAR_PLUS","SHEAR_MINUS"):
        np.testing.assert_allclose(owner["cases"][w]["nh0_cm3"],nh0,rtol=1e-14)
    csigma=J("C2_CONSTANTS.json")["c_sigma_T_m3_s"]
    rows={k:get(scratch,r)["rows"] for k,r in {**c7["runs"],**runs}.items()}
    out={};arrays={}
    for spec in design["time_refinement"]:
        w,v,s=(spec[k] for k in ("window","variant","split"))
        key=f"{w}__{v}__s{s}__n256";prev=f"{w}__{v}__s{s//2}__n256";a,b=rows[key],rows[prev]
        rec=compare(a,b,design["endpoints"])
        rate=optical_rate(a,nh0,csigma)-optical_rate(b,nh0,csigma)
        tau=integral(a,rate)
        for j in design["endpoints"]:rec[str(j)]["local_tau_difference"]={"endpoint":float(tau[j]),"max_abs":float(np.max(abs(tau[:j+1])))}
        out[key]={"compared_to":prev,"metrics":rec}
        arrays[key+"_rows"]=a
        print("TIME",key,"xe",rec["256"]["xe"],"source",rec["256"]["source_N_increment"],"tau",tau[-1],flush=True)
    # Matched-a shear response in the same z~6 local interval, including inherited IC.
    pairs={};contrasts={};pdata={}
    for s in (1,2):
        for v in (design["fixed_variants"] if s==1 else ["native","guard4"]):
            key=f"{v}_s{s}";p=pair(rows,v,s,nh0,csigma);pdata[key]=p
            for k,y in p.items():arrays[key+"_"+k]=y
            pairs[key]=summarize(p,design["endpoints"])
            base=pdata[f"native_s{s}"]
            if v!="native":contrasts[key+"_minus_native"]=summarize({k:y-base[k] for k,y in p.items() if k!="a"},design["endpoints"])
            if s==2:contrasts[key+"_minus_s1"]=summarize({k:y-pdata[v+"_s1"][k] for k,y in p.items() if k!="a"},design["endpoints"])
            print("PAIR",key,"even,odd,even increment",[pairs[key]["256"][k]["endpoint"] for k in ("even_xe","odd_xe","even_increment_xe")],flush=True)
    spatial={}
    for w in design["windows"]:
        for s in (1,2):
            a,b=[rows[f"{w}__{v}__s{s}__n256"] for v in ("guard4","native")]
            tau=integral(a,optical_rate(a,nh0,csigma)-optical_rate(b,nh0,csigma))
            spatial[f"{w}_s{s}"]={"local_tau_difference":float(tau[-1]),"xe_difference":float((a[-1,3:6]-b[-1,3:6])@CHARGE)}
    return {"runs":runs,"temporal":out,"paired_z6":pairs,"paired_contrasts":contrasts,"local_tau_guard_minus_native":spatial,"nh0_cm3":nh0,"c_sigma_T_m3_s":csigma,
            "counts":{"time_refinement_runs":len(runs),"macro_endpoints":sum(r["steps"] for r in runs.values()),"chemistry_stages":sum(r["chemistry_stages"] for r in runs.values()),"paired_variant_clock_cases":len(pairs)},
            "scope":"matched accepted endpoints; refined stage quadrature changes injected source slightly; local signed contrasts inherit original checkpoint states; trapezoid local depth only, no source qualification or sky substitution"},arrays

def main(scratch,workers):
    l,ref=reference();b=saved_builds(scratch);c7=J("C7_RESTART.json")
    args=[]
    for s in make()["time_refinement"]:
        w,v,n=(s[k] for k in ("window","variant","split"))
        e=get(scratch,c7["runs"][f"{w}__native__s1__n256"])["energy"]
        args.append((scratch,l,ref,b,w,v,n,256,True,e))
    runs=parallel(args,workers);out,arrays=analyze(scratch,runs)
    p=DOC/"C8_REFINEMENT.npz";np.savez_compressed(p,**arrays);out["npz_sha256"]=shafile(p)
    (DOC/"C8_REFINEMENT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);p.add_argument("--workers",type=int,default=3);a=p.parse_args();main(a.scratch,a.workers)
