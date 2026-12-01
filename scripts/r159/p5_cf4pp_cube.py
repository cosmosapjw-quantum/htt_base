"""Stage 4C: P5 — Causes of CF4++ velocity cube discrepancy (R157 s = 0.16 +- 0.04, outer negative dipole cosine)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from astropy.io import fits

from scripts import cf4_release as cr
from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P5_CF4PP_CUBE.json"
CORAS_JSON = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"


def _interp_any(field, x_sg, centre=63.5):
    u = np.asarray(x_sg, float) / cif.STEP + centre
    base = np.floor(u).astype(int)
    inside = np.all((base >= 0) & (base <= cif.N - 2), axis=1)
    b = np.clip(base, 0, cif.N - 2)
    f = u - b
    out = np.zeros((len(u), field.shape[0]))
    for corner in np.ndindex(2, 2, 2):
        c = np.array(corner)
        w = np.prod(np.where(c, f, 1 - f), axis=1)
        out += w[:, None] * field[:, b[:, 0] + c[0], b[:, 1] + c[1], b[:, 2] + c[2]].T
    return out, inside


def _nearest_voxel(field, x_sg):
    """Exact index formula from retrieve_CF4pp_grid_values.py: floor((x + 500) / (1000/128))."""
    idx = np.clip(np.floor((np.asarray(x_sg, float) + 500.0) / cif.STEP).astype(int), 0, cif.N - 1)
    return field[:, idx[:, 0], idx[:, 1], idx[:, 2]].T


def main():
    zpp = np.load(ci.RAW / "new_CF4pp_mean_std_grids.npz")
    v_mean = zpp["v_mean"].astype(float)
    vr_mean = zpp["vr_mean"].astype(float)
    vr_std = zpp["vr_std"].astype(float)
    d_mean = zpp["d_mean"].astype(float)
    cf4_vel = fits.getdata(ci.RAW / "CF4_new_128-z008_velocity.fits").astype(float) * cif.CF4_UNIT_KMS
    cf4_delta = fits.getdata(ci.RAW / "CF4_new_128-z008_delta.fits").astype(float)

    # 1) Self-consistency of new_CF4pp_mean_std_grids.npz: v_mean . r_hat == vr_mean under cell centre 63.5 vs 64.0
    self_check = {}
    for c_idx in (63.5, 64.0):
        ax = (np.arange(cif.N) - c_idx) * cif.STEP
        X, Y, Z = np.meshgrid(ax, ax, ax, indexing="ij")
        R = np.sqrt(X ** 2 + Y ** 2 + Z ** 2)
        m = R > 20.0
        vr_calc = (v_mean[0] * X + v_mean[1] * Y + v_mean[2] * Z) / np.where(R > 0, R, 1.0)
        # Also test transposed axes
        vr_calc_zyx = (v_mean[0] * Z + v_mean[1] * Y + v_mean[2] * X) / np.where(R > 0, R, 1.0)
        self_check[f"centre_{c_idx}"] = {
            "max_abs_vr_direct": float(np.max(np.abs(vr_calc[m] - vr_mean[m]))),
            "rms_vr_direct": float(np.sqrt(np.mean((vr_calc[m] - vr_mean[m]) ** 2))),
            "rms_vr_zyx": float(np.sqrt(np.mean((vr_calc_zyx[m] - vr_mean[m]) ** 2))),
        }

    # Radial shells of v_mean, vr_std, and Wiener damping factor proxy
    ax = (np.arange(cif.N) - 63.5) * cif.STEP
    X, Y, Z = np.meshgrid(ax, ax, ax, indexing="ij")
    R = np.sqrt(X ** 2 + Y ** 2 + Z ** 2)
    shells = []
    # Also check North (Dec > 0) vs South (Dec < 0) in outer shells!
    rot = ci.r104.galactic_to_supergalactic()
    # Convert SG grid unit vector -> ICRS Z (sin Dec)
    from scripts.r108 import frame_cf4_joint as fj
    Mg = fj.icrs_to_gal_matrix()  # v_gal = Mg @ v_icrs -> v_sg = rot @ Mg @ v_icrs -> v_icrs = Mg.T @ rot.T @ v_sg
    sg_to_icrs = Mg.T @ rot.T
    z_icrs_grid = sg_to_icrs[2, 0] * X + sg_to_icrs[2, 1] * Y + sg_to_icrs[2, 2] * Z
    sin_dec = z_icrs_grid / np.where(R > 0, R, 1.0)

    for a, b in ((0, 50), (50, 100), (100, 150), (150, 200), (200, 250), (250, 300)):
        m = (R >= a) & (R < b)
        mn = m & (sin_dec > 0)
        ms = m & (sin_dec <= 0)
        shells.append({
            "r_mpch": [a, b],
            "vr_mean_kms": float(vr_mean[m].mean()),
            "vr_mean_Dec_gt_0": float(vr_mean[mn].mean()),
            "vr_mean_Dec_lt_0": float(vr_mean[ms].mean()),
            "vr_rms_kms": float(np.sqrt(np.mean(vr_mean[m] ** 2))),
            "vr_std_mean_kms": float(vr_std[m].mean()),
            "vr_std_Dec_gt_0": float(vr_std[mn].mean()),
            "vr_std_Dec_lt_0": float(vr_std[ms].mean()),
            "v_3d_norm_rms": float(np.sqrt(np.mean(np.sum(v_mean[:, m] ** 2, axis=0)))),
        })

    # 2) Project onto EDD 35,932 / 21,185 groups under position & Wiener variants
    c2m = pf.load_text(sw.PV / "2MPP_redshift.txt")
    vc = np.asarray(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        u2mpp, ok_pvh = sw.los(c2m, s_all)
        sg = s_all.supergalactic()
        sci, *_ = old._load_r30_and_bridge()
        r_com, g, *_ = sci.background(s_all.cz / ci.C, 64)
        g0 = float(sci.background(np.array([0.0]), 64)[1][0])
        growth = g / g0
        r_com_h = r_com * ci.r104.H_LITTLE  # Mpc/h

        # Real-space distance estimate from DMzp (for low-error subset emu < 0.20, e.g. SN/multi)
        d_mod_h = np.exp(ci.MAG * (s_all.mu - 25.0)) * 0.746  # Mpc/h (H0=74.6)

        # Iterative real-space position r_real: solve r = cz/100 - vr(r*sg)/100 (3 iterations)
        r_iter = s_all.cz / 100.0
        for _ in range(4):
            v_it, _ = _interp_any(v_mean, sg * r_iter[:, None], centre=63.5)
            vr_it = np.einsum("ij,ij->i", v_it, sg)
            r_iter = np.clip((s_all.cz - vr_it) / 100.0, 5.0, 450.0)

        A_full, cov_full, obs_full, _, _ = ci.windows(H, s_all)
        A_sub, cov_sub, obs_sub, _, _ = ci.windows(H, s_all.take(ok_pvh))

        pos_variants = {
            "redshift_cz_over_100": sg * (s_all.cz / 100.0)[:, None],
            "comoving_chi_h": sg * r_com_h[:, None],
            "iterative_real_space_cz_minus_vr": sg * r_iter[:, None],
            "nearest_voxel_cz_over_100": sg * (s_all.cz / 100.0)[:, None],
        }
        proj_res = {}
        for pname, pos in pos_variants.items():
            if pname == "nearest_voxel_cz_over_100":
                vel = _nearest_voxel(v_mean, pos)
                vsd = _nearest_voxel(vr_std[None], pos)[:, 0]
            else:
                vel, _ = _interp_any(v_mean, pos, centre=63.5)
                vsd = _interp_any(vr_std[None], pos, centre=63.5)[0][:, 0]
            u_pp = np.einsum("ij,ij->i", vel, sg)
            # Also check Wiener-corrected radial velocity (assuming prior 1D dispersion sigma_prior = 320 km/s -> W = 1 - vsd^2/320^2)
            w_wiener = np.clip(1.0 - (vsd / 320.0) ** 2, 0.15, 1.0)
            u_dewiener = u_pp / w_wiener
            for gname, fac in (("no_growth", np.ones_like(growth)), ("with_growth", growth), ("dewiener_no_growth", 1.0 / w_wiener)):
                u_eff = u_pp * fac
                b_full = A_full @ (sw.conv(s_all) * u_eff)
                b_sub = A_sub @ (sw.conv(s_all.take(ok_pvh)) * u_eff[ok_pvh])
                sc_full = sw.gls(obs_full[sw.KEEP], b_full[sw.KEEP][:, None], cov_full[np.ix_(sw.KEEP, sw.KEEP)])
                sc_sub = sw.gls(obs_sub[sw.KEEP], b_sub[sw.KEEP][:, None], (cov_sub + vc)[np.ix_(sw.KEEP, sw.KEEP)])
                dip_cos = [float(obs_full[sw.DIP[3 * w:3 * w + 3]] @ b_full[sw.DIP[3 * w:3 * w + 3]] /
                                 (np.linalg.norm(obs_full[sw.DIP[3 * w:3 * w + 3]]) * np.linalg.norm(b_full[sw.DIP[3 * w:3 * w + 3]])))
                           for w in range(4)]
                stf_cos = [float(obs_full[sw.STF[5 * w:5 * w + 5]] @ b_full[sw.STF[5 * w:5 * w + 5]] /
                                 (np.linalg.norm(obs_full[sw.STF[5 * w:5 * w + 5]]) * np.linalg.norm(b_full[sw.STF[5 * w:5 * w + 5]])))
                           for w in range(4)]
                # Inner 2 windows (0.025, 0.04) only scale fit!
                idx_in = np.r_[sw.DIP[:6], sw.STF[:10]]
                sc_in = sw.gls(obs_sub[idx_in], b_sub[idx_in][:, None], (cov_sub + vc)[np.ix_(idx_in, idx_in)])
                proj_res[f"{pname}|{gname}"] = {
                    "full_n35932_s": [float(sc_full[0][0]), float(sc_full[1][0])],
                    "sub_n21185_s": [float(sc_sub[0][0]), float(sc_sub[1][0])],
                    "sub_inner2win_s": [float(sc_in[0][0]), float(sc_in[1][0])],
                    "dipole_cos_by_win": dip_cos,
                    "stf_cos_by_win": stf_cos,
                    "los_corr_with_2MPP_on_21185": float(np.corrcoef(u_eff[ok_pvh], u2mpp[ok_pvh])[0, 1]),
                }

        # Check low-error groups (e.g. SN/multi, emu < 0.25) at DM distance vs redshift distance
        low_e = (s_all.emu < 0.25) & (s_all.cz > 1500) & (s_all.cz < 20000)
        u_at_cz = np.einsum("ij,ij->i", _interp_any(v_mean, sg * (s_all.cz / 100.0)[:, None])[0], sg)
        u_at_dm = np.einsum("ij,ij->i", _interp_any(v_mean, sg * d_mod_h[:, None])[0], sg)
        y_low = np.log(s_all.v[low_e] / ci.old.HREF) - ci.MAG * (s_all.mu[low_e] - 25.0)
        sig2_low = (ci.MAG * s_all.emu[low_e]) ** 2 + (250.0 / s_all.cz[low_e]) ** 2
        w_low = 1.0 / sig2_low
        conv_low = sw.conv(s_all)[low_e]
        s_at_cz = float(np.sum(w_low * y_low * (conv_low * u_at_cz[low_e])) / np.sum(w_low * (conv_low * u_at_cz[low_e]) ** 2))
        s_at_dm = float(np.sum(w_low * y_low * (conv_low * u_at_dm[low_e])) / np.sum(w_low * (conv_low * u_at_dm[low_e]) ** 2))

    out = {
        "schema": "htt.r159.p5_cf4pp_cube/1",
        "in_sample_note": "CF4 and CF4++ cubes are reconstructed from CF4(++) distances and are NOT independent tests.",
        "cf4pp_grid_self_consistency": self_check,
        "cf4pp_radial_shells": shells,
        "position_and_wiener_variants": proj_res,
        "low_error_groups_emu_lt_0p25": {
            "n": int(low_e.sum()),
            "corr_with_2MPP_at_cz": float(np.corrcoef(u_at_cz[low_e & ok_pvh], u2mpp[low_e & ok_pvh])[0, 1]),
            "corr_with_2MPP_at_DM": float(np.corrcoef(u_at_dm[low_e & ok_pvh], u2mpp[low_e & ok_pvh])[0, 1]),
            "slope_y_on_cf4pp_at_cz": s_at_cz,
            "slope_y_on_cf4pp_at_DM": s_at_dm,
        },
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("Wrote", OUT)
    print("Self check:", self_check)
    print("Shells:", shells)
    print("Key variants:")
    for k in ("redshift_cz_over_100|no_growth", "iterative_real_space_cz_minus_vr|no_growth", "redshift_cz_over_100|dewiener_no_growth"):
        print(" ", k, proj_res[k])
    print("Low error:", out["low_error_groups_emu_lt_0p25"])


if __name__ == "__main__":
    main()
