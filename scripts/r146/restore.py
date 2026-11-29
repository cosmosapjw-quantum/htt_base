"""Recover exact R145 executables and immutable source inputs."""
from scripts.r146.common import *
def restore(s):
    l=read("INPUT_LOCK.json");a=l["R145_archive"];assert sha(a["path"])==a["sha256"]
    keys=["binaries/homogeneous_sky","binaries/bass_ionization","binaries/htt_r145_visibility","run/hyrec_xe_1600.tsv","run/AX08.csv.gz"]
    # Preserve exact historical table and binary inputs for parity and attribution.
    keys.extend(n for n in a["members_sha256"] if n.startswith("run/tables/") and "_1600_" in n and n.endswith(".tsv") and not n.endswith(("_rec.tsv","_merged_raw.tsv")))
    members={}
    with tarfile.open(a["path"]) as t:
        for k in keys:
            m=t.getmember(k);assert m.isfile()
            dest=s/(k if k.startswith("binaries/") else k.removeprefix("run/"))
            dest.parent.mkdir(parents=True,exist_ok=True)
            with t.extractfile(m) as f:dest.write_bytes(f.read())
            assert sha(dest)==a["members_sha256"][k]
            members[str(dest.relative_to(s))]=sha(dest)
            if k.startswith("binaries/"):dest.chmod(0o700)
    (s/"AX08.csv").write_bytes(gzip.decompress((s/"AX08.csv.gz").read_bytes()))
    r=l["producers"]["rei"]
    for n,k in (("OVERLAP.npz","overlap_sha256"),("OVERLAP.json","overlap_json_sha256")):
        p=s/n;p.write_bytes(sp.check_output(["git","-C",r["repo"],"show",r["commit"]+":"+r["science"]+"/"+n]));assert sha(p)==l[k]
    b={k:{"path":str(s/"binaries"/k),"sha256":members["binaries/"+k]} for k in ("homogeneous_sky","bass_ionization","htt_r145_visibility")}
    return {"scratch":str(s),"binaries":b,"members":members,"overlap_sha256":sha(s/"OVERLAP.npz"),"scope":"R145 exact executable bytes; current C4AD production crate/extras/includes equal"}
def load():
    l=read("INPUT_LOCK.json");b=read("C2_RESTORE.json");s=Path(b["scratch"])
    for r in b["binaries"].values():assert sha(r["path"])==r["sha256"]
    return l,b,s
