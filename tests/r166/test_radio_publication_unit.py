"""Tests for R166 post-R165 narrow radio publication unit & local provenance audit."""
from __future__ import annotations

import csv
import json
import math
import re
import subprocess
from pathlib import Path

import pytest

from scripts.r166.build_radio_publication_unit import resolve_pointer, sha256_file

REPO = Path("/home/cosmosapjw/Dropbox/bianchi/htt_base")
R165_DIR = (
    REPO
    / "docs/research_program/observational_publication_20261015"
    / "R165_JOINT_OBSERVATIONAL_CLOSURE_20261203"
)
R166_DIR = (
    REPO
    / "docs/research_program/observational_publication_20261015"
    / "R166_RADIO_PUBLICATION_UNIT_20261203"
)
R78_DAG = (
    REPO
    / "docs/research_program/observational_publication_20261015"
    / "R78_UNIFIED_SCIENCE_DAG_20261119"
    / "INTEGRATED_DAG.json"
)
STATE_JSON = Path("/home/cosmosapjw/htt_r165_session_20261203/STATE.json")

EXPECTED_R165_FINAL_COMMIT = "8860fab06b761037af2a870631ff37d0aa5165d3"
EXPECTED_R165_RUN_MANIFEST_SHA = "48a6c1bdc4be5b213aaf15586f61188ded22d8511acb3260d8a22dccc1d2bd33"
EXPECTED_R165_CLOSEOUT_SHA = "acee85c2dcbecb963a5de6a27e5841e03c1a3ce68933c0045f8ff9a98d0b8cf6"
EXPECTED_CAMB_NPZ_SHA = "5068d3c84e513c6b2a994c94545643c4a43bf00e8eb2b0c75f0c0f80a78f9a30"
EXPECTED_R78_DAG_SHA = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"


@pytest.fixture(scope="module")
def pub_json() -> dict:
    return json.loads((R166_DIR / "PUBLICATION_TABLES_AND_PROVENANCE.json").read_text())


@pytest.fixture(scope="module")
def fig_manifest() -> dict:
    return json.loads((R166_DIR / "FIGURE_MANIFEST.json").read_text())


@pytest.fixture(scope="module")
def prov_ledger() -> dict:
    return json.loads((R166_DIR / "LOCAL_PROVENANCE_LEDGER.json").read_text())


def _values_match(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, (int, float)):
        return math.isclose(a, float(b), rel_tol=0.0, abs_tol=1e-15)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_values_match(x, y) for x, y in zip(a, b))
    return a == b


def _count_unescaped_pipes(line: str) -> int:
    # Count '|' not preceded by a backslash
    return len(re.findall(r"(?<!\\)\|", line))


def test_every_headline_traceability_pointer_matches_sealed_r165(pub_json: dict) -> None:
    entries = pub_json["headline_traceability"]
    assert len(entries) >= 30
    cache: dict[str, dict] = {}
    by_id = {e["id"]: e for e in entries}
    for entry in entries:
        assert entry["claim_tier"] == "C0"
        art_rel = entry["source_artifact"]
        art_path = REPO / art_rel
        assert art_path.is_file(), f"Missing artifact {art_path}"
        if art_rel not in cache:
            cache[art_rel] = json.loads(art_path.read_text())
        resolved = resolve_pointer(cache[art_rel], entry["json_pointer"])
        assert _values_match(entry["value"], resolved), (
            f"Mismatch for {entry['id']} at {art_rel}#{entry['json_pointer']}: "
            f"{entry['value']!r} != {resolved!r}"
        )

    # Verify sample_n consistency with sealed R165 JSONs
    sdss = json.loads((R165_DIR / "SDSS_PARENT.json").read_text())
    assert by_id["sdss_primary_parent_rank_all"]["sample_n"] == sdss["data"]["released_sign_all"]["n"] == 33940
    assert by_id["sdss_primary_parent_rank_inmask"]["sample_n"] == sdss["data"]["released_sign_inmask"]["n"] == 33002
    assert by_id["radio_primary_10arcsec_z_coef"]["sample_n"] == 26047
    assert by_id["radio_primary_5arcsec_z_coef"]["sample_n"] == 25962
    assert by_id["radio_trunc_accepted_fits"]["sample_n"] is None


