"""Execute the final bounded verification and write source-bound release evidence."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import time
import numpy as np
import scipy
import healpy
from scripts.r179.inputs import HASHES,J1


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(["git",*args],text=True).rstrip("\n")


def execute(argv,log):
    start=datetime.now(timezone.utc).isoformat();tick=time.monotonic()
    p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    log.write_text(p.stdout)
    record={"argv":argv,"started_at":start,"runtime_seconds":time.monotonic()-tick,
            "exit_code":p.returncode,"log":str(log),"log_sha256":sha(log)}
    print(json.dumps(record),flush=True)
    if p.returncode:raise RuntimeError(f"execution failed; inspect {log}")
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--package",required=True,type=Path)
    args=parser.parse_args();pkg=args.package
    baseline=json.loads((pkg/"BASELINE.json").read_text())
    if git("rev-parse","HEAD")!=baseline["baseline_head"]:
        raise RuntimeError("HEAD changed since baseline; inspect concurrent work before finalization")
    input_names=[str(J1/name) for name in HASHES]
    reuse=["scripts/r156/component_reduction.py","scripts/r177/radiation_views.py",
           "scripts/r68/fiveview_geometry.py","scripts/r69/fiveview_response.py","scripts/r69/physical_bridges.py",
           "htt/obsstat/r7_cmb_product_response.py","htt/obsstat/lorentz_sky_pullback.py"]
    source_names=sorted(str(p) for p in Path("scripts/r179").glob("*.py"))
    pinned=input_names+source_names+reuse
    before={name:sha(name) for name in pinned}
    sources={name:{"sha256":before[name],"bytes":Path(name).stat().st_size,
                   "role":"original signed tensor/frame or native estimator dependency"} for name in reuse}
    (pkg/"SOURCE_REUSE.json").write_text(json.dumps(sources,indent=2)+"\n")
    commands=[
        [".venv/bin/python","-B","-m","pytest","-q","-p","no:cacheprovider","tests/r179/test_inference.py"],
        [".venv/bin/python","-B","-m","scripts.r179.run_analysis","--output",str(pkg/"RESULTS.json")],
        [".venv/bin/python","-B","-m","scripts.r179.external_control","--output",str(pkg/"EXTERNAL_CONTROL.json")],
        [".venv/bin/python","-B","-m","scripts.r179.template_control","--package",str(pkg)],
        [".venv/bin/python","-B","-m","scripts.r179.build_paper","--package",str(pkg)],
    ]
    records=[execute(cmd,pkg/f"EXECUTION_FINAL_{i}.log") for i,cmd in enumerate(commands)]
    after={name:sha(name) for name in pinned}
    if before!=after:raise RuntimeError("execution inputs changed")
    r=json.loads((pkg/"RESULTS.json").read_text());p=r["fits"]["6"];a=r["angular_primary"]["fine"]
    acquisition=json.loads((pkg/"ACQUISITION.json").read_text())
    external=json.loads((pkg/"EXTERNAL_CONTROL.json").read_text())
    template=json.loads((pkg/"TEMPLATE_CONTROL.json").read_text())
    build=json.loads((pkg/"PAPER_BUILD.json").read_text())
    if not np.isclose(p["solar_axis_differential_control"]["minimum_score"],1266.3599089,rtol=1e-10):
        raise RuntimeError("solar-axis independent profile disagreement")
    checks={"final_pytest":records[0],"paper_build":build,"science_assertions":{
        "common_norm_matches_independent_primal":abs(p["common_q5"]["maximum_norm"]["radius"]-155.1185313859023)<1e-8,
        "joint10_empty":p["joint_free5"]["empty"],"joint24_empty":p["joint_free12"]["empty"],
        "solar_axis_control_still_empty":p["solar_axis_differential_control"]["empty"],
        "occupancy_half_interior":a["F_half_strict_interior"],
        "finite_grid_dominance_half":abs(a["finite_grid_ray_F"]-.5)<1e-12,
        "unit_STF_synthesis":a["STF_signed_synthesis_max_error_microK"]<1e-10}}
    if not all(checks["science_assertions"].values()):raise RuntimeError("scientific scope check failed")
    (pkg/"VALIDATION.json").write_text(json.dumps(checks,indent=2)+"\n")
    execution={"records":records,"cpu_affinity":sorted(os.sched_getaffinity(0)),
               "thread_environment":{k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","PYTHONDONTWRITEBYTECODE")},
               "original_acquisition_bytes":acquisition["downloaded_bytes"],
               "external_execution_log":"EXECUTION_FINAL_2.log","template_execution_log":"EXECUTION_FINAL_3.log",
               "input_hashes_stable":before==after}
    (pkg/"EXECUTION_RECEIPTS.json").write_text(json.dumps(execution,indent=2)+"\n")
    outnames=[str(pkg/"RESULTS.json"),str(pkg/"CARRIERS.npz")]
    manifest={"schema_version":2,"claim_id":"R179_RESPONSE_QUALIFIED_OBSERVATIONAL_CONFIDENCE",
        "repository":{"commit":git("rev-parse","HEAD"),"dirty":True},"command":commands[1],
        "environment":{"software":[{"name":k,"version":v} for k,v in
             (("Python",platform.python_version()),("numpy",np.__version__),("scipy",scipy.__version__),("healpy",healpy.__version__))],
             "hardware":platform.platform()+"; CPU affinity "+str(sorted(os.sched_getaffinity(0)))},
        "mathematics":{"assertion_tested":"Signed common and paired tensor confidence inversion, calibrated occupancy acceptance and bounded Solar-axis alternative on the pinned R156 experiment",
            "coefficient_domain":"float64 real orthonormal thermodynamic microkelvin coefficients",
            "conventions":"Galactic sourceward direction, Condon-Shortley real basis; even150 training/odd150 calibration; common and difference retain full covariance",
            "inputs":input_names,"bounds":{"realizations":300,"training":150,"calibration":150,"fit_lmax":[3,4,6],"readouts":[5,12,10,24],"angular_grids":[[96,192],[192,384]]},
            "non_claims":["physical shear detection","all-type parameter identification","unconditional foreground-robust coverage","new general confidence theory","measured time G_F","prospective blindness"]},
        "randomness":{"used":False,"generator":"no new random draw; historical FFP IDs are pinned inputs","seed":None},
        "run":{"started_at":records[1]["started_at"],"runtime_seconds":records[1]["runtime_seconds"],"exit_status":0,"status":"completed",
                 "resource_limits":{"memory_bytes":None,"cpu_seconds":None,"max_cores":8,"max_threads":1}},
        "outputs":[{"path":name,"sha256":sha(name),"kind":"result"} for name in outnames],
        "checks":["input identities unchanged","original response and signed synthesis","independent C9 numerical replay","dimensionless primal-dual optimization","paired split calibration","declared scope and nonclaims"],
        "result":"implementation and finite assertion verified in the stated range; physical interpretation conditional on response and residual law",
        "residual_risks":["retrospective archive selection","unmeasured common foreground bias","no matched upstream residual law","F quadrature error not certified as continuum bound"],
        "input_artifacts":[{"path":name,"sha256":before[name],"sha256_after":after[name]} for name in pinned],
        "execution_artifacts":pinned,"declared_results":outnames}
    (pkg/"COMPUTATION_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n")
    validator=execute([".venv/bin/python","-B","/tmp/htt_r179_mathbox_validate.py",str(pkg/"COMPUTATION_MANIFEST.json"),"--root","."],pkg/"MANIFEST_VALIDATION.log")
    execution["manifest_validation"]=validator
    (pkg/"EXECUTION_RECEIPTS.json").write_text(json.dumps(execution,indent=2)+"\n")
    dirty_records=[]
    for item in baseline["dirty"]:
        path=Path(item["path"]);actual=sha(path) if path.is_file() else None
        dirty_records.append({"path":str(path),"before":item["sha256"],"after":actual,"unchanged":actual==item["sha256"]})
    protected={name:{"before":expected,"after":sha(name),"unchanged":expected==sha(name)} for name,expected in baseline["protected"].items()}
    originals_missing=[name for name in baseline["untracked"] if not Path(name).exists()]
    tracked_outside=sorted(set(git("diff","--name-only").splitlines())-{item["path"] for item in baseline["dirty"]})
    preservation={"dirty_files":dirty_records,"protected":protected,"preexisting_untracked_paths":len(baseline["untracked"]),
                  "missing_original_untracked_paths":originals_missing,"new_tracked_changes_outside_baseline":tracked_outside,
                  "scope":"baseline dirty bytes and protected hashes; all baseline untracked path existence; root writes only R179 paths"}
    (pkg/"PRESERVATION.json").write_text(json.dumps(preservation,indent=2)+"\n")
    if not all(x["unchanged"] for x in dirty_records) or not all(x["unchanged"] for x in protected.values()) or originals_missing or tracked_outside:
        raise RuntimeError("preservation needs inspection; no automatic overwrite or restore")
    decision={"stage":"R179","owner_date":"2026-12-05 Asia/Seoul","baseline_commit":baseline["baseline_head"],
        "theory_stages_executed":10,"coding_stages_executed":10,"post_review_repair_passes":4,"maximum_repair_passes_authorized":5,
        "paper_status":"compiled_observational_methods_working_manuscript","decisive_cosmological_novelty_significance":"not_established",
        "bounded_methodological_contribution":"derived_and_implementation_verified; external priority not established",
        "publication_disposition":"scoped observational methods paper or research note for author review; no submission performed",
        "claims":{"common_additive_quadrupole_region":"source_conditioned_computed","paired_common_shift_region":"empty",
                  "minimum_differential_correction":"computed deterministic sensitivity certificate, not inferred foreground",
                  "occupancy_candidatewise_noncoercivity":"derived continuum result and finite-grid witness",
                  "ELC_same_sky_control":"executed without borrowed null","physical_shear_detection":"not_supported",
                  "all_Bianchi_family_inference":"not_supported","measured_G_F":"not_available"},
        "remaining_obligations":["author/affiliation and journal editorial selection","source-calibrated absolute common-bias or upstream residual model for physical inference","full anisotropic response if extending beyond stated endpoint or projected template"],
        "stop_rule":"Do not repeat frozen local fits or inflate mock counts to label decisive novelty. Next numerical work must change an explicit input/model obligation.",
        "canonical_memory_verifier":{"status":"not_run_no_selected_memory_bundle","note":"repository authority and exact code/input identities verified directly; no memory PASS asserted"}}
    (pkg/"DECISION.json").write_text(json.dumps(decision,indent=2)+"\n")
    # Remove only our generated LaTeX intermediates, preserving source/PDF/bbl/log receipt.
    for suffix in (".aux",".blg",".fdb_latexmk",".fls",".log",".out"):
        (pkg/"paper"/("main"+suffix)).unlink(missing_ok=True)
    print(json.dumps({"decision":decision,"pdfinfo":build.get("pdfinfo"),"preserved_dirty_count":len(dirty_records)},indent=2),flush=True)


if __name__=="__main__":main()
