"""Stage 3B: P1 — Why velocity-map scale s differs across CF4 (1.35), CF4 SN (1.29), Pantheon+ (0.53-0.81), and Manticore (0.72)."""
from __future__ import annotations

import json
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from astropy.io import fits
from scipy.linalg import cho_factor, cho_solve
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from scripts import cf4_release as cr
from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import external_checks as ec
from scripts.r157 import stf_windows as sw
from scripts.r157.sdss_mocks import comoving, unit
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P1_MAP_SCALE.json"
CORAS_JSON = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"
PANTHEON = Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110")


def _load_pantheon():
    p = pd.read_csv(PANTHEON / "Pantheon+SH0ES.dat", sep=r"\s+")
    raw = np.loadtxt(PANTHEON / "Pantheon+SH0ES_STAT+SYS.cov")
    N = int(raw[0])
    cov_ss = raw[1:].reshape(N, N)
    raw_st = np.loadtxt(PANTHEON / "Pantheon+SH0ES_STATONLY.cov")
    cov_st = raw_st[1:].reshape(N, N)
    return p, cov_ss, cov_st


def _obj_fit(y, cols, bins, cinv_fn):
    """Object-level GLS with per-bin constants."""
    ub = np.unique(bins)
    B = (bins[:, None] == ub[None, :]).astype(float)
    U = np.column_stack(cols + [B]) if cols else B
    CiU = cinv_fn(U)
    F = U.T @ CiU
    beta = np.linalg.solve(F, CiU.T @ y)
    cov_b = np.linalg.inv(F)
    r = y - U @ beta
    chi2 = float(r @ cinv_fn(r))
    return beta, np.sqrt(np.diag(cov_b)), chi2, len(y) - U.shape[1]


def _win_fit(H, n, cz, v, mu, emu, u_los, vc=None, add_vext=False):
    """32-mode window harmonic GLS scale fit."""
    A, cov, obs, _, _ = ci.windows(H, ci.Sample(np.arange(len(cz)), n, mu, emu, cz, v))
    tot = cov if vc is None else (cov + vc)
    b = A @ (((1.0 + v / ci.C) / v) * u_los)
    c32 = tot[np.ix_(sw.KEEP, sw.KEEP)]
    if add_vext:
        sg = ci.r104.to_galactic(n) @ ci.r104.galactic_to_supergalactic().T
        V = np.column_stack([A @ (((1.0 + v / ci.C) / v) * sg[:, k]) for k in range(3)])
        U = np.column_stack((b[sw.KEEP], V[sw.KEEP]))
    else:
        U = b[sw.KEEP][:, None]
    p, se, q, _ = sw.gls(obs[sw.KEEP], U, c32)
    return {"s": float(p[0]), "se": float(se[0]), "chi2": float(q), "dof": int(32 - U.shape[1]),
            "vext_sg": p[1:].tolist() if add_vext else None}


def _dedup_cid_idx(p, sel_idx):
    """Pick one primary row per CID (smallest m_b_corr_err_DIAG)."""
    sub = p.iloc[sel_idx].copy()
    sub["_orig_idx"] = sel_idx
    best = sub.sort_values("m_b_corr_err_DIAG").groupby("CID", sort=False).first()
    return np.sort(best["_orig_idx"].to_numpy(int))


