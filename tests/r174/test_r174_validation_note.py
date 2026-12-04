"""Verify programmatic table equality, LaTeX/citation closure, claim boundaries, and immutability seals for R174."""
from __future__ import annotations

import json
import re
from pathlib import Path

from scripts.r174.build_validation_note import (
    DEFAULT_OUT as R174_DIR,
    R172_DIR,
    R173_DIR,
    ROOT,
    fmt_num,
    sha256_file,
)


def _strip_tex_num(cell: str) -> float:
    cleaned = cell.replace("$+$", "+").replace("$-$", "-").replace(",", "").replace("\\%", "").strip()
    return float(cleaned)


def test_class_tables_match_frozen_r173_json_exactly():
    """Verify exact numerical equality between frozen R173 JSONs, EXTRACTED_TABLES.json, and rendered .tex tables."""
    res = json.loads((R173_DIR / "R173_RESULTS.json").read_text())
    fup = json.loads((R173_DIR / "R173_FOLLOWUP_RESULTS.json").read_text())
    itc = json.loads((R173_DIR / "INDEPENDENT_THEORY_CHECKS.json").read_text())
    ext = json.loads((R174_DIR / "EXTRACTED_TABLES.json").read_text())

    # 1. Data genealogy (all 10 CLASS DR1 input products)
    t1 = ext["tables"]["tab_class_data_genealogy"]
    assert t1["valid_map_pixels"] == res["valid_map_pixels"] == 144748
    assert t1["primary_pixels"] == res["results"]["s3d3_RA4"]["pixels"] == 121827
    assert t1["calibration_proxy_pixels"] == res["calibration_footprint_pixels"] == 2867
    assert t1["calibration_proxy_primary_overlap"] == 0
    assert t1["noise_realizations"] == 200
    assert len(t1["rows"]) == len(res["provenance"]) == 10
    t1_tex = (R174_DIR / "tables/tab_class_data_genealogy.tex").read_text()
    for row, prov in zip(t1["rows"], res["provenance"]):
        assert row["sha256"] == prov["sha256"]
        assert row["bytes"] == prov["bytes"]
        assert row["sha256_prefix12"] in t1_tex
        assert f"{row['bytes']:,}" in t1_tex

    # 2. Native primary 14-model comparison
    t2 = ext["tables"]["tab_class_primary_models"]
    np_models = fup["results"]["native_primary"]["models"]
    t2_tex = (R174_DIR / "tables/tab_class_primary_models.tex").read_text()
    assert len(t2["rows"]) == 14
    for row in t2["rows"]:
        mv = np_models[row["model"]]
        assert row["observed_mse"] == mv["observed_mse"]
        assert row["latent_prediction_risk_estimate"] == mv["latent_prediction_risk_estimate"]
        assert row["noiseless_training_mismatch_estimate"] == mv["noiseless_training_mismatch_estimate"]
        assert row["training_prediction_variance"] == mv["training_prediction_variance"]
        assert row["delta_risk_vs_fixed_Q"] == mv["comparisons"]["fixed_Q"]["latent_prediction_risk_delta"]
        assert fmt_num(mv["observed_mse"], 6) in t2_tex
        assert fmt_num(mv["latent_prediction_risk_estimate"], 6) in t2_tex
        assert fmt_num(mv["noiseless_training_mismatch_estimate"], 6) in t2_tex

    # 3. Four-setting extra-channel ablation (gain_all - fit_K_D)
    t4 = ext["tables"]["tab_class_kd_ablation"]["rows"]
    t4_tex = (R174_DIR / "tables/tab_class_kd_ablation.tex").read_text()
    assert len(t4) == 4
    expected_deltas = {
        "native_primary": -0.075265,
        "native_matched_core": -0.057450,
        "additional_3.0deg": -0.013247,
        "additional_5.0deg": -0.004241,
    }
    for row in t4:
        sv = fup["results"][row["setting"]]
        mkd = sv["models"]["fit_K_D"]
        mall = sv["models"]["gain_all"]
        cmp = mall["comparisons"]["fit_K_D"]
        assert row["delta_risk_all_minus_fitKD"] == cmp["latent_prediction_risk_delta"]
        assert abs(row["delta_risk_all_minus_fitKD"] - expected_deltas[row["setting"]]) < 1e-6
        rel_pct = (mkd["observed_mse"] - mall["observed_mse"]) / mkd["observed_mse"] * 100.0
        assert abs(row["raw_mse_reduction_pct"] - rel_pct) < 1e-12
        assert fmt_num(cmp["latent_prediction_risk_delta"], 6, signed=True) in t4_tex
        assert f"{rel_pct:.3f}\\%" in t4_tex
        assert fmt_num(cmp["plugin_delta_sd"], 6) in t4_tex

    # 4. Support/scale matrix matches R173_RESULTS and R173_FOLLOWUP_RESULTS
    t3 = ext["tables"]["tab_class_support_and_scale"]
    t3_tex = (R174_DIR / "tables/tab_class_support_and_scale.tex").read_text()
    for row in t3["panel_a_followup"]:
        sv = fup["results"][row["setting"]]
        for mk, val in row["risks"].items():
            assert val == sv["models"][mk]["latent_prediction_risk_estimate"]
            assert fmt_num(val, 6) in t3_tex
    for row in t3["panel_b_initial"]:
        cv = res["results"][row["config"]]
        for mk, val in row["risks"].items():
            assert val == cv["models"][mk]["latent_prediction_risk_estimate"]
            assert fmt_num(val, 6) in t3_tex

    # 5. Synthetic checks & independent QR audit receipts
    t5_tex = (R174_DIR / "tables/tab_class_verification_audit.tex").read_text()
    assert fmt_num(itc["eiv_empirical_slope"], 6) in t5_tex
    assert "000--002" in t5_tex


