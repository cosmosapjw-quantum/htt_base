"""Restore R147 exact native binaries and actual source inputs."""
from scripts.r148.common import *
def restore(s):
    l=read("INPUT_LOCK.json");a=l["R147_archive"];assert sha(a["path"])==a["sha256"]
    names=["run/binaries/"+k for k in ("homogeneous_sky","bass_ionization","htt_r145_visibility")]
    names+=["run/hyrec_xe_1600.tsv","run/AX08.csv.gz"]
    names+=["run/arms/"+k+".tsv" for k in ("raw","REC_full","REC_shape","REI_full","REI_shape","REI_PLUS","REI_MINUS","I_actual")]
    names+=["run/tables/r147_own_VIh_"+k+".tsv" for k in ("REC","raw")]
    hashes={}
    with tarfile.open(a["path"]) as t:
        for n in names:
            m=t.getmember(n);assert m.isfile();p=s/n.removeprefix("run/");p.parent.mkdir(parents=True,exist_ok=True)
            with t.extractfile(m) as f:p.write_bytes(f.read())
            assert sha(p)==a["members_sha256"][n];hashes[str(p.relative_to(s))]=sha(p)
            if n.startswith("run/binaries/"):p.chmod(0o700)
    (s/"AX08.csv").write_bytes(gzip.decompress((s/"AX08.csv.gz").read_bytes()))
    r=l["producers"]["rei"]
    for n,k in (("OVERLAP.npz","overlap_sha256"),("OVERLAP.json","overlap_json_sha256"),("RUN.json","run_sha256")):
        p=s/n;p.write_bytes(sp.check_output(["git","-C",r["repo"],"show",r["commit"]+":"+r["science"]+"/"+n]));assert sha(p)==l[k];hashes[n]=sha(p)
    return {"scratch":str(s),"binaries":{k:{"path":str(s/"binaries"/k),"sha256":hashes["binaries/"+k]} for k in ("homogeneous_sky","bass_ionization","htt_r145_visibility")},"members":hashes,"scope":"R147 exact executable triplet; current production trees/extras/includes identical"}
def load():
    l=read("INPUT_LOCK.json");b=read("C2_RESTORE.json");s=Path(b["scratch"])
    for k,h in b["members"].items():assert sha(s/k)==h
    return l,b,s
