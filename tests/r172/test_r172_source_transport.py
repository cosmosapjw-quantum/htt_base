"""Discriminating scientific, algebraic, counterexample & immutability tests for R172."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import multivariate_normal

from scripts.r171.run_joint import OUT as R171_OUT, source_catalogue
from scripts.r171.transport import A_MAG, C_KMS, chi, directions, response, stf, weighted_fit
from scripts.r171.uncertainty import conditional_scores
from scripts.r172.frozen_target_transport import _eb_shrink
from scripts.r172.raw_indicator_audit import (
    EDD_DIR,
    EDD_FILES_REQUIRED,
    EXPECTED_R78_DAG_SHA,
    OUT as R172_OUT,
    R78_DAG,
    ROOT,
    endogeneity_counterexample,
    parse_edd_sha256sums,
    sha256_file,
    verify_and_load_edd_tables,
    build_group_raw_features,
)
from scripts.r172.source_reproducibility import (
    build_source_nuisance,
    make_source_folds,
    woodbury_conditional_scores,
    woodbury_log_marginal,
)


def test_woodbury_matches_dense_cholesky_exact_with_logdet():
    """Verify O(N p^2) Woodbury conditional scores match dense Cholesky (quadratic + logdet) to <1e-11."""
    rng = np.random.default_rng(17201)
    n, p = 96, 9
    X = rng.normal(size=(n, p))
    d_var = rng.uniform(0.05, 0.35, size=n)
    y = rng.normal(size=n)
    mean = rng.normal(size=n) * 0.2

    # 1. Diagonal prior variance
    pv = rng.uniform(0.2, 4.0, size=p)
    S_diag = np.diag(d_var) + (X * pv[None, :]) @ X.T
    folds = {
        "f0": (np.arange(0, 70), np.arange(70, 96)),
        "f1": (np.arange(20, 96), np.arange(0, 20)),
        "sub": (np.arange(0, 45), np.arange(60, 85)),  # strict subset (tr U te != all)
    }
    w_sc = woodbury_conditional_scores(y, d_var, X, pv, folds, mean=mean)
    d_sc = conditional_scores(y, S_diag, mean, folds)
    for k in folds:
        assert abs(w_sc[k] - d_sc[k]) < 1e-11, f"Diagonal Woodbury mismatch on {k}"

    # 2. Full non-diagonal SPD prior matrix (e.g., integrated source posterior Gamma)
    A = rng.normal(size=(p, p)) * 0.3
    P_full = A @ A.T + np.eye(p) * 0.1
    S_full = np.diag(d_var) + X @ P_full @ X.T
    lp_w = woodbury_log_marginal(y - mean, d_var, X, P_full)
    lp_ref = float(multivariate_normal.logpdf(y - mean, mean=np.zeros(n), cov=S_full))
    assert abs(lp_w - lp_ref) < 1e-11
    w_sc_f = woodbury_conditional_scores(y, d_var, X, P_full, folds, mean=mean)
    d_sc_f = conditional_scores(y, S_full, mean, folds)
    for k in folds:
        assert abs(w_sc_f[k] - d_sc_f[k]) < 1e-11, f"Full-P Woodbury mismatch on {k}"

    # 3. Changing prior variance changes logdet (not equal when mean is identical)
    w_sc_2 = woodbury_conditional_scores(y, d_var, X, 2.0 * pv, folds, mean=mean)
    assert abs(w_sc_2["f0"] - w_sc["f0"]) > 1e-3

    # 4. Zero prior collapses identically to diagonal Gaussian
    w_sc_0 = woodbury_conditional_scores(y, d_var, X, np.zeros(p), folds, mean=mean)
    d_sc_0 = conditional_scores(y, np.diag(d_var), mean, folds)
    assert abs(w_sc_0["f0"] - d_sc_0["f0"]) < 1e-12


def test_eb_shrink_limit_sigma_stf_zero_and_positive():
    """Verify _eb_shrink handles sigma_stf == 0 (bulk-only exact posterior) and sigma_stf > 0 cleanly."""
    rng = np.random.default_rng(17202)
    M = rng.normal(size=(8, 8)) * 0.4
    V = M @ M.T + np.eye(8) * 0.2
    beta = rng.normal(size=8)

    mu0, G0 = _eb_shrink(beta, V, 0.0)
    assert np.allclose(mu0[3:], 0.0, atol=1e-15)
    assert np.allclose(G0[3:, :], 0.0, atol=1e-15)
    assert np.allclose(G0[:, 3:], 0.0, atol=1e-15)
    # Limit sigma_stf -> 1e-9 must agree with exact sigma_stf == 0.0
    mu_eps, G_eps = _eb_shrink(beta, V, 1e-8)
    assert np.allclose(mu0, mu_eps, atol=1e-8)
    assert np.allclose(G0, G_eps, atol=1e-8)

    # Positive sigma_stf must match (V^-1 + P^-1)^-1 V^-1 beta
    mu_p, G_p = _eb_shrink(beta, V, 0.02, sigma_bulk=1.5)
    P_inv = np.diag(np.r_[np.full(3, 1.0 / 1.5**2), np.full(5, 1.0 / (0.02 / 0.01) ** 2)])
    V_inv = np.linalg.inv(V)
    G_ref = np.linalg.inv(V_inv + P_inv)
    mu_ref = G_ref @ (V_inv @ beta)
    assert np.allclose(mu_p, mu_ref, atol=1e-12)
    assert np.allclose(G_p, G_ref, atol=1e-12)


def test_signs_dimensions_rotation_and_stf_rank_deficiency():
    """Verify metric/sign, low-z dimensional limit, SO(3) STF invariance, and S_exp + E_PV rank 5."""
    z = np.array([1e-5, 0.03, 0.05])
    n = directions(np.array([10.0, 145.0, 290.0]), np.array([-20.0, 15.0, 42.0]))
    R_cf4 = response(z, n, "cf4")
    R_sn = response(z, n, "endpoint")
    # Opposite signs for receding source along n_x > 0
    z_low = np.array([1e-5])
    n_x = np.array([[1.0, 0.0, 0.0]])
    assert response(z_low, n_x, "cf4")[0, 0] > 0.0
    assert response(z_low, n_x, "endpoint")[0, 0] < 0.0
    assert np.isclose(response(z_low, n_x, "endpoint")[0, 0], -A_MAG * 300.0 / (C_KMS * z_low[0]), rtol=2e-5)
    assert np.isclose(chi(z_low)[0], z_low[0], rtol=1e-5)

    # SO(3) rotation invariance of Frobenius-orthonormal STF
    rng = np.random.default_rng(17203)
    s_vec = rng.normal(size=5)
    T = np.array([
        [s_vec[0] / np.sqrt(2) - s_vec[1] / np.sqrt(6), s_vec[2] / np.sqrt(2), s_vec[3] / np.sqrt(2)],
        [s_vec[2] / np.sqrt(2), -s_vec[0] / np.sqrt(2) - s_vec[1] / np.sqrt(6), s_vec[4] / np.sqrt(2)],
        [s_vec[3] / np.sqrt(2), s_vec[4] / np.sqrt(2), 2 * s_vec[1] / np.sqrt(6)],
    ])
    assert abs(np.trace(T)) < 1e-14
    assert np.isclose(np.sum(T * T), s_vec @ s_vec, atol=1e-14)
    Q_rot, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    if np.linalg.det(Q_rot) < 0:
        Q_rot[:, 0] *= -1
    assert np.allclose(stf(n) @ s_vec, np.einsum("bi,ij,bj->b", n @ Q_rot.T, Q_rot @ T @ Q_rot.T, n @ Q_rot.T), atol=1e-14)

    # Leading-order S_exp + E_PV degeneracy: 10 columns have exact rank 5
    n_big = directions(rng.uniform(0, 360, 80), rng.uniform(-60, 60, 80))
    z_big = rng.uniform(0.023, 0.05, 80)
    Q5 = response(z_big, n_big, "cf4")[:, 3:]
    assert np.linalg.matrix_rank(np.hstack((Q5, Q5))) == 5

    # Fail-closed domain checks
    with pytest.raises(ValueError):
        woodbury_log_marginal(np.ones(5), np.array([1.0, -0.1, 1.0, 1.0, 1.0]), np.ones((5, 1)), np.ones(1))


def test_endogeneity_counterexample_and_exogenous_nuisance_guard():
    """Prove noisy endogenous lgWmxi regressor biases B_z while exogenous design excludes all diag_endog_*."""
    ce = endogeneity_counterexample(seed=172001)
    assert ce["mean_corr_y_with_endog_w_obs"] < -0.10
    assert ce["mean_endog_slope_on_W_obs"] < -0.30
    assert abs(ce["north_depth_gradient_W_exog_mean_Bz_bias"]) < 0.08
    assert abs(ce["north_depth_gradient_W_endog_mean_Bz_bias"]) > 0.50
    assert ce["north_depth_gradient_W_endog_Bz_rmse"] > 2.0 * ce["north_depth_gradient_W_exog_Bz_rmse"]

    # Verify build_source_nuisance NEVER emits any endogenous column across N0..N4
    tables, _ = verify_and_load_edd_tables()
    s = source_catalogue()
    feat = build_group_raw_features(tables, s)
    tf_idx = np.flatnonzero(s["eligible"] & s["no"] & s["tf"] & ~s["fp"])[:400]
    fp_idx = np.flatnonzero(s["eligible"] & s["no"] & s["fp"] & ~s["tf"])[:400]
    for method, idx in (("TF", tf_idx), ("FP", fp_idx)):
        for lvl in ("N0", "N1", "N2", "N3", "N4"):
            Z, names = build_source_nuisance(s, feat, idx, method, lvl)
            assert Z.shape[1] == len(names)
            for nm in names:
                assert not nm.startswith("diag_endog_"), f"Endogenous column leaked: {nm}"
                assert "lgW" not in nm and "logMb" not in nm and "sig" not in nm


def test_zero_pgc_and_cid_leakage_across_all_splits():
    """Verify strict zero PGC leakage in source splits and zero CID leakage in target splits."""
    rng = np.random.default_rng(17204)
    pgcs = np.arange(1000, 1400, dtype=np.int64)
    z = rng.uniform(0.023, 0.05, len(pgcs))
    ra = rng.uniform(0.0, 360.0, len(pgcs))
    dec = rng.uniform(-45.0, 45.0, len(pgcs))
    folds = make_source_folds(pgcs, z, ra, dec)
    assert any(k.startswith("pgc5_") for k in folds)
    assert any(k.startswith("RAquad_") for k in folds)
    assert "N_to_S" in folds and "S_to_N" in folds
    for k, (tr, te) in folds.items():
        assert len(set(pgcs[tr]) & set(pgcs[te])) == 0, f"PGC leakage in {k}"

    # Verify saved cross-sub-indicator JSONs report zero PGC overlap
    repro = json.loads((R172_OUT / "R172_SOURCE_REPRODUCIBILITY.json").read_text())
    assert repro["zero_pantheon_brightness_used"] is True
    for cname, entry in repro["cross_subindicator_transfer"].items():
        assert entry["pgc_overlap"] == 0, f"Cross-sub-indicator overlap in {cname}"


def test_r172_results_integrity_r171_parity_and_subsurvey_nulling():
    """Verify exact R171 parity, N1..N4 exact sub-survey nulling, and mock zero-leakage identities."""
    audit = json.loads((R172_OUT / "R172_RAW_AUDIT.json").read_text())
    mechs = json.loads((R172_OUT / "R172_FAILURE_MECHANISMS.json").read_text())
    tm = json.loads((R172_OUT / "R172_TRANSPORT_AND_MOCKS.json").read_text())

    assert audit["observation_downloads"] == 0
    assert tm["observation_downloads"] == 0
    assert tm["frozen_target_transport"]["zero_target_leakage_in_source_selection"] is True
    assert tm["frozen_target_transport"]["r171_exact_parity_check"]["max_abs_err"] < 1e-10

    # Exact R171 94-cell LP witness reproduction
    lp_n0 = mechs["M1_subsurvey_zp_tilt_and_localization"]["lp_94cell_radius_N0_repro_mag"]
    assert abs(lp_n0 - 0.0477575032) < 1e-7

    # Exact sub-survey projection nulling (J_sub == 0 under N1..N4, nonzero under N0)
    m3 = mechs["M3_coras_cosmic_and_calibration_covariance"]["per_method"]
    for method in ("FP", "TF"):
        assert m3[method]["N0"]["J_sub_max_abs"] > 0.1
        for lvl in ("N1", "N2", "N3", "N4"):
            assert m3[method][lvl]["J_sub_max_abs"] < 1e-12, f"Sub-survey leak in {method} {lvl}"

    # Mock sub-survey leakage nulled exactly under N2
    mk = tm["mock_injection_validation"]
    for method in ("FP", "TF"):
        assert mk["sys_leak_N0_norm"][method] > 1.0
        assert mk["sys_leak_N2_max_abs_zero_check"][method] < 1e-13

    # Exact zero-mean variance-broadening decomposition identity: int_tot - int_z0 == int_mean
    for tgt_key in ("primary_239rows_196cids_endpoint", "common_170rows_140cids_endpoint"):
        res_tgt = tm["frozen_target_transport"][tgt_key]["results"]
        for nuis_k, models in res_tgt.items():
            for mname, mv in models.items():
                for fk in ("cid5_sum", "sky5_sum", "RAquadrant_sum", "north_to_south", "south_to_north"):
                    diff = (mv["integrated_total"][fk] - mv["integrated_zero_mean_broadening"][fk]) - mv["integrated_mean_pattern_gain"][fk]
                    assert abs(diff) < 1e-11, f"Broadening decomposition mismatch in {tgt_key}/{nuis_k}/{mname}/{fk}"

    # Explicit BLOCKED_INPUT statuses maintained honestly
    for bkey in ("full_forward_tf_selection_likelihood", "full_forward_fp_selection_likelihood", "independent_cf4_pantheon_joint_likelihood"):
        assert audit["blocked_input_ledger"][bkey]["status"] == "BLOCKED_INPUT"


def test_immutability_seals_r78_r171_edd_and_15_dirty_files():
    """Verify R78 DAG, all 9 EDD raw files, all R171 artifacts, and all 15 dirty files remain untouched."""
    assert sha256_file(R78_DAG) == EXPECTED_R78_DAG_SHA

    edd_sums = parse_edd_sha256sums()
    for fname in EDD_FILES_REQUIRED:
        assert sha256_file(EDD_DIR / fname) == edd_sums[fname], f"EDD modified: {fname}"

    r171_man = json.loads((R171_OUT / "MANIFEST.json").read_text())
    for rel, finfo in r171_man["files"].items():
        assert sha256_file(ROOT / rel) == finfo["sha256"], f"R171 modified: {rel}"

    r171_base = json.loads((R171_OUT / "BASELINE.json").read_text())
    assert len(r171_base["dirty_tracked"]) == 15
    for rel, info in r171_base["dirty_tracked"].items():
        p = ROOT / rel
        if info["sha256"] is None:
            assert not p.exists(), f"Deleted legacy file reappeared: {rel}"
        else:
            assert sha256_file(p) == info["sha256"], f"Dirty file modified: {rel}"
