"""Build R143 by bounded patch of exact R142 historical owner builder."""
from pathlib import Path
from scripts.r141.patch import once
DOC=Path("docs/research_program/observational_publication_20261015/R143_SURVIVAL_WEIGHTED_REDSHIFT_20261129")
def build(scratch,r):
    src=Path("scripts/r142/build.py").read_text()
    src=once(src,"from scripts.r141.patch import driver_patch,stage_patch,once","from scripts.r141.patch import driver_patch,stage_patch,once\nfrom scripts.r143.patch import driver as r143_driver, stage as r143_stage")
    src=once(src,"    driver.write_text(raw)","    driver.write_text(r143_driver(raw))")
    src=once(src,'("r142_source","scripts/r142/source.rs")','("r142_source","scripts/r142/source.rs"),("r143_survival","scripts/r143/survival.rs")')
    src=once(src,'if tag=="r139_adaptive":content=stage_patch(content,"exp")','if tag=="r139_adaptive":content=r143_stage(stage_patch(content,"exp"))')
    src=once(src,'    probe=Path("scripts/r142/probe.rs").read_bytes()','    probe=Path("scripts/r142/probe.rs").read_text()\n    probe=once(probe,\' let sc=if a[5]\',\' d.r143_set_mode(a[6].parse().unwrap());\\n let sc=if a[5]\').encode()')
    src=src.replace("r142_source.rs","r143_source.rs").replace('"--example","r142_source"','"--example","r143_source"').replace('examples/r142_source"','examples/r143_source"')
    ns={};exec(compile(src,"r143_reused_r142_builder","exec"),ns)
    return ns["build"](scratch,r)
