"""Build historical BE and affine midpoint candidates with R140 direct movement."""
import io,tarfile,subprocess as sp
from pathlib import Path
from scripts.r134.owner_sources import shafile,sha,REPO,REV
from scripts.r135.owner_lock import COMPONENTS
from scripts.r141.patch import driver_patch,stage_patch,once
DOC=Path("docs/research_program/observational_publication_20261015/R141_EXPONENTIAL_SOURCE_MIDPOINT_20261129")
def build(scratch,r,method):
    root=Path(r["source_root"]);ident=r["source_identity_sha256"];p=root/"source_identity.txt";assert shafile(p)==ident
    dest=scratch/("replay_"+ident[:12]);dest.mkdir()
    raw=sp.check_output(["git","-C",str(REPO),"archive",REV,"rust/rei_microphysics",*COMPONENTS[-3:]])
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:t.extractall(dest,filter="data")
    orig=p.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n");assert len(orig)==len(COMPONENTS)
    for n,b in zip(COMPONENTS,orig):(dest/n).write_bytes(b)
    assert sha(b"\nAXBI_SOURCE_BOUNDARY\n".join((dest/n).read_bytes() for n in COMPONENTS))==ident
    crate=dest/"rust/rei_microphysics";driver=crate/"src/axbi_driver.rs"
    driver.write_text(driver_patch(driver.read_text(),method))
    for tag,src in [("r137_restart","scripts/r137/restart_impl.rs"),("r138_packet","scripts/r138/packet_impl.rs"),("r139_adaptive","scripts/r139/packet_adaptive.rs"),("r140_move","scripts/r140/sparse_move.rs"),("r141_affine","scripts/r141/affine.rs")]:
        content=Path(src).read_text()
        if tag=="r138_packet":content=once(content,"[2,4].contains(&q)","[2,4,8].contains(&q)")
        if tag=="r139_adaptive":content=stage_patch(content,method)
        (crate/"src"/(tag+".rs")).write_text(content)
        with driver.open("ab") as f:f.write(('\ninclude!("'+tag+'.rs");\n').encode())
    probe=Path("scripts/r139/adaptive_probe.rs").read_text()
    a=" let order=a[3].parse::<usize>().unwrap();assert!(order==0||order==2);"
    probe=once(probe,a,a+"\n let q=a[4].parse::<usize>().unwrap();d.r138_source(q).unwrap();")
    a=' emit("READY",&d.r137_row(&s).unwrap());'
    probe=once(probe,a,a+'\n emit("SOURCE",&d.r138_source_rows());emit("KT",&[d.r138_kt_ev()]);')
    (crate/"examples/r141_source.rs").write_text(probe)
    cmd=["cargo","build","--offline","--release","--manifest-path",str(crate/"Cargo.toml"),"--example","r141_source"]
    result=sp.run(cmd,capture_output=True,text=True);log=scratch/("build_"+ident[:12]+".log");log.write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(result.stderr[-6000:])
    exe=crate/"target/release/examples/r141_source"
    return {"path":str(exe),"binary_sha256":shafile(exe),"source_identity_sha256":ident,"original_revision":REV,"driver_sha256":shafile(driver),"method":method,"build_log_sha256":shafile(log),"rustc":sp.check_output(["rustc","--version"],text=True).strip()}
