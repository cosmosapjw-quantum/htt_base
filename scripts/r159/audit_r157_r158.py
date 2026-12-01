"""Stage 3A: Independent code & mathematical audit of R157 and R158 (Section 4).

Tests all 7 counterexample targets without modifying any existing file.
Outputs structured findings with file:line, reproduction info, and exact numerical impact.
"""
from __future__ import annotations

import json
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd
from astropy.io import fits
from scipy.linalg import cho_factor, cho_solve

from scripts import cf4_release as cr
from scripts.r104 import cf4_2mrs_field as r104
from scripts.r105 import coras_reduce
from scripts.r108 import frame_cf4_joint as fj
from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import sdss_mocks as sm
from scripts.r157 import stf_windows as sw
from scripts.r97 import cf4_genealogy_and_partial_id as r97
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/AUDIT_DEFECTS.json"
CORAS_DIR = Path("/mnt/extdrive/htt_downloads/htt_r158")
CORAS_JSON = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"


def _load_coras_residuals(ids_target):
    """Load CORAS mean + 256 residuals aligned to `ids_target`."""
    runs = [CORAS_DIR / f"coras_{a}_{b}" for a, b in ((1, 64), (65, 128), (129, 192), (193, 256))]
    sites = np.loadtxt(runs[0] / "sites.tsv", dtype=[("id", "i8"), ("r", "f8"), ("th", "f8"), ("ph", "f8")])
    coras_ids = sites["id"]
    idx_map = {int(g): i for i, g in enumerate(coras_ids)}
    mapped = np.array([idx_map.get(int(g), -1) for g in ids_target], dtype=np.int64)
    in_coras = mapped >= 0
    mean_v = coras_reduce.read_radial(runs[0] / "mean.tsv", coras_ids)
    draws = []
    for d in runs:
        rec = json.loads((d / "run.json").read_text())
        for s in range(rec["first"], rec["last"] + 1):
            draws.append(coras_reduce.read_radial(d / f"residual_{s}.tsv", coras_ids))
    res_mat = np.asarray(draws, dtype=float)  # (256, 21530)
    return coras_ids, mapped, in_coras, mean_v, res_mat


