"""Restore R146 exact native binaries, actual source tables and current C4AE overlap."""
from scripts.r147.common import *
def restore(s):
    l=read("INPUT_LOCK.json");a=l["R146_archive"];assert sha(a["path"])==a["sha256"]
    names=["run/binaries/"+k for k in ("homogeneous_sky","bass_ionization","htt_r145_visibility")]
    names+=["run/hyrec_xe_1600.tsv","run/AX08.csv.gz","run/skies/regen_FLRW/recombination.tsv"]
    names+=["run/tables/r146_new_"+k+".tsv" for k in ("raw_ZERO","raw_SHEAR_PLUS","raw_SHEAR_MINUS","I_ZERO","VIIh_ZERO")]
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
        p=s/n;p.write_bytes(sp.check_output(["git","-C",r["repo"],"show",r["commit"]+":"+r["science"]+"/"+n]));assert sha(p)==l[k]
    return {"scratch":str(s),"binaries":{k:{"path":str(s/"binaries"/k),"sha256":hashes["binaries/"+k]} for k in ("homogeneous_sky","bass_ionization","htt_r145_visibility")},"members":hashes,"scope":"R146 byte-identical executable triplet with current producer production trees identical"}
def load():
    l=read("INPUT_LOCK.json");b=read("C2_RESTORE.json");s=Path(b["scratch"])
    for k,h in b["members"].items():assert sha(s/k)==h
    return l,b,s
