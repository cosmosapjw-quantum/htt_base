"""Build the Physical Review D (revtex4-2) editorial package (R180) from frozen R179 JSONs.

Strictly read-only with respect to frozen R179 evidence, R156/J1 scores,
baseline dirty tracked files (including the 7 zero-byte R178 worktree files),
and baseline untracked paths. Does not rerun FFP analyses, download files,
invent personal author metadata, or submit to any journal.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np

from scripts.r180.prd_sources import DEFAULT_EDITORIAL_METADATA, PRD_BIB, render_main_tex

REPO_ROOT = Path(__file__).resolve().parents[2]
R179_REL = Path(
    "docs/research_program/observational_publication_20261015/"
    "R179_CMB_TENSOR_CONFIDENCE_AND_COMPRESSION_20261205"
)
R180_REL = Path(
    "docs/research_program/observational_publication_20261015/"
    "R180_CMB_CONFIDENCE_EDITORIAL_PRD_20261205"
)
EXPECTED_R179_HEAD = "517793ce093deb61f2628963b6aa1018bd6b1b5a"
EXPECTED_R179_TREE = "ba911526af775540a8991ff230531dd60e75bf9b"
EXPECTED_BRANCH = "research/r162-frg-observable-closure-20261202"
EXPECTED_CAS_GATE_SHA256 = "fcaaa08083221fa69ff22066d6fb9f769913bd774b15628dbf684544c69f0744"
ALLOWED_NEW_PREFIXES = (
    "scripts/r180/",
    "tests/r180/",
    str(R180_REL) + "/",
)
PLACEHOLDER_STATUS = "UNPOPULATED_PLACEHOLDER_PENDING_OWNER_INPUT"
POPULATED_STATUS = "POPULATED_OWNER_METADATA"
ALLOWLISTED_BIBTEX_WARNINGS = {
    "Warning--jnrlst (dependency: not reversed) set 1",
}
FORBIDDEN_EMAIL_CHARS = set("\\{}#&$^")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(repo_root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout


def _is_in_r180_scope(rel_path: str) -> bool:
    return any(rel_path.startswith(pref) for pref in ALLOWED_NEW_PREFIXES)


def verify_r179_frozen_and_baseline(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Fail-closed check of R179 frozen manifest, R156 inputs, dirty baseline, and protected files."""
    r179_dir = repo_root / R179_REL
    manifest_path = r179_dir / "MANIFEST.json"
    baseline_path = r179_dir / "BASELINE.json"
    if not manifest_path.is_file() or not baseline_path.is_file():
        raise RuntimeError(f"Missing frozen R179 manifest or baseline under {r179_dir}")

    r179_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    r179_baseline = json.loads(baseline_path.read_text(encoding="utf-8"))

    # 1. Verify all 67 entries in R179/MANIFEST.json (bytes + SHA-256)
    manifest_mismatches: list[str] = []
    manifest_entries: list[dict[str, Any]] = r179_manifest["files"]
    for item in manifest_entries:
        rel_str = item["path"]
        expected_sha = item["sha256"]
        expected_bytes = item.get("bytes")
        p = repo_root / rel_str
        if not p.is_file():
            manifest_mismatches.append(f"MISSING:{rel_str}")
            continue
        if expected_bytes is not None and p.stat().st_size != expected_bytes:
            manifest_mismatches.append(f"BYTES_MISMATCH:{rel_str}")
            continue
        actual_sha = sha256_file(p)
        if actual_sha != expected_sha:
            manifest_mismatches.append(f"SHA_MISMATCH:{rel_str}")
    if manifest_mismatches:
        raise RuntimeError(f"Frozen R179 MANIFEST verification failed: {manifest_mismatches[:5]}")

    # 2. Verify all 5 R156/J1 inputs pinned in R179/RESULTS.json
    results_json = json.loads((r179_dir / "RESULTS.json").read_text(encoding="utf-8"))
    r156_mismatches: list[str] = []
    for name, info in results_json["input_manifest"].items():
        p = Path(info["path"])
        if not p.is_file():
            r156_mismatches.append(f"MISSING:{name}")
            continue
        if p.stat().st_size != info["bytes"] or sha256_file(p) != info["sha256"]:
            r156_mismatches.append(f"MISMATCH:{name}")
    if r156_mismatches:
        raise RuntimeError(f"Frozen R156/J1 input verification failed: {r156_mismatches}")

    # 3. Verify all 22 baseline dirty tracked entries (including 7 zero-byte R178 files)
    dirty_expected: list[dict[str, Any]] = r179_baseline["dirty"]
    dirty_mismatches: list[str] = []
    zero_byte_r178_count = 0
    for entry in dirty_expected:
        rel_str = entry["path"]
        p = repo_root / rel_str
        if entry["exists"]:
            if not p.is_file():
                dirty_mismatches.append(f"MISSING_DIRTY:{rel_str}")
                continue
            size = p.stat().st_size
            digest = sha256_file(p)
            if size != entry["bytes"] or digest != entry["sha256"]:
                dirty_mismatches.append(f"CHANGED_DIRTY:{rel_str}")
            if size == 0 and ("r178" in rel_str.lower()):
                zero_byte_r178_count += 1
        else:
            if p.exists():
                dirty_mismatches.append(f"RESURRECTED_DELETED:{rel_str}")
    if dirty_mismatches:
        raise RuntimeError(f"Baseline dirty preservation failed: {dirty_mismatches[:5]}")

    # 4. Verify protected governance files + pinned cas_gate.py SHA-256
    protected_mismatches: list[str] = []
    protected_hashes: dict[str, str] = {}
    for rel_str, expected_sha in r179_baseline["protected"].items():
        p = repo_root / rel_str
        if not p.is_file() or sha256_file(p) != expected_sha:
            protected_mismatches.append(rel_str)
        else:
            protected_hashes[rel_str] = expected_sha
    cas_gate = repo_root / ".agent-harness/scripts/cas_gate.py"
    if not cas_gate.is_file() or sha256_file(cas_gate) != EXPECTED_CAS_GATE_SHA256:
        protected_mismatches.append(".agent-harness/scripts/cas_gate.py")
    else:
        protected_hashes[".agent-harness/scripts/cas_gate.py"] = EXPECTED_CAS_GATE_SHA256
    if protected_mismatches:
        raise RuntimeError(f"Protected file verification failed: {protected_mismatches}")

    # 5. Verify Git status: exact out-of-scope dirty tracked set + all 1,129 baseline untracked intact
    branch = _git(repo_root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    head = _git(repo_root, "rev-parse", "HEAD").strip()
    tree = _git(repo_root, "rev-parse", "HEAD^{tree}").strip()

    status_tracked = _git(repo_root, "status", "--porcelain=v1", "-uno").splitlines()
    observed_dirty = sorted((line[:2], line[3:]) for line in status_tracked if line.strip())
    out_of_scope_dirty = [pair for pair in observed_dirty if not _is_in_r180_scope(pair[1])]
    in_scope_r180_dirty = [pair for pair in observed_dirty if _is_in_r180_scope(pair[1])]
    expected_dirty_pairs = sorted((e["status"], e["path"]) for e in dirty_expected)
    if out_of_scope_dirty != expected_dirty_pairs:
        raise RuntimeError(
            "Out-of-scope tracked dirty set changed: "
            f"observed {len(out_of_scope_dirty)} vs expected {len(expected_dirty_pairs)}"
        )

    status_all = _git(repo_root, "status", "--porcelain=v1", "-uall").splitlines()
    observed_untracked = {line[3:] for line in status_all if line.startswith("?? ")}
    baseline_untracked = set(r179_baseline["untracked"])
    missing_untracked = sorted(baseline_untracked - observed_untracked)
    extra_untracked = sorted(observed_untracked - baseline_untracked)
    disallowed_extra = [p for p in extra_untracked if not _is_in_r180_scope(p)]
    if missing_untracked:
        raise RuntimeError(
            f"Baseline untracked paths missing ({len(missing_untracked)}): {missing_untracked[:5]}"
        )
    if disallowed_extra:
        raise RuntimeError(f"Unexpected untracked paths outside R180 scope: {disallowed_extra[:5]}")

    untracked_list_sha = hashlib.sha256("\n".join(sorted(baseline_untracked)).encode("utf-8")).hexdigest()

    return {
        "status": "PASS",
        "branch": branch,
        "head": head,
        "tree": tree,
        "r179_manifest_entries_verified": len(manifest_entries),
        "r179_manifest_sha256": sha256_file(manifest_path),
        "r156_inputs_verified": len(results_json["input_manifest"]),
        "baseline_dirty_tracked_count": len(dirty_expected),
        "in_scope_r180_dirty_count": len(in_scope_r180_dirty),
        "zero_byte_r178_worktree_files_preserved": zero_byte_r178_count,
        "baseline_untracked_count": len(baseline_untracked),
        "baseline_untracked_list_sha256": untracked_list_sha,
        "r180_new_untracked_count": len(extra_untracked),
        "protected_hashes": protected_hashes,
        "dirty_entries": dirty_expected,
    }


def _escape_plain_tex(text: str) -> str:
    """Escape plain-text metadata strings safely for revtex4-2 author/affiliation blocks."""
    repl = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(repl.get(ch, ch) for ch in text)


def _sanitize_title_tex(title: str) -> str:
    """Validate and sanitize a LaTeX title while preserving balanced inline math."""
    depth = 0
    unescaped_dollars = 0
    i = 0
    while i < len(title):
        ch = title[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                raise ValueError("Unbalanced closing brace '}' in editorial title")
        elif ch == "$":
            unescaped_dollars += 1
        i += 1
    if depth != 0:
        raise ValueError("Unbalanced opening brace '{' in editorial title")
    if unescaped_dollars % 2 != 0:
        raise ValueError("Unbalanced '$' math delimiter in editorial title")
    return re.sub(r"(?<!\\)([%#&])", r"\\\1", title)


def _validate_email(email: Any, idx: int) -> str:
    if not isinstance(email, str):
        raise ValueError(f"Author entry {idx} 'email' must be a string")
    s = email.strip()
    if not s:
        return ""
    if "@" not in s or any(ch.isspace() for ch in s) or any(ch in FORBIDDEN_EMAIL_CHARS for ch in s):
        raise ValueError(f"Author entry {idx} has an invalid email address for REVTeX: {s!r}")
    return s


def _format_sci_latex(val: float, sig_figs: int = 4) -> str:
    """Format a float in LaTeX scientific notation with proper rounding carry."""
    if not math.isfinite(val):
        raise ValueError(f"Cannot format non-finite value: {val}")
    if val == 0.0:
        return "0"
    mant_s, exp_s = f"{val:.{sig_figs - 1}e}".split("e")
    return f"{mant_s}\\times 10^{{{int(exp_s)}}}"


def merge_editorial_metadata(raw_meta: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge partial or full metadata JSON onto DEFAULT_EDITORIAL_METADATA and reconcile status."""
    if not isinstance(raw_meta, dict):
        raise ValueError("editorial metadata JSON root must be an object")
    merged = copy.deepcopy(DEFAULT_EDITORIAL_METADATA)
    for k, v in raw_meta.items():
        if k == "journal_profile" and isinstance(v, dict):
            merged["journal_profile"].update(v)
        else:
            merged[k] = copy.deepcopy(v)

    authors = merged.get("authors", [])
    if not isinstance(authors, list):
        raise ValueError("editorial_metadata.json field 'authors' must be a list")
    if authors and merged.get("metadata_status") == PLACEHOLDER_STATUS:
        merged["metadata_status"] = POPULATED_STATUS
    elif not authors and not merged.get("metadata_status"):
        merged["metadata_status"] = PLACEHOLDER_STATUS
    return merged


def render_author_metadata_tex(meta: dict[str, Any]) -> tuple[str, bool]:
    """Render externalized revtex4-2 title/author/affiliation/date metadata.

    Returns (tex_content, metadata_populated).
    When `authors` is empty, renders explicit non-invented placeholder fields.
    """
    raw_title = meta["title"] if "title" in meta else DEFAULT_EDITORIAL_METADATA["title"]
    if not isinstance(raw_title, str) or not raw_title.strip():
        raise ValueError("editorial_metadata.json field 'title' must be a non-empty string")
    title = _sanitize_title_tex(raw_title.strip())

    raw_date = meta["date"] if "date" in meta else DEFAULT_EDITORIAL_METADATA["date"]
    if not isinstance(raw_date, str) or not raw_date.strip():
        raise ValueError("editorial_metadata.json field 'date' must be a non-empty string")
    date_str = raw_date.strip()

    authors = meta.get("authors", [])
    if not isinstance(authors, list):
        raise ValueError("editorial_metadata.json field 'authors' must be a list")

    lines = [
        "% Auto-generated from editorial_metadata.json by scripts/r180/build_editorial_paper.py",
        f"\\title{{{title}}}",
    ]

    if not authors:
        placeholder_author = str(
            meta.get("placeholder_author", DEFAULT_EDITORIAL_METADATA["placeholder_author"])
        ).strip()
        placeholder_affil = str(
            meta.get("placeholder_affiliation", DEFAULT_EDITORIAL_METADATA["placeholder_affiliation"])
        ).strip()
        lines.append(f"\\author{{{_escape_plain_tex(placeholder_author)}}}")
        lines.append(f"\\affiliation{{{_escape_plain_tex(placeholder_affil)}}}")
        lines.append(f"\\date{{{_escape_plain_tex(date_str)}}}")
        return "\n".join(lines) + "\n", False

    for idx, author in enumerate(authors):
        if not isinstance(author, dict):
            raise ValueError(f"Author entry {idx} must be an object")
        raw_name = author.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            raise ValueError(f"Author entry {idx} must have a non-empty string 'name'")
        name = _escape_plain_tex(raw_name.strip())
        lines.append(f"\\author{{{name}}}")

        if author.get("email") is not None:
            email = _validate_email(author["email"], idx)
            if email:
                lines.append(f"\\email{{{email}}}")

        raw_orcid = author.get("orcid")
        if raw_orcid is not None:
            if not isinstance(raw_orcid, str):
                raise ValueError(f"Author entry {idx} 'orcid' must be a string")
            orcid = raw_orcid.strip()
            if orcid:
                lines.append(f"\\altaffiliation{{ORCID: {_escape_plain_tex(orcid)}}}")

        affiliations = author.get("affiliations", [])
        if isinstance(affiliations, str):
            affiliations = [affiliations]
        if not isinstance(affiliations, list) or not affiliations:
            raise ValueError(f"Author entry {idx} ('{raw_name.strip()}') requires at least one affiliation")
        for aff in affiliations:
            if not isinstance(aff, str) or not aff.strip():
                raise ValueError(f"Author entry {idx} has an empty or non-string affiliation")
            lines.append(f"\\affiliation{{{_escape_plain_tex(aff.strip())}}}")

    raw_collab = meta.get("collaboration")
    if raw_collab is not None:
        if not isinstance(raw_collab, str):
            raise ValueError("editorial_metadata.json field 'collaboration' must be a string")
        collaboration = raw_collab.strip()
        if collaboration:
            lines.append(f"\\collaboration{{{_escape_plain_tex(collaboration)}}}")
            lines.append(r"\noaffiliation")

    lines.append(f"\\date{{{_escape_plain_tex(date_str)}}}")
    return "\n".join(lines) + "\n", True


def compute_frozen_numbers(
    results: dict[str, Any],
    external: dict[str, Any],
    template: dict[str, Any],
    acquisition: dict[str, Any],
    gram_npz_path: Path,
) -> dict[str, str]:
    """Compute every LaTeX numerical macro deterministically from frozen R179 JSONs + GRAM.npz."""
    p = results["fits"]["6"]
    a = results["angular_primary"]["fine"]
    c5 = p["common_q5"]
    j5 = p["joint_free5"]
    j12 = p["joint_free12"]
    jp5 = p["joint_pure_quadrupole_in_24D"]
    sol = p["solar_axis_differential_control"]

    # Exact finite-rank inclusive p numerator/denominator verified against zero_p_inclusive
    cal_scores = c5["calibration_scores"]
    p_num = 1 + sum(1 for s in cal_scores if s >= c5["zero_score"])
    p_den = len(cal_scores) + 1
    if abs(p_num / p_den - c5["zero_p_inclusive"]) > 1e-12:
        raise RuntimeError(
            f"Inclusive rank fraction mismatch: {p_num}/{p_den} != {c5['zero_p_inclusive']}"
        )

    with np.load(gram_npz_path) as gram:
        kept_t = float(gram["kept"][0])

    dist = float(j5["minimum_contrast_correction"]["distance"])
    rms_factor = math.sqrt(4.0 * math.pi)
    acq_bytes = int(acquisition["downloaded_bytes"])
    acq_bytes_tex = f"{acq_bytes:,}".replace(",", "{,}")

    return {
        "MaskKeepFrac": f"{kept_t:.10f}",
        "CommonCutoff": f"{c5['cutoff']:.4f}",
        "CommonPFrac": f"{p_num}/{p_den}",
        "CommonP": f"{c5['zero_p_inclusive']:.4f}",
        "CommonRadius": f"{c5['maximum_norm']['radius']:.4f}",
        "BBound": f"{c5['linear_integrated_B_norm_bound'] * 1e5:.5f}",
        "JointMinimum": f"{j5['minimum_score']:.4f}",
        "JointCutoff": f"{j5['cutoff']:.4f}",
        "JointFreeTwelveMin": f"{j12['minimum_score']:.4f}",
        "JointFreeTwelveCut": f"{j12['cutoff']:.4f}",
        "JointPureFiveMin": f"{jp5['minimum_score']:.4f}",
        "SolarMinimum": f"{sol['minimum_score']:.4f}",
        "Correction": f"{dist:.5f}",
        "CorrectionRMS": f"{dist / rms_factor:.5f}",
        "CorrectionHalfRMS": f"{dist / (2.0 * rms_factor):.5f}",
        "ObservedF": f"{a['common_F']:.5f}",
        "Flower": f"{a['F_interval'][0]:.5f}",
        "Fupper": f"{a['F_interval'][1]:.5f}",
        "GridDominanceAmp": _format_sci_latex(float(a["finite_grid_ray_dominance_microK"]), sig_figs=4),
        "DisagreePercent": f"{a['observed_disagreement_F'] * 100.0:.3f}",
        "ELCAcqBytes": acq_bytes_tex,
        "TemplateLower": f"{template['common_amplitude_interval'][0]:.3f}",
        "TemplateUpper": f"{template['common_amplitude_interval'][1]:.3f}",
        "TemplateOmittedPct": f"{template['omitted_power_above_ell6_fraction'] * 100.0:.3f}",
        "ELCLSixDiff": f"{external['fits']['6']['product_q5_difference_norm_microK']:.4f}",
        "ELCLTwelveDiff": f"{external['fits']['12']['product_q5_difference_norm_microK']:.4f}",
        "ELCDisagreePct": f"{external['fits']['6']['disagreement_F'] * 100.0:.3f}",
    }


def _write_prd_table(
    path: Path,
    *,
    caption: str,
    label: str,
    colspec: str,
    headers: list[str],
    rows: list[list[str]],
) -> None:
    lines = [
        r"\begin{table}[tb]",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        r"\begin{ruledtabular}",
        f"\\begin{{tabular}}{{{colspec}}}",
        " & ".join(headers) + r" \\",
        r"\colrule",
    ]
    for row in rows:
        lines.append(" & ".join(row) + r" \\")
    lines.extend([r"\end{tabular}", r"\end{ruledtabular}", r"\end{table}"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_tables(
    tables_dir: Path,
    results: dict[str, Any],
    external: dict[str, Any],
) -> None:
    tables_dir.mkdir(parents=True, exist_ok=True)
    p = results["fits"]["6"]

    common_rows: list[list[str]] = []
    for L in (3, 4, 6):
        for key, label in (("commander", "Commander"), ("smica", "SMICA"), ("common", "Common")):
            q = results["fits"][str(L)][f"{key}_q5"]
            common_rows.append(
                [
                    str(L),
                    label,
                    f"{q['cutoff']:.4f}",
                    f"{q['zero_p_inclusive']:.4f}",
                    f"{q['maximum_norm']['radius']:.4f}",
                ]
            )
    _write_prd_table(
        tables_dir / "common.tex",
        caption=(
            "Five-dimensional marginal and arithmetic-common confidence experiments "
            "across nuisance cutoffs $L \\in \\{3,4,6\\}$ ($L=6$ primary). Maximum norm "
            "is reported in $\\mu\\mathrm{K}$."
        ),
        label="tab:common",
        colspec="clrrr",
        headers=["$L$", "Carrier", "Cutoff", "$p(0)$", r"Max.\ norm ($\mu\mathrm{K}$)"],
        rows=common_rows,
    )

    joint_rows: list[list[str]] = []
    for key, title in (
        ("joint_free5", "10D, free 5"),
        ("joint_free12", "24D, free 12"),
        ("joint_pure_quadrupole_in_24D", "24D, pure 5"),
    ):
        q = p[key]
        budget = q.get("minimum_contrast_correction")
        joint_rows.append(
            [
                title,
                f"{q['cutoff']:.4f}",
                f"{q['minimum_score']:.4f}",
                "Empty",
                f"{budget['distance']:.5f}" if budget else "---",
            ]
        )
    _write_prd_table(
        tables_dir / "joint.tex",
        caption=(
            "Full paired Commander--SMICA confidence inversions at primary cutoff $L=6$. "
            "The last column reports the minimum deterministic differential coefficient "
            "correction $r_*$ (in $\\mu\\mathrm{K}$) with a free common mean."
        ),
        label="tab:joint",
        colspec="lrrlr",
        headers=["Experiment", "Cutoff", "Min.", "Region", r"$r_*$ ($\mu\mathrm{K}$)"],
        rows=joint_rows,
    )

    ext_rows: list[list[str]] = []
    for L in (6, 12):
        q = external["fits"][str(L)]
        ext_rows.append(
            [
                str(L),
                f"{q['product_q5_difference_norm_microK']:.4f}",
                f"{q['F'][0]:.5f}",
                f"{q['F'][1]:.5f}",
                f"{100.0 * q['disagreement_F']:.3f}",
            ]
        )
    _write_prd_table(
        tables_dir / "external.tex",
        caption=(
            "Uncalibrated 2026 ELC WMAP 94\\,GHz and Planck 100\\,GHz same-sky processing "
            "control under the native $N_{\\mathrm{side}}=128$ operator ($1^\\circ$ delivered "
            "maps, no beam deconvolution, no borrowed FFP10 rank). Quadrupole difference "
            "$\\|q_{94}-q_{100}\\|$ is in $\\mu\\mathrm{K}$."
        ),
        label="tab:external",
        colspec="crrrr",
        headers=["$L$", r"$\|q_{94}-q_{100}\|$", "$F_{94}$", "$F_{100}$", r"Disagr.\ (\%)"],
        rows=ext_rows,
    )


def generate_figures(figures_dir: Path, results: dict[str, Any]) -> None:
    """Generate PRD full-width two-panel vector PDF figures strictly from frozen RESULTS.json."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    p = results["fits"]["6"]
    a = results["angular_primary"]["fine"]

    plt.rcParams.update(
        {
            "font.family": "serif",
            "mathtext.fontset": "cm",
            "font.size": 9,
            "axes.titlesize": 9.5,
            "axes.labelsize": 9,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
        }
    )

    # Figure 1: Common-only confidence projection + Empty paired joint scores
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.75), constrained_layout=True)
    q = p["common_q5"]
    center = np.asarray(q["center"], dtype=float)
    cov = np.asarray(q["covariance_shape"], dtype=float) * float(q["budget"])
    indices = [0, 3]
    sub = cov[np.ix_(indices, indices)]
    vals, vec = np.linalg.eigh(sub)
    ang = float(np.degrees(np.arctan2(vec[1, -1], vec[0, -1])))

    axes[0].add_patch(
        Ellipse(
            tuple(center[indices]),
            2.0 * math.sqrt(float(vals[-1])),
            2.0 * math.sqrt(float(vals[0])),
            angle=ang,
            facecolor="#bedde9",
            edgecolor="#216a88",
            linewidth=1.2,
            alpha=0.82,
        )
    )
    axes[0].plot(center[0], center[3], "o", color="#216a88", ms=4.5, label="Signed center")
    axes[0].plot(0.0, 0.0, "+", color="#a53e36", ms=8.5, mew=1.6, label="Zero shift")
    rad = 1.20 * math.sqrt(float(max(vals)))
    axes[0].set_xlim(center[0] - rad, center[0] + rad)
    axes[0].set_ylim(center[3] - rad, center[3] + 1.42 * rad)
    axes[0].set_xlabel(r"$u_{20}$ [$\mu\mathrm{K}$]")
    axes[0].set_ylabel(r"$u_{22,c}$ [$\mu\mathrm{K}$]")
    axes[0].set_title(r"(a) Common-only 5D region ($L=6$)")
    axes[0].legend(frameon=False, loc="upper left", borderaxespad=0.3)

    keys = ["joint_free5", "joint_free12", "joint_pure_quadrupole_in_24D"]
    xpos = np.arange(len(keys))
    cutoffs = [float(p[k]["cutoff"]) for k in keys]
    minima = [float(p[k]["minimum_score"]) for k in keys]
    axes[1].bar(xpos - 0.17, cutoffs, 0.34, label="Full-score cutoff", color="#216a88")
    axes[1].bar(xpos + 0.17, minima, 0.34, label="Profiled minimum", color="#a53e36")
    axes[1].set_yscale("log")
    axes[1].set_xticks(xpos, ["10D / free 5", "24D / free 12", "24D / pure 5"])
    axes[1].set_ylabel("Dimensionless squared score")
    axes[1].set_title(r"(b) Paired joint regions: empty ($L=6$)")
    axes[1].set_ylim(10.0, 1.5e4)
    axes[1].legend(frameon=False, loc="upper left")
    fig.savefig(figures_dir / "confidence.pdf")
    plt.close(fig)

    # Figure 2: Occupancy non-coercivity vs full signed tensor score
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.75), constrained_layout=True)
    amps = np.asarray(a["witness_amplitudes_microK"], dtype=float)
    f_vals = np.asarray(a["witness_F"], dtype=float)
    q_norm = np.asarray(a["witness_Q_squared"], dtype=float) / float(p["common_q5"]["cutoff"])

    axes[0].axhspan(
        float(a["F_interval"][0]),
        float(a["F_interval"][1]),
        color="#bedde9",
        alpha=0.75,
        label=r"Calibrated $F$ band",
    )
    axes[0].axhline(0.5, ls=":", lw=1.0, color="#555555", label=r"$F=1/2$")
    axes[0].plot(amps, f_vals, "o-", color="#a53e36", ms=3.8, lw=1.2, label=r"$F(x-\theta)$")
    axes[0].set_ylabel("Full-sphere hot-area fraction $F$")
    axes[0].set_title("(a) Occupancy accepts large shifts")
    axes[0].set_ylim(0.40, 0.60)
    axes[0].legend(frameon=False, loc="lower right")

    axes[1].plot(amps, q_norm, "o-", color="#216a88", ms=3.8, lw=1.2, label=r"$T(y-A\theta)/t$")
    axes[1].axhline(1.0, ls="--", lw=1.1, color="#a53e36", label="Cutoff ratio = 1")
    axes[1].set_yscale("log")
    axes[1].set_ylabel(r"Signed residual score / cutoff")
    axes[1].set_title("(b) Signed tensor bounds amplitude")
    axes[1].legend(frameon=False, loc="lower right")

    for ax in axes:
        ax.set_xscale("symlog", linthresh=50.0)
        ax.set_xlim(0.0, 12000.0)
        ax.set_xticks([0, 50, 200, 1000, 10000], ["0", "50", "200", r"$10^3$", r"$10^4$"])
        ax.minorticks_off()
        ax.set_xlabel(r"Subtracted quadrupole amplitude [$\mu\mathrm{K}$]")

    fig.savefig(figures_dir / "compression.pdf")
    plt.close(fig)