def audit_1_jacobians_and_coords() -> dict:
    """Check (1+fV/c)/fV vs (1+cz/c)/cz vs Hui-Greene -MAG*j64 vs frame_cf4_joint.bulk_rows; pvhub coords."""
    cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
    vc = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        u_los, ok = sw.los(cube, s)
        t = s.take(ok)
        u_los = u_los[ok]
        A, cov, obs, _, _ = ci.windows(H, t)
        sci, *_ = old._load_r30_and_bridge()
        _, _, j64, _, _ = sci.background(t.cz / ci.C, 64)

        jacs = {
            "fV_R156_R158": (1.0 + t.v / ci.C) / t.v,
            "cz_R157_ext": (1.0 + t.cz / ci.C) / t.cz,
            "HuiGreene_exact_j64": -ci.MAG * j64,
            "frame_cf4_joint_bulk_rows": (1.0 + t.cz / ci.C) * (1.0 / (t.cz / ci.C) + fj.dlnf_dz(t.cz / ci.C)) / ci.C,
        }
        tot = cov + vc
        c32 = tot[np.ix_(sw.KEEP, sw.KEEP)]
        out = {"n_defined": int(ok.sum()), "jacobian_variants": {}}
        for name, q in jacs.items():
            b = A @ (q * u_los)
            summ = sw.summary(obs - b, cov, tot)
            sc, se, q32, _ = sw.gls(obs[sw.KEEP], b[sw.KEEP][:, None], c32)
            out["jacobian_variants"][name] = {
                "ratio_to_fV_z0p025_0p06": [float(np.median(q[(t.cz / ci.C > 0.02) & (t.cz / ci.C < 0.03)] / jacs["fV_R156_R158"][(t.cz / ci.C > 0.02) & (t.cz / ci.C < 0.03)])),
                                            float(np.median(q[(t.cz / ci.C > 0.055) & (t.cz / ci.C < 0.065)] / jacs["fV_R156_R158"][(t.cz / ci.C > 0.055) & (t.cz / ci.C < 0.065)]))],
                "stf_20": summ["stf_20"]["chi2_measurement_plus_coras"],
                "dipole_12": summ["dipole_12"]["chi2_measurement_plus_coras"],
                "s": float(sc[0]),
                "s_se": float(se[0]),
            }

        # Check frame_cf4_joint bulk_rows missing -1/C beaming term
        X, y, sig, A_all, cov_all, b_all = old.tomography(H, n[j], cz[j], v[j], mu[j], emu[j])
        theta = b_all.ravel()
        t3 = r97._parse_complete_table3_for_selected(ids)
        W = old.magnitude_weights(t3)[j]
        f = r97.cf4_p0b.profile_method_offsets(t3["dm_vals_6"][j], t3["e_vals_6"][j])
        cov5 = f["cov_working_mag2"][1:, 1:]
        Sigma_cal = np.zeros((7, 7))
        Sigma_cal[1:6, 1:6] = cov5
        Sigma_cal += 0.087 ** 2 * np.ones((7, 7))
        Sigma_cal[6, 6] += 0.5 ** 2
        T = -ci.MAG * (A_all @ W)
        C_cal = T @ Sigma_cal @ T.T
        C_wc = 0.5 * (cov_all + C_cal + (cov_all + C_cal).T)
        z_sel = cz[j] / ci.C
        _, _, j64_all, _, _ = sci.background(z_sel, 64)
        J_B_code = A_all @ fj.bulk_rows(z_sel, n[j])
        J_B_exact = A_all @ ((-ci.MAG * j64_all)[:, None] * n[j])
        J_H = A_all @ fj.hdipole_rows(z_sel, n[j])
        P = fj.nuisance_design()
        Mg = fj.icrs_to_gal_matrix()
        npar = P.shape[1]
        joint_cmp = {}
        for label, JB in (("code_bulk_rows_omits_beaming", J_B_code), ("exact_hui_greene_j64", J_B_exact)):
            for cname, Cmat in (("working", cov_all), ("working_plus_cal", C_wc)):
                D_mb = np.hstack([P, JB])
                D_mbh = np.hstack([P, JB, J_H])
                b1, cb1, chi1 = fj.gls(theta, D_mb, Cmat)
                b2, cb2, chi2 = fj.gls(theta, D_mbh, Cmat)
                joint_cmp[f"{label}|{cname}"] = {
                    "MB_chi2": chi1,
                    "MB_bulk_kms": fj.vector_summary(b1[npar:npar + 3], cb1[npar:npar + 3, npar:npar + 3], Mg)["amplitude"],
                    "MBH_chi2": chi2,
                    "MBH_bulk_kms": fj.vector_summary(b2[npar:npar + 3], cb2[npar:npar + 3, npar:npar + 3], Mg)["amplitude"],
                    "MBH_h_amp": fj.vector_summary(b2[npar + 3:npar + 6], cb2[npar + 3:npar + 6, npar + 3:npar + 6], Mg)["amplitude"],
                }
        out["frame_cf4_joint_bulk_beaming_defect"] = joint_cmp

    # Check pvhub cube[0] (vproj) vs radial projection at grid nodes, and EDD SGX,SGY,SGZ vs nsg*cz
    ax = pf.LOW + pf.BIN * np.arange(pf.NODES)
    X3, Y3, Z3 = np.meshgrid(ax, ax, ax, indexing="ij")
    R3 = np.sqrt(X3 ** 2 + Y3 ** 2 + Z3 ** 2)
    mask = np.isfinite(cube[0]) & (R3 > 0)
    vproj_calc = (cube[1] * X3 + cube[2] * Y3 + cube[3] * Z3) / np.where(R3 > 0, R3, 1.0)
    out["pvhub_vproj_max_abs_diff_kms"] = float(np.nanmax(np.abs(cube[0][mask] - vproj_calc[mask])))
    g = cr.groups()
    nsg = ci.Sample(g.pgc.to_numpy(), np.column_stack((np.cos(np.deg2rad(g.RA)) * np.cos(np.deg2rad(g.DE)),
                                                       np.sin(np.deg2rad(g.RA)) * np.cos(np.deg2rad(g.DE)),
                                                       np.sin(np.deg2rad(g.DE)))),
                    g.DMzp.to_numpy(), g.eDM.to_numpy(), g.Vcmb.to_numpy(), g.fV.to_numpy()).supergalactic()
    sg_diff_vcmb = np.abs(nsg * g.Vcmb.to_numpy()[:, None] - g[["SGX", "SGY", "SGZ"]].to_numpy(float))
    sg_diff_fv = np.abs(nsg * g.fV.to_numpy()[:, None] - g[["SGX", "SGY", "SGZ"]].to_numpy(float))
    out["edd_sgxyz_vs_nsg_vcmb_max_abs_kms"] = float(np.max(sg_diff_vcmb))
    out["edd_sgxyz_vs_nsg_vcmb_rms_kms"] = float(np.sqrt(np.mean(sg_diff_vcmb ** 2)))
    out["edd_sgxyz_vs_nsg_fv_max_abs_kms"] = float(np.max(sg_diff_fv))
    out["edd_sgxyz_vs_nsg_fv_rms_kms"] = float(np.sqrt(np.mean(sg_diff_fv ** 2)))
    return out


