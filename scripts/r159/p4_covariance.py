"""Stage 3C: P4 — Covariance defects (unconditional none, matched CORAS, sigma_nl, C_cal, C_sel, cross-terms) and 1.24x SDSS mock noise decomposition."""
from __future__ import annotations

import io
import json
import math
import tarfile
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import block_diag

from scripts import cf4_release as cr
from scripts.r103 import manticore_cf4_pv as pv
from scripts.r105 import coras_reduce
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import sdss_mocks as sm
from scripts.r157 import stf_windows as sw
from scripts.r157.sdss_mocks import unit
from scripts.r97 import cf4_genealogy_and_partial_id as r97
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P4_COVARIANCE.json"
CORAS_DIR = Path("/mnt/extdrive/htt_downloads/htt_r158")
CORAS_JSON = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"


def _quad(v, C, idx):
    return float(v[idx] @ np.linalg.solve(C[np.ix_(idx, idx)], v[idx]))


def _compute_spv_for_subset(H, t_sample, radii_hinv=(5.0, 15.0)):
    """Compute matrix-free EH98 S_PV(R) at R=5 and R=15 Mpc/h + high-k residual (1 - exp(-k^2 R^2)) on exact 21,185 cohort."""
    r30_sci, _, transport_cov, finufft = old._load_r30_and_bridge()
    z_sel = t_sample.cz / ci.C
    chi64, g64, _, _, _ = r30_sci.background(z_sel, 64)
    q_WF = (1.0 + t_sample.v / ci.C) / t_sample.v
    A = ci.windows(H, t_sample)[0]
    with np.load(old.TARGET_INV, allow_pickle=False) as inv:
        targets = np.asarray(inv["target"], dtype=float)
        _, _, _, wu_double = r30_sci.angular_rule(53)
        wu = wu_double / (4.0 * math.pi)
        bands = []
        for bi, (lo, hi) in enumerate(r30_sci.BANDS):
            k_grid, wk = r30_sci.cc_rule(32, lo, hi)
            bands.append({"k": k_grid, "wk": wk, "wu": wu, "indices": np.asarray(inv[f"C{bi}"], dtype=np.int64)})
    amp, _ = r30_sci.power_amplitude()
    positions = chi64[:, None] * t_sample.n
    modes = old._finufft_log_modes(finufft, targets, positions, t_sample.n, [g64 * q_WF], A, eps=1e-12)[0]
    radii_Mpc = np.asarray(radii_hinv, dtype=float) / r30_sci.H
    c_bands, _ = old._cov_from_projected_modes(bands, modes, amp, r30_sci, radii_Mpc)
    tot = c_bands[0] + c_bands[1]
    out = {R: 0.5 * (tot[36 * i:36 * (i + 1), 36 * i:36 * (i + 1)] + tot[36 * i:36 * (i + 1), 36 * i:36 * (i + 1)].T)
           for i, R in enumerate(radii_hinv)}
    # High-k residual above CORAS 15 Mpc/h smoothing: power * (1 - exp(-k^2 R_15^2/2))^2 * exp(-k^2 R_5^2)
    # Specifically for u_true - u_smooth where u_smooth = exp(-0.5 k^2 R15^2) u_true:
    # residual transfer is (exp(-0.5 k^2 R5^2) - exp(-0.5 k^2 R15^2))
    R5, R15 = radii_Mpc[0], radii_Mpc[1]
    parts = []
    for band in bands:
        for ik, k in enumerate(band["k"]):
            w = modes[band["indices"][ik]]
            smooth_diff = float(np.exp(-0.5 * (k * R5) ** 2) - np.exp(-0.5 * (k * R15) ** 2))
            scale = np.sqrt(band["wk"][ik] * r30_sci.power(k, amp) * band["wu"] / (2.0 * math.pi ** 2)) * smooth_diff
            block = (w * scale[:, None]).T  # (36, n_u)
            parts.extend([block.real, block.imag])
    F_hk = np.concatenate(parts, axis=1)
    C_hk = 0.5 * (F_hk @ F_hk.T + (F_hk @ F_hk.T).T)
    out["high_k_5_minus_15"] = C_hk
    return out


