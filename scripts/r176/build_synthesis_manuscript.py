"""Programmatic builder for the R176 combined R32-R175 methods manuscript.

Consumes only frozen R32 and R175 JSON/CSV/NPZ/PDF artifacts and verifies all
preservation boundaries fail-closed. Never reads raw Planck/WMAP FITS files,
never downloads data, and never imports R165-R174 analysis code.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np

from scripts.r175.qo_fibre import gram_completion, metric
from scripts.r175.summary_bounds import reduced_scatter_bounds

REPO_ROOT = Path(__file__).resolve().parents[2]
R32_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "PUBLICATION_ACCELERATION_20261025/products/R32-01-QO-METHODS"
)
R175_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R175_QO_COMMON_FIBRE_20261204"
)
R176_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R176_R32_R175_METHODS_SYNTHESIS_20261205"
)

EXPECTED_BRANCH = "research/r162-frg-observable-closure-20261202"
EXPECTED_R175_COMMIT = "863db91321244e36baa32d6cae7ce80f3e4654a2"
EXPECTED_R175_TREE = "ef85c38ab7f43c19c57b69a6bb6b67b406c8c7ac"
EXPECTED_R32_MAIN_SHA256 = (
    "e7bf9e5b7fbfccf7f168b93350c8b4b9c9b797baf8e42e81ec580d86a19198c4"
)
PROTECTED_SHA256 = {
    "docs/research_program/observational_publication_20261015/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json": (
        "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
    ),
    "docs/codex_handoff/pr_backlog.yaml": (
        "f999fc505a19a9be10f01ea843737c4886553da77dbb7a56f130c589029a9d8a"
    ),
    "machine_readable/pr_backlog.yaml": (
        "f999fc505a19a9be10f01ea843737c4886553da77dbb7a56f130c589029a9d8a"
    ),
}
R176_SCOPE_PREFIXES = (
    "scripts/r176/",
    "tests/r176/",
    "docs/research_program/observational_publication_20261015/R176_R32_R175_METHODS_SYNTHESIS_20261205/",
)
TRANSIENT_TEX_FILES = (
    "main.aux",
    "main.blg",
    "main.fdb_latexmk",
    "main.fls",
    "main.log",
    "main.out",
    "mainNotes.bib",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(repo_root: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout


def _is_r176_path(rel_path: str) -> bool:
    return any(rel_path == p.rstrip("/") or rel_path.startswith(p) for p in R176_SCOPE_PREFIXES)


def verify_baseline_and_preservation(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Fail-closed verification of R32, R175, dirty tracked, untracked, and protected files."""
    branch = _git(repo_root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != EXPECTED_BRANCH:
        raise RuntimeError(f"Unexpected branch: {branch!r} != {EXPECTED_BRANCH!r}")
    head = _git(repo_root, "rev-parse", "HEAD").strip()
    tree = _git(repo_root, "rev-parse", "HEAD^{tree}").strip()

    r32_main = R32_DIR / "report/main.tex"
    r32_sha = sha256_file(r32_main)
    if r32_sha != EXPECTED_R32_MAIN_SHA256:
        raise RuntimeError(f"R32 main.tex SHA mismatch: {r32_sha}")

    r175_manifest = json.loads((R175_DIR / "MANIFEST.json").read_text())
    r175_files = r175_manifest["files"]
    r175_mismatches: list[str] = []
    for rel_path, meta in r175_files.items():
        fp = repo_root / rel_path
        if not fp.exists():
            r175_mismatches.append(f"missing:{rel_path}")
            continue
        if fp.stat().st_size != meta["bytes"] or sha256_file(fp) != meta["sha256"]:
            r175_mismatches.append(f"hash_or_size:{rel_path}")
    if r175_mismatches:
        raise RuntimeError(f"R175 MANIFEST verification failed: {r175_mismatches[:5]}")

    protected_verified: dict[str, dict[str, Any]] = {}
    for rel_path, expected in PROTECTED_SHA256.items():
        actual = sha256_file(repo_root / rel_path)
        if actual != expected:
            raise RuntimeError(f"Protected file changed: {rel_path} ({actual} != {expected})")
        protected_verified[rel_path] = {"sha256": actual, "unchanged": True}

    r175_baseline = json.loads((R175_DIR / "BASELINE.json").read_text())
    expected_dirty = r175_baseline["dirty_identity"]

    tracked_lines = [
        line
        for line in _git(repo_root, "status", "--porcelain=v1", "-uno").splitlines()
        if line.strip()
    ]
    observed_dirty_outside: dict[str, str] = {}
    for line in tracked_lines:
        code = line[:2]
        path = line[3:]
        if _is_r176_path(path):
            continue
        observed_dirty_outside[path] = code

    if set(observed_dirty_outside.keys()) != set(expected_dirty.keys()):
        raise RuntimeError(
            "Dirty tracked file set outside R176 changed: "
            f"extra={sorted(set(observed_dirty_outside) - set(expected_dirty))}, "
            f"missing={sorted(set(expected_dirty) - set(observed_dirty_outside))}"
        )

    dirty_verified: dict[str, dict[str, Any]] = {}
    for rel_path, exp in expected_dirty.items():
        code = observed_dirty_outside[rel_path]
        if code != exp["status"]:
            raise RuntimeError(f"Dirty status mismatch on {rel_path}: {code!r} != {exp['status']!r}")
        fp = repo_root / rel_path
        if exp["exists"]:
            actual_sha = sha256_file(fp)
            if actual_sha != exp["sha256"]:
                raise RuntimeError(f"Dirty file hash mismatch on {rel_path}")
            dirty_verified[rel_path] = {"status": code, "sha256": actual_sha, "unchanged": True}
        else:
            if fp.exists():
                raise RuntimeError(f"Expected deleted dirty file reappeared: {rel_path}")
            dirty_verified[rel_path] = {"status": code, "sha256": None, "unchanged": True}

    expected_untracked_lines = [
        line
        for line in (R175_DIR / "BASELINE_UNTRACKED_STATUS.txt").read_text().splitlines()
        if line.strip()
    ]
    all_status_lines = [
        line
        for line in _git(repo_root, "status", "--porcelain=v1").splitlines()
        if line.strip()
    ]
    observed_untracked_outside = [
        line
        for line in all_status_lines
        if line.startswith("?? ") and not _is_r176_path(line[3:])
    ]
    if observed_untracked_outside != expected_untracked_lines:
        exp_set = set(expected_untracked_lines)
        obs_set = set(observed_untracked_outside)
        raise RuntimeError(
            "Pre-existing untracked status list changed outside R176: "
            f"extra={sorted(obs_set - exp_set)[:5]}, missing={sorted(exp_set - obs_set)[:5]}"
        )

    return {
        "package": "R176_R32_R175_METHODS_SYNTHESIS_20261205",
        "owner_date": "2026-12-05",
        "branch": branch,
        "head_observed": head,
        "tree_observed": tree,
        "expected_r175_delivery_commit": EXPECTED_R175_COMMIT,
        "expected_r175_delivery_tree": EXPECTED_R175_TREE,
        "r32_original_main_tex_path": str(r32_main.relative_to(repo_root)),
        "r32_original_main_tex_sha256": r32_sha,
        "r175_manifest_entries_verified": len(r175_files),
        "r175_manifest_mismatches": 0,
        "dirty_tracked_count": len(dirty_verified),
        "dirty_identity_verified": dirty_verified,
        "preexisting_untracked_status_entries": len(observed_untracked_outside),
        "preexisting_untracked_status_unchanged": True,
        "protected_sha256": protected_verified,
        "scope_new_paths": list(R176_SCOPE_PREFIXES),
        "result": "PASS",
    }


def render_and_stage_figures(repo_root: Path = REPO_ROOT, out_dir: Path = R176_DIR) -> dict[str, Any]:
    """Render R175 figures from frozen JSON via scripts/r175/render_report.py and stage R32 PDFs."""
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "NUMEXPR_NUM_THREADS": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    cmd = [
        sys.executable,
        "-B",
        str(repo_root / "scripts/r175/render_report.py"),
        "--results",
        str(R175_DIR),
        "--output",
        str(fig_dir),
    ]
    res = subprocess.run(cmd, cwd=repo_root, env=env, check=True, capture_output=True, text=True)

    staged: dict[str, Any] = {
        "r175_render_command": " ".join(cmd),
        "r175_render_stdout": res.stdout.strip(),
        "r175_figures": {},
        "r32_figures": {},
    }
    for name in ("joint_information.pdf", "joint_information.png", "operator_controls.pdf", "operator_controls.png"):
        fp = fig_dir / name
        if not fp.exists():
            raise RuntimeError(f"Expected rendered R175 figure missing: {fp}")
        staged["r175_figures"][name] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    for src_name, dst_name in (
        ("geometry.pdf", "r32_geometry.pdf"),
        ("extremizer.pdf", "r32_extremizer.pdf"),
        ("optical.pdf", "r32_optical.pdf"),
    ):
        src = R32_DIR / "report/figures" / src_name
        dst = fig_dir / dst_name
        shutil.copyfile(src, dst)
        src_sha = sha256_file(src)
        dst_sha = sha256_file(dst)
        if src_sha != dst_sha:
            raise RuntimeError(f"R32 figure copy mismatch for {src_name}")
        staged["r32_figures"][dst_name] = {
            "source": str(src.relative_to(repo_root)),
            "bytes": dst.stat().st_size,
            "sha256": dst_sha,
        }
    return staged


def verify_numerical_witnesses() -> dict[str, Any]:
    """Run deterministic regression witnesses and counterexamples against scripts.r175."""
    q_diag = np.diag([1.0, -1.0, 0.0])

    # Witness 1: impossible zero-norm row must raise ValueError even beside a 1e6 row.
    rejected = False
    reject_msg = ""
    try:
        reduced_scatter_bounds(q_diag, [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], [1e6, 0.0])
    except ValueError as exc:
        rejected = True
        reject_msg = str(exc)
    if not rejected:
        raise RuntimeError("Per-row feasibility witness failed to reject impossible zero-norm row")

    # Witness 2: large common contraction with small dispersion -> exact visible_scatter = 15/64.
    w2 = reduced_scatter_bounds(
        q_diag, [[1e8, 0.0, 0.0], [1e8 + 1.0, 0.0, 0.0]], [3e8, 3e8]
    )
    exact_vis = 15.0 / 64.0
    vis_err = abs(w2["visible_scatter"] - exact_vis)
    if vis_err > 1e-12:
        raise RuntimeError(f"Centered visible scatter witness error {vis_err}")

    # Witness 3: zero contractions with radii [1e8, 1e8+1] -> exact lower hidden bound = 1/4.
    w3 = reduced_scatter_bounds(q_diag, [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]], [1e8, 1e8 + 1.0])
    exact_low = 0.25
    low_err = abs(float(w3["hidden_scatter_bounds"][0]) - exact_low)
    if low_err > 1e-12:
        raise RuntimeError(f"Centered radius dispersion witness error {low_err}")

    # Counterexample 1: 3x3 pairwise feasible, negative eigenvalue -1/2.
    s3 = np.array([[1.0, -0.75, -0.75], [-0.75, 1.0, -0.75], [-0.75, -0.75, 1.0]])
    c1 = gram_completion(q_diag, np.zeros((3, 3)), s3)
    if c1["feasible"]:
        raise RuntimeError("3x3 pairwise counterexample unexpectedly marked feasible")

    # Counterexample 2: 5x5 identity Gram, PSD in R^7 but rank 5 > 4.
    c2 = gram_completion(q_diag, np.zeros((5, 3)), np.eye(5))
    if c2["feasible"] or c2["positive_rank"] != 5:
        raise RuntimeError("5x5 rank-5 counterexample failed")

    # Sharp condition number witness: eigenvalue ratio (1, -1/5, -4/5) -> kappa_2(M_Q) = 5/3.
    q_sharp = np.diag([1.0, -0.2, -0.8])
    evals = np.linalg.eigvalsh(metric(q_sharp))
    kappa_sharp = float(evals.max() / evals.min())
    if abs(kappa_sharp - 5.0 / 3.0) > 1e-14:
        raise RuntimeError(f"Sharp condition witness mismatch: {kappa_sharp}")

    return {
        "witness_per_row_reject": {"rejected": rejected, "message": reject_msg},
        "witness_centered_visible": {
            "exact": exact_vis,
            "computed": float(w2["visible_scatter"]),
            "abs_error": float(vis_err),
        },
        "witness_centered_radius_lower": {
            "exact": exact_low,
            "computed": float(w3["hidden_scatter_bounds"][0]),
            "abs_error": float(low_err),
        },
        "counterexample_3x3_pairwise": {
            "feasible": bool(c1["feasible"]),
            "eigenvalues": [float(x) for x in c1["eigenvalues"]],
        },
        "counterexample_5x5_rank5": {
            "feasible": bool(c2["feasible"]),
            "positive_rank": int(c2["positive_rank"]),
        },
        "sharp_kappa_witness": {
            "eigenvalue_ratio": [1.0, -0.2, -0.8],
            "exact": 5.0 / 3.0,
            "computed": kappa_sharp,
            "abs_error": abs(kappa_sharp - 5.0 / 3.0),
        },
    }


