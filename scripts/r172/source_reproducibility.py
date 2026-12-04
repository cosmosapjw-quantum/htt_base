"""Step 2A (Axis B): Source-only TF and FP internal reproducibility across sky and sub-indicators.

Uses exact Sherman-Morrison-Woodbury Gaussian conditional log-predictive scoring (O(N p^2),
verified <1e-11 against dense Cholesky) so all source cohorts (2,222 to 26,799 groups) run
rapidly without touching Pantheon+ brightness or target labels.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import healpy as hp
import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve

from scripts.r171.run_joint import OUT as R171_OUT, serial
from scripts.r171.transport import (
    A_MAG,
    C_KMS,
    Z_EDGES,
    balanced_precision,
    cid_folds,
    directions,
    independent_columns,
    onehot,
    response,
    stf,
    weighted_fit,
)
from scripts.r172.raw_indicator_audit import OUT, audit_raw_edd_tables

BULK_PRIOR_SD = 500.0 / 300.0
STF_PRIOR_GRID = (0.005, 0.01, 0.02, 0.03, 0.05, 0.10)  # fractional H (1% == 1.0 in 0.01*H0 units)
EB_GRID = (0.0, 0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03, 0.05, 0.08, 0.10)


def woodbury_log_marginal(
    r: np.ndarray,
    d_var: np.ndarray,
    X: np.ndarray,
    prior_cov: np.ndarray,
) -> float:
    """Exact log N(r; 0, diag(d_var) + X @ prior_cov @ X.T) in O(N p^2) via Woodbury + matrix det lemma.

    `prior_cov` may be 1D (diagonal variances) or 2D SPD matrix (p x p).
    Handles zero-variance prior columns cleanly by dropping them.
    """
    r = np.asarray(r, dtype=float)
    d_var = np.asarray(d_var, dtype=float)
    n = len(r)
    if np.any(d_var <= 0) or not np.isfinite(d_var).all():
        raise ValueError("positive finite diagonal variances required")
    inv_d = 1.0 / d_var
    quad_d = float(np.sum((r * r) * inv_d))
    logdet_d = float(np.sum(np.log(d_var)))

    if X is None or X.shape[1] == 0:
        return float(-0.5 * (quad_d + logdet_d + n * np.log(2.0 * np.pi)))

    X = np.asarray(X, dtype=float)
    if prior_cov.ndim == 1:
        pv = np.asarray(prior_cov, dtype=float)
        keep = pv > 0
        if not np.any(keep):
            return float(-0.5 * (quad_d + logdet_d + n * np.log(2.0 * np.pi)))
        Xk = X[:, keep]
        pvk = pv[keep]
        p_inv = np.diag(1.0 / pvk)
        logdet_p = float(np.sum(np.log(pvk)))
    else:
        P = np.asarray(prior_cov, dtype=float)
        P = 0.5 * (P + P.T)
        if np.allclose(P, 0.0):
            return float(-0.5 * (quad_d + logdet_d + n * np.log(2.0 * np.pi)))
        eigvals, eigvecs = np.linalg.eigh(P)
        keep = eigvals > 1e-15 * max(float(eigvals[-1]), 1.0)
        if not np.any(keep):
            return float(-0.5 * (quad_d + logdet_d + n * np.log(2.0 * np.pi)))
        Xk = X @ eigvecs[:, keep]
        pvk = eigvals[keep]
        p_inv = np.diag(1.0 / pvk)
        logdet_p = float(np.sum(np.log(pvk)))

    # Capacitance matrix M = P^{-1} + X^T D^{-1} X
    wX = Xk * inv_d[:, None]
    M = p_inv + Xk.T @ wX
    M = 0.5 * (M + M.T)
    fac = cho_factor(M, lower=True)
    logdet_m = float(2.0 * np.sum(np.log(np.diag(fac[0]))))
    v = wX.T @ r
    quad = quad_d - float(v @ cho_solve(fac, v))
    logdet = logdet_d + logdet_p + logdet_m
    return float(-0.5 * (quad + logdet + n * np.log(2.0 * np.pi)))


def woodbury_conditional_scores(
    y: np.ndarray,
    d_var: np.ndarray,
    X: np.ndarray,
    prior_cov: np.ndarray,
    folds: dict[str, tuple[np.ndarray, np.ndarray]],
    mean: np.ndarray | None = None,
) -> dict[str, float]:
    """Exact conditional log p(y_te | y_tr) = log p(y_{tr U te}) - log p(y_tr) for diagonal + low-rank cov."""
    r = np.asarray(y, dtype=float) if mean is None else (np.asarray(y, dtype=float) - np.asarray(mean, dtype=float))
    d_var = np.asarray(d_var, dtype=float)
    X = np.asarray(X, dtype=float)
    n = len(r)
    full_lp: float | None = None
    out: dict[str, float] = {}
    for key, (tr, te) in folds.items():
        if len(tr) == 0 or len(te) == 0:
            continue
        if len(tr) + len(te) == n:
            if full_lp is None:
                full_lp = woodbury_log_marginal(r, d_var, X, prior_cov)
            lp_union = full_lp
        else:
            u = np.concatenate((tr, te))
            lp_union = woodbury_log_marginal(r[u], d_var[u], X[u], prior_cov)
        lp_tr = woodbury_log_marginal(r[tr], d_var[tr], X[tr], prior_cov)
        out[key] = float(lp_union - lp_tr)
    return out


def make_source_folds(pgcs: np.ndarray, z: np.ndarray, ra: np.ndarray, dec: np.ndarray, nside: int = 2) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Build PGC-safe folds: pgc5 (5-fold), sky5 (interleaved), RAquad_0..3 (contiguous), N_to_S, S_to_N."""
    pix = hp.ang2pix(nside, ra, dec, lonlat=True)
    base = cid_folds(pgcs.astype(str), z, pix)
    folds = {k.replace("cid5_", "pgc5_"): v for k, v in base.items() if k.startswith(("cid5_", "sky5_"))}
    for q in range(4):
        te = (ra >= 90.0 * q) & (ra < 90.0 * (q + 1))
        if np.any(te) and np.any(~te):
            folds[f"RAquad_{q}"] = (np.flatnonzero(~te), np.flatnonzero(te))
    north = dec >= 0.0
    if np.any(north) and np.any(~north):
        folds["N_to_S"] = (np.flatnonzero(north), np.flatnonzero(~north))
        folds["S_to_N"] = (np.flatnonzero(~north), np.flatnonzero(north))
    return folds


