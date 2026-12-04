"""Regression and provenance tests for R170: CASDA TAP metadata, 36-antenna ASKAP PAF
telemetry, curated vs unscaled RACS-mid1 decomposition, time-domain duplicates,
MeerKLASS L-band DR1, VLA FIRST 5-arcsec audit, and strict non-mutation seals.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from astropy.io import fits

from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167
from scripts.r168 import association_and_response_audit as r168
from scripts.r170 import acquire_external_radio as acq_mod
from scripts.r170 import external_anchors_and_selection_readiness as ext_mod
from scripts.r170 import run_r170 as run_mod
from scripts.r170 import tap_and_paf_response as tap_mod

REPO_ROOT = Path(__file__).resolve().parents[2]
R170_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204"
)
R169_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R169_FLAG_POLICY_IDENTIFIED_SET_20261204"
)
R168_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R168_ASSOCIATION_RESPONSE_AND_MANUSCRIPT_20261204"
)
R167_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R167_RADIO_DRAFT_AND_SELECTION_AUDIT_20261203"
)
DAG_PATH = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
)
PR_BACKLOG_PATH = REPO_ROOT / "docs/codex_handoff/pr_backlog.yaml"
EXT_ROOT = Path("/mnt/extdrive/htt_downloads/htt_r170")


def _sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def test_acquisition_manifest_and_external_seals():
    manifest_path = R170_DIR / "ACQUISITION_MANIFEST.json"
    ext_manifest_path = EXT_ROOT / "ACQUISITION_MANIFEST.json"
    assert manifest_path.is_file()
    assert ext_manifest_path.is_file()
    m = json.loads(manifest_path.read_text())
    assert m["schema"] == "htt.r170.acquisition_manifest/1"
    assert len(m["direct_downloads"]) == 15

    for item in m["direct_downloads"]:
        p = Path(item["dest"])
        assert p.is_file(), f"Missing external download: {p}"
        assert p.stat().st_size == item["bytes"]
        # Ensure nothing was stored inside git repo
        assert not str(p.resolve()).startswith(str(REPO_ROOT.resolve()))

    # Verify all 36 mid1 PAF antenna CSVs match required-data.yaml SHA-256
    req_yaml = yaml.safe_load(
        (EXT_ROOT / "code_repos/cracking-into-racs-i/required-data.yaml").read_text()
    )
    paf_dir = EXT_ROOT / "csiro_dap/RACS-mid1_PAF_temperature_series"
    expected_pafs = req_yaml["racs_mid1_paf_temperatures"]["files"]
    assert len(expected_pafs) == 36
    for entry in expected_pafs:
        fp = paf_dir / entry["filename"]
        assert fp.is_file(), f"Missing PAF CSV: {fp}"
        assert _sha256(fp) == entry["sha256"]

    # Verify raw RACS-mid1_noscale_srl.fits was NOT overwritten in place (still Jy)
    noscale_path = EXT_ROOT / "csiro_dap/RACS-mid1_noscale_srl.fits"
    expected_noscale_sha = req_yaml["racs_mid1_catalogue"]["sha256"]
    assert _sha256(noscale_path) == expected_noscale_sha
    with fits.open(noscale_path, memmap=True) as hdul:
        col_units = {c.name: c.unit for c in hdul[1].columns}
        assert col_units["Total_flux"] == "Jy"
        assert col_units["Peak_flux"] == "Jy beam-1"

    # Verify 100% CASDA TAP id match
    assert m["casda_tap_metadata"]["racs_mid_25arcsec"]["local_id_exact_matches"] == 232720
    assert m["casda_tap_metadata"]["racs_high"]["local_id_exact_matches"] == 264080

    # Verify 4 cloned repositories match recorded HEAD commits
    assert len(m["code_repositories"]) == 4
    for repo in m["code_repositories"]:
        head = subprocess.check_output(
            ["git", "-C", repo["dest"], "rev-parse", "HEAD"], text=True
        ).strip()
        assert head == repo["head_commit"]


def test_mjd_and_awst_timezone_invariants():
    # 2020-12-20 08:00:00 AWST (UTC+8) == 2020-12-20 00:00:00 UTC == MJD 59203.0
    mjd_awst = tap_mod._naive_str_to_mjd(
        pd.Series(["2020-12-20 08:00:00", "2020-12-20 20:00:00"]), subtract_hours=8.0
    )
    assert np.allclose(mjd_awst, [59203.0, 59203.5], rtol=0.0, atol=1e-12)

    mjd_utc = tap_mod._iso_utc_series_to_mjd(
        pd.Series(["2020-12-20 00:00:00", "2020-12-20 12:00:00.000"])
    )
    assert np.allclose(mjd_utc, [59203.0, 59203.5], rtol=0.0, atol=1e-12)

    res = json.loads((R170_DIR / "R170_RESULTS.json").read_text())
    p1 = res["part1_tap_paf_noscale_and_timedomain"]
    lag = p1["tap_and_paf_summary"]["paf_telemetry_meta"]["empirical_diurnal_lag_check"]
    assert lag["best_lag_hours_paf_after_ambient"] == 1
    assert lag["corr_at_best_lag"] > 0.70
    assert lag["corr_at_best_lag"] > lag["corr_at_zero_lag_if_awst_unshifted"] + 0.30
    assert lag["corr_at_best_lag"] > lag["corr_at_zero_lag_if_wrong_sign_plus8h"] + 0.30

    mid_tap = p1["tap_and_paf_summary"]["racs_mid_25arcsec_tap"]
    assert mid_tap["proves_scan_start_mjd_is_utc_mjd_despite_unit_yr"] is True
    assert mid_tap["scan_start_mjd_vs_obs_date_utc_diff_sec_quantiles"][-1] < 0.01
    assert mid_tap["max_abs_total_flux_diff_mJy"] == 0.0
    assert mid_tap["flag_mismatches"] == 0
    assert mid_tap["clean10_paf_valid_rows"] == 25697

    high_tap = p1["tap_and_paf_summary"]["racs_high_tap_and_obs"]
    assert high_tap["exact_id_matched_rows"] == 264080
    assert high_tap["clean10_unambiguous_1to1_rows"] + high_tap["clean10_reobserved_multi_sbid_rows"] == 25697
    assert high_tap["clean10_1to1_paf_valid_rows"] == high_tap["clean10_unambiguous_1to1_rows"]


def test_r170_results_algebraic_identities_and_live_code_hashes():
    res = json.loads((R170_DIR / "R170_RESULTS.json").read_text())
    assert res["schema"] == "htt.r170.external_metadata_paf_and_anchors/1"
    assert res["mask_sha256"] == r165.MASK_SHA

    # Live code SHA-256 verification
    expected_files = {
        "acquire_external_radio.py": Path(acq_mod.__file__),
        "tap_and_paf_response.py": Path(tap_mod.__file__),
        "external_anchors_and_selection_readiness.py": Path(ext_mod.__file__),
        "run_r170.py": Path(run_mod.__file__),
        "r168_association_and_response_audit.py": Path(r168.__file__),
        "r167_selection_audit.py": Path(r167.__file__),
        "r165_radio_cross.py": Path(r165.__file__),
    }
    for key, fpath in expected_files.items():
        assert res["code_sha256"][key] == _sha256(fpath), f"Stale code hash for {key}"

    p1 = res["part1_tap_paf_noscale_and_timedomain"]
    p2 = res["part2_external_anchors_and_selection_readiness"]

    # Baseline parity with R167/R168/R169
    base_m1_z = p1["curated_vs_unscaled_mid1"]["cr1_fits"]["curated_all_clean10"]["M1"]["columns"]["3"]["coef"]
    assert abs(base_m1_z[2] - 0.018962349520563145) < 1e-11
    assert abs((base_m1_z[0] - base_m1_z[1]) - base_m1_z[2]) < 1e-13

    # Exact 3-way same-SBID pipeline decomposition: total == tile_scaling + conv_25arcsec
    dec3 = p1["time_domain_duplicate_tile_test"]["pipeline_two_term_decomposition"]
    assert dec3["n_same_sbid_triplets"] == 19392
    assert dec3["exact_identity_max_abs_err"] < 1e-13
    for field in ("M1_z", "M3_z", "M3_step_dec_lt_m10", "thermal_slope_within_10deg_dec_FE", "thermal_slope_M1_plus_Tpaf"):
        c = dec3[field]["coef"]
        assert abs(c[0] - (c[1] + c[2])) < 1e-12, f"Additivity failed in {field}"

    # Pair-swap antisymmetry invariance on all 5 time-domain subsets
    for sub_name, sub in p1["time_domain_duplicate_tile_test"]["subsets"].items():
        assert sub["pair_swap_invariance_err"] == 0.0, f"Swap invariance failed in {sub_name}"
        assert sub["n_pairs"] > 100

    # FIRST 5-arcsec morphology exhaustive category sums + 20/20 compact flag==2 finding
    morph = p2["first_14dec17"]["morphology_audit_5arcsec"]
    for gname, g in morph.items():
        assert sum(g["categories_within_first_north"].values()) == g["in_first_north_coverage"], gname
    f2_m = morph["mid_flag2_41_candidates"]
    assert f2_m["total_in_parent10"] == 41
    assert f2_m["in_first_north_coverage"] == 20
    assert f2_m["categories_within_first_north"]["single_compact_within_5"] == 20
    assert f2_m["frac_single_compact_within_5"] == 1.0
    assert f2_m["ln_mid_opt_over_first_sum10_slope_adj_mean"] is not None

    # FIRST compact north-cov vs full-footprint bin sums
    fp = p2["first_14dec17"]["compact_point_source_check"]
    assert sum(b["n_in_north_cov_map"] for b in fp["declination_bins_north_cov"]) == fp["n_strict_north_coverage_map"]
    assert sum(b["n_compact_isolated_all_first"] for b in fp["declination_bins_all_first"]) == fp["n_all_first_footprint"]

    # MeerKLASS algebraic consistency: r_M - r_MK == slope_adjusted ln(S_M / S_MK)
    for sname, sub in p2["meerklass_lband_dr1"]["subsets"].items():
        rm = sub["r_M_curated_on_same_subset"]["mean"]
        rmk = sub["r_MK_vs_outer_interp"]["mean"]
        adj_m = sub["slope_adjusted_ln_S_mid_cur_over_S_MK"]["mean"]
        assert abs((rm - rmk) - adj_m) < 1e-11, sname
        rn = sub["r_N_on_same_subset"]["mean"]
        adj_n = sub["slope_adjusted_ln_S_NVSS_over_S_MK"]["mean"]
        assert abs((rn - rmk) - adj_n) < 1e-11, sname

    # Selection-function readiness audit honest flags
    sel = p2["selection_function_code_readiness"]
    assert sel["casda_image_staging_probe"]["http_status"] == 401
    assert sel["readiness_assessment"]["public_single_band_code_acquired"] is True
    assert sel["readiness_assessment"]["ready_made_four_band_selection_function_exists_publicly"] is False


def test_non_mutation_seals_r78_r167_r168_r169_and_dirty_files():
    baseline = json.loads((R170_DIR / "BASELINE.json").read_text())
    r169_base = json.loads((R169_DIR / "BASELINE.json").read_text())

    # R78 scientific DAG immutable
    assert _sha256(DAG_PATH) == "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
    assert baseline["dag_sha256"] == r169_base["dag_sha256"]

    # All 15 pre-existing dirty files preserved exactly
    assert len(r169_base["dirty"]) == 15
    for rel, expected_sha in r169_base["dirty"].items():
        p = REPO_ROOT / rel
        if expected_sha is None:
            assert not p.exists(), f"Expected deleted dirty path exists: {rel}"
        else:
            assert _sha256(p) == expected_sha, f"Dirty file mutated: {rel}"

    # All immutable R169 seals intact
    r169_manifest = json.loads((R169_DIR / "MANIFEST.json").read_text())
    for rel, expected_sha in r169_manifest["file_sha256"].items():
        assert _sha256(REPO_ROOT / rel) == expected_sha, f"R169 file mutated: {rel}"

    # R167 and R168 immutable seals match BASELINE.json
    for fn, expected_sha in baseline["r168_immutable_seals"].items():
        assert _sha256(R168_DIR / fn) == expected_sha
    for fn, expected_sha in baseline["r167_immutable_seals"].items():
        assert _sha256(R167_DIR / fn) == expected_sha

    # Software PR backlog untouched (291 PRs)
    pr_doc = yaml.safe_load(PR_BACKLOG_PATH.read_text())
    prs = pr_doc["prs"] if isinstance(pr_doc, dict) and "prs" in pr_doc else pr_doc
    assert len(prs) == 291