def _unwrap_tex_log(log_text: str) -> str:
    """Rejoin 79-column TeX log hard-wraps so regex scans never miss split warnings."""
    out: list[str] = []
    for line in log_text.splitlines():
        if out and len(out[-1]) == 79:
            out[-1] += line
        else:
            out.append(line)
    return "\n".join(out)


def compile_and_audit(paper_dir: Path, package_dir: Path) -> dict[str, Any]:
    """Compile PRD revtex4-2 manuscript via latexmk, audit logs strictly, and clean transients."""
    if shutil.which("latexmk") is None:
        raise RuntimeError("latexmk is unavailable; cannot certify compiled PDF")

    # Remove stale outputs before building so a failure can never hash a stale PDF/BBL
    for stale in ("main.pdf", "main.bbl"):
        sp = paper_dir / stale
        if sp.exists():
            sp.unlink()

    command = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
    proc = subprocess.run(
        command,
        cwd=paper_dir,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    (package_dir / "PAPER_BUILD.log").write_text(proc.stdout, encoding="utf-8")

    log_path = paper_dir / "main.log"
    blg_path = paper_dir / "main.blg"
    raw_log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else proc.stdout
    log_text = _unwrap_tex_log(raw_log)
    blg_text = blg_path.read_text(encoding="utf-8", errors="replace") if blg_path.is_file() else ""

    latex_errors = [ln for ln in raw_log.splitlines() if ln.startswith("! ")]
    overfull_pts = [float(x) for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log_text)]
    overfull_vboxes = re.findall(r"Overfull \\vbox \([\d.]+pt too high\)", log_text)
    underfull_10000 = re.findall(r"Underfull \\hbox \(badness 10000\)", log_text)

    undefined_refs = re.findall(
        r"(?:LaTeX Warning: Reference `[^']+' on page [^\n]* undefined"
        r"|LaTeX Warning: There were undefined references\."
        r"|LaTeX Warning: Label `[^']+' multiply defined\."
        r"|LaTeX Warning: There were multiply-defined labels\."
        r"|LaTeX Error:[^\n]*)",
        log_text,
    )
    undefined_cites = re.findall(
        r"(?:Package natbib Warning: Citation `[^']+' on page [^\n]* undefined"
        r"|Package natbib Warning: There were undefined citations\."
        r"|LaTeX Warning: Citation `[^']+' on page [^\n]* undefined)",
        log_text,
    )
    revtex_warnings = re.findall(r"Class revtex4-2 Warning:[^\n]*", log_text)
    float_warnings = re.findall(
        r"LaTeX Warning: (?:A float is stuck[^\n]*|Float too large[^\n]*)",
        log_text,
    )
    rerun_warnings = re.findall(
        r"(?:LaTeX|Package [A-Za-z0-9_-]+) Warning:[^\n]*Rerun to get[^\n]*",
        log_text,
    )
    missing_char_warnings = re.findall(r"Missing character:[^\n]*", log_text)

    bibtex_warnings = [
        ln.strip()
        for ln in blg_text.splitlines()
        if re.search(r"Warning--|error message|Repeated entry", ln, re.I)
        and ln.strip() not in ALLOWLISTED_BIBTEX_WARNINGS
    ]

    pdfinfo_text = ""
    page_count = 0
    pdf_path = paper_dir / "main.pdf"
    if proc.returncode == 0 and pdf_path.is_file() and shutil.which("pdfinfo"):
        info = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True)
        pdfinfo_text = info.stdout
        m = re.search(r"^Pages:\s+(\d+)", pdfinfo_text, re.M)
        if m:
            page_count = int(m.group(1))

    # Clean transient TeX build artifacts while keeping main.bbl and main.pdf
    for transient in (
        "main.aux",
        "main.blg",
        "main.fdb_latexmk",
        "main.fls",
        "main.log",
        "main.out",
        "main.toc",
        "main.spl",
        "mainNotes.bib",
    ):
        tp = paper_dir / transient
        if tp.exists():
            tp.unlink()

    outputs_sha256 = {
        str(p.relative_to(paper_dir)): sha256_file(p)
        for p in sorted(paper_dir.rglob("*"))
        if p.is_file() and p.suffix in (".tex", ".bib", ".bbl", ".pdf")
    }

    max_overfull = max(overfull_pts, default=0.0)
    report: dict[str, Any] = {
        "schema": "r180.paper_build.v2",
        "command": command,
        "exit_code": proc.returncode,
        "page_count": page_count,
        "error_count": len(latex_errors),
        "latex_errors": latex_errors,
        "undefined_reference_count": len(undefined_refs),
        "undefined_references": undefined_refs,
        "undefined_citation_count": len(undefined_cites),
        "undefined_citations": undefined_cites,
        "revtex_warning_count": len(revtex_warnings),
        "revtex_warnings": revtex_warnings,
        "float_warning_count": len(float_warnings),
        "float_warnings": float_warnings,
        "rerun_warning_count": len(rerun_warnings),
        "rerun_warnings": rerun_warnings,
        "missing_char_warning_count": len(missing_char_warnings),
        "missing_char_warnings": missing_char_warnings,
        "bibtex_warning_count": len(bibtex_warnings),
        "bibtex_warnings": bibtex_warnings,
        "bibtex_error_count": len(bibtex_warnings),
        "bibtex_errors": bibtex_warnings,
        "overfull_hbox_count": len(overfull_pts),
        "max_overfull_pt": max_overfull,
        "overfull_vbox_count": len(overfull_vboxes),
        "underfull_10000_count": len(underfull_10000),
        "entrypoint": str(paper_dir / "main.tex"),
        "pdf_path": str(pdf_path),
        "pdf_bytes": pdf_path.stat().st_size if (proc.returncode == 0 and pdf_path.is_file()) else 0,
        "pdfinfo": pdfinfo_text,
        "figure_producer": "scripts/r180/build_editorial_paper.py",
        "number_sources": [
            "R179/RESULTS.json",
            "R179/EXTERNAL_CONTROL.json",
            "R179/TEMPLATE_CONTROL.json",
            "R179/ACQUISITION.json",
            "R156/J1/GRAM.npz",
        ],
        "outputs_sha256": outputs_sha256,
    }
    (package_dir / "PAPER_BUILD.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if (
        proc.returncode != 0
        or latex_errors
        or undefined_refs
        or undefined_cites
        or revtex_warnings
        or float_warnings
        or rerun_warnings
        or missing_char_warnings
        or bibtex_warnings
        or overfull_vboxes
        or max_overfull >= 2.0
    ):
        raise RuntimeError(
            "PRD manuscript build audit failed: "
            f"exit={proc.returncode}, errors={len(latex_errors)}, "
            f"undef_refs={len(undefined_refs)}, undef_cites={len(undefined_cites)}, "
            f"revtex_warn={len(revtex_warnings)}, float_warn={len(float_warnings)}, "
            f"rerun_warn={len(rerun_warnings)}, missing_char={len(missing_char_warnings)}, "
            f"bibtex_warn={len(bibtex_warnings)}, overfull_vbox={len(overfull_vboxes)}, "
            f"max_overfull_pt={max_overfull:.2f}"
        )
    return report


