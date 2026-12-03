"""R168 orchestrator: executes Axes A, B, and C, verifies non-mutation seals,
and writes BASELINE.json and R168_RESULTS.json.

Run with <= 8 cores and single-thread BLAS/OMP:
  taskset -c 0-7 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    .venv/bin/python -B scripts/r168/run_r168.py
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
from scripts.r168 import association_and_response_audit as ab
from scripts.r168 import dependent_cv_and_controls as c_mod

OUT_DIR = (
    ab.REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R168_ASSOCIATION_RESPONSE_AND_MANUSCRIPT_20261204"
)
DAG_PATH = (
    ab.REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
)
R167_DIR = (
    ab.REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R167_RADIO_DRAFT_AND_SELECTION_AUDIT_20261203"
)


def _git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(ab.REPO_ROOT), *args], text=True
    ).strip()


def build_baseline_record() -> dict:
    r167_base = json.loads(ab.R167_BASELINE_PATH.read_text())
    dirty_check = {}
    for rel, expected_sha in r167_base["dirty"].items():
        p = ab.REPO_ROOT / rel
        if expected_sha is None:
            if p.exists():
                raise ValueError(f"Expected deleted dirty path exists: {rel}")
            dirty_check[rel] = None
        else:
            actual = ab.sha256_file(p)
            if actual != expected_sha:
                raise ValueError(f"Pre-existing dirty file changed: {rel}")
            dirty_check[rel] = actual

    dag_sha = ab.sha256_file(DAG_PATH)
    if dag_sha != r167_base["dag_sha256"]:
        raise ValueError("R78 INTEGRATED_DAG.json hash mismatch")

    r167_seals = {}
    for fn in ("BASELINE.json", "SELECTION_AUDIT.json", "RESEARCH_AND_HANDOFF.md", "manuscript.tex", "manuscript.pdf"):
        fp = R167_DIR / fn
        r167_seals[fn] = ab.sha256_file(fp)

    return {
        "parent_commit": _git("rev-parse", "HEAD"),
        "expected_r167_commit": "a8894e5db8bb3067d276d3c05479adc02d9fc7e9",
        "branch": _git("branch", "--show-current"),
        "dag_sha256": dag_sha,
        "dirty_preserved": dirty_check,
        "r167_immutable_seals": r167_seals,
        "scope": (
            "R168 continuation of R167 radio photometry and threshold-selection paper: "
            "Axis A association provenance decomposition, Axis B channel-separated -10 deg "
            "step vs smooth mode and local metadata/external anchors, Axis C dependence-aware "
            "overlapping-CV uncertainty and synthetic semantic controls, and manuscript convergence. "
            "Zero new data acquisitions; zero BASS/native solver; zero R165-R167/R78 mutation."
        ),
    }


def run_all(out_dir: Path = OUT_DIR) -> dict:
    t0 = time.monotonic()
    out_dir.mkdir(parents=True, exist_ok=True)
    baseline = build_baseline_record()
    (out_dir / "BASELINE.json").write_text(
        json.dumps(baseline, indent=2, allow_nan=False) + "\n"
    )

    r167_audit = json.loads(ab.R167_AUDIT_PATH.read_text())
    d = ab.load_full_outer_with_raw()

    # Run Axis B first so NVSS CATALOG.FIT coordinates can be reused in Axis A missing-NVSS audit
    axis_b, nvss_fit_coords = ab.run_axis_b(d, r167_audit)
    axis_a = ab.run_axis_a(d, r167_audit, nvss_fit_coords=nvss_fit_coords)
    del nvss_fit_coords
    axis_c = c_mod.run_axis_c(d)

    result = {
        "schema": "htt.r168.association_response_and_cv/1",
        "parent_r167_commit": baseline["parent_commit"],
        "r167_selection_audit_sha256": ab.sha256_file(ab.R167_AUDIT_PATH),
        "primary_source_provenance": d["provenance"],
        "raw_catalogue_counts": d["raw_counts"],
        "mask_sha256": r165.MASK_SHA,
        "n_mask_pixels": d["n_mask"],
        "code_sha256": {
            "association_and_response_audit.py": ab.sha256_file(ab.__file__),
            "dependent_cv_and_controls.py": ab.sha256_file(c_mod.__file__),
            "run_r168.py": ab.sha256_file(__file__),
            "r167_selection_audit.py": ab.sha256_file(r167.__file__),
            "r165_radio_cross.py": ab.sha256_file(r165.__file__),
        },
        "axis_a_association_provenance": axis_a,
        "axis_b_instrumental_step_and_metadata": axis_b,
        "axis_c_dependent_cv_and_controls": axis_c,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "total_seconds": float(time.monotonic() - t0),
        "claim_boundary": (
            "Relative radio photometry and threshold-selection study on existing local snapshots. "
            "No absolute flux-gain attribution, no cosmological dipole claim, no astrophysical "
            "non-detection interpretation of missing associations, and no substitution of "
            "synthetic semantic controls for observational calibration."
        ),
    }
    out_path = out_dir / "R168_RESULTS.json"
    out_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = ap.parse_args()
    res = run_all(args.out_dir)
    a10 = res["axis_a_association_provenance"]["10arcsec"]
    b10 = res["axis_b_instrumental_step_and_metadata"]["per_radius"]["10arcsec"]["four_model_comparison"]
    print(
        json.dumps(
            {
                "total_seconds": round(res["total_seconds"], 2),
                "a10_parent_n": a10["parent_n"],
                "a10_flag2_100mJy_share": a10["threshold_mark_decomposition"]["100"]["flag2_share_of_minus_nvss_only"],
                "a10_flag2_200mJy_share": a10["threshold_mark_decomposition"]["200"]["flag2_share_of_minus_nvss_only"],
                "b10_fwl_err": b10["fwl_shift_identity_max_abs_err"],
                "b10_M3_step_rM_rN_y1": b10["models"]["outer_angular_step"]["step_coef"][:3],
            },
            indent=2,
        )
    )