def _fmt_sci(val: float, digits: int = 5) -> str:
    s = f"{val:.{digits}e}"
    mant, exp = s.split("e")
    return rf"${mant}\times 10^{{{int(exp)}}}$"


def _fmt_f(val: float, digits: int = 6) -> str:
    return f"{val:.{digits}f}"


def _build_claim_lineage_data() -> list[dict[str, str]]:
    return [
        {
            "category": "Established prior art",
            "item": "Tensor covariants, discriminant $t^3-6j^2=12\\|K\\|_F^2$, chiral moments",
            "status": "established",
            "source": "Olive & Auffray (2014); Desmorat et al. (2022); Pisanty et al. (2026)",
        },
        {
            "category": "Established prior art",
            "item": "PSD/bounded-rank Gram completion; polygon reachability and Boolean LP",
            "status": "established",
            "source": "Laurent & Varvitsiotis (2014); Hailperin (1965); Pr\\'ekopa (1990)",
        },
        {
            "category": "Established prior art",
            "item": "Complete BipoSH covariance $A^{LM}_{\\ell_1\\ell_2}$, minimum-variance $a_{\\ell m}$, multi-release CMB morphology",
            "status": "established",
            "source": "Planck 2013 XXIII Sec. 5.7 Eq. (34); de Oliveira-Costa & Tegmark (2006); Copi et al. (2015); BeyondPlanck/Cosmoglobe (2023); Patel et al. (2025); Herold et al. (2026)",
        },
        {
            "category": "Retained R32",
            "item": "Single-carrier $M_Q=\\frac{t}{3}I+\\frac{2}{5}Q^2$, lift $L_Q$, ellipsoid $v^{\\mathsf T}M_Q^{-1}v\\le o^2$, sharp $|\\chi|\\le \\frac{4\\sqrt{2}}{135}\\|Q\\|^6\\|O\\|^3$",
            "status": "derived / checked",
            "source": "R32 main.tex Thms. 1--2 (SHA e7bf9e5b...); priority unresolved",
        },
        {
            "category": "Retained R32",
            "item": "Same-congruence local magnitude response $O_\\mu=\\kappa L_S d+R_3$, bound $E_3(\\varepsilon)$, exact full-field inverse",
            "status": "derived / checked",
            "source": "R32 main.tex Prop. 3, Cor. 4; Kristian & Sachs (1966); Heinesen (2021)",
        },
        {
            "category": "New R175",
            "item": "Common-fibre $m$-carrier realization $E=S-B\\succeq 0$, $\\operatorname{rank}E\\le 4$, counterexamples, nonzero-$\\chi$ simplex",
            "status": "derived / checked / verified",
            "source": "R175 MULTI_FIBRE_THEORY.md; CHECK_RESULTS.json; scripts/r175/qo_fibre.py",
        },
        {
            "category": "New R175",
            "item": "Sharp deterministic summary-only interval $[\\mu-s_{\\max}^2,\\mu-s_{\\min}^2]$ and one-scalar closure $g=\\|\\sum w_a O_a\\|^2$",
            "status": "derived / checked / verified",
            "source": "R175 REDUCED_SUMMARY_BOUNDS.md; scripts/r175/summary_bounds.py",
        },
        {
            "category": "New R175",
            "item": "Noncommuting $C_PL_Q$, sharp $\\kappa_2(M_Q)\\le 5/3$, $|f_{\\rm hid}(P)-f_{\\rm hid}(Q)|\\le d_{PQ}$, repaired centering/tolerances",
            "status": "derived / checked / verified",
            "source": "R175 MULTI_FIBRE_THEORY.md; REVISION_AND_AUDIT.md; tests/r175 (19 passed)",
        },
        {
            "category": "New R175",
            "item": "Pointwise $\\mathcal P_1[f_2f_3]=\\frac{6}{35}(O:Q)\\cdot n$, $xyz\\in\\ker(L_1\\oplus L_3)$, $L=5$ Cartan injectivity baseline",
            "status": "derived / checked / verified",
            "source": "R175 BIPOSH_AND_OPERATOR_ADDENDUM.md; OPERATOR_DIAGNOSIS.json",
        },
        {
            "category": "New R175",
            "item": "Conditional 5-product Planck/WMAP scatter, crossed $Q/O$ grid, matched-footprint N128, separate FFP300/Haar",
            "status": "verified conditional description",
            "source": "R175 MAP_RESULTS.json; JOINT_REFINEMENT.json; OPERATOR_DIAGNOSIS.json; PAIRED_RESPONSE.json",
        },
        {
            "category": "Boundary / Blocked",
            "item": "External priority of STF synthesis; decisive standalone cosmology/chirality significance",
            "status": "unresolved / not_established",
            "source": "R175 DECISION_AND_BLOCKERS.json; BIPOSH_DIFFERENTIATION_ADDENDUM_KO.md",
        },
        {
            "category": "Boundary / Blocked",
            "item": "Physical noise/foreground/calibration source attribution and joint Planck--WMAP likelihood",
            "status": "BLOCKED_INPUT",
            "source": "R175 DECISION_AND_BLOCKERS.json (requires matched joint end-to-end propagation)",
        },
    ]


