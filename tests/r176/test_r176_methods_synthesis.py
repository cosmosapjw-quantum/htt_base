"""End-to-end verification tests for the R176 R32-R175 methods synthesis."""
from __future__ import annotations

import ast
import csv
import json
import re
from pathlib import Path

import numpy as np
import pytest

from scripts.r176.build_synthesis_manuscript import (
    EXPECTED_R32_MAIN_SHA256,
    PROTECTED_SHA256,
    R32_DIR,
    R175_DIR,
    R176_DIR,
    REPO_ROOT,
    sha256_file,
    verify_baseline_and_preservation,
    verify_numerical_witnesses,
)


def test_preservation_of_r32_r175_dirty_untracked_and_protected() -> None:
    report = verify_baseline_and_preservation(REPO_ROOT)
    assert report["result"] == "PASS"
    assert report["r32_original_main_tex_sha256"] == EXPECTED_R32_MAIN_SHA256
    assert report["r175_manifest_entries_verified"] == 60
    assert report["r175_manifest_mismatches"] == 0
    assert report["dirty_tracked_count"] == 15
    assert report["preexisting_untracked_status_entries"] == 323
    assert report["preexisting_untracked_status_unchanged"] is True
    for rel_path, expected_sha in PROTECTED_SHA256.items():
        assert sha256_file(REPO_ROOT / rel_path) == expected_sha