def part1_covariance_ladder(grouped_fp_noise_factor: float) -> dict:
    """Build exact covariance ladder for none, 2MPP_redshift, 2MRS_redshift, and CORAS_mean."""
    cubes = {
        "2MPP_redshift": pf.load_text(sw.PV / "2MPP_redshift.txt"),
        "2MRS_redshift": pf.load_text(sw.PV / "2MRS_redshift.txt"),
    }
    vc_all = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    runs = [CORAS_DIR / f"coras_{a}_{b}" for a, b in ((1, 64), (65, 128), (129, 192), (193, 256))]
    sites = np.loadtxt(runs[0] / "sites.tsv", dtype=[("id", "i8"), ("r", "f8"), ("th", "f8"), ("ph", "f8")])
    coras_ids = sites["id"]
    coras_mean_v = coras_reduce.read_radial(runs[0] / "mean.tsv", coras_ids)
    coras_res = np.asarray([
        coras_reduce.read_radial(d / f"residual_{s}.tsv", coras_ids)
        for d in runs for s in range(json.loads((d / "run.json").read_text())["first"], json.loads((d / "run.json").read_text())["last"] + 1)
    ], dtype=float)

    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        u2mpp, ok = sw.los(cubes["2MPP_redshift"], s_all)
        t = s_all.take(ok)
        u2mpp = u2mpp[ok]
        u2mrs, _ = sw.los(cubes["2MRS_redshift"], t)
        A, cov250, obs, _, sig250 = ci.windows(H, t)

        # Match CORAS ids
        id_map = {int(g): idx for idx, g in enumerate(coras_ids)}
        pos = np.array([id_map.get(int(g), -1) for g in t.ids], dtype=np.int64)
        assert np.all(pos >= 0), "Unexpected missing CORAS id in 21185 set"

        sci, *_ = old._load_r30_and_bridge()
        _, g64, _, _, _ = sci.background(t.cz / ci.C, 64)
        g0 = float(sci.background(np.array([0.0]), 64)[1][0])
        growth = pv.velocity_growth_ratio(g64, g0)

        # Measurement noise decomposed: N(0), N(150), N(250), and grouped-FP-adjusted N(150)
        q_WF = (1.0 + t.v / ci.C) / t.v
        d_meas = (ci.MAG * t.emu) ** 2
        F_meth = ci.method_fractions(t.ids)
        sdss_dom = F_meth[:, 0] > 0.5
        sig_150 = np.sqrt(d_meas + (150.0 * q_WF) ** 2)
        sig_150_fp = np.sqrt(d_meas * np.where(sdss_dom, grouped_fp_noise_factor, 1.0) + (150.0 * q_WF) ** 2)
        sig_250_fp = np.sqrt(d_meas * np.where(sdss_dom, grouped_fp_noise_factor, 1.0) + (250.0 * q_WF) ** 2)
        N_0 = H.joint_covariance(A, np.sqrt(d_meas))[0]
        N_150 = H.joint_covariance(A, sig_150)[0]
        N_150_fp = H.joint_covariance(A, sig_150_fp)[0]
        N_250_fp = H.joint_covariance(A, sig_250_fp)[0]

        # CORAS projected onto exact 21,185 cohort (both conv and conv * growth)
        draws_nog = (coras_res[:, pos] * q_WF[None, :]) @ A.T
        draws_grw = (coras_res[:, pos] * (q_WF * growth)[None, :]) @ A.T
        vc_sub_nog = np.cov(draws_nog, rowvar=False, ddof=1)
        vc_sub_grw = np.cov(draws_grw, rowvar=False, ddof=1)
        b_coras_mean = A @ (q_WF * growth * coras_mean_v[pos])

        # Unconditional S_PV(R=5, R=15) and high-k residual above 15 Mpc/h
        spv = _compute_spv_for_subset(H, t, radii_hinv=(5.0, 15.0))
        S_pv_5 = spv[5.0]
        C_hk = spv["high_k_5_minus_15"]

        # Calibration C_cal_sub and Selection C_sel_sub on 21,185 cohort
        t3 = r97._parse_complete_table3_for_selected(ids)
        W_sub = old.magnitude_weights(t3)[j][ok]
        f_p0b = r97.cf4_p0b.profile_method_offsets(t3["dm_vals_6"][j], t3["e_vals_6"][j])
        cov5 = f_p0b["cov_working_mag2"][1:, 1:]
        T_sub = -ci.MAG * (A @ W_sub)
        Sigma_cal = np.zeros((7, 7))
        Sigma_cal[1:6, 1:6] = cov5
        Sigma_cal += (0.087 ** 2) * np.ones((7, 7))
        Sigma_cal[6, 6] += 0.5 ** 2
        C_cal = 0.5 * (T_sub @ Sigma_cal @ T_sub.T + (T_sub @ Sigma_cal @ T_sub.T).T)
        # Also survey-level ZP (SDSS FP vs 6dF FP vs TF vs SN, 0.02 mag independent per survey)
        T_surv = -ci.MAG * (A @ F_meth)
        C_zp_0p02 = (0.02 ** 2) * (T_surv @ T_surv.T)

        # Selection J_sel on 21,185 cohort: boundary truncation + per-method Malmquist depth tilt
        z_full = cz / ci.C
        positive = (cz > 0) & (v > 0)
        selected = (z_full >= 0.01) & (z_full <= 0.10)
        _, _, _, _, _, b_low = old.tomography(H, n[selected | (positive & (z_full < 0.01))],
                                              cz[selected | (positive & (z_full < 0.01))],
                                              v[selected | (positive & (z_full < 0.01))],
                                              mu[selected | (positive & (z_full < 0.01))],
                                              emu[selected | (positive & (z_full < 0.01))])
        _, _, _, _, _, b_high = old.tomography(H, n[selected | (positive & (z_full > 0.10))],
                                               cz[selected | (positive & (z_full > 0.10))],
                                               v[selected | (positive & (z_full > 0.10))],
                                               mu[selected | (positive & (z_full > 0.10))],
                                               emu[selected | (positive & (z_full > 0.10))])
        _, _, _, _, _, b_all_sel = old.tomography(H, n[selected], cz[selected], v[selected], mu[selected], emu[selected])
        J_cut = np.column_stack(((b_low - b_all_sel).ravel(), (b_high - b_all_sel).ravel()))
        inv_vw = 1.0 / (sig250 ** 2)
        J_malm = np.zeros((36, 7))
        for mc in range(7):
            wm = W_sub[:, mc] * inv_vw
            if wm.sum() > 0:
                mbar = np.sum(wm * t.mu) / np.sum(wm)
                varm = np.sum(wm * (t.mu - mbar) ** 2) / np.sum(wm)
                sdm = math.sqrt(varm) if varm > 1e-6 else float(np.std(t.mu))
                J_malm[:, mc] = A @ (W_sub[:, mc] * (t.mu - mbar) / sdm)
        J_sel = np.column_stack((J_cut, J_malm))
        Sigma_sel = np.diag([1.0, 1.0] + [0.05 ** 2] * 7)
        C_sel = 0.5 * (J_sel @ Sigma_sel @ J_sel.T + (J_sel @ Sigma_sel @ J_sel.T).T)

        # Map-parameter uncertainty for 2MPP_redshift: sigma(beta*)/beta* = 0.021/0.431 = 0.0487, sigma(V_ext) = 23 km/s
        b_2mpp = A @ (q_WF * u2mpp)
        b_2mrs = A @ (q_WF * u2mrs)
        sg = t.supergalactic()
        V_ext_cols = np.column_stack([A @ (q_WF * sg[:, k]) for k in range(3)])
        U_map = np.column_stack((b_2mpp, V_ext_cols))
        Sigma_map_par = np.diag([(0.021 / 0.431) ** 2, 23.0 ** 2, 23.0 ** 2, 23.0 ** 2])
        C_map_par = 0.5 * (U_map @ Sigma_map_par @ U_map.T + (U_map @ Sigma_map_par @ U_map.T).T)

        # Map-data cross-covariance terms:
        # (a) Velocity-gradient mapping of redshift scatter epsilon_v=150 km/s into residual y - b_map:
        #     delta(y - b_map) ~ (1 - du_map/dcz) * q_WF * eps_v
        u_plus, ok_pl = pf.interpolate(cubes["2MPP_redshift"], sg * (t.cz + 150.0)[:, None])
        u_minus, ok_mn = pf.interpolate(cubes["2MPP_redshift"], sg * (t.cz - 150.0)[:, None])
        du_dcz = np.where(
            ok_pl & ok_mn,
            (np.einsum("ij,ij->i", u_plus, sg) - np.einsum("ij,ij->i", u_minus, sg)) / 300.0,
            0.0,
        )
        du_dcz = np.clip(du_dcz, -1.0, 1.0)
        sig_vgrad = np.sqrt(d_meas * np.where(sdss_dom, grouped_fp_noise_factor, 1.0) + ((1.0 - du_dcz) * 150.0 * q_WF) ** 2)
        N_150_fp_vgrad = H.joint_covariance(A, sig_vgrad)[0]
        C_cross_vgrad = N_150_fp_vgrad - N_150_fp

        # Evaluate ladder for 'none', '2MPP_redshift', '2MRS_redshift', 'CORAS_mean'
        residuals = {
            "none": obs,
            "2MPP_redshift": obs - b_2mpp,
            "2MRS_redshift": obs - b_2mrs,
            "CORAS_mean": obs - b_coras_mean,
        }
        none_covs = {
            "N250_plus_vc_all_R158": cov250 + vc_all,
            "N150_plus_Spv_R5": N_150 + S_pv_5,
            "N150_plus_Spv_R5_plus_Ccal_Csel": N_150 + S_pv_5 + C_cal + C_sel,
            "N150_fp_plus_Spv_R5_plus_Ccal_Csel": N_150_fp + S_pv_5 + C_cal + C_sel,
        }
        C_full_base = N_150_fp + vc_sub_grw + C_hk + C_cal + C_sel + C_map_par
        after_covs = {
            "C0_R158_N250_vc_all": cov250 + vc_all,
            "C1a_N250_vc_sub_nog": cov250 + vc_sub_nog,
            "C1b_N250_vc_sub_grw": cov250 + vc_sub_grw,
            "C2_N150_vc_sub_grw_plus_hk": N_150 + vc_sub_grw + C_hk,
            "C3_plus_Ccal_Csel": N_150 + vc_sub_grw + C_hk + C_cal + C_sel,
            "C3b_plus_survZP0p02": N_150 + vc_sub_grw + C_hk + C_cal + C_sel + C_zp_0p02,
            "C4_plus_2mpp_param": N_150 + vc_sub_grw + C_hk + C_cal + C_sel + C_map_par,
            "C5_plus_grouped_fp_factor": C_full_base,
            "C6_plus_vgrad_cross": N_150_fp_vgrad + vc_sub_grw + C_hk + C_cal + C_sel + C_map_par,
            "C6b_in_sample_cross_neg_bound": N_150_fp_vgrad + vc_sub_grw + C_hk + C_cal + C_sel,
            "C6c_in_sample_cross_pos_bound": N_150_fp_vgrad + vc_sub_grw + C_hk + C_cal + C_sel + 2.0 * C_map_par,
            "C5b_R158_vc_plus_grouped_fp_250": N_250_fp + vc_sub_grw,
        }

        ladder = {"none": {}, "after": {}}
        for nm, Cmat in none_covs.items():
            ladder["none"][nm] = {
                "stf_20": _quad(residuals["none"], Cmat, sw.STF),
                "dipole_12": _quad(residuals["none"], Cmat, sw.DIP),
                "trace_stf20": float(np.trace(Cmat[np.ix_(sw.STF, sw.STF)])),
            }
        for fld in ("2MPP_redshift", "2MRS_redshift", "CORAS_mean"):
            ladder["after"][fld] = {}
            for nm, Cmat in after_covs.items():
                rvec = residuals[fld]
                ladder["after"][fld][nm] = {
                    "stf_20": _quad(rvec, Cmat, sw.STF),
                    "dipole_12": _quad(rvec, Cmat, sw.DIP),
                    "both_32": _quad(rvec, Cmat, sw.KEEP),
                    "trace_stf20": float(np.trace(Cmat[np.ix_(sw.STF, sw.STF)])),
                }

        # Check 2M++ vs 2MRS galaxy density at 100-200 Mpc/h
        tpp = pd.read_csv(ci.RAW / "EDDtable01Dec2026080016.txt", skiprows=[0, 2], low_memory=False)
        v_2mpp = pd.to_numeric(tpp["Vcmb"], errors="coerce").to_numpy()
        v_2mpp = v_2mpp[np.isfinite(v_2mpp) & (v_2mpp > 1000) & (v_2mpp < 20000)]
        h_2mpp, edges = np.histogram(v_2mpp, bins=4, range=(2000.0, 20000.0))

    return {
        "n_2mpp_defined": int(len(t.ids)),
        "n_coras_sites": int(len(coras_ids)),
        "n_extra_in_coras": int(len(coras_ids) - len(t.ids)),
        "grouped_fp_noise_factor_applied": grouped_fp_noise_factor,
        "component_traces_stf20": {
            "N_0_meas": float(np.trace(N_0[np.ix_(sw.STF, sw.STF)])),
            "N_150": float(np.trace(N_150[np.ix_(sw.STF, sw.STF)])),
            "N_250": float(np.trace(cov250[np.ix_(sw.STF, sw.STF)])),
            "N_150_grouped_fp": float(np.trace(N_150_fp[np.ix_(sw.STF, sw.STF)])),
            "vc_all": float(np.trace(vc_all[np.ix_(sw.STF, sw.STF)])),
            "vc_sub_nog": float(np.trace(vc_sub_nog[np.ix_(sw.STF, sw.STF)])),
            "vc_sub_grw": float(np.trace(vc_sub_grw[np.ix_(sw.STF, sw.STF)])),
            "S_pv_R5": float(np.trace(S_pv_5[np.ix_(sw.STF, sw.STF)])),
            "C_hk_5_minus_15": float(np.trace(C_hk[np.ix_(sw.STF, sw.STF)])),
            "C_cal": float(np.trace(C_cal[np.ix_(sw.STF, sw.STF)])),
            "C_sel": float(np.trace(C_sel[np.ix_(sw.STF, sw.STF)])),
            "C_map_par": float(np.trace(C_map_par[np.ix_(sw.STF, sw.STF)])),
        },
        "ladder": ladder,
        "2mpp_galaxy_counts_2k_to_20k": {"edges_kms": edges.tolist(), "counts": h_2mpp.tolist()},
    }


