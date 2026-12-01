"""Stage 4A: P2 — Origin of the TF-only dipole (chi2 = 38.0, dof 12) after 2M++ removal."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import cf4_release as cr
from scripts.r105 import coras_reduce
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P2_TF_DIPOLE.json"
CORAS_DIR = Path("/mnt/extdrive/htt_downloads/htt_r158")
CORAS_JSON = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"
H05_AXES = ROOT / "docs/research_program/observational_publication_20261015/R105_RESEARCH_20261124/CF4_H05_AXES.json"


def _load_coras():
    runs = [CORAS_DIR / f"coras_{a}_{b}" for a, b in ((1, 64), (65, 128), (129, 192), (193, 256))]
    sites = np.loadtxt(runs[0] / "sites.tsv", dtype=[("id", "i8"), ("r", "f8"), ("th", "f8"), ("ph", "f8")])
    coras_ids = sites["id"]
    res_mat = np.asarray([
        coras_reduce.read_radial(d / f"residual_{s}.tsv", coras_ids)
        for d in runs for s in range(json.loads((d / "run.json").read_text())["first"], json.loads((d / "run.json").read_text())["last"] + 1)
    ], dtype=float)
    return {int(g): i for i, g in enumerate(coras_ids)}, res_mat


def _eval_sample(H, sub, cubes, vc_all, coras_map, coras_res):
    u2mpp, ok = sw.los(cubes["2MPP_redshift"], sub)
    t = sub.take(ok)
    if len(t.ids) < 80:
        return {"n": int(len(t.ids)), "skipped": True}
    pos = np.array([coras_map.get(int(g), -1) for g in t.ids], dtype=np.int64)
    in_c = pos >= 0
    if not np.all(in_c):
        t = t.take(in_c)
        pos = pos[in_c]
    try:
        A, cov, obs, _, _ = ci.windows(H, t)
    except ValueError as exc:
        return {"n": int(len(t.ids)), "skipped": True, "reason": str(exc)}
    draws = (coras_res[:, pos] * sw.conv(t)[None, :]) @ A.T
    vc_sub = np.cov(draws, rowvar=False, ddof=1)
    res = {"n": int(len(t.ids))}
    for mname in ("2MPP_redshift", "2MRS_redshift"):
        u, _ = sw.los(cubes[mname], t)
        b = A @ (sw.conv(t) * u)
        r = obs - b
        s_all = sw.summary(r, cov, cov + vc_all)
        s_sub = sw.summary(r, cov, cov + vc_sub)
        sc_all = sw.gls(obs[sw.KEEP], b[sw.KEEP][:, None], (cov + vc_all)[np.ix_(sw.KEEP, sw.KEEP)])
        sc_sub = sw.gls(obs[sw.KEEP], b[sw.KEEP][:, None], (cov + vc_sub)[np.ix_(sw.KEEP, sw.KEEP)])
        # Fit dipole residual (12 modes) to: (1) bulk flow V_res (~ conv * n), (2) constant ZP dipole (-MAG * n), (3) both
        V_cols = np.column_stack([A @ (sw.conv(t) * t.n[:, k]) for k in range(3)])[sw.DIP]
        Z_cols = np.column_stack([A @ (-ci.MAG * t.n[:, k]) for k in range(3)])[sw.DIP]
        c_dip_sub = (cov + vc_sub)[np.ix_(sw.DIP, sw.DIP)]
        c_dip_all = (cov + vc_all)[np.ix_(sw.DIP, sw.DIP)]
        r_dip = r[sw.DIP]
        b_vel, se_vel, q_vel, _ = sw.gls(r_dip, V_cols, c_dip_sub)
        b_zp, se_zp, q_zp, _ = sw.gls(r_dip, Z_cols, c_dip_sub)
        b_both, se_both, q_both, _ = sw.gls(r_dip, np.hstack((V_cols, Z_cols)), c_dip_sub)
        from scripts.r108 import frame_cf4_joint as fj
        Mg = fj.icrs_to_gal_matrix()
        v_gal = Mg @ b_vel
        z_gal = Mg @ b_zp
        res[mname] = {
            "vc_all": {"stf_20": s_all["stf_20"]["chi2_measurement_plus_coras"],
                       "dipole_12": s_all["dipole_12"]["chi2_measurement_plus_coras"],
                       "dipole_per_window": s_all["dipole_per_window_chi2"],
                       "s": [float(sc_all[0][0]), float(sc_all[1][0])]},
            "vc_sub": {"stf_20": s_sub["stf_20"]["chi2_measurement_plus_coras"],
                       "dipole_12": s_sub["dipole_12"]["chi2_measurement_plus_coras"],
                       "dipole_per_window": s_sub["dipole_per_window_chi2"],
                       "s": [float(sc_sub[0][0]), float(sc_sub[1][0])]},
            "dipole_residual_models_vc_sub": {
                "null_chi2_12": float(r_dip @ np.linalg.solve(c_dip_sub, r_dip)),
                "bulk_flow_fit": {"chi2_9": q_vel, "amp_kms": float(np.linalg.norm(v_gal)),
                                  "gal_l_b": [fj.lb(v_gal)["l_deg"], fj.lb(v_gal)["b_deg"]],
                                  "gal_kms": v_gal.tolist()},
                "zp_dipole_fit": {"chi2_9": q_zp, "amp_mag": float(np.linalg.norm(z_gal)),
                                  "gal_l_b": [fj.lb(z_gal)["l_deg"], fj.lb(z_gal)["b_deg"]],
                                  "gal_mag": z_gal.tolist(), "icrs_mag": b_zp.tolist()},
                "both_chi2_6": q_both,
            },
        }
    return res


def _group_btf_band(s_all, btf, col_dm, col_err, mask):
    """Build group Sample using specific BTF band (DM_W1 or DM_riz) shifted to EDD DM_zp scale."""
    sub = btf[mask & btf[col_dm].notna() & (btf[col_err] > 0)].copy()
    sub["w"] = sub[col_err].to_numpy(float) ** -2.0
    sub["wx"] = sub[col_dm].to_numpy(float) * sub["w"]
    g = sub.groupby("1PGC").agg(wx=("wx", "sum"), w=("w", "sum"))
    g = g[g.w > 0]
    keep = np.isin(s_all.ids, g.index)
    q = s_all.take(keep)
    r = g.loc[q.ids]
    # Note: DM_W1 / DM_riz in kcf4btfdistances are on arbitrary zero point; check offset vs EDD DM_TFR
    mu_raw = (r.wx / r.w).to_numpy()
    emu_raw = (r.w ** -0.5).to_numpy()
    return replace(q, mu=mu_raw, emu=emu_raw)


def main():
    cubes = {
        "2MPP_redshift": pf.load_text(sw.PV / "2MPP_redshift.txt"),
        "2MRS_redshift": pf.load_text(sw.PV / "2MRS_redshift.txt"),
    }
    vc_all = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    coras_map, coras_res = _load_coras()
    btf = ci.edd("kcf4btfdistances")
    gal = ci.edd("kallcf4")

    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        s_tf = sw.single_method(s_all, "TF")

        # 1) BTF internal W1 vs riz overlap diagnostic
        both_m = (
            btf.DM_W1.notna() & btf.DM_riz.notna()
            & (btf.DM_W1_err > 0) & (btf.DM_riz_err > 0)
            & btf.RA.notna() & btf.DE.notna()
        )
        b_both = btf[both_m].copy()
        diff_w1_riz = (b_both.DM_W1 - b_both.DM_riz).to_numpy(float)
        ra_b = np.deg2rad(b_both.RA.to_numpy(float))
        de_b = np.deg2rad(b_both.DE.to_numpy(float))
        n_b = np.column_stack((np.cos(ra_b) * np.cos(de_b), np.sin(ra_b) * np.cos(de_b), np.sin(de_b)))
        w_b = 1.0 / (b_both.DM_W1_err.to_numpy(float) ** 2 + b_both.DM_riz_err.to_numpy(float) ** 2)
        Xb = np.column_stack((np.ones(len(b_both)), n_b))
        Fb = Xb.T @ (Xb * w_b[:, None])
        bb = np.linalg.solve(Fb, Xb.T @ (w_b * diff_w1_riz))
        seb = np.sqrt(np.diag(np.linalg.inv(Fb)))
        from scripts.r108 import frame_cf4_joint as fj
        Mg = fj.icrs_to_gal_matrix()
        dip_w1_riz = Mg @ bb[1:4]

        # Align zero-points of W1 and riz bands to EDD DM_TFR before window tomography
        # (monopole absorbs constant, but aligns diagnostic)
        g_tfr = cr.table("kcf4allgroup").set_index("pgc")
        s_w1 = _group_btf_band(s_all, btf, "DM_W1", "DM_W1_err", np.ones(len(btf), dtype=bool))
        s_riz = _group_btf_band(s_all, btf, "DM_riz", "DM_riz_err", np.ones(len(btf), dtype=bool))
        # Shift each band's mu by global offset to EDD DM_TFR
        off_w1 = float(np.nanmedian(g_tfr.loc[s_w1.ids].DM_TFR - s_w1.mu))
        off_riz = float(np.nanmedian(g_tfr.loc[s_riz.ids].DM_TFR - s_riz.mu))
        s_w1 = replace(s_w1, mu=s_w1.mu + off_w1)
        s_riz = replace(s_riz, mu=s_riz.mu + off_riz)

        # Exclusive band samples (groups with ONLY W1 vs ONLY riz)
        has_w1_g = set(btf.loc[btf.DM_W1.notna(), "1PGC"].astype(int))
        has_riz_g = set(btf.loc[btf.DM_riz.notna(), "1PGC"].astype(int))
        s_w1_only = s_w1.take(np.array([int(g) not in has_riz_g for g in s_w1.ids]))
        s_riz_only = s_riz.take(np.array([int(g) not in has_w1_g for g in s_riz.ids]))

        # Quality, sky, and declination cuts on TF
        b_gal_tf = np.degrees(np.arcsin(s_tf.galactic()[:, 2]))
        dec_tf = np.degrees(np.arcsin(s_tf.n[:, 2]))
        # Aggregate inclination & HI error per group from btf
        btf_q = btf.groupby("1PGC").agg(inc_min=("inc", "min"), elg_max=("elgWi", "max"), f21_min=("F21", "min"))
        q_tf = btf_q.reindex(s_tf.ids)
        in_alfalfa = (dec_tf >= 0.0) & (dec_tf <= 38.0)

        cohorts = {
            "TF_all": s_tf,
            "TF_W1_band": s_w1,
            "TF_riz_band": s_riz,
            "TF_W1_only": s_w1_only,
            "TF_riz_only": s_riz_only,
            "TF_Dec_gt_0": s_tf.take(dec_tf > 0),
            "TF_Dec_lt_0": s_tf.take(dec_tf <= 0),
            "TF_ALFALFA_0_38": s_tf.take(in_alfalfa),
            "TF_non_ALFALFA": s_tf.take(~in_alfalfa),
            "TF_absb_gt_10": s_tf.take(np.abs(b_gal_tf) >= 10.0),
            "TF_absb_gt_20": s_tf.take(np.abs(b_gal_tf) >= 20.0),
            "TF_absb_gt_30": s_tf.take(np.abs(b_gal_tf) >= 30.0),
            "TF_inc_gt_45": s_tf.take((q_tf.inc_min >= 45.0).fillna(False).to_numpy()),
            "TF_elgWi_le_0p025": s_tf.take((q_tf.elg_max <= 0.025).fillna(False).to_numpy()),
        }
        cohort_results = {nm: _eval_sample(H, sub, cubes, vc_all, coras_map, coras_res) for nm, sub in cohorts.items()}

        # 2) Non-TF comparison on matched sky cuts (Dec > 0, Dec <= 0, 0<Dec<38) and same-group overlaps
        s_nontf = sw.single_method(s_all, "non_SDSS")
        # Strictly non-TF: exclude TF from s_all (use FP + SN)
        # Build non-TF groups (FP or SNIa only)
        fp_sn_ids = g_tfr.index[(g_tfr.DM_FP > 0) | (g_tfr.DM_SNIa > 0)]
        # Reconstruct pure non-TF inverse-variance modulus from kcf4allgroup
        non_tf_rows = g_tfr.loc[np.intersect1d(s_all.ids, fp_sn_ids)]
        # Use FP + SNIa inverse variance
        w_fp = np.where(non_tf_rows.eDM_FP > 0, non_tf_rows.eDM_FP.to_numpy(float) ** -2, 0.0)
        w_sn = np.where(non_tf_rows.eDM_SNIa > 0, non_tf_rows.eDM_SNIa.to_numpy(float) ** -2, 0.0)
        dm_fp = np.nan_to_num(non_tf_rows.DM_FP.to_numpy(float), nan=0.0)
        dm_sn = np.nan_to_num(non_tf_rows.DM_SNIa.to_numpy(float), nan=0.0)
        wtot = w_fp + w_sn
        m_valid = wtot > 0
        non_tf_ids = non_tf_rows.index.to_numpy()[m_valid]
        k_ntf = np.isin(s_all.ids, non_tf_ids)
        s_fp_sn = s_all.take(k_ntf)
        # Order matching
        idx_map = {int(g): i for i, g in enumerate(non_tf_ids)}
        ord_i = np.array([idx_map[int(g)] for g in s_fp_sn.ids])
        mu_fpsn = ((w_fp[m_valid][ord_i] * dm_fp[m_valid][ord_i] + w_sn[m_valid][ord_i] * dm_sn[m_valid][ord_i]) / wtot[m_valid][ord_i])
        # Shift by global DMzp - DMav = -0.147 so zero point matches
        mu_fpsn += float(np.median(non_tf_rows.DM_zp.to_numpy()[m_valid] - non_tf_rows.DM_av.to_numpy()[m_valid]))
        emu_fpsn = wtot[m_valid][ord_i] ** -0.5
        s_fp_sn = replace(s_fp_sn, mu=mu_fpsn, emu=emu_fpsn)
        dec_ntf = np.degrees(np.arcsin(s_fp_sn.n[:, 2]))
        nontf_comp = {
            "FP_SN_all": _eval_sample(H, s_fp_sn, cubes, vc_all, coras_map, coras_res),
            "FP_SN_Dec_gt_0": _eval_sample(H, s_fp_sn.take(dec_ntf > 0), cubes, vc_all, coras_map, coras_res),
            "FP_SN_Dec_lt_0": _eval_sample(H, s_fp_sn.take(dec_ntf <= 0), cubes, vc_all, coras_map, coras_res),
            "FP_SN_ALFALFA_0_38": _eval_sample(H, s_fp_sn.take((dec_ntf >= 0) & (dec_ntf <= 38)), cubes, vc_all, coras_map, coras_res),
        }

        # 3) Same-group overlap test: DM_TFR - DM_FP and DM_TFR - DM_SNIa dipole in kcf4allgroup
        same_grp = {}
        for other_col, other_err, lab in (("DM_FP", "eDM_FP", "TF_minus_FP"), ("DM_SNIa", "eDM_SNIa", "TF_minus_SNIa")):
            ov = g_tfr.loc[s_all.ids]
            m = (ov.DM_TFR > 0) & (ov[other_col] > 0) & (ov.eDM_TFR > 0) & (ov[other_err] > 0)
            ov = ov[m]
            d_mag = (ov.DM_TFR - ov[other_col]).to_numpy(float)
            w_ov = 1.0 / (ov.eDM_TFR.to_numpy(float) ** 2 + ov[other_err].to_numpy(float) ** 2)
            ra_o, de_o = np.deg2rad(ov.RA.to_numpy(float)), np.deg2rad(ov.DE.to_numpy(float))
            no = np.column_stack((np.cos(ra_o) * np.cos(de_o), np.sin(ra_o) * np.cos(de_o), np.sin(de_o)))
            Xo = np.column_stack((np.ones(len(ov)), no))
            Fo = Xo.T @ (Xo * w_ov[:, None])
            bo = np.linalg.solve(Fo, Xo.T @ (w_ov * d_mag))
            co = np.linalg.inv(Fo)
            dip_g = Mg @ bo[1:4]
            chi2_dip = float(bo[1:4] @ np.linalg.solve(co[1:4, 1:4], bo[1:4]))
            same_grp[lab] = {
                "n_groups": int(len(ov)),
                "monopole_mag": float(bo[0]),
                "dipole_gal_mag": dip_g.tolist(),
                "dipole_amp_mag": float(np.linalg.norm(dip_g)),
                "dipole_gal_l_b": [fj.lb(dip_g)["l_deg"], fj.lb(dip_g)["b_deg"]],
                "chi2_dipole_vs_zero_dof3": chi2_dip,
            }

        # 4) Project TF ZP dipole onto H05 literature W1 axes
        axes = json.loads(H05_AXES.read_text())["axes"]
        zp_icrs = np.array(cohort_results["TF_all"]["2MPP_redshift"]["dipole_residual_models_vc_sub"]["zp_dipole_fit"]["icrs_mag"])
        h05_proj = {ax: float(np.asarray(a["unit_icrs"]) @ zp_icrs) for ax, a in axes.items()}

    out = {
        "schema": "htt.r159.p2_tf_dipole/1",
        "btf_W1_minus_riz_overlap": {
            "n_gal": int(len(b_both)),
            "monopole_mag": float(bb[0]),
            "dipole_gal_mag": dip_w1_riz.tolist(),
            "dipole_amp_mag": float(np.linalg.norm(dip_w1_riz)),
            "dipole_gal_l_b": [fj.lb(dip_w1_riz)["l_deg"], fj.lb(dip_w1_riz)["b_deg"]],
            "dipole_se_icrs": seb[1:4].tolist(),
        },
        "tf_cohorts": cohort_results,
        "non_tf_sky_comparison": nontf_comp,
        "same_group_overlaps": same_grp,
        "h05_axis_projections_mag": h05_proj,
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("Wrote", OUT)
    print("W1-riz dipole:", out["btf_W1_minus_riz_overlap"])
    for k in ("TF_all", "TF_W1_band", "TF_riz_band", "TF_W1_only", "TF_riz_only", "TF_Dec_gt_0", "TF_Dec_lt_0", "TF_absb_gt_20"):
        ck = cohort_results[k]
        if ck.get("skipped"):
            print(f"  {k} (n={ck['n']}): SKIPPED ({ck.get('reason')})")
            continue
        v = ck["2MPP_redshift"]
        print(f"  {k} (n={ck['n']}): dip_vc_all={v['vc_all']['dipole_12']:.2f}, dip_vc_sub={v['vc_sub']['dipole_12']:.2f}, s={v['vc_sub']['s'][0]:.3f}")
    print("TF dipole models (2MPP, vc_sub):", cohort_results["TF_all"]["2MPP_redshift"]["dipole_residual_models_vc_sub"])
    print("Same group:", same_grp)


if __name__ == "__main__":
    main()
