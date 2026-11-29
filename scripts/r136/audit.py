"""Reexecute actual historical stage capture and all scoped numerical comparisons."""
import argparse,json
from pathlib import Path
import numpy as np
from scripts.r134.owner_sources import shafile
from scripts.r136.capture import load,run_window
from scripts.r136.verify_sources import DOC,inspect
from scripts.r136.study import analyze as study
from scripts.r136.chemistry import analyze as chemistry

def J(n):return json.loads((DOC/n).read_text())
def main(scratch):
    assert inspect()==J("SOURCE_IDENTITY.json")
    lock,old=load();cap=J("C6_CAPTURE.json")
    assert set(cap["windows"])==set(lock["windows"])
    stages=macro=0
    for tag,v in lock["windows"].items():
        r=cap["windows"][tag];ident=v["source_identity_sha256"];b=cap["builds"][ident]
        exe=scratch/("replay_"+ident[:12])/"rust/rei_microphysics/target/release/examples/r136_probe"
        assert shafile(exe)==b["binary_sha256"]
        assert shafile(Path("scripts/r136/probe_impl.rs"))==b["probe_impl_sha256"]
        assert shafile(Path("scripts/r136/probe.rs"))==b["probe_example_sha256"]
        p=scratch/(tag+"_stocks.npz");assert shafile(p)==r["capture_sha256"]
        fresh=run_window(scratch,tag,v,old,exe)
        with np.load(p,allow_pickle=False) as a:
            assert set(a.files)==set(fresh)
            for k,y in fresh.items():np.testing.assert_array_equal(y,a[k])
        stages+=len(fresh["stage"]);macro+=len(fresh["post"])
    assert stages==480 and macro==240
    for name,fn in (("C7_SPECTRAL",study),("C8_CHEMISTRY",chemistry)):
        o,a=fn(scratch);r=J(name+".json");p=DOC/(name+".npz")
        assert shafile(p)==r["npz_sha256"]
        assert o=={k:v for k,v in r.items() if k!="npz_sha256"}
        with np.load(p,allow_pickle=False) as saved:
            assert set(a)==set(saved.files)
            for k,x in a.items():np.testing.assert_array_equal(x,saved[k])
    s=J("C7_SPECTRAL.json");c=J("C8_CHEMISTRY.json")
    assert s["counts"]=={"half_stages":480,"grid_time_cases":300}
    assert c["counts"]=={"windows":15,"variants":60,"executed":60,"unresolved":0}
    out={"actual_windows_replayed":len(cap["windows"]),"macro_steps_replayed":macro,"half_stages_replayed":stages,"grid_time_cases_replayed":s["counts"]["grid_time_cases"],"chemistry_variants_replayed":c["counts"]["executed"],"maxima":s["maxima"],"chemistry_number_closure":c["max_number_closure_abs"],"chemistry_energy_residual_change_eV":c["max_energy_residual_change_abs_eV"],"scope":"same-host source/array replay, actual historical checkpoints and local counterfactual chemistry; no independent subagent, no global IVP"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print("AUDIT",json.dumps(out),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
