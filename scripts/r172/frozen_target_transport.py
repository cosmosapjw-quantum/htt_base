"""Step 3A (Axis D): Frozen Pantheon+ transport of strictly source-selected CF4 models.

Evaluates locked source-only models (zero Pantheon+ brightness used in source selection) on:
  1. Frozen primary target: 239 rows / 196 CIDs (47 common cells).
  2. Frozen 7-variant intersection: 170 rows / 140 CIDs.
Reports side-by-side:
  - Plug-in fixed-template scores (survey_radial and plus_free_bulk)
  - Analytic expected fixed-template score E_beta[Delta log p]
  - Properly integrated predictive score Delta log E_beta[p] WITH exact log det
  - Paired zero-mean variance-broadening control (mu = 0, Gamma = Gamma_src) to isolate mean-pattern gain.
Pantheon+ STAT+SYS covariance is kept 100% unaltered (no PV subtraction, no eigenvalue clipping).
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import healpy as hp
import numpy as np
from scipy.linalg import cho_factor, cho_solve

from scripts.r165.pantheon_cross import make_data
from scripts.r171.followup import spatial_folds, target_design
from scripts.r171.run_joint import OUT as R171_OUT, serial
from scripts.r171.transport import (
    A_MAG,
    C_KMS,
    cid_folds,
    directions,
    profiled_template,
    response,
    score_surface,
    weighted_fit,
)
from scripts.r171.uncertainty import conditional_scores
from scripts.r172.raw_indicator_audit import OUT
from scripts.r172.source_reproducibility import BULK_PRIOR_SD, build_source_nuisance


def _fold_sums(delta: dict[str, float]) -> dict[str, float]:
    return {
        "cid5_sum": float(sum(v for k, v in delta.items() if k.startswith("cid5_"))),
        "sky5_sum": float(sum(v for k, v in delta.items() if k.startswith("sky5_"))),
        "RAquadrant_sum": float(sum(v for k, v in delta.items() if k.startswith("RAquadrant_"))),
        "north_to_south": float(delta["north_to_south"]),
        "south_to_north": float(delta["south_to_north"]),
    }


def _eb_shrink(beta: np.ndarray, cov: np.ndarray, sigma_stf: float, sigma_bulk: float = BULK_PRIOR_SD) -> tuple[np.ndarray, np.ndarray]:
    """Exact Gaussian posterior (mu, Gamma) under diagonal prior N(0, diag(sigma_bulk^2 I_3, (sigma_stf/0.01)^2 I_5)).

    Handles sigma_stf == 0.0 cleanly (bulk-only prior, STF shrunk identically to 0 with 0 covariance).
    """
    beta = np.asarray(beta, dtype=float)
    cov = 0.5 * (np.asarray(cov, dtype=float) + np.asarray(cov, dtype=float).T)
    if sigma_stf <= 0.0:
        # Restrict to bulk 3D subspace with exact marginalization/conditioning on STF = 0
        # Under prior Beta ~ N(0, P) with P = diag(sb^2 I_3, 0), posterior is exact limit P (P + cov)^-1 beta:
        P = np.diag(np.r_[np.full(3, sigma_bulk**2), np.zeros(5)])
        # Wait: exact posterior of beta ~ N(0, P) given b_hat | beta ~ N(beta, cov) is:
        # mu = P (P + cov)^-1 b_hat, Gamma = P - P (P + cov)^-1 P.
        S_inv_P = np.linalg.solve(P + cov, P)
        mu = P @ np.linalg.solve(P + cov, beta)
        G = P - P @ S_inv_P
        G = 0.5 * (G + G.T)
        return mu, G
    P_diag = np.r_[np.full(3, sigma_bulk**2), np.full(5, (sigma_stf / 0.01) ** 2)]
    P = np.diag(P_diag)
    mu = P @ np.linalg.solve(P + cov, beta)
    G = P - P @ np.linalg.solve(P + cov, P)
    G = 0.5 * (G + G.T)
    return mu, G


def evaluate_models_on_target(
    d: dict[str, Any],
    k: np.ndarray,
    model_specs: dict[str, dict[str, Any]],
    response_kind: str = "endpoint",
) -> dict[str, Any]:
    """Evaluate plug-in, analytic E_beta[Delta log p], integrated Delta log E_beta[p], and zero-mean control."""
    rows = d["rows"].iloc[k]
    y = d["y"][k]
    z = rows.zCMB.to_numpy(float)
    n = directions(rows.RA.to_numpy(float), rows.DEC.to_numpy(float))
    pix = hp.ang2pix(2, rows.RA.to_numpy(float), rows.DEC.to_numpy(float), lonlat=True)
    folds = cid_folds(rows.CID.to_numpy(), z, pix)
    folds.update(spatial_folds(d, k))
    C = d["cov"][np.ix_(k, k)]
    D_use = response(z, n, response_kind)

    out_by_nuis: dict[str, Any] = {}
    for free_bulk in (False, True):
        nuis_key = "plus_free_bulk" if free_bulk else "survey_radial"
        X, pv, _ = target_design(d, k, free_bulk=free_bulk)
        S = C + (X * pv[None, :]) @ X.T
        base_sc = conditional_scores(y, S, np.zeros(len(k)), folds)
        a_cid, G_cid = score_surface(y, C, X, pv, D_use, folds, family="cid5")

        models_out: dict[str, Any] = {}
        for mname, spec in model_specs.items():
            mu = np.asarray(spec["beta"], dtype=float)
            Gamma = 0.5 * (np.asarray(spec["cov"], dtype=float) + np.asarray(spec["cov"], dtype=float).T)
            t_vec = D_use @ mu

            # 1. Fixed plug-in score
            sc_plug = conditional_scores(y, S, t_vec, folds)
            d_plug = {fk: float(sc_plug[fk] - base_sc[fk]) for fk in base_sc}

            # 2. Analytic expected fixed-template score E_beta[Delta log p] (cid5)
            fixed_cid5 = float(a_cid @ mu - 0.5 * mu @ G_cid @ mu)
            trace_pen = float(0.5 * np.trace(G_cid @ Gamma))
            g_vec = a_cid - G_cid @ mu
            sd_cid5 = float(np.sqrt(max(0.0, float(g_vec @ Gamma @ g_vec + 0.5 * np.trace(G_cid @ Gamma @ G_cid @ Gamma)))))

            # 3. Integrated predictive density Delta log E_beta[p] WITH exact log det
            S_int = S + D_use @ Gamma @ D_use.T
            S_int = 0.5 * (S_int + S_int.T)
            sc_int = conditional_scores(y, S_int, t_vec, folds)
            d_int = {fk: float(sc_int[fk] - base_sc[fk]) for fk in base_sc}

            # 4. Paired zero-mean variance-broadening control (mu = 0, same Gamma!)
            sc_z0 = conditional_scores(y, S_int, np.zeros(len(k)), folds)
            d_z0 = {fk: float(sc_z0[fk] - base_sc[fk]) for fk in base_sc}
            d_mean_gain = {fk: float(sc_int[fk] - sc_z0[fk]) for fk in base_sc}

            # 5. Profiled amplitude on target (diagnostic)
            prof = profiled_template(y, C, X, t_vec)

            models_out[mname] = {
                "description": spec["description"],
                "beta": mu.tolist(),
                "se": np.sqrt(np.maximum(0.0, np.diag(Gamma))).tolist(),
                "plugin": _fold_sums(d_plug),
                "expected_fixed_cid5": {
                    "fixed_score": fixed_cid5,
                    "trace_penalty": trace_pen,
                    "expected_score": float(fixed_cid5 - trace_pen),
                    "sd_score": sd_cid5,
                },
                "integrated_total": _fold_sums(d_int),
                "integrated_zero_mean_broadening": _fold_sums(d_z0),
                "integrated_mean_pattern_gain": _fold_sums(d_mean_gain),
                "profiled_amplitude_diagnostic": prof,
            }
        out_by_nuis[nuis_key] = models_out

    return {
        "n_rows": int(len(k)),
        "n_cids": int(rows.CID.nunique()),
        "response_kind": response_kind,
        "covariance_min_eigenvalue_mag2": float(np.linalg.eigvalsh(C)[0]),
        "results": out_by_nuis,
    }


def run_frozen_target_transport(
    s: dict[str, Any],
    feat: Any,
    repro: dict[str, Any],
    runtime: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]]:
    """Build strictly source-selected models (locked before touching SN) and evaluate on frozen Pantheon+."""
    t0 = time.monotonic()
    r171 = json.loads((R171_OUT / "R171_RESULTS.json").read_text())
    r171_f = json.loads((R171_OUT / "R171_FOLLOWUP_RESULTS.json").read_text())
    r171_u = json.loads((R171_OUT / "R171_UNCERTAINTY_RESULTS.json").read_text())

    d = make_data()
    k_prim = np.array(r171["variants"]["primary"]["target_row_indices"], dtype=np.int64)
    k_170 = np.array(r171_f["fixed_common_target"]["row_indices"], dtype=np.int64)

    fits = runtime["fits"]
    rcovs = runtime["runtime_covs"]
    sel = repro["source_only_selections"]

    # Source-only locked shrinkage scales (ZERO Pantheon+ data involved!)
    sig_tf_single = float(sel["TF_eb_sigma_stf_mle_N2"])     # 0.03 from TF internal marginal likelihood
    sig_fp_single = float(sel["FP_eb_sigma_stf_mle_N2"])     # 0.0 from FP internal marginal likelihood
    sig_tf_cross = float(sel["TF_to_FP_best_sigma_stf_N2"])  # 0.005 from TF -> FP cross-method source transfer
    sig_fp_cross = float(sel["FP_to_TF_best_sigma_stf_N2"])  # 0.005 from FP -> TF cross-method source transfer

    # Build clean homogeneous sub-cohorts (strictly source-only, unbalanced 1/v since northern/clean subset)
    bd_tf = runtime["base_data"]["TF"]
    tf_idx = runtime["tf_idx"]
    sub_tf = feat.iloc[tf_idx]
    m_tf_clean = (
        (sub_tf["tf_w_legacy"].to_numpy(float) == 0.0)
        & (sub_tf["btf_elg_hi_share"].fillna(1.0).to_numpy(float) == 0.0)
        & (sub_tf["btf_low_qual_share"].fillna(1.0).to_numpy(float) == 0.0)
    )
    Z_tc, _ = build_source_nuisance(s, feat, tf_idx[m_tf_clean], "TF", "N2")
    f_tf_clean = weighted_fit(bd_tf["y"][m_tf_clean], Z_tc, bd_tf["D"][m_tf_clean], bd_tf["v_work"][m_tf_clean])

    m_tf_riz = sub_tf["tf_w_riz_only"].to_numpy(float) == 1.0
    Z_tr, _ = build_source_nuisance(s, feat, tf_idx[m_tf_riz], "TF", "N0")
    f_tf_riz = weighted_fit(bd_tf["y"][m_tf_riz], Z_tr, bd_tf["D"][m_tf_riz], bd_tf["v_work"][m_tf_riz])

    bd_fp = runtime["base_data"]["FP"]
    fp_idx = runtime["fp_idx"]
    sub_fp = feat.iloc[fp_idx]
    m_fp_sdss = sub_fp["fp_w_sdss"].to_numpy(float) == 1.0
    Z_fs, _ = build_source_nuisance(s, feat, fp_idx[m_fp_sdss], "FP", "N0")
    f_fp_sdss = weighted_fit(bd_fp["y"][m_fp_sdss], Z_fs, bd_fp["D"][m_fp_sdss], bd_fp["v_work"][m_fp_sdss])

    # Assemble locked source-only model registry
    models: dict[str, dict[str, Any]] = {}
    for method in ("FP", "TF"):
        # R171 baseline (exact control)
        models[f"{method}_R171_N0_diag"] = {
            "beta": fits[method]["N0"]["beta"],
            "cov": rcovs[method]["N0"]["cov_diag"],
            "description": f"R171 baseline {method} (N0 z-bins, diagonal working PV floor)",
        }
        # R171 N0 with exact physical CORAS + grouped-FP + sub-survey 0.05mag calibration cov
        models[f"{method}_N0_CORAS_cal"] = {
            "beta": fits[method]["N0"]["beta"],
            "cov": rcovs[method]["N0"]["cov_phys_cal"],
            "description": f"{method} N0 with exact meas*grp + 256-CORAS + 0.05mag sub-survey ZP cov",
        }
        # Exogenous source-only nuisance hierarchy (with exact CORAS + grouped-FP covariance!)
        for lvl, desc in (
            ("N1", "exogenous sub-indicator zero-point shares profiled"),
            ("N2", "sub-indicator ZPs + radial z-slopes profiled"),
            ("N3", "N2 + member-vs-group velocity & multiplicity"),
            ("N4", "N3 + exogenous quality/mask shares"),
        ):
            models[f"{method}_{lvl}_CORAS"] = {
                "beta": fits[method][lvl]["beta"],
                "cov": rcovs[method][lvl]["cov_phys_grp"],
                "description": f"{method} {lvl} ({desc}), exact meas*grp + CORAS cov",
            }
        # Source-only single-method Empirical Bayes (sigma_STF selected by own source marginal likelihood!)
        sig_single = sig_fp_single if method == "FP" else sig_tf_single
        mu_s, G_s = _eb_shrink(fits[method]["N2"]["beta"], rcovs[method]["N2"]["cov_phys_grp"], sig_single)
        models[f"{method}_N2_EB_single_mle"] = {
            "beta": mu_s,
            "cov": G_s,
            "description": f"{method} N2 CORAS + source-only single-method EB MLE (sigma_STF={sig_single:g})",
        }
        # Source-only cross-method Empirical Bayes (sigma_STF selected strictly by FP<->TF 47-cell cross-transfer!)
        sig_cross = sig_fp_cross if method == "FP" else sig_tf_cross
        mu_c, G_c = _eb_shrink(fits[method]["N2"]["beta"], rcovs[method]["N2"]["cov_phys_grp"], sig_cross)
        models[f"{method}_N2_EB_cross_source"] = {
            "beta": mu_c,
            "cov": G_c,
            "description": f"{method} N2 CORAS + source-only FP<->TF cross-selected EB (sigma_STF={sig_cross:g})",
        }
        # Bulk-only (sigma_STF = 0, motivated directly by FP EB MLE == 0 and TF->FP STF rejection)
        mu_b0, G_b0 = _eb_shrink(fits[method]["N2"]["beta"], rcovs[method]["N2"]["cov_phys_grp"], 0.0)
        models[f"{method}_N2_bulk_only_CORAS"] = {
            "beta": mu_b0,
            "cov": G_b0,
            "description": f"{method} N2 CORAS bulk-only (STF = 0, motivated by source-only FP MLE=0 & TF->FP STF failure)",
        }

    # Homogeneous single-instrument diagnostic models
    models["TF_clean_BTF_elgWi_Q4_N2"] = {
        "beta": f_tf_clean["beta"],
        "cov": f_tf_clean["cov"],
        "description": f"Homogeneous clean BTF only (n={int(m_tf_clean.sum())}, elgWi<=0.025, Q>=4, N2)",
    }
    models["TF_pure_riz_optical_N0"] = {
        "beta": f_tf_riz["beta"],
        "cov": f_tf_riz["cov"],
        "description": f"Homogeneous pure optical SDSS riz BTF (n={int(m_tf_riz.sum())}, northern footprint)",
    }
    models["FP_pure_SDSS_N0"] = {
        "beta": f_fp_sdss["beta"],
        "cov": f_fp_sdss["cov"],
        "description": f"Homogeneous pure SDSS FP (n={int(m_fp_sdss.sum())}, northern footprint)",
    }

    # Evaluate on BOTH frozen targets (primary 239/196 and intersection 170/140) + full_doppler check on primary
    eval_prim = evaluate_models_on_target(d, k_prim, models, response_kind="endpoint")
    eval_170 = evaluate_models_on_target(d, k_170, models, response_kind="endpoint")
    eval_prim_fd = evaluate_models_on_target(
        d,
        k_prim,
        {k: models[k] for k in ("FP_R171_N0_diag", "TF_R171_N0_diag", "FP_N2_EB_cross_source", "TF_N2_EB_cross_source")},
        response_kind="full_doppler",
    )

    # Exact R171 parity assertions
    r171_fp_plug = r171["variants"]["primary"]["predictive"]["survey_radial"]["dependent_fivefold_sum"]["cid5"]["FP"]
    r171_tf_plug = r171["variants"]["primary"]["predictive"]["survey_radial"]["dependent_fivefold_sum"]["cid5"]["TF"]
    r171_fp_int = r171_u["integrated_source_uncertainty"]["results"]["survey_radial"]["FP_unshrunk_working_normal"]["dependent_cid5_sum"]
    r171_tf_int = r171_u["integrated_source_uncertainty"]["results"]["survey_radial"]["TF_unshrunk_working_normal"]["dependent_cid5_sum"]

    got_fp_plug = eval_prim["results"]["survey_radial"]["FP_R171_N0_diag"]["plugin"]["cid5_sum"]
    got_tf_plug = eval_prim["results"]["survey_radial"]["TF_R171_N0_diag"]["plugin"]["cid5_sum"]
    got_fp_int = eval_prim["results"]["survey_radial"]["FP_R171_N0_diag"]["integrated_total"]["cid5_sum"]
    got_tf_int = eval_prim["results"]["survey_radial"]["TF_R171_N0_diag"]["integrated_total"]["cid5_sum"]

    parity_errs = {
        "FP_plugin_abs_err": float(abs(got_fp_plug - r171_fp_plug)),
        "TF_plugin_abs_err": float(abs(got_tf_plug - r171_tf_plug)),
        "FP_integrated_abs_err": float(abs(got_fp_int - r171_fp_int)),
        "TF_integrated_abs_err": float(abs(got_tf_int - r171_tf_int)),
    }
    if max(parity_errs.values()) > 1e-10:
        raise AssertionError(f"R171 frozen target parity failed: {parity_errs}")

    # Strict holdout verification: if selecting among the locked models via inner-to-outer / RA-quadrant split
    out = {
        "schema": "htt.r172.frozen_target_transport/1",
        "zero_target_leakage_in_source_selection": True,
        "r171_exact_parity_check": {
            "expected_r171": {
                "FP_plugin_cid5": r171_fp_plug,
                "TF_plugin_cid5": r171_tf_plug,
                "FP_integrated_cid5": r171_fp_int,
                "TF_integrated_cid5": r171_tf_int,
            },
            "max_abs_err": float(max(parity_errs.values())),
            **parity_errs,
        },
        "source_selected_hyperparameters": {
            "FP_single_eb_sigma_stf": sig_fp_single,
            "TF_single_eb_sigma_stf": sig_tf_single,
            "FP_cross_source_sigma_stf": sig_fp_cross,
            "TF_cross_source_sigma_stf": sig_tf_cross,
        },
        "primary_239rows_196cids_endpoint": eval_prim,
        "common_170rows_140cids_endpoint": eval_170,
        "primary_239rows_196cids_full_doppler_sensitivity": eval_prim_fd,
        "covariance_contract": (
            "Pantheon+ STAT+SYS covariance is used unaltered (zero PV subtraction, zero eigenvalue clipping). "
            "Integrated scores set the unknown CF4-SN cross-block to zero as a hypothetical working scenario only, "
            "retain exact model-dependent log determinants, and always report zero-mean broadening separately from mean-pattern gain."
        ),
        "elapsed_seconds": float(time.monotonic() - t0),
    }
    return out, d, models