def test_provenance_metadata_and_output_checksums(pub_json: dict, fig_manifest: dict) -> None:
    required_keys = {
        "owner",
        "claim_tier",
        "artifact_mode",
        "transfer_source",
        "null_status",
        "covariance_status",
        "allowed_use",
        "forbidden_uses",
    }
    assert required_keys.issubset(pub_json.keys())
    assert pub_json["owner"] == "obsstat"
    assert pub_json["claim_tier"] == "C0"
    assert pub_json["transfer_source"] == "empirical_proxy"
    assert pub_json["allowed_use"] and pub_json["forbidden_uses"]
    assert pub_json["r165_parent_commit"] == EXPECTED_R165_FINAL_COMMIT

    # CSV exports exist and match SHA-256 + row counts
    assert set(pub_json["csv_exports"].keys()) == {"T1", "T2", "T3", "T4", "T5", "T6"}
    for rec in pub_json["csv_exports"].values():
        p = REPO / rec["path"]
        assert p.is_file(), f"Missing CSV {p}"
        assert p.stat().st_size == rec["bytes"]
        assert sha256_file(p) == rec["sha256"]
        with p.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == rec["rows"] and len(rows) > 0

    # Summary row in T1 must NOT store pixel count in local_bytes
    t1_summary = [r for r in pub_json["tables"]["T1_data_and_provenance"] if "Common Fixed Parent" in r["catalogue"]][0]
    assert t1_summary["local_bytes"] is None
    assert "RACS-mid in [50,1000] mJy" in t1_summary["flux_standard_genealogy"]
    assert "0.8<=S_tot/S_peak<=1.3" in t1_summary["flux_standard_genealogy"]

    # Figures manifest has all 8 htt-plot-provenance keys at top level AND on all 3 figures
    assert required_keys.issubset(fig_manifest.keys())
    assert fig_manifest["owner"] == "obsstat"
    assert fig_manifest["claim_tier"] == "C0"
    assert fig_manifest["transfer_source"] == "empirical_proxy"
    assert len(fig_manifest["figures"]) == 3
    for fig in fig_manifest["figures"]:
        assert required_keys.issubset(fig.keys())
        assert fig["owner"] == "obsstat"
        assert fig["claim_tier"] == "C0"
        assert fig["transfer_source"] == "empirical_proxy"
        assert fig["allowed_use"] and fig["forbidden_uses"]
        fmts = {o["format"] for o in fig["outputs"]}
        assert fmts == {"pdf", "png"}
        for out in fig["outputs"]:
            p = REPO / out["path"]
            assert p.is_file(), f"Missing figure {p}"
            assert p.stat().st_size == out["bytes"] and out["bytes"] > 1000
            assert sha256_file(p) == out["sha256"]