def audit_2_edd_tables_anchors_vhel() -> dict:
    """Check EDD 3-table consistency, 228 anchor errors, edd_selection drop, and Vhel corruption in frame_cf4_joint."""
    vel = cr.table("kcf4allvel")
    grp = cr.table("kcf4allgroup")
    gal = cr.table("kallcf4")
    # Check Vhel vs Vcmb
    vhel_diff = np.abs(vel.Vhel - vel.Vcmb)
    # Check 228 anchor-only groups
    miss = ~(vel.eDM > 0)
    z_vel = vel.Vcmb.to_numpy(float) / cr.C
    miss_sel = miss & (z_vel >= 0.01) & (z_vel <= 0.10)
    # Check kallcf4 errors for those 228 anchor-only groups
    gal_anc = gal[gal["1PGC"].isin(vel.pgc[miss])]
    t4_viz = {int(l[:7]): (float(l[8:14]), float(l[15:20])) for l in cr.ANCHOR_ERRORS.read_text().splitlines() if l.strip()}
    # Check boundary sensitivity near z = 0.01 and 0.10 (integer km/s rounding: +-0.5 km/s)
    near_lo = int(np.sum((np.abs(vel.Vcmb - 0.01 * cr.C) <= 1.0)))
    near_hi = int(np.sum((np.abs(vel.Vcmb - 0.10 * cr.C) <= 1.0)))

    # Compare edd_selection() (drops 2 anchor groups -> 21,183) vs cr.selected() (21,185)
    cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
    vc = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_full = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        s_drop = ci.edd_selection()
        b_full = sw.field_block(H, s_full, {"2MPP_redshift": cube}, vc, zero=False)["2MPP_redshift"]
        b_drop = sw.field_block(H, s_drop, {"2MPP_redshift": cube}, vc, zero=False)["2MPP_redshift"]

    # Check frame_cf4_joint Vhel corruption on R158 EDD!
    from obsstat.catalogue_frame_registry import FrameRegistry
    reg_json = ROOT / "docs/research_program/observational_publication_20261015/R108_LOS_ATLAS_DATA_20261124/FRAME/CATALOGUE_FRAME_REGISTRY.json"
    reg = FrameRegistry.from_json(reg_json)
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = old.catalog()
        j = np.flatnonzero((cz / ci.C >= 0.01) & (cz / ci.C <= 0.10))
        j = j[np.argsort(ids[j])]
        _, _, _, A, cov_work, b_all = old.tomography(H, n[j], cz[j], v[j], mu[j], emu[j])
        theta = b_all.ravel()
        Mg = fj.icrs_to_gal_matrix()
        n_gal = n[j] @ Mg.T
        g_edd = cr.groups().set_index("pgc").loc[ids[j]]
        vh_edd = g_edd.Vhel.to_numpy(float)
        # Reconstruct true heliocentric redshift from Vcmb by inverting cf4_t4_helio_to_cmb!
        z_cmb = cz[j] / ci.C
        # Use exact relativistic vs linear release inversion of Fixsen dipole
        z_rel_bug, _ = reg.photon_to_rest("cf4_t4_helio_to_cmb", vh_edd / ci.C, n_gal, release_id=fj.CF4_RELEASE_ID)
        bug_err_kms = ci.C * z_rel_bug - cz[j]
        # Clean heliocentric redshift inferred from Vcmb (matching release linear sum)
        zh_clean, _ = reg.photon_to_moving("cf4_t4_helio_to_cmb", z_cmb, n_gal, release_id=fj.CF4_RELEASE_ID)
        z_pl_bug, _ = reg.photon_to_rest("planck2018_solar_dipole", vh_edd / ci.C, n_gal, formula="exact_relativistic", release_id=fj.CF4_RELEASE_ID)
        z_pl_clean, _ = reg.photon_to_rest("planck2018_solar_dipole", zh_clean, n_gal, formula="exact_relativistic", release_id=fj.CF4_RELEASE_ID)
        lnfz = lambda zz: np.log(fj.f_curv(zz) * zz)
        dth_bug = A @ (lnfz(z_pl_bug) - lnfz(z_rel_bug))
        dth_clean = A @ (lnfz(z_pl_clean) - lnfz(z_cmb))
        P = fj.nuisance_design()
        D = np.hstack([P, A @ fj.bulk_rows(z_cmb, n[j]), A @ fj.hdipole_rows(z_cmb, n[j])])
        npar = P.shape[1]
        b0, _, _ = fj.gls(theta, D, cov_work)
        b_bug, _, _ = fj.gls(theta + dth_bug, D, cov_work)
        b_cln, _, _ = fj.gls(theta + dth_clean, D, cov_work)
        shift_bug = {"bulk_gal": (Mg @ (b_bug[npar:npar + 3] - b0[npar:npar + 3])).tolist(),
                     "h_gal": (Mg @ (b_bug[npar + 3:npar + 6] - b0[npar + 3:npar + 6])).tolist()}
        shift_cln = {"bulk_gal": (Mg @ (b_cln[npar:npar + 3] - b0[npar:npar + 3])).tolist(),
                     "h_gal": (Mg @ (b_cln[npar + 3:npar + 6] - b0[npar + 3:npar + 6])).tolist()}

    return {
        "n_vel": len(vel), "n_grp": len(grp), "n_gal": len(gal),
        "n_vel_minus_grp_id": len(set(vel.pgc) ^ set(grp.pgc)),
        "max_abs_DMzp_vel_vs_grp": float(np.max(np.abs(vel.sort_values("pgc").DMzp.to_numpy() - grp.sort_values("pgc").DM_zp.to_numpy()))),
        "max_abs_Vcmb_vel_vs_grp": int(np.max(np.abs(vel.sort_values("pgc").Vcmb.to_numpy() - grp.sort_values("pgc").Vcmb.to_numpy()))),
        "n_anchor_missing_eDM_total": int(miss.sum()),
        "n_anchor_missing_eDM_selected": int(miss_sel.sum()),
        "anchor_missing_selected_pgc": vel.pgc[miss_sel].tolist(),
        "anchor_gal_count_in_kallcf4": len(gal_anc),
        "near_z_boundary_1kms": {"z0p01": near_lo, "z0p10": near_hi},
        "edd_selection_drop_2_anchors": {
            "n_full": 21185, "n_drop": b_drop["n"] if "n" in b_drop else 21183,
            "stf20_full_vs_drop": [b_full["stf_20"]["chi2_measurement_plus_coras"], b_drop["stf_20"]["chi2_measurement_plus_coras"]],
            "s_full_vs_drop": [b_full["scale_fit"]["s"], b_drop["scale_fit"]["s"]],
        },
        "frame_cf4_joint_Vhel_corruption": {
            "n_vhel_gt_20kms_off_after_dipole": int(np.sum(np.abs(bug_err_kms) > 20.0)),
            "bug_V3k_minus_registry_max_abs_kms": float(np.max(np.abs(bug_err_kms))),
            "bug_V3k_minus_registry_rms_kms": float(np.sqrt(np.mean(bug_err_kms ** 2))),
            "shift_bug_Vhel": shift_bug,
            "shift_clean_Vcmb": shift_cln,
        },
    }


