#!/usr/bin/env python3
"""Reproduce existing finite HTT checks in a new output directory.

This is a packaging/reproduction entrypoint, not a new mathematical review.
Original author/reviewer scripts and evidence are read-only. Each script is
copied into its own output subdirectory before subprocess execution.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time


CASES = (
    dict(name="identifiability", group="author", script="math_identifiability/identifiability_exact.py",
         result="identifiability_exact_results.json", cli_output=False, records="checks",
         count_key="number_of_checks", expected=27,
         original_result="math_identifiability/identifiability_exact_results.json"),
    dict(name="matrix_moments", group="author", script="math_moments/moment_exact_checks.py",
         result="MOMENT_EXACT_RESULTS.json", cli_output=True, records="records",
         count_key="count", expected=27,
         original_result="math_moments/run_exact_repaired/MOMENT_EXACT_RESULTS.json"),
    dict(name="common_law", group="author", script="checks/htt_common_law_checks.py",
         result="RESULTS.json", cli_output=True, records="records",
         count_key="record_count", expected=24,
         original_result="computations/common_law/RESULTS.json"),
    dict(name="law_diagrams", group="author", script="math_law_diagrams/law_diagrams_exact.py",
         result="law_diagrams_exact_results.json", cli_output=False, records="checks",
         count_key="number_of_checks", expected=28,
         original_result="math_law_diagrams/law_diagrams_exact_results.json"),
    dict(name="statistical_methods", group="author", script="checks/statistical_methods_exact.py",
         result="RESULTS.json", cli_output=True, records="records",
         count_key="record_count", expected=8,
         original_result="computations/statistical_methods_repaired/RESULTS.json"),
    dict(name="independent_review_checks", group="independent_existing_review",
         script="review/independent_checks.py", result="INDEPENDENT_CHECKS.json",
         cli_output=False, expected=3, original_result="review/INDEPENDENT_CHECKS.json"),
)
REVIEW_KEYS = ("singular_matrix_realization", "boundary_support_dual", "posterior_tv_saturation")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def imported_roots(path: Path) -> list[str]:
    roots = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                raise ValueError(f"Relative import needs an explicit copied dependency: {path}")
            if node.module:
                roots.add(node.module.split(".")[0])
    unknown = roots - set(sys.stdlib_module_names) - {"sympy"}
    if unknown:
        raise ValueError(f"Unpackaged dependencies in {path}: {sorted(unknown)}")
    return sorted(roots)


def inspect_result(case: dict, path: Path) -> tuple[int, bool, str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if case["group"] == "author":
        records = payload.get(case["records"])
        if not isinstance(records, list):
            raise ValueError("Expected the declared finite-assertion record list")
        count = len(records)
        declared_count = payload.get(case["count_key"])
        ok = (type(declared_count) is int and declared_count == count == case["expected"]
              and payload.get("all_passed") is True
              and all(isinstance(r, dict) and r.get("passed") is True for r in records))
        return count, ok, "actual record list, declared count and every passed field inspected"
    observed = [key for key in REVIEW_KEYS if isinstance(payload.get(key), dict)]
    ok = (len(observed) == case["expected"]
          and all(payload[key].get("status") == "passed" for key in observed))
    return len(observed), ok, "three named outputs of the already-completed independent review inspected"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="New directory; an existing destination is rejected without overwriting it")
    parser.add_argument("--timeout-seconds", type=float, default=120.0,
                        help="Wall-clock timeout per copied script (default: 120)")
    args = parser.parse_args()
    if args.timeout_seconds <= 0:
        parser.error("--timeout-seconds must be positive")
    source_root = Path(__file__).resolve().parent
    output = args.output.expanduser().resolve()
    if output.exists():
        parser.error(f"Output already exists; choose a new directory: {output}")
    output.mkdir(parents=True, exist_ok=False)
    receipt_path = output / "REPRODUCTION_RECEIPT.json"
    receipt = {
        "schema_version": 1,
        "purpose": "reproduction of preserved finite checks; not a new review or universal proof",
        "started_at": now(),
        "source_root": str(source_root),
        "output_root": str(output),
        "entrypoint_sha256": digest(Path(__file__).resolve()),
        "environment": {"python": platform.python_version(), "python_executable": sys.executable,
                        "platform": platform.platform(), "machine": platform.machine()},
        "timeout_seconds_per_script": args.timeout_seconds,
        "expected_author_records": 114,
        "expected_existing_independent_checks": 3,
        "runs": [],
        "source_hashes_before": {},
        "source_hashes_after": {},
        "status": "running",
        "non_claims": [
            "Finite exact examples do not prove the universal theorems in the proof documents.",
            "This reproduction is not a new independent mathematical review.",
            "No htt_base native solver, empirical data analysis, physical posterior, or project test suite is run.",
            "The existing review's three finite checks remain separate from the 114 author records."
        ],
    }
    started = time.perf_counter()

    def save() -> None:
        receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

    save()
    try:
        receipt["environment"]["sympy"] = importlib.metadata.version("sympy")
        protected = set()
        for case in CASES:
            if not (source_root / case["script"]).is_file():
                raise FileNotFoundError(f"Required packaged script is missing: {case['script']}")
            protected.add(case["script"])
            if (source_root / case["original_result"]).is_file():
                protected.add(case["original_result"])
        receipt["source_hashes_before"] = {p: digest(source_root/p) for p in sorted(protected)}
        save()
        for case in CASES:
            run_dir = output / case["name"]
            run_dir.mkdir()
            source = source_root / case["script"]
            copied = run_dir / source.name
            imports = imported_roots(source)
            shutil.copyfile(source, copied)
            source_hash = digest(source)
            copied_hash = digest(copied)
            if copied_hash != source_hash:
                raise RuntimeError(f"Copied script differs from source bytes: {case['script']}")
            target = run_dir / case["result"]
            argv = [sys.executable, str(copied)]
            if case["cli_output"]:
                argv += ["--output", str(target)]
            record = {
                "name": case["name"], "group": case["group"],
                "source_script": case["script"], "source_sha256": source_hash,
                "copied_script": str(copied.relative_to(output)), "copied_sha256": copied_hash,
                "imports": imports, "argv": argv, "cwd": str(run_dir),
                "expected_records": case["expected"], "observed_records": None,
                "started_at": now(), "status": "running",
                "stdout": str((run_dir/"stdout.txt").relative_to(output)),
                "stderr": str((run_dir/"stderr.txt").relative_to(output)),
                "result": str(target.relative_to(output)),
            }
            receipt["runs"].append(record)
            save()
            t0 = time.perf_counter()
            try:
                with (run_dir/"stdout.txt").open("w", encoding="utf-8") as stdout, (run_dir/"stderr.txt").open("w", encoding="utf-8") as stderr:
                    proc = subprocess.run(argv, cwd=run_dir, stdout=stdout, stderr=stderr,
                                          timeout=args.timeout_seconds, check=False)
                record["exit_status"] = proc.returncode
                if proc.returncode != 0:
                    record["status"] = "process_failed"
                elif not target.is_file():
                    record["status"] = "result_missing"
                else:
                    observed, ok, validation = inspect_result(case, target)
                    record["observed_records"] = observed
                    record["result_validation"] = validation
                    record["all_records_passed"] = ok
                    record["status"] = "verified_finite_records" if ok else "result_validation_failed"
                    record["result_sha256"] = digest(target)
            except subprocess.TimeoutExpired:
                record["status"] = "timeout"
                record["exit_status"] = None
            except Exception as exc:
                record["status"] = "execution_or_result_error"
                record["error"] = f"{type(exc).__name__}: {exc}"
            finally:
                record["runtime_seconds"] = time.perf_counter()-t0
                record["copied_sha256_after"] = digest(copied)
                record["copied_script_unchanged"] = record["copied_sha256_after"] == copied_hash
                for log_name in ("stdout.txt", "stderr.txt"):
                    path = run_dir / log_name
                    if path.is_file():
                        record[log_name.replace(".", "_")+"_sha256"] = digest(path)
                save()
        receipt["source_hashes_after"] = {p: digest(source_root/p) for p in sorted(protected)}
        receipt["original_sources_and_evidence_unchanged"] = receipt["source_hashes_before"] == receipt["source_hashes_after"]
        receipt["observed_author_records"] = sum(r["observed_records"] or 0 for r in receipt["runs"] if r["group"] == "author")
        receipt["observed_existing_independent_checks"] = sum(r["observed_records"] or 0 for r in receipt["runs"] if r["group"] == "independent_existing_review")
        success = (len(receipt["runs"]) == len(CASES)
                   and all(r["status"] == "verified_finite_records" and r["copied_script_unchanged"] for r in receipt["runs"])
                   and receipt["observed_author_records"] == 114
                   and receipt["observed_existing_independent_checks"] == 3
                   and receipt["original_sources_and_evidence_unchanged"])
        receipt["status"] = "completed_verified_finite_records" if success else "failed_or_incomplete"
    except Exception as exc:
        receipt["status"] = "preparation_or_execution_error"
        receipt["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        receipt["finished_at"] = now()
        receipt["runtime_seconds"] = time.perf_counter()-started
        save()
    print(json.dumps({
        "status": receipt["status"],
        "author_records": receipt.get("observed_author_records", 0),
        "existing_independent_checks": receipt.get("observed_existing_independent_checks", 0),
        "original_evidence_unchanged": receipt.get("original_sources_and_evidence_unchanged"),
        "receipt": str(receipt_path),
    }, ensure_ascii=False, indent=2))
    return 0 if receipt["status"] == "completed_verified_finite_records" else 1


if __name__ == "__main__":
    raise SystemExit(main())