def _tex_wrap(text: str) -> str:
    return (
        text.replace("_", r"\_\allowbreak ")
        .replace("/", r"/\allowbreak ")
        .replace("&", r"\&")
    )


def extract_and_write_tables(repo_root: Path = REPO_ROOT, out_dir: Path = R176_DIR) -> dict[str, Any]:
    """Extract authoritative values from frozen R32/R175 JSON/CSV/NPZ and emit LaTeX tables."""
    tab_dir = out_dir / "tables"
    tab_dir.mkdir(parents=True, exist_ok=True)

    r32_summary = json.loads((R32_DIR / "report/generated/summary.json").read_text())
    map_res = json.loads((R175_DIR / "MAP_RESULTS.json").read_text())
    joint_ref = json.loads((R175_DIR / "JOINT_REFINEMENT.json").read_text())
    op_diag = json.loads((R175_DIR / "OPERATOR_DIAGNOSIS.json").read_text())
    paired = json.loads((R175_DIR / "PAIRED_RESPONSE.json").read_text())
    wmap_eq = json.loads((R175_DIR / "WMAP_MASK_FIELD_EQUIVALENCE.json").read_text())
    decision = json.loads((R175_DIR / "DECISION_AND_BLOCKERS.json").read_text())
    check_res = json.loads((R175_DIR / "theory/CHECK_RESULTS.json").read_text())

    with (R175_DIR / "PAIR_RESULTS.csv").open(newline="") as fh:
        pair_rows = list(csv.DictReader(fh))

    # Verify saved NPZ carrier archives are intact (without reading raw FITS).
    npz_inventory: dict[str, dict[str, list[int]]] = {}
    for npz_name in ("CARRIERS.npz", "COMPLEMENT_CARRIERS.npz"):
        with np.load(R175_DIR / npz_name, allow_pickle=False) as z:
            npz_inventory[npz_name] = {k: list(z[k].shape) for k in z.files}

    witnesses = verify_numerical_witnesses()
    claim_lineage = _build_claim_lineage_data()

    # 1. Claim lineage table
    lines = [
        r"\begin{table}[htb]",
        r"\caption{Source-linked claim lineage separating established prior art, retained original R32 results, new R175 methodological extensions, and unresolved or blocked boundaries. External priority for the STF-specific synthesis remains unresolved, decisive standalone cosmological significance is not established, and physical noise/foreground/calibration attribution is recorded as \texttt{BLOCKED\_INPUT}.}\label{tab:claim_lineage}",
        r"\scriptsize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{>{\raggedright\arraybackslash}p{2.1cm}>{\raggedright\arraybackslash}p{6.5cm}>{\raggedright\arraybackslash}p{2.2cm}>{\raggedright\arraybackslash}p{4.3cm}}",
        r"Lane & Statement / object & Status & Authoritative source \\",
        r"\colrule",
    ]
    for row in claim_lineage:
        status_tex = _tex_wrap(row["status"])
        src_tex = _tex_wrap(row["source"])
        lines.append(
            f"{row['category']} & {row['item']} & {status_tex} & {src_tex} \\\\"
        )
    lines.extend([r"\end{tabular}", r"\end{ruledtabular}", r"\end{table}"])
    (tab_dir / "claim_lineage_table.tex").write_text("\n".join(lines) + "\n")

    # 2. Retained R32 optical response table
    opt_rows = r32_summary["selected_rows"]
    lines = [
        r"\begin{table}[htb]",
        r"\caption{Retained R32 synthetic local-response amplitudes regenerated programmatically from \texttt{R32-01-QO-METHODS/report/generated/summary.json}. Amplitude $a$ is dimensionless; all norms are ordered-index Frobenius norms in magnitude units, with $\varepsilon=1.6a$ and analytic remainder bound $E_3(1.6a)$.}\label{tab:r32_optical}",
        r"\footnotesize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{ccccc}",
        r"$a$ & Exact coupled & Quadratic $\|\kappa L_S d\|_F$ & Remainder $\|R_3\|_F$ & Bound $E_3(1.6a)$ \\",
        r"\colrule",
    ]
    for r in opt_rows:
        lines.append(
            " & ".join(
                [
                    _fmt_sci(r["amplitude"]),
                    _fmt_sci(r["coupled_exact_norm"]),
                    _fmt_sci(r["coupled_quadratic_norm"]),
                    _fmt_sci(r["coupled_remainder_norm"]),
                    _fmt_sci(r["remainder_bound"]),
                ]
            )
            + r" \\"
        )
    lines.extend([r"\end{tabular}", r"\end{ruledtabular}", r"\end{table}"])
    (tab_dir / "r32_optical_table.tex").write_text("\n".join(lines) + "\n")

    # 3. Verification, regression witnesses, WMAP equivalence, and BipoSH L=1,3,5 baseline table
    biposh_rows = op_diag["conventional_product_channels"]
    lines = [
        r"\begin{table}[htb]",
        r"\caption{Numerical verification receipts, repaired regression witnesses, WMAP mask-field equivalence, and conventional odd-$L$ pointwise harmonic-product ($L=1,3,5$) reconstruction across all five observed primary quadrupoles (\texttt{n64\_L5\_intersection}). Ranks are evaluated at relative singular-value tolerance $10^{-10}$.}\label{tab:verification_biposh}",
        r"\footnotesize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{lccccc}",
        r"\multicolumn{6}{l}{\textit{Panel A: Conventional pointwise odd-$L$ channels for fixed observed quadrupole $Q_a$}} \\",
        r"Product $Q_a$ & $\operatorname{rank}(L_1)$ & $\operatorname{rank}(L_3)$ & $\operatorname{rank}(L_1\oplus L_3)$ & $\operatorname{rank}(L_5)$ / $\kappa_2(L_5)$ & $L_5$ roundtrip \\",
        r"\colrule",
    ]
    for ch in biposh_rows:
        r1, r3, r5 = ch["ranks_L1_L3_L5"]
        lines.append(
            f"{ch['product']} & {r1} & {r3} & {ch['rank_L1plusL3']} & "
            f"{r5} / {_fmt_f(ch['L5_condition'], 6)} & {_fmt_sci(ch['L5_reconstruction_relative_error'], 2)} \\\\"
        )
    lines.extend(
        [
            r"\colrule",
            r"\multicolumn{6}{l}{\textit{Panel B: Symbolic/numeric checks, repaired API witnesses, and WMAP mask equivalence}} \\",
            r"Check / witness & \multicolumn{3}{l}{Specification} & Target & Observed \\",
            r"\colrule",
            (
                r"Symbolic $C_PL_Q$ & \multicolumn{3}{l}{General noncommuting symbolic STF2 $P,Q$} & "
                r"$(0,0,0)$ & "
                + "("
                + ",".join(check_res["cross_operator_symbolic_remainder"])
                + r") \\"
            ),
            (
                r"Sharp $\kappa_2(M_Q)$ & \multicolumn{3}{l}{$\lambda(Q)\propto(1,-1/5,-4/5)$; 1000 rand} & "
                r"$5/3$ & "
                f"{_fmt_f(witnesses['sharp_kappa_witness']['computed'], 6)} (max {_fmt_f(check_res['max_random_M_condition_number'], 6)}) \\\\"
            ),
            (
                r"Per-row reject & \multicolumn{3}{l}{$v=[(0,0,0),(1,0,0)]$, $o=[10^6,0]$} & "
                r"\texttt{ValueError} & "
                + ("Rejected" if witnesses["witness_per_row_reject"]["rejected"] else "FAILED")
                + r" \\"
            ),
            (
                r"Centered $S_{\rm vis}$ & \multicolumn{3}{l}{$v=[(10^8,0,0),(10^8+1,0,0)]$, $o=3\times 10^8$} & "
                r"$15/64$ & "
                f"{_fmt_f(witnesses['witness_centered_visible']['computed'], 6)} ({_fmt_sci(witnesses['witness_centered_visible']['abs_error'], 1)}) \\\\"
            ),
            (
                r"Centered $S_{\rm hid}^{\min}$ & \multicolumn{3}{l}{$v=0$, $r=[10^8,10^8+1]$, equal $w$} & "
                r"$1/4$ & "
                f"{_fmt_f(witnesses['witness_centered_radius_lower']['computed'], 6)} ({_fmt_sci(witnesses['witness_centered_radius_lower']['abs_error'], 1)}) \\\\"
            ),
            (
                r"WMAP KQ75 mask & \multicolumn{3}{l}{\texttt{N\_OBS} vs \texttt{TEMPERATURE} ($3{,}145{,}728$ pix)} & "
                r"0 diff & "
                f"{wmap_eq['differing_pixels']} diff; byte-identical \\\\"
            ),
            r"\end{tabular}",
            r"\end{ruledtabular}",
            r"\end{table}",
        ]
    )
    (tab_dir / "verification_and_biposh_table.tex").write_text("\n".join(lines) + "\n")

    # 4. Primary five-product decomposition, mission weighting, anchor variation, and summary-only bounds
    p0_map = map_res["n64_L5_intersection"]
    p0_jr = joint_ref["variants"]["n64_L5_intersection"]
    p0_bnd = joint_ref["summary_only_scatter_bounds"]["n64_L5_intersection"]
    h_low, h_high = p0_bnd["hidden_scatter_bounds"]
    t_low, t_high = p0_bnd["total_scatter_bounds"]
    f_low = h_low / (h_low + p0_bnd["visible_scatter"])
    f_high = h_high / (h_high + p0_bnd["visible_scatter"])
    anova = p0_jr["five_product_ANOVA"]
    beam_f = map_res["lowell_beam_rescale_sensitivity"]["all_references"]["SMICA"]["hidden_fraction"]
    beam_s = map_res["lowell_beam_rescale_sensitivity"]["all_references"]["SMICA"]
    norm_s = p0_map["normalized_shape_scatter"]

    lines = [
        r"\begin{table}[htb]",
        r"\caption{Primary five-product cross-analysis on \texttt{n64\_L5\_intersection} ($N_{\rm side}=64$, $L_{\max}=5$, $27{,}117/49{,}152$ pixels, $f_{\rm sky}=0.551697$, units $\mu\mathrm{K}^2$ except dimensionless shape and fractions). Common-$Q$ anchor rows vary the single shared reference quadrupole $Q_a$ while keeping the five octupoles fixed; every shift obeys $|f_{\rm hid}(Q_a)-f_{\rm hid}(Q_{\rm SMICA})|\le d(Q_a,Q_{\rm SMICA})$. Summary-only bounds are exact deterministic identified sets, not confidence intervals.}\label{tab:primary_five_product}",
        r"\scriptsize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{lccccc}",
        r"Configuration / anchor & $S_{\rm tot}$ ($\mu\mathrm{K}^2$) & $S_{\rm vis}$ ($\mu\mathrm{K}^2$) & $S_{\rm hid}$ ($\mu\mathrm{K}^2$) & $f_{\rm hid}$ & Note / $d(Q_a,Q_{\rm SMICA})$ \\",
        r"\colrule",
        f"Equal-5, SMICA $Q$ (primary) & {_fmt_f(p0_jr['equal_product5']['total'])} & {_fmt_f(p0_jr['equal_product5']['visible'])} & {_fmt_f(p0_jr['equal_product5']['hidden'])} & {_fmt_f(p0_jr['equal_product5']['hidden_fraction'])} & Reference ($d=0$) \\\\",
        f"Summary-only deterministic set & [{_fmt_f(t_low, 4)}, {_fmt_f(t_high, 4)}] & {_fmt_f(p0_bnd['visible_scatter'])} & [{_fmt_f(h_low, 4)}, {_fmt_f(h_high, 4)}] & [{_fmt_f(f_low)}, {_fmt_f(f_high)}] & Max/act $= {_fmt_f(p0_bnd['upper_to_actual_total_ratio'], 2)}\\times$ \\\\",
        f"Within-Planck ANOVA & {_fmt_f(anova['total']['within_Planck_contribution'])} & {_fmt_f(anova['visible']['within_Planck_contribution'])} & {_fmt_f(anova['hidden']['within_Planck_contribution'])} & --- & {_fmt_f(100.0*(1.0-anova['total']['between_missions_share']), 2)}\\% of $S_{{\\rm tot}}$ \\\\",
        f"Between-mission ANOVA & {_fmt_f(anova['total']['between_missions_contribution'])} & {_fmt_f(anova['visible']['between_missions_contribution'])} & {_fmt_f(anova['hidden']['between_missions_contribution'])} & --- & {_fmt_f(100.0*anova['total']['between_missions_share'], 2)}\\% of $S_{{\\rm tot}}$ \\\\",
        f"Planck4-only (equal 4) & {_fmt_f(p0_jr['Planck4_only']['total'])} & {_fmt_f(p0_jr['Planck4_only']['visible'])} & {_fmt_f(p0_jr['Planck4_only']['hidden'])} & {_fmt_f(p0_jr['Planck4_only']['hidden_fraction'])} & Excludes WMAP9 \\\\",
        f"Equal-mission weights & {_fmt_f(p0_jr['equal_mission_weights']['total'])} & {_fmt_f(p0_jr['equal_mission_weights']['visible'])} & {_fmt_f(p0_jr['equal_mission_weights']['hidden'])} & {_fmt_f(p0_jr['equal_mission_weights']['hidden_fraction'])} & $(1/8,\\dots,1/8,1/2)$ \\\\",
        f"Unit-octupole shape & {_fmt_f(norm_s['total'])} & {_fmt_f(norm_s['visible'])} & {_fmt_f(norm_s['hidden'])} & {_fmt_f(norm_s['hidden_fraction'])} & $\\|O_a\\|_F=1$ \\\\",
        f"Low-$\\ell$ beam rescale & {_fmt_f(beam_s['total'])} & {_fmt_f(beam_s['visible'])} & {_fmt_f(beam_s['hidden'])} & {_fmt_f(beam_f)} & Analytic $b_\\ell$ \\\\",
        r"\colrule",
    ]
    for anchor in ("Commander", "NILC", "SEVEM", "WMAP9"):
        ar = p0_map["all_references"][anchor]
        lines.append(
            f"Equal-5, {anchor} $Q$ & {_fmt_f(ar['total'])} & {_fmt_f(ar['visible'])} & {_fmt_f(ar['hidden'])} & {_fmt_f(ar['hidden_fraction'])} & $d={_fmt_f(ar['reference_distance_from_SMICA'])}$ \\\\"
        )
    lines.extend([r"\end{tabular}", r"\end{ruledtabular}", r"\end{table}"])
    (tab_dir / "primary_five_product_table.tex").write_text("\n".join(lines) + "\n")

    # 5. All ten product pairs on n64_L5_intersection
    pair_bounds = joint_ref["primary_pair_identified_distance_bounds"]
    lines = [
        r"\begin{table}[htb]",
        r"\caption{All ten pairwise octupole contrasts on primary \texttt{n64\_L5\_intersection} under the common SMICA quadrupole reference, alongside exact deterministic summary-only squared-distance intervals $[d_{\min}^2, d_{\max}^2]$ from the pair corollary, conventional power-tensor principal-axis angles, and full-octupole cosines.}\label{tab:ten_pairs}",
        r"\footnotesize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{lccccccc}",
        r"Pair & $\|O_a-O_b\|_F^2$ & Vis. & Hid. & $f_{\rm hid}$ & $[d_{\min}^2,d_{\max}^2]$ & PT ($^\circ$) & $\cos(O_a,O_b)$ \\",
        r"\colrule",
    ]
    for row in pair_rows:
        key = f"{row['a']}-{row['b']}"
        pb = pair_bounds[key]
        dmin, dmax = pb["distance_squared_bounds"]
        lines.append(
            f"{row['a']}--{row['b']} & {_fmt_f(float(row['total_microK2']), 4)} & "
            f"{_fmt_f(float(row['visible_microK2']), 4)} & {_fmt_f(float(row['hidden_microK2']), 4)} & "
            f"{_fmt_f(float(row['hidden_fraction']), 6)} & "
            f"[{_fmt_f(dmin, 2)}, {_fmt_f(dmax, 2)}] & "
            f"{_fmt_f(float(row['power_tensor_axis_angle_deg']), 3)} & "
            f"{_fmt_f(float(row['octupole_cosine']), 6)} \\\\"
        )
    lines.extend([r"\end{tabular}", r"\end{ruledtabular}", r"\end{table}"])
    (tab_dir / "ten_pairs_table.tex").write_text("\n".join(lines) + "\n")

    # 6. Operator cutoff sensitivity, 3x3 crossed Q/O matrix, and matched-footprint N128 controls
    cg = op_diag["masked_cross_grid"]
    cg_mat = cg["hidden_fraction"]
    cg_dist = cg["Q_reference_distance"]
    mf = op_diag["matched_footprint_results"]
    an = op_diag["additional_native_results"]

    n64_l12 = map_res["n64_L12_intersection"]["all_references"]["SMICA"]["hidden_fraction"]
    mf_l12 = mf["n128_L12_fixed_n64_footprint"]["all_references"]["SMICA"]["hidden_fraction"]
    nat128_l12 = an["n128_L12_intersection"]["all_references"]["SMICA"]["hidden_fraction"]
    delta_grid_l12 = mf_l12 - n64_l12
    delta_support_l12 = nat128_l12 - mf_l12

    lines = [
        r"\begin{table}[htb]",
        r"\caption{Operator-cutoff failure, crossed $Q$-reference $\times$ $O$-ensemble sensitivity, and matched-footprint resolution versus support attribution (all using common SMICA $Q$ anchor). At $L_{\max}=12$, refining $N_{\rm side}=64\to 128$ at the fixed $N_{\rm side}=64$ sky footprint shifts $f_{\rm hid}$ by $-0.000860$, whereas enlarging the strict-mask support from $f_{\rm sky}=0.551697$ to $0.626129$ at fixed $N_{\rm side}=128$ shifts $f_{\rm hid}$ by $+0.312947$. Full-sky fits are retained solely as a source-defined complement.}\label{tab:operator_footprint}",
        r"\scriptsize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{lcccccc}",
        r"\multicolumn{7}{l}{\textit{Panel A: Crossed masked \texttt{N64} $Q$-reference ($L_Q$) $\times$ $O$-ensemble ($L_O$) hidden fractions and SMICA projector distances}} \\",
        r"SMICA $Q$ & $O(L_5)$ & $O(L_8)$ & $O(L_{12})$ & $d(Q,Q_{L_5})$ & $d(Q,Q_{L_8})$ & $d(Q,Q_{L_{12}})$ \\",
        r"\colrule",
    ]
    for i, lq in enumerate((5, 8, 12)):
        lines.append(
            f"$L_Q={lq}$ & {_fmt_f(cg_mat[i][0])} & {_fmt_f(cg_mat[i][1])} & {_fmt_f(cg_mat[i][2])} & "
            f"{_fmt_f(cg_dist[i][0])} & {_fmt_f(cg_dist[i][1])} & {_fmt_f(cg_dist[i][2])} \\\\"
        )
    lines.extend(
        [
            r"\colrule",
            r"\multicolumn{7}{l}{\textit{Panel B: Pixel grid versus mask support across cutoffs $L_{\max}\in\{5,8,12\}$ and complements}} \\",
            r"Path / support & $f_{\rm sky}$ (pix) & $L=5$ & $L=8$ & $L=12$ & $L_{12}\,S_{\rm tot}$ & Role \\",
            r"\colrule",
            (
                f"Native N64 inters. & {_fmt_f(map_res['n64_L5_intersection']['fit']['fsky'], 4)} (27{{,}}117) & "
                f"{_fmt_f(map_res['n64_L5_intersection']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(map_res['n64_L8_intersection']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(n64_l12)} & {_fmt_f(map_res['n64_L12_intersection']['all_references']['SMICA']['total'], 3)} & Primary ($L=5$) \\\\"
            ),
            (
                f"N128 fixed N64 & {_fmt_f(mf['n128_L5_fixed_n64_footprint']['fit']['fsky'], 4)} (108{{,}}468) & "
                f"{_fmt_f(mf['n128_L5_fixed_n64_footprint']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(mf['n128_L8_fixed_n64_footprint']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(mf_l12)} & {_fmt_f(mf['n128_L12_fixed_n64_footprint']['all_references']['SMICA']['total'], 3)} & $\\Delta_{{\\rm grid}}={delta_grid_l12:+.6f}$ \\\\"
            ),
            (
                f"Native N128 inters. & {_fmt_f(map_res['n128_L5_intersection']['fit']['fsky'], 4)} (123{{,}}102) & "
                f"{_fmt_f(map_res['n128_L5_intersection']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(map_res['n128_L8_intersection']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(nat128_l12)} & {_fmt_f(an['n128_L12_intersection']['all_references']['SMICA']['total'], 3)} & $\\Delta_{{\\rm supp}}={delta_support_l12:+.6f}$ \\\\"
            ),
            (
                f"N64 Planck-common & {_fmt_f(map_res['n64_L5_planck']['fit']['fsky'], 4)} (32{{,}}784) & "
                f"{_fmt_f(map_res['n64_L5_planck']['all_references']['SMICA']['hidden_fraction'])} & --- & --- & --- & Mask check \\\\"
            ),
            (
                f"Full-sky N64 & 1.0000 (49{{,}}152) & "
                f"{_fmt_f(map_res['n64_L5_full']['all_references']['SMICA']['hidden_fraction'])} & --- & --- & --- & Complement \\\\"
            ),
            (
                f"Full-sky N128 & 1.0000 (196{{,}}608) & "
                f"{_fmt_f(an['n128_L5_full']['all_references']['SMICA']['hidden_fraction'])} & "
                f"{_fmt_f(an['n128_L8_full']['all_references']['SMICA']['hidden_fraction'])} & --- & --- & Complement \\\\"
            ),
            r"\end{tabular}",
            r"\end{ruledtabular}",
            r"\end{table}",
        ]
    )
    (tab_dir / "operator_and_footprint_table.tex").write_text("\n".join(lines) + "\n")

    # 7. Separate historical FFP300 paired response & Haar SO(3) orientation benchmark
    rb = map_res["n64_L5_intersection"]["rotation_benchmark"]
    lines = [
        r"\begin{table}[htb]",
        r"\caption{Separate historical 300-pair Planck PR3 SMICA FFP10 response diagnostic (full-sky $L\le 5$ bandlimit followed by $N_{\rm side}=16$ masked fit; non-transportable to the direct coarse-pixel estimator above) and fixed-scatter 2{,}048-draw Haar $SO(3)$ orientation benchmark on primary \texttt{n64\_L5\_intersection}. Neither panel supplies a cosmological $p$-value or a cross-mission Planck--WMAP likelihood.}\label{tab:ffp_haar}",
        r"\scriptsize",
        r"\begin{ruledtabular}",
        r"\begin{tabular}{lccccc}",
        r"Diagnostic quantity & Mean & $q_{2.5\%}$ & Median & $q_{97.5\%}$ & Range / reference \\",
        r"\colrule",
        r"\multicolumn{6}{l}{\textit{Panel A: Historical 300 same-ID clean vs noisy Planck PR3 SMICA FFP10 pairs}} \\",
        f"$\\|\\delta O\\|_F$ ($\\mu\\mathrm{{K}}$) & {_fmt_f(paired['delta_O_norm_microK']['mean'])} & {_fmt_f(paired['delta_O_norm_microK']['quantiles'][0])} & {_fmt_f(paired['delta_O_norm_microK']['quantiles'][1])} & {_fmt_f(paired['delta_O_norm_microK']['quantiles'][2])} & [{_fmt_f(paired['delta_O_norm_microK']['min'], 4)}, {_fmt_f(paired['delta_O_norm_microK']['max'], 4)}] \\\\",
        f"$f_{{\\rm hid}}$ (fixed obs.\\ $Q$) & {_fmt_f(paired['fixed_observed_Q_hidden_fraction']['mean'])} & {_fmt_f(paired['fixed_observed_Q_hidden_fraction']['quantiles'][0])} & {_fmt_f(paired['fixed_observed_Q_hidden_fraction']['quantiles'][1])} & {_fmt_f(paired['fixed_observed_Q_hidden_fraction']['quantiles'][2])} & [{_fmt_f(paired['fixed_observed_Q_hidden_fraction']['min'], 4)}, {_fmt_f(paired['fixed_observed_Q_hidden_fraction']['max'], 4)}] \\\\",
        f"$f_{{\\rm hid}}$ (clean $Q$) & {_fmt_f(paired['clean_realization_Q_hidden_fraction']['mean'])} & {_fmt_f(paired['clean_realization_Q_hidden_fraction']['quantiles'][0])} & {_fmt_f(paired['clean_realization_Q_hidden_fraction']['quantiles'][1])} & {_fmt_f(paired['clean_realization_Q_hidden_fraction']['quantiles'][2])} & [{_fmt_f(paired['clean_realization_Q_hidden_fraction']['min'], 4)}, {_fmt_f(paired['clean_realization_Q_hidden_fraction']['max'], 4)}] \\\\",
        f"$f_{{\\rm hid}}$ (noisy $Q$) & {_fmt_f(paired['noisy_realization_Q_hidden_fraction']['mean'])} & {_fmt_f(paired['noisy_realization_Q_hidden_fraction']['quantiles'][0])} & {_fmt_f(paired['noisy_realization_Q_hidden_fraction']['quantiles'][1])} & {_fmt_f(paired['noisy_realization_Q_hidden_fraction']['quantiles'][2])} & [{_fmt_f(paired['noisy_realization_Q_hidden_fraction']['min'], 4)}, {_fmt_f(paired['noisy_realization_Q_hidden_fraction']['max'], 4)}] \\\\",
        f"$\\Delta f_{{\\rm hid}}$ (noisy $-$ clean) & {paired['endogenous_Q_fraction_change']['mean']:+.6f} & {paired['endogenous_Q_fraction_change']['quantiles'][0]:+.7f} & {paired['endogenous_Q_fraction_change']['quantiles'][1]:+.6f} & {paired['endogenous_Q_fraction_change']['quantiles'][2]:+.7f} & [{paired['endogenous_Q_fraction_change']['min']:+.4f}, {paired['endogenous_Q_fraction_change']['max']:+.4f}] \\\\",
        f"$d(Q_{{\\rm noisy}},Q_{{\\rm clean}})$ & {_fmt_f(paired['reference_projector_distance']['mean'])} & {_fmt_f(paired['reference_projector_distance']['quantiles'][0])} & {_fmt_f(paired['reference_projector_distance']['quantiles'][1])} & {_fmt_f(paired['reference_projector_distance']['quantiles'][2])} & [{_fmt_f(paired['reference_projector_distance']['min'], 4)}, {_fmt_f(paired['reference_projector_distance']['max'], 4)}] \\\\",
        r"\colrule",
        r"\multicolumn{6}{l}{\textit{Panel B: Fixed-scatter $SO(3)$ Haar rotation benchmark on primary \texttt{n64\_L5\_intersection} ($N=2{,}048$, seed 17503)}} \\",
        f"$f_{{\\rm hid}}(RQR^{{\\mathsf T}})$ & {_fmt_f(rb['mean'])} $\\pm$ {_fmt_f(rb['standard_error_of_mean'])} & --- & --- & --- & Schur $4/7={_fmt_f(rb['exact_Haar_mean'])}$; $\\mathrm{{frac}}(\\ge f_{{\\rm obs}})={_fmt_f(rb['fraction_at_least_observed'])}$ \\\\",
        r"\end{tabular}",
        r"\end{ruledtabular}",
        r"\end{table}",
    ]
    (tab_dir / "ffp_and_haar_table.tex").write_text("\n".join(lines) + "\n")

    extracted = {
        "sources": {
            "r32_summary": str((R32_DIR / "report/generated/summary.json").relative_to(repo_root)),
            "r175_map_results": str((R175_DIR / "MAP_RESULTS.json").relative_to(repo_root)),
            "r175_joint_refinement": str((R175_DIR / "JOINT_REFINEMENT.json").relative_to(repo_root)),
            "r175_operator_diagnosis": str((R175_DIR / "OPERATOR_DIAGNOSIS.json").relative_to(repo_root)),
            "r175_paired_response": str((R175_DIR / "PAIRED_RESPONSE.json").relative_to(repo_root)),
            "r175_wmap_equivalence": str((R175_DIR / "WMAP_MASK_FIELD_EQUIVALENCE.json").relative_to(repo_root)),
            "r175_decision_blockers": str((R175_DIR / "DECISION_AND_BLOCKERS.json").relative_to(repo_root)),
            "r175_check_results": str((R175_DIR / "theory/CHECK_RESULTS.json").relative_to(repo_root)),
            "r175_pair_csv": str((R175_DIR / "PAIR_RESULTS.csv").relative_to(repo_root)),
        },
        "npz_inventory": npz_inventory,
        "decision": decision,
        "r32_optical_selected_rows": opt_rows,
        "witnesses": witnesses,
        "wmap_mask_equivalence": wmap_eq,
        "biposh_channels": biposh_rows,
        "primary_n64_L5": {
            "fit": p0_map["fit"],
            "equal_product5": {
                k: p0_jr["equal_product5"][k]
                for k in ("total", "visible", "hidden", "hidden_fraction")
            },
            "Planck4_only": {
                k: p0_jr["Planck4_only"][k]
                for k in ("total", "visible", "hidden", "hidden_fraction")
            },
            "equal_mission_weights": {
                k: p0_jr["equal_mission_weights"][k]
                for k in ("total", "visible", "hidden", "hidden_fraction")
            },
            "anova": anova,
            "summary_only_bounds": {
                "visible_scatter": p0_bnd["visible_scatter"],
                "hidden_scatter_bounds": p0_bnd["hidden_scatter_bounds"],
                "total_scatter_bounds": p0_bnd["total_scatter_bounds"],
                "hidden_fraction_bounds": [f_low, f_high],
                "upper_to_actual_total_ratio": p0_bnd["upper_to_actual_total_ratio"],
            },
            "all_references": {
                k: {
                    "total": v["total"],
                    "visible": v["visible"],
                    "hidden": v["hidden"],
                    "hidden_fraction": v["hidden_fraction"],
                    "reference_distance_from_SMICA": v["reference_distance_from_SMICA"],
                }
                for k, v in p0_map["all_references"].items()
            },
            "normalized_shape_hidden_fraction": norm_s["hidden_fraction"],
            "beam_rescale_hidden_fraction": beam_f,
            "rotation_benchmark": {
                k: v for k, v in rb.items() if not isinstance(v, list)
            },
            "products": p0_map["products"],
        },
        "ten_pairs": pair_rows,
        "operator_controls": {
            "masked_cross_grid": cg,
            "native_n64_L5_L8_L12": [
                map_res[f"n64_L{k}_intersection"]["all_references"]["SMICA"]["hidden_fraction"]
                for k in (5, 8, 12)
            ],
            "matched_n128_fixed_n64_L5_L8_L12": [
                mf[f"n128_L{k}_fixed_n64_footprint"]["all_references"]["SMICA"]["hidden_fraction"]
                for k in (5, 8, 12)
            ],
            "native_n128_L5_L8_L12": [
                map_res["n128_L5_intersection"]["all_references"]["SMICA"]["hidden_fraction"],
                map_res["n128_L8_intersection"]["all_references"]["SMICA"]["hidden_fraction"],
                nat128_l12,
            ],
            "l12_grid_change_fixed_support": delta_grid_l12,
            "l12_support_change_fixed_n128": delta_support_l12,
            "n64_L5_planck_hidden_fraction": map_res["n64_L5_planck"]["all_references"]["SMICA"]["hidden_fraction"],
            "n64_L5_full_hidden_fraction": map_res["n64_L5_full"]["all_references"]["SMICA"]["hidden_fraction"],
            "n128_L5_full_hidden_fraction": an["n128_L5_full"]["all_references"]["SMICA"]["hidden_fraction"],
            "n128_L8_full_hidden_fraction": an["n128_L8_full"]["all_references"]["SMICA"]["hidden_fraction"],
            "fullsky_n64_to_n128": op_diag["fullsky_n64_to_n128"],
        },
        "paired_ffp300": {
            k: paired[k]
            for k in (
                "pair_count",
                "historical_operator_sha256",
                "operator_scope",
                "delta_O_norm_microK",
                "fixed_observed_Q_hidden_fraction",
                "clean_realization_Q_hidden_fraction",
                "noisy_realization_Q_hidden_fraction",
                "endogenous_Q_fraction_change",
                "reference_projector_distance",
                "chi_noisy_minus_clean",
                "inference",
            )
        },
    }

    (out_dir / "EXTRACTED_TABLES.json").write_text(json.dumps(extracted, indent=2) + "\n")
    (out_dir / "CLAIM_LINEAGE.json").write_text(json.dumps(claim_lineage, indent=2) + "\n")
    return extracted


