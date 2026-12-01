"""Stage 4B: P3 — Why STF chi2 increases at |b| > 30 deg (35.8 -> 44.4)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.linalg import svdvals

from scripts import cf4_release as cr
from scripts.r105 import coras_reduce
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r97 import cf4_genealogy_and_partial_id as r97
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P3_SKY_CUT_STF.json"
CORAS_DIR = Path("/mnt/extdrive/htt_downloads/htt_r158")
CORAS_JSON = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"


def _load_coras():
    runs = [CORAS_DIR / f"coras_{a}_{b}" for a, b in ((1, 64), (65, 128), (129, 192), (193, 256))]
    sites = np.loadtxt(runs[0] / "sites.tsv", dtype=[("id", "i8"), ("r", "f8"), ("th", "f8"), ("ph", "f8")])
    coras_ids = sites["id"]
    res_mat = np.asarray([
        coras_reduce.read_radial(d / f"residual_{s}.tsv", coras_ids)
        for d in runs for s in range(json.loads((d / "run.json").read_text())["first"], json.loads((d / "run.json").read_text())["last"] + 1)
    ], dtype=float)
    return {int(g): i for i, g in enumerate(coras_ids)}, res_mat


def _stf_basis_matrix():
    """Map the 5 H03 ICRS STF basis functions to Galactic Cartesian STF basis (xx-yy, xx+yy-2zz, xy, xz, yz)."""
    # Evaluate X_icrs on 50 random directions, rotate directions to Galactic, fit X_gal
    rng = np.random.default_rng(1)
    n_icrs = rng.normal(size=(50, 3))
    n_icrs /= np.linalg.norm(n_icrs, axis=1)[:, None]
    n_gal = ci.r104.to_galactic(n_icrs)
    H = old.r95._load_h03()
    S_icrs = H.velocity_design(np.ones(50), n_icrs)[:, 4:]
    S_gal = H.velocity_design(np.ones(50), n_gal)[:, 4:]
    # S_icrs @ v_icrs = S_gal @ v_gal -> v_gal = M @ v_icrs
    M = np.linalg.lstsq(S_gal, S_icrs, rcond=None)[0]
    return M


def main():
    cubes = {
        "2MPP_redshift": pf.load_text(sw.PV / "2MPP_redshift.txt"),
        "2MRS_redshift": pf.load_text(sw.PV / "2MRS_redshift.txt"),
    }
    vc_all = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    coras_map, coras_res = _load_coras()
    M_icrs_to_gal_stf = _stf_basis_matrix()
    rng = np.random.default_rng(15903)

    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        _, ok_all = sw.los(cubes["2MPP_redshift"], s_all)
        t_all = s_all.take(ok_all)
        b_gal = np.degrees(np.arcsin(t_all.galactic()[:, 2]))
        pos_all = np.array([coras_map[int(g)] for g in t_all.ids], dtype=np.int64)
        F_all = ci.method_fractions(t_all.ids)

        cuts = [
            ("|b|>0", np.ones(len(t_all.ids), dtype=bool)),
            ("|b|>10", np.abs(b_gal) >= 10.0),
            ("|b|>15", np.abs(b_gal) >= 15.0),
            ("|b|>20", np.abs(b_gal) >= 20.0),
            ("|b|>25", np.abs(b_gal) >= 25.0),
            ("|b|>30", np.abs(b_gal) >= 30.0),
            ("|b|>35", np.abs(b_gal) >= 35.0),
            ("|b|>40", np.abs(b_gal) >= 40.0),
            ("|b|<30", np.abs(b_gal) < 30.0),
            ("b>+30_NGC", b_gal >= 30.0),
            ("b<-30_SGC", b_gal <= -30.0),
        ]

        # Precompute 256 synthetic noise draws on the full 21,185 cohort (independent measurement noise + CORAS)
        sig_all = old.log_sigma(t_all.v, t_all.emu)
        eps_mc = rng.normal(0.0, 1.0, size=(256, len(t_all.ids))) * sig_all[None, :]
        # Total synthetic velocity+measurement residual per group = coras_res + eps_mc / conv
        syn_y = coras_res[:, pos_all] * sw.conv(t_all)[None, :] + eps_mc

        cut_res = {}
        syn_max_r158 = np.zeros(256)
        syn_max_matched = np.zeros(256)
        primary_cuts = ("|b|>0", "|b|>10", "|b|>20", "|b|>30")

        for label, mask in cuts:
            t = t_all.take(mask)
            pos = pos_all[mask]
            A, cov, obs, _, _ = ci.windows(H, t)
            draws = (coras_res[:, pos] * sw.conv(t)[None, :]) @ A.T
            vc_cut = np.cov(draws, rowvar=False, ddof=1)
            F_cut = F_all[mask]
            T_cut = A @ (-ci.MAG * F_cut)

            # Conditioning & dipole-STF canonical correlation per window
            X = H.velocity_design(np.ones(len(t.ids)), t.n)
            sig = old.log_sigma(t.v, t.emu)
            conds, max_dip_stf_corr = [], []
            for c in H.CENTERS:
                w = H.window(t.cz / ci.C, sig, c)
                F_win = X.T @ (X * w[:, None])
                conds.append(float(np.linalg.cond(F_win)))
                C_win = np.linalg.inv(F_win)
                sd = np.sqrt(np.diag(C_win))
                corr_win = C_win / np.outer(sd, sd)
                max_dip_stf_corr.append(float(np.max(np.abs(corr_win[1:4, 4:]))))

            # Synthetic distribution under the identical cut
            syn_cut = syn_y[:, mask] @ A.T  # (256, 36)
            S_r158 = (cov + vc_all)[np.ix_(sw.STF, sw.STF)]
            S_match = (cov + vc_cut)[np.ix_(sw.STF, sw.STF)]
            chi2_syn_r158 = np.einsum("ni,ij,nj->n", syn_cut[:, sw.STF], np.linalg.inv(S_r158), syn_cut[:, sw.STF])
            chi2_syn_match = np.einsum("ni,ij,nj->n", syn_cut[:, sw.STF], np.linalg.inv(S_match), syn_cut[:, sw.STF])
            if label in primary_cuts:
                syn_max_r158 = np.maximum(syn_max_r158, chi2_syn_r158)
                syn_max_matched = np.maximum(syn_max_matched, chi2_syn_match)

            entry = {
                "n": int(len(t.ids)),
                "method_shares_sum_w": F_cut.mean(0).tolist(),
                "window_conds": conds,
                "max_abs_dipole_stf_corr_by_window": max_dip_stf_corr,
                "trace_stf20_cov": float(np.trace(cov[np.ix_(sw.STF, sw.STF)])),
                "trace_stf20_vc_all": float(np.trace(vc_all[np.ix_(sw.STF, sw.STF)])),
                "trace_stf20_vc_cut": float(np.trace(vc_cut[np.ix_(sw.STF, sw.STF)])),
                "synthetic_stf20_distribution": {
                    "r158_vc_all_q50_q95_max": [float(np.median(chi2_syn_r158)), float(np.percentile(chi2_syn_r158, 95)), float(chi2_syn_r158.max())],
                    "matched_vc_cut_q50_q95_max": [float(np.median(chi2_syn_match)), float(np.percentile(chi2_syn_match, 95)), float(chi2_syn_match.max())],
                },
                "maps": {},
            }
            for mname in ("2MPP_redshift", "2MRS_redshift"):
                u, _ = sw.los(cubes[mname], t)
                b = A @ (sw.conv(t) * u)
                r = obs - b
                r_stf_gal = (r[sw.STF].reshape(4, 5) @ M_icrs_to_gal_stf.T)  # Galactic STF (xx-yy, xx+yy-2zz, xy, xz, yz)
                entry["maps"][mname] = {
                    "stf20_r158_vc_all": sw.quad(r, cov + vc_all, sw.STF),
                    "stf20_matched_vc_cut": sw.quad(r, cov + vc_cut, sw.STF),
                    "stf20_zp_0p02_vc_cut": sw.quad(r, cov + vc_cut + (0.02 ** 2) * T_cut @ T_cut.T, sw.STF),
                    "stf20_zp_0p05_vc_cut": sw.quad(r, cov + vc_cut + (0.05 ** 2) * T_cut @ T_cut.T, sw.STF),
                    "stf20_zp_0p10_vc_cut": sw.quad(r, cov + vc_cut + (0.10 ** 2) * T_cut @ T_cut.T, sw.STF),
                    "dipole12_matched_vc_cut": sw.quad(r, cov + vc_cut, sw.DIP),
                    "stf_per_window_vc_cut": [sw.quad(r, cov + vc_cut, sw.STF[5 * w:5 * w + 5]) for w in range(4)],
                    "galactic_stf_by_window": r_stf_gal.tolist(),
                    "syn_frac_ge_obs_matched": float(np.mean(chi2_syn_match >= sw.quad(r, cov + vc_cut, sw.STF))),
                }
            cut_res[label] = entry

        # Also check single indicators under |b|>0 vs |b|>30
        ind_cut = {}
        for nm in ("SDSS_FP", "TF", "6dF_FP", "non_SDSS"):
            sub = sw.single_method(s_all, nm)
            _, ok_s = sw.los(cubes["2MPP_redshift"], sub)
            ts = sub.take(ok_s)
            bs = np.degrees(np.arcsin(ts.galactic()[:, 2]))
            ind_cut[nm] = {}
            for clab, cm in (("|b|>0", np.ones(len(ts.ids), dtype=bool)), ("|b|>30", np.abs(bs) >= 30.0)):
                tc = ts.take(cm)
                if len(tc.ids) < 100:
                    continue
                pos_c = np.array([coras_map[int(g)] for g in tc.ids], dtype=np.int64)
                Ac, covc, obsc, _, _ = ci.windows(H, tc)
                vc_c = np.cov((coras_res[:, pos_c] * sw.conv(tc)[None, :]) @ Ac.T, rowvar=False, ddof=1)
                uc, _ = sw.los(cubes["2MPP_redshift"], tc)
                rc = obsc - Ac @ (sw.conv(tc) * uc)
                ind_cut[nm][clab] = {
                    "n": int(len(tc.ids)),
                    "stf20_vc_all": sw.quad(rc, covc + vc_all, sw.STF),
                    "stf20_vc_cut": sw.quad(rc, covc + vc_c, sw.STF),
                }

    out = {
        "schema": "htt.r159.p3_sky_cut_stf/1",
        "cuts": cut_res,
        "look_elsewhere_max_over_4_cuts": {
            "p_max_ge_44p39_r158": float(np.mean(syn_max_r158 >= cut_res["|b|>30"]["maps"]["2MPP_redshift"]["stf20_r158_vc_all"])),
            "p_max_ge_43p35_matched": float(np.mean(syn_max_matched >= cut_res["|b|>30"]["maps"]["2MPP_redshift"]["stf20_matched_vc_cut"])),
            "syn_max_q50_q95": [float(np.median(syn_max_matched)), float(np.percentile(syn_max_matched, 95))],
        },
        "single_indicator_absb30": ind_cut,
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("Wrote", OUT)
    for clab in ("|b|>0", "|b|>10", "|b|>20", "|b|>30", "|b|<30", "b>+30_NGC", "b<-30_SGC"):
        e = cut_res[clab]
        m = e["maps"]["2MPP_redshift"]
        print(f"  {clab} (n={e['n']}): vc_all={m['stf20_r158_vc_all']:.2f}, vc_cut={m['stf20_matched_vc_cut']:.2f}, zp0.05={m['stf20_zp_0p05_vc_cut']:.2f}, syn_p={m['syn_frac_ge_obs_matched']:.3f}, max_cond={max(e['window_conds']):.1f}")
    print("Look-elsewhere max over 4 cuts:", out["look_elsewhere_max_over_4_cuts"])
    print("Single indicator |b|>30:", ind_cut)


if __name__ == "__main__":
    main()
