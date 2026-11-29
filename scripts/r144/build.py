"""R144 standalone scratch build using exact R142 source and R143 patch composition."""
import io,tarfile,subprocess as sp
from pathlib import Path
from scripts.r134.owner_sources import shafile,sha,REPO,REV
from scripts.r135.owner_lock import COMPONENTS
from scripts.r141.patch import driver_patch,stage_patch,once
from scripts.r143.patch import driver as r143_driver,stage as r143_stage
from scripts.r144.patch import driver as r144_driver,stage as r144_stage
DOC=Path("docs/research_program/observational_publication_20261015/R144_COUPLED_PHOTON_ENERGY_20261129")
def build(scratch,r):
    root=Path(r["source_root"]);ident=r["source_identity_sha256"];p=root/"source_identity.txt";assert shafile(p)==ident
    dest=scratch/("replay_"+ident[:12]);dest.mkdir()
    raw=sp.check_output(["git","-C",str(REPO),"archive",REV,"rust/rei_microphysics",*COMPONENTS[-3:]])
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:t.extractall(dest,filter="data")
    orig=p.read_bytes().split(b"\nAXBI_SOURCE_BOUNDARY\n");assert len(orig)==len(COMPONENTS)
    for n,b in zip(COMPONENTS,orig):(dest/n).write_bytes(b)
    assert sha(b"\nAXBI_SOURCE_BOUNDARY\n".join((dest/n).read_bytes() for n in COMPONENTS))==ident
    crate=dest/"rust/rei_microphysics";driver=crate/"src/axbi_driver.rs"
    raw=driver_patch(driver.read_text(),"exp")
    raw=once(raw,"    initial_energy: f64,\n","    initial_energy: f64,\n    r142_cross: [f64;6],\n")
    raw=once(raw,"            initial_energy: 0.0,\n","            initial_energy: 0.0,\n            r142_cross: [0.;6],\n")
    driver.write_text(r144_driver(r143_driver(raw)))
    for tag,src in [("r137_restart","scripts/r137/restart_impl.rs"),("r138_packet","scripts/r138/packet_impl.rs"),("r139_adaptive","scripts/r139/packet_adaptive.rs"),("r140_move","scripts/r140/sparse_move.rs"),("r141_affine","scripts/r141/affine.rs"),("r142_source","scripts/r142/source.rs"),("r143_survival","scripts/r143/survival.rs"),("r144_energy","scripts/r144/energy.rs")]:
        content=Path(src).read_text()
        if tag=="r138_packet":content=once(content,"[2,4].contains(&q)","[2,4,8,16].contains(&q)")
        if tag=="r139_adaptive":content=r144_stage(r143_stage(stage_patch(content,"exp")))
        if tag=="r143_survival":content=once(content,"assert!(mode<=3)","assert!(mode<=4)")
        if tag=="r140_move":
            a="                let e=old[i]*ratio;\n"
            content=once(content,a,a+"                for (j,t) in [13.6,24.59,54.42].into_iter().enumerate(){if old[i]>=t&&e<t{self.r142_cross[j]+=1.;self.r142_cross[j+3]+=n;}}\n")
        (crate/"src"/(tag+".rs")).write_text(content)
        with driver.open("ab") as f:f.write(('\ninclude!("'+tag+'.rs");\n').encode())
    probe=Path("scripts/r142/probe.rs").read_text()
    probe=once(probe," let sc=if a[5]"," d.r143_set_mode(a[6].parse().unwrap());\n let sc=if a[5]")
    for tag in ("ACROSS","RCROSS","CROSS"):
        a=f'emit("{tag}",&d.r142_crossings());'
        # ACROSS occurs twice: fixed and adaptive accept.
        assert probe.count(a)==(2 if tag=="ACROSS" else 1)
        probe=probe.replace(a,a+'emit("EVENT",&d.r144_diagnostics());')
    (crate/"examples/r144_energy.rs").write_text(probe)
    cmd=["cargo","build","--offline","--release","--manifest-path",str(crate/"Cargo.toml"),"--example","r144_energy"]
    result=sp.run(cmd,capture_output=True,text=True);log=scratch/("build_"+ident[:12]+".log");log.write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(result.stderr[-8000:])
    exe=crate/"target/release/examples/r144_energy"
    return {"path":str(exe),"binary_sha256":shafile(exe),"source_identity_sha256":ident,"original_revision":REV,"driver_sha256":shafile(driver),"build_log_sha256":shafile(log),"rustc":sp.check_output(["rustc","--version"],text=True).strip()}