def compile_manuscript(out_dir: Path = R176_DIR) -> dict[str, Any]:
    """Compile main.tex -> main.pdf via latexmk, audit log, and clean transient files."""
    tex_path = out_dir / "main.tex"
    if not tex_path.exists():
        raise FileNotFoundError(f"Missing manuscript TeX source: {tex_path}")

    cmd = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
    res = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True)
    log_path = out_dir / "main.log"
    compile_log_dst = out_dir / "COMPILE_LOG.txt"
    if log_path.exists():
        log_text = log_path.read_text(errors="replace")
        compile_log_dst.write_text(log_text)
    else:
        log_text = res.stdout + "\n" + res.stderr
        compile_log_dst.write_text(log_text)

    if res.returncode != 0:
        raise RuntimeError(
            f"latexmk failed (exit {res.returncode}); inspect {compile_log_dst}\n"
            + res.stderr[-1500:]
        )

    pdf_path = out_dir / "main.pdf"
    if not pdf_path.exists() or pdf_path.read_bytes()[:5] != b"%PDF-":
        raise RuntimeError("Compiled main.pdf missing or invalid PDF header")

    undef_refs = re.findall(r"LaTeX Warning: Reference `([^']+)' on page .* undefined", log_text)
    undef_cites = re.findall(r"LaTeX Warning: Citation `([^']+)' on page .* undefined", log_text)
    mult_labels = re.findall(r"LaTeX Warning: Label `([^']+)' multiply defined", log_text)
    latex_errors = [line for line in log_text.splitlines() if line.startswith("! ")]
    overfull_matches = re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", log_text)
    overfull_pts = [float(x) for x in overfull_matches]
    max_overfull = max(overfull_pts) if overfull_pts else 0.0

    pages = None
    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        pi = subprocess.run([pdfinfo, str(pdf_path)], capture_output=True, text=True, check=True)
        m = re.search(r"^Pages:\s+(\d+)", pi.stdout, re.MULTILINE)
        if m:
            pages = int(m.group(1))

    for fname in TRANSIENT_TEX_FILES:
        fp = out_dir / fname
        if fp.exists():
            fp.unlink()

    audit = {
        "command": " ".join(cmd),
        "returncode": res.returncode,
        "pdf_path": str(pdf_path.relative_to(REPO_ROOT)),
        "pdf_bytes": pdf_path.stat().st_size,
        "pdf_sha256": sha256_file(pdf_path),
        "pages": pages,
        "latex_error_count": len(latex_errors),
        "undefined_references": undef_refs,
        "undefined_citations": undef_cites,
        "multiply_defined_labels": mult_labels,
        "overfull_hbox_count": len(overfull_pts),
        "max_overfull_hbox_pt": max_overfull,
        "clean_pass": (
            res.returncode == 0
            and len(latex_errors) == 0
            and len(undef_refs) == 0
            and len(undef_cites) == 0
            and len(mult_labels) == 0
            and max_overfull < 5.0
        ),
    }
    (out_dir / "BUILD_AUDIT.json").write_text(json.dumps(audit, indent=2) + "\n")
    if not audit["clean_pass"]:
        raise RuntimeError(f"LaTeX build audit failed: {json.dumps(audit, indent=2)}")
    return audit


