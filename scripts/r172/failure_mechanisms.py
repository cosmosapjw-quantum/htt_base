"""Step 2B (Axis C): Quantitative mechanistic attribution of TF-to-SN and FP-vs-TF transport discrepancies.

Evaluates four concrete source-only mechanisms (M1-M4) with zero Pantheon+ tuning:
  M1: Sub-indicator zero-point & radial-tilt projection + realistic low-D calibration witness vs R171 94-cell LP
      + cell-by-cell/sky-region localization of TF's STF excess (q4 = sqrt(2) n_x n_z).
  M2: Group-member velocity (kcf4tfgroup/kcf4fpgroup Vcmb vs group gVcmb) and 571-group bridge composition mismatch.
  M3: Exact 256-realization CORAS correlated cosmic PV covariance (100% matched on 4,817 FP & 2,222 TF groups)
      + R159 1.175x grouped-FP variance factor + sub-survey calibration covariance + source-only EB posterior.
  M4: Published SDSS Malmquist toggle (DMc75 vs DM100), In==1 mask, elgWi/quality subsets, and rejected-row
      sensitivity (kcf4btfdistances flag==0, k6dfgsrev rej==1).
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import healpy as hp
import numpy as np
import pandas as pd
from scipy.optimize import linprog

from scripts.r159.p2_tf_dipole import _load_coras
from scripts.r171.run_joint import OUT as R171_OUT, bridge_analysis, serial
from scripts.r171.transport import (
    A_MAG,
    C_KMS,
    Z_EDGES,
    balanced_precision,
    contrast_calibration_radius,
    onehot,
    response,
    stf,
    weighted_fit,
)
from scripts.r172.raw_indicator_audit import OUT, audit_raw_edd_tables, cf4_fV_from_vcmb
from scripts.r172.source_reproducibility import (
    BULK_PRIOR_SD,
    build_source_nuisance,
    make_source_folds,
    woodbury_conditional_scores,
)

GROUPED_FP_VAR_FACTOR_R159 = 1.1749  # From R159 P4 SDSS 256-mock grouped variance ratio


def k_cf4_mag_per_kms(z: np.ndarray) -> np.ndarray:
    """Exact CF4 response derivative d(5 log10 fV)/du in mag / (km/s)."""
    z = np.asarray(z, dtype=float)
    q0 = 0.27 / 2.0 - 0.73
    a = (1.0 - q0) / 2.0
    b = -(1.0 - q0 - 3.0 * q0 * q0 + 1.0) / 6.0
    f = 1.0 + a * z + b * z * z
    return A_MAG * (1.0 + z) * (1.0 / z + (a + 2.0 * b * z) / f) / C_KMS


def constrained_calibration_test(
    delta: np.ndarray,
    cov_diff: np.ndarray,
    L_cal: np.ndarray,
    col_names: list[str],
    bounds_mag: tuple[float, ...] = (0.05, 0.10, 0.20),
) -> dict[str, Any]:
    """Evaluate how much of an 8D contrast `delta` a low-D calibration matrix `L_cal` can explain."""
    m = L_cal.shape[1]
    rank = int(np.linalg.matrix_rank(L_cal))
    ci_diff = np.linalg.inv(cov_diff)
    chi2_init = float(delta @ ci_diff @ delta)
    chi2_stf_init = float(delta[3:] @ np.linalg.solve(cov_diff[3:, 3:], delta[3:]))

    # Unconstrained GLS projection onto span(L_cal)
    F = L_cal.T @ ci_diff @ L_cal
    if np.linalg.cond(F) < 1e12:
        theta_gls = np.linalg.solve(F, L_cal.T @ ci_diff @ delta)
        resid = delta - L_cal @ theta_gls
        chi2_after = float(resid @ ci_diff @ resid)
        chi2_stf_after = float(resid[3:] @ np.linalg.solve(cov_diff[3:, 3:], resid[3:]))
        max_abs_theta = float(np.max(np.abs(theta_gls)))
    else:
        theta_gls = np.linalg.lstsq(L_cal, delta, rcond=None)[0]
        resid = delta - L_cal @ theta_gls
        chi2_after = float(resid @ ci_diff @ resid)
        chi2_stf_after = float(resid[3:] @ np.linalg.solve(cov_diff[3:, 3:], resid[3:]))
        max_abs_theta = float(np.max(np.abs(theta_gls)))

    # Exact LP witness if rank == 8 (smallest L_inf amplitude that exactly erases delta)
    lp_exact: dict[str, Any]
    if rank == len(delta):
        obj = np.r_[np.zeros(m), 1.0]
        aub = np.vstack((np.column_stack((np.eye(m), -np.ones(m))), np.column_stack((-np.eye(m), -np.ones(m)))))
        r = linprog(
            obj,
            A_ub=aub,
            b_ub=np.zeros(2 * m),
            A_eq=np.column_stack((L_cal, np.zeros(len(delta)))),
            b_eq=np.asarray(delta, float),
            bounds=[(None, None)] * m + [(0.0, None)],
            method="highs",
        )
        if r.success:
            lp_exact = {
                "status": "solved",
                "radius_mag_or_unit": float(r.x[-1]),
                "witness": dict(zip(col_names, map(float, r.x[:-1]))),
                "max_abs_residual": float(np.max(np.abs(L_cal @ r.x[:-1] - delta))),
            }
        else:
            lp_exact = {"status": "infeasible", "message": r.message}
    else:
        lp_exact = {"status": "underdetermined_rank_lt_8", "rank": rank}

    # Bounded-amplitude marginalization: add Sigma_cal = sigma^2 I to cov_diff
    marginalized = {}
    for sig in bounds_mag:
        C_tot = cov_diff + (sig**2) * (L_cal @ L_cal.T)
        marginalized[f"{sig:g}"] = {
            "chi2_8": float(delta @ np.linalg.solve(C_tot, delta)),
            "chi2_5_stf": float(delta[3:] @ np.linalg.solve(C_tot[3:, 3:], delta[3:])),
        }

    return {
        "n_params": m,
        "param_names": col_names,
        "response_rank": rank,
        "chi2_8_before": chi2_init,
        "chi2_8_after_unconstrained_gls": chi2_after,
        "chi2_5_stf_before": chi2_stf_init,
        "chi2_5_stf_after_unconstrained_gls": chi2_stf_after,
        "gls_theta": dict(zip(col_names, map(float, theta_gls))),
        "gls_max_abs_theta": max_abs_theta,
        "residual_beta_after_gls": resid.tolist(),
        "lp_exact_erasure": lp_exact,
        "marginalized_chi2_by_prior_sd": marginalized,
    }


def run_failure_mechanisms(
    tables: dict[str, pd.DataFrame],
    s: dict[str, Any],
    feat: pd.DataFrame,
    out_dir: Path = OUT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run Axis C (M1-M4) and return (results_json, runtime_objects_for_step3)."""
    t0 = time.monotonic()
    r171 = json.loads((R171_OUT / "R171_RESULTS.json").read_text())
    prim_support = r171["variants"]["primary"]["support"]
    prim_cells = [int(x["cell"]) for x in prim_support]
    mass = {int(x["cell"]): float(x["target_mass"]) for x in prim_support}

    g = s["g"]
    q = s["q"]
    z = s["z"]
    n = s["n"]
    ra = g.RA.to_numpy(float)
    dec = g.DE.to_numpy(float)
    pix = hp.ang2pix(2, ra, dec, lonlat=True)
    b = np.digitize(z, Z_EDGES) - 1
    cell = 4 * pix + b

    in_prim = (z > 0.023) & (z <= 0.05) & s["eligible"] & s["no"] & np.isin(cell, prim_cells)
    fp_idx = np.flatnonzero(in_prim & s["fp"] & ~s["tf"])
    tf_idx = np.flatnonzero(in_prim & s["tf"] & ~s["fp"])

    # Prepare primary arrays & N0..N3 balanced fits (reproducing R171 N0 exactly!)
    fits: dict[str, dict[str, Any]] = {}
    base_data: dict[str, dict[str, Any]] = {}
    for method, idx, dm_c, err_c in (
        ("FP", fp_idx, "DM_FP", "eDM_FP"),
        ("TF", tf_idx, "DM_TFR", "eDM_TFR"),
    ):
        D = response(z[idx], n[idx], "cf4")
        yy = 5.0 * np.log10(g.fV.to_numpy()[idx]) - q[dm_c].to_numpy()[idx]
        v_meas = q[err_c].to_numpy()[idx] ** 2
        v_work = v_meas + (A_MAG * 250.0 / (C_KMS * z[idx])) ** 2
        w_bal = balanced_precision(cell[idx], v_work, mass)
        base_data[method] = dict(idx=idx, D=D, y=yy, v_meas=v_meas, v_work=v_work, w_bal=w_bal, cell=cell[idx])

        fits[method] = {}
        for lvl in ("N0", "N1", "N2", "N3", "N4"):
            Z, znames = build_source_nuisance(s, feat, idx, method, lvl)
            f = weighted_fit(yy, Z, D, v_work, w_bal)
            f["Z"] = Z
            f["nuisance_names"] = znames
            fits[method][lvl] = f

        # Strict R171 parity check on N0
        r171_beta = np.array(r171["variants"]["primary"]["source"][method]["beta"])
        if not np.allclose(fits[method]["N0"]["beta"], r171_beta, atol=1e-11, rtol=0.0):
            raise AssertionError(f"R171 primary {method} beta parity failed")

    # ---- M3 first: exact 256-realization CORAS correlated cosmic PV covariance (needed for M1 Mahalanobis too!) ----
    coras_map, coras_res = _load_coras()
    coras_draws: dict[str, dict[str, np.ndarray]] = {"FP": {}, "TF": {}}
    m3_covs: dict[str, Any] = {}
    runtime_covs: dict[str, dict[str, np.ndarray]] = {"FP": {}, "TF": {}}

    for method in ("FP", "TF"):
        bd = base_data[method]
        idx = bd["idx"]
        pgcs = g.pgc.to_numpy()[idx]
        pos = np.array([coras_map.get(int(p), -1) for p in pgcs], dtype=np.int64)
        if np.any(pos < 0):
            raise ValueError(f"{method} has groups missing from CORAS sites")
        k_vec = k_cf4_mag_per_kms(z[idx])
        y_pv_draws = coras_res[:, pos] * k_vec[None, :]  # (256, N) mag

        m3_covs[method] = {}
        for lvl in ("N0", "N1", "N2", "N3", "N4"):
            amap = fits[method][lvl]["amap"]
            beta = fits[method][lvl]["beta"]
            b_draws = y_pv_draws @ amap.T  # (256, 8)
            coras_draws[method][lvl] = b_draws
            cov_coras = np.cov(b_draws, rowvar=False, ddof=1)
            cov_meas = (amap * bd["v_meas"][None, :]) @ amap.T
            cov_meas_grp = cov_meas * (GROUPED_FP_VAR_FACTOR_R159 if method == "FP" else 1.0)
            cov_phys = cov_meas + cov_coras
            cov_phys_grp = cov_meas_grp + cov_coras
            cov_diag = fits[method][lvl]["cov"]

            # Sub-survey zero-point calibration covariance (0.05 mag independent prior on sub-indicator shares)
            sub_f = feat.iloc[idx]
            if method == "TF":
                S_sub = np.column_stack((
                    sub_f["tf_w_w1_only"].to_numpy(float),
                    sub_f["tf_w_riz_w1_both"].to_numpy(float),
                    sub_f["tf_w_legacy"].to_numpy(float),
                ))
            else:
                S_sub = np.column_stack((
                    sub_f["fp_w_6df"].to_numpy(float),
                    sub_f["fp_w_other"].to_numpy(float),
                ))
            # For N0 (where sub-surveys are NOT profiled), sub-survey ZP shifts leak through amap!
            # For N1..N3 (where sub-surveys ARE profiled), amap @ S_sub == 0 identically (verified!).
            J_sub = amap @ (-S_sub)
            cov_cal_0p05 = (0.05**2) * (J_sub @ J_sub.T)
            cov_phys_cal = cov_phys_grp + cov_cal_0p05

            runtime_covs[method][lvl] = {
                "cov_diag": cov_diag,
                "cov_meas": cov_meas,
                "cov_coras": cov_coras,
                "cov_phys": cov_phys,
                "cov_phys_grp": cov_phys_grp,
                "cov_phys_cal": cov_phys_cal,
                "J_sub_max_abs": float(np.max(np.abs(J_sub))),
            }
            m3_covs[method][lvl] = {
                "n_coras_matched": int(len(idx)),
                "se_diag_working": np.sqrt(np.diag(cov_diag)).tolist(),
                "se_meas_plus_coras": np.sqrt(np.diag(cov_phys)).tolist(),
                "se_meas_grp_plus_coras": np.sqrt(np.diag(cov_phys_grp)).tolist(),
                "se_plus_subsurvey_0p05mag": np.sqrt(np.diag(cov_phys_cal)).tolist(),
                "J_sub_max_abs": float(np.max(np.abs(J_sub))),
                "chi2_8_diag_working": float(beta @ np.linalg.solve(cov_diag, beta)),
                "chi2_8_meas_plus_coras": float(beta @ np.linalg.solve(cov_phys, beta)),
                "chi2_8_meas_grp_plus_coras": float(beta @ np.linalg.solve(cov_phys_grp, beta)),
                "chi2_8_plus_cal0p05": float(beta @ np.linalg.solve(cov_phys_cal, beta)),
                "chi2_5_stf_diag_working": float(beta[3:] @ np.linalg.solve(cov_diag[3:, 3:], beta[3:])),
                "chi2_5_stf_meas_plus_coras": float(beta[3:] @ np.linalg.solve(cov_phys[3:, 3:], beta[3:])),
                "chi2_5_stf_meas_grp_plus_coras": float(beta[3:] @ np.linalg.solve(cov_phys_grp[3:, 3:], beta[3:])),
                "chi2_5_stf_plus_cal0p05": float(beta[3:] @ np.linalg.solve(cov_phys_cal[3:, 3:], beta[3:])),
            }

    # Shared-CORAS cancellation in FP - TF difference!
    fp_tf_diff_m3: dict[str, Any] = {}
    for lvl in ("N0", "N1", "N2", "N3", "N4"):
        db = fits["FP"][lvl]["beta"] - fits["TF"][lvl]["beta"]
        cov_diff_indep = runtime_covs["FP"][lvl]["cov_diag"] + runtime_covs["TF"][lvl]["cov_diag"]
        cov_diff_coras = np.cov(coras_draws["FP"][lvl] - coras_draws["TF"][lvl], rowvar=False, ddof=1)
        cov_diff_phys = (
            runtime_covs["FP"][lvl]["cov_meas"] * GROUPED_FP_VAR_FACTOR_R159
            + runtime_covs["TF"][lvl]["cov_meas"]
            + cov_diff_coras
        )
        cov_fp_pv250 = (
            fits["FP"][lvl]["amap"] * (base_data["FP"]["v_work"] - base_data["FP"]["v_meas"])[None, :]
        ) @ fits["FP"][lvl]["amap"].T
        cov_tf_pv250 = (
            fits["TF"][lvl]["amap"] * (base_data["TF"]["v_work"] - base_data["TF"]["v_meas"])[None, :]
        ) @ fits["TF"][lvl]["amap"].T
        cov_diff_phys_plus_250 = cov_diff_phys + cov_fp_pv250 + cov_tf_pv250
        fp_tf_diff_m3[lvl] = {
            "delta_beta_FP_minus_TF": db.tolist(),
            "chi2_8_indep_diag_working": float(db @ np.linalg.solve(cov_diff_indep, db)),
            "chi2_8_shared_coras_cancel": float(db @ np.linalg.solve(cov_diff_phys, db)),
            "chi2_8_shared_coras_plus_250kms_floor": float(db @ np.linalg.solve(cov_diff_phys_plus_250, db)),
            "chi2_5_stf_indep_diag_working": float(db[3:] @ np.linalg.solve(cov_diff_indep[3:, 3:], db[3:])),
            "chi2_5_stf_shared_coras_cancel": float(db[3:] @ np.linalg.solve(cov_diff_phys[3:, 3:], db[3:])),
            "chi2_5_stf_shared_coras_plus_250kms_floor": float(
                db[3:] @ np.linalg.solve(cov_diff_phys_plus_250[3:, 3:], db[3:])
            ),
            "coras_diff_trace_over_sum_trace": float(
                np.trace(cov_diff_coras)
                / (np.trace(runtime_covs["FP"][lvl]["cov_coras"]) + np.trace(runtime_covs["TF"][lvl]["cov_coras"]))
            ),
        }

    # ---- M1: Sub-indicator zero-point & radial-tilt projection + realistic low-D calibration witness + cell localization ----
    sub_fp = feat.iloc[fp_idx]
    sub_tf = feat.iloc[tf_idx]
    z_fp_c = (z[fp_idx] - float(np.mean(z[fp_idx]))) / 0.01
    z_tf_c = (z[tf_idx] - float(np.mean(z[tf_idx]))) / 0.01

    a_fp0 = fits["FP"]["N0"]["amap"]
    a_tf0 = fits["TF"]["N0"]["amap"]
    delta0 = fits["FP"]["N0"]["beta"] - fits["TF"]["N0"]["beta"]
    cov_diff_phys_N0 = (
        runtime_covs["FP"]["N0"]["cov_meas"] * GROUPED_FP_VAR_FACTOR_R159
        + runtime_covs["TF"]["N0"]["cov_meas"]
        + np.cov(coras_draws["FP"]["N0"] - coras_draws["TF"]["N0"], rowvar=False, ddof=1)
    )

    # 5 sub-survey zero-point columns (sign: shifting DM by +theta shifts y_CF4 by -theta, so delta = y_FP - y_TF shifts by -a_fp S_fp + a_tf S_tf)
    S_fp_zp = np.column_stack((sub_fp["fp_w_6df"].to_numpy(float), sub_fp["fp_w_other"].to_numpy(float)))
    S_tf_zp = np.column_stack((
        sub_tf["tf_w_w1_only"].to_numpy(float),
        sub_tf["tf_w_riz_w1_both"].to_numpy(float),
        sub_tf["tf_w_legacy"].to_numpy(float),
    ))
    L_5zp = np.column_stack((-a_fp0 @ S_fp_zp, a_tf0 @ S_tf_zp))
    names_5zp = ["DM_6dF_vs_SDSS", "DM_otherFP_vs_SDSS", "DM_W1_vs_riz", "DM_rizW1_vs_riz", "DM_legacyTF_vs_riz"]

    # 10 sub-survey zero-point + linear z-slope (per 0.01 in z) columns
    S_fp_sl = np.column_stack((z_fp_c * sub_fp["fp_w_6df"].to_numpy(float), z_fp_c * sub_fp["fp_w_other"].to_numpy(float)))
    S_tf_sl = np.column_stack((
        z_tf_c * sub_tf["tf_w_w1_only"].to_numpy(float),
        z_tf_c * sub_tf["tf_w_riz_w1_both"].to_numpy(float),
        z_tf_c * sub_tf["tf_w_legacy"].to_numpy(float),
    ))
    L_10zpsl = np.column_stack((L_5zp, -a_fp0 @ S_fp_sl, a_tf0 @ S_tf_sl))
    names_10zpsl = names_5zp + [f"{nm}_zslope0p01" for nm in names_5zp]

    # Also test R171's 94-cell LP witness AFTER N2 sub-survey profiling (does sub-survey profiling shrink or widen the needed cell radius?)
    lp_n0 = contrast_calibration_radius(delta0, a_fp0, base_data["FP"]["cell"], a_tf0, base_data["TF"]["cell"])
    delta_n2 = fits["FP"]["N2"]["beta"] - fits["TF"]["N2"]["beta"]
    lp_n2 = contrast_calibration_radius(
        delta_n2, fits["FP"]["N2"]["amap"], base_data["FP"]["cell"], fits["TF"]["N2"]["amap"], base_data["TF"]["cell"]
    )

    # Cell-by-cell & sky-region localization of TF's q4 (beta[6] = +8.39) excess!
    # Contribution of each of the 47 cells to beta_TF[6] (q4 = sqrt(2) n_x n_z) and to beta_TF[6] - beta_FP[6]
    y_tf0_res = base_data["TF"]["y"] - fits["TF"]["N0"]["Z"] @ fits["TF"]["N0"]["nuisance_beta"]
    y_fp0_res = base_data["FP"]["y"] - fits["FP"]["N0"]["Z"] @ fits["FP"]["N0"]["nuisance_beta"]
    contrib_cells = []
    for c in prim_cells:
        mt = base_data["TF"]["cell"] == c
        mf = base_data["FP"]["cell"] == c
        c_tf_q4 = float(a_tf0[6, mt] @ base_data["TF"]["y"][mt])
        c_fp_q4 = float(a_fp0[6, mf] @ base_data["FP"]["y"][mf])
        ra_c = float(np.degrees(np.arctan2(np.mean(n[tf_idx[mt], 1]), np.mean(n[tf_idx[mt], 0]))) % 360.0)
        dec_c = float(np.degrees(np.arcsin(np.clip(np.mean(n[tf_idx[mt], 2]), -1.0, 1.0))))
        q4_mean = float(np.mean(stf(n[tf_idx[mt]])[:, 3]))
        contrib_cells.append({
            "cell": int(c),
            "z_bin": int(c % 4),
            "ra_deg": ra_c,
            "dec_deg": dec_c,
            "mean_q4": q4_mean,
            "n_tf": int(mt.sum()),
            "n_fp": int(mf.sum()),
            "tf_mean_y_res_mag": float(np.mean(y_tf0_res[mt])),
            "fp_mean_y_res_mag": float(np.mean(y_fp0_res[mf])),
            "tf_minus_fp_mean_y_res_mag": float(np.mean(y_tf0_res[mt]) - np.mean(y_fp0_res[mf])),
            "tf_q4_contrib": c_tf_q4,
            "fp_q4_contrib": c_fp_q4,
            "tf_minus_fp_q4_contrib": float(c_tf_q4 - c_fp_q4),
            "tf_share_riz_only": float(sub_tf["tf_w_riz_only"].to_numpy(float)[mt].mean()),
            "tf_share_legacy": float(sub_tf["tf_w_legacy"].to_numpy(float)[mt].mean()),
        })
    contrib_cells.sort(key=lambda r: abs(r["tf_minus_fp_q4_contrib"]), reverse=True)

    # Quadrant & ALFALFA strip leave-out check on TF_prim beta[6]
    ra_tf = ra[tf_idx]
    dec_tf = dec[tf_idx]
    in_alfalfa_tf = (dec_tf >= 0.0) & (dec_tf <= 38.0)
    region_checks = {}
    for rname, rmask in (
        ("exclude_ALFALFA_0_38", ~in_alfalfa_tf),
        ("only_ALFALFA_0_38", in_alfalfa_tf),
        ("exclude_Fall_RA_300_60_Dec_gt_0", ~(((ra_tf >= 300.0) | (ra_tf <= 60.0)) & (dec_tf >= 0.0))),
        ("exclude_Spring_RA_120_240_Dec_gt_0", ~((ra_tf >= 120.0) & (ra_tf <= 240.0) & (dec_tf >= 0.0))),
        ("only_Dec_lt_0", dec_tf < 0.0),
        ("only_Dec_ge_0", dec_tf >= 0.0),
    ):
        if int(rmask.sum()) >= 50:
            Z_r, _ = build_source_nuisance(s, feat, tf_idx[rmask], "TF", "N1")
            fr = weighted_fit(base_data["TF"]["y"][rmask], Z_r, base_data["TF"]["D"][rmask], base_data["TF"]["v_work"][rmask])
            region_checks[rname] = {
                "n": int(rmask.sum()),
                "beta": fr["beta"].tolist(),
                "se_working": np.sqrt(np.diag(fr["cov"])).tolist(),
                "chi2_5_stf": float(fr["beta"][3:] @ np.linalg.solve(fr["cov"][3:, 3:], fr["beta"][3:])),
                "condition": fr["condition"],
            }

    m1_out = {
        "fitted_subsurvey_offsets_N1": {
            "TF_N1": dict(zip(fits["TF"]["N1"]["nuisance_names"], map(float, fits["TF"]["N1"]["nuisance_beta"]))),
            "FP_N1": dict(zip(fits["FP"]["N1"]["nuisance_names"], map(float, fits["FP"]["N1"]["nuisance_beta"]))),
        },
        "beta_shift_N0_to_N1_and_N2": {
            "TF_N0": fits["TF"]["N0"]["beta"].tolist(),
            "TF_N1": fits["TF"]["N1"]["beta"].tolist(),
            "TF_N2": fits["TF"]["N2"]["beta"].tolist(),
            "FP_N0": fits["FP"]["N0"]["beta"].tolist(),
            "FP_N1": fits["FP"]["N1"]["beta"].tolist(),
            "FP_N2": fits["FP"]["N2"]["beta"].tolist(),
        },
        "constrained_5param_subsurvey_zp": constrained_calibration_test(delta0, cov_diff_phys_N0, L_5zp, names_5zp),
        "constrained_10param_subsurvey_zp_and_zslope": constrained_calibration_test(delta0, cov_diff_phys_N0, L_10zpsl, names_10zpsl),
        "lp_94cell_radius_N0_repro_mag": lp_n0["radius_mag"],
        "lp_94cell_radius_after_N2_mag": lp_n2["radius_mag"],
        "top10_cells_driving_q4_contrast": contrib_cells[:10],
        "sky_region_localization_TF_N1": region_checks,
    }

    # ---- M2: Group-member velocity (kcf4tfgroup/kcf4fpgroup Vcmb) & Bridge (571 groups) audit ----
    br_mask = s["eligible"] & s["no"] & s["fp"] & s["tf"]
    br_idx = np.flatnonzero(br_mask)
    sub_br = feat.iloc[br_idx]
    dv_br = (sub_br["fp_vcmb_mem"] - sub_br["tf_vcmb_mem"]).dropna().to_numpy(float)
    dmag_br = (sub_br["fp_dmag_fV_mem_minus_grp"] - sub_br["tf_dmag_fV_mem_minus_grp"]).to_numpy(float)

    # Refit FP_prim and TF_prim replacing group fV with indicator-member fV(Vcmb_mem)!
    mem_vel_refit: dict[str, Any] = {}
    for method in ("FP", "TF"):
        bd = base_data[method]
        idx = bd["idx"]
        pref = method.lower()
        dmag_m = feat.iloc[idx][f"{pref}_dmag_fV_mem_minus_grp"].to_numpy(float)
        y_mem = bd["y"] + dmag_m  # y_mem = 5 log10(fV_mem) - DM_method
        f_mem_n0 = weighted_fit(y_mem, fits[method]["N0"]["Z"], bd["D"], bd["v_work"], bd["w_bal"])
        f_mem_n2 = weighted_fit(y_mem, fits[method]["N2"]["Z"], bd["D"], bd["v_work"], bd["w_bal"])
        mem_vel_refit[method] = {
            "n_changed_gt_0p01mag": int((np.abs(dmag_m) > 0.01).sum()),
            "dmag_quantiles_05_50_95": np.quantile(dmag_m, [0.05, 0.5, 0.95]).tolist(),
            "beta_N0_group_z": fits[method]["N0"]["beta"].tolist(),
            "beta_N0_member_z": f_mem_n0["beta"].tolist(),
            "max_abs_delta_beta_N0": float(np.max(np.abs(f_mem_n0["beta"] - fits[method]["N0"]["beta"]))),
            "beta_N2_member_z": f_mem_n2["beta"].tolist(),
            "max_abs_delta_beta_N2": float(np.max(np.abs(f_mem_n2["beta"] - fits[method]["N2"]["beta"]))),
        }

    # Test sub-survey-controlled Bridge (571 groups): does controlling sub-survey shares make Bridge angular model generalize?
    y_br = (q.DM_FP.to_numpy()[br_idx] - q.DM_TFR.to_numpy()[br_idx])
    v_br = q.eDM_FP.to_numpy()[br_idx] ** 2 + q.eDM_TFR.to_numpy()[br_idx] ** 2
    br_zbins, _ = onehot(np.digitize(z[br_idx], [0.023, 0.035, 0.05, 0.075]))
    br_sub = np.column_stack((
        sub_br["fp_w_6df"].to_numpy(float),
        sub_br["fp_w_other"].to_numpy(float),
        sub_br["tf_w_w1_only"].to_numpy(float),
        sub_br["tf_w_riz_w1_both"].to_numpy(float),
        sub_br["tf_w_legacy"].to_numpy(float),
        dmag_br,
    ))
    Z_br_sub = np.column_stack((br_zbins, br_sub))
    D_br_ang = np.column_stack((n[br_idx], stf(n[br_idx])))
    folds_br = make_source_folds(g.pgc.to_numpy()[br_idx], z[br_idx], ra[br_idx], dec[br_idx])
    lp_br_b0 = woodbury_conditional_scores(y_br, v_br, br_zbins, np.full(br_zbins.shape[1], 25.0), folds_br)
    lp_br_bsub = woodbury_conditional_scores(y_br, v_br, Z_br_sub, np.full(Z_br_sub.shape[1], 25.0), folds_br)
    lp_br_ang = woodbury_conditional_scores(
        y_br,
        v_br,
        np.column_stack((Z_br_sub, D_br_ang)),
        np.r_[np.full(Z_br_sub.shape[1], 25.0), np.full(8, 0.10**2)],
        folds_br,
    )
    f_br_sub = weighted_fit(y_br, Z_br_sub, D_br_ang, v_br)
    m2_out = {
        "bridge_571_member_velocity_diff": {
            "n_in_both_group_tables": int(len(dv_br)),
            "n_abs_dv_gt_100kms": int((np.abs(dv_br) > 100.0).sum()),
            "dv_FP_minus_TF_quantiles_05_25_50_75_95_kms": np.quantile(dv_br, [0.05, 0.25, 0.5, 0.75, 0.95]).tolist(),
            "dmag_fV_diff_quantiles_05_50_95": np.quantile(dmag_br, [0.05, 0.5, 0.95]).tolist(),
        },
        "bridge_vs_primary_composition_mismatch": {
            "bridge_tf_legacy_share": float(sub_br["tf_w_legacy"].mean()),
            "tf_prim_legacy_share": float(sub_tf["tf_w_legacy"].mean()),
            "bridge_fp_6df_share": float(sub_br["fp_w_6df"].mean()),
            "fp_prim_6df_share": float(sub_fp["fp_w_6df"].mean()),
            "bridge_fp_other_share": float(sub_br["fp_w_other"].mean()),
            "fp_prim_other_share": float(sub_fp["fp_w_other"].mean()),
        },
        "bridge_subsurvey_cv_vs_N0": {
            "pgc5_sum": float(sum(lp_br_bsub[k] - lp_br_b0[k] for k in lp_br_b0 if k.startswith("pgc5_"))),
            "sky5_sum": float(sum(lp_br_bsub[k] - lp_br_b0[k] for k in lp_br_b0 if k.startswith("sky5_"))),
            "RAquad_sum": float(sum(lp_br_bsub[k] - lp_br_b0[k] for k in lp_br_b0 if k.startswith("RAquad_"))),
        },
        "bridge_angular_given_subsurvey_cv_prior0p10": {
            "pgc5_sum": float(sum(lp_br_ang[k] - lp_br_bsub[k] for k in lp_br_bsub if k.startswith("pgc5_"))),
            "sky5_sum": float(sum(lp_br_ang[k] - lp_br_bsub[k] for k in lp_br_bsub if k.startswith("sky5_"))),
            "RAquad_sum": float(sum(lp_br_ang[k] - lp_br_bsub[k] for k in lp_br_bsub if k.startswith("RAquad_"))),
            "subsurvey_nuisance_beta_mag": dict(
                zip(
                    ["fp_6df", "fp_other", "tf_w1", "tf_both", "tf_legacy", "dmag_fV_diff"],
                    map(float, f_br_sub["nuisance_beta"][-6:]),
                )
            ),
        },
        "source_member_velocity_refit": mem_vel_refit,
    }

    # ---- M4: Published SDSS Malmquist toggle, In==1, elgWi<=0.025, and rejected-row sensitivity ----
    # (a) SDSS FP Malmquist toggle (replace DM_FP on pure-SDSS groups with uncorrected DM100 + 5log10(100/75))
    bd_fp = base_data["FP"]
    sdss_malm_delta = sub_fp["sdss_malm_delta_mean"].fillna(0.0).to_numpy(float) * sub_fp["fp_w_sdss"].to_numpy(float)
    # DM_corr - DM_uncorr = malm_delta -> y_uncorr = y_corr + sdss_malm_delta
    f_fp_nomalm = weighted_fit(bd_fp["y"] + sdss_malm_delta, fits["FP"]["N2"]["Z"], bd_fp["D"], bd_fp["v_work"], bd_fp["w_bal"])

    # (b) SDSS In == 1 mask only on FP_prim
    m_fp_inmask = sub_fp["sdss_out_mask_share"].fillna(0.0).to_numpy(float) == 0.0
    Z_fp_in, _ = build_source_nuisance(s, feat, fp_idx[m_fp_inmask], "FP", "N2")
    f_fp_inmask = weighted_fit(
        bd_fp["y"][m_fp_inmask], Z_fp_in, bd_fp["D"][m_fp_inmask], bd_fp["v_work"][m_fp_inmask],
        balanced_precision(bd_fp["cell"][m_fp_inmask], bd_fp["v_work"][m_fp_inmask], mass),
    )

    # (c) TF clean HI linewidth error (elgWi <= 0.025 and Q >= 4 among BTF; keep non-BTF or test BTF-clean only)
    bd_tf = base_data["TF"]
    m_tf_clean_btf = (sub_tf["tf_w_legacy"].to_numpy(float) == 0.0) & (sub_tf["btf_elg_hi_share"].fillna(1.0).to_numpy(float) == 0.0) & (sub_tf["btf_low_qual_share"].fillna(1.0).to_numpy(float) == 0.0)
    Z_tf_cl, _ = build_source_nuisance(s, feat, tf_idx[m_tf_clean_btf], "TF", "N2")
    f_tf_clean_btf = weighted_fit(bd_tf["y"][m_tf_clean_btf], Z_tf_cl, bd_tf["D"][m_tf_clean_btf], bd_tf["v_work"][m_tf_clean_btf])

    m_tf_elg_ok = (sub_tf["btf_elg_hi_share"].fillna(0.0).to_numpy(float) == 0.0)
    Z_tf_eok, _ = build_source_nuisance(s, feat, tf_idx[m_tf_elg_ok], "TF", "N2")
    f_tf_elg_ok = weighted_fit(bd_tf["y"][m_tf_elg_ok], Z_tf_eok, bd_tf["D"][m_tf_elg_ok], bd_tf["v_work"][m_tf_elg_ok])

    # (d) Rejected rows sensitivity: kcf4btfdistances flag == 0 and k6dfgsrev rej == 1 falling inside primary 47 cells!
    btf_rej = tables["kcf4btfdistances"]
    btf_rej = btf_rej[(btf_rej["flag"] == 0) & btf_rej["DM_av"].notna() & (btf_rej["DM_err"] > 0) & (btf_rej["v3k"] > 0) & btf_rej["RA"].notna() & btf_rej["DE"].notna()].copy()
    z_brj = btf_rej["v3k"].to_numpy(float) / C_KMS
    pix_brj = hp.ang2pix(2, btf_rej["RA"].to_numpy(float), btf_rej["DE"].to_numpy(float), lonlat=True)
    cell_brj = 4 * pix_brj + (np.digitize(z_brj, Z_EDGES) - 1)
    # Exclude any PGC already in SNIa or FP groups
    sn_or_fp_pgc = set(g.pgc.to_numpy()[~s["no"] | s["fp"]].tolist())
    m_brj = (z_brj > 0.023) & (z_brj <= 0.05) & np.isin(cell_brj, prim_cells) & (~btf_rej["1PGC"].astype(np.int64).isin(sn_or_fp_pgc))
    btf_rej_prim = btf_rej[m_brj]
    n_btf_rej_prim = int(len(btf_rej_prim))
    if n_btf_rej_prim > 0:
        z_rj = btf_rej_prim["v3k"].to_numpy(float) / C_KMS
        n_rj = np.column_stack((
            np.cos(np.deg2rad(btf_rej_prim["DE"].to_numpy(float))) * np.cos(np.deg2rad(btf_rej_prim["RA"].to_numpy(float))),
            np.cos(np.deg2rad(btf_rej_prim["DE"].to_numpy(float))) * np.sin(np.deg2rad(btf_rej_prim["RA"].to_numpy(float))),
            np.sin(np.deg2rad(btf_rej_prim["DE"].to_numpy(float))),
        ))
        y_rj = 5.0 * np.log10(cf4_fV_from_vcmb(btf_rej_prim["v3k"].to_numpy(float))) - btf_rej_prim["DM_av"].to_numpy(float)
        v_rj = btf_rej_prim["DM_err"].to_numpy(float) ** 2 + (A_MAG * 250.0 / (C_KMS * z_rj)) ** 2
        D_rj = response(z_rj, n_rj, "cf4")
        # Append rejected rows with a dedicated nuisance offset column to test beta shift!
        y_aug = np.r_[bd_tf["y"], y_rj]
        v_aug = np.r_[bd_tf["v_work"], v_rj]
        D_aug = np.vstack((bd_tf["D"], D_rj))
        b_aug = np.r_[np.digitize(z[tf_idx], Z_EDGES) - 1, np.digitize(z_rj, Z_EDGES) - 1]
        Z_aug0, _ = onehot(b_aug)
        Z_aug = np.column_stack((Z_aug0, np.r_[np.zeros(len(tf_idx)), np.ones(n_btf_rej_prim)]))
        c_aug = np.r_[bd_tf["cell"], cell_brj[m_brj]]
        w_aug = balanced_precision(c_aug, v_aug, mass)
        f_tf_plus_rej = weighted_fit(y_aug, Z_aug, D_aug, v_aug, w_aug)
        tf_rej_info = {
            "n_flag0_rows_in_47cells": n_btf_rej_prim,
            "flag0_nuisance_offset_mag": float(f_tf_plus_rej["nuisance_beta"][-1]),
            "beta_with_flag0": f_tf_plus_rej["beta"].tolist(),
            "max_abs_delta_beta_vs_N0": float(np.max(np.abs(f_tf_plus_rej["beta"] - fits["TF"]["N0"]["beta"]))),
        }
    else:
        tf_rej_info = {"n_flag0_rows_in_47cells": 0}

    six_rej = tables["k6dfgsrev"]
    six_rej = six_rej[(six_rej["rej"] == 1) & six_rej["DM75"].notna() & (six_rej["eDM"] > 0) & (six_rej["Vcmb"] > 0)].copy()
    z_6r = six_rej["Vcmb"].to_numpy(float) / C_KMS
    pix_6r = hp.ang2pix(2, six_rej["RA"].to_numpy(float), six_rej["DE"].to_numpy(float), lonlat=True)
    cell_6r = 4 * pix_6r + (np.digitize(z_6r, Z_EDGES) - 1)
    sn_or_tf_pgc = set(g.pgc.to_numpy()[~s["no"] | s["tf"]].tolist())
    fp_prim_pgcs = set(g.pgc.to_numpy()[fp_idx].tolist())
    pgc_6r = six_rej["1PGC"].astype(np.int64)
    m_6r_raw = (z_6r > 0.023) & (z_6r <= 0.05) & np.isin(cell_6r, prim_cells) & (~pgc_6r.isin(sn_or_tf_pgc))
    n_6r_raw = int(m_6r_raw.sum())
    n_6r_overlap = int((m_6r_raw & pgc_6r.isin(fp_prim_pgcs)).sum())
    m_6r = m_6r_raw & (~pgc_6r.isin(fp_prim_pgcs))
    six_rej_prim = six_rej[m_6r]
    n_6r = int(len(six_rej_prim))
    if n_6r > 0:
        z_r6 = six_rej_prim["Vcmb"].to_numpy(float) / C_KMS
        n_r6 = np.column_stack((
            np.cos(np.deg2rad(six_rej_prim["DE"].to_numpy(float))) * np.cos(np.deg2rad(six_rej_prim["RA"].to_numpy(float))),
            np.cos(np.deg2rad(six_rej_prim["DE"].to_numpy(float))) * np.sin(np.deg2rad(six_rej_prim["RA"].to_numpy(float))),
            np.sin(np.deg2rad(six_rej_prim["DE"].to_numpy(float))),
        ))
        y_r6 = 5.0 * np.log10(cf4_fV_from_vcmb(six_rej_prim["Vcmb"].to_numpy(float))) - six_rej_prim["DM75"].to_numpy(float)
        v_r6 = six_rej_prim["eDM"].to_numpy(float) ** 2 + (A_MAG * 250.0 / (C_KMS * z_r6)) ** 2
        D_r6 = response(z_r6, n_r6, "cf4")
        y_aug6 = np.r_[bd_fp["y"], y_r6]
        v_aug6 = np.r_[bd_fp["v_work"], v_r6]
        D_aug6 = np.vstack((bd_fp["D"], D_r6))
        b_aug6 = np.r_[np.digitize(z[fp_idx], Z_EDGES) - 1, np.digitize(z_r6, Z_EDGES) - 1]
        Z_aug60, _ = onehot(b_aug6)
        Z_aug6 = np.column_stack((Z_aug60, np.r_[np.zeros(len(fp_idx)), np.ones(n_6r)]))
        c_aug6 = np.r_[bd_fp["cell"], cell_6r[m_6r]]
        w_aug6 = balanced_precision(c_aug6, v_aug6, mass)
        f_fp_plus_rej = weighted_fit(y_aug6, Z_aug6, D_aug6, v_aug6, w_aug6)
        fp_rej_info = {
            "n_rej1_rows_in_47cells_raw": n_6r_raw,
            "n_rej1_overlapping_fp_prim_pgc_excluded": n_6r_overlap,
            "n_rej1_rows_in_47cells": n_6r,
            "n_rej1_disjoint_unique_groups": int(six_rej_prim["1PGC"].nunique()),
            "rej1_nuisance_offset_mag": float(f_fp_plus_rej["nuisance_beta"][-1]),
            "beta_with_rej1": f_fp_plus_rej["beta"].tolist(),
            "max_abs_delta_beta_vs_N0": float(np.max(np.abs(f_fp_plus_rej["beta"] - fits["FP"]["N0"]["beta"]))),
        }
    else:
        fp_rej_info = {
            "n_rej1_rows_in_47cells_raw": n_6r_raw,
            "n_rej1_overlapping_fp_prim_pgc_excluded": n_6r_overlap,
            "n_rej1_rows_in_47cells": 0,
            "n_rej1_disjoint_unique_groups": 0,
        }

    m4_out = {
        "FP_sdss_malmquist_off_vs_on_N2": {
            "beta_malmquist_on_N2": fits["FP"]["N2"]["beta"].tolist(),
            "beta_malmquist_off_N2": f_fp_nomalm["beta"].tolist(),
            "max_abs_delta_beta": float(np.max(np.abs(f_fp_nomalm["beta"] - fits["FP"]["N2"]["beta"]))),
            "delta_stf_norm": float(np.linalg.norm(f_fp_nomalm["beta"][3:] - fits["FP"]["N2"]["beta"][3:])),
        },
        "FP_sdss_in_mask_only_N2": {
            "n_retained": int(m_fp_inmask.sum()),
            "n_dropped_out_of_mask": int((~m_fp_inmask).sum()),
            "beta": f_fp_inmask["beta"].tolist(),
            "max_abs_delta_beta_vs_N2": float(np.max(np.abs(f_fp_inmask["beta"] - fits["FP"]["N2"]["beta"]))),
        },
        "TF_clean_btf_elgWi_le_0p025_Q_ge_4_N2": {
            "n_retained": int(m_tf_clean_btf.sum()),
            "beta": f_tf_clean_btf["beta"].tolist(),
            "se_working": np.sqrt(np.diag(f_tf_clean_btf["cov"])).tolist(),
            "chi2_5_stf": float(f_tf_clean_btf["beta"][3:] @ np.linalg.solve(f_tf_clean_btf["cov"][3:, 3:], f_tf_clean_btf["beta"][3:])),
        },
        "TF_elgWi_le_0p025_plus_legacy_N2": {
            "n_retained": int(m_tf_elg_ok.sum()),
            "beta": f_tf_elg_ok["beta"].tolist(),
            "se_working": np.sqrt(np.diag(f_tf_elg_ok["cov"])).tolist(),
            "chi2_5_stf": float(f_tf_elg_ok["beta"][3:] @ np.linalg.solve(f_tf_elg_ok["cov"][3:, 3:], f_tf_elg_ok["beta"][3:])),
        },
        "rejected_rows_sensitivity": {
            "TF_kcf4btfdistances_flag0": tf_rej_info,
            "FP_k6dfgsrev_rej1": fp_rej_info,
        },
    }

    result = {
        "schema": "htt.r172.failure_mechanisms/1",
        "M1_subsurvey_zp_tilt_and_localization": m1_out,
        "M2_group_member_velocity_and_bridge_mismatch": m2_out,
        "M3_coras_cosmic_and_calibration_covariance": {
            "coras_scope_caveat": (
                "CORAS residual_1..256.tsv are 2MRS-constrained conditional velocity residuals smoothed at "
                "15 Mpc/h (ell <= 8), omitting the 2MRS Wiener mean velocity field and uncorrelated <15 Mpc/h "
                "nonlinear PV dispersion (distinct from unconditional LCDM S_pv). In FP - TF differences, the "
                "shared 2MRS mean mostly cancels and adding an independent 250 km/s small-scale PV floor leaves "
                "chi2_5_stf nearly unchanged."
            ),
            "per_method": m3_covs,
            "FP_minus_TF_shared_coras_cancellation": fp_tf_diff_m3,
        },
        "M4_malmquist_quality_and_rejected_rows": m4_out,
        "elapsed_seconds": float(time.monotonic() - t0),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "R172_FAILURE_MECHANISMS.json").write_text(json.dumps(serial(result), indent=2, allow_nan=False) + "\n")

    runtime = {
        "prim_cells": prim_cells,
        "mass": mass,
        "fp_idx": fp_idx,
        "tf_idx": tf_idx,
        "base_data": base_data,
        "fits": fits,
        "runtime_covs": runtime_covs,
        "coras_draws": coras_draws,
        "coras_map": coras_map,
        "coras_res": coras_res,
    }
    return result, runtime


