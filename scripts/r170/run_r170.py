"""R170 orchestrator: verifies R169 baseline & non-mutation seals, runs TAP/PAF/noscale/
time-domain analyses + MeerKLASS/FIRST/selection-readiness audits, and writes
BASELINE.json and R170_RESULTS.json.

Run with <= 8 cores and single-thread BLAS/OMP:
  taskset -c 0-7 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    .venv/bin/python -B scripts/r170/run_r170.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167
from scripts.r168 import association_and_response_audit as r168
from scripts.r170 import acquire_external_radio as acq_mod
from scripts.r170 import external_anchors_and_selection_readiness as ext_mod
from scripts.r170 import tap_and_paf_response as tap_mod

REPO_ROOT = r168.REPO_ROOT
OUT_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204"
)
DAG_PATH = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
)
R167_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R167_RADIO_DRAFT_AND_SELECTION_AUDIT_20261203"
)
R168_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R168_ASSOCIATION_RESPONSE_AND_MANUSCRIPT_20261204"
)
R169_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R169_FLAG_POLICY_IDENTIFIED_SET_20261204"
)
EXPECTED_R169_COMMIT = "087e5b56d874129bcd70936e351e8d3e584daad4"


def _git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(REPO_ROOT), *args], text=True
    ).strip()


def build_baseline_record() -> dict:
    r169_base = json.loads((R169_DIR / "BASELINE.json").read_text())
    dirty_check = {}
    for rel, expected_sha in r169_base["dirty"].items():
        p = REPO_ROOT / rel
        if expected_sha is None:
            if p.exists():
                raise ValueError(f"Expected deleted dirty path exists: {rel}")
            dirty_check[rel] = None
        else:
            actual = r168.sha256_file(p)
            if actual != expected_sha:
                raise ValueError(f"Pre-existing dirty file changed: {rel}")
            dirty_check[rel] = actual

    dag_sha = r168.sha256_file(DAG_PATH)
    if dag_sha != r169_base["dag_sha256"]:
        raise ValueError("R78 INTEGRATED_DAG.json hash mismatch")

    r169_manifest = json.loads((R169_DIR / "MANIFEST.json").read_text())
    r169_seals = {}
    for rel, expected_sha in r169_manifest["file_sha256"].items():
        actual = r168.sha256_file(REPO_ROOT / rel)
        if actual != expected_sha:
            raise ValueError(f"Immutable R169 file changed: {rel}")
        r169_seals[rel] = actual

    r168_seals = {}
    for fn in ("BASELINE.json", "R168_RESULTS.json", "RESEARCH_AND_HANDOFF.md", "manuscript.tex", "manuscript.pdf"):
        r168_seals[fn] = r168.sha256_file(R168_DIR / fn)

    r167_seals = {}
    for fn in ("BASELINE.json", "SELECTION_AUDIT.json", "RESEARCH_AND_HANDOFF.md", "manuscript.tex", "manuscript.pdf"):
        r167_seals[fn] = r168.sha256_file(R167_DIR / fn)

    return {
        "parent_commit": _git("rev-parse", "HEAD"),
        "expected_r169_commit": EXPECTED_R169_COMMIT,
        "parent_tree": _git("rev-parse", "HEAD^{tree}"),
        "branch": _git("branch", "--show-current"),
        "dag_sha256": dag_sha,
        "dirty_preserved": dirty_check,
        "r167_immutable_seals": r167_seals,
        "r168_immutable_seals": r168_seals,
        "r169_immutable_seals": r169_seals,
        "scope": (
            "R170 owner-authorized public acquisition onto /mnt/extdrive/htt_downloads/htt_r170/ "
            "and observational analysis: CASDA TAP observation metadata recovery (mid & high), "
            "36-antenna ASKAP PAF temperature telemetry (AWST->UTC verified), curated vs unscaled "
            "RACS-mid1 comparison, same-source multi-epoch duplicate-tile test, MeerKLASS L-band DR1 "
            "and VLA FIRST 5 arcsec morphology/compact-source audits, public selection-function code "
            "readiness audit, and revised radio manuscript. Zero mutation of R165-R169, R78 DAG, "
            "pr_backlog.yaml, BASS/native solver, or 15 pre-existing dirty files."
        ),
    }


def run_all(out_dir: Path = OUT_DIR) -> dict:
    t0 = time.monotonic()
    out_dir.mkdir(parents=True, exist_ok=True)
    baseline = build_baseline_record()
    (out_dir / "BASELINE.json").write_text(
        json.dumps(baseline, indent=2, allow_nan=False) + "\n"
    )

    acq_manifest_path = out_dir / "ACQUISITION_MANIFEST.json"
    if not acq_manifest_path.is_file():
        raise FileNotFoundError(f"Missing {acq_manifest_path}; run acquire_external_radio.py first.")

    d_base = r168.load_full_outer_with_raw()
    part1, shared = tap_mod.run_tap_and_paf_analysis(d_base=d_base)
    part2 = ext_mod.run_external_anchors_and_readiness(shared=shared, acq_manifest_path=acq_manifest_path)

    result = {
        "schema": "htt.r170.external_metadata_paf_and_anchors/1",
        "parent_r169_commit": baseline["parent_commit"],
        "acquisition_manifest_sha256": r168.sha256_file(acq_manifest_path),
        "primary_source_provenance": d_base["provenance"],
        "mask_sha256": r165.MASK_SHA,
        "code_sha256": {
            "acquire_external_radio.py": r168.sha256_file(acq_mod.__file__),
            "tap_and_paf_response.py": r168.sha256_file(tap_mod.__file__),
            "external_anchors_and_selection_readiness.py": r168.sha256_file(ext_mod.__file__),
            "run_r170.py": r168.sha256_file(__file__),
            "r168_association_and_response_audit.py": r168.sha256_file(r168.__file__),
            "r167_selection_audit.py": r168.sha256_file(r167.__file__),
            "r165_radio_cross.py": r168.sha256_file(r165.__file__),
        },
        "part1_tap_paf_noscale_and_timedomain": part1,
        "part2_external_anchors_and_selection_readiness": part2,
        "versions": {
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
        "total_seconds": float(time.monotonic() - t0),
        "claim_boundary": (
            "Relative radio photometry, ASKAP observation/PAF telemetry, external southern/VLA "
            "comparison, and selection-function readiness audit. Schedule-declination confounding "
            "is quantified explicitly; no absolute northern L-band flux anchor is claimed, no "
            "cosmological dipole is inferred, and full four-band injection-recovery remains open "
            "pending authenticated CASDA tile images."
        ),
    }
    out_path = out_dir / "R170_RESULTS.json"
    out_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = ap.parse_args()
    res = run_all(args.out_dir)
    p1 = res["part1_tap_paf_noscale_and_timedomain"]
    p2 = res["part2_external_anchors_and_selection_readiness"]
    print(
        json.dumps(
            {
                "total_seconds": round(res["total_seconds"], 2),
                "lag_check": p1["tap_and_paf_summary"]["paf_telemetry_meta"]["empirical_diurnal_lag_check"],
                "mid_mjd_is_utc": p1["tap_and_paf_summary"]["racs_mid_25arcsec_tap"]["proves_scan_start_mjd_is_utc_mjd_despite_unit_yr"],
                "high_1to1_vs_multi": {
                    "1to1": p1["tap_and_paf_summary"]["racs_high_tap_and_obs"]["clean10_unambiguous_1to1_rows"],
                    "multi": p1["tap_and_paf_summary"]["racs_high_tap_and_obs"]["clean10_reobserved_multi_sbid_rows"],
                },
                "noscale_matched": p1["curated_vs_unscaled_mid1"]["clean10_reciprocal_10arcsec_matched"],
                "td_bright50_pairs": p1["time_domain_duplicate_tile_test"]["subsets"]["bright_ge50mJy_all"]["n_pairs"],
                "meerklass_matched": p2["meerklass_lband_dr1"]["subsets"]["all_isolated_reciprocal_10arcsec"]["n"],
                "first_flag2_in_cov": p2["first_14dec17"]["morphology_audit_5arcsec"]["mid_flag2_41_candidates"]["in_first_north_coverage"],
                "first_compact_north": p2["first_14dec17"]["compact_point_source_check"]["n_strict_north_coverage_map"],
            },
            indent=2,
        )
    )