def build_source_nuisance(
    s: dict[str, Any],
    feat: pd.DataFrame,
    idx: np.ndarray,
    method: str,
    level: str,
) -> tuple[np.ndarray, list[str]]:
    """Build strictly exogenous source-only nuisance design matrix at level N0..N4.

    NEVER uses endogenous distance-relation coordinates (lgWmxi, logMb, sig, rad, rmag).
    """
    z = s["z"][idx]
    b = np.digitize(z, Z_EDGES) - 1
    Z0, blabs = onehot(b)
    names = [f"zbin_{int(x)}" for x in blabs]
    if level == "N0":
        Z, kept = independent_columns(Z0)
        return Z, [names[i] for i in kept]

    sub = feat.iloc[idx]
    zc = (z - float(np.mean(z))) / 0.01  # dimensionless centered redshift in 0.01 units

    if method == "TF":
        sub_cols = np.column_stack((
            sub["tf_w_w1_only"].fillna(0.0).to_numpy(float),
            sub["tf_w_riz_w1_both"].fillna(0.0).to_numpy(float),
            sub["tf_w_legacy"].fillna(0.0).to_numpy(float),
        ))
        sub_names = ["tf_w_w1_only", "tf_w_riz_w1_both", "tf_w_legacy"]
        mem_cols = np.column_stack((
            sub["tf_dmag_fV_mem_minus_grp"].fillna(0.0).to_numpy(float),
            sub["tf_log_mult_ratio"].fillna(0.0).to_numpy(float),
        ))
        mem_names = ["tf_dmag_fV_mem_minus_grp", "tf_log_mult_ratio"]
        qual_cols = np.column_stack((
            sub["btf_elg_hi_share"].fillna(0.0).to_numpy(float),
            sub["btf_low_qual_share"].fillna(0.0).to_numpy(float),
        ))
        qual_names = ["btf_elg_hi_share", "btf_low_qual_share"]
    elif method == "FP":
        sub_cols = np.column_stack((
            sub["fp_w_6df"].fillna(0.0).to_numpy(float),
            sub["fp_w_other"].fillna(0.0).to_numpy(float),
        ))
        sub_names = ["fp_w_6df", "fp_w_other"]
        mem_cols = np.column_stack((
            sub["fp_dmag_fV_mem_minus_grp"].fillna(0.0).to_numpy(float),
            sub["fp_log_mult_ratio"].fillna(0.0).to_numpy(float),
        ))
        mem_names = ["fp_dmag_fV_mem_minus_grp", "fp_log_mult_ratio"]
        qual_cols = np.column_stack((
            sub["sdss_out_mask_share"].fillna(0.0).to_numpy(float),
        ))
        qual_names = ["sdss_out_mask_share"]
    else:
        raise ValueError(f"Unknown method: {method}")

    cols = [Z0, sub_cols]
    all_names = names + sub_names

    if level in ("N2", "N3", "N4"):
        z_int = np.column_stack([zc] + [zc * sub_cols[:, j] for j in range(sub_cols.shape[1])])
        cols.append(z_int)
        all_names += ["z_slope_ref"] + [f"z_slope_{nm}" for nm in sub_names]
    if level in ("N3", "N4"):
        cols.append(mem_cols)
        all_names += mem_names
    if level == "N4":
        cols.append(qual_cols)
        all_names += qual_names

    X_raw = np.column_stack(cols)
    # Drop near-zero-variance non-intercept columns before QR pivoting
    keep_nz = [j for j in range(X_raw.shape[1]) if j < Z0.shape[1] or float(np.std(X_raw[:, j])) > 1e-8]
    X_nz = X_raw[:, keep_nz]
    names_nz = [all_names[j] for j in keep_nz]
    Z, kept = independent_columns(X_nz)
    return Z, [names_nz[i] for i in kept]


