"""Separate spectral compression, persistent source quadrature, and time control."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid
from common.threshold_spectral_remap import verner
from common.conservative_spectral_packets import source_split,compress
from scripts.r138.runner import J,reference,saved_builds,get,job,parallel,key,spec,FIELDS,FHE
from scripts.r138.study import compare,endpoints,CHARGE
from scripts.r138.verify_sources import DOC
from scripts.r138.plan import make
from scripts.r134.owner_sources import shafile
BIND=np.array([13.598434599702,24.587389011,54.41776])
def bb_moments(parent,kt,q,order=64):
    """Independent GL integration on exact original log-energy source cells."""
    zz,ww=np.polynomial.legendre.leggauss(order);parts=[];moment=np.zeros(8)
    for p in parent:
        edges=np.geomspace(p[0],p[1],q+1);edges[[0,-1]]=p[:2]
        for a,b in zip(edges[:-1],edges[1:]):
            e=(a+b)/2+(b-a)*zz/2;n=(b-a)*ww/2*e**2/np.expm1(e/kt);N=n.sum();U=n@e;sig=verner(e)
            moment+=np.r_[N,U,n@sig,n@(sig*(e[:,None]-BIND))]
            parts.append([a,b,U/N,N])
    a=np.array(parts);a[:,3]/=moment[0]
    return a,moment/moment[0]
def atomic_moments(a):
    e=a[:,2];n=a[:,3];s=verner(e)
    return np.r_[n.sum(),n@e,n@s,n@(s*(e[:,None]-BIND))]
def source_audit(scratch,rows):
    d=make();base=rows[key(spec("ZERO_early","native",1024))];parent=base["source_0"].reshape(-1,4);kt=float(base["kt_0"][0])
    _,reference64=bb_moments(parent,kt,1,64);_,reference32=bb_moments(parent,kt,1,32)
    out={};arrays={"parent":parent,"GL64":reference64,"GL32":reference32}
    for q in (1,2,4):
        a=parent if q==1 else rows[key(spec("ZERO_early","packet4_two",1024,1,q))]["source_0"].reshape(-1,4)
        high,ref=bb_moments(parent,kt,q);oracle=source_split(parent,high,q)
        np.testing.assert_allclose(a[:,3].reshape(-1,q).sum(1),parent[:,3],rtol=5e-14,atol=0.)
        np.testing.assert_allclose((a[:,2]*a[:,3]).reshape(-1,q).sum(1),parent[:,2]*parent[:,3],rtol=5e-14,atol=0.)
        # Independent high-order source shape vs owner's Simpson-32 per-cell approximation.
        np.testing.assert_allclose(a[:,:2],oracle[:,:2],rtol=5e-15,atol=1e-13)
        o=atomic_moments(a);err=(o-reference64)/reference64
        out[str(q)]={"nodes":len(a),"moments":o.tolist(),"relative_to_GL64":err.tolist(),"parent_N_rel":float(np.max(abs(a[:,3].reshape(-1,q).sum(1)/parent[:,3]-1))),"parent_U_rel":float(np.max(abs((a[:,2]*a[:,3]).reshape(-1,q).sum(1)/(parent[:,2]*parent[:,3])-1))),"independent_centroid_abs_eV":float(np.max(abs(a[:,2]-oracle[:,2]))),"independent_fraction_rel":float(np.max(abs(a[:,3]/oracle[:,3]-1)))}
        arrays["source_"+str(q)]=a;arrays["oracle_"+str(q)]=oracle
        print("SOURCE QUAD",q,err.tolist(),flush=True)
    return {"kt_eV":kt,"moments":["N","U","sigma_HI","sigma_HeI","sigma_HeII","heat_HI","heat_HeI","heat_HeII"],"GL64":reference64.tolist(),"GL32_64_max_relative":float(np.max(abs(reference32/reference64-1))),"source_rules":out},arrays
def opt(a,nh0,csigma):return csigma*nh0*1e6/a[:,0]**3/a[:,2]*(a[:,3:6]@CHARGE)
def integrate(a,v):return cumulative_trapezoid(v,np.log(a[:,0]),axis=0,initial=0.)
def pair(rows,ep,v,n,nh0,csigma):
    z,p,m=[rows[key(spec(w+"_"+ep,v,n))]["rows"] for w in ("ZERO","SHEAR_PLUS","SHEAR_MINUS")]
    np.testing.assert_array_equal(z[:,0],p[:,0]);np.testing.assert_array_equal(z[:,0],m[:,0])
    e=((p[:,3:6]-z[:,3:6])+(m[:,3:6]-z[:,3:6]))/2;o=(p[:,3:6]-m[:,3:6])/2
    x=e@CHARGE;y=o@CHARGE
    tz,tp,tm=(opt(a,nh0,csigma) for a in (z,p,m))
    # Accepted macro increments, not implicit half-stage capture.
    lz,lp,lm=(np.diff(a[:,22:46],axis=0) for a in (z,p,m))
    return {"even_xe":x,"odd_xe":y,"even_evolution_xe":x-x[0],"odd_evolution_xe":y-y[0],"even_tau":integrate(z,((tp-tz)+(tm-tz))/2),"odd_tau":integrate(z,(tp-tm)/2),"even_macro_ledger":((lp-lz)+(lm-lz))/2,"odd_macro_ledger":(lp-lm)/2}
def summ(v):
    return {k:{"end":np.asarray(x[-1]).tolist(),"max_abs":float(np.max(abs(x)))} for k,x in v.items()}
def analyze(scratch,runs,failures):
    l,_=reference();d=make();c7=J("C7_PACKET.json");allr={**c7["runs"],**runs};rows={k:get(scratch,r) for k,r in allr.items()}
    nh0=J("C2_CONSTANTS.json")["c_sigma_T_m3_s"] # csigma separate
    csigma=nh0;nh0=json.loads((DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129"/"C6_OWNER.json").read_text())["cases"]["ZERO"]["nh0_cm3"]
    result,arrays=source_audit(scratch,rows);pairs={};contrasts={};comparisons={};adaptive={}
    for ep,n in (("early",1024),("late",256)):
        a0=pair(rows,ep,"native",n,nh0,csigma)
        for v in d["variants"]:
            p=pair(rows,ep,v,n,nh0,csigma);tag=ep+"_"+v;pairs[tag]=summ(p)
            contrasts[tag]=summ({k:x-a0[k] for k,x in p.items()})
            for k,x in p.items():arrays[tag+"_"+k]=x
            print("PAIR",tag,"even",p["even_xe"][-1],"increment",p["even_evolution_xe"][-1],"odd",p["odd_xe"][-1],"tau",p["even_tau"][-1],flush=True)
    for k,r in runs.items():
        a=rows[k]["rows"];n=r["steps"];w=r["window"];v=r["variant"]
        arrays[k+"_rows"]=a;arrays[k+"_energy_final"]=rows[k]["energy_"+str(n)];arrays[k+"_stock_final"]=rows[k]["stock_"+str(n)]
        if r["adaptive"]:
            adaptive[k]={"a_end":float(a[-1,0]),"z_range":r["z_range"],"min_dln_a":float(np.min(np.diff(np.log(a[:,0])))),"max_dln_a":float(np.max(np.diff(np.log(a[:,0])))),"rejects":r["packet_audit"][7],"attempts":r["packet_audit"][8],"rhs_evaluations":r["rhs_evaluations"]}
            print("ADAPTIVE",k,adaptive[k],flush=True);continue
        b=rows[key(spec(w,v,n))]["rows"];rec=compare(a,b,endpoints(n))
        tau=integrate(a,opt(a,nh0,csigma)-opt(b,nh0,csigma))
        rec["tau_end"]=float(tau[-1]);comparisons[k]=rec
        print("REFINE",k,"xe",rec[str(n)]["xe"],"sourceN",rec[str(n)]["source_N"],"tau",tau[-1],flush=True)
    out={"runs":runs,"failures":failures,"source_audit":result,"matched_a_pairs":pairs,"pair_contrasts_vs_native":contrasts,"refinements":comparisons,"adaptive":adaptive,
         "counts":{"time_source_fixed_runs":sum(not r["adaptive"] for r in runs.values()),"adaptive_runs":sum(r["adaptive"] for r in runs.values()),"paired_cases":len(pairs),"macro_steps":sum(r["steps"] for r in runs.values() if not r["adaptive"]),"fixed_chemistry_stages":sum(r["chemistry_stages"] or 0 for r in runs.values())},
         "scope":"original source parent N/U conserved; independent blackbody quadrature; local time/source and actual matched-a even/odd; macro increments not half-stage paired JVP; no full adaptive or coupled history"}
    return out,arrays
def main(scratch,workers):
    l,ref=reference();b=saved_builds(scratch);d=make();c7=J("C7_PACKET.json")
    args=[]
    for s in d["refinements"]:
        e=get(scratch,c7["runs"][key(spec(s["window"],"native",l["windows"][s["window"]]["steps"]))])["energy_0"];args.append((scratch,l,ref,b,s,e))
    runs=parallel(args,workers);fail={}
    for s in d["adaptive"]:
        e=get(scratch,c7["runs"][key(spec(s["window"],"native",l["windows"][s["window"]]["steps"]))])["energy_0"]
        try:k,r=job(scratch,l,ref,b,s,e);runs[k]=r
        except (RuntimeError,AssertionError,ValueError,subprocess.TimeoutExpired) as ex:fail[key(s)]=str(ex);print("ADAPTIVE unresolved",key(s),str(ex),flush=True)
    out,a=analyze(scratch,runs,fail);p=DOC/"C8_REFINEMENT.npz";np.savez_compressed(p,**a);out["npz_sha256"]=shafile(p)
    (DOC/"C8_REFINEMENT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],fail,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);p.add_argument("--workers",type=int,default=4);a=p.parse_args();main(a.scratch,a.workers)
