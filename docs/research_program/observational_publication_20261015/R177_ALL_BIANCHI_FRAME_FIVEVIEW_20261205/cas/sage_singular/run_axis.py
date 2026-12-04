"""Invoke the pinned CAS binaries afresh. R177_AXIS_LOG_DIR optionally keeps raw output."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SAGE = "/usr/local/bin/sage"
SINGULAR = "/usr/bin/Singular"
CONTRACT_SHA = "abc385b522b7f79977a6fcb3ef10b53473353239e95b4a9807ddac1b7e172673"
COMMANDS = [
    [SAGE, "--version"],
    [SINGULAR, "--version"],
    [SAGE, "-python", "-B", str(HERE/"verify_sage.py")],
    [SINGULAR, "-q", str(HERE/"verify.sing")],
]
THREAD_KEYS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "GOTO_NUM_THREADS",
               "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS",
               "BLIS_NUM_THREADS", "SAGE_NUM_THREADS")
env = dict(os.environ, **{key: "1" for key in THREAD_KEYS})
env["PYTHONDONTWRITEBYTECODE"] = "1"
env.setdefault("DOT_SAGE", "/tmp/htt_r177_cas_sage/sagehome")
if hasattr(os, "sched_getaffinity"):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
started = time.monotonic()
records = []
out = {"checks": {k: False for k in ("A1","A2","A3","A4")},
       "domain_assumption_diff": [], "counterexample": None}
error = None
versions = {}
try:
    streams = []
    for command in COMMANDS:
        p = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True, env=env,
                           timeout=max(1, 870-(time.monotonic()-started)))
        records.append(dict(command=command, exit=p.returncode, stdout=p.stdout, stderr=p.stderr))
        if p.returncode:
            raise RuntimeError(f"CAS exit {p.returncode}: {p.stderr[-900:]} {p.stdout[-900:]}")
        streams.append(p.stdout)
    versions = {"sage": streams[0].splitlines()[0], "singular": streams[1].splitlines()[0]}
    if not re.search(r"SageMath version 10\.9(?:,|\s|$)", versions["sage"]):
        raise RuntimeError("Sage pin mismatch")
    if not re.search(r"version 4\.3\.2(?:\s|$)", versions["singular"]):
        raise RuntimeError("Singular pin mismatch")
    checks = json.loads(streams[2].splitlines()[-1])
    if set(checks) != set(out["checks"]) or any(type(x) is not bool for x in checks.values()):
        raise ValueError("incomplete Sage check report")
    singular_report = streams[3]
    if any(line.lstrip().startswith("?") for line in singular_report.splitlines()):
        raise RuntimeError("Singular reported interpreter error")
    for name in ("A1", "A2"):
        values = re.findall(rf"^SING_{name}=([01])$", singular_report, re.M)
        if len(values) != 1:
            raise ValueError(f"missing or ambiguous Singular report for {name}")
        checks[name] = checks[name] and values[0] == "1"
    out["checks"] = checks
except Exception as exc:
    error = f"{type(exc).__name__}: {exc}"
    print(error, file=sys.stderr)

if os.environ.get("R177_AXIS_LOG_DIR"):
    log_dir = Path(os.environ["R177_AXIS_LOG_DIR"])
    log_dir.mkdir(parents=True, exist_ok=True)
    envelope = dict(axis="sage_singular", status="BLOCKED" if error else
                    ("PASS" if all(out["checks"].values()) else "FAIL"),
                    contract_sha256=CONTRACT_SHA, evidence_class="exact",
                    completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    tool_versions=versions, commands=[r["command"] for r in records],
                    exits=[r["exit"] for r in records], error=error, **out)
    envelope["source_sha256"] = {name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                                 for name in ("run_axis.py","verify_sage.py","verify.sing")}
    (log_dir/"result.json").write_text(json.dumps(envelope, indent=2)+"\n")
    (log_dir/"raw_transcript.json").write_text(json.dumps(records, indent=2)+"\n")
print(json.dumps(out, separators=(",",":")))
sys.exit(1 if error or not all(out["checks"].values()) else 0)