def test_negative_and_unfavorable_results_preserved(pub_json: dict) -> None:
    # 1. Deterministic 200 mJy overshoot preserved on both verybright and primary parents
    t4 = pub_json["tables"]["T4_residual_family_and_deterministic_failures"]
    det = t4["deterministic_overshoot_ledger"]
    assert len(det) == 4
    for row in det:
        assert row["raw_mark_z"] > 0.0
        assert row["deterministic_corrected_mark_z"] < 0.0
        assert row["failure_category"] == "theory/physical assumption"
    r165_rad = json.loads((R165_DIR / "RADIO.json").read_text())
    r165_scat = json.loads((R165_DIR / "RADIO_COUNT_SCATTER.json").read_text())
    vb10 = [r for r in det if "verybright" in r["parent"] and "10 arcsec" in r["parent"]][0]
    pr10 = [r for r in det if "primary" in r["parent"] and "10 arcsec" in r["parent"]][0]
    assert math.isclose(
        vb10["deterministic_corrected_mark_z"],
        r165_rad["crossfit"][13]["marked_count_xyz_after_train_only_angular_correction"][2],
        abs_tol=1e-15,
    )
    assert math.isclose(
        pr10["deterministic_corrected_mark_z"],
        r165_scat["summaries"][1]["models"][1]["count_metrics"][1][
            "deterministic_train_only_angular_corrected_mark_xyz"
        ][2],
        abs_tol=1e-15,
    )

    # 2. 100 mJy equal-block (macro) degradation preserved for outer_angular under both families,
    #    and brightness interaction (p=17) degrades MSE, micro proper scores, and macro Brier vs p=14
    t3 = pub_json["tables"]["T3_heldout_flux_and_proper_scores"]
    for fam in ("empirical_CDF", "gaussian_truncated_50_1000mJy"):
        for rad in (5, 10):
            row_100 = [
                r for r in t3
                if r["residual_family"] == fam
                and r["radius_arcsec"] == rad
                and r["model"] == "outer_angular"
                and r["threshold_mJy"] == 100
            ][0]
            assert row_100["delta_brier_source_weighted"] > 0.0
            assert row_100["delta_brier_equal_block"] < 0.0
            assert row_100["delta_log_score_equal_block"] < 0.0

    for rad in (5, 10):
        for thr in (100, 200):
            r14 = [
                r for r in t3
                if r["residual_family"] == "empirical_CDF"
                and r["radius_arcsec"] == rad
                and r["model"] == "outer_angular"
                and r["threshold_mJy"] == thr
            ][0]
            r17 = [
                r for r in t3
                if r["residual_family"] == "empirical_CDF"
                and r["radius_arcsec"] == rad
                and r["model"] == "outer_angular_brightness_interaction"
                and r["threshold_mJy"] == thr
            ][0]
            assert r17["flux_mse_reduction_pct"] < r14["flux_mse_reduction_pct"]
            assert r17["delta_brier_source_weighted"] < r14["delta_brier_source_weighted"]
            assert r17["delta_log_score_source_weighted"] < r14["delta_log_score_source_weighted"]
            assert r17["delta_brier_equal_block"] < r14["delta_brier_equal_block"]

    # 3. Truncated Gaussian (500/500 accepted) worse than empirical-CDF in all 8 cells
    assert t4["truncated_solver_completion"]["total_accepted_fits"] == 500
    assert t4["truncated_solver_completion"]["total_failed_fits"] == 0
    assert len(t4["comparison_rows"]) == 8
    for row in t4["comparison_rows"]:
        assert row["trunc_worse_in_both_proper_scores"] is True
        assert row["trunc_minus_empcdf_brier"] > 0.0
        assert row["trunc_minus_empcdf_log_score"] < 0.0
        if row["threshold_mJy"] == 100:
            assert abs(row["trunc_count_bias"]) < abs(row["empcdf_count_bias"])
        else:
            assert abs(row["trunc_count_bias"]) > abs(row["empcdf_count_bias"])
    assert "cannot be causally attributed to truncation normalization alone" in t4["causal_non_separability_warning"]