def audit_3_method_weights_and_r100() -> dict:
    """Compare R100 col 2 vs col 1 on EDD, and method_fractions vs magnitude_weights."""
    from scripts.r100 import cf4_upstream_and_kband as r100
    from scripts.r158 import recompute as r158
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        t3 = r97._parse_complete_table3_for_selected(ids)
        W_t3 = old.magnitude_weights(t3)[j]
        F_t2 = ci.method_fractions(ids[j])
        # Compare W_t3 (SNIa, FP, TFR, SBFm, SBFir, SNII, DirectCal) vs F_t2 (SDSS_FP, 6dF_FP, other_FP, TF, SN, other)
        fp_share_t3 = W_t3[:, 1]
        fp_share_t2 = F_t2[:, 0] + F_t2[:, 1] + F_t2[:, 2]
        tf_share_t3 = W_t3[:, 2]
        tf_share_t2 = F_t2[:, 3]
        sn_share_t3 = W_t3[:, 0]
        sn_share_t2 = F_t2[:, 4]
        other_share_t3 = W_t3[:, 3] + W_t3[:, 4] + W_t3[:, 5] + W_t3[:, 6]
        other_share_t2 = F_t2[:, 5]

        # Groups where kcf4allvel uses DM_av (calibrators excluded) but method_fractions puts calibrator weight into 'other'
        g_t3 = cr.table("kcf4allgroup").set_index("pgc").loc[ids[j]]
        mixed_cal = (g_t3.DM_cal > 0) & (g_t3.DM_av > 0)
        missing_in_kallcf4 = F_t2.sum(1) == 0

        # Check R100 column 2 vs column 1 bug on EDD
        t2_edd = r158.edd_table2(r100)()
        sdss = r100.load_sdss_pv()
        pgc_to_t2 = {}
        for i, g in enumerate(t2_edd["pgc"]):
            pgc_to_t2.setdefault(int(g), []).append(i)
        s_idx, st_idx = [], []
        for i, g in enumerate(sdss["pgc"]):
            hits = pgc_to_t2.get(int(g), [])
            if len(hits) == 1:
                s_idx.append(i)
                st_idx.append(hits[0])
        s_idx, st_idx = np.asarray(s_idx), np.asarray(st_idx)
        dl_s = r100._fiducial_dl_mpc_h100(sdss["zcmb"][s_idx], Om=0.315)
        mu_s = 5.0 * np.log10(dl_s) + 25.0
        diff_s_plus = (t2_edd["dmfp"][st_idx] - mu_s) - 5.0 * sdss["logdist_corr"][s_idx]
        mu_s_consistent = mu_s - 5.0 * sdss["logdist_corr"][s_idx] + float(np.mean(diff_s_plus))
        mu_s_delta = mu_s_consistent - t2_edd["dmfp"][st_idx]
        ww_s = t2_edd["edmfp"][st_idx] ** -2
        sel_g_map = {int(g): i for i, g in enumerate(ids[j])}
        sum_w_s = np.zeros(len(j))
        sum_w_d = np.zeros(len(j))
        s_in_sel = np.array([sel_g_map.get(int(t2_edd["pgc1"][ti]), -1) for ti in st_idx], dtype=np.int64)
        ok_sel = s_in_sel >= 0
        np.add.at(sum_w_s, s_in_sel[ok_sel], ww_s[ok_sel])
        np.add.at(sum_w_d, s_in_sel[ok_sel], ww_s[ok_sel] * mu_s_delta[ok_sel])
        has_s = sum_w_s > 0
        _, _, _, _, _, b_pub = old.tomography(H, n[j], cz[j], v[j], mu[j], emu[j])
        d_col2 = np.zeros(len(j))
        d_col2[has_s] = W_t3[has_s, 2] * (sum_w_d[has_s] / sum_w_s[has_s])
        d_col1 = np.zeros(len(j))
        d_col1[has_s] = W_t3[has_s, 1] * (sum_w_d[has_s] / sum_w_s[has_s])
        _, _, _, _, _, b_col2 = old.tomography(H, n[j], cz[j], v[j], mu[j] + d_col2, emu[j])
        _, _, _, _, _, b_col1 = old.tomography(H, n[j], cz[j], v[j], mu[j] + d_col1, emu[j])

        # Check zero_point_fit_relative_to_other conditioning
        cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
        vc = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        _, ok = sw.los(cube, s_all)
        t = s_all.take(ok)
        A_sub, cov_sub, obs_sub, _, _ = ci.windows(H, t)
        F_sub = ci.method_fractions(t.ids)
        T_sub = A_sub @ (-ci.MAG * F_sub)
        b_2mpp = A_sub @ (sw.conv(t) * sw.los(cube, t)[0])
        U_other = np.column_stack((b_2mpp, T_sub[:, :5]))[sw.KEEP]
        U_sdss = np.column_stack((b_2mpp, T_sub[:, 1:]))[sw.KEEP]

    return {
        "method_fractions_vs_magnitude_weights": {
            "n_selected": int(len(j)),
            "n_mixed_cal_and_av_groups": int(mixed_cal.sum()),
            "n_zero_sum_in_kallcf4": int(missing_in_kallcf4.sum()),
            "max_abs_diff_fp": float(np.max(np.abs(fp_share_t3 - fp_share_t2))),
            "max_abs_diff_tf": float(np.max(np.abs(tf_share_t3 - tf_share_t2))),
            "max_abs_diff_sn": float(np.max(np.abs(sn_share_t3 - sn_share_t2))),
            "max_abs_diff_other": float(np.max(np.abs(other_share_t3 - other_share_t2))),
            "n_diff_gt_0p01_other": int(np.sum(np.abs(other_share_t3 - other_share_t2) > 0.01)),
            "cond_U_ref_other": float(np.linalg.cond(U_other)),
            "cond_U_ref_SDSS_FP": float(np.linalg.cond(U_sdss)),
        },
        "r100_col2_bug_in_R158_KBAND": {
            "recorded_col2_TFR_max_abs_diff_4x9": float(np.max(np.abs(b_col2 - b_pub))),
            "correct_col1_FP_max_abs_diff_4x9": float(np.max(np.abs(b_col1 - b_pub))),
            "recorded_col2_stf_norms": np.linalg.norm(b_col2[:, 4:], axis=1).tolist(),
            "correct_col1_stf_norms": np.linalg.norm(b_col1[:, 4:], axis=1).tolist(),
        },
    }