def _mock_decompose_worker(args):
    """Stream-process one SDSS PV mock to decompose the 1.24x noise variance excess."""
    name, blob = args
    cols = ["RA", "Dec", "z_obs", "z_true", "z_obs_cen", "cen_flag", "rtrue", "r", "i", "s",
            "logdist_true", "logdist", "logdist_err"]
    t = pd.read_csv(io.BytesIO(blob), usecols=cols)
    z = t["z_obs"].to_numpy(float)
    zc = t["z_obs_cen"].to_numpy(float)
    k = (zc >= 0.01) & (zc <= 0.10) & (z > 0)
    t = t[k].reset_index(drop=True)
    z = t["z_obs"].to_numpy(float)
    zc = t["z_obs_cen"].to_numpy(float)
    n = unit(t["RA"].to_numpy(float), t["Dec"].to_numpy(float))
    err = t["logdist_err"].to_numpy(float)
    ld_obs = t["logdist"].to_numpy(float)
    ld_true = t["logdist_true"].to_numpy(float)
    cen = t["cen_flag"].to_numpy(int) == 1
    diff_ld = ld_obs - ld_true  # dex noise (invariant to comoving shift!)

    # 1) Regress (ld_obs - ld_true) on (1, s, i, rtrue) to isolate mock-wide FP fit fluctuation
    X_fp = np.column_stack((np.ones(len(t)), t["s"].to_numpy(float), t["i"].to_numpy(float), t["rtrue"].to_numpy(float)))
    w_fp = 1.0 / err ** 2
    beta_fp = np.linalg.solve(X_fp.T @ (X_fp * w_fp[:, None]), X_fp.T @ (w_fp * diff_ld))
    diff_ld_detrend = diff_ld - X_fp @ beta_fp

    # 2) Galaxy-level window matrices (matching R157 A1)
    A_gal, sig_gal = sm.window_map(n, zc, err)
    shift = np.log(sm.comoving(zc) / sm.comoving(z))
    y_noise_gal = sm.LN10 * diff_ld
    y_noise_det = sm.LN10 * diff_ld_detrend
    cov_gal = (A_gal * sig_gal) @ (A_gal * sig_gal).T
    # Analytic noise-only variance (without 250 km/s! Wait: noise = obs - true cancels true velocity, so analytic noise variance is A * (LN10*err)^2 * A^T!)
    sig_meas_only = sm.LN10 * err
    cov_gal_meas = (A_gal * sig_meas_only) @ (A_gal * sig_meas_only).T

    # 3) Group galaxies into parent halos by exact z_obs_cen (1e-9 rounding) and compute CF4-style group estimator!
    # In Howlett+2022 mocks, z_obs_cen is identical for all members of the same halo (or singletons).
    zc_key = np.round(zc, 9)
    _, inv, counts = np.unique(zc_key, return_inverse=True, return_counts=True)
    ng = len(counts)
    w_i = err ** -2
    w_sum = np.bincount(inv, weights=w_i, minlength=ng)
    ld_obs_g = np.bincount(inv, weights=w_i * (ld_obs + shift / sm.LN10), minlength=ng) / w_sum
    ld_true_g = np.bincount(inv, weights=w_i * (ld_true + shift / sm.LN10), minlength=ng) / w_sum
    err_g = w_sum ** -0.5
    zc_g = np.bincount(inv, weights=w_i * zc, minlength=ng) / w_sum
    # Group unit direction: weighted mean normalized
    nx_g = np.bincount(inv, weights=w_i * n[:, 0], minlength=ng)
    ny_g = np.bincount(inv, weights=w_i * n[:, 1], minlength=ng)
    nz_g = np.bincount(inv, weights=w_i * n[:, 2], minlength=ng)
    n_g = np.column_stack((nx_g, ny_g, nz_g))
    n_g /= np.linalg.norm(n_g, axis=1)[:, None]

    A_grp, sig_grp = sm.window_map(n_g, zc_g, err_g)
    cov_grp_tot = (A_grp * sig_grp) @ (A_grp * sig_grp).T
    cov_grp_meas = (A_grp * (sm.LN10 * err_g)) @ (A_grp * (sm.LN10 * err_g)).T

    # Pointwise standardized variance ratios
    iso = cen & (counts[inv] == 1)
    sat = ~cen
    z_std_all = diff_ld / err
    z_std_iso = diff_ld[iso] / err[iso]
    z_std_sat = diff_ld[sat] / err[sat]
    z_std_det_iso = diff_ld_detrend[iso] / err[iso]

    return {
        "name": name,
        "n_gal": int(len(t)),
        "n_grp": int(ng),
        "frac_iso_centrals": float(iso.mean()),
        "pw_var_all": float(np.var(z_std_all)),
        "pw_var_iso": float(np.var(z_std_iso)),
        "pw_var_sat": float(np.var(z_std_sat)),
        "pw_var_iso_fp_detrend": float(np.var(z_std_det_iso)),
        "gal_noise": A_gal @ y_noise_gal,
        "gal_noise_detrend": A_gal @ y_noise_det,
        "diag_cov_gal_tot": np.diag(cov_gal),
        "diag_cov_gal_meas": np.diag(cov_gal_meas),
        "grp_obs": A_grp @ (sm.LN10 * ld_obs_g),
        "grp_true": A_grp @ (sm.LN10 * ld_true_g),
        "grp_noise": A_grp @ (sm.LN10 * (ld_obs_g - ld_true_g)),
        "diag_cov_grp_tot": np.diag(cov_grp_tot),
        "diag_cov_grp_meas": np.diag(cov_grp_meas),
    }