def summarize_fold_deltas(scores: dict[str, float], base: dict[str, float]) -> dict[str, Any]:
    d = {k: float(scores[k] - base[k]) for k in scores}
    return {
        "pgc5_sum": float(sum(v for k, v in d.items() if k.startswith("pgc5_"))),
        "sky5_sum": float(sum(v for k, v in d.items() if k.startswith("sky5_"))),
        "RAquad_sum": float(sum(v for k, v in d.items() if k.startswith("RAquad_"))),
        "N_to_S": d.get("N_to_S"),
        "S_to_N": d.get("S_to_N"),
        "folds": d,
    }


def evaluate_cohort_reproducibility(
    s: dict[str, Any],
    feat: pd.DataFrame,
    idx: np.ndarray,
    method: str,
    pv_floor: float = 250.0,
) -> dict[str, Any]:
    """Evaluate spatial/PGC reproducibility and marginal-likelihood EB sigma_STF on a single source cohort."""
    g = s["g"]
    q = s["q"]
    z = s["z"][idx]
    n = s["n"][idx]
    dm_col, err_col = ("DM_TFR", "eDM_TFR") if method == "TF" else ("DM_FP", "eDM_FP")
    y = 5.0 * np.log10(g.fV.to_numpy()[idx]) - q[dm_col].to_numpy()[idx]
    d_var = q[err_col].to_numpy()[idx] ** 2 + (A_MAG * pv_floor / (C_KMS * z)) ** 2
    D = response(z, n, "cf4")
    folds = make_source_folds(g.pgc.to_numpy()[idx], z, g.RA.to_numpy()[idx], g.DE.to_numpy()[idx])

    levels_out: dict[str, Any] = {}
    for level in ("N0", "N1", "N2", "N3", "N4"):
        Z, znames = build_source_nuisance(s, feat, idx, method, level)
        nz = Z.shape[1]
        pv_z = np.full(nz, 25.0)
        base_sc = woodbury_conditional_scores(y, d_var, Z, pv_z, folds)
        base_ml = woodbury_log_marginal(y, d_var, Z, pv_z)

        # Bulk-only vs bulk+STF grid
        X_bulk = np.column_stack((Z, D[:, :3]))
        pv_bulk = np.r_[pv_z, np.full(3, BULK_PRIOR_SD**2)]
        bulk_sc = woodbury_conditional_scores(y, d_var, X_bulk, pv_bulk, folds)
        bulk_ml = woodbury_log_marginal(y, d_var, X_bulk, pv_bulk)

        X_full = np.column_stack((Z, D))
        stf_grid_res: dict[str, Any] = {}
        for sig in STF_PRIOR_GRID:
            pv_f = np.r_[pv_z, np.full(3, BULK_PRIOR_SD**2), np.full(5, (sig / 0.01) ** 2)]
            sc = woodbury_conditional_scores(y, d_var, X_full, pv_f, folds)
            ml = woodbury_log_marginal(y, d_var, X_full, pv_f)
            stf_grid_res[f"{sig:g}"] = {
                "vs_base": summarize_fold_deltas(sc, base_sc),
                "vs_bulk": summarize_fold_deltas(sc, bulk_sc),
                "delta_log_marginal_vs_base": float(ml - base_ml),
                "delta_log_marginal_vs_bulk": float(ml - bulk_ml),
            }

        # Marginal-likelihood Empirical Bayes profile over sigma_STF (source-only!)
        eb_profile = {}
        for sig in EB_GRID:
            pv_e = np.r_[pv_z, np.full(3, BULK_PRIOR_SD**2), np.full(5, (sig / 0.01) ** 2)]
            ml_e = woodbury_log_marginal(y, d_var, X_full, pv_e)
            eb_profile[f"{sig:g}"] = float(ml_e - bulk_ml)
        best_eb_key = max(eb_profile, key=lambda k: eb_profile[k])

        # Also compare nuisance-only base(level) vs base(N0) to measure how much nuisance covariates alone improve source CV!
        fit_u = weighted_fit(y, Z, D, d_var)
        chi2_8 = float(fit_u["beta"] @ np.linalg.solve(fit_u["cov"], fit_u["beta"]))
        chi2_5 = float(fit_u["beta"][3:] @ np.linalg.solve(fit_u["cov"][3:, 3:], fit_u["beta"][3:]))

        levels_out[level] = {
            "n_nuisance": nz,
            "nuisance_names": znames,
            "base_log_marginal": float(base_ml),
            "base_folds": base_sc,
            "bulk_only_vs_base": summarize_fold_deltas(bulk_sc, base_sc),
            "bulk_only_delta_log_marginal": float(bulk_ml - base_ml),
            "bulk_plus_stf_grid": stf_grid_res,
            "eb_sigma_stf_profile_vs_bulk": eb_profile,
            "eb_sigma_stf_source_mle": float(best_eb_key),
            "unbalanced_fit": {
                "beta": fit_u["beta"].tolist(),
                "se_working": np.sqrt(np.diag(fit_u["cov"])).tolist(),
                "nuisance_beta": fit_u["nuisance_beta"].tolist(),
                "chi2_8": chi2_8,
                "chi2_5_stf": chi2_5,
                "weighted_rms": fit_u["weighted_rms"],
            },
        }

    # Nuisance-only CV improvement relative to N0 (strictly source-only nuisance selection!)
    nuisance_cv_vs_N0: dict[str, Any] = {}
    b0 = levels_out["N0"]["base_folds"]
    ml0 = levels_out["N0"]["base_log_marginal"]
    for level in ("N1", "N2", "N3", "N4"):
        nuisance_cv_vs_N0[level] = {
            **summarize_fold_deltas(levels_out[level]["base_folds"], b0),
            "delta_log_marginal_vs_N0": float(levels_out[level]["base_log_marginal"] - ml0),
        }

    return {
        "n_groups": int(len(idx)),
        "method": method,
        "nuisance_only_cv_vs_N0": nuisance_cv_vs_N0,
        "levels": levels_out,
    }