def write_editorial_handoff_docs(
    package_dir: Path,
    *,
    metadata_populated: bool,
    metadata_status: str,
    class_options: list[str],
    build_report: dict[str, Any],
) -> None:
    """Write EDITORIAL_HANDOFF.md and CONTINUATION_PROMPT.md."""
    opts_str = ",".join(class_options)
    editorial_obligation = (
        "Owner verifies populated author/affiliation/ORCID details in `editorial_metadata.json` "
        "and grants explicit sign-off before any external journal submission (no submission performed by agent)."
        if metadata_populated
        else "Owner supplies real author name(s), affiliation(s), optional email/ORCID, and final "
        "journal-submission sign-off in `editorial_metadata.json` (no submission performed by agent)."
    )
    handoff = f"""# R180 Physical Review D Editorial Working Package

## Status

- **Target journal profile:** Physical Review D (`revtex4-2`, `{opts_str}`)
- **Author metadata status:** `{metadata_status}` (`metadata_populated={str(metadata_populated).lower()}`)
- **Submission performed:** `false`
- **Compiled PDF:** `paper/main.pdf` ({build_report["page_count"]} pages, {build_report["pdf_bytes"]:,} bytes, max overfull `{build_report["max_overfull_pt"]:.2f} pt`, 0 errors, 0 undefined references/citations, 0 REVTeX/BibTeX/float/rerun warnings, {build_report["underfull_10000_count"]} badness-10000 underfull boxes)
- **Frozen evidence binding:** Strictly derived from SHA-256-verified R179 JSON outputs (`RESULTS.json`, `EXTERNAL_CONTROL.json`, `TEMPLATE_CONTROL.json`, `ACQUISITION.json`) and R156 `GRAM.npz` without re-running FFP fits or altering R179.

## How to Populate Author Metadata and Rebuild

Edit `editorial_metadata.json` (or pass a partial/full JSON via `--metadata /path/to/meta.json`; partial files are merged safely onto the PRD defaults and `metadata_status` is reconciled automatically):

```json
{{
  "authors": [
    {{
      "name": "Your Name",
      "email": "you@institution.edu",
      "orcid": "0000-0000-0000-0000",
      "affiliations": [
        "Department of Physics, Institution, City, Country"
      ]
    }}
  ],
  "date": "December 5, 2026"
}}
```

Then rebuild and verify in one step (8-core capped):

```bash
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
  NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:htt/src:htt \\
  .venv/bin/python -B scripts/r180/build_editorial_paper.py
```

The builder re-verifies all 67 frozen `R179/MANIFEST.json` entries and out-of-scope preservation invariants, regenerates `paper/author_metadata.tex`, `paper/numbers.tex`, `paper/tables/*.tex`, `paper/figures/*.pdf`, compiles `paper/main.pdf` via `latexmk`, and enforces zero errors, zero REVTeX/BibTeX/float/rerun/missing-character warnings, and `< 2.0 pt` overfull width.

## Preserved Scientific Claim Ceilings (Unchanged from R179)

- `decisive_cosmological_novelty_significance`: `not_established`
- `worldwide_methodological_priority`: `not_established`
- `physical_shear_detection`: `not_supported`
- `all_Bianchi_family_inference`: `not_supported`
- `measured_G_F`: `not_available`
- `submission_performed`: `false`

## Smallest Remaining Unresolved Obligations

1. **Editorial:** {editorial_obligation}
2. **Physical (only if pursuing a future science upgrade beyond this bounded methods manuscript):** Acquire or model a calibrated upstream component-separation response and common-bias bound, or an anisotropic stochastic residual law / multi-epoch transport observable for $G_F$.
"""
    (package_dir / "EDITORIAL_HANDOFF.md").write_text(handoff, encoding="utf-8")

    cont = f"""# Continuation Prompt — After R180 PRD Editorial Package

Canonical checkout: `/home/cosmosapjw/Dropbox/bianchi/htt_base`
Active branch: `{EXPECTED_BRANCH}`
R180 baseline parent commit (frozen R179 closure): `{EXPECTED_R179_HEAD}`
R180 package: `{R180_REL}`

## Before editing

Inspect actual `git rev-parse HEAD`, `git rev-parse HEAD^{{tree}}`, and `git status --porcelain=v1 -uno`.
Read `R180/DECISION.json`, `R180/FROZEN_SOURCE_BINDING.json`, `R180/PAPER_BUILD.json`, `R180/INDEPENDENT_EDITORIAL_REVIEW.md`, and `R180/MANIFEST.json`.

Preserve all 22 baseline dirty tracked files (including the 7 zero-byte R178 worktree files), all 1,129 baseline untracked paths, all 67 frozen R179 files, R78 `INTEGRATED_DAG.json`, both 291-entry PR ledgers, `.agent-harness/scripts/cas_gate.py`, BASS/native solver, and all theoretical manuscripts.

## Authorized next paths

- **Path A (Owner editorial finalization):** Populate `editorial_metadata.json` with owner-supplied author/affiliation/email/ORCID fields (or pass a partial JSON via `--metadata`), rerun `scripts/r180/build_editorial_paper.py`, and run `tests/r180/test_editorial_package.py`.
- **Path B (New physical-input model stage):** Only if a new upstream calibrated component-separation residual model, common-bias bound, anisotropic forward response, or multi-epoch transport observable is supplied. Do not rerun frozen R179 FFP fits to seek novelty claims.
"""
    (package_dir / "CONTINUATION_PROMPT.md").write_text(cont, encoding="utf-8")


