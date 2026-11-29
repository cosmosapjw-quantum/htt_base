"""Build two historical owner identities with either R139 or direct sparse move."""
import io,tarfile,subprocess as sp
from pathlib import Path
from scripts.r134.owner_sources import shafile,sha,REPO,REV
from scripts.r135.owner_lock import COMPONENTS
DOC=Path("docs/research_program/observational_publication_20261015/R140_FACTORED_DEFECT_20261129")
def build(scratch,r,direct):
    root=Path(r["source_root"]);ident=r["source_identity_sha256"];p=root/"source_identity.txt";assert shafile(p)==ident
    dest=scratch/("replay_"+ident[:12]);dest.mkdir()
    raw=sp.check_output(["git","-C",str(REPO),"archive",REV,"rust/rei_microphysics",*COMPONENTS[-3:]])
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:t.extractall(dest,filter="data")
    orig=p.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n");assert len(orig)==len(COMPONENTS)
    for n,b in zip(COMPONENTS,orig):(dest/n).write_bytes(b)
    assert sha(b"\nAXBI_SOURCE_BOUNDARY\n".join((dest/n).read_bytes() for n in COMPONENTS))==ident
    crate=dest/"rust/rei_microphysics";driver=crate/"src/axbi_driver.rs"
    raw=driver.read_text();needle="        for (j, &nstar) in old.photons.iter().enumerate() {\n";assert raw.count(needle)==1
    driver.write_text(raw.replace(needle,needle+"            if nstar == 0.0 { stocks.push(0.0); continue; }\n"))
    for tag,src in [("r137_restart","scripts/r137/restart_impl.rs"),("r138_packet","scripts/r138/packet_impl.rs"),("r139_adaptive","scripts/r139/packet_adaptive.rs"),("r140_move","scripts/r140/sparse_move.rs")]:
        content=Path(src).read_bytes()
        if direct and tag=="r139_adaptive":
            assert content.count(b"self.r137_move(")==2
            content=content.replace(b"self.r137_move(",b"self.r140_move(")
        (crate/"src"/(tag+".rs")).write_bytes(content)
        with driver.open("ab") as f:f.write(('\ninclude!("'+tag+'.rs");\n').encode())
    probe=Path("scripts/r139/adaptive_probe.rs").read_text()
    needle=" let order=a[3].parse::<usize>().unwrap();assert!(order==0||order==2);"
    assert probe.count(needle)==1
    probe=probe.replace(needle,needle+"\n let q=a[4].parse::<usize>().unwrap();d.r138_source(q).unwrap();")
    (crate/"examples/r140_factor.rs").write_text(probe)
    cmd=["cargo","build","--offline","--release","--manifest-path",str(crate/"Cargo.toml"),"--example","r140_factor"]
    result=sp.run(cmd,capture_output=True,text=True);log=scratch/("build_"+ident[:12]+".log");log.write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(result.stderr[-5000:])
    exe=crate/"target/release/examples/r140_factor"
    return {"path":str(exe),"binary_sha256":shafile(exe),"source_identity_sha256":ident,"original_revision":REV,"driver_sha256":shafile(driver),"direct":direct,"build_log_sha256":shafile(log),"rustc":sp.check_output(["rustc","--version"],text=True).strip()}
