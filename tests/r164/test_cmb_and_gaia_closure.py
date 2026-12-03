"""Tests for R164 Stage 4 (Commander 300-pair merge, multi-release splits, and Gaia DR3 D10 closure)."""
from __future__ import annotations

import json
import math
import numpy as np

from scripts.r105.commander_transfer import chunk_terms, design, fit_vectors
from scripts.r164 import cmb_and_gaia_extdrive_closure as cgc

OUT_JSON = cgc.R164_DIR / "CMB_AND_GAIA_EXTDRIVE_CLOSURE.json"
OUT_MD = cgc.R164_DIR / "CMB_AND_GAIA_EXTDRIVE_CLOSURE.md"


def test_unit_response_scaling_equivalence():
    """Verify solving unit-response normal equations and rescaling by 1/response matches direct design."""
    rng = np.random.default_rng(1644)
    theta = np.arccos(rng.uniform(-1.0, 1.0, 200))
    phi = rng.uniform(0.0, 2.0 * np.pi, 200)
    resp = np.array([0.99991, 0.99882], dtype=np.float64)
    y_t = rng.normal(size=(200, 1))
    y_p = rng.normal(size=(200, 1)) + 1j * rng.normal(size=(200, 1))
    keep = np.ones(200, dtype=bool)

    xt_d, xp_d = design(theta, phi, resp)
    gt_d, rt_d = chunk_terms(xt_d, y_t, keep)
    gp_d, rp_d = chunk_terms(xp_d, y_p, keep)
    fit_direct = fit_vectors([gt_d, gp_d], [rt_d, rp_d])[:, :, 0]

    xt_u, xp_u = design(theta, phi, np.array([1.0, 1.0]))
    gt_u, rt_u = chunk_terms(xt_u, y_t, keep)
    gp_u, rp_u = chunk_terms(xp_u, y_p, keep)
    fit_raw = fit_vectors([gt_u, gp_u], [rt_u, rp_u])[:, :, 0]
    fit_scaled = np.vstack([fit_raw[0:1] / resp[0], fit_raw[1:3] / resp[1]])

    np.testing.assert_allclose(fit_scaled, fit_direct, rtol=1e-12, atol=1e-13)


def test_mahalanobis_eval_synthetic():
    """Verify _mahalanobis_eval handles centred/about_zero and held-out vs in-sample modes cleanly."""
    rng = np.random.default_rng(16440)
    sims = rng.normal(loc=5.0, scale=1.0, size=(100, 5))
    obs = np.zeros(5)  # far from sim mean (5.0), at origin
    tr = np.arange(100) % 2 == 0
    r_zero = cgc._mahalanobis_eval(obs, sims, centre=False, train_mask=tr)
    r_cent = cgc._mahalanobis_eval(obs, sims, centre=True, train_mask=tr)
    assert math.isclose(r_zero["observation_d2"], 0.0, abs_tol=1e-14)
    assert r_cent["observation_d2"] > 20.0
    assert r_cent["one_sided_plus_one_rank"] == 1.0 / 51.0
    r_in = cgc._mahalanobis_eval(obs, sims, centre=True, train_mask=None)
    assert r_in["n_pairs"] == 100 and r_in["observation_d2"] > 20.0


def test_cmb_and_gaia_closure_artifact():
    assert OUT_JSON.is_file(), f"missing {OUT_JSON}"
    data = json.loads(OUT_JSON.read_text())
    assert data["schema"] == "htt.r164.cmb-and-gaia-extdrive-closure/1"

    pa = data["part_a_commander_300_pairs"]
    assert pa["estimator_sha256"] == cgc.EXPECTED_CMD_ESTIMATOR_SHA
    assert pa["n_pairs"] == 300
    assert pa["overlap_00003_00029_checked"] == 27
    assert pa["overlap_max_abs_diff_uK"] <= 1e-12
    assert pa["linear_split_max_abs_diff_uK"] <= 1e-11
    assert pa["raw_fits_verified"] == {"count": 600, "bytes_each": cgc.COMMANDER_RAW_BYTES}
    assert math.isclose(pa["unwhitened_rank_300_TEB"]["resolution"], 1.0 / 301.0, rel_tol=1e-12)
    for fn in ("T", "E", "B"):
        f = pa["fields"][fn]
        assert len(f["sim_300_mean_uK"]) == 5
        assert len(f["noise_300_mean_uK"]) == 5
        assert math.isfinite(f["noise_mean_max_zscore"])
        assert 0.0 < f["unwhitened_rank_300"]["one_sided_plus_one_rank"] <= 1.0
        assert 0.0 < f["covariance_trace_decomposition_uK2"]["noise_to_paired_trace_fraction"] < 1.0
        assert f["mahalanobis_centred_heldout_150"]["n_train"] == 150
        assert f["mahalanobis_centred_heldout_150"]["n_eval_sims"] == 150
    assert pa["fields"]["B"]["noise_mean_max_zscore"] > 30.0
    b2e2 = pa["pr3_b2_given_e2_heldout_even_odd"]
    assert b2e2["E2_linear_residual"]["upper_rank"][1] == 151

    pb = data["part_b_multirelease_splits"]
    assert pb["commander_r108_split_audit"]["fits_verified_against_receipts"] == 32
    mr = pb["multirelease_cutsky_l2_half_differences"]
    for key in (
        "PR3_SMICA_hm1_hm2",
        "PR4_NPIPE_100GHz_ringhalf",
        "PR4_NPIPE_143GHz_ringhalf",
        "PR4_NPIPE_217GHz_ringhalf",
    ):
        assert key in mr
        assert all(math.isfinite(x) and x >= 0.0 for x in mr[key]["mean_square_uK2_TEB"])
        assert mr[key]["kept_fraction_TP"][0] > 0.7
        assert mr[key]["kept_fraction_TP"][1] > 0.7

    pc = data["part_c_gaia_d10_closure"]
    d10 = pc["d10_agn_cross_id_bulk"]
    assert d10["n_shards"] == 1971
    assert d10["total_rows"] == 1614173
    assert d10["quaia_qualified_rows"] == 634233
    assert d10["in_agn_cross_id"] == 634233
    assert d10["not_in_agn_cross_id"] == 0
    assert pc["aip_crf3_gaia_source_audit"]["n_files"] == 277
    for sname in ("d10_allwise_vs_other", "d10_optical_radio_vs_wise_only"):
        sp = pc["splits"][sname]
        assert sp["status"] == "RUN"
        assert sp["n_A"] + sp["n_B"] == 634233
    assert OUT_MD.read_text() == cgc.render_markdown(data)
