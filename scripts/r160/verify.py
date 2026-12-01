"""Independent checks of the two R159 audits and the corrected R157/R158 numbers."""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.spatial import cKDTree

from scripts import cf4_release as cr
from scripts.r103 import manticore_cf4_pv as pv
from scripts.r105 import coras_reduce
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r157.sdss_mocks import comoving, unit
from scripts.r98 import cf4_p1 as old

C, MAG = ci.C, ci.MAG
WORK = Path("/mnt/extdrive/htt_downloads/htt_r158")
RUNS = [WORK / f"coras_{a}_{b}" for a, b in ((1, 64), (65, 128), (129, 192), (193, 256))]
KEEP, DIP, STF = sw.KEEP, sw.DIP, sw.STF


class Coras:
    """256 CORAS residual line-of-sight velocities, projected with the weights of any subsample."""

    def __init__(self):
        sites = np.loadtxt(RUNS[0] / "sites.tsv", dtype=[("id", "i8"), ("r", "f8"), ("t", "f8"), ("p", "f8")])
        self.ids = sites["id"]
        self.mean = coras_reduce.read_radial(RUNS[0] / "mean.tsv", self.ids)
        self.res = np.array([coras_reduce.read_radial(d / f"residual_{s}.tsv", self.ids) for d, (a, b) in
                             zip(RUNS, ((1, 64), (65, 128), (129, 192), (193, 256))) for s in range(a, b + 1)])
        self.sci = old._load_r30_and_bridge()[0]
        self.g0 = float(self.sci.background(np.array([0.]), 64)[1][0])

    def project(self, s, B):
        k = np.searchsorted(self.ids, s.ids)
        if not np.array_equal(self.ids[k], s.ids):
            raise ValueError("group outside the CORAS sites")
        g = pv.velocity_growth_ratio(self.sci.background(s.cz / C, 64)[1], self.g0)
        M = B * g
        return np.cov((self.res[:, k] @ M.T).T), M @ self.mean[k]


def responses(s):
    """d ln(distance ratio)/du at fixed observed redshift for the R99 observable types, per km/s."""
    z = s.cz / C
    e = np.sqrt(0.3121 * (1 + z) ** 3 + 0.6879)
    com = (1 + z) / (e * comoving(z)) / C
    q0 = 0.5 * 0.27 - 0.73
    f, fp = ci.curvature(z), 0.5 * (1 - q0) - (1 - q0 - 3 * q0 ** 2 + 1) * z / 3
    return {"recorded_(1+v/c)/v": sw.conv(s), "comoving_FP": com, "bolometric_flux": com - 1 / C, "no_flux_Doppler": com + 1 / C,
            "audit_A_(1+z)(1/z+f'/f)/c": (1 + z) * (1 / z + fp / f) / C}


def stat(r, cov):
    return {"stf_20": sw.quad(r, cov, STF), "dipole_12": sw.quad(r, cov, DIP), "both_32": sw.quad(r, cov, KEEP)}


def scale(obs, b, cov):
    p, se, q, _ = sw.gls(obs[KEEP], b[KEEP][:, None], cov[np.ix_(KEEP, KEEP)])
    return {"s": float(p[0]), "se": float(se[0]), "chi2_31": q}


def prepared(H, s, cube, coras, u=None):
    if u is None:
        u, ok = sw.los(cube, s)
        s, u = s.take(ok), u[ok]
    A, cov, obs, y, sig = ci.windows(H, s)
    vc, cm = coras.project(s, A * sw.conv(s))
    return s, u, A, cov, obs, y, sig, vc, cm


def object_level(s, u, K, y, sig, edges=(0.02, 0.03, 0.045)):
    """One scale, constants per redshift bin, diagonal errors; then split by the 36 window modes."""
    b = np.digitize(s.cz / C, edges)
    B = np.eye(len(edges) + 1)[b]
    B = B[:, B.sum(0) > 0]
    w = 1 / sig
    X = np.column_stack((K * u, B)) * w[:, None]
    yy = y * w
    F = X.T @ X
    p = np.linalg.solve(F, X.T @ yy)
    return float(p[0]), float(np.sqrt(np.linalg.inv(F)[0, 0]))


def projected_split(s, u, A, y, sig):
    """Scale in the span of the 32 dipole/STF window modes and in its complement (diagonal errors)."""
    b = np.digitize(s.cz / C, (0.02, 0.03, 0.045))
    B = np.eye(4)[b]
    B = B[:, B.sum(0) > 0]
    w = 1 / sig
    Q0 = np.linalg.qr(B * w[:, None])[0]
    res = lambda v: v - Q0 @ (Q0.T @ v)
    x, yy = res(sw.conv(s) * u * w), res(y * w)
    M = res((A[KEEP] * sig).T)                     # coefficient = A y = (A sig)(y / sig)
    Q = np.linalg.qr(M)[0]
    xs, ys = Q.T @ x, Q.T @ yy
    xp, yp = x - Q @ xs, yy - Q @ ys
    g = lambda a, c: (float(a @ c / (a @ a)), float((a @ a) ** -0.5))
    return {"direct": g(x, yy), "in_window_modes": g(xs, ys), "complement": g(xp, yp), "information_fraction_in_modes": float(xs @ xs / (x @ x))}


