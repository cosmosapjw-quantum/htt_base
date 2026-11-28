import json,subprocess,hashlib
from pathlib import Path
from scripts.r134.owner_sources import inspect,blob,sha,shafile,ROOT,REPO,REV
from scripts.r135.verify_sources import DOC
BASE=ROOT/"research/axbi_goal_20261014/runs"
ZBASE=BASE/"flrw/32d11e733155"
PBASE=BASE/"paired/32d11e733155"
DIRS={"ZERO":[ZBASE/"ZERO",ZBASE/"ZERO_continuation_001"],"SHEAR_MINUS":[PBASE/"SHEAR_MINUS",PBASE/"SHEAR_MINUS_continuation_001"],"SHEAR_PLUS":[PBASE/"SHEAR_PLUS",PBASE/"SHEAR_PLUS_continuation_001",Path.home()/"Dropbox/bianchi/rei_ax08_plus_recovery_20261115/SHEAR_PLUS_continuation_002"]}
COMPONENTS=["rust/rei_microphysics/src/"+f+".rs" for f in ("axbi_driver","axbi_background","axbi_sources","axbi_rates","igm_rates","igm_thermal","igm_state","igm_background","atomic_provider","bianchi_i","hhe_events")]+["rust/rei_microphysics/examples/axbi_reionization.rs","rust/rei_microphysics/src/lib.rs","rust/rei_microphysics/Cargo.toml","docs/fastest_track_chat/REI-AXBI-GOAL-20261014/OUTPUT_CONTRACT.json","research/axbi_goal_20261014/scenario/SCENARIO_LOCK.json","research/axbi_goal_20261014/scenario/AX05_NUMERICAL_CONTRACT.md"]
def locked():
    r=DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129"
    x=inspect();assert x==json.loads((r/"OWNER_INPUT_LOCK.json").read_text())
    c={}
    for case,dirs in DIRS.items():
        rows=[]
        for d in dirs:
            p=d/"source_identity.txt";b=p.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n")
            assert len(b)==len(COMPONENTS)
            data={n:{"source_sha256":sha(v),"git_sha256":sha(blob(n)),"identical":v==blob(n)} for n,v in zip(COMPONENTS,b)}
            # Historical driver differences are three allocation-only lines;
            # lib has later module declarations. Replay uses saved bytes.
            assert all(v["identical"] for n,v in data.items() if not n.endswith(("axbi_driver.rs","lib.rs")))
            fs=sorted((d/"checkpoints").glob("*.txt"));assert fs
            rows.append({"root":str(d),"source_identity_sha256":shafile(p),"config_sha256":shafile(d/"config.cfg"),"checkpoint_count":len(fs),"first_checkpoint":fs[0].name,"last_checkpoint":fs[-1].name,"components":data})
        c[case]=rows
    return {"owner_lock":x,"checkpoint_roots":c,"prior_C6_sha256":shafile(r/"C6_OWNER.json"),"prior_C7_sha256":shafile(r/"C7_TRANSFER.json"),"prior_C9_sha256":shafile(r/"C9_AUDIT.json"),"historical_git_rev":REV,"scope":"read-only original source identity and checkpoint roots; actual selected checkpoint hashes in C7"}
if __name__=="__main__":print(json.dumps(locked(),indent=2,allow_nan=False))
