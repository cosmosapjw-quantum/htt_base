"""Step 3B (Axis E): Matched-position/method/group CORAS + SN injection calibration & SDSS mock check.

Uses existing local 256 CORAS realizations at exact CF4 EDD group IDs (4,817 FP & 2,222 TF groups)
paired with Pantheon+ STAT+SYS Cholesky draws at the exact 239 SN positions (1,024 paired draws,
deterministic seed 172051). Also cross-checks existing SDSS_MOCK_WINDOWS.npz (2,048 mocks) without
claiming that mock count restores missing observational calibration.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import healpy as hp
import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import chi2

from scripts.r171.followup import target_design
from scripts.r171.run_joint import OUT as R171_OUT
from scripts.r171.transport import A_MAG, C_KMS, cid_folds, directions, response, score_surface
from scripts.r172.failure_mechanisms import GROUPED_FP_VAR_FACTOR_R159, k_cf4_mag_per_kms
from scripts.r172.frozen_target_transport import _eb_shrink
from scripts.r172.source_reproducibility import BULK_PRIOR_SD

SDSS_MOCK_NPZ = Path("/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz")


def _precompute_cid5_operator(y_len: int, C: np.ndarray, X: np.ndarray, pv: np.ndarray, D: np.ndarray, folds: dict):
    """Exact linear operator (aop, G) such that fixed-template cid5 score == (aop @ y) @ b - 0.5 b @ G @ b."""
    S = C + (X * pv[None, :]) @ X.T
    aop = np.zeros((D.shape[1], y_len), dtype=float)
    G = np.zeros((D.shape[1], D.shape[1]), dtype=float)
    for key, (tr, te) in folds.items():
        if not key.startswith("cid5_") or not len(tr) or not len(te):
            continue
        K = cho_solve(cho_factor(S[np.ix_(tr, tr)], lower=True), S[np.ix_(tr, te)]).T
        V = S[np.ix_(te, te)] - K @ S[np.ix_(tr, te)]
        V = 0.5 * (V + V.T)
        dt = D[te] - K @ D[tr]
        B = cho_solve(cho_factor(V, lower=True), dt).T
        aop[:, te] += B
        aop[:, tr] -= B @ K
        G += B @ dt
    return aop, 0.5 * (G + G.T)


def run_mock_injection_validation(
    s: dict[str, Any],
    feat: Any,
    d: dict[str, Any],
    repro: dict[str, Any],
    runtime: dict[str, Any],
    n_mc: int = 1024,
    seed: int = 172051,
) -> dict[str, Any]:
    """Run matched-position CORAS + realistic sub-survey ZP/tilt + SN injection calibration."""
    t0 = time.monotonic()
    rng = np.random.default_rng(seed)

    r171 = json.loads((R171_OUT / "R171_RESULTS.json").read_text())
    k_prim = np.array(r171["variants"]["primary"]["target_row_indices"], dtype=np.int64)
    rows = d["rows"].iloc[k_prim]
    z_sn = rows.zCMB.to_numpy(float)
    n_sn = directions(rows.RA.to_numpy(float), rows.DEC.to_numpy(float))
    pix_sn = hp.ang2pix(2, rows.RA.to_numpy(float), rows.DEC.to_numpy(float), lonlat=True)
    folds = cid_folds(rows.CID.to_numpy(), z_sn, pix_sn)
    C_sn = d["cov"][np.ix_(k_prim, k_prim)]
    L_sn = np.linalg.cholesky(C_sn)
    X_sn, pv_sn, D_sn_ep = target_design(d, k_prim, free_bulk=False)
    D_sn_fd = response(z_sn, n_sn, "full_doppler")
    aop_ep, G_ep = _precompute_cid5_operator(len(k_prim), C_sn, X_sn, pv_sn, D_sn_ep, folds)
    aop_fd, G_fd = _precompute_cid5_operator(len(k_prim), C_sn, X_sn, pv_sn, D_sn_fd, folds)

    fits = runtime["fits"]
    rcovs = runtime["runtime_covs"]
    bd = runtime["base_data"]
    coras_draws = runtime["coras_draws"]
    sig_cross_tf = float(repro["source_only_selections"]["TF_to_FP_best_sigma_stf_N2"])
    sig_cross_fp = float(repro["source_only_selections"]["FP_to_TF_best_sigma_stf_N2"])

    # Precompute shrinkage linear maps W_eb = P (P + V)^-1 for N2 CORAS cross-EB (fixed strictly from source!)
    eb_maps: dict[str, np.ndarray] = {}
    for method, sig_c in (("FP", sig_cross_fp), ("TF", sig_cross_tf)):
        V = rcovs[method]["N2"]["cov_phys_grp"]
        P = np.diag(np.r_[np.full(3, BULK_PRIOR_SD**2), np.full(5, (sig_c / 0.01) ** 2)])
        eb_maps[method] = P @ np.linalg.inv(P + V)

    # Observed sub-survey nuisance shifts (from Axis C M1) to construct realistic sub-survey systematic injections!
    g = s["g"]
    z = s["z"]
    sub_sys_vec: dict[str, np.ndarray] = {}
    for method in ("FP", "TF"):
        idx = bd[method]["idx"]
        Z_n2 = fits[method]["N2"]["Z"]
        gamma_n2 = fits[method]["N2"]["nuisance_beta"]
        # Isolate non-intercept sub-survey + z-slope systematic component (subtract constant z-bin means!)
        n_zbin = fits[method]["N0"]["Z"].shape[1]
        sub_sys_vec[method] = Z_n2[:, n_zbin:] @ gamma_n2[n_zbin:]

    # Empirical TF STF unit direction for aligned vs isotropic orientation tests
    tf_stf_obs = fits["TF"]["N0"]["beta"][3:]
    tf_stf_dir = tf_stf_obs / np.linalg.norm(tf_stf_obs)
    bulk_fid = np.array([-0.3, 0.2, -0.8])  # modest ~270 km/s coherent bulk flow

    # Draw n_mc paired CORAS + measurement + SN realizations
    coras_idx = rng.integers(0, 256, size=n_mc)
    eps_sn = L_sn @ rng.normal(size=(len(k_prim), n_mc))  # (239, n_mc)

    # Pre-draw source measurement noise projected through N0 and N2 amaps (exact Cholesky of meas cov!)
    src_noise_n0: dict[str, np.ndarray] = {}
    src_noise_n2: dict[str, np.ndarray] = {}
    sys_leak_n0: dict[str, np.ndarray] = {}
    sys_leak_n2: dict[str, np.ndarray] = {}
    for method in ("FP", "TF"):
        grp_fac = GROUPED_FP_VAR_FACTOR_R159 if method == "FP" else 1.0
        # Draw galaxy-level noise once so N0 and N2 share the SAME noise realization!
        sd_gal = np.sqrt(bd[method]["v_meas"] * grp_fac)
        eps_g = rng.normal(size=(len(sd_gal), n_mc)) * sd_gal[:, None]
        src_noise_n0[method] = fits[method]["N0"]["amap"] @ eps_g + coras_draws[method]["N0"][coras_idx].T
        src_noise_n2[method] = fits[method]["N2"]["amap"] @ eps_g + coras_draws[method]["N2"][coras_idx].T
        # How realistic sub-survey systematic leaks into N0 vs N2 (N2 projects it to 0 identically!)
        sys_leak_n0[method] = fits[method]["N0"]["amap"] @ sub_sys_vec[method]
        sys_leak_n2[method] = fits[method]["N2"]["amap"] @ sub_sys_vec[method]

    # Run injection grid: (systematic_regime x stf_norm x orientation x response_kernel)
    scenarios = [
        ("null_no_sys_ep", 0.0, "aligned", False, "endpoint"),
        ("null_with_subsurvey_sys_ep", 0.0, "aligned", True, "endpoint"),
        ("stf_1pct_aligned_with_sys_ep", 1.0, "aligned", True, "endpoint"),
        ("stf_2pct_aligned_with_sys_ep", 2.0, "aligned", True, "endpoint"),
        ("stf_3pct_aligned_with_sys_ep", 3.0, "aligned", True, "endpoint"),
        ("stf_2pct_isotropic_with_sys_ep", 2.0, "isotropic", True, "endpoint"),
        ("stf_2pct_aligned_with_sys_full_doppler", 2.0, "aligned", True, "full_doppler"),
    ]

    q68_8d, q95_8d = map(float, chi2.ppf([0.68, 0.95], df=8))

    scen_out: dict[str, Any] = {}
    for sc_name, stf_amp, orient, add_sys, rkind in scenarios:
        if orient == "aligned":
            b_true_mat = np.tile(np.r_[bulk_fid, stf_amp * tf_stf_dir][:, None], (1, n_mc))
        else:
            u_rand = rng.normal(size=(5, n_mc))
            u_rand /= np.linalg.norm(u_rand, axis=0, keepdims=True)
            b_true_mat = np.vstack((np.tile(bulk_fid[:, None], (1, n_mc)), stf_amp * u_rand))

        D_use = D_sn_ep if rkind == "endpoint" else D_sn_fd
        aop_use = aop_ep if rkind == "endpoint" else aop_fd
        G_use = G_ep if rkind == "endpoint" else G_fd

        y_sn_sim = D_use @ b_true_mat + eps_sn  # (239, n_mc)
        ay_sim = aop_use @ y_sn_sim             # (8, n_mc)
        oracle_scores = np.sum(b_true_mat * ay_sim, axis=0) - 0.5 * np.einsum("ib,ij,jb->b", b_true_mat, G_use, b_true_mat)

        per_method: dict[str, Any] = {}
        for method in ("FP", "TF"):
            sys_n0 = sys_leak_n0[method][:, None] if add_sys else 0.0
            sys_n2 = sys_leak_n2[method][:, None] if add_sys else 0.0
            b_hat_n0 = b_true_mat + src_noise_n0[method] + sys_n0
            b_hat_n2 = b_true_mat + src_noise_n2[method] + sys_n2
            b_hat_eb = eb_maps[method] @ b_hat_n2

            # Fixed-template cid5 scores for N0, N2, and EB shrunk mean
            sc_n0 = np.sum(b_hat_n0 * ay_sim, axis=0) - 0.5 * np.einsum("ib,ij,jb->b", b_hat_n0, G_use, b_hat_n0)
            sc_n2 = np.sum(b_hat_n2 * ay_sim, axis=0) - 0.5 * np.einsum("ib,ij,jb->b", b_hat_n2, G_use, b_hat_n2)
            sc_eb = np.sum(b_hat_eb * ay_sim, axis=0) - 0.5 * np.einsum("ib,ij,jb->b", b_hat_eb, G_use, b_hat_eb)

            # Coverage of nominal 68% / 95% confidence ellipsoid for N0 (diag cov) vs N2 (CORAS phys cov)
            inv_diag = np.linalg.inv(rcovs[method]["N0"]["cov_diag"])
            inv_phys = np.linalg.inv(rcovs[method]["N2"]["cov_phys_grp"])
            e_n0 = b_hat_n0 - b_true_mat
            e_n2 = b_hat_n2 - b_true_mat
            e_eb = b_hat_eb - b_true_mat
            q_n0 = np.einsum("ib,ij,jb->b", e_n0, inv_diag, e_n0)
            q_n2 = np.einsum("ib,ij,jb->b", e_n2, inv_phys, e_n2)
            def _dir_cos(bh: np.ndarray) -> float | None:
                if stf_amp <= 0.0:
                    return None
                num = np.sum(bh[3:] * b_true_mat[3:], axis=0)
                den = np.linalg.norm(bh[3:], axis=0) * np.linalg.norm(b_true_mat[3:], axis=0)
                return float(np.mean(num / np.maximum(den, 1e-30)))

            per_method[method] = {
                "R171_N0_diag": {
                    "beta_rmse_8d": float(np.sqrt(np.mean(np.sum(e_n0**2, axis=0)))),
                    "stf_rmse_5d": float(np.sqrt(np.mean(np.sum(e_n0[3:] ** 2, axis=0)))),
                    "mean_cid5_score": float(np.mean(sc_n0)),
                    "q05_50_95_score": np.quantile(sc_n0, [0.05, 0.5, 0.95]).tolist(),
                    "frac_score_negative": float(np.mean(sc_n0 < 0.0)),
                    "frac_score_le_m28p41": float(np.mean(sc_n0 <= -28.4126)),
                    "coverage_8d_68_95": [float(np.mean(q_n0 <= q68_8d)), float(np.mean(q_n0 <= q95_8d))],
                    "mean_stf_cosine": _dir_cos(b_hat_n0),
                },
                "R172_N2_CORAS": {
                    "beta_rmse_8d": float(np.sqrt(np.mean(np.sum(e_n2**2, axis=0)))),
                    "stf_rmse_5d": float(np.sqrt(np.mean(np.sum(e_n2[3:] ** 2, axis=0)))),
                    "mean_cid5_score": float(np.mean(sc_n2)),
                    "q05_50_95_score": np.quantile(sc_n2, [0.05, 0.5, 0.95]).tolist(),
                    "frac_score_negative": float(np.mean(sc_n2 < 0.0)),
                    "frac_score_le_m28p41": float(np.mean(sc_n2 <= -28.4126)),
                    "coverage_8d_68_95": [float(np.mean(q_n2 <= q68_8d)), float(np.mean(q_n2 <= q95_8d))],
                    "mean_stf_cosine": _dir_cos(b_hat_n2),
                },
                "R172_N2_EB_cross": {
                    "beta_rmse_8d": float(np.sqrt(np.mean(np.sum(e_eb**2, axis=0)))),
                    "stf_rmse_5d": float(np.sqrt(np.mean(np.sum(e_eb[3:] ** 2, axis=0)))),
                    "mean_cid5_score": float(np.mean(sc_eb)),
                    "q05_50_95_score": np.quantile(sc_eb, [0.05, 0.5, 0.95]).tolist(),
                    "frac_score_negative": float(np.mean(sc_eb < 0.0)),
                    "frac_score_le_m28p41": float(np.mean(sc_eb <= -28.4126)),
                    "mean_stf_cosine": _dir_cos(b_hat_eb),
                },
            }

        scen_out[sc_name] = {
            "stf_amp_percent_H0": stf_amp,
            "orientation": orient,
            "subsurvey_systematic_injected": add_sys,
            "response_kind": rkind,
            "oracle_true_template_mean_score": float(np.mean(oracle_scores)),
            "methods": per_method,
        }

    # Existing SDSS 2,048-mock reference summary (reused read-only; never treated as full CF4 calibration restoration)
    sdss_mock_summary: dict[str, Any] = {"path": str(SDSS_MOCK_NPZ), "present": SDSS_MOCK_NPZ.is_file()}
    if SDSS_MOCK_NPZ.is_file():
        with np.load(SDSS_MOCK_NPZ, allow_pickle=False) as m:
            slope = m["slope_obs_on_true"]
            obs_m = m["obs"]
            true_m = m["true"]
            cov_m = m["cov"].mean(0)
            stf_idx = np.concatenate([np.arange(9 * w + 4, 9 * w + 9) for w in range(4)])
            var_ratio = float(np.mean(np.diag(np.cov((obs_m - true_m).T))[stf_idx] / np.diag(cov_m)[stf_idx]))
            sdss_mock_summary.update({
                "n_mocks": int(len(slope)),
                "mean_slope_obs_on_true": float(np.mean(slope)),
                "sd_slope_obs_on_true": float(np.std(slope, ddof=1)),
                "noise_var_over_analytic_stf_mean": var_ratio,
                "r159_grouped_fp_factor_used_in_R172": GROUPED_FP_VAR_FACTOR_R159,
                "caveat": "SDSS L-PICOLA mocks validate FP grouped-noise excess (1.175x) only; mock count does not restore missing TF/global calibration.",
            })

    return {
        "schema": "htt.r172.mock_injection_validation/1",
        "n_mc": n_mc,
        "seed": seed,
        "chi2_8d_cutoffs_68_95": [q68_8d, q95_8d],
        "coverage_scope": (
            "Self-consistent calibration within the simulated meas*f_grp + 2MRS-constrained CORAS conditional "
            "residuals + sub-survey systematic generative model with zero source-SN PV cross-block; not an "
            "external unconditional-LCDM coverage proof."
        ),
        "sys_leak_N0_norm": {m: float(np.linalg.norm(sys_leak_n0[m])) for m in ("FP", "TF")},
        "sys_leak_N2_max_abs_zero_check": {m: float(np.max(np.abs(sys_leak_n2[m]))) for m in ("FP", "TF")},
        "scenarios": scen_out,
        "sdss_2048_mock_reference": sdss_mock_summary,
        "elapsed_seconds": float(time.monotonic() - t0),
    }
