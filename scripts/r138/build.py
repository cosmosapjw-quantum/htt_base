"""Actual AX08 stage capture. Raw represented stocks are local-only evidence."""
import argparse,subprocess,json,io,tarfile
from pathlib import Path
import numpy as np
from scripts.r134.owner_sources import shafile,sha,REPO,REV
from scripts.r135.owner_lock import COMPONENTS,locked
from scripts.r138.verify_sources import DOC
OLD=DOC.parent/"R135_STAGE_CLOCK_DECOMPOSITION_20261129"
def build(scratch,root,identity):
    ident=root/"source_identity.txt";assert shafile(ident)==identity
    dest=scratch/("replay_"+identity[:12]);dest.mkdir(exist_ok=False)
    raw=subprocess.check_output(["git","-C",str(REPO),"archive",REV,"rust/rei_microphysics",*COMPONENTS[-3:]])
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:t.extractall(dest,filter="data")
    orig=ident.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n");assert len(orig)==len(COMPONENTS)
    for n,b in zip(COMPONENTS,orig):(dest/n).write_bytes(b)
    assert sha(b"\nAXBI_SOURCE_BOUNDARY\n".join((dest/n).read_bytes() for n in COMPONENTS))==identity
    crate=dest/"rust/rei_microphysics";im=Path("scripts/r138/packet_impl.rs").read_bytes();ex=Path("scripts/r138/packet_probe.rs").read_bytes()
    (crate/"src/r138_packet.rs").write_bytes(im);(crate/"examples/r138_packet.rs").write_bytes(ex)
    (crate/"src/r137_restart.rs").write_bytes(Path("scripts/r137/restart_impl.rs").read_bytes());driver=crate/"src/axbi_driver.rs";driver.write_bytes(driver.read_bytes()+b'\ninclude!("r137_restart.rs");\ninclude!("r138_packet.rs");\n')
    cmd=["cargo","build","--offline","--release","--manifest-path",str(crate/"Cargo.toml"),"--example","r138_packet"]
    r=subprocess.run(cmd,capture_output=True,text=True);(scratch/("build_"+identity[:12]+".log")).write_text(r.stdout+r.stderr)
    if r.returncode:raise RuntimeError(r.stderr[-5000:])
    exe=crate/"target/release/examples/r138_packet"
    return exe,{"source_identity_sha256":identity,"original_revision":REV,"instrumented_driver_sha256":shafile(driver),"probe_impl_sha256":sha(im),"probe_example_sha256":sha(ex),"binary_sha256":shafile(exe),"rustc":subprocess.check_output(["rustc","--version"],text=True).strip(),"cargo":subprocess.check_output(["cargo","--version"],text=True).strip()}