def same_galaxy_w1_minus_riz_quadrupole(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Extend R159's W1 - riz dipole check to full bulk + 5D STF quadrupole on dual-band BTF galaxies."""
    btf = tables["kcf4btfdistances"]
    m_all = (
        (btf["flag"] == 1)
        & btf["DM_W1"].notna()
        & btf["DM_riz"].notna()
        & (btf["DM_W1_err"] > 0)
        & (btf["DM_riz_err"] > 0)
        & btf["RA"].notna()
        & btf["DE"].notna()
        & (btf["v3k"] > 0)
    )
    out: dict[str, Any] = {}
    for lab, z_lo, z_hi in (("all_accepted_dualband", 0.0, 1.0), ("primary_z_0p023_0p05", 0.023, 0.05)):
        z_gal = btf["v3k"].to_numpy(float) / C_KMS
        sub = btf[m_all & (z_gal > z_lo) & (z_gal <= z_hi)].copy()
        diff = (sub["DM_W1"] - sub["DM_riz"]).to_numpy(float)
        # Note: DM_W1 and DM_riz share the same galaxy HI linewidth, so measurement errors are correlated;
        # use empirical residual variance scaling on WLS for realistic SEs alongside quoted diagonal.
        nvec = directions(sub["RA"].to_numpy(float), sub["DE"].to_numpy(float))
        e2 = sub["DM_W1_err"].to_numpy(float) ** 2 + sub["DM_riz_err"].to_numpy(float) ** 2
        Z = np.ones((len(sub), 1))
        Ang = np.column_stack((nvec, stf(nvec)))
        fit_q = weighted_fit(diff, Z, Ang, e2)
        emp_scale = float(np.var(fit_q["residual"], ddof=9) / np.mean(e2))
        cov_emp = fit_q["cov"] * emp_scale
        b_ang = fit_q["beta"]
        chi2_dip_emp = float(b_ang[:3] @ np.linalg.solve(cov_emp[:3, :3], b_ang[:3]))
        chi2_stf_emp = float(b_ang[3:] @ np.linalg.solve(cov_emp[3:, 3:], b_ang[3:]))
        chi2_8_emp = float(b_ang @ np.linalg.solve(cov_emp, b_ang))
        out[lab] = {
            "n_galaxies": int(len(sub)),
            "monopole_W1_minus_riz_mag": float(fit_q["nuisance_beta"][0]),
            "rms_mag": float(np.std(fit_q["residual"], ddof=9)),
            "empirical_var_over_quoted_sum": emp_scale,
            "dipole_icrs_mag": b_ang[:3].tolist(),
            "dipole_se_emp_mag": np.sqrt(np.diag(cov_emp[:3, :3])).tolist(),
            "stf_mag": b_ang[3:].tolist(),
            "stf_se_emp_mag": np.sqrt(np.diag(cov_emp[3:, 3:])).tolist(),
            "chi2_dipole_3_emp": chi2_dip_emp,
            "chi2_stf_5_emp": chi2_stf_emp,
            "chi2_8_emp": chi2_8_emp,
            "corr_diff_with_dec": float(np.corrcoef(diff, sub["DE"].to_numpy(float))[0, 1]),
            "corr_diff_with_z": float(np.corrcoef(diff, sub["v3k"].to_numpy(float))[0, 1]),
        }
    return out


def cross_subindicator_transfer(
    s: dict[str, Any],
    feat: pd.DataFrame,
    idx_all: np.ndarray,
    method: str,
    label_a: str,
    mask_a: np.ndarray,
    label_b: str,
    mask_b: np.ndarray,
    pv_floor: float = 250.0,
) -> dict[str, Any]:
    """PGC-disjoint cross-sub-indicator transfer between cohort A and cohort B (strictly source-only)."""
    idx_a = idx_all[mask_a]
    idx_b = idx_all[mask_b]
    g = s["g"]
    q = s["q"]
    pgc_a = set(g.pgc.to_numpy()[idx_a].tolist())
    pgc_b = set(g.pgc.to_numpy()[idx_b].tolist())
    if pgc_a & pgc_b:
        raise AssertionError(f"PGC leakage between {label_a} and {label_b}")

    dm_col, err_col = ("DM_TFR", "eDM_TFR") if method == "TF" else ("DM_FP", "eDM_FP")

    def _prep(ix: np.ndarray):
        zz = s["z"][ix]
        nn = s["n"][ix]
        yy = 5.0 * np.log10(g.fV.to_numpy()[ix]) - q[dm_col].to_numpy()[ix]
        vv = q[err_col].to_numpy()[ix] ** 2 + (A_MAG * pv_floor / (C_KMS * zz)) ** 2
        DD = response(zz, nn, "cf4")
        ZZ, _ = build_source_nuisance(s, feat, ix, method, "N0")
        return yy, vv, DD, ZZ

    ya, va, Da, Za = _prep(idx_a)
    yb, vb, Db, Zb = _prep(idx_b)

    res: dict[str, Any] = {
        "cohort_a": label_a,
        "n_a": int(len(idx_a)),
        "cohort_b": label_b,
        "n_b": int(len(idx_b)),
        "pgc_overlap": 0,
        "directions": {},
    }

    for tr_lab, te_lab, y_tr, v_tr, D_tr, Z_tr, y_te, v_te, D_te, Z_te in (
        (label_a, label_b, ya, va, Da, Za, yb, vb, Db, Zb),
        (label_b, label_a, yb, vb, Db, Zb, ya, va, Da, Za),
    ):
        fit_tr = weighted_fit(y_tr, Z_tr, D_tr, v_tr)
        beta_tr = fit_tr["beta"]
        cov_tr = fit_tr["cov"]
        pv_te = np.full(Z_te.shape[1], 25.0)
        lp_base = woodbury_log_marginal(y_te, v_te, Z_te, pv_te)
        # Bulk-only vs full (bulk+STF) fixed plug-in templates
        lp_bulk_only = woodbury_log_marginal(y_te - D_te[:, :3] @ beta_tr[:3], v_te, Z_te, pv_te)
        lp_full_plugin = woodbury_log_marginal(y_te - D_te @ beta_tr, v_te, Z_te, pv_te)
        # Integrated predictive score with source covariance (and zero-mean control!)
        X_int = np.column_stack((Z_te, D_te))
        P_int = np.zeros((Z_te.shape[1] + 8, Z_te.shape[1] + 8))
        P_int[: Z_te.shape[1], : Z_te.shape[1]] = np.diag(pv_te)
        P_int[Z_te.shape[1] :, Z_te.shape[1] :] = cov_tr
        lp_int_total = woodbury_log_marginal(y_te - D_te @ beta_tr, v_te, X_int, P_int)
        lp_int_zero_mean = woodbury_log_marginal(y_te, v_te, X_int, P_int)

        # Target-side free-bulk baseline comparison (isolate STF transfer!)
        X_te_bulk = np.column_stack((Z_te, D_te[:, :3]))
        pv_te_bulk = np.r_[pv_te, np.full(3, BULK_PRIOR_SD**2)]
        lp_base_plus_bulk = woodbury_log_marginal(y_te, v_te, X_te_bulk, pv_te_bulk)
        lp_stf_plus_bulk = woodbury_log_marginal(y_te - D_te[:, 3:] @ beta_tr[3:], v_te, X_te_bulk, pv_te_bulk)

        # Correlation / cosine of fitted betas on A vs B
        fit_te = weighted_fit(y_te, Z_te, D_te, v_te)
        b_te = fit_te["beta"]
        stf_cos = float(
            (beta_tr[3:] @ b_te[3:])
            / max(np.linalg.norm(beta_tr[3:]) * np.linalg.norm(b_te[3:]), 1e-30)
        )
        bulk_cos = float(
            (beta_tr[:3] @ b_te[:3])
            / max(np.linalg.norm(beta_tr[:3]) * np.linalg.norm(b_te[:3]), 1e-30)
        )

        res["directions"][f"{tr_lab}_to_{te_lab}"] = {
            "train_beta": beta_tr.tolist(),
            "train_se": np.sqrt(np.diag(cov_tr)).tolist(),
            "test_beta": b_te.tolist(),
            "bulk_cosine": bulk_cos,
            "stf_cosine": stf_cos,
            "delta_log_plugin_bulk_only": float(lp_bulk_only - lp_base),
            "delta_log_plugin_bulk_plus_stf": float(lp_full_plugin - lp_base),
            "delta_log_plugin_stf_given_free_bulk": float(lp_stf_plus_bulk - lp_base_plus_bulk),
            "delta_log_integrated_total": float(lp_int_total - lp_base),
            "delta_log_integrated_zero_mean_broadening": float(lp_int_zero_mean - lp_base),
            "delta_log_integrated_mean_gain": float(lp_int_total - lp_int_zero_mean),
        }
    return res


def cross_method_fp_tf_source_transfer(
    s: dict[str, Any],
    feat: pd.DataFrame,
    fp_idx: np.ndarray,
    tf_idx: np.ndarray,
    cell: np.ndarray,
    mass: dict[int, float],
    pv_floor: float = 250.0,
) -> dict[str, Any]:
    """Strict source-only FP <-> TF cross-method transfer on the exact 47 common cells (zero Pantheon+!)."""
    g = s["g"]
    q = s["q"]
    if set(g.pgc.to_numpy()[fp_idx]) & set(g.pgc.to_numpy()[tf_idx]):
        raise AssertionError("FP/TF PGC overlap detected")

    def _eval_pair(src_method: str, src_idx: np.ndarray, tgt_method: str, tgt_idx: np.ndarray) -> dict[str, Any]:
        z_s, n_s = s["z"][src_idx], s["n"][src_idx]
        z_t, n_t = s["z"][tgt_idx], s["n"][tgt_idx]
        dm_s, er_s = ("DM_FP", "eDM_FP") if src_method == "FP" else ("DM_TFR", "eDM_TFR")
        dm_t, er_t = ("DM_FP", "eDM_FP") if tgt_method == "FP" else ("DM_TFR", "eDM_TFR")
        y_s = 5.0 * np.log10(g.fV.to_numpy()[src_idx]) - q[dm_s].to_numpy()[src_idx]
        v_s = q[er_s].to_numpy()[src_idx] ** 2 + (A_MAG * pv_floor / (C_KMS * z_s)) ** 2
        w_s = balanced_precision(cell[src_idx], v_s, mass)
        D_s = response(z_s, n_s, "cf4")

        y_t = 5.0 * np.log10(g.fV.to_numpy()[tgt_idx]) - q[dm_t].to_numpy()[tgt_idx]
        v_t = q[er_t].to_numpy()[tgt_idx] ** 2 + (A_MAG * pv_floor / (C_KMS * z_t)) ** 2
        D_t = response(z_t, n_t, "cf4")

        # Evaluate target under BOTH N0 and N2 (sub-survey-controlled target)
        out_dir: dict[str, Any] = {}
        for tgt_nuis_lvl in ("N0", "N2"):
            Z_t, _ = build_source_nuisance(s, feat, tgt_idx, tgt_method, tgt_nuis_lvl)
            pv_zt = np.full(Z_t.shape[1], 25.0)
            lp_base = woodbury_log_marginal(y_t, v_t, Z_t, pv_zt)
            X_tb = np.column_stack((Z_t, D_t[:, :3]))
            pv_tb = np.r_[pv_zt, np.full(3, BULK_PRIOR_SD**2)]
            lp_base_b = woodbury_log_marginal(y_t, v_t, X_tb, pv_tb)

            per_src_lvl: dict[str, Any] = {}
            for src_lvl in ("N0", "N1", "N2", "N3"):
                Z_s, _ = build_source_nuisance(s, feat, src_idx, src_method, src_lvl)
                fit_s = weighted_fit(y_s, Z_s, D_s, v_s, w_s)
                bs = fit_s["beta"]
                Vs = fit_s["cov"]
                Vi = np.linalg.inv(Vs)

                lp_plug = woodbury_log_marginal(y_t - D_t @ bs, v_t, Z_t, pv_zt)
                lp_plug_bulk = woodbury_log_marginal(y_t - D_t[:, :3] @ bs[:3], v_t, Z_t, pv_zt)
                lp_plug_stf_fb = woodbury_log_marginal(y_t - D_t[:, 3:] @ bs[3:], v_t, X_tb, pv_tb)

                # Integrated source-only cross-transfer across STF prior widths (selecting sigma_STF strictly on CF4!)
                shrunk_scores = {}
                for sig in (0.005, 0.01, 0.02, 0.03, 0.05, 0.10):
                    pr = np.r_[np.full(3, BULK_PRIOR_SD**2), np.full(5, (sig / 0.01) ** 2)]
                    post_cov = np.linalg.inv(Vi + np.diag(1.0 / pr))
                    post_mean = post_cov @ (Vi @ bs)
                    lp_sh_plug = woodbury_log_marginal(y_t - D_t @ post_mean, v_t, Z_t, pv_zt)
                    X_i = np.column_stack((Z_t, D_t))
                    P_i = np.zeros((Z_t.shape[1] + 8, Z_t.shape[1] + 8))
                    P_i[: Z_t.shape[1], : Z_t.shape[1]] = np.diag(pv_zt)
                    P_i[Z_t.shape[1] :, Z_t.shape[1] :] = post_cov
                    lp_sh_int = woodbury_log_marginal(y_t - D_t @ post_mean, v_t, X_i, P_i)
                    lp_sh_z0 = woodbury_log_marginal(y_t, v_t, X_i, P_i)
                    shrunk_scores[f"{sig:g}"] = {
                        "plugin_delta": float(lp_sh_plug - lp_base),
                        "integrated_total_delta": float(lp_sh_int - lp_base),
                        "integrated_zero_mean_delta": float(lp_sh_z0 - lp_base),
                        "integrated_mean_gain": float(lp_sh_int - lp_sh_z0),
                    }
                best_sig_cross = max(shrunk_scores, key=lambda k: shrunk_scores[k]["integrated_mean_gain"])
                per_src_lvl[src_lvl] = {
                    "src_beta": bs.tolist(),
                    "plugin_full_delta": float(lp_plug - lp_base),
                    "plugin_bulk_only_delta": float(lp_plug_bulk - lp_base),
                    "plugin_stf_given_free_bulk_delta": float(lp_plug_stf_fb - lp_base_b),
                    "shrunk_grid": shrunk_scores,
                    "best_sigma_stf_by_source_cross_mean_gain": float(best_sig_cross),
                }
            out_dir[f"target_nuisance_{tgt_nuis_lvl}"] = per_src_lvl
        return out_dir

    return {
        "TF_to_FP_47cells": _eval_pair("TF", tf_idx, "FP", fp_idx),
        "FP_to_TF_47cells": _eval_pair("FP", fp_idx, "TF", tf_idx),
    }


def run_source_reproducibility(
    tables: dict[str, pd.DataFrame],
    s: dict[str, Any],
    feat: pd.DataFrame,
    out_dir: Path = OUT,
) -> dict[str, Any]:
    """Execute full Axis B source-only reproducibility suite (zero Pantheon+ brightness used)."""
    t0 = time.monotonic()
    r171 = json.loads((R171_OUT / "R171_RESULTS.json").read_text())
    prim_support = r171["variants"]["primary"]["support"]
    prim_cells = [x["cell"] for x in prim_support]
    mass = {int(x["cell"]): float(x["target_mass"]) for x in prim_support}

    g = s["g"]
    z = s["z"]
    dec = g.DE.to_numpy(float)
    pix = hp.ang2pix(2, g.RA.to_numpy(), dec, lonlat=True)
    b = np.digitize(z, Z_EDGES) - 1
    cell = 4 * pix + b

    elig = s["eligible"] & s["no"]
    in_prim = (z > 0.023) & (z <= 0.05) & elig & np.isin(cell, prim_cells)

    tf_prim_idx = np.flatnonzero(in_prim & s["tf"] & ~s["fp"])
    fp_prim_idx = np.flatnonzero(in_prim & s["fp"] & ~s["tf"])
    tf_all_idx = np.flatnonzero(elig & s["tf"] & ~s["fp"])
    fp_all_idx = np.flatnonzero(elig & s["fp"] & ~s["tf"])

    # 1. Within-cohort sky/PGC reproducibility + marginal-likelihood EB sigma_STF
    within_cohort = {
        "TF_prim_2222": evaluate_cohort_reproducibility(s, feat, tf_prim_idx, "TF"),
        "FP_prim_4817": evaluate_cohort_reproducibility(s, feat, fp_prim_idx, "FP"),
        "TF_all_7679": evaluate_cohort_reproducibility(s, feat, tf_all_idx, "TF"),
        "FP_all_26799": evaluate_cohort_reproducibility(s, feat, fp_all_idx, "FP"),
    }

    # 2. Same-galaxy W1 - riz dipole + STF quadrupole
    w1_riz_same = same_galaxy_w1_minus_riz_quadrupole(tables)

    # 3. Disjoint-PGC cross-sub-indicator transfer within TF and within FP
    sub_tf_prim = feat.iloc[tf_prim_idx]
    m_riz_p = (sub_tf_prim["tf_w_riz_only"].to_numpy(float) == 1.0)
    m_w1_p = (sub_tf_prim["tf_w_w1_only"].to_numpy(float) == 1.0)
    m_leg_p = (sub_tf_prim["tf_w_legacy"].to_numpy(float) == 1.0)
    m_nonriz_p = (sub_tf_prim["tf_w_riz_only"].to_numpy(float) == 0.0)
    # Overlap northern sky (Dec > -10 deg) where riz, W1, and legacy coexist!
    north_p = dec[tf_prim_idx] >= -10.0

    sub_tf_all = feat.iloc[tf_all_idx]
    m_riz_a = (sub_tf_all["tf_w_riz_only"].to_numpy(float) == 1.0)
    m_w1_a = (sub_tf_all["tf_w_w1_only"].to_numpy(float) == 1.0)
    m_leg_a = (sub_tf_all["tf_w_legacy"].to_numpy(float) == 1.0)
    north_a = dec[tf_all_idx] >= -10.0

    # FP equatorial overlap (-12 <= Dec <= +2) for SDSS vs 6dF
    sub_fp_all = feat.iloc[fp_all_idx]
    eq_fp = (dec[fp_all_idx] >= -12.0) & (dec[fp_all_idx] <= 2.0)
    m_sdss_eq = eq_fp & (sub_fp_all["fp_w_sdss"].to_numpy(float) == 1.0)
    m_6df_eq = eq_fp & (sub_fp_all["fp_w_6df"].to_numpy(float) == 1.0)

    cross_subind = {
        "TF_prim_pure_riz_vs_non_riz_allsky": cross_subindicator_transfer(
            s, feat, tf_prim_idx, "TF", "pure_riz", m_riz_p, "non_riz", m_nonriz_p
        ),
        "TF_prim_pure_riz_vs_non_riz_dec_ge_m10": cross_subindicator_transfer(
            s, feat, tf_prim_idx, "TF", "pure_riz_N", m_riz_p & north_p, "non_riz_N", m_nonriz_p & north_p
        ),
        "TF_prim_pure_riz_vs_pure_w1_dec_ge_m10": cross_subindicator_transfer(
            s, feat, tf_prim_idx, "TF", "pure_riz_N", m_riz_p & north_p, "pure_w1_N", m_w1_p & north_p
        ),
        "TF_prim_pure_riz_vs_pure_legacy_dec_ge_m10": cross_subindicator_transfer(
            s, feat, tf_prim_idx, "TF", "pure_riz_N", m_riz_p & north_p, "pure_legacy_N", m_leg_p & north_p
        ),
        "TF_all_pure_riz_vs_pure_w1_dec_ge_m10": cross_subindicator_transfer(
            s, feat, tf_all_idx, "TF", "pure_riz_allN", m_riz_a & north_a, "pure_w1_allN", m_w1_a & north_a
        ),
        "TF_all_pure_riz_vs_pure_legacy_dec_ge_m10": cross_subindicator_transfer(
            s, feat, tf_all_idx, "TF", "pure_riz_allN", m_riz_a & north_a, "pure_legacy_allN", m_leg_a & north_a
        ),
        "FP_all_SDSS_vs_6dF_equatorial_m12_to_p2": cross_subindicator_transfer(
            s, feat, fp_all_idx, "FP", "SDSS_eq", m_sdss_eq, "6dF_eq", m_6df_eq
        ),
    }

    # 4. Source-only FP <-> TF cross-method predictive transfer on exact 47 common cells
    cross_method = cross_method_fp_tf_source_transfer(s, feat, fp_prim_idx, tf_prim_idx, cell, mass)

    # Lock source-only selected nuisance level & EB sigma_STF (strictly zero Pantheon+ involvement!)
    tf_nuis_cv = within_cohort["TF_prim_2222"]["nuisance_only_cv_vs_N0"]
    fp_nuis_cv = within_cohort["FP_prim_4817"]["nuisance_only_cv_vs_N0"]
    best_tf_nuis = max(("N0", "N1", "N2", "N3", "N4"), key=lambda lv: 0.0 if lv == "N0" else tf_nuis_cv[lv]["pgc5_sum"])
    best_fp_nuis = max(("N0", "N1", "N2", "N3", "N4"), key=lambda lv: 0.0 if lv == "N0" else fp_nuis_cv[lv]["pgc5_sum"])

    result = {
        "schema": "htt.r172.source_reproducibility/1",
        "zero_pantheon_brightness_used": True,
        "within_cohort_reproducibility": within_cohort,
        "same_galaxy_w1_minus_riz_quadrupole": w1_riz_same,
        "cross_subindicator_transfer": cross_subind,
        "cross_method_fp_tf_47cells": cross_method,
        "source_only_selections": {
            "TF_best_nuisance_by_pgc5": best_tf_nuis,
            "FP_best_nuisance_by_pgc5": best_fp_nuis,
            "TF_eb_sigma_stf_mle_N0": within_cohort["TF_prim_2222"]["levels"]["N0"]["eb_sigma_stf_source_mle"],
            "TF_eb_sigma_stf_mle_N2": within_cohort["TF_prim_2222"]["levels"]["N2"]["eb_sigma_stf_source_mle"],
            "FP_eb_sigma_stf_mle_N0": within_cohort["FP_prim_4817"]["levels"]["N0"]["eb_sigma_stf_source_mle"],
            "FP_eb_sigma_stf_mle_N2": within_cohort["FP_prim_4817"]["levels"]["N2"]["eb_sigma_stf_source_mle"],
            "TF_to_FP_best_sigma_stf_N2": cross_method["TF_to_FP_47cells"]["target_nuisance_N2"]["N2"]["best_sigma_stf_by_source_cross_mean_gain"],
            "FP_to_TF_best_sigma_stf_N2": cross_method["FP_to_TF_47cells"]["target_nuisance_N2"]["N2"]["best_sigma_stf_by_source_cross_mean_gain"],
        },
        "elapsed_seconds": float(time.monotonic() - t0),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "R172_SOURCE_REPRODUCIBILITY.json").write_text(json.dumps(serial(result), indent=2, allow_nan=False) + "\n")
    return result


if __name__ == "__main__":
    _, tables, s, feat = audit_raw_edd_tables()
    res = run_source_reproducibility(tables, s, feat)
    print(json.dumps({
        "status": "completed",
        "elapsed_seconds": round(res["elapsed_seconds"], 2),
        "source_only_selections": res["source_only_selections"],
        "TF_prim_N2_vs_N0_pgc5": round(res["within_cohort_reproducibility"]["TF_prim_2222"]["nuisance_only_cv_vs_N0"]["N2"]["pgc5_sum"], 2),
        "FP_prim_N2_vs_N0_pgc5": round(res["within_cohort_reproducibility"]["FP_prim_4817"]["nuisance_only_cv_vs_N0"]["N2"]["pgc5_sum"], 2),
    }))