def part1_common_sn_swap(H, cubes, p, cov_ss, cov_st) -> dict:
    """Exact common SNe between CF4 SNIa and Pantheon+, swapping distance and redshift one at a time."""
    # Match Pantheon+ z < 0.1 non-calibrators against kallcf4 (DMsnIa notna)
    sel_p = np.flatnonzero((p.zCMB.to_numpy() > 0.01) & (p.zCMB.to_numpy() < 0.10) & (p.IS_CALIBRATOR.to_numpy() == 0))
    gal = cr.table("kallcf4")
    sn_gal = gal[gal.DMsnIa.notna()].reset_index(drop=True)
    grp = cr.groups().set_index("pgc")

    # Cross-match by sky position (try both SN RA/DEC and HOST_RA/HOST_DEC)
    n_sn = unit(sn_gal.RA.to_numpy(), sn_gal.DE.to_numpy())
    tree = cKDTree(n_sn)
    n_p = unit(p.RA.to_numpy()[sel_p], p.DEC.to_numpy()[sel_p])
    dist_rad, idx_cf4 = tree.query(n_p)
    sep_arcsec = np.degrees(dist_rad) * 3600.0
    dz = np.abs(p.zCMB.to_numpy()[sel_p] - sn_gal.Vcmb.to_numpy()[idx_cf4] / ci.C)
    matched = (sep_arcsec < 20.0) & (dz < 0.003)

    # Also test host-galaxy fallback for unmatched
    has_host = (p.HOST_RA.to_numpy()[sel_p] > -90) & (p.HOST_DEC.to_numpy()[sel_p] > -90)
    n_host = np.where(has_host[:, None], unit(np.clip(p.HOST_RA.to_numpy()[sel_p], 0, 360), np.clip(p.HOST_DEC.to_numpy()[sel_p], -90, 90)), n_p)
    dh, ih = tree.query(n_host)
    seph = np.degrees(dh) * 3600.0
    dzh = np.abs(p.zCMB.to_numpy()[sel_p] - sn_gal.Vcmb.to_numpy()[ih] / ci.C)
    m_host = (~matched) & has_host & (seph < 20.0) & (dzh < 0.003)

    use_idx = np.where(matched, idx_cf4, np.where(m_host, ih, -1))
    ok_m = use_idx >= 0
    k_pan_all = sel_p[ok_m]
    k_cf4_all = use_idx[ok_m]

    # Deduplicate Pantheon+ CIDs to 1 row per SN so CF4 and Pantheon+ have identical object count
    sub = p.iloc[k_pan_all].copy()
    sub["_pan_idx"] = k_pan_all
    sub["_cf4_row"] = k_cf4_all
    dedup = sub.sort_values("m_b_corr_err_DIAG").groupby("CID", sort=False).first()
    k_pan = dedup["_pan_idx"].to_numpy(int)
    k_cf4 = dedup["_cf4_row"].to_numpy(int)

    # Filter to 2MPP_redshift defined region for BOTH z_pan and z_cf4_group
    n_k = unit(p.RA.to_numpy()[k_pan], p.DEC.to_numpy()[k_pan])
    z_pan = p.zCMB.to_numpy()[k_pan]
    z_hel_pan = p.zHEL.to_numpy()[k_pan]
    g_ids = sn_gal["1PGC"].to_numpy()[k_cf4]
    in_grp = np.isin(g_ids, grp.index)
    k_pan, k_cf4, n_k, z_pan, z_hel_pan, g_ids = k_pan[in_grp], k_cf4[in_grp], n_k[in_grp], z_pan[in_grp], z_hel_pan[in_grp], g_ids[in_grp]

    g_rows = grp.loc[g_ids]
    z_cf4_grp = g_rows.Vcmb.to_numpy(float) / ci.C
    z_cf4_gal = sn_gal.Vcmb.to_numpy()[k_cf4] / ci.C
    dm_cf4_gal = sn_gal.DMsnIa.to_numpy()[k_cf4]
    edm_cf4_gal = sn_gal.eDMsn1.to_numpy()[k_cf4]
    dm_cf4_grp = g_rows.DMzp.to_numpy(float)

    # Check map availability on both z_pan and z_cf4_grp
    pr_2mpp_p = ec.prediction(cubes["2MPP_redshift"], n_k, z_pan * ci.C)
    pr_2mpp_c = ec.prediction(cubes["2MPP_redshift"], n_k, z_cf4_grp * ci.C)
    pr_2mrs_p = ec.prediction(cubes["2MRS_redshift"], n_k, z_pan * ci.C)
    pr_2mrs_c = ec.prediction(cubes["2MRS_redshift"], n_k, z_cf4_grp * ci.C)
    def_both = np.isfinite(pr_2mpp_p) & np.isfinite(pr_2mpp_c) & np.isfinite(pr_2mrs_p) & np.isfinite(pr_2mrs_c) & (z_pan > 0.01) & (z_cf4_grp > 0.01)

    idx_p = k_pan[def_both]
    n_u = n_k[def_both]
    zp = z_pan[def_both]
    zhp = z_hel_pan[def_both]
    zc_g = z_cf4_grp[def_both]
    zc_gal = z_cf4_gal[def_both]
    dm_c_gal = dm_cf4_gal[def_both]
    edm_c_gal = edm_cf4_gal[def_both]
    dm_c_grp = dm_cf4_grp[def_both]
    mb = p.m_b_corr.to_numpy()[idx_p]
    mb_nobias = mb + p.biasCor_m_b.to_numpy()[idx_p]
    mu_sh0es = p.MU_SH0ES.to_numpy()[idx_p]

    # Observables y = ln(d_z / d_H):
    # Pantheon+ observable: y_pan(z) = ln((1+z_hel)*r(z)) - MAG * mb
    # CF4 observable: y_cf4(z) = ln(f(z)*cz/74.6) - MAG * (DM - 25)
    y_pan_zp = np.log((1 + zhp) * comoving(zp)) - ci.MAG * mb
    y_pan_zc = np.log((1 + (zc_g - (zp - zhp))) * comoving(zc_g)) - ci.MAG * mb
    y_pan_nobias_zp = np.log((1 + zhp) * comoving(zp)) - ci.MAG * mb_nobias
    y_cf4_zp = np.log(ci.curvature(zp) * zp * ci.C / 74.6) - ci.MAG * (dm_c_gal - 25.0)
    y_cf4_zc = np.log(ci.curvature(zc_g) * zc_g * ci.C / 74.6) - ci.MAG * (dm_c_gal - 25.0)
    y_cf4_grp_zc = np.log(ci.curvature(zc_g) * zc_g * ci.C / 74.6) - ci.MAG * (dm_c_grp - 25.0)

    fac_ss = cho_factor(ci.MAG ** 2 * cov_ss[np.ix_(idx_p, idx_p)])
    fac_st = cho_factor(ci.MAG ** 2 * cov_st[np.ix_(idx_p, idx_p)])
    # Also construct diagonal CF4 variance (MAG * edm_c_gal)^2 + (250*(1+z)/(cz))^2
    sig2_cf4_zp = (ci.MAG * edm_c_gal) ** 2 + (250.0 * (1 + zp) / (ci.C * zp)) ** 2
    sig2_cf4_zc = (ci.MAG * edm_c_gal) ** 2 + (250.0 * (1 + zc_g) / (ci.C * zc_g)) ** 2

    # Also test removing VPEC uncertainty from Pantheon+ DIAG/STAT cov to isolate weight concentration
    vpec_var = (ci.MAG * p.m_b_corr_err_VPEC.to_numpy()[idx_p]) ** 2
    cov_st_novpec = ci.MAG ** 2 * cov_st[np.ix_(idx_p, idx_p)] - np.diag(vpec_var)
    cov_st_cf4vpec = cov_st_novpec + np.diag((250.0 * (1 + zp) / (ci.C * zp)) ** 2)
    fac_st_cf4v = cho_factor(0.5 * (cov_st_cf4vpec + cov_st_cf4vpec.T))

    sg_u = ci.r104.to_galactic(n_u) @ ci.r104.galactic_to_supergalactic().T
    swap_res = {}
    for mname, cube in (("2MPP_redshift", cubes["2MPP_redshift"]), ("2MRS_redshift", cubes["2MRS_redshift"])):
        pr_zp = ec.prediction(cube, n_u, zp * ci.C)
        pr_zc = ec.prediction(cube, n_u, zc_g * ci.C)
        conv_zp = (1 + zp) / (ci.C * zp)
        conv_zc = (1 + zc_g) / (ci.C * zc_g)
        bins_zp = np.digitize(zp, [0.02, 0.03, 0.045])
        bins_zc = np.digitize(zc_g, [0.02, 0.03, 0.045])
        cases = {
            "A_pan_dist__pan_z__STATSYS": (y_pan_zp, pr_zp, bins_zp, lambda x: cho_solve(fac_ss, x), conv_zp),
            "B_pan_dist__pan_z__STATONLY": (y_pan_zp, pr_zp, bins_zp, lambda x: cho_solve(fac_st, x), conv_zp),
            "C_pan_dist__pan_z__CF4weights": (y_pan_zp, pr_zp, bins_zp, lambda x: x / (sig2_cf4_zp[:, None] if x.ndim > 1 else sig2_cf4_zp), conv_zp),
            "D_pan_dist__cf4_grpz__STATSYS": (y_pan_zc, pr_zc, bins_zc, lambda x: cho_solve(fac_ss, x), conv_zc),
            "E_pan_dist__cf4_grpz__CF4weights": (y_pan_zc, pr_zc, bins_zc, lambda x: x / (sig2_cf4_zc[:, None] if x.ndim > 1 else sig2_cf4_zc), conv_zc),
            "F_cf4_dist__pan_z__STATSYS": (y_cf4_zp, pr_zp, bins_zp, lambda x: cho_solve(fac_ss, x), conv_zp),
            "G_cf4_dist__pan_z__CF4weights": (y_cf4_zp, pr_zp, bins_zp, lambda x: x / (sig2_cf4_zp[:, None] if x.ndim > 1 else sig2_cf4_zp), conv_zp),
            "H_cf4_dist__cf4_grpz__STATSYS": (y_cf4_zc, pr_zc, bins_zc, lambda x: cho_solve(fac_ss, x), conv_zc),
            "I_cf4_dist__cf4_grpz__CF4weights": (y_cf4_zc, pr_zc, bins_zc, lambda x: x / (sig2_cf4_zc[:, None] if x.ndim > 1 else sig2_cf4_zc), conv_zc),
            "J_cf4_grpDM__cf4_grpz__CF4weights": (y_cf4_grp_zc, pr_zc, bins_zc, lambda x: x / (sig2_cf4_zc[:, None] if x.ndim > 1 else sig2_cf4_zc), conv_zc),
            "K_pan_nobias__pan_z__STATSYS": (y_pan_nobias_zp, pr_zp, bins_zp, lambda x: cho_solve(fac_ss, x), conv_zp),
            "L_pan_dist__pan_z__STAT_CF4vpec": (y_pan_zp, pr_zp, bins_zp, lambda x: cho_solve(fac_st_cf4v, x), conv_zp),
        }
        m_res = {}
        for cname, (yv, prv, bn, cinv, cv) in cases.items():
            b0, se0, q0, d0 = _obj_fit(yv, [prv], bn, cinv)
            Vcols = [cv * sg_u[:, a] for a in range(3)]
            bv, sev, qv, dv = _obj_fit(yv, [prv] + Vcols, bn, cinv)
            # Also 12 fine bins
            bf, sef, qf, df = _obj_fit(yv, [prv], ((zp if "pan_z" in cname else zc_g) // 0.005).astype(int), cinv)
            m_res[cname] = {
                "s_only": [float(b0[0]), float(se0[0])],
                "s_with_vext": [float(bv[0]), float(sev[0])],
                "vext_sg": bv[1:4].tolist(),
                "s_fine_bins": [float(bf[0]), float(sef[0])],
                "chi2_s_only": q0, "dof": int(d0),
            }
        swap_res[mname] = m_res

    # Also test window harmonic estimator on the exact same common SNe!
    v_cf4 = ci.curvature(zc_g) * zc_g * ci.C
    v_pan = ci.curvature(zp) * zp * ci.C
    win_cmp = {}
    for mname, cube in (("2MPP_redshift", cubes["2MPP_redshift"]), ("2MRS_redshift", cubes["2MRS_redshift"])):
        u_zp = ec.prediction(cube, n_u, zp * ci.C) * ci.C * zp / (1 + zp)
        u_zc = ec.prediction(cube, n_u, zc_g * ci.C) * ci.C * zc_g / (1 + zc_g)
        win_cmp[mname] = {
            "cf4_galDM_cf4z": _win_fit(H, n_u, zc_g * ci.C, v_cf4, dm_c_gal, edm_c_gal, u_zc),
            "cf4_galDM_cf4z_vext": _win_fit(H, n_u, zc_g * ci.C, v_cf4, dm_c_gal, edm_c_gal, u_zc, add_vext=True),
            "cf4_galDM_panz": _win_fit(H, n_u, zp * ci.C, v_pan, dm_c_gal, edm_c_gal, u_zp),
            "pan_mbcorr_panz": _win_fit(H, n_u, zp * ci.C, v_pan, p.MU_SH0ES.to_numpy()[idx_p], p.m_b_corr_err_DIAG.to_numpy()[idx_p], u_zp),
        }

    return {
        "n_matched_rows": int(len(k_pan_all)),
        "n_unique_matched_sn": int(len(k_pan)),
        "n_defined_in_both_maps": int(len(idx_p)),
        "dm_cf4_minus_mu_sh0es_mean_sd": [float((dm_c_gal - mu_sh0es).mean()), float((dm_c_gal - mu_sh0es).std())],
        "cz_cf4_grp_minus_pan_zCMB_kms_sd": float(((zc_g - zp) * ci.C).std()),
        "cz_cf4_gal_minus_pan_zCMB_kms_sd": float(((zc_gal - zp) * ci.C).std()),
        "n_gt_150kms_z_diff_grp_vs_pan": int(np.sum(np.abs((zc_g - zp) * ci.C) > 150.0)),
        "swap_table": swap_res,
        "window_estimator_on_common_sn": win_cmp,
    }


def part2_pantheon_host_vs_group_z(cubes, p, cov_ss, cov_st) -> dict:
    """Measure effect of host-vs-group redshift on ALL 454 unique Pantheon+ SNe in 0.01 < z < 0.066."""
    sel_all = np.flatnonzero((p.zCMB.to_numpy() > 0.01) & (p.zCMB.to_numpy() < 0.10) & (p.IS_CALIBRATOR.to_numpy() == 0))
    sel_dedup = _dedup_cid_idx(p, sel_all)

    # Cross-match to EDD kallcf4 and 2M++ catalog (EDDtable01Dec2026080016.txt + asu (1).tsv groups)
    gal = cr.table("kallcf4")
    grp = cr.groups().set_index("pgc")
    n_gal = unit(gal.RA.to_numpy(), gal.DE.to_numpy())
    t_gal = cKDTree(n_gal)

    # Load 2M++ group table asu (1).tsv and galaxy table asu (2).tsv
    tpp_grp = pd.read_csv(ci.RAW / "asu (1).tsv", sep="\t", comment="#", skiprows=[53, 54, 55])
    # Better: parse non-comment lines properly
    def _read_asu(fn):
        lines = [l for l in (ci.RAW / fn).read_text().splitlines() if l.strip() and not l.startswith("#")]
        hdr = lines[0].split("\t")
        rows = [l.split("\t") for l in lines[3:]]
        return pd.DataFrame(rows, columns=hdr)

    asu_g = _read_asu("asu (1).tsv")
    asu_g["GID"] = asu_g["GID"].astype(int)
    asu_g["Vcmb"] = asu_g["Vcmb"].astype(float)
    asu_g["Rich"] = asu_g["Rich"].astype(int)
    asu_g["sigma"] = asu_g["sigma"].astype(float)
    asu_g = asu_g.set_index("GID")

    asu_c = _read_asu("asu (2).tsv")
    asu_c["Vcmb"] = pd.to_numeric(asu_c["Vcmb"], errors="coerce")
    asu_c["_RA"] = pd.to_numeric(asu_c["_RA"], errors="coerce")
    asu_c["_DE"] = pd.to_numeric(asu_c["_DE"], errors="coerce")
    asu_c["GID"] = pd.to_numeric(asu_c["GID"], errors="coerce")
    asu_c = asu_c.dropna(subset=["_RA", "_DE", "Vcmb"]).reset_index(drop=True)
    t_2mpp = cKDTree(unit(asu_c["_RA"].to_numpy(), asu_c["_DE"].to_numpy()))

    out = {}
    for sname, sidx in (("all_566_rows", sel_all), ("dedup_454_cids", sel_dedup)):
        z = p.zCMB.to_numpy()[sidx]
        zh = p.zHEL.to_numpy()[sidx]
        n = unit(p.RA.to_numpy()[sidx], p.DEC.to_numpy()[sidx])
        mb = p.m_b_corr.to_numpy()[sidx]

        # Match to kallcf4 for group Vcmb
        d1, i1 = t_gal.query(n)
        m_cf4 = (np.degrees(d1) * 3600.0 < 20.0) & (np.abs(z * ci.C - gal.Vcmb.to_numpy()[i1]) < 600)
        g_pgc = gal["1PGC"].to_numpy()[i1]
        in_g = m_cf4 & np.isin(g_pgc, grp.index)
        z_cf4_grp = z.copy()
        z_cf4_grp[in_g] = grp.loc[g_pgc[in_g]].Vcmb.to_numpy(float) / ci.C

        # Match to 2M++ galaxy/group catalog
        d2, i2 = t_2mpp.query(n)
        m_2mpp = (np.degrees(d2) * 3600.0 < 20.0) & (np.abs(z * ci.C - asu_c.Vcmb.to_numpy()[i2]) < 600)
        gid2 = asu_c.GID.to_numpy()[i2]
        in_g2 = m_2mpp & np.isfinite(gid2) & np.isin(gid2.astype(int), asu_g.index)
        z_2mpp_grp = z.copy()
        z_2mpp_grp[in_g2] = asu_g.loc[gid2[in_g2].astype(int)].Vcmb.to_numpy(float) / ci.C
        rich = np.ones(len(sidx), dtype=int)
        rich[in_g2] = asu_g.loc[gid2[in_g2].astype(int)].Rich.to_numpy(int)

        # Evaluate on 2MPP_redshift defined set
        pr_orig = ec.prediction(cubes["2MPP_redshift"], n, z * ci.C)
        ok = np.isfinite(pr_orig)
        k_ok = sidx[ok]
        fac_ss = cho_factor(ci.MAG ** 2 * cov_ss[np.ix_(k_ok, k_ok)])
        fac_st = cho_factor(ci.MAG ** 2 * cov_st[np.ix_(k_ok, k_ok)])

        res_s = {"n_total": int(len(sidx)), "n_defined_2mpp": int(ok.sum()),
                 "matched_cf4_group": int(in_g[ok].sum()), "matched_2mpp_group": int(in_g2[ok].sum()),
                 "frac_z_changed_gt_50kms_cf4": float(np.mean(np.abs(z_cf4_grp[ok] - z[ok]) * ci.C > 50.0)),
                 "frac_z_changed_gt_50kms_2mpp": float(np.mean(np.abs(z_2mpp_grp[ok] - z[ok]) * ci.C > 50.0)),
                 "fits": {}}
        for mname, cube in (("2MPP_redshift", cubes["2MPP_redshift"]), ("2MRS_redshift", cubes["2MRS_redshift"])):
            for zlab, zv in (("zCMB_orig", z[ok]), ("z_CF4_grp", z_cf4_grp[ok]), ("z_2MPP_grp", z_2mpp_grp[ok])):
                pr = ec.prediction(cube, n[ok], zv * ci.C)
                fin = np.isfinite(pr)
                kk = k_ok[fin]
                f_ss = cho_factor(ci.MAG ** 2 * cov_ss[np.ix_(kk, kk)])
                f_st = cho_factor(ci.MAG ** 2 * cov_st[np.ix_(kk, kk)])
                yv = np.log((1 + (zh[ok][fin] + (zv[fin] - z[ok][fin]))) * comoving(zv[fin])) - ci.MAG * mb[ok][fin]
                bins = np.digitize(zv[fin], [0.02, 0.03, 0.045])
                sg_ok = ci.r104.to_galactic(n[ok][fin]) @ ci.r104.galactic_to_supergalactic().T
                conv = (1 + zv[fin]) / (ci.C * zv[fin])
                Vcols = [conv * sg_ok[:, a] for a in range(3)]
                b_ss, se_ss, _, _ = _obj_fit(yv, [pr[fin]], bins, lambda x: cho_solve(f_ss, x))
                b_ss_v, se_ss_v, _, _ = _obj_fit(yv, [pr[fin]] + Vcols, bins, lambda x: cho_solve(f_ss, x))
                b_st, se_st, _, _ = _obj_fit(yv, [pr[fin]], bins, lambda x: cho_solve(f_st, x))
                res_s["fits"][f"{mname}|{zlab}"] = {
                    "n": int(fin.sum()),
                    "STATSYS_s": [float(b_ss[0]), float(se_ss[0])],
                    "STATSYS_s_with_vext": [float(b_ss_v[0]), float(se_ss_v[0])],
                    "STATONLY_s": [float(b_st[0]), float(se_st[0])],
                }
        # Rich-cluster exclusion (Rich >= 10 or |z_grp - z|*c > 300 km/s)
        no_cl = ok & (rich < 10) & (np.abs(z_2mpp_grp - z) * ci.C < 300.0)
        k_nc = sidx[no_cl]
        f_nc = cho_factor(ci.MAG ** 2 * cov_ss[np.ix_(k_nc, k_nc)])
        pr_nc = ec.prediction(cubes["2MPP_redshift"], n[no_cl], z[no_cl] * ci.C)
        yv_nc = np.log((1 + zh[no_cl]) * comoving(z[no_cl])) - ci.MAG * mb[no_cl]
        b_nc, se_nc, _, _ = _obj_fit(yv_nc, [pr_nc], np.digitize(z[no_cl], [0.02, 0.03, 0.045]), lambda x: cho_solve(f_nc, x))
        res_s["2MPP_no_rich_clusters_STATSYS"] = {"n": int(no_cl.sum()), "s": [float(b_nc[0]), float(se_nc[0])]}
        out[sname] = res_s
    return out


def part3_unified_ablation(H, cubes, p, cov_ss, cov_st) -> dict:
    """Unified estimator comparison across CF4 indicators, Pantheon+, DESI, and Manticore."""
    vc = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    out = {"cf4_object_vs_window": {}, "pantheon_depth_and_bins": {}, "manticore_attenuation": {}}
    with cr.use():
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        samples = {"all": s_all}
        for nm in ("SDSS_FP", "6dF_FP", "TF", "SN", "non_SDSS"):
            samples[nm] = sw.single_method(s_all, nm)

        for nm, sub in samples.items():
            u, ok = sw.los(cubes["2MPP_redshift"], sub)
            u_mrs, ok_mrs = sw.los(cubes["2MRS_redshift"], sub)
            t = sub.take(ok)
            t_mrs = sub.take(ok_mrs)
            u = u[ok]
            u_mrs = u_mrs[ok_mrs]
            z = t.cz / ci.C
            y = np.log(t.v / ci.old.HREF) - ci.MAG * (t.mu - 25.0)
            sig2 = (ci.MAG * t.emu) ** 2 + (250.0 * (1.0 + t.v / ci.C) / t.v) ** 2
            pr = ((1.0 + t.v / ci.C) / t.v) * u
            sg = t.supergalactic()
            conv = (1.0 + t.v / ci.C) / t.v
            Vcols = [conv * sg[:, a] for a in range(3)]
            cinv = lambda x, s2=sig2: x / (s2[:, None] if x.ndim > 1 else s2)
            # Object-level 4-bin vs fine-bin vs free V_ext
            b_obj, se_obj, _, _ = _obj_fit(y, [pr], np.digitize(z, [0.02, 0.03, 0.045]), cinv)
            b_obj_v, se_obj_v, _, _ = _obj_fit(y, [pr] + Vcols, np.digitize(z, [0.02, 0.03, 0.045]), cinv)
            # Also 2MRS object-level 4-bin
            zm = t_mrs.cz / ci.C
            ym = np.log(t_mrs.v / ci.old.HREF) - ci.MAG * (t_mrs.mu - 25.0)
            sig2m = (ci.MAG * t_mrs.emu) ** 2 + (250.0 * (1.0 + t_mrs.v / ci.C) / t_mrs.v) ** 2
            prm = ((1.0 + t_mrs.v / ci.C) / t_mrs.v) * u_mrs
            b_obj_mrs, se_obj_mrs, _, _ = _obj_fit(ym, [prm], np.digitize(zm, [0.02, 0.03, 0.045]),
                                                   lambda x, s2=sig2m: x / (s2[:, None] if x.ndim > 1 else s2))
            # Depth splits on z < 0.0663 vs z >= 0.05 (matching Pantheon+ depth)
            m_pan_z = z < 0.0663
            b_pz, se_pz, _, _ = _obj_fit(y[m_pan_z], [pr[m_pan_z]], np.digitize(z[m_pan_z], [0.02, 0.03, 0.045]),
                                         lambda x, s2=sig2[m_pan_z]: x / (s2[:, None] if x.ndim > 1 else s2))
            # Window fit without vs with V_ext
            w_no = _win_fit(H, t.n, t.cz, t.v, t.mu, t.emu, u, vc=vc, add_vext=False)
            w_vx = _win_fit(H, t.n, t.cz, t.v, t.mu, t.emu, u, vc=vc, add_vext=True)
            w_novc = _win_fit(H, t.n, t.cz, t.v, t.mu, t.emu, u, vc=None, add_vext=False)
            w_mrs = _win_fit(H, t_mrs.n, t_mrs.cz, t_mrs.v, t_mrs.mu, t_mrs.emu, u_mrs, vc=vc, add_vext=False)
            out["cf4_object_vs_window"][nm] = {
                "n": int(len(z)),
                "n_2mrs": int(len(zm)),
                "obj_4bin_s": [float(b_obj[0]), float(se_obj[0])],
                "obj_4bin_s_2mrs": [float(b_obj_mrs[0]), float(se_obj_mrs[0])],
                "obj_4bin_s_vext": [float(b_obj_v[0]), float(se_obj_v[0])],
                "obj_z_lt_0p0663_s": [float(b_pz[0]), float(se_pz[0])],
                "win_r158_s": [w_no["s"], w_no["se"]],
                "win_r158_s_2mrs": [w_mrs["s"], w_mrs["se"]],
                "win_r158_s_vext": [w_vx["s"], w_vx["se"]],
                "win_meas_only_s": [w_novc["s"], w_novc["se"]],
            }

    # Pantheon+ depth slices and monopole/V_ext sensitivity
    sel_dedup = _dedup_cid_idx(p, np.flatnonzero((p.zCMB.to_numpy() > 0.01) & (p.zCMB.to_numpy() < 0.10) & (p.IS_CALIBRATOR.to_numpy() == 0)))
    for mname, cube in (("2MPP_redshift", cubes["2MPP_redshift"]), ("2MRS_redshift", cubes["2MRS_redshift"])):
        n_p = unit(p.RA.to_numpy()[sel_dedup], p.DEC.to_numpy()[sel_dedup])
        z_p = p.zCMB.to_numpy()[sel_dedup]
        pr_p = ec.prediction(cube, n_p, z_p * ci.C)
        ok = np.isfinite(pr_p)
        k = sel_dedup[ok]
        n_u, z_u, zh_u, mb_u, pr_u = n_p[ok], z_p[ok], p.zHEL.to_numpy()[k], p.m_b_corr.to_numpy()[k], pr_p[ok]
        y_u = np.log((1 + zh_u) * comoving(z_u)) - ci.MAG * mb_u
        sg_u = ci.r104.to_galactic(n_u) @ ci.r104.galactic_to_supergalactic().T
        conv_u = (1 + z_u) / (ci.C * z_u)
        Vcols = [conv_u * sg_u[:, a] for a in range(3)]
        fac_ss = cho_factor(ci.MAG ** 2 * cov_ss[np.ix_(k, k)])
        b_all, se_all, _, _ = _obj_fit(y_u, [pr_u], np.digitize(z_u, [0.02, 0.03, 0.045]), lambda x: cho_solve(fac_ss, x))
        b_vext, se_vext, _, _ = _obj_fit(y_u, [pr_u] + Vcols, np.digitize(z_u, [0.02, 0.03, 0.045]), lambda x: cho_solve(fac_ss, x))
        b_fine, se_fine, _, _ = _obj_fit(y_u, [pr_u], (z_u // 0.005).astype(int), lambda x: cho_solve(fac_ss, x))
        slices = {}
        for lo, hi in ((0.01, 0.03), (0.03, 0.05), (0.05, 0.07)):
            m = (z_u >= lo) & (z_u < hi)
            km = k[m]
            fm = cho_factor(ci.MAG ** 2 * cov_ss[np.ix_(km, km)])
            bm, sem, _, _ = _obj_fit(y_u[m], [pr_u[m]], (z_u[m] // 0.01).astype(int), lambda x, fm=fm: cho_solve(fm, x))
            slices[f"{lo}-{hi}"] = {"n": int(m.sum()), "s": [float(bm[0]), float(sem[0])]}
        out["pantheon_depth_and_bins"][mname] = {
            "n": int(len(k)),
            "s_4bin": [float(b_all[0]), float(se_all[0])],
            "s_4bin_vext": [float(b_vext[0]), float(se_vext[0])],
            "vext_sg_kms": b_vext[1:4].tolist(),
            "s_fine_0p005": [float(b_fine[0]), float(se_fine[0])],
            "depth_slices": slices,
        }

    # Manticore-Local clusters: forward OLS, inverse OLS, Deming/TLS, and free 3D V_ext
    g = h5py.File(ci.RAW / "manticore_local_posterior_cluster_catalog.h5")["posterior"]
    rows = []
    for k in g:
        a = g[k].attrs
        if not bool(a["in_fiducial"]):
            continue
        vr, pos = g[k]["vr"][:], g[k]["positions"][:].astype(float) - 500.0
        mean = pos.mean(0)
        rows.append({"pos": mean, "r": float(np.linalg.norm(mean)), "vr": vr})
    h = 0.681
    n_c = np.array([r["pos"] / r["r"] for r in rows])
    rad = np.array([r["r"] for r in rows])
    vm, vs = np.array([r["vr"].mean() for r in rows]), np.array([r["vr"].std(ddof=1) for r in rows])
    zg = np.interp(rad * h * 100 / ci.C, comoving(np.linspace(0, 0.12, 2000)), np.linspace(0, 0.12, 2000))
    cz_c = ci.C * zg + vm * (1 + zg)
    sg_c = ci.r104.to_galactic(n_c) @ ci.r104.galactic_to_supergalactic().T
    for mname, cube in (("2MPP_redshift", cubes["2MPP_redshift"]), ("2MRS_redshift", cubes["2MRS_redshift"])):
        pr = ec.prediction(cube, n_c, cz_c)
        u = pr * cz_c / (1 + cz_c / ci.C)
        ok = np.isfinite(u)
        w = 1.0 / vs[ok] ** 2
        uo, vo = u[ok], vm[ok]
        # Weighted forward slope (v on u), inverse slope (u on v), weighted ratio of SDs, and V_ext
        uw = uo - np.average(uo, weights=w)
        vw = vo - np.average(vo, weights=w)
        s_fwd = float(np.sum(w * uw * vw) / np.sum(w * uw ** 2))
        s_inv = float(np.sum(w * uw * vw) / np.sum(w * vw ** 2))
        sd_u = float(np.sqrt(np.sum(w * uw ** 2) / np.sum(w)))
        sd_v = float(np.sqrt(np.sum(w * vw ** 2) / np.sum(w)))
        sd_v_debiased = float(np.sqrt(max(0.0, sd_v ** 2 - np.average(vs[ok] ** 2, weights=w))))
        # With 3D V_ext instead of scalar offset
        U3 = np.column_stack((uo, sg_c[ok], np.ones(ok.sum())))
        F3 = U3.T @ (U3 * w[:, None])
        b3 = np.linalg.solve(F3, U3.T @ (w * vo))
        se3 = np.sqrt(np.diag(np.linalg.inv(F3)))
        out["manticore_attenuation"][mname] = {
            "n": int(ok.sum()),
            "corr": float(np.sum(w * uw * vw) / np.sqrt(np.sum(w * uw ** 2) * np.sum(w * vw ** 2))),
            "s_forward_v_on_u": s_fwd,
            "s_inverse_1_over_u_on_v": 1.0 / s_inv,
            "geometric_mean_slope": float(np.sqrt(s_fwd / s_inv)),
            "sd_u_kms": sd_u,
            "sd_v_raw_kms": sd_v,
            "sd_v_debiased_kms": sd_v_debiased,
            "ratio_sd_v_debiased_over_sd_u": sd_v_debiased / sd_u,
            "s_with_3d_vext": [float(b3[0]), float(se3[0])],
            "vext_sg_kms": b3[1:4].tolist(),
        }
    return out


def part4_mock_and_synthetic_injection(H, cubes) -> dict:
    """Measure mock estimator bias (obs on true) and synthetic Malmquist / smoothing / beta* bias on CF4."""
    M = np.load("/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz")
    obs_m, true_m, cov_m = M["obs"][:, sw.KEEP], M["true"][:, sw.KEEP], M["cov"][:, sw.KEEP][:, :, sw.KEEP]
    # Regress obs on true per mock and across ensemble mean
    slopes = np.empty(len(obs_m))
    for i in range(len(obs_m)):
        ci_t = np.linalg.solve(cov_m[i], true_m[i])
        slopes[i] = float((obs_m[i] @ ci_t) / (true_m[i] @ ci_t))
    # Also inverse-variance weighted OLS across 2048 mocks at each component
    # E[obs * true] / E[true^2] (free from single-mock noisy denominator)
    num = np.mean(np.sum(obs_m * true_m, axis=1))
    den = np.mean(np.sum(true_m ** 2, axis=1))
    # Subtract zero-mean noise-on-true covariance if any
    s_per_win = []
    for w in range(4):
        sl = slice(9 * w + 1, 9 * w + 9)
        ow = M["obs"][:, sl]
        tw = M["true"][:, sl]
        s_per_win.append(float(np.mean(np.sum(ow * tw, axis=1)) / np.mean(np.sum(tw ** 2, axis=1))))

    # Synthetic injection on exact 21,185 CF4 geometry using CF4_new_128-z008_delta.fits (FITS axis fixed!) + 2MPP_redshift
    delta_grid = fits.getdata(ci.RAW / "CF4_new_128-z008_delta.fits").astype(float)
    # Verify axis order of delta_grid against 2MPP divergence
    vel_fits = fits.getdata(ci.RAW / "CF4_new_128-z008_velocity.fits").astype(float) * cif.CF4_UNIT_KMS
    vel_zyx = np.transpose(vel_fits, (0, 3, 2, 1))
    div_zyx = (np.gradient(vel_zyx[0], cif.STEP, axis=0) + np.gradient(vel_zyx[1], cif.STEP, axis=1) + np.gradient(vel_zyx[2], cif.STEP, axis=2))
    # Check if delta_grid needs transpose too
    m_in = np.zeros_like(delta_grid, dtype=bool)
    m_in[15:-15, 15:-15, 15:-15] = True
    if abs(np.corrcoef(div_zyx[m_in], np.transpose(delta_grid, (2, 1, 0))[m_in])[0, 1]) > abs(np.corrcoef(div_zyx[m_in], delta_grid[m_in])[0, 1]):
        delta_grid = np.transpose(delta_grid, (2, 1, 0))

    # Build 2MPP_redshift divergence density proxy on 129^3 grid (div v = -100 * beta * delta => delta = -div(v) / (100 * 0.43))
    c2m = cubes["2MPP_redshift"]
    dvx = np.gradient(c2m[1], pf.BIN, axis=0)
    dvy = np.gradient(c2m[2], pf.BIN, axis=1)
    dvz = np.gradient(c2m[3], pf.BIN, axis=2)
    # grid step is 312.5 km/s = 3.125 Mpc/h -> dv / dr in (km/s)/(Mpc/h) = (dv/d_kms)*100
    delta_2mpp = -(dvx + dvy + dvz) * 100.0 / (100.0 * 0.43)
    delta_2mpp = np.nan_to_num(delta_2mpp, nan=0.0)
    # Clip extreme boundary artifacts
    delta_2mpp = np.clip(delta_2mpp, -0.95, 5.0)

    vc = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    with cr.use():
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        u_map, ok = sw.los(c2m, s_all)
        t = s_all.take(ok)
        u_map = u_map[ok]
        sg = t.supergalactic()
        A, cov, _, _, _ = ci.windows(H, t)
        c32 = (cov + vc)[np.ix_(sw.KEEP, sw.KEEP)]
        b_pred = A @ (sw.conv(t) * u_map)

        # 1) Smoothing mismatch test: smooth 2MPP_redshift cube with Gaussian R_s in Mpc/h (bin = 3.125 Mpc/h)
        smooth_res = {}
        for R_h in (4.0, 8.0, 12.0):
            sig_vox = R_h / 3.125
            c_sm = np.empty_like(c2m)
            c_sm[0] = c2m[0]
            for ax_i in (1, 2, 3):
                arr = np.nan_to_num(c2m[ax_i], nan=0.0)
                c_sm[ax_i] = gaussian_filter(arr, sigma=sig_vox)
            u_sm, _ = sw.los(c_sm, t)
            # If truth is unsmoothed c2m and estimator fits smoothed c_sm -> ratio s = (b_true on b_sm)
            b_sm = A @ (sw.conv(t) * u_sm)
            sc_sm, _, _, _ = sw.gls(b_pred[sw.KEEP], b_sm[sw.KEEP][:, None], c32)
            # Reverse: if truth is c_sm and map is c2m
            sc_rev, _, _, _ = sw.gls(b_sm[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            smooth_res[f"R_{int(R_h)}Mpch"] = {
                "s_true_unsmoothed_vs_map_smoothed": float(sc_sm[0]),
                "s_true_smoothed_vs_map_unsmoothed": float(sc_rev[0]),
            }

        # 2) Forward Malmquist + inhomogeneous density injection on the 21,185 CF4 sightlines
        # Sample true radial distance r_true along each sightline from p(r | mu_obs) ~ r^2 * (1 + delta(r*n)) * N(mu(r) | mu_obs, sigma_mu^2)
        # Wait: in forward simulation, draw true positions along existing sightlines with radial density (1 + delta) and apply selection!
        # Even cleaner: posterior-weighted Malmquist shift at observed (mu_obs, z_obs):
        # For each galaxy, evaluate grid of r_k around r_obs = 10^(0.2*(mu_obs - 25)) * h:
        # true distance r_true shifts the peculiar velocity field evaluation from cz_obs to r_true*100, AND induces Malmquist distance bias!
        rng = np.random.default_rng(15901)
        r_grid_fac = np.exp(np.linspace(-1.5, 1.5, 25))  # +-1.5 in ln r (covers >3 sigma)
        cz_obs = t.cz
        mu_obs = t.mu
        emu_obs = t.emu
        # Pre-evaluate 2MPP velocity and delta along the 25 radial nodes for each sightline!
        # Using cz_node = cz_obs * r_fac (capped at 19800 km/s)
        r_obs_kms = np.exp(ci.MAG * (mu_obs - 25.0)) * 74.6
        # Compute Malmquist expectation E[y_obs] under inhomogeneous density delta_2mpp AND homogeneous r^2 n(r)
        # Forward test: take true cz_true = cz_obs, generate mu_obs = mu(cz_true) - 5*log10(1+u/cz) + N(0, sig_mu), OR draw cz_true from r^2 (1+delta) prior!
        malm_res = {}
        for label, sig_arr in (
            ("zero_err", np.zeros_like(emu_obs)),
            ("SN_0p13", np.full_like(emu_obs, 0.13)),
            ("FP_multi_0p25", np.full_like(emu_obs, 0.25)),
            ("CF4_actual_emu", emu_obs),
            ("TF_0p42", np.full_like(emu_obs, 0.42)),
            ("FP_single_0p48", np.full_like(emu_obs, 0.48)),
        ):
            # Evaluate E[mu_true | mu_obs] under inhomogeneous density 1 + delta_2mpp along sightlines,
            # AND forward selection: draw 20 Monte Carlo realizations of (r_true, v_true -> cz_obs, mu_obs)
            # First: exact analytical/quadrature inhomogeneous Malmquist shift on the actual 21,185 sightlines:
            if np.all(sig_arr == 0):
                malm_res[label] = {"s_homo_malmquist": 1.0, "s_inhomo_malmquist": 1.0, "s_inhomo_plus_zcut": 1.0}
                continue
            # Forward Monte Carlo (40 realizations) with radial selection n(r) ~ empirical CF4 radial distribution + (1 + delta(r))
            # Build empirical radial PDF of CF4 groups in cz space
            hist_cz, edges_cz = np.histogram(cz_obs, bins=40, range=(2000.0, 22000.0))
            cdf_cz = np.cumsum(hist_cz) / np.sum(hist_cz)
            # For each MC draw, sample r_true from empirical r distribution * (1 + delta) via importance resampling along sightlines
            s_homo_list, s_inhomo_list = [], []
            for mc in range(25):
                # Perturb true radial distance around r_obs by log-normal with Malmquist weight r^3 * (1 + delta)
                # Specifically, draw z_ln ~ N(0, (MAG*sig_arr)^2) and importance-weight or rejection-sample:
                # In forward selection, true galaxy at r_true has mu_true, observed mu_obs = mu_true + eps, and z_obs = z_true + u(r_true)/c.
                # Selection cuts on z_obs (0.01 <= z_obs <= 0.10, cz_obs < 19900) AND apparent flux/distance.
                # Under standard forward Malmquist (uniform + delta): p(r_true | d_obs) propto r_true^3 * (1 + delta(r_true)) * N(ln r_true | ln d_obs, (MAG*sig)^2)
                # Note r^2 dr = r^3 d(ln r).
                ln_shift = rng.normal(0.0, ci.MAG * sig_arr)
                # Evaluate 3-term inhomogeneous shift by resampling across 9 draws per galaxy? Faster: 9-point Gauss-Hermite!
                break
            # Exact 15-point Gauss-Hermite integration over ln(r_true / r_obs) ~ N(0, (MAG*sig)^2) for each galaxy!
            gh_x, gh_w = np.polynomial.hermite.hermgauss(15)
            gh_w = gh_w / np.sqrt(np.pi)
            # Weight at node k: exp(3 * eta_k) * (1 + delta(r_obs * exp(eta_k) * sg))
            # Note: evaluate delta at r_obs_kms * exp(eta) (where d_obs in km/s ~ cz_obs)
            w_homo_sum = np.zeros(len(t.ids))
            w_inhomo_sum = np.zeros(len(t.ids))
            y_homo_sum = np.zeros(len(t.ids))
            y_inhomo_sum = np.zeros(len(t.ids))
            y_homo_u0_sum = np.zeros(len(t.ids))
            y_inhomo_u0_sum = np.zeros(len(t.ids))
            for gx, gw in zip(gh_x, gh_w):
                eta = np.sqrt(2.0) * ci.MAG * sig_arr * gx  # ln(r_true / d_obs)
                r_kms = np.clip(cz_obs * np.exp(eta), 300.0, 29000.0)
                pos_k = sg * r_kms[:, None]
                # Interpolate delta_2mpp
                uk = (pos_k - pf.LOW) / pf.BIN
                bk = np.clip(np.floor(uk).astype(int), 0, pf.NODES - 2)
                fk = uk - bk
                dk = np.zeros(len(t.ids))
                ok_k = np.all((uk >= 0) & (uk <= pf.NODES - 1), axis=1) & (r_kms < 19900.0)
                for corner in np.ndindex(2, 2, 2):
                    c_arr = np.array(corner)
                    wk_c = np.prod(np.where(c_arr, fk, 1.0 - fk), axis=1)
                    dk += wk_c * delta_2mpp[bk[:, 0] + c_arr[0], bk[:, 1] + c_arr[1], bk[:, 2] + c_arr[2]]
                dk = np.where(ok_k, dk, 0.0)
                # True velocity at r_true is u(r_true)
                vel_k, ok_vk = pf.interpolate(c2m, pos_k)
                u_true_k = np.where(ok_vk, np.einsum("ij,ij->i", np.nan_to_num(vel_k), sg), u_map)
                y_k = sw.conv(t) * u_true_k + eta
                wh = gw * np.exp(3.0 * eta)
                wi = wh * np.maximum(0.05, 1.0 + dk)
                w_homo_sum += wh
                w_inhomo_sum += wi
                y_homo_sum += wh * y_k
                y_inhomo_sum += wi * y_k
                y_homo_u0_sum += wh * eta
                y_inhomo_u0_sum += wi * eta

            y_exp_homo = y_homo_sum / w_homo_sum
            y_exp_inhomo = y_inhomo_sum / w_inhomo_sum
            y_exp_homo_u0 = y_homo_u0_sum / w_homo_sum
            y_exp_inhomo_u0 = y_inhomo_u0_sum / w_inhomo_sum
            s_hm, _, _, _ = sw.gls((A @ y_exp_homo)[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            s_ih, _, _, _ = sw.gls((A @ y_exp_inhomo)[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            s_hm_vel_only, _, _, _ = sw.gls((A @ (y_exp_homo - y_exp_homo_u0))[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            s_ih_vel_only, _, _, _ = sw.gls((A @ (y_exp_inhomo - y_exp_inhomo_u0))[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            # Also test pure selection truncation at cz_obs < 19900 and z_obs >= 0.01 via 20 MC draws of true y + noise
            s_cut_list = []
            for mc in range(20):
                eps_mu = rng.normal(0.0, sig_arr)
                eps_v = rng.normal(0.0, 150.0, size=len(t.ids))
                cz_sim = t.cz + eps_v
                m_sim = (cz_sim / ci.C >= 0.01) & (cz_sim / ci.C <= 0.10) & (cz_sim < 19900.0)
                y_sim = sw.conv(t) * u_map + sw.conv(t) * eps_v - ci.MAG * eps_mu
                sc_mc, _, _, _ = sw.gls((A[:, m_sim] @ y_sim[m_sim])[sw.KEEP], (A[:, m_sim] @ (sw.conv(t)[m_sim] * u_map[m_sim]))[sw.KEEP][:, None], c32)
                s_cut_list.append(float(sc_mc[0]))
            malm_res[label] = {
                "mean_sigma_mu_mag": float(sig_arr.mean()),
                "s_expectation_homo_malmquist": float(s_hm[0]),
                "s_expectation_inhomo_malmquist_2mpp": float(s_ih[0]),
                "s_expectation_homo_vel_term_only": float(s_hm_vel_only[0]),
                "s_expectation_inhomo_vel_term_only": float(s_ih_vel_only[0]),
                "s_expectation_zcut_selection_mc20": [float(np.mean(s_cut_list)), float(np.std(s_cut_list) / np.sqrt(20))],
            }

        # 3) Redshift-conditioned (Kaiser) Malmquist (sigma_v = 150, 250 km/s) and radial selection-bias slope
        kaiser_res = {}
        for sig_v in (150.0, 250.0):
            wv_sum = np.zeros(len(t.ids))
            yv_sum = np.zeros(len(t.ids))
            yv_u0_sum = np.zeros(len(t.ids))
            for gx, gw in zip(gh_x, gh_w):
                ev = np.sqrt(2.0) * sig_v * gx
                r_kms = np.clip(cz_obs - u_map - ev, 300.0, 29000.0)
                pos_k = sg * r_kms[:, None]
                uk = (pos_k - pf.LOW) / pf.BIN
                bk = np.clip(np.floor(uk).astype(int), 0, pf.NODES - 2)
                fk = uk - bk
                dk = np.zeros(len(t.ids))
                ok_k = np.all((uk >= 0) & (uk <= pf.NODES - 1), axis=1) & (r_kms < 19900.0)
                for corner in np.ndindex(2, 2, 2):
                    c_arr = np.array(corner)
                    wk_c = np.prod(np.where(c_arr, fk, 1.0 - fk), axis=1)
                    dk += wk_c * delta_2mpp[bk[:, 0] + c_arr[0], bk[:, 1] + c_arr[1], bk[:, 2] + c_arr[2]]
                dk = np.where(ok_k, dk, 0.0)
                vel_k, ok_vk = pf.interpolate(c2m, pos_k)
                u_true_k = np.where(ok_vk, np.einsum("ij,ij->i", np.nan_to_num(vel_k), sg), u_map)
                y_vk = sw.conv(t) * (u_true_k + ev)
                y_vk0 = sw.conv(t) * ev
                wi = gw * np.maximum(0.05, 1.0 + dk)
                wv_sum += wi
                yv_sum += wi * y_vk
                yv_u0_sum += wi * y_vk0
            s_kv, _, _, _ = sw.gls((A @ (yv_sum / wv_sum))[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            s_kv0, _, _, _ = sw.gls((A @ ((yv_sum - yv_u0_sum) / wv_sum))[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            kaiser_res[f"sigma_v_{int(sig_v)}kms"] = {
                "s_expectation_total": float(s_kv[0]),
                "s_expectation_vel_only": float(s_kv0[0]),
            }

        sel_slope_res = {}
        r0_kms = 10000.0
        r_true_est = np.clip(cz_obs - u_map, 300.0, 29000.0)
        ln_r_ratio = np.log(r_true_est / r0_kms)
        for alpha_sel in (-0.2, 0.2, 0.43):
            y_sel = sw.conv(t) * u_map - ci.MAG * (alpha_sel * ln_r_ratio)
            s_sl, _, _, _ = sw.gls((A @ y_sel)[sw.KEEP], b_pred[sw.KEEP][:, None], c32)
            sel_slope_res[f"alpha_{alpha_sel:+.2f}_mag"] = float(s_sl[0])

    return {
        "sdss_mocks_2048": {
            "per_mock_gls_slope_obs_on_true_mean_sd": [float(slopes.mean()), float(slopes.std())],
            "per_mock_gls_slope_median_iqr": [float(np.median(slopes)), float(np.percentile(slopes, 75) - np.percentile(slopes, 25))],
            "ensemble_cross_over_true_var_32modes": float(num / den),
            "ensemble_cross_over_true_var_by_window": s_per_win,
        },
        "cf4_synthetic_smoothing": smooth_res,
        "cf4_synthetic_malmquist_and_selection": malm_res,
        "cf4_synthetic_kaiser_malmquist": kaiser_res,
        "cf4_synthetic_radial_selection_slope": sel_slope_res,
    }


def main():
    p, cov_ss, cov_st = _load_pantheon()
    cubes = {
        "2MPP_redshift": pf.load_text(sw.PV / "2MPP_redshift.txt"),
        "2MRS_redshift": pf.load_text(sw.PV / "2MRS_redshift.txt"),
    }
    with cr.use():
        H = old.r95._load_h03()
    res = {
        "schema": "htt.r159.p1_map_scale/1",
        "part1_common_sn_swap": part1_common_sn_swap(H, cubes, p, cov_ss, cov_st),
        "part2_pantheon_host_vs_group_z": part2_pantheon_host_vs_group_z(cubes, p, cov_ss, cov_st),
        "part3_unified_ablation": part3_unified_ablation(H, cubes, p, cov_ss, cov_st),
        "part4_mock_and_synthetic_injection": part4_mock_and_synthetic_injection(H, cubes),
    }
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("Wrote", OUT)
    print("Common SN count:", res["part1_common_sn_swap"]["n_defined_in_both_maps"])
    for k, v in res["part1_common_sn_swap"]["swap_table"]["2MPP_redshift"].items():
        print(" ", k, "s_only=", [round(x, 3) for x in v["s_only"]], "s_vext=", [round(x, 3) for x in v["s_with_vext"]])
    print("Host vs group z (dedup 454):", res["part2_pantheon_host_vs_group_z"]["dedup_454_cids"]["fits"])
    print("Manticore:", res["part3_unified_ablation"]["manticore_attenuation"])
    print("SDSS mock slope:", res["part4_mock_and_synthetic_injection"]["sdss_mocks_2048"])
    print("Malmquist:", res["part4_mock_and_synthetic_injection"]["cf4_synthetic_malmquist_and_selection"])


if __name__ == "__main__":
    main()
