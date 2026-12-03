"""R168 verification suite: Axis A partition & OLS/CR1 reconciliation, Axis B FWL & gauge
invariance, Axis C ratio-linearized / nested-refitted CV & synthetic controls, and strict
byte-level non-mutation seals of R165-R167, R78 DAG, and pre-existing dirty files.
"""
from __future__ import annotations

import json
from pathlib import Path

import healpy as hp
import numpy as np

from scripts.r167 import selection_audit as r167
from scripts.r168 import association_and_response_audit as ab
from scripts.r168 import dependent_cv_and_controls as c_mod
from scripts.r168 import run_r168

R168_DIR = run_r168.OUT_DIR
R168_JSON = R168_DIR / "R168_RESULTS.json"
R168_BASE = R168_DIR / "BASELINE.json"


def test_axis_a_synthetic_failure_partition_mutually_exclusive_exhaustive():
    """Verify strict mutual exclusivity, exhaustiveness, and priority ordering on synthetic cases."""
    associated = np.array([True, False, False, False, False, False, False, False, False])
    sep_filt = np.array([1.0, 2.0, 2.0, 2.0, 7.5, 18.0, 15.0, 60.0, 250.0])
    second_filt = np.array([50.0, 50.0, 50.0, 50.0, 50.0, 50.0, 22.0, 80.0, 400.0])
    mutual_filt = np.array([True, True, True, False, True, True, True, True, True])
    flux_filt = np.array([100.0, 100.0, np.nan, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0])
    sep_flag2 = np.array([999.0, 1.5, 999.0, 999.0, 999.0, 999.0, 999.0, 999.0, 999.0])
    flux_flag2 = np.array([10.0, 80.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0])

    cats5 = ab.classify_target_failures(
        associated, sep_filt, second_filt, mutual_filt, flux_filt, 5.0, sep_flag2, flux_flag2
    )
    assert set(cats5.keys()) == set(ab.FAIL_CATEGORIES)
    counts = associated.astype(int) + sum(v.astype(int) for v in cats5.values())
    np.testing.assert_array_equal(counts, np.ones(len(associated), dtype=int))
    assert cats5["quality_flag_excluded"][1]
    assert cats5["nonfinite_or_nonpositive"][2]
    assert cats5["nonreciprocal_within_r"][3]
    assert cats5["matching_radius_5_to_10_single"][4]
    assert cats5["matching_radius_10_to_30_single"][5]
    assert cats5["multiple_within_30"][6]
    assert cats5["nearest_30_to_120_candidate"][7]
    assert cats5["absent_within_120_unknown"][8]

    # At r=10, row 4 (sep=7.5, mutual=True, finite flux) would be associated=True; test 5-10 is empty
    assoc10 = associated.copy()
    assoc10[4] = True
    cats10 = ab.classify_target_failures(
        assoc10, sep_filt, second_filt, mutual_filt, flux_filt, 10.0, sep_flag2, flux_flag2
    )
    assert not cats10["matching_radius_5_to_10_single"].any()
    np.testing.assert_array_equal(
        assoc10.astype(int) + sum(v.astype(int) for v in cats10.values()),
        np.ones(len(assoc10), dtype=int),
    )


def test_axis_a_ols_and_cr1_exact_additivity_and_subset_counterexample():
    """Verify Proposition A1 (full-parent OLS & CR1 additivity) and Counterexample A2."""
    rng = np.random.default_rng(1681)
    n = 1200
    v = rng.normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1)[:, None]
    X = np.column_stack((np.ones(n), v, rng.normal(size=(n, 3))))
    groups = hp.vec2pix(4, *v.T)
    ids = np.unique(groups)

    # Simulate northern flag-exclusion asymmetry
    A_M = v[:, 2] < 0.75
    A_N = np.ones(n, dtype=bool)
    B_M = rng.random(n) < 0.5
    B_N = rng.random(n) < 0.5
    c_both = (A_M & A_N) * (B_M.astype(float) - B_N.astype(float))
    c_onlyM = (A_M & ~A_N & B_M).astype(float)
    c_onlyN = -(~A_M & A_N & B_N).astype(float)
    D = c_both + c_onlyM + c_onlyN
    Y = np.column_stack((D, c_both, c_onlyM, c_onlyN))

    coef, IF, corr, _, qr_err = ab.cr1_fit(X, Y, groups, ids)
    assert qr_err < 1e-13
    np.testing.assert_allclose(coef[:, 0], coef[:, 1:].sum(1), atol=1e-14)
    cov_z = corr * (IF[:, 3, :].T @ IF[:, 3, :])
    np.testing.assert_allclose(cov_z[0, 0], cov_z[1:, 1:].sum(), rtol=1e-13, atol=1e-15)

    # Counterexample A2: restricting regression to A_M & A_N does NOT equal full-parent both channel
    sub = A_M & A_N
    coef_sub = np.linalg.lstsq(X[sub], (B_M[sub].astype(float) - B_N[sub].astype(float)), rcond=None)[0]
    assert abs(coef_sub[3] - coef[3, 1]) > 1e-4