def test_no_r165_r174_imports_and_no_raw_fits_reads() -> None:
    src_path = REPO_ROOT / "scripts/r176/build_synthesis_manuscript.py"
    src_text = src_path.read_text()
    tree = ast.parse(src_text)
    forbidden_modules = {f"r{k}" for k in range(165, 175)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = set(alias.name.split("."))
                assert not (parts & forbidden_modules), f"Forbidden import {alias.name}"
                assert "astropy" not in parts and "healpy" not in parts
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            parts = set(mod.split("."))
            assert not (parts & forbidden_modules), f"Forbidden import from {mod}"
            assert "astropy" not in parts and "healpy" not in parts
    assert "/mnt/extdrive" not in src_text
    assert ".fits" not in src_text.lower()


def test_live_numerical_witnesses_and_counterexamples() -> None:
    w = verify_numerical_witnesses()
    assert w["witness_per_row_reject"]["rejected"] is True
    assert w["witness_centered_visible"]["abs_error"] < 1e-12
    assert w["witness_centered_radius_lower"]["abs_error"] < 1e-12
    assert w["counterexample_3x3_pairwise"]["feasible"] is False
    assert np.isclose(min(w["counterexample_3x3_pairwise"]["eigenvalues"]), -0.5, atol=1e-12)
    assert w["counterexample_5x5_rank5"]["feasible"] is False
    assert w["counterexample_5x5_rank5"]["positive_rank"] == 5
    assert w["sharp_kappa_witness"]["abs_error"] < 1e-14


def test_extracted_tables_match_frozen_r32_and_r175_sources() -> None:
    ext = json.loads((R176_DIR / "EXTRACTED_TABLES.json").read_text())
    r32_sum = json.loads((R32_DIR / "report/generated/summary.json").read_text())
    map_res = json.loads((R175_DIR / "MAP_RESULTS.json").read_text())
    joint_ref = json.loads((R175_DIR / "JOINT_REFINEMENT.json").read_text())
    op_diag = json.loads((R175_DIR / "OPERATOR_DIAGNOSIS.json").read_text())
    paired = json.loads((R175_DIR / "PAIRED_RESPONSE.json").read_text())
    wmap_eq = json.loads((R175_DIR / "WMAP_MASK_FIELD_EQUIVALENCE.json").read_text())

    # R32 optical selected rows exact match
    assert ext["r32_optical_selected_rows"] == r32_sum["selected_rows"]

    # Primary n64_L5_intersection numbers exact parity
    p0 = ext["primary_n64_L5"]
    jr_p0 = joint_ref["variants"]["n64_L5_intersection"]
    bnd_p0 = joint_ref["summary_only_scatter_bounds"]["n64_L5_intersection"]
    assert p0["fit"]["pixels"] == 27117
    assert np.isclose(p0["fit"]["fsky"], 0.55169677734375, rtol=0, atol=1e-15)
    assert np.isclose(p0["equal_product5"]["total"], 4.307077748506865, rtol=0, atol=1e-12)
    assert np.isclose(p0["equal_product5"]["visible"], 3.1433800315344396, rtol=0, atol=1e-12)
    assert np.isclose(p0["equal_product5"]["hidden"], 1.1636977169724234, rtol=0, atol=1e-12)
    assert np.isclose(p0["equal_product5"]["hidden_fraction"], 0.27018265861948804, rtol=0, atol=1e-12)
    assert np.isclose(p0["Planck4_only"]["hidden_fraction"], 0.3614396243144411, rtol=0, atol=1e-12)
    assert np.isclose(p0["equal_mission_weights"]["hidden_fraction"], 0.26036461129137445, rtol=0, atol=1e-12)
    assert np.isclose(p0["anova"]["total"]["between_missions_share"], 0.8381062566888958, rtol=0, atol=1e-12)
    assert np.allclose(p0["summary_only_bounds"]["hidden_scatter_bounds"], bnd_p0["hidden_scatter_bounds"], rtol=0, atol=1e-12)
    assert np.allclose(p0["summary_only_bounds"]["hidden_fraction_bounds"], [0.03281688, 0.98862883], rtol=0, atol=1e-7)
    assert np.isclose(p0["equal_product5"]["hidden_fraction"], jr_p0["equal_product5"]["hidden_fraction"], rtol=0, atol=1e-15)

    # All 5 common-Q anchors satisfy |f_hid(Q_a) - f_hid(SMICA)| <= d(Q_a, SMICA)
    f_smica = p0["all_references"]["SMICA"]["hidden_fraction"]
    for name, ref in p0["all_references"].items():
        assert np.isclose(ref["hidden_fraction"], map_res["n64_L5_intersection"]["all_references"][name]["hidden_fraction"], rtol=0, atol=1e-15)
        assert abs(ref["hidden_fraction"] - f_smica) <= ref["reference_distance_from_SMICA"] + 1e-14

    # Crossed 3x3 Q/O matrix and projector distances
    oc = ext["operator_controls"]
    assert oc["masked_cross_grid"] == op_diag["masked_cross_grid"]
    assert np.allclose(oc["native_n64_L5_L8_L12"], [0.27018266, 0.64270779, 0.05174502], rtol=0, atol=1e-7)
    assert np.allclose(oc["matched_n128_fixed_n64_L5_L8_L12"], [0.27303955, 0.63765251, 0.05088459], rtol=0, atol=1e-7)
    assert np.isclose(oc["native_n128_L5_L8_L12"][2], 0.3638315174911681, rtol=0, atol=1e-12)
    assert np.isclose(oc["l12_grid_change_fixed_support"], -0.00086043415696498, rtol=0, atol=1e-12)
    assert np.isclose(oc["l12_support_change_fixed_n128"], 0.31294693173788205, rtol=0, atol=1e-12)
    assert np.isclose(oc["n128_L5_full_hidden_fraction"], 0.4248187240072085, rtol=0, atol=1e-12)
    assert np.isclose(oc["n128_L8_full_hidden_fraction"], 0.42481830674073046, rtol=0, atol=1e-12)

    # BipoSH odd-L channel baseline and WMAP equivalence
    assert len(ext["biposh_channels"]) == 5
    for ch in ext["biposh_channels"]:
        assert ch["ranks_L1_L3_L5"] == [3, 6, 7]
        assert ch["rank_L1plusL3"] == 6
        assert 1.76 <= ch["L5_condition"] <= 1.82
        assert ch["L5_reconstruction_relative_error"] <= 3.16e-15
    assert ext["wmap_mask_equivalence"] == wmap_eq
    assert wmap_eq["differing_pixels"] == 0
    assert wmap_eq["shape"] == [3145728]

    # Separate historical FFP300 and Haar 4/7 benchmark
    ffp = ext["paired_ffp300"]
    assert ffp["pair_count"] == 300
    assert np.isclose(ffp["delta_O_norm_microK"]["mean"], paired["delta_O_norm_microK"]["mean"], rtol=0, atol=1e-15)
    assert np.isclose(ffp["fixed_observed_Q_hidden_fraction"]["mean"], 0.606581631549519, rtol=0, atol=1e-12)
    assert np.isclose(ffp["clean_realization_Q_hidden_fraction"]["mean"], 0.5710358438826516, rtol=0, atol=1e-12)
    assert np.isclose(ffp["noisy_realization_Q_hidden_fraction"]["mean"], 0.5707635204271575, rtol=0, atol=1e-12)
    assert np.isclose(ffp["endogenous_Q_fraction_change"]["quantiles"][0], -0.00899229617833093, rtol=0, atol=1e-12)
    assert np.isclose(ffp["endogenous_Q_fraction_change"]["quantiles"][2], 0.010520454225858554, rtol=0, atol=1e-12)
    rb = p0["rotation_benchmark"]
    assert np.isclose(rb["exact_Haar_mean"], 4.0 / 7.0, rtol=0, atol=1e-15)
    assert np.isclose(rb["mean"], 0.5770505696625154, rtol=0, atol=1e-12)

    # Ten pairs CSV parity
    with (R175_DIR / "PAIR_RESULTS.csv").open(newline="") as fh:
        expected_pairs = list(csv.DictReader(fh))
    assert ext["ten_pairs"] == expected_pairs


def test_manuscript_structure_citations_figures_and_claim_ceilings() -> None:
    tex = (R176_DIR / "main.tex").read_text()
    bib = (R176_DIR / "references.bib").read_text()

    # Exact 8 sections present
    sections = re.findall(r"\\section\{", tex)
    assert len(sections) == 8

    # All 7 programmatic tables and 5 figures referenced and exist on disk
    tables = re.findall(r"\\input\{(tables/[^}]+)\}", tex)
    assert len(tables) == 7
    for t in tables:
        assert (R176_DIR / t).exists(), f"Missing table file {t}"
    figs = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{(figures/[^}]+)\}", tex)
    assert len(figs) == 5
    for f in figs:
        assert (R176_DIR / f).exists(), f"Missing figure file {f}"

    # Every citation key in main.tex exists in references.bib
    bib_keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    cited_keys: set[str] = set()
    for group in re.findall(r"\\cite\{([^}]+)\}", tex):
        for k in group.split(","):
            cited_keys.add(k.strip())
    assert cited_keys
    assert cited_keys <= bib_keys, f"Undefined bib keys: {cited_keys - bib_keys}"

    # Mandatory scientific/claim boundaries present in manuscript text
    for required_token in (
        "BLOCKED\\_INPUT",
        "not\\_established",
        "unresolved",
        "deterministic identified set",
        "non-transportable",
        "cutoff robustness fails",
        "6/35",
        "5/3",
    ):
        assert required_token in tex, f"Missing required manuscript token: {required_token}"

    # Compiled PDF & audit clean
    pdf = R176_DIR / "main.pdf"
    assert pdf.exists() and pdf.read_bytes()[:5] == b"%PDF-"
    audit = json.loads((R176_DIR / "BUILD_AUDIT.json").read_text())
    assert audit["clean_pass"] is True
    assert audit["latex_error_count"] == 0
    assert audit["undefined_references"] == []
    assert audit["undefined_citations"] == []
    assert audit["multiply_defined_labels"] == []
    assert audit["max_overfull_hbox_pt"] < 5.0
    assert (R176_DIR / "COMPILE_LOG.txt").exists()


def test_r176_manifest_integrity() -> None:
    manifest_path = R176_DIR / "MANIFEST.json"
    assert manifest_path.exists()
    m = json.loads(manifest_path.read_text())
    assert m["self_hash_excluded"] is True
    assert m["r32_original_main_tex_sha256"] == EXPECTED_R32_MAIN_SHA256
    files = m["files"]
    assert len(files) >= 20
    for rel, meta in files.items():
        fp = REPO_ROOT / rel
        assert fp.exists(), f"Manifest file missing: {rel}"
        assert fp.stat().st_size == meta["bytes"], f"Byte mismatch: {rel}"
        assert sha256_file(fp) == meta["sha256"], f"SHA mismatch: {rel}"
