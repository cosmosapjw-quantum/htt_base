"""Read-only exact historical owner sources; private histories not published."""
import hashlib,json,subprocess
from pathlib import Path
from scripts.r134.verify_sources import DOC
REV="56dc609ea9b801c88d3364aed3eee140b3a20d46"
REPO=Path.home()/"worktrees/rei-htt-thomson-20261124"
OWNER="research/rei_axbi_owner_loop_20261115"
FIFTH="research/rei_igm_sync_20261116/approximation_validity/incremental_fifth"
PLUS="research/rei_igm_sync_20261116/plus_recovery/PLUS_COMPLETE_COMPOSITION_MANIFEST.json"
ROOT=Path.home()/"Dropbox/bianchi/rei_bianchi"
CASES=("ZERO","SHEAR_HALF_PLUS","SHEAR_HALF_MINUS","SHEAR_PLUS","SHEAR_MINUS")
FIELDS=("a","zbar","time_s","H_per_s","s_per_s","b","x_HII","x_HeII","x_HeIII","nH_proper_cm3","ne_proper_cm3","temperature_K","Gamma_HI_per_s","Gamma_HeI_per_s","Gamma_HeII_per_s","photon_n_per_H","photon_u_eV_per_H","x_HI","x_HeI")
def blob(path):return subprocess.check_output(["git","-C",str(REPO),"show",REV+":"+path])
def shafile(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def inspect():
    paths=[OWNER+"/INPUT_MANIFEST.json",OWNER+"/ORIGINAL_SCENARIO_LOCK.json",OWNER+"/physics_consumer.py",FIFTH+"/INTERPRETATION_AND_CONTRACT.md",FIFTH+"/results_five/five_case_abundances.csv.gz",FIFTH+"/results_five/responses_fixed_a.csv.gz",FIFTH+"/results_five/responses_fixed_t.csv.gz",FIFTH+"/reviews/AX08_FIVE_CASE_ADMISSION_REVIEW.md",PLUS]
    paths += ["rust/rei_microphysics/src/"+n for n in ("igm_rates.rs","igm_thermal.rs","axbi_sources.rs","axbi_driver.rs","group_rates.rs")]
    b={p:blob(p) for p in paths};m=json.loads(b[paths[0]]);plus=json.loads(b[PLUS]);rows={}
    for c in m["cases"]:
        d=ROOT/c["source_path"];receipt=d.parent/"COMPOSITION_RECEIPT.json";r=json.loads(receipt.read_text())
        assert r["output_sha256"]["history.csv"]==c["sha256"]
        assert d.stat().st_size==c["bytes"] and (d.parent/"ledgers.csv").is_file()
        assert shafile(d.parent/"source_identity.txt")==c["source_identity_sha256"]
        identity=(d.parent/"source_identity.txt").read_bytes()
        for n in ("igm_rates.rs","igm_thermal.rs","axbi_sources.rs"):assert b["rust/rei_microphysics/src/"+n] in identity,n
        rows[c["id"]]={"history_path":str(d),"history_expected_sha256":c["sha256"],"rows":c["rows"],"q_ref":c["q_ref"],"ledger_path":str(d.parent/"ledgers.csv"),"ledger_expected_sha256":r["output_sha256"]["ledgers.csv"],"composition_receipt_sha256":shafile(receipt),"source_identity_sha256":c["source_identity_sha256"]}
    seg=[]
    for j,v in enumerate(plus["inputs"]):
        d=Path(v["source_remote_path"]);assert d.stat().st_size==v["bytes"] and (d.parent/"ledgers.csv").is_file()
        identity=(d.parent/"source_identity.txt").read_bytes()
        for n in ("igm_rates.rs","igm_thermal.rs","axbi_sources.rs"):assert b["rust/rei_microphysics/src/"+n] in identity,n
        seg.append({"history_path":str(d),"history_expected_sha256":v["sha256"],"raw_rows":v["raw_rows"],"added_rows":v["added_rows"],"ledger_path":str(d.parent/"ledgers.csv"),"source_identity_sha256":sha(identity)})
    rows["SHEAR_PLUS"]={"segments":seg,"rows":plus["admission"]["rows"],"q_ref":.01,"history_expected_sha256":plus["admission"]["sha256"],"history_expected_bytes":plus["admission"]["bytes"],"unsupported_rows_excluded":47}
    return {"revision":REV,"git_blobs":{p:sha(v) for p,v in b.items()},"cases":rows,"scope":"four exact expected history/ledger digests and plus admitted segments; actual large file hashes and numerical validation C6; source-identity includes exact rate/source/thermal text"}
if __name__=="__main__":print(json.dumps(inspect(),indent=2,allow_nan=False))