def test_axis_b_fwl_shift_identity_and_channel_asymmetry_counterexample():
    """Verify Proposition B1 (exact FWL shift) and Counterexample B2 (curved r_M + linear r_N)."""
    rng = np.random.default_rng(1682)
    n = 3000
    ra = rng.uniform(0.0, 360.0, size=n)
    sin_dec = rng.uniform(np.sin(np.deg2rad(-37.0)), np.sin(np.deg2rad(28.0)), size=n)
    dec = np.rad2deg(np.arcsin(sin_dec))
    v = np.column_stack(
        (
            np.sqrt(1.0 - sin_dec**2) * np.cos(np.deg2rad(ra)),
            np.sqrt(1.0 - sin_dec**2) * np.sin(np.deg2rad(ra)),
            sin_dec,
        )
    )
    f = np.exp(rng.normal(np.log(100.0), 0.5, size=(n, 4)))
    ratio = np.exp(rng.normal(0.0, 0.05, size=(n, 4)))
    X14 = r167.common_design(v, f, ratio)
    h = (dec < -10.0).astype(float)

    # Counterexample B2: r_N purely smooth linear in sin_dec; r_M has step-like arch with zero net z
    r_N = -0.017 * sin_dec + rng.normal(0.0, 0.02, size=n)
    r_M = -0.014 * h - 0.014 * sin_dec + rng.normal(0.0, 0.02, size=n)
    y1 = r_M - r_N
    Y = np.column_stack((r_M, r_N, y1))

    res = ab._fit_four_models(X14, Y, v, ["r_M", "r_N", "y1"])
    assert res["fwl_shift_identity_max_abs_err"] < 1e-13
    assert res["partial_design_corr_z_step"] < -0.7
    # In M3, step loads on r_M (near -0.014) while r_N step is near 0
    step_m3 = res["models"]["outer_angular_step"]["step_coef"]
    assert abs(step_m3[0] - (-0.014)) < 0.005
    assert abs(step_m3[1]) < 0.005
    np.testing.assert_allclose(step_m3[2], step_m3[0] - step_m3[1], atol=1e-14)


def test_axis_b_quadratic_polynomial_gauge_invariance():
    """Gauge transform g -> g - V h preserves c2^T g exactly for arbitrary quadratic h."""
    x = r167.XNU
    V = np.column_stack((np.ones(4), x, x**2))
    rng = np.random.default_rng(1683)
    for _ in range(20):
        g = rng.normal(size=4)
        h = rng.normal(size=3)
        np.testing.assert_allclose(r167.C2 @ (g - V @ h), r167.C2 @ g, atol=1e-14)


def test_axis_c_block_gram_loo_matches_direct_lstsq_and_ratio_linearization():
    """Verify fast block-Gram LOO SSE equals direct lstsq row-level SSE to < 1e-12."""
    rng = np.random.default_rng(1684)
    n = 1500
    v = rng.normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1)[:, None]
    X = np.column_stack((np.ones(n), v, rng.normal(size=(n, 2))))
    Y = rng.normal(size=(n, 2))
    groups = hp.vec2pix(4, *v.T)
    ids = np.unique(groups)
    # Keep blocks with >= 10 observations so all subsets are well-conditioned
    keep_ids = np.array([g for g in ids if np.sum(groups == g) >= 10])
    m = np.isin(groups, keep_ids)
    X, Y, groups = X[m], Y[m], groups[m]
    ids = np.unique(groups)

    G, R, Q, ng = c_mod._block_stats_ols(X, Y, groups, ids)
    cols = np.arange(X.shape[1])
    sse_fast = c_mod._loo_sse_from_stats(G, R, Q, np.ones(len(ids), dtype=bool), cols)

    sse_direct = np.empty_like(sse_fast)
    for j, g in enumerate(ids):
        te = groups == g
        b = np.linalg.lstsq(X[~te], Y[~te], rcond=None)[0]
        sse_direct[j] = np.sum((Y[te] - X[te] @ b) ** 2, axis=0)
    np.testing.assert_allclose(sse_fast, sse_direct, rtol=1e-12, atol=1e-12)

    # Verify ratio-linearized super-block SE matches direct finite-sample variance when block sizes equal
    sb = np.arange(len(ids)) % 4
    dsse = rng.normal(0.01, 0.05, size=(len(ids), 2))
    se_src, se_blk = c_mod._ratio_linearized_superblock_se(dsse, np.full(len(ids), 20.0), sb)
    assert np.all(np.isfinite(se_src)) and np.all(se_src > 0)
    np.testing.assert_allclose(se_src, se_blk, rtol=1e-12)