def audit_4_subsample_coras_and_conditioning() -> dict:
    """Test R158's use of all-sky CORAS vc on single-indicator and sky-cut subsamples."""
    cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
    vc_all = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        _, ok_all = sw.los(cube, s_all)
        coras_ids, mapped, in_coras, mean_v, res_mat = _load_coras_residuals(s_all.ids)
        b_gal = np.degrees(np.arcsin(s_all.galactic()[:, 2]))

        subsamples = {
            "all": s_all.take(ok_all),
            "SDSS_FP": sw.single_method(s_all, "SDSS_FP"),
            "6dF_FP": sw.single_method(s_all, "6dF_FP"),
            "TF": sw.single_method(s_all, "TF"),
            "SN": sw.single_method(s_all, "SN"),
            "non_SDSS": sw.single_method(s_all, "non_SDSS"),
            "|b|>10": s_all.take(np.abs(b_gal) >= 10),
            "|b|>20": s_all.take(np.abs(b_gal) >= 20),
            "|b|>30": s_all.take(np.abs(b_gal) >= 30),
        }
        id_to_pos = {int(g): k for k, g in enumerate(coras_ids)}
        out = {}
        for nm, sub in subsamples.items():
            u_sub, ok_p = sw.los(cube, sub)
            t = sub.take(ok_p)
            pos = np.array([id_to_pos.get(int(g), -1) for g in t.ids], dtype=np.int64)
            both = pos >= 0
            tb = t.take(both)
            pos_b = pos[both]
            A_b, cov_b, obs_b, _, _ = ci.windows(H, tb)
            u_b, _ = sw.los(cube, tb)
            pred_b = A_b @ (sw.conv(tb) * u_b)
            # Subsample-projected CORAS covariance
            draws_b = (res_mat[:, pos_b] * sw.conv(tb)[None, :]) @ A_b.T
            vc_sub = np.cov(draws_b, rowvar=False, ddof=1)
            # Compare R158 (all-sky vc_all on ok_p) vs matched vc_sub on both
            A_p, cov_p, obs_p, _, _ = ci.windows(H, t)
            pred_p = A_p @ (sw.conv(t) * u_sub[ok_p])
            s_r158 = sw.summary(obs_p - pred_p, cov_p, cov_p + vc_all)
            s_match = sw.summary(obs_b - pred_b, cov_b, cov_b + vc_sub)
            g_r158 = sw.gls(obs_p[sw.KEEP], pred_p[sw.KEEP][:, None], (cov_p + vc_all)[np.ix_(sw.KEEP, sw.KEEP)])
            g_match = sw.gls(obs_b[sw.KEEP], pred_b[sw.KEEP][:, None], (cov_b + vc_sub)[np.ix_(sw.KEEP, sw.KEEP)])
            # Condition numbers of window X^T W X
            X = H.velocity_design(np.ones(len(tb.ids)), tb.n)
            sig = old.log_sigma(tb.v, tb.emu)
            conds = [float(np.linalg.cond(X.T @ (X * H.window(tb.cz / ci.C, sig, c)[:, None]))) for c in H.CENTERS]
            out[nm] = {
                "n_r158": int(ok_p.sum()),
                "n_coras_matched": int(both.sum()),
                "trace_vc_all": float(np.trace(vc_all)),
                "trace_vc_sub": float(np.trace(vc_sub)),
                "stf20_r158_vc_all": s_r158["stf_20"]["chi2_measurement_plus_coras"],
                "stf20_matched_vc_sub": s_match["stf_20"]["chi2_measurement_plus_coras"],
                "dipole12_r158_vc_all": s_r158["dipole_12"]["chi2_measurement_plus_coras"],
                "dipole12_matched_vc_sub": s_match["dipole_12"]["chi2_measurement_plus_coras"],
                "s_r158": [float(g_r158[0][0]), float(g_r158[1][0])],
                "s_matched": [float(g_match[0][0]), float(g_match[1][0])],
                "window_conds": conds,
            }
    return out


