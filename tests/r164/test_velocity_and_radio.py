"""Tests for R164 Stage 3 (three-band RACS ladder, CF4gp/W1-TF fields, and 48-cluster Manticore covariance)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from scripts.r164 import cf4_gp_w1tf_manticore as cgm
from scripts.r164 import radio_three_band_racs as r3b

R164_DIR = r3b.R164_DIR
RAD_JSON = R164_DIR / "RADIO_THREE_BAND_COMPOSITION.json"
RAD_MD = R164_DIR / "RADIO_THREE_BAND_COMPOSITION.md"
VEL_JSON = R164_DIR / "CF4_GP_W1TF_MANTICORE.json"
VEL_MD = R164_DIR / "CF4_GP_W1TF_MANTICORE.md"


def test_radio_three_band_composition_artifact():
    if not RAD_JSON.is_file():
        pytest.skip("RADIO_THREE_BAND_COMPOSITION.json not generated yet")
    data = json.loads(RAD_JSON.read_text())
    assert data["schema"] == "htt.r164.radio-three-band-composition/1"
    assert data["n_pixels"] == 21935
    assert data["n_rings"] == 103
    assert data["mask_sha256"] == r3b.EXPECTED_MASK_SHA
    # Verify exact consistency with R162 on RACS-low and RACS-mid vs NVSS
    assert math.isclose(data["contrasts"]["low_minus_nvss_integrated"]["delta_log_odds_xyz"][2], 0.05461, abs_tol=1e-4)
    assert math.isclose(data["contrasts"]["mid_minus_nvss_integrated"]["delta_log_odds_xyz"][2], -0.00031, abs_tol=1e-4)
    # RACS-high (1655.5 MHz) integrated and peak contrasts must be finite with positive jackknife SD
    for key in ("high_minus_nvss_integrated", "high_minus_mid_integrated", "high_minus_nvss_peak"):
        c = data["contrasts"][key]
        assert math.isfinite(c["norm"]) and c["norm"] > 0.0
        assert all(sd > 0.0 for sd in c["jackknife_sd_xyz"])
    assert RAD_MD.read_text() == r3b.render_markdown(data)


def test_cf4gp_w1tf_manticore_artifact():
    if not VEL_JSON.is_file():
        pytest.skip("CF4_GP_W1TF_MANTICORE.json not generated yet")
    data = json.loads(VEL_JSON.read_text())
    assert data["schema"] == "htt.r164.cf4-gp-w1tf-manticore/1"

    pa = data["part_a_cf4gp_and_error_cubes"]
    assert len(pa["shells"]) == 5
    for sh in pa["shells"].values():
        for fstat in sh["fields"].values():
            s = fstat["low_ell_1_2_var_fraction"] + fstat["small_scale_ge3_var_fraction"]
            assert math.isclose(s, 1.0, rel_tol=1e-12, abs_tol=1e-12)
    assert len(pa["watersheds_128_summary"]) == 4
    assert pa["edd_35932_projection"]["CF4gp_64"]["n_selected_edd"] == 35932

    pb = data["part_b_w1tf_and_2mrs"]
    assert pb["w1tf"]["sample"]["n_dm_w1_finite"] == 5034
    assert pb["w1tf"]["sample"]["n_selected"] == 3538
    assert pb["w1tf"]["frame_comparison_vs_r108_registry"]["helio_to_cmb"]["norm_diff_kms"] < 2.0
    assert pb["twomrs_j_apjs_199_26"]["n_rows"] == 44599
    assert pb["twomrs_j_apjs_199_26"]["matches_extdrive_cds_gz_rows"] is True

    pc = data["part_c_manticore_48_clusters"]
    assert pc["n_total_associations"] == 1210
    assert pc["n_complete_80_draws"] == 48
    for sname in ("all_48_complete", "fiducial_21_complete", "inner_24_complete", "outer_24_complete"):
        rats = pc["radial_stf_subsets"][sname]["paired_to_independent_variance_ratios"]
        assert len(rats) == 5 and all(v > 0.0 for v in rats)
    assert VEL_MD.read_text() == cgm.render_markdown(data)
