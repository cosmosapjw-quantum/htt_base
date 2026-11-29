"""Finite actual owner trajectories and compression/source comparison."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from scripts.r138.runner import J,reference,saved_builds,job,get,parallel,key,spec,FHE,FIELDS
from scripts.r138.verify_sources import DOC
from scripts.r138.plan import make
from scripts.r134.owner_sources import shafile
from common.threshold_spectral_remap import verner
from common.conservative_spectral_packets import source_split
CHARGE=np.array([1.,FHE,2*FHE])
def compare(a,b,ids):
    np.testing.assert_array_equal(a[:,:3],b[:,:3])
    d=a-b
    v={"species":d[:,3:6],"xe":d[:,3:6]@CHARGE,"T":d[:,6],"N":d[:,7],"U":d[:,8],"J2":d[:,13],"sigma":d[:,19:22],
       "boundary_N":d[:,26]-d[0,26],"source_N":d[:,22]-d[0,22],"source_U":d[:,23]-d[0,23],"photoevents":d[:,40:43]-d[0,40:43]}
    return {str(j):{k:{"end":np.asarray(x[j]).tolist(),"max_abs":float(np.max(abs(x[:j+1])))} for k,x in v.items()} for j in ids}
def endpoints(n):return [i for i in (16,32,64,256,1024) if i<=n]
def analyze(scratch,runs):
    l,_=reference();d=make();arrays={};rows={};rec={}
    for k,r in runs.items():
        z=get(scratch,r);rows[k]=z["rows"];arrays[k+"_rows"]=z["rows"];arrays[k+"_energy_final"]=z["energy_"+str(r["steps"])];arrays[k+"_stock_final"]=z["stock_"+str(r["steps"])]
    for w,r in l["windows"].items():
        n=r["steps"];a=rows[key(spec(w,"native",n))];rec[w]={}
        for v in d["variants"]:
            b=rows[key(spec(w,v,n))]
            # Same original injection and clock: exact input source arrays, actual source
            # ledger equality (all additions use same order on fixed time schedule).
            aa=get(scratch,runs[key(spec(w,v,n))]);bb=get(scratch,runs[key(spec(w,"native",n))])
            np.testing.assert_array_equal(aa["source_0"],bb["source_0"])
            np.testing.assert_array_equal(b[:,22:24],a[:,22:24])
            rec[w][v+"_minus_native"]=compare(b,a,endpoints(n))
        for v,u in (("guard8","guard4"),("packet4_two","packet4_one"),("packet8_two","packet4_two"),("packet4_two","guard4"),("packet8_two","guard8")):
            rec[w][v+"_minus_"+u]=compare(rows[key(spec(w,v,n))],rows[key(spec(w,u,n))],endpoints(n))
        for sp in d["moving"]:
            if sp["window"]!=w:continue
            k=key(sp)
            if k not in rows:continue
            m=rows[k];i=sp["steps"]
            np.testing.assert_array_equal(m[:,22:24],a[:i+1,22:24])
            for v in d["variants"]:
                rec[w][v+"_minus_moving"]=compare(rows[key(spec(w,v,n))][:i+1],m,[i])
        print("COMPARE",w,"endpoint",[(v,rec[w][v+"_minus_native"][str(n)]["xe"]["end"]) for v in d["variants"]],flush=True)
    return {"comparisons":rec,"same_clock_original_source_NU_byte_equal":True},arrays
def main(scratch,workers):
    l,ref=reference();b=saved_builds(scratch);d=make();assert d==J("DESIGN.json")
    base=J("C6_BASELINE.json")["runs"];runs={key(spec(w,"native",r["steps"])):base[key(spec(w,"native",r["steps"]))] for w,r in l["windows"].items()}
    args=[]
    for w,r in l["windows"].items():
        e=get(scratch,runs[key(spec(w,"native",r["steps"]))])["energy_0"]
        for v in d["variants"]:
            if v!="native":args.append((scratch,l,ref,b,spec(w,v,r["steps"]),e))
    runs.update(parallel(args,workers))
    failures={}
    for s in d["moving"]:
        try:k,r=job(scratch,l,ref,b,s);runs[k]=r
        except (RuntimeError,AssertionError,ValueError,subprocess.TimeoutExpired) as ex:
            failures[key(s)]=str(ex);print("MOVING unresolved",key(s),str(ex),flush=True)
    rec,a=analyze(scratch,runs)
    smoke=get(scratch,base[key(spec("ZERO_late","packet4_two",16))])["rows"]
    np.testing.assert_array_equal(smoke,get(scratch,runs[key(spec("ZERO_late","packet4_two",256))])["rows"][:17])
    p=DOC/"C7_PACKET.npz";np.savez_compressed(p,**a)
    out={"runs":runs,"moving_failures":failures,**rec,"columns":FIELDS,"npz_sha256":shafile(p),"counts":{"fixed_runs":len(l["windows"])*len(d["variants"]),"moving_runs":len(d["moving"])-len(failures),"macro_steps":sum(r["steps"] for r in runs.values()),"chemistry_stages":sum(r["chemistry_stages"] for r in runs.values())},"scope":"actual fixed historical endpoints; original source centroid injection; bounded packet compression; moving reference represented atoms only"}
    (DOC/"C7_PACKET.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],failures,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);p.add_argument("--workers",type=int,default=4);a=p.parse_args();main(a.scratch,a.workers)