def audit_5_cf4_fits_axis_order() -> dict:
    """Test Courtois CF4 FITS cube axis order: (SGX,SGY,SGZ) vs FITS C-order (SGZ,SGY,SGX)."""
    vel = fits.getdata(ci.RAW / "CF4_new_128-z008_velocity.fits").astype(float) * cif.CF4_UNIT_KMS
    delta = fits.getdata(ci.RAW / "CF4_new_128-z008_delta.fits").astype(float)
    step = cif.STEP
    # Compute divergence div(v) under raw indexing vs reversed spatial indexing (SGZ,SGY,SGX)
    # dv_x/dx + dv_y/dy + dv_z/dz
    div_raw = (np.gradient(vel[0], step, axis=0) + np.gradient(vel[1], step, axis=1) + np.gradient(vel[2], step, axis=2))
    vel_zyx = np.transpose(vel, (0, 3, 2, 1))
    div_zyx = (np.gradient(vel_zyx[0], step, axis=0) + np.gradient(vel_zyx[1], step, axis=1) + np.gradient(vel_zyx[2], step, axis=2))
    # Compare against delta (also check delta transposed just in case)
    m = np.zeros_like(delta, dtype=bool)
    m[10:-10, 10:-10, 10:-10] = True
    corr_raw_delta = float(np.corrcoef(div_raw[m], delta[m])[0, 1])
    corr_zyx_delta = float(np.corrcoef(div_zyx[m], delta[m])[0, 1])
    corr_zyx_deltaz = float(np.corrcoef(div_zyx[m], np.transpose(delta, (2, 1, 0))[m])[0, 1])

    # Compare against 2MRS_redshift and CF4++ on the 21,185 EDD groups
    pvh = pf.load_text(sw.PV / "2MPP_redshift.txt")
    cf4pp = np.load(ci.RAW / "new_CF4pp_mean_std_grids.npz")["v_mean"]
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        u2mpp, ok = sw.los(pvh, s)
        t = s.take(ok)
        u2mpp = u2mpp[ok]
        sg = t.supergalactic()
        pos = sg * (t.cz / 100.0)[:, None]
        v_pp, in_pp = cif.interpolate(cf4pp, pos)
        u_pp = np.einsum("ij,ij->i", v_pp, sg)

        v_raw, in_r = cif.interpolate(vel, pos)
        u_raw = np.einsum("ij,ij->i", v_raw, sg)

        v_zyx, in_z = cif.interpolate(vel_zyx, pos)
        u_zyx = np.einsum("ij,ij->i", v_zyx, sg)

        # Also test component reversal (vz,vy,vx) just in case
        v_revcomp, _ = cif.interpolate(vel_zyx[::-1], pos)
        u_revcomp = np.einsum("ij,ij->i", v_revcomp, sg)

        A, cov, obs, _, _ = ci.windows(H, t)
        b_raw = A @ (sw.conv(t) * u_raw)
        b_zyx = A @ (sw.conv(t) * u_zyx)
        return {
            "div_v_vs_delta_corr": {"raw_idx_vs_delta": corr_raw_delta, "zyx_idx_vs_delta": corr_zyx_delta, "zyx_idx_vs_delta_T": corr_zyx_deltaz},
            "los_corr_with_2MPP": {"raw_idx": float(np.corrcoef(u_raw, u2mpp)[0, 1]), "zyx_idx": float(np.corrcoef(u_zyx, u2mpp)[0, 1]), "rev_comp_zyx": float(np.corrcoef(u_revcomp, u2mpp)[0, 1])},
            "los_corr_with_cf4pp": {"raw_idx": float(np.corrcoef(u_raw, u_pp)[0, 1]), "zyx_idx": float(np.corrcoef(u_zyx, u_pp)[0, 1]), "rev_comp_zyx": float(np.corrcoef(u_revcomp, u_pp)[0, 1])},
            "stf20_meas_chi2": {"raw_idx": sw.quad(obs - b_raw, cov, sw.STF), "zyx_idx": sw.quad(obs - b_zyx, cov, sw.STF)},
            "dipole12_meas_chi2": {"raw_idx": sw.quad(obs - b_raw, cov, sw.DIP), "zyx_idx": sw.quad(obs - b_zyx, cov, sw.DIP)},
        }


