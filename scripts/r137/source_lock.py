"""Exact historical checkpoints, 256 accepted endpoints and saved gas/stock references."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.r134.owner_sources import shafile
from scripts.r134.owner_audit import compose_plus
from scripts.r135.owner_lock import locked
from scripts.r137.verify_sources import DOC
OLD=DOC.parent/"R136_THRESHOLD_SPECTRAL_REMAP_20261129"
TAGS=("ZERO_z8.0","ZERO_z6.0","ZERO_z4.5","SHEAR_PLUS_z6.0","SHEAR_MINUS_z6.0")
FIELDS=("a","time_s","H_per_s","x_HII","x_HeII","x_HeIII","temperature_K","photon_n_per_H","photon_u_eV_per_H")
def lock(scratch):
    prior=json.loads((OLD/"OWNER_LOCK.json").read_text())
    assert locked()==prior["historical_owner_lock"]
    ref=DOC.parent/"R135_STAGE_CLOCK_DECOMPOSITION_20261129"
    assert shafile(ref/"C7_REPLAY.json")==prior["R135_replay_json_sha256"]
    assert shafile(ref/"C7_REPLAY.npz")==prior["R135_replay_npz_sha256"]
    old=np.load(ref/"C7_REPLAY.npz",allow_pickle=False)
    source=prior["historical_owner_lock"]["owner_lock"]["cases"]
    hs={};a={};rows={}
    for case in ("ZERO","SHEAR_PLUS","SHEAR_MINUS"):
        r=source[case]
        hist=compose_plus(scratch,r) if "segments" in r else Path(r["history_path"])
        assert shafile(hist)==r["history_expected_sha256"]
        hist_data=pd.read_csv(hist,usecols=list(FIELDS),float_precision="round_trip")
        assert len(hist_data)==r["rows"]
        hs[case]={"history_expected_sha256":r["history_expected_sha256"],"rows":len(hist_data),"composed_from_admitted_segments":"segments" in r}
        for tag in TAGS:
            v=prior["windows"][tag]
            if v["case"]!=case:continue
            cp=Path(v["checkpoint_path"]);root=cp.parent.parent
            assert shafile(cp)==v["checkpoint_sha256"] and shafile(root/"config.cfg")==v["config_sha256"] and shafile(root/"source_identity.txt")==v["source_identity_sha256"]
            i=v["checkpoint_index"];x=hist_data.iloc[i:i+257][list(FIELDS)].to_numpy()
            assert x.shape==(257,len(FIELDS)) and np.all(np.diff(x[:,0])>0)
            mat=old[tag+"_macro"];np.testing.assert_array_equal(x[1:17,0],mat[:,27]);np.testing.assert_array_equal(x[1:17,3:8],mat[:,52:57])
            cps={}
            for j in (0,60,120,180,240):
                p=cp.parent/(f"{i+j:08d}.txt");assert p.is_file()
                lines=p.read_text().splitlines();assert lines[0]=="AXBI_CHECKPOINT_V2"
                h=np.array([float(z) for z in lines[1].split()]);assert int(lines[2].split()[0])==i+j
                np.testing.assert_array_equal(h[[0,1,3,4,5]],x[j,[0,1,3,4,5]])
                cps[str(j)]={"path":str(p),"sha256":shafile(p)}
                a[tag+"_cp"+str(j)+"_ledger"]=np.array([float(y) for y in lines[3].split()])
                a[tag+"_cp"+str(j)+"_photons"]=np.array([float(y) for y in lines[4].split()])
            a[tag+"_history"]=x;a[tag+"_R135_photo16"]=mat[:,57:60]
            (scratch/(tag+"_endpoints.txt")).write_text("".join(format(y,".17e")+"\n" for y in x[1:,0]))
            rows[tag]={**{k:v[k] for k in ("case","target_z","checkpoint_index","checkpoint_path","checkpoint_sha256","config_sha256","source_identity_sha256")},"additional_checkpoints":cps,"endpoint_sha256":shafile(scratch/(tag+"_endpoints.txt")),"z_range":[float(1/x[0,0]-1),float(1/x[-1,0]-1)],"steps":256}
    for tag in ("SHEAR_PLUS_z6.0","SHEAR_MINUS_z6.0"):np.testing.assert_array_equal(a[tag+"_history"][:,0],a["ZERO_z6.0_history"][:,0])
    p=DOC/"C2_REFERENCE.npz";np.savez_compressed(p,**a)
    out={"histories":hs,"windows":rows,"field_order":list(FIELDS),"reference_sha256":shafile(p),"R136_owner_lock_sha256":shafile(OLD/"OWNER_LOCK.json"),"R135_replay_sha256":prior["R135_replay_npz_sha256"],"scope":"actual admitted historical source 256-step references and 25 checkpoints; raw source not mutated"}
    (DOC/"OWNER_LOCK.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("locked",len(rows),"windows, 25 checkpoint states, 1280 endpoints",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();lock(a.scratch)