def write_manifest(repo_root: Path = REPO_ROOT, out_dir: Path = R176_DIR) -> dict[str, Any]:
    """Generate SHA-256 MANIFEST.json across all R176-scoped files."""
    files_map: dict[str, dict[str, Any]] = {}
    for prefix in R176_SCOPE_PREFIXES:
        base = repo_root / prefix
        if not base.exists():
            continue
        for fp in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = str(fp.relative_to(repo_root))
            if rel.endswith("/MANIFEST.json") or "__pycache__" in fp.parts or fp.suffix == ".pyc":
                continue
            files_map[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    manifest = {
        "package": "R176_R32_R175_METHODS_SYNTHESIS_20261205",
        "owner_date": "2026-12-05",
        "baseline_commit": EXPECTED_R175_COMMIT,
        "baseline_tree": EXPECTED_R175_TREE,
        "branch": EXPECTED_BRANCH,
        "r32_original_main_tex_sha256": EXPECTED_R32_MAIN_SHA256,
        "scope": list(R176_SCOPE_PREFIXES),
        "self_hash_excluded": True,
        "files": files_map,
        "scientific_decision": (
            "Combined R32-R175 methods manuscript; external STF priority unresolved; "
            "decisive standalone cosmology significance not_established; "
            "physical attribution BLOCKED_INPUT"
        ),
    }
    (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--stage",
        choices=("prepare", "compile", "manifest", "all"),
        default="prepare",
        help="Execution stage to run.",
    )
    args = ap.parse_args()
    R176_DIR.mkdir(parents=True, exist_ok=True)

    if args.stage in ("prepare", "all"):
        baseline = verify_baseline_and_preservation(REPO_ROOT)
        (R176_DIR / "BASELINE.json").write_text(json.dumps(baseline, indent=2) + "\n")
        (R176_DIR / "PRESERVATION_CHECK.json").write_text(json.dumps(baseline, indent=2) + "\n")
        figs = render_and_stage_figures(REPO_ROOT, R176_DIR)
        (R176_DIR / "FIGURES_PROVENANCE.json").write_text(json.dumps(figs, indent=2) + "\n")
        extract_and_write_tables(REPO_ROOT, R176_DIR)
        print("Prepared baseline, figures, and 7 programmatic LaTeX tables.")

    if args.stage in ("compile", "all"):
        audit = compile_manuscript(R176_DIR)
        print(
            f"Compiled main.pdf: {audit['pages']} pages, "
            f"{audit['pdf_bytes']} bytes, max_overfull={audit['max_overfull_hbox_pt']:.2f}pt."
        )

    if args.stage in ("manifest", "all"):
        preservation = verify_baseline_and_preservation(REPO_ROOT)
        (R176_DIR / "PRESERVATION_CHECK.json").write_text(json.dumps(preservation, indent=2) + "\n")
        m = write_manifest(REPO_ROOT, R176_DIR)
        print(f"Wrote MANIFEST.json covering {len(m['files'])} files.")


if __name__ == "__main__":
    main()
