"""Recompile and audit R177 on the repository's pinned Lean installation.

The working checkout supplies formal/lean-toolchain. Set R177_FORMAL if
invoking outside it, and R177_MATHLIB_CACHE to the extracted v4.31
cache root (the directory containing .lake/build/lib/lean).
"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CONTRACT_SHA = "abc385b522b7f79977a6fcb3ef10b53473353239e95b4a9807ddac1b7e172673"
PROOF_SHA = "d6118774645eee334f3db0cf22616fb28c03b3378d38f2389b2ad1c80438e5a3"
PIN = "leanprover/lean4:v4.31.0"
COMMIT = "68218e876d2a38b1985b8590fff244a83c321783"
MATHLIB = "a53645ea49bc3ba5a02df58d6ae09e49be969f82"
THEOREMS = {
    "A1": ["A1"],
    "A2": ["A2_cross", "A2_det", "A2_exceptional"],
    "A3": ["A3_geometry", "A3_pressures", "A3_trace", "A3_interval",
           "A3_endpoints", "A3_only_positive"],
    "A4": ["A4"],
}
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FORMAL_DEFAULT = Path("/home/cosmosapjw/Dropbox/bianchi/htt_base/formal")
SCRATCH = Path("/tmp/htt_r177_cas_lean")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checks = dict.fromkeys(THEOREMS, False)
    audit = {}
    commands = []
    logs = []
    error = None
    evidence_dir = os.environ.get("R177_LEAN_EVIDENCE_DIR")
    formal = Path(os.environ.get("R177_FORMAL", Path.cwd() / "formal"))
    if not (formal / "lean-toolchain").is_file() and "R177_FORMAL" not in os.environ:
        formal = FORMAL_DEFAULT
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1",
           "MKL_NUM_THREADS": "1", "LEAN_NUM_THREADS": "2", "ELAN_TOOLCHAIN": PIN}
    cache = Path(os.environ.get("R177_MATHLIB_CACHE", SCRATCH / "cache"))
    lean = Path(os.environ.get("R177_LEAN", Path.home() / ".elan/bin/lean"))
    selected = None
    version = None

    def run(args):
        args = [str(arg) for arg in args]
        proc = subprocess.run(args, env=env, cwd=formal, capture_output=True,
                              text=True, timeout=480, check=False)
        commands.append({"argv": args, "cwd": str(formal), "exit_code": proc.returncode})
        logs.append(f"$ {json.dumps(args)}\n{proc.stdout}{proc.stderr}\nexit={proc.returncode}\n")
        if proc.returncode:
            raise RuntimeError(f"command exited {proc.returncode}: {(proc.stdout + proc.stderr)[-4500:]}")
        return proc.stdout

    try:
        contract = Path(os.environ.get("R177_CAS_CONTRACT", HERE.parent / "CAS_CONTRACT.json"))
        if not contract.is_file() and "R177_CAS_CONTRACT" not in os.environ:
            contract = HERE / "CAS_CONTRACT.json"
        if digest(contract) != CONTRACT_SHA:
            raise ValueError("shared contract SHA-256 mismatch")
        if digest(HERE / "R177.lean") != PROOF_SHA:
            raise ValueError("reviewed theorem source SHA-256 mismatch")
        if (formal / "lean-toolchain").read_text().strip() != PIN:
            raise ValueError("formal/lean-toolchain mismatch")
        version = run([lean, "--version"]).strip()
        if COMMIT not in version or "version 4.31.0," not in version:
            raise ValueError(f"unexpected compiler identity: {version}")
        base = cache / ".lake/build/lib/lean"
        if not (base / "Mathlib/LinearAlgebra/Matrix/Rank.olean").is_file():
            raise FileNotFoundError(f"v4.31 mathlib rank module unavailable under {base}")
        expected = {
            "Mathlib/LinearAlgebra/Matrix/Rank.olean": "afd8a9bc0a52826264f6153f8dec8afa56d937ded33f1d3e0c1c7f7f5489a061",
            "Mathlib/Tactic.olean": "639a46a77459a03c26bad5afe7189722bfff823f63d6412804b1e18b9b02fcc5",
        }
        for module, sha in expected.items():
            if digest(base / module) != sha:
                raise ValueError(f"mathlib cache identity mismatch for {module}")
        packages = sorted((cache / ".lake/packages").glob("*/.lake/build/lib/lean"))
        selected = os.pathsep.join(map(str, [base, *packages]))
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="proof_") as temp:
            work = Path(temp)
            env["LEAN_PATH"] = os.pathsep.join([str(work), selected])
            source = work / "R177.lean"
            shutil.copyfile(HERE / source.name, source)
            axsrc = work / "AxiomAudit.lean"
            names = [name for group in THEOREMS.values() for name in group]
            axsrc.write_text("import R177\n" + "".join(
                f"#print axioms R177.{name}\n" for name in names))
            args = [lean, "-j2", f"--root={work}"]
            run([*args, "-o", work / "R177.olean", source])
            axtext = run([*args, axsrc])
            for name in names:
                pat = rf"^'R177\.{name}' depends on axioms: \[([^\]]*)\]$"
                match = re.search(pat, axtext, re.MULTILINE)
                if match:
                    deps = [dep.strip() for dep in match[1].split(",") if dep.strip()]
                elif f"'R177.{name}' does not depend on any axioms" in axtext.splitlines():
                    deps = []
                else:
                    raise ValueError(f"missing audit record for R177.{name}")
                audit[name] = deps
                if set(deps) - ALLOWED_AXIOMS:
                    raise ValueError(f"unapproved axiom in R177.{name}: {deps}")
            for group, names in THEOREMS.items():
                checks[group] = all(name in audit for name in names)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        error = str(exc)
        logs.append(f"failure: {error}\n")
        print(error, file=sys.stderr)
    output = {"checks": checks, "domain_assumption_diff": [], "counterexample": None}
    if evidence_dir:
        dest = Path(evidence_dir)
        dest.mkdir(parents=True, exist_ok=True)
        log = dest / "compile.log"
        log.write_text("\n".join(logs))
        receipt = {
            **output, "axis": "lean", "status": "PASS" if all(checks.values()) else "BLOCKED_OR_FAILED",
            "contract_sha256": CONTRACT_SHA, "source_sha256": digest(HERE / "R177.lean"),
            "wrapper_sha256": digest(Path(__file__)), "evidence_class": "exact",
            "completed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "commands": commands, "lean_version": version, "toolchain_pin": PIN,
            "mathlib_git": MATHLIB, "LEAN_PATH_without_temporary_olean": selected,
            "proof_axioms_audit": audit, "axioms_allowlist": sorted(ALLOWED_AXIOMS),
            "compiler_log_sha256": digest(log), "error": error,
            "claim_ceiling": "bounded scalar components over the reals",
        }
        (dest / "result.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(output))
    return int(not all(checks.values()))


if __name__ == "__main__":
    sys.exit(main())
