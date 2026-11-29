"""Match original z20 IC and late z6 checkpoints to exact archived owner history."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.r134.owner_sources import shafile
from scripts.r134.owner_audit import compose_plus
from scripts.r135.owner_lock import locked,DIRS
from scripts.r138.verify_sources import DOC
OLD=DOC.parent/"R137_MULTISTEP_SPECTRAL_OWNER_20261129"
CASES=("ZERO","SHEAR_PLUS","SHEAR_MINUS")
FIELDS=("a","time_s","H_per_s","x_HII","x_HeII","x_HeIII","temperature_K","photon_n_per_H","photon_u_eV_per_H")
TAGS=tuple(w+"_"+ep for ep in ("early","late") for w in CASES)
def make_lock(scratch):
    prior=json.loads((OLD/"OWNER_LOCK.json").read_text());assert shafile(OLD/"C2_REFERENCE.npz")==prior["reference_sha256"]
    with np.load(OLD/"C2_REFERENCE.npz",allow_pickle=False) as a:old={k:a[k] for k in a.files}
    l=locked();old135=DOC.parent/"R135_STAGE_CLOCK_DECOMPOSITION_20261129";assert l==json.loads((old135/"OWNER_LOCK.json").read_text())
    rows={};arrays={};hist={}
    for case in CASES:
        r=l["owner_lock"]["cases"][case];path=compose_plus(scratch,r) if "segments" in r else Path(r["history_path"]);assert shafile(path)==r["history_expected_sha256"]
        x=pd.read_csv(path,usecols=list(FIELDS),nrows=1025,float_precision="round_trip")[list(FIELDS)].to_numpy();assert x.shape==(1025,9) and np.all(np.diff(x[:,0])>0)
        assert x[0,0]==1/21 and x[0,1]==0 and np.array_equal(x[0,3:6],[.0002,0,0]) and np.all(x[0,7:9]==0.)
        root=DIRS[case][0];q=next(v for v in l["checkpoint_roots"][case] if v["root"]==str(root))
        assert shafile(root/"config.cfg")==q["config_sha256"] and shafile(root/"source_identity.txt")==q["source_identity_sha256"]
        early=case+"_early";arrays[early+"_history"]=x
        cps={}
        for i in (60,240,480,960):
            cp=root/"checkpoints"/f"{i:08d}.txt";v=cp.read_text().splitlines();a=np.array([float(t) for t in v[1].split()]);assert int(v[2].split()[0])==i
            np.testing.assert_array_equal(a[[0,1,3,4,5]],x[i,[0,1,3,4,5]])
            arrays[early+"_cp"+str(i)+"_ledger"]=np.array([float(t) for t in v[3].split()]);arrays[early+"_cp"+str(i)+"_photons"]=np.array([float(t) for t in v[4].split()])
            cps[str(i)]={"path":str(cp),"sha256":shafile(cp)}
        rows[early]={"case":case,"epoch":"early","steps":1024,"checkpoint_path":None,"source_root":str(root),"source_identity_sha256":q["source_identity_sha256"],"config_sha256":q["config_sha256"],"checkpoints":cps,"source_history_sha256":r["history_expected_sha256"]}
        late=case+"_late";tag=case+"_z6.0";v=prior["windows"][tag];cp=Path(v["checkpoint_path"])
        assert shafile(cp)==v["checkpoint_sha256"]
        rows[late]={"case":case,"epoch":"late","steps":256,"checkpoint_path":str(cp),"checkpoint_sha256":v["checkpoint_sha256"],"source_root":str(cp.parent.parent),"source_identity_sha256":v["source_identity_sha256"],"config_sha256":v["config_sha256"],"checkpoints":v["additional_checkpoints"],"source_history_sha256":r["history_expected_sha256"]}
        for k,y in old.items():
            if k.startswith(tag+"_"):arrays[late+k[len(tag):]]=y
        hist[case]={"sha256":r["history_expected_sha256"],"rows":r["rows"],"plus_composed":"segments" in r}
    for ep in ("early","late"):
        for case in CASES[1:]:np.testing.assert_array_equal(arrays[case+"_"+ep+"_history"][:,0],arrays["ZERO_"+ep+"_history"][:,0])
    for k,v in rows.items():
        x=arrays[k+"_history"];q=scratch/(k+"_endpoints.txt");q.write_text("".join(format(y,".17e")+"\n" for y in x[1:,0]))
        v["endpoint_sha256"]=shafile(q);v["z_range"]=(1/x[[0,-1],0]-1).tolist()
    p=DOC/"C2_REFERENCE.npz";np.savez_compressed(p,**arrays)
    out={"windows":rows,"histories":hist,"reference_sha256":shafile(p),"R137_reference_sha256":prior["reference_sha256"],"R137_owner_lock_sha256":shafile(OLD/"OWNER_LOCK.json"),"fields":list(FIELDS)}
    (DOC/"OWNER_LOCK.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("locked",len(rows),"windows",sum(v["steps"] for v in rows.values()),"endpoints",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();make_lock(a.scratch)
