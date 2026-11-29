"""Export exact current producer crate Git trees, compile using R120 locked dependency overlay."""
import io,tarfile,gzip,subprocess as sp,json,hashlib
from pathlib import Path
import numpy as np
from scripts.r145.common import DOC,R120,ROOT,read,write,sha
def blob(r,path):return sp.check_output(["git","-C",r["repo"],"show",r["commit"]+":"+path])
def export(raw,p):
    p.mkdir(parents=True,exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(p,filter="data")
def prepare(scratch):
    l=read("INPUT_LOCK.json");s=Path(scratch)
    paths={"bass":s/"bass_repo/_rustcore","rec":s/"rec","rei":s/"rei_repo/rust/rei_microphysics"}
    for k,r in l["producers"].items():
        def g(*a):return sp.check_output(["git","-C",r["repo"],*a])
        assert g("rev-parse",r["commit"]+":"+r["crate"]).decode().strip()==r["crate_tree"]
        export(g("archive",r["commit"]+":"+r["crate"]),paths[k])
        for rel,h in r.get("extra_trees",{}).items():
            assert g("rev-parse",r["commit"]+":"+rel).decode().strip()==h
            export(g("archive",r["commit"],rel),s/"bass_repo")
        for rel,h in r.get("external_includes",{}).items():
            raw=blob(r,rel);assert hashlib.sha256(raw).hexdigest()==h
            p=s/"rei_repo"/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    for fn,stem in (("Cargo.toml","BASS_CARGO"),("Cargo.lock","BASS_LOCK")):
        ext=".toml" if fn.endswith(".toml") else ".lock";p=paths["bass"]/fn
        assert p.read_bytes()==(R120/(stem+"_ORIGINAL"+ext)).read_bytes()
        p.write_bytes((R120/(stem+"_OVERLAY"+ext)).read_bytes())
    # Only a new HTT-owned example is added to the scratch export.
    p=paths["bass"]/"examples/htt_r145_visibility.rs"
    assert not p.exists();p.write_bytes((ROOT/"scripts/r145/visibility.rs").read_bytes())
    b=l["R120_backup"];assert sha(b["path"])==b["sha256"]
    with tarfile.open(b["path"]) as t:
        for n in ("hyrec_xe_1600.tsv","AX08.csv.gz"):
            p=s/n;p.write_bytes(t.extractfile(n).read());assert sha(p)==b["members_sha256"][n]
    (s/"AX08.csv").write_bytes(gzip.decompress((s/"AX08.csv.gz").read_bytes()))
    for n,k in (("OVERLAP.npz","current_REI_overlap_sha256"),("OVERLAP.json","current_REI_overlap_json_sha256")):
        r=l["producers"]["rei"];p=s/n;p.write_bytes(blob(r,r["science"]+"/"+n));assert sha(p)==l[k]
    return paths
def build(s):
    paths=prepare(s);out={}
    for k,ex in (("bass","homogeneous_sky"),("rei","bass_ionization"),("bass","htt_r145_visibility")):
        cmd=["cargo","build","--offline","--locked","--release","--manifest-path",str(paths[k]/"Cargo.toml"),"--target-dir",str(s/"target"),"--example",ex]
        r=sp.run(cmd,capture_output=True,text=True);p=s/(ex+".build.log");p.write_text(r.stdout+r.stderr)
        if r.returncode:raise RuntimeError(r.stderr[-5000:])
        b=s/"target/release/examples"/ex;out[ex]={"path":str(b),"sha256":sha(b),"cmd":cmd,"build_log_sha256":sha(p)}
        print("BUILD",ex,out[ex]["sha256"],flush=True)
    return {"scratch":str(s),"binaries":out,"crate_trees":{k:r["crate_tree"] for k,r in read("INPUT_LOCK.json")["producers"].items()},"rustc":sp.check_output(["rustc","--version"],text=True).strip(),"cargo":sp.check_output(["cargo","--version"],text=True).strip(),"scope":"actual current exact producer trees, unchanged R120 overlay; new HTT example directly invokes REC native integrate/tangent"}