def zero_point_vs_flow(s, A, obs, b, tot):
    """Residual dipole explained by an angular zero-point dipole, a uniform flow, or a scale change (3, 3, 1 parameters)."""
    r = obs - b
    n = s.n
    cols = {"zero_point_dipole": A @ (-MAG * n), "uniform_flow": A @ (sw.conv(s)[:, None] * n), "scale": b[:, None]}
    ci_ = np.linalg.inv(tot[np.ix_(KEEP, KEEP)])
    d = {"both_32": float(r[KEEP] @ ci_ @ r[KEEP])}
    for k, U in {**cols, "scale_and_flow": np.column_stack((cols["scale"], cols["uniform_flow"])), "scale_and_zero_point": np.column_stack((cols["scale"], cols["zero_point_dipole"]))}.items():
        U = U[KEEP]
        F = U.T @ ci_ @ U
        p = np.linalg.solve(F, U.T @ ci_ @ r[KEEP])
        rr = r[KEEP] - U @ p
        e = {"parameters": p.tolist(), "se": np.sqrt(np.diag(np.linalg.inv(F))).tolist(), "chi2_after": float(rr @ ci_ @ rr), "n_parameters": U.shape[1]}
        if k in ("zero_point_dipole", "uniform_flow"):
            g = ci.r104.to_galactic(p[None, :])[0]
            e["amplitude"] = float(np.linalg.norm(p))
            e["galactic_l_b"] = [float(np.degrees(np.arctan2(g[1], g[0])) % 360), float(np.degrees(np.arcsin(g[2] / np.linalg.norm(g))))]
        d[k] = e
    return d


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    out = {"schema": "htt.r160.verify/1"}
    cubes = {m: pf.load_text(sw.PV / f"{m}.txt") for m in ("2MPP_redshift", "2MRS_redshift")}
    coras = Coras()
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s0 = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        vc_all = np.array(json.loads((old.ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json").read_text())["configs"][0]["sample_covariance_36x36"])
        b_ = np.degrees(np.arcsin(s0.galactic()[:, 2]))
        samples = {"all": s0, **{k: sw.single_method(s0, k) for k in ("SDSS_FP", "6dF_FP", "TF", "SN", "non_SDSS")},
                   **{f"|b|>{c}": s0.take(np.abs(b_) >= c) for c in (10, 20, 30)}}
        a_ = cr.table("kallcf4")
        # FP and SN members together (audit B sample)
        ins, in6 = ci.galaxy_survey_flags(a_.pgc)
        fr = pd.concat([pd.DataFrame({"g": a_["1PGC"][a_[c].notna()], "x": (a_[c] * a_[e] ** -2.0)[a_[c].notna()], "w": (a_[e] ** -2.0)[a_[c].notna()]})
                        for c, e in (("DMfp", "eDMfp"), ("DMsnIa", "eDMsn1"))]).groupby("g").sum()
        k = np.isin(s0.ids, fr.index[fr.w > 0])
        q = s0.take(k)
        samples["FP_and_SN"] = replace(q, mu=(fr.x / fr.w).loc[q.ids].to_numpy(), emu=(fr.w ** -0.5).loc[q.ids].to_numpy())
        tf = samples["TF"]
        dec = np.degrees(np.arcsin(tf.n[:, 2]))
        samples["TF_north"], samples["TF_south"] = tf.take(dec > 0), tf.take(dec <= 0)
        d0 = np.degrees(np.arcsin(s0.n[:, 2]))
        samples["all_Dec<0"], samples["all_Dec>0"] = s0.take(d0 <= 0), s0.take(d0 > 0)
        out["samples"] = {}
        for nm, s in samples.items():
            row = {}
            for m, cube in cubes.items():
                t, u, A, cov, obs, y, sig, vc, cm = prepared(H, s, cube, coras)
                b = A @ (sw.conv(t) * u)
                e = {"n": len(t.ids), "recorded_covariance": stat(obs - b, cov + vc_all), "matched_covariance": stat(obs - b, cov + vc),
                     "trace_matched": float(np.trace(vc)), "condition_window_max": float(max(np.linalg.cond(H.velocity_design(np.ones(len(t.ids)), t.n) * np.sqrt(H.window(t.cz / C, sig, c))[:, None]) for c in H.CENTERS)),
                     "scale_matched": scale(obs, b, cov + vc), "object_level_4_constants": object_level(t, u, sw.conv(t), y, sig)}
                F = ci.method_fractions(t.ids)
                T = A @ (-MAG * F)
                e["zero_points_matched"] = {str(pr): stat(obs - b, cov + vc + pr ** 2 * T @ T.T) for pr in (0.02, 0.05)}
                # same size of prior on an unrelated pattern set: random zero points per sky octant-like classes
                if m == "2MPP_redshift":
                    e["residual_dipole_models"] = zero_point_vs_flow(t, A, obs, b, cov + vc)
                    e["projected_split"] = projected_split(t, u, A, y, sig)
                    if nm == "all":
                        e["responses"] = {}
                        for kn, K in responses(t).items():
                            bb = A @ (K * u)
                            e["responses"][kn] = {"mean_ratio_to_recorded": float(np.mean(K / sw.conv(t))), **stat(obs - bb, cov + vc), **scale(obs, bb, cov + vc)}
                        K = responses(t)
                        fp = F[:, :3].sum(1)
                        mix = K["comoving_FP"] * fp + K["bolometric_flux"] * (1 - fp)
                        bb = A @ (mix * u)
                        e["responses"]["FP_comoving_else_flux"] = {**stat(obs - bb, cov + vc), **scale(obs, bb, cov + vc)}
                        e["coras_mean_removed"] = stat(obs - cm, cov + vc)
                        # support of the map in every window
                        Xs = old.tomography(H, s.n, s.cz, s.v, s.mu, s.emu)
                        sg = Xs[2]
                        okm = np.isin(s.ids, t.ids)
                        e["inverse_variance_weight_outside_map"] = [float(1 - H.window(s.cz / C, sg, c)[okm].sum() / H.window(s.cz / C, sg, c).sum()) for c in H.CENTERS]
                row[m] = e
            out["samples"][nm] = row
            r = row["2MPP_redshift"]
            print(nm, r["n"], {k: round(x, 2) for k, x in r["matched_covariance"].items()}, r["scale_matched"]["s"], r["object_level_4_constants"], flush=True)
        # selection / calibration covariance of R98 and its amplitude dependence
        t, u, A, cov, obs, y, sig, vc, cm = prepared(H, s0, cubes["2MPP_redshift"], coras)
        b = A @ (sw.conv(t) * u)
        t3 = old.r97._parse_complete_table3_for_selected(t.ids)
        W = old.magnitude_weights(t3)
        f = old.r97.cf4_p0b.profile_method_offsets(t3["dm_vals_6"], t3["e_vals_6"])
        cal = np.full((7, 7), 0.087 ** 2)
        cal[1:6, 1:6] += f["cov_working_mag2"][1:, 1:]
        cal[6, 6] += 0.25
        T7 = -MAG * A @ W
        Ccal = T7 @ cal @ T7.T
        pos = (cz > 0) & (v > 0)
        z = cz / C
        full = ci.Sample(ids, n, mu, emu, cz, v)
        base = np.isin(ids, t.ids)
        cut = []
        for extra in (z < 0.01, (z > 0.0663) & (z <= 0.10), z > 0.10):
            mm = base | (pos & extra)
            x = full.take(mm)
            cut.append(ci.windows(H, x)[2] - obs)
        tilt = []
        for k in range(7):
            w = W[:, k] / sig ** 2
            if w.sum() > 0:
                mb = (w * t.mu).sum() / w.sum()
                sd = np.sqrt((w * (t.mu - mb) ** 2).sum() / w.sum())
                tilt.append(A @ (W[:, k] * (t.mu - mb) / max(sd, 1e-3)))
        tilt = np.array(tilt).T
        base_cov = cov + vc
        lad = {"measurement_plus_matched_coras": stat(obs - b, base_cov), "plus_calibration": stat(obs - b, base_cov + Ccal)}
        for nm2, cols in (("boundary_low_z", [0]), ("boundary_map_edge_to_0p10", [1]), ("boundary_above_0p10", [2])):
            J = np.array([cut[i] for i in cols]).T
            lad[f"plus_{nm2}_unit_amplitude"] = stat(obs - b, base_cov + J @ J.T)
        for amp in (0.01, 0.02, 0.05, 0.1):
            lad[f"plus_depth_tilt_{amp}_mag_natural_log_units"] = stat(obs - b, base_cov + (MAG * amp) ** 2 * tilt @ tilt.T)
            lad[f"plus_depth_tilt_{amp}_mag_without_MAG_factor"] = stat(obs - b, base_cov + amp ** 2 * tilt @ tilt.T)
        out["covariance_additions"] = {"ladder": lad, "trace_calibration": float(np.trace(Ccal)), "boundary_shift_norms": [float(np.linalg.norm(c)) for c in cut]}
        # same-galaxy optical and WISE baryonic Tully-Fisher moduli
        bt = ci.edd("kcf4btfdistances")
        w = (bt.DM_riz > 0) & (bt.DM_W1 > 0) & (bt.v3k > 3000)
        d = (bt.DM_riz - bt.DM_W1)[w].to_numpy()
        racol = [c for c in bt.columns if c.lower() in ("ra", "raj", "dej", "de", "dec")]
        g = cr.table("kallcf4").set_index("pgc")
        nn = unit(g.RA.reindex(bt.pgc[w]).to_numpy(), g.DE.reindex(bt.pgc[w]).to_numpy())
        ok = np.isfinite(nn).all(1) & np.isfinite(d)
        X = np.column_stack((np.ones(ok.sum()), nn[ok]))
        co, *_ = np.linalg.lstsq(X, d[ok], rcond=None)
        rs = d[ok] - X @ co
        se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * rs.var())
        out["same_galaxy_optical_minus_W1"] = {"n": int(ok.sum()), "coefficients_mag_const_xyz": co.tolist(), "se": se.tolist(),
                                              "dipole_chi2_3": float(co[1:] @ np.linalg.solve(np.linalg.inv(X.T @ X)[1:, 1:] * rs.var(), co[1:]))}
        # VizieR group redshift: cz replaced by c times dimensionless comoving distance
        ov = np.array(old.__dict__["__builtins__"] is None)
    vid, _, _, vcz, *_ = old.catalog()
    gg = cr.groups().set_index("pgc")
    k = np.isin(vid, gg.index)
    V, E = vcz[k], gg.Vcmb.loc[vid[k]].to_numpy(float)
    sel = (np.abs(V - E) > 5) & (E > 3000)
    nm_ = cr.table("kallcf4").groupby("1PGC").size().reindex(vid[k]).to_numpy()
    nest = ci.edd("kcf4fpgroup").set_index("pgc").Nest.reindex(vid[k]).to_numpy()
    zz = np.linspace(0, 0.12, 4001)
    rows = {}
    for om in np.arange(0.24, 0.36, 0.005):
        ee = np.sqrt(om * (1 + zz) ** 3 + 1 - om)
        dc = np.concatenate(([0], np.cumsum(0.5 * (1 / ee[1:] + 1 / ee[:-1]) * np.diff(zz)))) * C
        r = V[sel] - np.interp(E[sel] / C, zz, dc)
        one = nm_[sel] == 1
        rows[f"{om:.3f}"] = [float(np.mean(np.abs(r) <= 2)), float(np.mean(np.abs(r[one]) <= 2)), float(np.median(np.abs(r)))]
    best = max(rows, key=lambda x: rows[x][0])
    sd = ci.edd("ksdssfpdistvpub").groupby("1PGC").agg(gz=("gczcmb", "median"), gal=("czcmb", "median"), m=("pgc", "size"))
    out["vizier_group_redshift"] = {"affected": int(sel.sum()), "comoving_fit_fraction_within_2kms_(all,single_member)_median_abs": rows, "best_Omega_m": best,
                                    "affected_by_Nest0_fp": [int((sel & (nest == 0)).sum()), int(((nest == 0)).sum())], "affected_not_in_kcf4fpgroup_Nest0": int((sel & ~(nest == 0)).sum())}
    om = float(best)
    ee = np.sqrt(om * (1 + zz) ** 3 + 1 - om)
    dc = np.concatenate(([0], np.cumsum(0.5 * (1 / ee[1:] + 1 / ee[:-1]) * np.diff(zz)))) * C
    for lab in ("gz", "gal"):
        x = sd[lab].reindex(vid[k][sel]).to_numpy()
        h = np.isfinite(x)
        r = V[sel][h] - np.interp(x[h] / C, zz, dc)
        out["vizier_group_redshift"][f"input_{lab}_fraction_within_2kms"] = [int(h.sum()), float(np.mean(np.abs(r) <= 2))]
    mm = cr.table("kallcf4").groupby("1PGC").Vcmb.mean().reindex(vid[k][sel]).to_numpy()
    r = V[sel] - np.interp(mm / C, zz, dc)
    out["vizier_group_redshift"]["input_member_mean_fraction_within_2kms"] = float(np.mean(np.abs(r) <= 2))
    inv = np.interp(V[sel], dc, zz) * C
    out["vizier_group_redshift"]["implied_input_minus_EDD_kms_percentiles_5_50_95"] = np.percentile(inv - E[sel], [5, 50, 95]).tolist()
    a.output.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