def test_r168_artifacts_reconcile_r167_and_preserve_non_mutation_seals():
    """Verify persisted R168_RESULTS.json and BASELINE.json match R167 and seals byte-for-byte."""
    assert R168_JSON.exists(), "R168_RESULTS.json missing"
    assert R168_BASE.exists(), "BASELINE.json missing"

    res = json.loads(R168_JSON.read_text())
    base = json.loads(R168_BASE.read_text())
    r167_audit = json.loads(ab.R167_AUDIT_PATH.read_text())
    r167_base = json.loads(ab.R167_BASELINE_PATH.read_text())

    # Exact live code_sha256 seal against R168 scripts
    assert res["code_sha256"]["association_and_response_audit.py"] == ab.sha256_file(ab.__file__)
    assert res["code_sha256"]["dependent_cv_and_controls.py"] == ab.sha256_file(c_mod.__file__)
    assert res["code_sha256"]["run_r168.py"] == ab.sha256_file(run_r168.__file__)

    # Exact non-mutation of R78 DAG and 15 pre-existing dirty files
    assert ab.sha256_file(run_r168.DAG_PATH) == r167_base["dag_sha256"]
    assert base["dag_sha256"] == r167_base["dag_sha256"]
    for rel, expected in r167_base["dirty"].items():
        p = ab.REPO_ROOT / rel
        if expected is None:
            assert not p.exists(), f"Deleted dirty path resurrected: {rel}"
        else:
            assert ab.sha256_file(p) == expected, f"Dirty path mutated: {rel}"

    # Axis A exact reconciliation against R167 SELECTION_AUDIT.json
    r167_by_rad = {e["radius"]: e for e in r167_audit["outer_anchor"]}
    for rad in (5, 10):
        a = res["axis_a_association_provenance"][f"{rad}arcsec"]
        ref = r167_by_rad[rad]
        assert a["parent_n"] == ref["parent_n"]
        assert a["parent_index_sha256"] == ref["parent_index_sha256"]
        assert a["clean_four_associated"] == ref["clean_four_associated"]
        assert sum(v["count"] for v in a["mid_failure_partition"].values()) == a["mid_unassociated_total"]
        assert sum(v["count"] for v in a["nvss_failure_partition"].values()) == a["nvss_unassociated_total"]
        assert sum(v["count"] for v in a["active_mid_only_partition"].values()) == a["mid_only"]
        assert sum(v["count"] for v in a["active_nvss_only_partition"].values()) == a["nvss_only"]
        assert a["mid_failure_partition"]["quality_flag_excluded"]["count"] == 41
        for t in ("100", "200"):
            m = a["threshold_mark_decomposition"][t]
            assert m["ols_sum_abs_error"] < 1e-13
            assert m["cr1_var_sum_abs_error"] < 1e-13
            assert m["r167_reconciliation_max_abs_error"] < 1e-12
        # Axis B exact reconciliation against R167 four-model MSE and FWL identity
        b = res["axis_b_instrumental_step_and_metadata"]["per_radius"][f"{rad}arcsec"]
        assert b["r167_four_model_mse_max_abs_error"] < 1e-12
        assert b["four_model_comparison"]["fwl_shift_identity_max_abs_err"] < 1e-13

    # Axis B missing-metadata blocker explicitly recorded
    blocker = res["axis_b_instrumental_step_and_metadata"]["local_metadata_and_external_anchors_clean10"][
        "missing_racs_mid_high_metadata_blocker"
    ]
    assert blocker["causal_attribution_status"] == "BLOCKED_MISSING_LOCAL_METADATA"
    assert blocker["racs_sbi_zip_audit"]["paf_temperatures_marked_internal_file"] is True
    assert blocker["racs_sbi_zip_audit"]["contains_raw_paf_csv"] is False

    # Axis C synthetic control semantic boundary flags and alternating split presence
    c = res["axis_c_dependent_cv_and_controls"]
    assert c["synthetic_semantic_control"]["semantic_validation_only"] is True
    assert c["synthetic_semantic_control"]["not_observational_calibration"] is True
    p10 = c["outer_parent_ols_mse_cv"]["10arcsec"]["pairs"]["outer_angular_vs_outer_only"]
    assert "disjoint_two_half_ra_split" in p10
    assert "disjoint_alternating_octant_split" in p10
    assert len(p10["superblock_jackknife"]["ra_octant_8"]["nested_refit_jk_se_src"]) == 4