def part2_mock_noise_decomposition(n_boxes: int = 256) -> dict:
    """Stream observer-0 mocks (256 independent simulation boxes) to decompose 1.24x noise excess."""
    # First check on SDSS_MOCK_WINDOWS.npz that observer-0 subset (256 boxes) matches all 2048 mocks
    M = np.load("/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz")
    names = M["name"].astype(str)
    obs0_mask = np.array([n.endswith(".0_err_corr") for n in names])
    noise_all = M["obs"] - M["true"]
    ana_all = M["cov"].mean(0)
    r_all_stf = float(np.mean(np.diag(np.cov(noise_all.T))[sm.STF] / np.diag(ana_all)[sm.STF]))
    noise_obs0 = noise_all[obs0_mask]
    ana_obs0 = M["cov"][obs0_mask].mean(0)
    r_obs0_stf = float(np.mean(np.diag(np.cov(noise_obs0.T))[sm.STF] / np.diag(ana_obs0)[sm.STF]))

    # Stream observer-0 mocks from mocks.tar.gz (1 per independent box, 256 boxes)
    done = []
    with tarfile.open(ci.RAW / "mocks.tar.gz", "r|gz") as tar, ProcessPoolExecutor(max_workers=4) as ex:
        pend = set()
        for m in tar:
            if not m.isfile():
                continue
            bn = Path(m.name).name
            if not bn.endswith(".0_err_corr"):
                continue
            blob = tar.extractfile(m).read()
            pend.add(ex.submit(_mock_decompose_worker, (bn, blob)))
            while len(pend) >= 8:
                d, pend = wait(pend, return_when=FIRST_COMPLETED)
                done.extend(x.result() for x in d)
            if len(done) + len(pend) >= n_boxes:
                break
        done.extend(x.result() for x in pend)

    def _ratio(arr_key, diag_key, idx):
        X = np.array([r[arr_key] for r in done])
        D = np.mean([r[diag_key] for r in done], axis=0)
        return (np.diag(np.cov(X.T))[idx] / D[idx]).reshape(4, -1).mean(1).tolist()

    gal_tot = _ratio("gal_noise", "diag_cov_gal_tot", sm.STF)
    gal_meas = _ratio("gal_noise", "diag_cov_gal_meas", sm.STF)
    gal_det_tot = _ratio("gal_noise_detrend", "diag_cov_gal_tot", sm.STF)
    gal_det_meas = _ratio("gal_noise_detrend", "diag_cov_gal_meas", sm.STF)
    grp_noise_tot = _ratio("grp_noise", "diag_cov_grp_tot", sm.STF)
    grp_noise_meas = _ratio("grp_noise", "diag_cov_grp_meas", sm.STF)
    grp_obs_tot = _ratio("grp_obs", "diag_cov_grp_tot", sm.STF)
    grp_flow_tot = _ratio("grp_true", "diag_cov_grp_tot", sm.STF)

    return {
        "npz_check_2048_vs_256_obs0_stf_ratio": {"all_2048": r_all_stf, "obs0_256": r_obs0_stf},
        "n_streamed_independent_boxes": len(done),
        "mean_galaxies_per_mock": float(np.mean([r["n_gal"] for r in done])),
        "mean_halos_per_mock": float(np.mean([r["n_grp"] for r in done])),
        "mean_frac_isolated_centrals": float(np.mean([r["frac_iso_centrals"] for r in done])),
        "pointwise_standardized_variance_mean": {
            "all_galaxies": float(np.mean([r["pw_var_all"] for r in done])),
            "isolated_centrals": float(np.mean([r["pw_var_iso"] for r in done])),
            "satellites": float(np.mean([r["pw_var_sat"] for r in done])),
            "isolated_centrals_fp_detrended": float(np.mean([r["pw_var_iso_fp_detrend"] for r in done])),
        },
        "window_stf_variance_ratios_by_window": {
            "gal_noise_over_tot_analytic": gal_tot,
            "gal_noise_over_meas_only": gal_meas,
            "gal_fp_detrended_over_tot_analytic": gal_det_tot,
            "gal_fp_detrended_over_meas_only": gal_det_meas,
            "grouped_halo_noise_over_tot_analytic": grp_noise_tot,
            "grouped_halo_noise_over_meas_only": grp_noise_meas,
            "grouped_halo_observed_over_tot_analytic": grp_obs_tot,
            "grouped_halo_flows_over_tot_analytic": grp_flow_tot,
        },
        "mean_stf_ratio_summary": {
            "gal_noise_over_tot": float(np.mean(gal_tot)),
            "gal_noise_over_meas": float(np.mean(gal_meas)),
            "gal_fp_detrended_over_tot": float(np.mean(gal_det_tot)),
            "grouped_halo_noise_over_tot": float(np.mean(grp_noise_tot)),
            "grouped_halo_noise_over_meas": float(np.mean(grp_noise_meas)),
        },
    }


def main():
    p2 = part2_mock_noise_decomposition(256)
    p1 = part1_covariance_ladder(grouped_fp_noise_factor=p2["mean_stf_ratio_summary"]["grouped_fp_noise_over_tot"]
                               if "grouped_fp_noise_over_tot" in p2["mean_stf_ratio_summary"]
                               else p2["mean_stf_ratio_summary"]["grouped_halo_noise_over_tot"])
    res = {
        "schema": "htt.r159.p4_covariance/1",
        "part2_mock_noise_decomposition": p2,
        "part1_covariance_ladder": p1,
    }
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("Wrote", OUT)
    print("Mock noise summary:", p2["mean_stf_ratio_summary"])
    print("Pointwise var:", p2["pointwise_standardized_variance_mean"])
    print("Covariance ladder none STF20:", {k: round(v["stf_20"], 2) for k, v in p1["ladder"]["none"].items()})
    print("Covariance ladder 2MPP STF20:", {k: round(v["stf_20"], 2) for k, v in p1["ladder"]["after"]["2MPP_redshift"].items()})


if __name__ == "__main__":
    main()
