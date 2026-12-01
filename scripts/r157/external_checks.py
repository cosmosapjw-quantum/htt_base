"""Independent distances and other reconstructions against the CF4 window results.

desi      DESI EDR Fundamental Plane distances (Said et al. 2025) without CF4 galaxies (A6)
pantheon  Pantheon+ z < 0.1 supernovae with the STAT+SYS covariance (A8)
clusters  Manticore-Local posterior clusters: 80 realizations of cluster velocities (A3)
cf4pp     CF4++ corrected grid on the V and E inputs, in-sample consistency (A4)

Model for a log distance ratio y = ln(dz/dH): free constant per redshift bin, velocity-map
prediction times s, and times q the CF4 residual pattern (dipole + STF of the E input after
the 2M++ map, linear in redshift between the four windows, flat outside).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.spatial import cKDTree

from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r157.sdss_mocks import CENTERS, comoving, unit

C, MAG, LN10 = ci.C, ci.MAG, np.log(10.0)
PANTHEON = Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110")


def to_sg(n):
    return ci.r104.to_galactic(n) @ ci.r104.galactic_to_supergalactic().T


def prediction(cube, n, cz):
    sg = to_sg(n)
    vel, ok = pf.interpolate(cube, sg * cz[:, None])
    return np.where(ok, (1 + cz / C) / cz * np.einsum("ij,ij->i", np.nan_to_num(vel), sg), np.nan)


def residual_pattern(H, cubes, sample):
    _, ok = sw.los(cubes["2MPP_redshift"], sample)
    t = sample.take(ok)
    A, cov, obs, _, _ = ci.windows(H, t)
    b = A @ (sw.conv(t) * sw.los(cubes["2MPP_redshift"], t)[0])
    return (obs - b).reshape(4, 9), obs.reshape(4, 9)


def pattern(H, coef, n, z):
    X = H.velocity_design(np.ones(len(n)), n)
    c = np.stack([np.interp(z, CENTERS, coef[:, k]) for k in range(9)], 1)
    c[:, 0] = 0.0
    return (X * c).sum(1)


def fit(y, cols, names, bins, cinv):
    B = np.eye(bins.max() + 1)[bins]
    B = B[:, B.sum(0) > 0]
    U = np.column_stack(cols + [B])
    F = U.T @ cinv(U)
    b = np.linalg.solve(F, U.T @ cinv(y))
    r = y - U @ b
    s = np.linalg.inv(F)
    return {n: [float(b[i]), float(np.sqrt(s[i, i]))] for i, n in enumerate(names)}, float(r @ cinv(r)), len(y) - U.shape[1]


def models(H, y, pred, pats, bins, cinv):
    out = {}
    base = fit(y, [], [], bins, cinv)
    out["constants_only_chi2"], out["dof"] = base[1], base[2]
    for nm, cols in {"map": {"s": pred}, **{f"pattern_{k}": {"q": v} for k, v in pats.items()},
                     **{f"map_and_pattern_{k}": {"s": pred, "q": v} for k, v in pats.items()}}.items():
        p, q, d = fit(y, list(cols.values()), list(cols), bins, cinv)
        out[nm] = {"parameters": p, "delta_chi2": base[1] - q}
    r = y - pred
    out["fixed_map_s1"] = {"delta_chi2": base[1] - fit(r, [], [], bins, cinv)[1],
                           "q_given_s1": {k: fit(r, [v], ["q"], bins, cinv)[0]["q"] for k, v in pats.items()}}
    return out


def desi(H, cubes, pats):
    d = pd.read_csv(ci.RAW / "DESI_FP_logdists_fiducial.txt", low_memory=False)
    n = unit(d.ra_1.to_numpy(float), d.dec_1.to_numpy(float))
    a = ci.edd("kallcf4")
    tree = cKDTree(unit(a.RA.to_numpy(), a.DE.to_numpy()))
    dist, i = tree.query(n)
    overlap = (np.degrees(dist) * 3600 < 10) & (np.abs(a.Vcmb.to_numpy()[i] - d.zcmb.to_numpy() * C) < 500)
    s_fp = np.isin(a.pgc.to_numpy()[i], ci.edd("ksdssfpdistvpub").pgc)
    q = d[overlap]
    out = {"n": len(d), "overlap_with_cf4": int(overlap.sum()), "overlap_with_sdss_fp": int((overlap & s_fp).sum())}
    # sign check on the overlap: CF4 modulus residual against DESI log ratio
    ok = overlap & a.DMfp.notna().to_numpy()[i]
    h = ci.hubble_modulus(d.zcmb[ok].to_numpy() * C)
    v = ci.vizier_members().set_index("pgc").reindex(a.pgc.to_numpy()[i[ok]]).fp.to_numpy()
    e = a.DMfp.to_numpy()[i[ok]]
    f = np.isfinite(v)
    ld = d.logdist[ok].to_numpy()[f]
    out["overlap_FP"] = {"n": int(f.sum()), "corr_desi_logdist_with_minus_edd_residual": float(np.corrcoef(ld, -(e - h)[f])[0, 1]),
                         "corr_desi_logdist_with_minus_vizier_residual": float(np.corrcoef(ld, -(v - h)[f])[0, 1]),
                         "slope_minus_edd_residual_over5_on_desi": float(np.polyfit(ld, -(e - h)[f] / 5, 1)[0]),
                         "slope_minus_vizier_residual_over5_on_desi": float(np.polyfit(ld, -(v - h)[f] / 5, 1)[0])}
    out["samples"] = {}
    z = d.zcmb_group.to_numpy()
    coma = (n @ unit(np.array([194.95]), np.array([27.98]))[0] > np.cos(np.deg2rad(8.0))) & (z * C > 4500) & (z * C < 9500)
    dense = np.array([len(x) for x in cKDTree(n * (z * C / 100)[:, None]).query_ball_point(n * (z * C / 100)[:, None], 10.0)])
    out["coma_region_8deg"] = int(coma.sum())
    out["galaxies_with_group_redshift_changed"] = int((np.abs(d.zcmb - d.zcmb_group) > 1e-6).sum())
    for nm, base in (("without_cf4", ~overlap), ("all", np.ones(len(d), bool)), ("without_cf4_without_coma", ~overlap & ~coma),
                     ("without_cf4_without_coma_low_density", ~overlap & ~coma & (dense <= 10))):
        for m, cube in cubes.items():
            p = prediction(cube, n, z * C)
            k = base & np.isfinite(p) & (z > 0.01)
            y = LN10 * d.logdist.to_numpy()[k]
            s2 = (LN10 * d.logdist_err.to_numpy()[k]) ** 2 + (250 * (1 + z[k]) / (C * z[k])) ** 2
            bins = ((z[k] * C) // 2000).astype(int)
            P = {a_: pattern(H, c, n[k], z[k]) for a_, c in pats.items()}
            r = models(H, y, p[k], P, bins, lambda x: x / (s2[:, None] if x.ndim > 1 else s2))
            r["n"] = int(k.sum())
            # sky-patch jackknife for the pattern amplitudes given s = 1
            import healpy as hp
            pix = hp.vec2pix(4, *n[k].T)
            up = np.unique(pix)
            jk = {a_: [] for a_ in P}
            js = []
            for u in up:
                w = pix != u
                ci_ = lambda x: x / (s2[w][:, None] if x.ndim > 1 else s2[w])
                js.append(fit(y[w], [p[k][w]], ["s"], bins[w], ci_)[0]["s"][0])
                for a_ in P:
                    jk[a_].append(fit((y - p[k])[w], [P[a_][w]], ["q"], bins[w], ci_)[0]["q"][0])
            J = len(up)
            sd = lambda x: float(np.sqrt((J - 1) / J * ((np.array(x) - np.mean(x)) ** 2).sum()))
            r["patch_jackknife"] = {"patches": J, "se_s": sd(js), "se_q_given_s1": {a_: sd(x) for a_, x in jk.items()}}
            out["samples"][f"{nm}|{m}"] = r
        # beyond the map edge: pattern only
        k = base & (z * C >= 19900) & (z <= 0.1)
        s2 = (LN10 * d.logdist_err.to_numpy()[k]) ** 2 + (250 * (1 + z[k]) / (C * z[k])) ** 2
        cinv = lambda x: x / (s2[:, None] if x.ndim > 1 else s2)
        out["samples"][f"{nm}|beyond_map"] = {"n": int(k.sum()), **{a_: fit(LN10 * d.logdist.to_numpy()[k], [pattern(H, c, n[k], z[k])], ["q"],
                                                                         ((z[k] * C) // 2000).astype(int), cinv)[0]["q"] for a_, c in pats.items()}}
    return out


def pantheon(H, cubes, pats):
    p = pd.read_csv(PANTHEON / "Pantheon+SH0ES.dat", sep=r"\s+")
    raw = np.loadtxt(PANTHEON / "Pantheon+SH0ES_STAT+SYS.cov")
    N = int(raw[0])
    cov = raw[1:].reshape(N, N)
    z = p.zCMB.to_numpy()
    n = unit(p.RA.to_numpy(), p.DEC.to_numpy())
    dl = (1 + p.zHEL.to_numpy()) * comoving(z)
    y = np.log(dl) - MAG * (p.m_b_corr.to_numpy())
    out = {"n_total": N, "vpec_column_used": False, "note": "zCMB without the released peculiar-velocity correction; covariance includes the release velocity term"}
    sel = (z > 0.01) & (z < 0.1) & (p.IS_CALIBRATOR.to_numpy() == 0)
    out["samples"] = {}
    for m, cube in cubes.items():
        pr = prediction(cube, n, z * C)
        k = np.flatnonzero(sel & np.isfinite(pr))
        fac = cho_factor(MAG ** 2 * cov[np.ix_(k, k)])
        bins = np.digitize(z[k], [0.02, 0.03, 0.045])
        P = {a_: pattern(H, c, n[k], z[k]) for a_, c in pats.items()}
        r = models(H, y[k], pr[k], P, bins, lambda x: cho_solve(fac, x))
        r.update(n=len(k), unique_sn=int(p.CID[k].nunique()))
        out["samples"][m] = r
    return out


def clusters(H, cubes, S):
    g = h5py.File(ci.RAW / "manticore_local_posterior_cluster_catalog.h5")["posterior"]
    rows = []
    for k in g:
        a = g[k].attrs
        if not bool(a["in_fiducial"]):
            continue
        vr, pos = g[k]["vr"][:], g[k]["positions"][:].astype(float) - 500.0
        rid = g[k]["realization_ids"][:]
        mean = pos.mean(0)
        rows.append({"id": k, "pos": mean, "r": float(np.linalg.norm(mean)), "rid": rid, "vr": vr, "strict": bool(a["in_strict"]),
                     "m": float(a["mean_m200_mass"])})
    h = 0.681
    n = np.array([r["pos"] / r["r"] for r in rows])
    rad = np.array([r["r"] for r in rows])
    vm, vs = np.array([r["vr"].mean() for r in rows]), np.array([r["vr"].std(ddof=1) for r in rows])
    zg = np.interp(rad * h * 100 / C, comoving(np.linspace(0, .12, 2000)), np.linspace(0, .12, 2000))
    cz = C * zg + vm * (1 + zg)
    out = {"clusters_fiducial": len(rows), "members_per_cluster_min_median": [int(min(len(r["vr"]) for r in rows)), float(np.median([len(r["vr"]) for r in rows]))],
           "radius_mpc": [float(rad.min()), float(rad.max())], "mean_vr_rms_kms": float(np.sqrt((vm ** 2).mean())), "posterior_sd_vr_median_kms": float(np.median(vs)),
           "maps": {}, "window": {}}
    for m, cube in cubes.items():
        pr = prediction(cube, n, cz)
        u = pr * cz / (1 + cz / C)
        ok = np.isfinite(u)
        w = 1 / vs[ok] ** 2
        U = np.column_stack((u[ok], np.ones(ok.sum())))
        F = U.T @ (U * w[:, None])
        b = np.linalg.solve(F, U.T @ (w * vm[ok]))
        out["maps"][m] = {"n": int(ok.sum()), "correlation": float(np.corrcoef(u[ok], vm[ok])[0, 1]), "slope_manticore_on_map": float(b[0]),
                          "offset_kms": float(b[1]), "rms_difference_kms": float(np.sqrt(((vm[ok] - u[ok]) ** 2).mean()))}
        if m == "2MPP_redshift":
            u2mpp, ok2 = u, ok
    # same 9-parameter window fit on cluster positions, per realization
    R = 80
    V = np.full((R, len(rows)), np.nan)
    for j, r in enumerate(rows):
        V[r["rid"], j] = r["vr"]
    full = np.isfinite(V).all(0)
    out["window"]["clusters_present_in_all_80"] = int(full.sum())
    X = H.velocity_design(np.ones(len(rows)), n)
    conv = (1 + cz / C) / cz
    for zc in (0.025, 0.04, 0.06):
        kk = full & np.isfinite(u2mpp)
        w = np.exp(-0.5 * ((cz / C - zc) / 0.012) ** 2) * kk
        F = X.T @ (X * w[:, None])
        A = np.linalg.solve(F, (X * w[:, None]).T)
        q = np.nan_to_num(V) * conv @ A.T
        mean, sd = q.mean(0), q.std(0, ddof=1)
        f2 = A @ np.where(kk, conv * np.nan_to_num(u2mpp), 0)
        S_ = np.cov(q[:, 1:].T)
        out["window"][str(zc)] = {"effective_clusters": float(w.sum() ** 2 / (w ** 2).sum()), "condition": float(np.linalg.cond(F)),
                                  "dipole_norm_manticore": float(np.linalg.norm(mean[1:4])), "dipole_norm_2mpp": float(np.linalg.norm(f2[1:4])),
                                  "stf_norm_manticore": float(np.linalg.norm(mean[4:])), "stf_norm_2mpp": float(np.linalg.norm(f2[4:])),
                                  "posterior_sd_norm_dipole": float(np.linalg.norm(sd[1:4])), "posterior_sd_norm_stf": float(np.linalg.norm(sd[4:])),
                                  "chi2_2mpp_in_manticore_posterior_8": float((f2 - mean)[1:] @ np.linalg.solve(S_, (f2 - mean)[1:])),
                                  "max_abs_dipole_stf_correlation": float(np.abs(np.corrcoef(q[:, 1:].T)[:3, 3:]).max())}
    # CF4 groups near clusters: observed ratio against cluster velocity
    cfm = {}
    for nm in ("V", "E"):
        s = S[nm]
        tree = cKDTree(s.n)
        pick = []
        for j in range(len(rows)):
            near = tree.query_ball_point(n[j], 2 * np.sin(0.5 * min(0.2, 2.0 / rad[j])))
            near = [i for i in near if abs(s.cz[i] - cz[j]) < 800]
            pick += [(i, j) for i in near]
        i, j = np.array(pick).T
        _, keep = np.unique(i, return_index=True)
        i, j = i[keep], j[keep]
        y = np.log(s.v[i] / ci.old.HREF) - MAG * (s.mu[i] - 25)
        sig2 = (MAG * s.emu[i]) ** 2 + (250 / s.cz[i]) ** 2
        # cluster distance replaces the redshift distance: ln(dz/dH) = cluster vr / cz at the group's redshift
        x = (1 + s.cz[i] / C) / s.cz[i] * vm[j]
        bins = (s.cz[i] // 2500).astype(int)
        p, q, d = fit(y, [x], ["slope"], bins, lambda t: t / (sig2[:, None] if t.ndim > 1 else sig2))
        F = ci.method_fractions(s.ids[i])[:, 0] > 0.5
        e = {"groups": len(i), "slope": p["slope"]}
        for lab, w in (("sdss_fp_groups", F), ("other_groups", ~F)):
            if w.sum() > 30:
                e[lab] = {"groups": int(w.sum()), "slope": fit(y[w], [x[w]], ["slope"], bins[w], lambda t: t / (sig2[w][:, None] if t.ndim > 1 else sig2[w]))[0]["slope"]}
        cfm[nm] = e
    out["cf4_groups_near_clusters"] = cfm
    return out


def cf4pp(H, S, vc):
    grid = np.load(ci.RAW / "new_CF4pp_mean_std_grids.npz")
    cube, std = grid["v_mean"], grid["vr_std"]
    out = {}
    for nm in ("V", "V_mu", "V_cz", "E"):
        s = S[nm]
        A, cov, obs, _, _ = ci.windows(H, s)
        pos = s.supergalactic() * (s.cz / 100.0)[:, None]
        vel, inside = cif.interpolate(cube, pos)
        u = np.where(inside, np.einsum("ij,ij->i", vel, s.supergalactic()), 0.0)
        sd = cif.interpolate(std[None], pos)[0][:, 0]
        b = A @ (sw.conv(s) * u)
        row = {"inside_fraction": float(inside.mean()), "los_rms_kms": float(np.sqrt((u ** 2).mean())), "mean_posterior_radial_sd_kms": float(sd.mean()), "windows": []}
        # bound: fully correlated posterior radial error inside each window is not available; independent-voxel term only
        tot = cov + (A * (sw.conv(s) * sd)) @ (A * (sw.conv(s) * sd)).T
        for w in range(4):
            e = {}
            for lab, idx in (("dipole", sw.DIP[3 * w:3 * w + 3]), ("stf", sw.STF[5 * w:5 * w + 5])):
                o, f = obs[idx], b[idx]
                e[lab] = {"observed_norm": float(np.linalg.norm(o)), "removed_fraction": float(1 - np.linalg.norm(o - f) / np.linalg.norm(o)),
                          "cosine": float(o @ f / np.linalg.norm(o) / np.linalg.norm(f)),
                          "chi2_before": sw.quad(obs, tot, idx), "chi2_after": sw.quad(obs - b, tot, idx), "dof": len(idx)}
            row["windows"].append(e)
        for lab, idx in (("stf_20", sw.STF), ("dipole_12", sw.DIP)):
            row[lab] = {"chi2_before": sw.quad(obs, tot, idx), "chi2_after": sw.quad(obs - b, tot, idx)}
        p, se, q, _ = sw.gls(obs[sw.KEEP], b[sw.KEEP][:, None], tot[np.ix_(sw.KEEP, sw.KEEP)])
        row["scale_fit"] = {"s": float(p[0]), "se": float(se[0]), "chi2": q, "dof": 31, "chi2_zero_field": sw.quad(obs, tot, sw.KEEP)}
        out[nm] = row
    # which SDSS sign the cubes follow: GLS slope of the observed ratio on the cube line of sight velocity
    from astropy.io import fits
    cubes = {"cf4pp": cube, "cf4": fits.getdata(ci.RAW / "CF4_new_128-z008_velocity.fits").astype(float) * cif.CF4_UNIT_KMS}
    out["slope_by_indicator"] = {}
    for nm in ("V", "E"):
        s = S[nm]
        F = ci.method_fractions(s.ids)
        y = np.log(s.v / ci.old.HREF) - MAG * (s.mu - 25)
        sig2 = (MAG * s.emu) ** 2 + (250 / s.cz) ** 2
        for c, cb in cubes.items():
            vel, inside = cif.interpolate(cb, s.supergalactic() * (s.cz / 100.0)[:, None])
            x = sw.conv(s) * np.einsum("ij,ij->i", vel, s.supergalactic())
            r = {}
            for k, lab in ((0, "SDSS_FP"), (1, "6dF_FP"), (3, "TF"), (4, "SN")):
                for lo, hi in ((3000, 15000), (15000, 30000)):
                    w = inside & (F[:, k] > 0.9) & (s.cz >= lo) & (s.cz < hi)
                    if w.sum() < 100:
                        continue
                    r[f"{lab}|{lo}-{hi}"] = {"n": int(w.sum()), "slope": fit(y[w], [x[w]], ["s"], (s.cz[w] // 2000).astype(int),
                                                                           lambda t: t / (sig2[w][:, None] if t.ndim > 1 else sig2[w]))[0]["s"]}
            out["slope_by_indicator"][f"{nm}|{c}"] = r
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--outdir", type=Path, required=True)
    a = p.parse_args(argv)
    H = ci.old.r95._load_h03()
    S = ci.variants()
    cubes = {m: pf.load_text(sw.PV / f"{m}.txt") for m in ("2MPP_redshift", "2MRS_redshift")}
    resE, obsE = residual_pattern(H, cubes, S["E"])
    resV, obsV = residual_pattern(H, cubes, S["V"])
    E = S["E"]
    noSN = E.take(ci.method_fractions(E.ids)[:, 4] < 0.01)
    resN, _ = residual_pattern(H, cubes, noSN)
    stf = lambda c: np.where(np.arange(9) >= 4, c, 0.0)
    pats = {"E_residual": resE, "V_residual": resV, "E_residual_stf_only": stf(resE), "V_residual_stf_only": stf(resV), "E_observed": obsE, "V_observed": obsV}
    for nm, sub, r in (("A6", "DESI_EDR_FP.json", desi(H, cubes, pats)),
                       ("A8", "PANTHEON_PLUS.json", pantheon(H, cubes, {**pats, "E_residual_without_SN": resN})),
                       ("A3", "MANTICORE_CLUSTERS.json", clusters(H, cubes, S)), ("A4", "CF4PP_CONSISTENCY.json", cf4pp(H, S, None))):
        (a.outdir / nm).mkdir(exist_ok=True)
        (a.outdir / nm / sub).write_text(json.dumps(r, indent=1) + "\n")
        print(nm, "written", flush=True)


if __name__ == "__main__":
    main()