def test_gaia_tables_match_frozen_r173_json_and_preserve_16d_and_32_flags():
    """Verify exact Gaia-NVSS table equality, 32 optimizer_success==False flags, and full 16D VSH vectors."""
    ge = json.loads((R173_DIR / "GAIA_ENTROPY_RESULTS.json").read_text())
    gs = json.loads((R173_DIR / "GAIA_SCALAR_RESULTS.json").read_text())
    ext = json.loads((R174_DIR / "EXTRACTED_TABLES.json").read_text())

    gs_tab = ext["tables"]["tab_gaia_summary"]
    assert gs_tab["matches_by_radius_arcsec"] == {"3": 10175, "5": 11456, "10": 12679}
    assert gs_tab["nonsparse_cells"] == 158
    assert gs_tab["sparse_cells_excluded"] == 18
    assert gs_tab["patches_retained"] == 42
    assert gs_tab["optimizer_termination_false_count"] == 32
    assert gs_tab["max_moment_residual"] < 1e-7
    assert gs_tab["scalar_replay_max_gls_diff_uasyr"] == 0.0
    assert gs_tab["weights_float64_sha256"] == gs["entropy_replay"]["weights_float64_sha256"]

    v16 = ext["tables"]["tab_gaia_16d_vectors"]
    v16_tex = (R174_DIR / "tables/tab_gaia_16d_vectors.tex").read_text()
    assert len(v16["rows"]) == 16
    for idx, row in enumerate(v16["rows"]):
        assert row["gls_delta_uasyr"] == ge["delta_uasyr"][idx]
        assert row["gls_jk_sd_uasyr"] == ge["delta_spatial_jk_sd_uasyr"][idx]
        assert row["scalar_delta_uasyr"] == gs["delta_uasyr"][idx]
        assert row["scalar_jk_sd_uasyr"] == gs["delta_spatial_jk_sd_uasyr"][idx]
        assert fmt_num(ge["delta_uasyr"][idx], 6, signed=True) in v16_tex
        assert fmt_num(gs["delta_uasyr"][idx], 6, signed=True) in v16_tex

    assert abs(v16["gls_Q"]["dipole6"] - 6.952139623161729) < 1e-12
    assert abs(v16["gls_Q"]["all16"] - 22.96416271175013) < 1e-12
    assert abs(v16["scalar_Q"]["dipole6"] - 3.2856286898445086) < 1e-12
    assert abs(v16["scalar_Q"]["all16"] - 24.046031161914385) < 1e-12


