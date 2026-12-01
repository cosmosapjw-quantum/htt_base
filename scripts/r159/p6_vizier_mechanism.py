"""Stage 4D: P6 — Exact mathematical mechanism and rule of the VizieR J/ApJ/944/94 redshift & SDSS sign errors."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid

from scripts import cf4_release as cr
from scripts.r157 import cf4_input as ci
from scripts.r97 import cf4_genealogy_and_partial_id as r97
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P6_VIZIER_MECHANISM.json"


def _dc_velocity(z_arr, Om):
    """Comoving distance expressed as velocity: c * int_0^z dz' / E(z')."""
    zgrid = np.linspace(0.0, float(max(0.15, np.max(z_arr) + 0.01)), 4000)
    E = np.sqrt(Om * (1.0 + zgrid) ** 3 + (1.0 - Om))
    dc = np.concatenate(([0.0], cumulative_trapezoid(1.0 / E, zgrid))) * ci.C
    return np.interp(z_arr, zgrid, dc)


def main():
    # 1) Load VizieR table4, table3, table2 and EDD kcf4allvel, kcf4allgroup, kallcf4, ksdssfpdistvpub, kcf4fpgroup, SDSS_PV_public
    ids_v, mu_v, emu_v, cz_v, fv_v, *_ = old.catalog()
    vel_e = cr.table("kcf4allvel").set_index("pgc")
    grp_e = cr.table("kcf4allgroup").set_index("pgc")
    gal_e = cr.table("kallcf4")
    sd_e = ci.edd("ksdssfpdistvpub")
    fpg_e = ci.edd("kcf4fpgroup")
    tfg_e = ci.edd("kcf4tfgroup")

    common_g = np.intersect1d(ids_v, vel_e.index.to_numpy())
    v_map = {int(g): i for i, g in enumerate(ids_v)}
    vi = np.array([v_map[int(g)] for g in common_g])
    V_viz = cz_v[vi]
    V_edd = vel_e.loc[common_g].Vcmb.to_numpy(float)
    diff = V_viz - V_edd
    affected = np.abs(diff) > 5.0
    z_edd = V_edd / ci.C

    # Test cosmological comoving-distance-as-velocity formulas across Omega_m
    om_scan = {}
    for Om in (0.27, 0.30, 0.305, 0.308, 0.3121, 0.315):
        v_pred = _dc_velocity(z_edd[affected], Om)
        res_dc = V_viz[affected] - np.round(v_pred)
        om_scan[str(Om)] = {
            "rms_kms": float(np.sqrt(np.mean(res_dc ** 2))),
            "mean_kms": float(np.mean(res_dc)),
            "median_abs_kms": float(np.median(np.abs(res_dc))),
            "frac_within_1kms": float(np.mean(np.abs(res_dc) <= 1.0)),
            "frac_within_2kms": float(np.mean(np.abs(res_dc) <= 2.0)),
            "frac_within_5kms": float(np.mean(np.abs(res_dc) <= 5.0)),
        }
    # Best-fit Omega_m on affected groups
    oms = np.linspace(0.25, 0.35, 101)
    rms_grid = [float(np.sqrt(np.mean((V_viz[affected] - _dc_velocity(z_edd[affected], om)) ** 2))) for om in oms]
    best_om = float(oms[int(np.argmin(rms_grid))])

    # Also test alternative formulas (H6b): relativistic Doppler, V/f(z), c z / (1+z)
    alt_models = {
        "relativistic_opt_c_z_over_1pz_or_doppler": float(np.sqrt(np.mean((V_viz[affected] - ci.C * ((1 + z_edd[affected]) ** 2 - 1) / ((1 + z_edd[affected]) ** 2 + 1)) ** 2))),
        "V_over_f_curv": float(np.sqrt(np.mean((V_viz[affected] - V_edd[affected] / ci.curvature(z_edd[affected])) ** 2))),
        "c_z_over_1pz": float(np.sqrt(np.mean((V_viz[affected] - V_edd[affected] / (1 + z_edd[affected])) ** 2))),
    }

    # Test against Tempel+2017 SDSS group redshift gczcmb directly!
    sd_g = sd_e.groupby("1PGC").agg(gcz=("gczcmb", "mean"), idt17=("IDt17", "max"), ng=("Ngt17", "max"))
    # Also member mean from kallcf4, and kcf4fpgroup / kcf4tfgroup Nest, gVcmb, Vcmb
    mem = gal_e.groupby("1PGC").agg(
        t17_max=("T17", "max"),
        n_mem=("pgc", "size"),
        v_mem_mean=("Vcmb", "mean"),
        has_fp=("DMfp", lambda s: s.notna().any()),
        has_tf=("DMtf", lambda s: s.notna().any()),
        has_sn=("DMsnIa", lambda s: s.notna().any()),
        has_sbf=("DMsbf", lambda s: s.notna().any()),
    )
    fpg_m = fpg_e.groupby("pgc").agg(nest_fp=("Nest", "max"), gvcmb_fp=("gVcmb", "first"))
    tfg_m = tfg_e.groupby("pgc").agg(nest_tf=("Nest", "max"), gvcmb_tf=("gVcmb", "first"))

    df = pd.DataFrame({"pgc": common_g, "V_viz": V_viz, "V_edd": V_edd, "diff": diff, "affected": affected}).set_index("pgc")
    df = df.join(mem).join(sd_g).join(fpg_m).join(tfg_m)
    df["in_t17"] = df["t17_max"].fillna(0) > 0
    df["in_fpgroup"] = df["nest_fp"].notna()
    df["in_nest_fp"] = df["nest_fp"].fillna(0) > 0
    df["in_nest_tf"] = df["nest_tf"].fillna(0) > 0
    df["in_sdss_fp"] = df["gcz"].notna()
    df["n_mem_gt_1"] = df["n_mem"].fillna(0) > 1

    # Check exact single-member affected groups (n_mem == 1) across Om
    m_single = df.affected & (~df.n_mem_gt_1)
    single_om = {}
    z_s = df.loc[m_single, "V_edd"].to_numpy() / ci.C
    vv_s = df.loc[m_single, "V_viz"].to_numpy()
    for Om in (0.30, 0.305, 0.308, 0.3121, 0.315):
        rs = vv_s - np.round(_dc_velocity(z_s, Om))
        single_om[str(Om)] = {
            "rms_kms": float(np.sqrt(np.mean(rs ** 2))),
            "max_abs_kms": float(np.max(np.abs(rs))),
            "frac_within_1kms": float(np.mean(np.abs(rs) <= 1.0)),
            "frac_within_2kms": float(np.mean(np.abs(rs) <= 2.0)),
        }

    # Check residual of V_viz vs _dc_velocity(gczcmb/C, 0.308) on groups with SDSS gczcmb!
    m_sg = df.affected & df.gcz.notna()
    res_gcz_0308 = df.loc[m_sg, "V_viz"].to_numpy() - np.round(_dc_velocity(df.loc[m_sg, "gcz"].to_numpy() / ci.C, 0.308))
    res_edd_0308 = df.loc[df.affected, "V_viz"].to_numpy() - np.round(_dc_velocity(z_edd[affected], 0.308))

    # Cross-tabulate what distinguishes affected vs unaffected among non-T17 groups and Nest==0!
    fpg_nest0 = df.in_fpgroup & (~df.in_nest_fp)
    rules = {
        "total_common": int(len(df)),
        "affected_gt_5kms": int(df.affected.sum()),
        "unaffected": int((~df.affected).sum()),
        "kcf4fpgroup_Nest_eq_0_rule": {
            "in_fpgroup_Nest_eq_0_total": int(fpg_nest0.sum()),
            "in_fpgroup_Nest_eq_0_affected": int((fpg_nest0 & df.affected).sum()),
            "in_fpgroup_Nest_eq_0_unaffected": int((fpg_nest0 & (~df.affected)).sum()),
            "affected_in_fpgroup_Nest_gt_0": int((df.affected & df.in_nest_fp).sum()),
            "affected_not_in_fpgroup": int((df.affected & (~df.in_fpgroup)).sum()),
        },
        "by_T17_gt_0": {
            "T17_gt_0_total": int(df.in_t17.sum()),
            "T17_gt_0_affected": int((df.in_t17 & df.affected).sum()),
            "T17_eq_0_total": int((~df.in_t17).sum()),
            "T17_eq_0_affected": int((~df.in_t17 & df.affected).sum()),
        },
        "among_T17_eq_0_affected_by_nest_or_richness": {
            "T17_eq_0_affected_in_Nest_fp_or_tf": int((~df.in_t17 & df.affected & (df.in_nest_fp | df.in_nest_tf)).sum()),
            "T17_eq_0_affected_n_mem_gt_1": int((~df.in_t17 & df.affected & df.n_mem_gt_1).sum()),
            "T17_eq_0_affected_singleton_no_nest": int((~df.in_t17 & df.affected & ~df.n_mem_gt_1 & ~df.in_nest_fp & ~df.in_nest_tf).sum()),
            "T17_eq_0_affected_has_fp": int((~df.in_t17 & df.affected & df.has_fp).sum()),
            "T17_eq_0_affected_has_tf": int((~df.in_t17 & df.affected & df.has_tf).sum()),
            "T17_eq_0_affected_has_sn": int((~df.in_t17 & df.affected & df.has_sn).sum()),
        },
        "affected_V_edd_min_max": [float(df.loc[df.affected, "V_edd"].min()), float(df.loc[df.affected, "V_edd"].max())],
        "singleton_affected_n": int(m_single.sum()),
        "singleton_affected_om_scan": single_om,
    }

    # 2) Exact pipeline stage of SDSS FP sign flip
    hdr = open(ci.RAW / "SDSS_PV_public.dat").readline().lstrip("#").split()
    P = pd.read_csv(ci.RAW / "SDSS_PV_public.dat", sep=r"\s+", comment="#", names=hdr)
    v2 = ci.vizier_members()
    m_sd = P[["PGC", "zcmb", "zcmb_group", "logdist", "logdist_corr", "logdist_corr_err"]].merge(
        gal_e[["pgc", "1PGC", "Vcmb", "DMfp", "eDMfp"]], left_on="PGC", right_on="pgc"
    ).merge(v2[["pgc", "fp", "DM"]], on="pgc")
    # Compare VizieR table2.fp and EDD kallcf4.DMfp against hubble_modulus(zcmb) and hubble_modulus(zcmb_group) with +-5*logdist_corr
    h_gal = ci.hubble_modulus(m_sd.zcmb.to_numpy() * ci.C)
    h_grp = ci.hubble_modulus(m_sd.zcmb_group.to_numpy() * ci.C)
    ldc = m_sd.logdist_corr.to_numpy()
    ok_fp = np.isfinite(m_sd.DMfp) & np.isfinite(m_sd.fp)

    stage_checks = {}
    for lab, vals, zlabel, h_base, sign in (
        ("VizieR_table2_fp_vs_zcmb_plus5", m_sd.fp.to_numpy(), "zcmb", h_gal, +5.0),
        ("VizieR_table2_fp_vs_zgrp_plus5", m_sd.fp.to_numpy(), "zcmb_group", h_grp, +5.0),
        ("EDD_kallcf4_DMfp_vs_zcmb_minus5", m_sd.DMfp.to_numpy(), "zcmb", h_gal, -5.0),
        ("EDD_kallcf4_DMfp_vs_zgrp_minus5", m_sd.DMfp.to_numpy(), "zcmb_group", h_grp, -5.0),
    ):
        res_f = vals[ok_fp] - (h_base[ok_fp] + sign * ldc[ok_fp])
        stage_checks[lab] = {"n": int(ok_fp.sum()), "mean_offset_mag": float(np.mean(res_f)), "sd_mag": float(np.std(res_f))}

    # Also check VizieR table3 DM_FP vs weighted average of VizieR table2 fp!
    # Plus compare VizieR table3 Vcmb & table2 Vcmb against table4 Vcmb, and EDD kcf4allgroup.DM_FP vs kallcf4.DMfp.
    raw3 = [ln for ln in (r97.RAW_CF4 / "table3.dat").read_text(encoding="ascii").splitlines() if ln.strip()]
    t3_1pgc = np.array([int(ln[0:7]) for ln in raw3])
    t3_vcmb = np.array([float(ln[28:33]) if ln[28:33].strip() else np.nan for ln in raw3])
    t3_dmfp = np.array([float(ln[117:123]) if ln[117:123].strip() else np.nan for ln in raw3])
    raw2 = [ln for ln in (r97.RAW_CF4 / "table2.dat").read_text(encoding="ascii").splitlines() if ln.strip()]
    t2_pgc = np.array([int(ln[0:7]) for ln in raw2])
    t2_1pgc = np.array([int(ln[8:15]) for ln in raw2])
    t2_vcmb = np.array([float(ln[22:27]) if ln[22:27].strip() else np.nan for ln in raw2])
    t2_fp = np.array([float(ln[65:71]) if ln[65:71].strip() else np.nan for ln in raw2])
    t2_efp = np.array([float(ln[72:76]) if ln[72:76].strip() else np.nan for ln in raw2])
    ok2 = np.isfinite(t2_fp) & np.isfinite(t2_efp) & (t2_efp > 0)
    t2_df = pd.DataFrame({"g": t2_1pgc[ok2], "wx": t2_fp[ok2] * t2_efp[ok2] ** -2, "w": t2_efp[ok2] ** -2}).groupby("g").sum()
    t3_df = pd.DataFrame({"g": t3_1pgc, "t3_fp": t3_dmfp, "t3_vcmb": t3_vcmb}).set_index("g").join(t2_df)
    m32 = t3_df.t3_fp.notna() & (t3_df.w > 0)
    diff_t3_t2_viz = (t3_df.loc[m32, "t3_fp"] - (t3_df.loc[m32, "wx"] / t3_df.loc[m32, "w"])).to_numpy()
    t3_v_check = t3_df.join(pd.DataFrame({"pgc": common_g, "V_viz": V_viz, "V_edd": V_edd}).set_index("pgc"))
    t3_v_aff = t3_v_check.loc[t3_v_check.V_viz.notna() & t3_v_check.t3_vcmb.notna()]
    t2_gal_v = pd.DataFrame({"pgc": t2_pgc, "V_viz2": t2_vcmb}).set_index("pgc").join(gal_e.set_index("pgc")[["1PGC", "Vcmb"]])
    t2_v_diff = (t2_gal_v.V_viz2 - t2_gal_v.Vcmb).dropna().to_numpy()
    # Check EDD kcf4allgroup DM_FP vs kallcf4 inv-var weighted DMfp (why max abs = 0.56 in R158 KBAND)
    ok_efd = gal_e.DMfp.notna() & (gal_e.eDMfp > 0)
    edd_fp_avg = pd.DataFrame({
        "g": gal_e.loc[ok_efd, "1PGC"].astype(int),
        "wx": gal_e.loc[ok_efd, "DMfp"].to_numpy(float) * gal_e.loc[ok_efd, "eDMfp"].to_numpy(float) ** -2,
        "w": gal_e.loc[ok_efd, "eDMfp"].to_numpy(float) ** -2,
    }).groupby("g").sum()
    edd_fp_cmp = grp_e[["DM_FP"]].join(edd_fp_avg)
    m_ec = edd_fp_cmp.DM_FP.notna() & (edd_fp_cmp.w > 0)
    diff_edd_fp = (edd_fp_cmp.loc[m_ec, "DM_FP"] - (edd_fp_cmp.loc[m_ec, "wx"] / edd_fp_cmp.loc[m_ec, "w"])).to_numpy()

    # Check the 3 galaxies in VizieR table2 absent from EDD kallcf4 and 4 groups in EDD absent from VizieR
    v_only_gal = set(v2.pgc) - set(gal_e.pgc)
    e_only_grp = set(vel_e.index) - set(ids_v)

    out = {
        "schema": "htt.r159.p6_vizier_mechanism/1",
        "redshift_formula_comoving_as_cz": {
            "omega_m_scan": om_scan,
            "best_omega_m": best_om,
            "min_rms_kms": float(min(rms_grid)),
            "gczcmb_at_Om0p308_rms_kms": float(np.sqrt(np.mean(res_gcz_0308 ** 2))),
            "gczcmb_at_Om0p308_frac_within_1kms": float(np.mean(np.abs(res_gcz_0308) <= 1.0)),
            "edd_Vcmb_at_Om0p308_frac_within_1kms": float(np.mean(np.abs(res_edd_0308) <= 1.0)),
            "rejected_alternative_models_rms_kms": alt_models,
        },
        "affected_group_rules": rules,
        "sdss_fp_sign_stage": {
            **stage_checks,
            "vizier_table3_vs_table2_DMfp_max_abs_mag": float(np.max(np.abs(diff_t3_t2_viz))),
            "vizier_table3_vs_table2_DMfp_rms_mag": float(np.sqrt(np.mean(diff_t3_t2_viz ** 2))),
            "vizier_table3_Vcmb_minus_table4_Vcmb_max_abs_kms": float(np.max(np.abs(t3_v_aff.t3_vcmb - t3_v_aff.V_viz))),
            "vizier_table2_gal_Vcmb_minus_edd_Vcmb_max_abs_kms": float(np.max(np.abs(t2_v_diff))),
            "vizier_table2_gal_Vcmb_minus_edd_Vcmb_n_gt_5kms": int(np.sum(np.abs(t2_v_diff) > 5.0)),
            "edd_kcf4allgroup_DM_FP_vs_kallcf4_invvar_max_abs_mag": float(np.max(np.abs(diff_edd_fp))),
            "edd_kcf4allgroup_DM_FP_vs_kallcf4_invvar_n_gt_0p02mag": int(np.sum(np.abs(diff_edd_fp) > 0.02)),
            "edd_kcf4allgroup_DM_FP_vs_kallcf4_invvar_n_diff_outlier_pgc": edd_fp_cmp.loc[m_ec].index[np.abs(diff_edd_fp) > 0.1].tolist(),
            "vizier_only_galaxies": sorted(int(x) for x in v_only_gal),
            "edd_only_groups": sorted(int(x) for x in e_only_grp),
        },
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("Wrote", OUT)
    print("Redshift Om scan:", {k: (round(v["rms_kms"], 2), round(v["frac_within_1kms"], 3)) for k, v in om_scan.items()}, "best_om=", best_om)
    print("Rejected alts:", alt_models)
    print("Rules:", rules)
    print("SDSS sign stage:", stage_checks)


if __name__ == "__main__":
    main()
