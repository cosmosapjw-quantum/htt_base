"""Reconcile R54-R94 historical VizieR CF4 outputs to post-EDD canonical equivalents and audit manuscript quarantine."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
MANUSCRIPT_DIR = ROOT / "docs/manuscript"
R156_DIR = PROGRAM / "R156_LOCAL_R155_EXECUTION_20261201"
R158_DIR = PROGRAM / "R158_CF4_EDD_RELEASE_20261201"
R159_DIR = PROGRAM / "R159_CF4_OPEN_PROBLEMS_20261201"
R160_DIR = PROGRAM / "R160_AUDIT_REVIEW_20261201"
R162_DIR = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202"
R163_DIR = PROGRAM / "R163_SOLVERFREE_CONTINUATION_20261203"

QUARANTINE_MACRO = "HTTCF4PZeroLegacyReproduction"
FORBIDDEN_UNQUARANTINED_TOKENS = (
    "35,970",
    "35970",
    "selected_source_observables.npz",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_canonical_edd_replacements() -> list[dict]:
    c_p1 = json.loads((R158_DIR / "CORE/CF4_P1_RESULTS.json").read_text())
    c_joint = json.loads((R158_DIR / "JOINT/CF4_BULK_HDIPOLE_JOINT.json").read_text())
    c_joint_viz = json.loads((R156_DIR / "J5/CF4_BULK_HDIPOLE_JOINT.json").read_text())
    c_phy = json.loads((R158_DIR / "ROUTES/PHY01_PHY07.json").read_text())
    v_160 = json.loads((R160_DIR / "VERIFY.json").read_text())
    t_162 = json.loads((R162_DIR / "CF4_CORRELATION_THRESHOLDS.json").read_text())
    e_162 = json.loads((R162_DIR / "EDD_P1_SELECTION.json").read_text())
    p_163 = json.loads((R163_DIR / "PANTHEON_WINDOW_OPTICS.json").read_text())

    # Exact post-EDD numbers pulled directly from canonical JSON artifacts
    p1_any_log_stf = c_p1["P1"]["log_STF_gt_0p05_slices"]["DirectCal_minus_SNIa"]["nominal"][4]
    p1_q_app_any = c_p1["P1"]["q_app_tail"]["0.05"]["any"]
    p1_base_q_min = e_162["variants"]["base"]["smallest_score_all_draws_windows_p95_flat_tensor"]
    p1_nofp_q_min = e_162["variants"]["without_method_FP"]["smallest_score_all_draws_windows_p95_flat_tensor"]
    p1_worst_base = p_163["part_a_s03_window_optics"]["edd_p1_reassessment_worst_case_kernel"][
        "base_min_score_worst_case_any_window_weight"
    ]
    t_models = c_p1["correlated_source_and_selection_extension"]["transport_covariance_models_36d"]
    in_out_diag = t_models["working_diag_250_no_PV"]["inner_to_outer_18dof_schur_chi2"]
    in_out_r5 = t_models["correlated_WF_R5_nl150_cal087_sel"]["inner_to_outer_18dof_schur_chi2"]

    stf20_matched = v_160["samples"]["all"]["2MPP_redshift"]["matched_covariance"]["stf_20"]
    dip12_matched = v_160["samples"]["all"]["2MPP_redshift"]["matched_covariance"]["dipole_12"]
    tf_dip12 = v_160["samples"]["TF"]["2MPP_redshift"]["matched_covariance"]["dipole_12"]
    b30_stf20 = v_160["samples"]["|b|>30"]["2MPP_redshift"]["matched_covariance"]["stf_20"]
    rho_95 = [r for r in t_162["references"] if abs(r["reference_probability"] - 0.95) < 1e-9][0]["rho"]

    wcal = c_joint["results"]["working_plus_calibration"]
    joint_both = wcal["MBH_bulk_plus_expansion_dipole"]["chi2"]
    joint_bulk = wcal["MB_bulk"]["chi2"]
    edd_corr_diag = [
        wcal["MBH_bulk_plus_expansion_dipole"]["corr_bulk_h_icrs"][i][i] for i in range(3)
    ]
    viz_wcal = c_joint_viz["results"]["working_plus_calibration"]
    viz_corr_diag = [
        viz_wcal["MBH_bulk_plus_expansion_dipole"]["corr_bulk_h_icrs"][i][i] for i in range(3)
    ]
    phy07_rank = c_phy["PHY07"]["windows"][0]["rank12"]["rank"]

    return [
        {
            "family_id": "CF4-REP-01",
            "quantity": "Selected CF4 group cohort (0.01 <= z_CMB <= 0.10)",
            "legacy_vizier_value": "35,970 groups (SDSS FP sign inverted; 56% redshifts low by ~z/4)",
            "canonical_edd_value": f"{c_p1['n_selected']} groups (release edd_20261201, scripts/cf4_release.py)",
            "canonical_source": "R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json",
            "papers": ["P1", "P3", "P6"],
        },
        {
            "family_id": "CF4-REP-02",
            "quantity": "P1 unanchored log-STF > 0.05 exceedance mass (any window, DirectCal nominal)",
            "legacy_vizier_value": "0.313 (q_app > 0.05 working mass: 0.603)",
            "canonical_edd_value": f"{p1_any_log_stf:.6f} (q_app > 0.05 working mass: {p1_q_app_any:.6f})",
            "canonical_source": "R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json",
            "papers": ["P1"],
        },
        {
            "family_id": "CF4-REP-03",
            "quantity": "P1 CMB-anchored minimum apparent/regular-envelope score (95% flat tensor prior)",
            "legacy_vizier_value": "459.0 (baseline) / 277.3 (FP excluded)",
            "canonical_edd_value": (
                f"{p1_base_q_min:.2f} (baseline, worst-case integrated K_L: {p1_worst_base:.2f}) / "
                f"{p1_nofp_q_min:.2f} (FP excluded)"
            ),
            "canonical_source": "R162_FRG_OBSERVABLE_CLOSURE_20261202/EDD_P1_SELECTION.json; R163/PANTHEON_WINDOW_OPTICS.json",
            "papers": ["P1"],
        },
        {
            "family_id": "CF4-REP-04",
            "quantity": "H03 36D inner-to-outer predictive chi^2 (dof 18): measurement-only vs R5 correlated",
            "legacy_vizier_value": "154.4 (measurement-only) / 12.0 (R5 correlated)",
            "canonical_edd_value": f"{in_out_diag:.2f} (measurement-only) / {in_out_r5:.2f} (R5 correlated)",
            "canonical_source": "R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json",
            "papers": ["P3"],
        },
        {
            "family_id": "CF4-REP-05",
            "quantity": "2MPP_redshift-subtracted STF20 / dipole12 chi^2 (matched subsample CORAS covariance)",
            "legacy_vizier_value": "51.6 / 32.3 (full-sample CORAS cov, VizieR)",
            "canonical_edd_value": (
                f"{stf20_matched:.2f} / {dip12_matched:.2f} (all 21,185 groups); "
                f"TF dipole12 = {tf_dip12:.2f}; |b|>30 STF20 = {b30_stf20:.2f}"
            ),
            "canonical_source": "R160_AUDIT_REVIEW_20261201/VERIFY.json",
            "papers": ["P3"],
        },
        {
            "family_id": "CF4-REP-06",
            "quantity": "Minimum standardized measurement-map cross-correlation norm rho reaching 95% chi^2_20 cut",
            "legacy_vizier_value": "Not computed on VizieR",
            "canonical_edd_value": f"rho = {rho_95:.6f} (conditional on A + B - X - X^T)",
            "canonical_source": "R162_FRG_OBSERVABLE_CLOSURE_20261202/CF4_CORRELATION_THRESHOLDS.json",
            "papers": ["P3"],
        },
        {
            "family_id": "CF4-REP-07",
            "quantity": "12D bulk + directional-H dipole joint fit chi^2 (calibrated)",
            "legacy_vizier_value": "25.4 (both, dof 6) / 62.8 (bulk only, dof 9)",
            "canonical_edd_value": f"{joint_both:.2f} (both, dof 6) / {joint_bulk:.2f} (bulk only, dof 9)",
            "canonical_source": "R158_CF4_EDD_RELEASE_20261201/JOINT/CF4_BULK_HDIPOLE_JOINT.json",
            "papers": ["P3", "P6"],
        },
        {
            "family_id": "CF4-REP-08",
            "quantity": "PHY-07 varying-radius design rank & calibrated bulk-H axis correlation diagonal",
            "legacy_vizier_value": (
                f"12 (calibrated bulk-H ICRS diag corr: "
                f"[{', '.join(f'{x:.4f}' for x in viz_corr_diag)}])"
            ),
            "canonical_edd_value": (
                f"{phy07_rank} (calibrated bulk-H ICRS diag corr: "
                f"[{', '.join(f'{x:.4f}' for x in edd_corr_diag)}]; structural geometry preserved)"
            ),
            "canonical_source": (
                "R158_CF4_EDD_RELEASE_20261201/ROUTES/PHY01_PHY07.json; "
                "R158_CF4_EDD_RELEASE_20261201/JOINT/CF4_BULK_HDIPOLE_JOINT.json"
            ),
            "papers": ["P3", "P6"],
        },
    ]


def reconcile_r54_r94_directories() -> tuple[list[dict], dict]:
    p7 = json.loads((R159_DIR / "P7_IMPACT_INVENTORY.json").read_text())
    entries = []
    counts = {
        "direct_vizier_35970_superseded": 0,
        "method_genealogy_diagnostic_only": 0,
        "unaffected_non_cf4": 0,
    }

    for row in p7["r54_to_r94_directories"]:
        dname = row["dir"]
        dpath = PROGRAM / dname
        exists = dpath.is_dir()
        impact = row["impact"]
        reason = row.get("reason", "")

        if impact == "값이 바뀜":
            if "R87" in dname or "genealogy" in reason.lower():
                cls = "method_genealogy_diagnostic_only"
                action = "RETAIN_ARCHIVAL_GENEALOGY_DIAGNOSTIC_ONLY_DO_NOT_CITE_VIZIER_FIT"
                repl = ["CF4-REP-01", "CF4-REP-05"]
            else:
                cls = "direct_vizier_35970_superseded"
                action = "SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS"
                repl = ["CF4-REP-01", "CF4-REP-02", "CF4-REP-03", "CF4-REP-04", "CF4-REP-05", "CF4-REP-07"]
        else:
            # Verify on-disk whether any file inside mentions selected_source_observables.npz or 35970
            mentions_vizier = False
            if exists:
                for p in dpath.rglob("*"):
                    if p.is_file() and p.suffix.lower() in (".json", ".md", ".txt", ".py") and p.stat().st_size < 2_000_000:
                        txt = p.read_text(errors="ignore")
                        if "selected_source_observables.npz" in txt or "35970" in txt or "35,970" in txt:
                            mentions_vizier = True
                            break
            if mentions_vizier:
                cls = "method_genealogy_diagnostic_only"
                action = "AUDIT_METADATA_POINTER_ONLY_USE_EDD_FOR_NUMBERS"
                repl = ["CF4-REP-01"]
            else:
                cls = "unaffected_non_cf4"
                action = "UNAFFECTED_BY_VIZIER_CF4_BUG"
                repl = []

        counts[cls] += 1
        entries.append(
            {
                "directory": dname,
                "exists_on_disk": exists,
                "r159_p7_impact": impact,
                "reconciliation_class": cls,
                "citation_policy": action,
                "replacement_families": repl,
            }
        )
    return entries, counts


def audit_manuscript_quarantine() -> dict:
    tex_files = sorted(MANUSCRIPT_DIR.glob("*.tex"))
    main_tex = (MANUSCRIPT_DIR / "main.tex").read_text()
    quarantine_present = (
        f"\\ifcsname {QUARANTINE_MACRO}\\endcsname" in main_tex
    )

    per_file = []
    unquarantined_violations = []
    for tf in tex_files:
        txt = tf.read_text(errors="ignore")
        hits = {}
        for tok in FORBIDDEN_UNQUARANTINED_TOKENS:
            matches = [
                i + 1
                for i, line in enumerate(txt.splitlines())
                if tok in line and not line.lstrip().startswith("%")
            ]
            if matches:
                hits[tok] = matches
                unquarantined_violations.append({"file": tf.name, "token": tok, "lines": matches})
        per_file.append(
            {
                "file": f"docs/manuscript/{tf.name}",
                "sha256": sha256_file(tf),
                "bytes": tf.stat().st_size,
                "uncommented_vizier_cf4_token_hits": hits,
            }
        )

    return {
        "manuscript_tex_count": len(tex_files),
        "quarantine_macro": QUARANTINE_MACRO,
        "quarantine_guard_intact_in_main_tex": quarantine_present,
        "unquarantined_vizier_35970_violations": unquarantined_violations,
        "zero_unquarantined_vizier_35970_numbers": len(unquarantined_violations) == 0,
        "files": per_file,
    }


def build_reconciliation() -> dict:
    replacements = extract_canonical_edd_replacements()
    dirs, counts = reconcile_r54_r94_directories()
    ms = audit_manuscript_quarantine()
    return {
        "schema": "htt.r163.cf4-r54-r94-reconciliation/1",
        "policy": (
            "Historical R54-R94 directories are preserved verbatim as immutable provenance records. "
            "All quantitative CF4 group distance/redshift claims for P1, P3, and P6 must cite the "
            "post-EDD canonical artifacts (release edd_20261201, 35,932 groups via scripts/cf4_release.py) "
            "in R158, R160, R161, R162, and R163."
        ),
        "inputs_sha256": {
            "r159_p7_impact_inventory": sha256_file(R159_DIR / "P7_IMPACT_INVENTORY.json"),
            "r158_cf4_p1_results": sha256_file(R158_DIR / "CORE/CF4_P1_RESULTS.json"),
            "r160_verify": sha256_file(R160_DIR / "VERIFY.json"),
            "r162_edd_p1_selection": sha256_file(R162_DIR / "EDD_P1_SELECTION.json"),
            "r162_cf4_thresholds": sha256_file(R162_DIR / "CF4_CORRELATION_THRESHOLDS.json"),
        },
        "r54_to_r94_total_directories": len(dirs),
        "reconciliation_counts": counts,
        "canonical_edd_replacements": replacements,
        "manuscript_quarantine_audit": ms,
        "r54_to_r94_directories": dirs,
    }


def render_markdown(data: dict) -> str:
    cnt = data["reconciliation_counts"]
    ms = data["manuscript_quarantine_audit"]
    lines = [
        "# R54–R94 Historical CF4 VizieR → EDD Reconciliation & Manuscript Quarantine Audit",
        "",
        "Historical R54–R94 directories remain unmodified on disk as provenance archives. Every "
        "CF4 distance/redshift quantity computed on VizieR `J/ApJ/944/94` (`35,970` groups, "
        "inverted SDSS Fundamental Plane sign and `z/4`-low group redshifts) is mapped below to "
        "its canonical post-EDD (`edd_20261201`, `35,932` groups) replacement artifact.",
        "",
        "## Summary Counts",
        "",
        f"- Audited historical R54–R94 directories: `{data['r54_to_r94_total_directories']}` "
        f"(`{cnt['direct_vizier_35970_superseded']}` direct VizieR-superseded, "
        f"`{cnt['method_genealogy_diagnostic_only']}` genealogy/metadata-diagnostic only, "
        f"`{cnt['unaffected_non_cf4']}` unaffected non-CF4).",
        f"- Active manuscript TeX files (`docs/manuscript/*.tex`): `{ms['manuscript_tex_count']}` files; "
        f"`{ms['quarantine_macro']}` guard intact in `main.tex`: `{ms['quarantine_guard_intact_in_main_tex']}`; "
        f"unquarantined VizieR `35,970` violations: `{len(ms['unquarantined_vizier_35970_violations'])}`.",
        "",
        "## Canonical VizieR → EDD Replacement Table (`P1`, `P3`, `P6`)",
        "",
        "| ID | Quantity | Legacy VizieR (`35,970`) | Canonical Post-EDD (`35,932`) | Authoritative Artifact |",
        "|---|---|---|---|---|",
    ]
    for r in data["canonical_edd_replacements"]:
        lines.append(
            f"| `{r['family_id']}` | {r['quantity']} | {r['legacy_vizier_value']} "
            f"| {r['canonical_edd_value']} | `{r['canonical_source']}` |"
        )

    lines += [
        "",
        "## Directory-Level Disposition (`R54`–`R94`)",
        "",
        "| Directory | Classification | Citation Policy |",
        "|---|---|---|",
    ]
    for d in data["r54_to_r94_directories"]:
        lines.append(
            f"| `{d['directory']}` | `{d['reconciliation_class']}` | `{d['citation_policy']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-json", type=Path, default=R163_DIR / "CF4_R54_R94_RECONCILIATION.json")
    p.add_argument("--out-md", type=Path, default=R163_DIR / "CF4_R54_R94_RECONCILIATION.md")
    args = p.parse_args(argv)

    data = build_reconciliation()
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(data))
    print(
        f"Wrote {args.out_json} and {args.out_md}: "
        f"{data['r54_to_r94_total_directories']} dirs reconciled, "
        f"manuscript violations={len(data['manuscript_quarantine_audit']['unquarantined_vizier_35970_violations'])}"
    )


if __name__ == "__main__":
    main()
