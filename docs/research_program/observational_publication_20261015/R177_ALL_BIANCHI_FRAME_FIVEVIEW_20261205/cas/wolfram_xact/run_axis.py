"""Execute the R177 Wolfram component proof and print a canonical CAS payload."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--log-dir", type=Path, help="Keep exact kernel stdout and stderr here.")
args = parser.parse_args()
source = Path(__file__).resolve().with_name("verify.wls")
if args.log_dir is None:
    run_root = Path("/tmp/htt_r177_cas_wolfram")
    run_root.mkdir(parents=True, exist_ok=True)
    logdir = Path(tempfile.mkdtemp(prefix="run-", dir=run_root))
else:
    logdir = args.log_dir
logdir.mkdir(parents=True, exist_ok=True)
threads = dict.fromkeys(("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                        "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS",
                        "GOTO_NUM_THREADS", "OMP_THREAD_LIMIT"), "1")
cmd = ["taskset", "-c", "0-7", "timeout", "--kill-after=3s", "895s",
       "/usr/bin/wolframscript", "-file", str(source)]
expected = {
    "A1": ["scalar", "trace-free", "scalar even"],
    "A2": ["arbitrary k, unrestricted diagonal", "determinant",
           "rank certificate det=0 and nonzero 1x1 minor", "left kernel"],
    "A3": ["scalar curvature", "branch signatures", "STF difference",
           "pressure diagonals", "pressure trace", "interval iff", "branch pressures",
           "radial gauge", "only positive Gauss root feasible"],
    "A4": ["energy and Gauss"],
}
try:
    with (logdir / "engine.stdout").open("wb") as stdout, (logdir / "engine.stderr").open("wb") as stderr:
        proc = subprocess.run(cmd, cwd=logdir, env={**os.environ, **threads},
                              stdout=stdout, stderr=stderr)
    rc = proc.returncode
except OSError as exc:
    (logdir / "engine.stderr").write_text(str(exc) + "\n")
    rc = 127
transcript = (logdir / "engine.stdout").read_text(errors="replace")
lines = set(transcript.splitlines())
xtensor = re.search(r'^XTENSOR \{"([\d.]+)",', transcript, re.M)
observed = tuple(map(int, xtensor.group(1).split("."))) if xtensor else ()
runtime_ok = (rc == 0 and observed >= (1, 2, 0)
              and {"runtime xTensor loaded True", "runtime Wolfram pin True",
                   "CHECK_COUNT 19", "ALL_CHECKS True"}.issubset(lines))
checks = {key: runtime_ok and all(f"{key} {name} True" in lines for name in labels)
          for key, labels in expected.items()}
print(json.dumps({"checks": checks, "domain_assumption_diff": [], "counterexample": None}))
if not all(checks.values()):
    print(f"Wolfram exit={rc}; transcript directory {logdir}", file=sys.stderr)
    sys.exit(1)