def test_secondary_boundaries_and_local_provenance_ledger(prov_ledger: dict, pub_json: dict) -> None:
    seals = prov_ledger["r165_and_session_seals"]
    assert seals["r165_final_commit"] == EXPECTED_R165_FINAL_COMMIT
    assert seals["r165_final_commit_matches_expected"] is True
    assert seals["run_manifest_sha256"] == EXPECTED_R165_RUN_MANIFEST_SHA
    assert seals["closeout_sha256"] == EXPECTED_R165_CLOSEOUT_SHA
    assert seals["run_manifest_source_mismatches"] == []
    assert seals["run_manifest_artifact_mismatches"] == []
    assert seals["closeout_document_mismatches"] == []
    assert seals["camb_npz_sha256"]["disk"] == EXPECTED_CAMB_NPZ_SHA
    assert seals["camb_npz_sha256"]["all_match"] is True
    assert seals["r78_dag"]["sha256"] == EXPECTED_R78_DAG_SHA
    assert seals["r78_dag"]["node_count"] == 60
    assert seals["r78_dag"]["edge_count"] == 129
    assert seals["r78_dag"]["next_action_id"] == "SQ-CF4"

    # Re-verify current disk hashes match immutable seals
    assert sha256_file(R165_DIR / "RUN_MANIFEST.json") == EXPECTED_R165_RUN_MANIFEST_SHA
    assert sha256_file(R165_DIR / "CLOSEOUT.json") == EXPECTED_R165_CLOSEOUT_SHA
    assert sha256_file(R165_DIR / "CAMB_LINEAR_PV_COMPONENT.npz") == EXPECTED_CAMB_NPZ_SHA
    assert sha256_file(R78_DAG) == EXPECTED_R78_DAG_SHA

    # P1 local provenance checks
    cf4 = prov_ledger["cf4_pantheon_lineage_boundary"]
    assert cf4["cf4_owner_release"]["selected_groups"] == 35932
    assert cf4["cf4_owner_release"]["selected_groups_with_SNIa"] == 854
    assert cf4["cf4_owner_release"]["selected_groups_without_SNIa"] == 35078
    assert cf4["cf4_owner_release"]["geometric_host_candidates_30arcsec_500kms"] == 302
    assert cf4["pantheon_local_schema"]["contains_pgc_or_nest_column"] is False
    for tbl in cf4["edd_local_schemas"].values():
        assert tbl["contains_sn_cid_or_iau_name_column"] is False
    assert len(cf4["unresolved_local_provenance_items"]) == 3
    for u in cf4["unresolved_local_provenance_items"]:
        assert u["failure_category"] == "missing-input/provenance"
        assert u["status"] == "UNRESOLVED_IN_LOCAL_INPUTS"

    # Check Hanebeck-Horn 2003 non-novelty acknowledgment in T5
    t5 = pub_json["tables"]["T5_literature_differentiation"]
    hh = [r for r in t5 if r["citation_key"] == "hanebeck_horn_2003"][0]
    assert "isomorphic to Hanebeck & Horn (2003)" in hh["exact_differentiation_and_novelty_boundary"]


def test_prose_numeric_consistency_and_markdown_table_structure() -> None:
    rad = json.loads((R165_DIR / "RADIO.json").read_text())
    tnc = json.loads((R165_DIR / "RADIO_TRUNCATED_NUMERICAL_CHECKS.json").read_text())
    nu_L, nu_M, nu_H, nu_N = rad["frequencies_MHz"]
    w_spec = math.log(nu_M / nu_N) / math.log(nu_H / nu_L)
    max_grad = max(x["max_scaled_error"] for x in tnc["analytic_gradient"])
    max_quad = max(x["quadrature_log_abs_error"] for x in tnc["log_cdf_quadrature"])

    en_text = (R166_DIR / "RADIO_PUBLICATION_PACKAGE.md").read_text(encoding="utf-8")
    ko_text = (R166_DIR / "RESULTS_SUMMARY_KO.md").read_text(encoding="utf-8")
    assert f"{w_spec:.7f}" in en_text
    assert "-0.0376645" not in en_text
    assert f"{max_grad:.2e}" in en_text
    assert f"{max_quad:.2e}" in en_text
    assert "4.26e-11" not in en_text
    assert "+129.7 -> +18.7" in en_text and "+129.7 -> +18.7" in ko_text
    assert "+92.1 -> +206.8" in en_text and "+92.1 -> +206.8" in ko_text
    assert "+129.8" not in en_text and "+129.8" not in ko_text
    assert "+92.1 -> +206.7" not in en_text and "+206.7" not in ko_text
    assert "-9.244e-05" in en_text or "-9.244e-5" in en_text
    assert "-9.243e-5" not in en_text

    # Every Markdown table across all R166 .md files must have uniform unescaped pipe counts
    for md_path in sorted(R166_DIR.glob("*.md")):
        lines = md_path.read_text(encoding="utf-8").splitlines()
        in_table = False
        expected_pipes = 0
        for lineno, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("|") and stripped.endswith("|"):
                n_pipes = _count_unescaped_pipes(stripped)
                if not in_table:
                    in_table = True
                    expected_pipes = n_pipes
                else:
                    assert n_pipes == expected_pipes, (
                        f"Broken Markdown table column count in {md_path.name}:{lineno}: "
                        f"expected {expected_pipes} unescaped pipes, got {n_pipes}"
                    )
            else:
                in_table = False
                expected_pipes = 0


