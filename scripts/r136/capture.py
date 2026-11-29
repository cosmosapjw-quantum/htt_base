"""Actual AX08 stage capture. Raw represented stocks are local-only evidence."""
import argparse,subprocess,json,io,tarfile
from pathlib import Path
import numpy as np
from scripts.r134.owner_sources import shafile,sha,REPO,REV
from scripts.r135.owner_lock import COMPONENTS,locked
from scripts.r136.verify_sources import DOC
OLD=DOC.parent/"R135_STAGE_CLOCK_DECOMPOSITION_20261129"
def build(scratch,root,identity):
    ident=root/"source_identity.txt";assert shafile(ident)==identity
    dest=scratch/("replay_"+identity[:12]);dest.mkdir(exist_ok=False)
    raw=subprocess.check_output(["git","-C",str(REPO),"archive",REV,"rust/rei_microphysics",*COMPONENTS[-3:]])
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:t.extractall(dest,filter="data")
    orig=ident.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n");assert len(orig)==len(COMPONENTS)
    for n,b in zip(COMPONENTS,orig):(dest/n).write_bytes(b)
    assert sha(b"\nAXBI_SOURCE_BOUNDARY\n".join((dest/n).read_bytes() for n in COMPONENTS))==identity
    crate=dest/"rust/rei_microphysics";im=Path("scripts/r136/probe_impl.rs").read_bytes();ex=Path("scripts/r136/probe.rs").read_bytes()
    (crate/"src/r136_probe.rs").write_bytes(im);(crate/"examples/r136_probe.rs").write_bytes(ex)
    driver=crate/"src/axbi_driver.rs";driver.write_bytes(driver.read_bytes()+b'\ninclude!("r136_probe.rs");\n')
    cmd=["cargo","build","--offline","--release","--manifest-path",str(crate/"Cargo.toml"),"--example","r136_probe"]
    r=subprocess.run(cmd,capture_output=True,text=True);(scratch/("build_"+identity[:12]+".log")).write_text(r.stdout+r.stderr)
    if r.returncode:raise RuntimeError(r.stderr[-5000:])
    exe=crate/"target/release/examples/r136_probe"
    return exe,{"source_identity_sha256":identity,"original_revision":REV,"instrumented_driver_sha256":shafile(driver),"probe_impl_sha256":sha(im),"probe_example_sha256":sha(ex),"binary_sha256":shafile(exe),"rustc":subprocess.check_output(["rustc","--version"],text=True).strip(),"cargo":subprocess.check_output(["cargo","--version"],text=True).strip()}
def load():
    lock=json.loads((DOC/"OWNER_LOCK.json").read_text());assert locked()==lock["historical_owner_lock"]
    p=OLD/"C7_REPLAY.json";z=OLD/"C7_REPLAY.npz"
    assert shafile(p)==lock["R135_replay_json_sha256"] and shafile(z)==lock["R135_replay_npz_sha256"]
    assert json.loads(p.read_text())["windows"]==lock["windows"]
    with np.load(z,allow_pickle=False) as a:arrays={k:a[k] for k in a.files}
    return lock,arrays
def run_window(scratch,tag,v,old,exe):
    cp=Path(v["checkpoint_path"]);root=cp.parent.parent
    assert shafile(cp)==v["checkpoint_sha256"] and shafile(root/"source_identity.txt")==v["source_identity_sha256"] and shafile(root/"config.cfg")==v["config_sha256"]
    mat=old[tag+"_macro"];q=scratch/(tag+"_endpoints.txt")
    expected="".join(format(x,".17e")+"\n" for x in mat[:,27])
    if q.exists():assert q.read_text()==expected
    else:q.write_text(expected)
    r=subprocess.run([str(exe),str(root/"config.cfg"),str(cp),str(q)],capture_output=True,text=True,check=True,timeout=120)
    rows=[x.split("\t") for x in r.stdout.splitlines()]
    header=np.array(rows[0][1:],float);assert rows[0][0]=="header"
    ne,nr=map(int,header[:2]);assert (ne,nr)==(49,8)
    c=header[2];binding=header[3:6];e=header[6:6+ne];sigma=header[6+ne:].reshape(ne,3)
    s=np.array([x[1:] for x in rows if x[0]=="stage"],float);post=np.array([x[1:] for x in rows if x[0]=="post"],float)
    np.testing.assert_array_equal(post,mat[:,52:])
    n=ne*nr;idx=9+nr
    assert s.shape==(32,idx+5*n+3)
    np.testing.assert_array_equal(s[:,:4],mat[:,:52].reshape(-1,26)[:,[0,2,1,3]])
    ratio=s[:,9:idx];assert np.max(ratio)<1. and np.min(ratio)>0
    return {"header":header,"stage":s,"post":post,"energy":e,"sigma":sigma,"binding":binding,"c_cm_s":np.array(c),"ratio":ratio,
        "before":s[:,idx:idx+n].reshape(-1,nr,ne),"shift_sigma":s[:,idx+n:idx+4*n].reshape(-1,nr,ne,3),"after":s[:,idx+4*n:idx+5*n].reshape(-1,nr,ne),"meta":s[:,:9],"ledgers":s[:,-3:]}
def main(scratch):
    lock,old=load();builds={};rows={}
    for tag,v in lock["windows"].items():
        identity=v["source_identity_sha256"];root=Path(v["checkpoint_path"]).parent.parent
        if identity not in builds:builds[identity]=build(scratch,root,identity)
        exe,b=builds[identity];a=run_window(scratch,tag,v,old,exe)
        p=scratch/(tag+"_stocks.npz");np.savez_compressed(p,**a)
        rec={"capture_sha256":shafile(p),"bytes":p.stat().st_size,"checkpoint_sha256":v["checkpoint_sha256"],"config_sha256":v["config_sha256"],"source_identity_sha256":identity,"macro_steps":len(a["post"]),"half_stages":len(a["stage"]),"native_nodes":len(a["energy"]),"rays":a["ratio"].shape[1],"all_macro_saved_state_exact":True,"all_half_steps_uninstrumented_equal":True,
             "total_escape_N":float(a["ledgers"][:,0].sum()),"total_escape_U":float(a["ledgers"][:,1].sum()),"ratio_range":[float(a["ratio"].min()),float(a["ratio"].max())]}
        rows[tag]=rec
        print("CAPTURE",tag,"stages",rec["half_stages"],"escaped",rec["total_escape_N"],"ratios",rec["ratio_range"],flush=True)
    out={"windows":rows,"builds":{k:v[1] for k,v in builds.items()},"counts":{"windows":len(rows),"macro_steps":sum(r["macro_steps"] for r in rows.values()),"half_stages":sum(r["half_stages"] for r in rows.values())},"scope":"native captured stock local only, exact recorded state parity, original owner functions unchanged"}
    (DOC/"C6_CAPTURE.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
