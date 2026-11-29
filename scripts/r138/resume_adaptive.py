"""One targeted recovery of historical checkpoint's expired allocation limits."""
import argparse,json
from pathlib import Path
import numpy as np
from scripts.r138.runner import J,reference,saved_builds,job,get,key,spec
from scripts.r138.verify_sources import DOC
from scripts.r134.owner_sources import shafile
def main(scratch):
    l,ref=reference();b=saved_builds(scratch);c=J("C8_REFINEMENT.json")
    w="ZERO_late";e=get(scratch,J("C7_PACKET.json")["runs"][key(spec(w,"native",256))])["energy_0"]
    runs={};arrays={};failures={}
    for v in ("native","guard4"):
        old=spec(w,v,128,adaptive=True);k=key(old);assert 'AXBI_STEP_CAP' in c["failures"][k]
        s={**old,"resume_caps":True}
        try:
            name,r=job(scratch,l,ref,b,s,e);runs[name]=r
            z=get(scratch,r);arrays[name+"_rows"]=z["rows"];arrays[name+"_energy_final"]=z["energy_128"];arrays[name+"_stock_final"]=z["stock_128"]
        except (RuntimeError,AssertionError,ValueError) as ex:failures[key(s)]=str(ex)
    p=DOC/"C9_ADAPTIVE_RECOVERY.npz";np.savez_compressed(p,**arrays)
    out={"initial_failures":c["failures"],"runs":runs,"retry_failures":failures,"npz_sha256":shafile(p),"scope":"only cumulative max_steps/max_attempts resource allocations changed in scratch config; exact checkpoint, physics and local error target unchanged; independent accepted schedules, not matched endpoints"}
    (DOC/"C9_ADAPTIVE_RECOVERY.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("RECOVERED",len(runs),failures,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