def test_claim_firewall_across_markdown_csv_and_json() -> None:
    text_files = [
        R166_DIR / "RADIO_PUBLICATION_PACKAGE.md",
        R166_DIR / "RESULTS_SUMMARY_KO.md",
        R166_DIR / "README.md",
        R166_DIR / "PUBLICATION_TABLES_AND_PROVENANCE.json",
        R166_DIR / "FIGURE_MANIFEST.json",
        *sorted((R166_DIR / "tables").glob("*.csv")),
    ]
    banned_substrings = [
        "confirmed discovery",
        "bianchi family identified",
        "native bass result",
        "proves that",
        "we proved",
        "first detection",
        "first measurement",
        "for the first time",
        "joint cross-probe p-value of",
    ]
    for path in text_files:
        text = path.read_text(encoding="utf-8")
        low = text.lower()
        for bad in banned_substrings:
            assert bad not in low, f"Banned phrase {bad!r} found in {path.name}"
        if path.suffix == ".md":
            for m in re.finditer(r"\bfirst\b", low):
                window = low[max(0, m.start() - 40) : m.end() + 40]
                assert (
                    "no unverified priority" in window
                    or "우선권 주장을 배제" in window
                ), f"Unchecked 'first' occurrence in {path.name}: {window!r}"

    en_text = (R166_DIR / "RADIO_PUBLICATION_PACKAGE.md").read_text(encoding="utf-8")
    for required_marker in [
        "0.01829766",
        "0.00351037",
        "0.4005%",
        "-0.00940",
        "-0.00299",
        "500/500",
        "Hanebeck & Horn (2003)",
        "not a Gaussian process",
        "309,644",
        "1/151",
        "56/129",
        "101/129",
        "0.98349",
    ]:
        assert required_marker in en_text, f"Missing required marker {required_marker!r} in RADIO_PUBLICATION_PACKAGE.md"


def test_preexisting_15_dirty_paths_preserved() -> None:
    if not STATE_JSON.is_file():
        pytest.skip("STATE.json not present in this environment")
    state = json.loads(STATE_JSON.read_text())
    expected_hashes = state["initial_dirty_hashes"]
    assert len(expected_hashes) == 15
    for rel, exp_hash in expected_hashes.items():
        p = REPO / rel
        got = sha256_file(p) if p.is_file() else None
        assert got == exp_hash, f"Pre-existing dirty file drifted: {rel} ({got!r} != {exp_hash!r})"
    out = subprocess.check_output(
        ["git", "-C", str(REPO), "status", "--porcelain=v1", "-uno"],
        text=True,
    )
    current_paths = {line[3:].strip() for line in out.splitlines() if line.strip()}
    assert set(expected_hashes.keys()) == current_paths, (
        f"Tracked dirty set drifted! Missing={set(expected_hashes) - current_paths}, "
        f"Extra={current_paths - set(expected_hashes)}"
    )