def test_latex_citations_labels_inputs_and_clean_pdf_build():
    """Verify every citation/reference/input resolves and both compiled PDFs pass clean build audit."""
    audit = json.loads((R174_DIR / "BUILD_AUDIT.json").read_text())
    assert audit["environment_blocker"] is None

    for stem in ("class_validation_note", "gaia_portfolio_supplement"):
        tex = (R174_DIR / f"{stem}.tex").read_text()
        doc = audit["documents"][stem]
        assert doc["exit_code"] == 0
        assert doc["pdf_exists"] is True
        assert doc["pdf_valid_header"] is True
        assert doc["pages"] is not None and doc["pages"] >= 2
        assert doc["undefined_citations"] == []
        assert doc["undefined_references"] == []
        assert doc["missing_files"] == []
        assert doc["severe_overfull_ge_5pt"] == [], f"Overfull boxes in {stem}: {doc['severe_overfull_ge_5pt']}"

        # Every \input{...} file exists
        for rel in re.findall(r"\\input\{([^}]+)\}", tex):
            assert (R174_DIR / rel).is_file(), f"Missing \\input file {rel} in {stem}.tex"

        # Every \ref / \eqref target has a matching \label
        labels = set(re.findall(r"\\label\{([^}]+)\}", tex))
        refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", tex))
        assert refs <= labels, f"Unresolved labels in {stem}.tex: {refs - labels}"

        # Every citation key has a matching \bibitem
        bibkeys = set(re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", tex))
        cited: set[str] = set()
        for group in re.findall(r"\\cite[a-zA-Z]*(?:\[[^\]]*\])*\{([^}]+)\}", tex):
            for k in group.split(","):
                cited.add(k.strip())
        assert cited <= bibkeys, f"Undefined citations in {stem}.tex: {cited - bibkeys}"

        # No stray LaTeX build intermediates left in package directory
        for ext in (".aux", ".log", ".out", ".fls", ".fdb_latexmk", ".bbl", ".blg"):
            assert not (R174_DIR / f"{stem}{ext}").exists()


def test_claim_ceiling_separation_and_blocker_discipline():
    """Enforce claim ceiling, zero downloads, CLASS/Gaia separation, and per-claim BLOCKED_INPUT rules."""
    dec = json.loads((R174_DIR / "DECISION_AND_BLOCKERS.json").read_text())
    assert dec["scientific_novelty_significance"] == "not_established"
    assert dec["new_observational_downloads"] == 0
    assert dec["eligible_new_scientific_question_identified"] is False
    assert dec["impossibility_of_all_local_research_claimed"] is False
    assert dec["cross_probe_q_combination_performed"] is False
    assert dec["r172_cf4_sn_disposition_preserved"] is True
    assert dec["r173_class_disposition_preserved"] is True

    expected_blockers = {
        "class_physical_sed_curvature_or_instrument_heldout_validation",
        "class_quijote_joint_map_response_likelihood",
        "act_dr6_lensing_lss_cosmological_cross_transfer",
        "gaia_nvss_physical_frame_or_causal_radio_astrometry_inference",
        "cf4_sn_physical_forward_selection_and_joint_likelihood",
    }
    assert set(dec["blocked_inputs_by_claim"].keys()) == expected_blockers
    for bkey, entry in dec["blocked_inputs_by_claim"].items():
        assert entry["status"] == "BLOCKED_INPUT", f"Missing BLOCKED_INPUT on {bkey}"

    class_tex = (R174_DIR / "class_validation_note.tex").read_text()
    gaia_tex = (R174_DIR / "gaia_portfolio_supplement.tex").read_text()
    assert "not\\_established" in class_tex
    assert "regression shrinkage" in class_tex.lower()
    assert "200" in class_tex and "000--002" in class_tex
    assert "no qualifying counterpart" in gaia_tex.lower()
    assert "32" in gaia_tex and "optimizer\\_success=False" in gaia_tex


def test_immutability_seals_r173_r172_r78_pr_backlog_and_15_dirty_files():
    """Verify R173 (60 files), R172 (20 files), R78 DAG, both PR backlogs, and all 15 dirty files are byte-identical."""
    r173_man = json.loads((R173_DIR / "MANIFEST.json").read_text())
    assert len(r173_man["files"]) == 60
    for entry in r173_man["files"]:
        p = ROOT / entry["path"]
        assert p.is_file(), f"Missing R173 file: {entry['path']}"
        assert p.stat().st_size == entry["bytes"]
        assert sha256_file(p) == entry["sha256"], f"R173 file mutated: {entry['path']}"

    r172_man = json.loads((R172_DIR / "MANIFEST.json").read_text())
    assert len(r172_man["files"]) == 20
    for rel, info in r172_man["files"].items():
        p = ROOT / rel
        assert p.is_file(), f"Missing R172 file: {rel}"
        assert p.stat().st_size == info["bytes"]
        assert sha256_file(p) == info["sha256"], f"R172 file mutated: {rel}"

    r173_base = json.loads((R173_DIR / "BASELINE.json").read_text())
    assert len(r173_base["dirty_tracked"]) == 15
    for item in r173_base["dirty_tracked"]:
        p = ROOT / item["path"]
        if item["sha256"] is None:
            assert not p.exists(), f"Deleted dirty file reappeared: {item['path']}"
        else:
            assert sha256_file(p) == item["sha256"], f"Dirty tracked file mutated: {item['path']}"

    for rel, exp_sha in r173_base["protected_hashes"].items():
        assert sha256_file(ROOT / rel) == exp_sha, f"Protected file mutated: {rel}"
