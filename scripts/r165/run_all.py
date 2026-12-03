"""Reproduce the bounded R165 package from existing local inputs, with receipts.

No install/download/solver/acquisition commands are present. Existing raw data
are read-only. Output paths belong to the R165 report directory by default.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,platform,subprocess,sys,time

ROOT=Path(__file__).resolve().parents[2]
DEFAULT=ROOT/"docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203"
DEPENDENCIES=[
"scripts/cf4_release.py","scripts/r108/radio_racs_dipole.py","scripts/r156/component_reduction.py",
"scripts/r157/sdss_mocks.py","scripts/r157/cf4_input.py","scripts/r161/cross_covariance.py",
"scripts/r161/pantheon_inputs.py","scripts/r161/gaussian_response.py","scripts/r162/pantheon_flow.py",
"scripts/r163/pantheon_window_optics.py","scripts/r164/cf4_gp_w1tf_manticore.py",
"docs/research_program/observational_publication_20261015/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"]
def digest(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def run(args):
    out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=True);logs=out/"run_logs";logs.mkdir(exist_ok=True)
    env=os.environ.copy()
    for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):env[key]="1"
    env["PYTHONDONTWRITEBYTECODE"]="1"
    jobs=[
      ("calibration",[sys.executable,"-m","scripts.r165.run_calibration_mc","--trials","30000","--seed","20261203","--output",str(out/"CALIBRATION.json")]),
      ("pantheon",[sys.executable,"-m","scripts.r165.pantheon_cross","--output",str(out/"PANTHEON.json")]),
      ("radio",[sys.executable,"-m","scripts.r165.radio_cross","--draws",str(args.bootstrap_draws),"--output",str(out/"RADIO.json")]),
      ("planck",[sys.executable,"-m","scripts.r165.planck_cross","--output",str(out/"PLANCK.json")]),
      ("sdss_parent",[sys.executable,"-m","scripts.r165.sdss_parent_cross","--output",str(out/"SDSS_PARENT.json")]),
      ("source_audit",[sys.executable,"-m","scripts.r165.source_audit","--output",str(out/"PANTHEON_SOURCE_AUDIT.json")]),
      ("camb_component",[str(args.camb_python),"-m","scripts.r165.linear_pv_component","--repo",str(ROOT),"--output-base",str(out/"CAMB_LINEAR_PV_COMPONENT")]),
      ("radio_count_scatter",[sys.executable,"-m","scripts.r165.radio_count_scatter","--output",str(out/"RADIO_COUNT_SCATTER.json")]),
      ("radio_count_truncated",[sys.executable,"-m","scripts.r165.radio_count_truncated","--output",str(out/"RADIO_COUNT_TRUNCATED.json")]),
      ("integration",[sys.executable,"-m","scripts.r165.integrate_results","--directory",str(out)]),
      ("tests",[sys.executable,"-m","pytest","-q","tests/r165"])
    ]
    receipt={"schema":"htt.r165.execution_receipt/1","started_utc":now(),"root":str(ROOT),
      "source_commit_before_run":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
      "branch":subprocess.check_output(["git","branch","--show-current"],cwd=ROOT,text=True).strip(),
      "tracked_dirty_before":subprocess.check_output(["git","status","--porcelain=v1","-uno"],cwd=ROOT,text=True).splitlines(),
      "python":sys.version,"python_executable":sys.executable,"platform":platform.platform(),
      "external_camb_interpreter":str(args.camb_python),"bootstrap_draws":args.bootstrap_draws,
      "ordinary_thread_limit":1,"camb_component_thread_limit":2,"input_policy":"existing local data and reductions only; no downloads",
      "source_hashes":{},"jobs":[]}
    paths=list((ROOT/"scripts/r165").glob("*.py"))+list((ROOT/"tests/r165").glob("*.py"))+[ROOT/p for p in DEPENDENCIES]
    for path in paths:receipt["source_hashes"][str(path.relative_to(ROOT))]=digest(path)
    target=out/"RUN_MANIFEST.json"
    for name,cmd in jobs:
        begin=time.monotonic();started=now();stdout=logs/(name+".stdout.log");stderr=logs/(name+".stderr.log")
        with stdout.open("w") as so,stderr.open("w") as se:
            p=subprocess.run(cmd,cwd=ROOT,env=env,stdout=so,stderr=se,check=False)
        entry={"name":name,"command":cmd,"cwd":str(ROOT),"started_utc":started,"exit_code":p.returncode,
               "elapsed_seconds":time.monotonic()-begin,"stdout":str(stdout.relative_to(out)),"stderr":str(stderr.relative_to(out)),
               "stdout_sha256":digest(stdout),"stderr_sha256":digest(stderr)}
        receipt["jobs"].append(entry);target.write_text(json.dumps(receipt,indent=2)+"\n")
        print(json.dumps({"job":name,"exit_code":p.returncode,"seconds":entry["elapsed_seconds"]}),flush=True)
        if p.returncode:
            receipt["status"]="FAILED";receipt["failed_job"]=name;receipt["finished_utc"]=now()
            target.write_text(json.dumps(receipt,indent=2)+"\n");return p.returncode
    receipt["artifacts"]={p.name:{"sha256":digest(p),"bytes":p.stat().st_size}
       for p in sorted(out.iterdir()) if p.suffix in (".json",".npz") and p.name!="RUN_MANIFEST.json"}
    receipt["source_unchanged_during_run"]=all(digest(ROOT/p)==v for p,v in receipt["source_hashes"].items())
    receipt["status"]="EXECUTED_AND_TESTED" if receipt["source_unchanged_during_run"] else "SOURCE_CHANGED"
    receipt["finished_utc"]=now()
    if args.initial_state:
        initial=json.loads(args.initial_state.read_text())
        receipt["preexisting_dirty_preserved"]={p:(digest(ROOT/p) if (ROOT/p).is_file() else None)==value for p,value in initial["initial_dirty_hashes"].items()}
        if not all(receipt["preexisting_dirty_preserved"].values()):
            receipt["status"]="PREEXISTING_DIRTY_CHANGED"
    target.write_text(json.dumps(receipt,indent=2)+"\n")
    return 0 if receipt["status"]=="EXECUTED_AND_TESTED" else 2

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output-dir",type=Path,default=DEFAULT)
    parser.add_argument("--bootstrap-draws",type=int,default=20000)
    parser.add_argument("--camb-python",type=Path,default=Path("/usr/bin/python3"))
    parser.add_argument("--initial-state",type=Path)
    args=parser.parse_args()
    if args.bootstrap_draws<100:parser.error("--bootstrap-draws must be at least100")
    raise SystemExit(run(args))
