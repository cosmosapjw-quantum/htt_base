"""CF4 window dipoles and quadrupoles with the four input variants (A0, A2, A4, A5 stand-in).

For each variant: observed coefficients, redshift-space velocity maps (2M++, 2MRS, two SDSS
calibrated), CORAS residual covariance, scale fit, indicator zero points marginalized with
Gaussian priors, single-indicator samples, sky cuts.  All quadratic forms are Gaussian
descriptions with no selection or distance-calibration covariance except the marginalized
zero points.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci

PV = Path("/mnt/extdrive/htt_downloads/pvhub/data")
MAPS = ("2MPP_redshift", "2MRS_redshift", "2MPP_SDSS", "2MPP_SDSS_6dF")
DIP = np.concatenate([np.arange(9 * w + 1, 9 * w + 4) for w in range(4)])
STF = np.concatenate([np.arange(9 * w + 4, 9 * w + 9) for w in range(4)])
KEEP = np.concatenate([DIP, STF])
PRIORS = (0.0, 0.02, 0.05, 0.1, 10.0)


def quad(r, c, idx):
    return float(r[idx] @ np.linalg.solve(c[np.ix_(idx, idx)], r[idx]))


def summary(r, cov, tot):
    out = {}
    for nm, idx in (("stf_20", STF), ("dipole_12", DIP), ("both_32", KEEP)):
        q = quad(r, tot, idx)
        out[nm] = {"chi2_measurement": quad(r, cov, idx), "chi2_measurement_plus_coras": q, "dof": len(idx),
                   "gaussian_p": float(chi2.sf(q, len(idx)))}
    out["stf_per_window_chi2"] = [quad(r, tot, STF[5 * w:5 * w + 5]) for w in range(4)]
    out["stf_per_window_norm"] = [float(np.linalg.norm(r[STF[5 * w:5 * w + 5]])) for w in range(4)]
    out["dipole_per_window_chi2"] = [quad(r, tot, DIP[3 * w:3 * w + 3]) for w in range(4)]
    out["dipole_per_window_norm"] = [float(np.linalg.norm(r[DIP[3 * w:3 * w + 3]])) for w in range(4)]
    return out


def gls(y, U, c):
    F = U.T @ np.linalg.solve(c, U)
    b = np.linalg.solve(F, U.T @ np.linalg.solve(c, y))
    r = y - U @ b
    return b, np.sqrt(np.diag(np.linalg.inv(F))), float(r @ np.linalg.solve(c, r)), r


def conv(s):
    return (1 + s.v / ci.C) / s.v


def los(cube, s):
    sg = s.supergalactic()
    vel, ok = pf.interpolate(cube, sg * s.cz[:, None])
    return np.where(ok, np.einsum("ij,ij->i", np.nan_to_num(vel), sg), 0.0), ok


def field_block(H, s, cubes, vc, mask=None, zero=False):
    """All maps on the groups defined in 2MPP_redshift (and `mask`)."""
    u, ok = los(cubes["2MPP_redshift"], s)
    if mask is not None:
        ok = ok & mask
    t = s.take(ok)
    A, cov, obs, _, _ = ci.windows(H, t)
    tot = cov + vc
    res = {"n": int(ok.sum()), "none": summary(obs, cov, tot)}
    for m, cube in cubes.items():
        uu, o2 = los(cube, t)
        b = A @ (conv(t) * uu)
        e = {"undefined": int((~o2).sum()), **summary(obs - b, cov, tot)}
        e["dipole_removed_fraction"] = [1 - float(np.linalg.norm((obs - b)[DIP[3 * w:3 * w + 3]]) / np.linalg.norm(obs[DIP[3 * w:3 * w + 3]])) for w in range(4)]
        e["stf_removed_fraction"] = [1 - float(np.linalg.norm((obs - b)[STF[5 * w:5 * w + 5]]) / np.linalg.norm(obs[STF[5 * w:5 * w + 5]])) for w in range(4)]
        c32 = tot[np.ix_(KEEP, KEEP)]
        p, se, q, _ = gls(obs[KEEP], b[KEEP][:, None], c32)
        e["scale_fit"] = {"s": float(p[0]), "se": float(se[0]), "chi2": q, "dof": 31}
        V = np.column_stack([A @ (conv(t) * t.supergalactic()[:, k]) for k in range(3)])
        p, se, q, r = gls(obs[KEEP], np.column_stack((b[KEEP][:, None], V[KEEP])), c32)
        e["scale_and_uniform_flow_fit"] = {"parameters": p.tolist(), "se": se.tolist(), "chi2": q, "dof": 28}
        if zero:
            F = ci.method_fractions(t.ids)
            T = A @ (-ci.MAG * F)
            e["zero_point_marginalized"] = {str(pr): {k: v for k, v in summary(obs - b, cov, tot + pr ** 2 * T @ T.T).items()
                                                     if k in ("stf_20", "dipole_12", "both_32")} for pr in PRIORS}
            U = np.column_stack((b, T[:, :5]))[KEEP]
            p, se, q, r = gls(obs[KEEP], U, c32)
            e["zero_point_fit_relative_to_other"] = {"scale": [float(p[0]), float(se[0])],
                                                    "mag": {k: [float(a), float(b_)] for k, a, b_ in zip(ci.METHODS[:5], p[1:], se[1:])},
                                                    "chi2": q, "dof": 26}
            e["response_of_window_stf_norm_to_0p05_mag"] = {k: [float(np.linalg.norm(0.05 * T[STF[5 * w:5 * w + 5], i])) for w in range(4)]
                                                           for i, k in enumerate(ci.METHODS)}
        res[m] = e
    return res


def single_method(s, name):
    """Group sample with only one indicator's members: inverse-variance modulus."""
    a = ci.edd("kallcf4")
    ins, in6 = ci.galaxy_survey_flags(a.pgc)
    fp = a.DMfp.notna().to_numpy()
    pick = {"SDSS_FP": (fp & ins, "DMfp", "eDMfp"), "6dF_FP": (fp & in6 & ~ins, "DMfp", "eDMfp"), "other_FP": (fp & ~ins & ~in6, "DMfp", "eDMfp"),
            "TF": (a.DMtf.notna().to_numpy(), "DMtf", "eDMtf"), "SN": (a.DMsnIa.notna().to_numpy(), "DMsnIa", "eDMsn1")}
    if name == "non_SDSS":
        use = [pick[k] for k in ("6dF_FP", "other_FP", "TF", "SN")]
    else:
        use = [pick[name]]
    num, den = {}, {}
    import pandas as pd
    frames = [pd.DataFrame({"g": a["1PGC"][w], "x": a[c][w] * a[e][w] ** -2.0, "w": a[e][w] ** -2.0}) for w, c, e in use]
    t = pd.concat(frames).groupby("g").sum()
    t = t[t.w > 0]
    k = np.isin(s.ids, t.index)
    q = s.take(k)
    r = t.loc[q.ids]
    from dataclasses import replace
    return replace(q, mu=(r.x / r.w).to_numpy(), emu=(r.w ** -0.5).to_numpy())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    H = ci.old.r95._load_h03()
    vc = np.array([c for c in json.loads(pf.CORAS.read_text())["configs"] if c["n_draws"] == 256][0]["sample_covariance_36x36"])
    cubes = {m: pf.load_text(PV / f"{m}.txt") for m in MAPS}
    S = ci.variants()
    S["E_own_selection"] = ci.edd_selection()
    out = {"schema": "htt.r157.stf_windows/1", "n": {k: len(v.ids) for k, v in S.items()}, "full_sample": {}, "field_sample": {}}
    for k, s in S.items():
        A, cov, obs, _, _ = ci.windows(H, s)
        d = summary(obs, cov, cov)
        d["coefficients_36"] = obs.tolist()
        gal = ci.r104.to_galactic(np.array([obs[9 * w + 1:9 * w + 4] for w in range(4)]))
        d["dipole_galactic_l_b"] = [[float(np.degrees(np.arctan2(g[1], g[0])) % 360), float(np.degrees(np.arcsin(g[2] / np.linalg.norm(g))))] for g in gal]
        out["full_sample"][k] = d
        out["field_sample"][k] = field_block(H, s, cubes, vc, zero=k in ("V", "E"))
        print(k, out["field_sample"][k]["none"]["stf_20"], out["field_sample"][k]["2MPP_redshift"]["stf_20"], flush=True)
    E = S["E"]
    out["single_indicator_E"] = {}
    two = {"2MPP_redshift": cubes["2MPP_redshift"], "2MRS_redshift": cubes["2MRS_redshift"]}
    for nm in ("SDSS_FP", "6dF_FP", "TF", "SN", "non_SDSS"):
        try:
            out["single_indicator_E"][nm] = field_block(H, single_method(E, nm), two, vc)
        except (ValueError, ArithmeticError) as err:
            out["single_indicator_E"][nm] = {"error": str(err)}
    V = S["V"]
    out["sky_cuts"] = {}
    b = np.degrees(np.arcsin(E.galactic()[:, 2]))
    for cut in (0, 10, 20, 30):
        out["sky_cuts"][f"|b|>{cut}"] = {k: field_block(H, S[k], two, vc, mask=np.abs(b) >= cut) for k in ("V", "E")}
    with np.load(ci.RAW / "new_CF4pp_mean_std_grids.npz") as z:
        out["cf4pp_keys"] = list(z.files)
    a.output.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