def build_editorial_package(
    *,
    output_package: Path,
    metadata_path: Path | None = None,
    skip_preservation: bool = False,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Build the R180 Physical Review D editorial working package."""
    r179_dir = repo_root / R179_REL
    output_package = output_package.resolve()
    output_package.mkdir(parents=True, exist_ok=True)

    preservation: dict[str, Any] | None = None
    if not skip_preservation:
        preservation = verify_r179_frozen_and_baseline(repo_root)

    # Load frozen R179 records
    results_path = r179_dir / "RESULTS.json"
    external_path = r179_dir / "EXTERNAL_CONTROL.json"
    template_path = r179_dir / "TEMPLATE_CONTROL.json"
    acquisition_path = r179_dir / "ACQUISITION.json"

    results = json.loads(results_path.read_text(encoding="utf-8"))
    external = json.loads(external_path.read_text(encoding="utf-8"))
    template = json.loads(template_path.read_text(encoding="utf-8"))
    acquisition = json.loads(acquisition_path.read_text(encoding="utf-8"))

    gram_info = results["input_manifest"]["GRAM.npz"]
    gram_npz_path = Path(gram_info["path"])
    if sha256_file(gram_npz_path) != gram_info["sha256"]:
        raise RuntimeError(f"GRAM.npz SHA-256 mismatch at {gram_npz_path}")

    # Load, deep-merge, and reconcile externalized editorial metadata
    pkg_meta_path = output_package / "editorial_metadata.json"
    effective_meta_path = metadata_path.resolve() if metadata_path else pkg_meta_path
    if effective_meta_path.is_file():
        raw_meta = json.loads(effective_meta_path.read_text(encoding="utf-8"))
        meta = merge_editorial_metadata(raw_meta)
    else:
        meta = copy.deepcopy(DEFAULT_EDITORIAL_METADATA)

    # Persist the complete merged & reconciled metadata to output_package/editorial_metadata.json
    pkg_meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    journal_profile = meta["journal_profile"]
    class_options = list(journal_profile["class_options"])
    twocolumn = "preprint" not in class_options and "onecolumn" not in class_options
    acknowledgments = str(meta.get("acknowledgments", DEFAULT_EDITORIAL_METADATA["acknowledgments"])).strip()

    paper_dir = output_package / "paper"
    paper_dir.mkdir(parents=True, exist_ok=True)

    # Generate numerical macros, tables, figures, author metadata, bib, and main.tex
    numbers = compute_frozen_numbers(results, external, template, acquisition, gram_npz_path)
    numbers_tex = (
        "% Auto-generated strictly from frozen R179 JSONs and R156 GRAM.npz\n"
        + "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in numbers.items())
        + "\n"
    )
    (paper_dir / "numbers.tex").write_text(numbers_tex, encoding="utf-8")

    author_tex, metadata_populated = render_author_metadata_tex(meta)
    (paper_dir / "author_metadata.tex").write_text(author_tex, encoding="utf-8")

    generate_tables(paper_dir / "tables", results, external)
    generate_figures(paper_dir / "figures", results)
    (paper_dir / "references.bib").write_text(PRD_BIB, encoding="utf-8")
    (paper_dir / "main.tex").write_text(
        render_main_tex(
            class_options=class_options,
            twocolumn=twocolumn,
            acknowledgments=acknowledgments,
        ),
        encoding="utf-8",
    )

    build_report = compile_and_audit(paper_dir, output_package)

    # Frozen source binding receipt
    binding = {
        "schema": "r180.frozen_source_binding.v1",
        "r179_package": str(R179_REL),
        "r179_closure_commit": EXPECTED_R179_HEAD,
        "r179_closure_tree": EXPECTED_R179_TREE,
        "frozen_json_sha256": {
            "R179/MANIFEST.json": sha256_file(r179_dir / "MANIFEST.json"),
            "R179/RESULTS.json": sha256_file(results_path),
            "R179/EXTERNAL_CONTROL.json": sha256_file(external_path),
            "R179/TEMPLATE_CONTROL.json": sha256_file(template_path),
            "R179/ACQUISITION.json": sha256_file(acquisition_path),
            "R179/DECISION.json": sha256_file(r179_dir / "DECISION.json"),
        },
        "r156_gram_binding": {
            "path": gram_info["path"],
            "bytes": gram_info["bytes"],
            "sha256": gram_info["sha256"],
        },
        "external_public_pins": {
            "ELC_repo_commit": acquisition["pinned_commit"],
            "ELC_downloaded_bytes": acquisition["downloaded_bytes"],
            "bianchi_viih_fixture_sha256": template["fixture_sha256"],
        },
        "redundant_ffp_reruns_performed": False,
        "derived_macros": numbers,
    }
    (output_package / "FROZEN_SOURCE_BINDING.json").write_text(
        json.dumps(binding, indent=2) + "\n", encoding="utf-8"
    )

    # Decision record preserving every R179 claim ceiling
    disposition = (
        "PRD-formatted editorial manuscript with owner-supplied author metadata compiled cleanly; "
        "pending explicit owner review and submission sign-off (no submission performed)"
        if metadata_populated
        else "PRD-formatted editorial working manuscript ready for owner author/affiliation "
        "population and independent review; no submission performed"
    )
    first_obligation = (
        "owner verifies populated author/affiliation/ORCID metadata and grants explicit sign-off "
        "before any external journal submission"
        if metadata_populated
        else "owner supplies real author/affiliation/email/ORCID metadata in editorial_metadata.json "
        "and approves any journal submission"
    )
    decision = {
        "stage": "R180",
        "owner_date": "2026-12-05 Asia/Seoul",
        "parent_r179_commit": EXPECTED_R179_HEAD,
        "parent_r179_tree": EXPECTED_R179_TREE,
        "package_type": "editorial_working_package_only",
        "target_journal_profile": "Physical Review D (revtex4-2)",
        "author_metadata_populated": metadata_populated,
        "metadata_status": meta["metadata_status"],
        "personal_metadata_invented": False,
        "submission_performed": False,
        "redundant_science_reruns": False,
        "paper_status": "compiled_prd_revtex42_editorial_working_manuscript",
        "decisive_cosmological_novelty_significance": "not_established",
        "worldwide_methodological_priority": "not_established",
        "bounded_methodological_contribution": (
            "editorial_repackaging_of_frozen_R179_evidence; external priority not established"
        ),
        "publication_disposition": disposition,
        "claims": {
            "common_additive_quadrupole_region": "source_conditioned_computed_from_frozen_R179",
            "paired_common_shift_region": "empty",
            "minimum_differential_correction": "computed deterministic sensitivity certificate, not inferred foreground",
            "occupancy_candidatewise_noncoercivity": "derived continuum result and finite-grid witness",
            "ELC_same_sky_control": "executed without borrowed null",
            "physical_shear_detection": "not_supported",
            "all_Bianchi_family_inference": "not_supported",
            "measured_G_F": "not_available",
        },
        "remaining_obligations": [
            first_obligation,
            "source-calibrated absolute common-bias or upstream residual model for any future physical shear inference",
            "full anisotropic response and multi-epoch transport observable if extending beyond the stated endpoint / projected control",
        ],
    }
    (output_package / "DECISION.json").write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")

    if preservation is not None:
        baseline_out = {
            "stage": "R180",
            "owner_date": "2026-12-05 Asia/Seoul",
            "branch": preservation["branch"],
            "baseline_head": preservation["head"],
            "baseline_tree": preservation["tree"],
            "expected_r179_head": EXPECTED_R179_HEAD,
            "expected_r179_tree": EXPECTED_R179_TREE,
            "dirty_tracked_count": preservation["baseline_dirty_tracked_count"],
            "in_scope_r180_dirty_count": preservation["in_scope_r180_dirty_count"],
            "zero_byte_r178_worktree_files_preserved": preservation["zero_byte_r178_worktree_files_preserved"],
            "baseline_untracked_count": preservation["baseline_untracked_count"],
            "baseline_untracked_list_sha256": preservation["baseline_untracked_list_sha256"],
            "protected_hashes": preservation["protected_hashes"],
            "dirty": preservation["dirty_entries"],
            "policy": "single writer; new R180 paths only; frozen R179 and baseline dirty/untracked preserved",
        }
        (output_package / "BASELINE.json").write_text(json.dumps(baseline_out, indent=2) + "\n", encoding="utf-8")

        pres_out = {
            "stage": "R180",
            "status": preservation["status"],
            "r179_manifest_entries_verified": preservation["r179_manifest_entries_verified"],
            "r179_manifest_sha256": preservation["r179_manifest_sha256"],
            "r156_inputs_verified": preservation["r156_inputs_verified"],
            "baseline_dirty_tracked_preserved": preservation["baseline_dirty_tracked_count"],
            "in_scope_r180_dirty_count": preservation["in_scope_r180_dirty_count"],
            "zero_byte_r178_worktree_files_preserved": preservation["zero_byte_r178_worktree_files_preserved"],
            "baseline_untracked_preserved": preservation["baseline_untracked_count"],
            "protected_files_verified": sorted(preservation["protected_hashes"].keys()),
        }
        (output_package / "PRESERVATION.json").write_text(json.dumps(pres_out, indent=2) + "\n", encoding="utf-8")

    write_editorial_handoff_docs(
        output_package,
        metadata_populated=metadata_populated,
        metadata_status=meta["metadata_status"],
        class_options=class_options,
        build_report=build_report,
    )

    return {
        "output_package": str(output_package),
        "metadata_populated": metadata_populated,
        "metadata_status": meta["metadata_status"],
        "page_count": build_report["page_count"],
        "max_overfull_pt": build_report["max_overfull_pt"],
        "underfull_10000_count": build_report["underfull_10000_count"],
        "pdf_bytes": build_report["pdf_bytes"],
        "preservation_status": preservation["status"] if preservation else "SKIPPED_ISOLATED_BUILD",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-package",
        type=Path,
        default=REPO_ROOT / R180_REL,
        help="Destination R180 editorial package directory",
    )
    parser.add_argument(
        "--metadata",
        type=Path,
        default=None,
        help="Optional external editorial_metadata.json path",
    )
    parser.add_argument(
        "--skip-preservation",
        action="store_true",
        help="Skip repo-wide git status preservation check (intended only for isolated temporary tests)",
    )
    args = parser.parse_args(argv)
    summary = build_editorial_package(
        output_package=args.output_package,
        metadata_path=args.metadata,
        skip_preservation=args.skip_preservation,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