if __name__ == "__main__":
    _, tables, s, feat = audit_raw_edd_tables()
    res, _ = run_failure_mechanisms(tables, s, feat)
    print(json.dumps({
        "status": "completed",
        "elapsed_seconds": round(res["elapsed_seconds"], 2),
        "M1_5zp_chi2_stf_before_after": [
            round(res["M1_subsurvey_zp_tilt_and_localization"]["constrained_5param_subsurvey_zp"]["chi2_5_stf_before"], 2),
            round(res["M1_subsurvey_zp_tilt_and_localization"]["constrained_5param_subsurvey_zp"]["chi2_5_stf_after_unconstrained_gls"], 2),
        ],
        "M1_lp_N0_vs_N2": [
            round(res["M1_subsurvey_zp_tilt_and_localization"]["lp_94cell_radius_N0_repro_mag"], 5),
            round(res["M1_subsurvey_zp_tilt_and_localization"]["lp_94cell_radius_after_N2_mag"], 5),
        ],
        "M3_TF_N2_stf_chi2_coras": round(res["M3_coras_cosmic_and_calibration_covariance"]["per_method"]["TF"]["N2"]["chi2_5_stf_meas_plus_coras"], 2),
        "M3_diff_N2_stf_chi2_coras": round(res["M3_coras_cosmic_and_calibration_covariance"]["FP_minus_TF_shared_coras_cancellation"]["N2"]["chi2_5_stf_shared_coras_cancel"], 2),
    }))