def audit_6_pantheon_and_mocks() -> dict:
    """Check Pantheon+ bins/vpec/duplicates, SDSS mock shift & mahalanobis sign symmetry."""
    # Pantheon+ check
    p = pd.read_csv(Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110/Pantheon+SH0ES.dat"), sep=r"\s+")
    sel = (p.zCMB > 0.01) & (p.zCMB < 0.1) & (p.IS_CALIBRATOR == 0)
    ps = p[sel]
    # Check SDSS_PV_public.dat logdist_corr definition (zcmb vs zcmb_group) and 1 mock
    hdr = open(ci.RAW / "SDSS_PV_public.dat").readline().lstrip("#").split()
    P = pd.read_csv(ci.RAW / "SDSS_PV_public.dat", sep=r"\s+", comment="#", names=hdr)
    # From flat LambdaCDM (Om=0.3121 used in SDSS PV Howlett+ 2022)
    dl_zcmb = (1 + P.zcmb.to_numpy()) * sm.comoving(P.zcmb.to_numpy())
    dl_zcen = (1 + P.zcmb_group.to_numpy()) * sm.comoving(P.zcmb_group.to_numpy())
    # Compare log10(dz/dH) shift between zcmb and zcmb_group vs logdist vs logdist_corr
    # Also inspect 1 mock from mocks.tar.gz
    with tarfile.open(ci.RAW / "mocks.tar.gz", "r|gz") as tar:
        for m in tar:
            if m.isfile():
                mock_name = m.name
                tm = pd.read_csv(tar.extractfile(m))
                break
    dl_m_true = (1 + tm.z_true.to_numpy()) * sm.comoving(tm.z_true.to_numpy())
    dl_m_obs = (1 + tm.z_obs.to_numpy()) * sm.comoving(tm.z_obs.to_numpy())
    dc_m_true = sm.comoving(tm.z_true.to_numpy())
    dc_m_obs = sm.comoving(tm.z_obs.to_numpy())
    ld_true = tm.logdist_true.to_numpy()

    # Check mahalanobis(+x) vs mahalanobis(-x) symmetry
    M_npz = np.load("/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz")
    obs_m = M_npz["obs"]
    _, _, x_pos, _, _, _ = sm.data_coefficients(sign=1.0)
    _, _, x_neg, _, _, _ = sm.data_coefficients(sign=-1.0)
    d2_pos = sm.mahalanobis(x_pos, obs_m, sm.STF)["d2"]
    d2_neg = sm.mahalanobis(x_neg, obs_m, sm.STF)["d2"]
    # Zero-mean symmetry check
    Y = obs_m[:, sm.STF]
    mean_Y = Y.mean(0)
    P_inv = np.linalg.inv(np.cov(Y.T))
    diff_d2 = float(4.0 * (x_pos[sm.STF] @ P_inv @ mean_Y))

    return {
        "pantheon_selected": {
            "n_rows": int(len(ps)),
            "n_unique_cid": int(ps.CID.nunique()),
            "n_duplicate_cid_rows": int(len(ps) - ps.CID.nunique()),
            "zCMB_min_max": [float(ps.zCMB.min()), float(ps.zCMB.max())],
            "note_bins": "external_checks.py:163 digitize(z,[0.02,0.03,0.045]) creates 4 bins across 0.01..0.066",
            "vpec_nonzero_rows": int((ps.VPEC != 0).sum()),
            "vpec_max_abs": float(ps.VPEC.abs().max()),
        },
        "sdss_mock_logdist_true_definition": {
            "mock_sample_name": mock_name,
            "max_abs_err_comoving": float(np.max(np.abs(ld_true - np.log10(dc_m_obs / dc_m_true)))),
            "max_abs_err_lumdist": float(np.max(np.abs(ld_true - np.log10(dl_m_obs / dl_m_true)))),
            "note": "Howlett+2022 logdist_true is log10(comoving(z_obs)/comoving(z_true)) exact to machine/interp precision",
        },
        "mahalanobis_sign_symmetry_proof": {
            "d2_released_sign": d2_pos,
            "d2_reversed_sign": d2_neg,
            "exact_difference_4xPinv_mu": diff_d2,
            "norm_mock_mean_stf20": float(np.linalg.norm(mean_Y)),
            "explanation": "d2(-x) - d2(+x) = 4 x^T S^-1 mu_mock ≈ 0 because unconstrained LCDM mocks have mu_mock ≈ 0; NOT caused by dipole-STF mixing.",
        },
    }


def main():
    res = {
        "schema": "htt.r159.audit_defects/1",
        "audit_1_jacobians_and_coords": audit_1_jacobians_and_coords(),
        "audit_2_edd_tables_anchors_vhel": audit_2_edd_tables_anchors_vhel(),
        "audit_3_method_weights_and_r100": audit_3_method_weights_and_r100(),
        "audit_4_subsample_coras_and_conditioning": audit_4_subsample_coras_and_conditioning(),
        "audit_5_cf4_fits_axis_order": audit_5_cf4_fits_axis_order(),
        "audit_6_pantheon_and_mocks": audit_6_pantheon_and_mocks(),
    }
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("Wrote", OUT)
    print("Audit 1 jacs:", {k: (round(v["stf_20"], 2), round(v["s"], 3)) for k, v in res["audit_1_jacobians_and_coords"]["jacobian_variants"].items()})
    print("Audit 2 Vhel bug max_abs:", res["audit_2_edd_tables_anchors_vhel"]["frame_cf4_joint_Vhel_corruption"]["bug_V3k_minus_registry_max_abs_kms"])
    print("Audit 3 R100 col2 vs col1:", res["audit_3_method_weights_and_r100"]["r100_col2_bug_in_R158_KBAND"])
    print("Audit 5 CF4 FITS div_v vs delta:", res["audit_5_cf4_fits_axis_order"]["div_v_vs_delta_corr"])
    print("Audit 6 mock def:", res["audit_6_pantheon_and_mocks"]["sdss_mock_logdist_true_definition"])


if __name__ == "__main__":
    main()
