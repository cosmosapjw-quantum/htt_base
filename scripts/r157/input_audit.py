"""Distance signs and group redshifts of the CF4 releases (A0)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.r104 import cf4_2mrs_field as r104
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci

C, MAG = ci.C, ci.MAG
PV = Path("/mnt/extdrive/htt_downloads/pvhub/data")


def slope(x, y, s2, bins):
    """GLS slope of y on x with one free constant per bin."""
    B = np.eye(bins.max() + 1)[bins]
    B = B[:, B.sum(0) > 0]
    A = np.column_stack((x, B))
    F = A.T @ (A / s2[:, None])
    b = np.linalg.solve(F, A.T @ (y / s2))
    return float(b[0]), float(np.sqrt(np.linalg.inv(F)[0, 0]))


def groupmean(g, x, w):
    t = pd.DataFrame({"g": g, "x": x * w, "w": w}).groupby("g").sum()
    return pd.DataFrame({"x": t.x / t.w, "s": t.w ** -0.5})


def unit(ra, de):
    ra, de = np.deg2rad(np.asarray(ra, float)), np.deg2rad(np.asarray(de, float))
    return np.column_stack((np.cos(ra) * np.cos(de), np.sin(ra) * np.cos(de), np.sin(de)))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    e = ci.edd("kallcf4")
    v = ci.vizier_members()
    sd, six = ci.edd("ksdssfpdistvpub"), ci.edd("k6dfgsrev")
    m = e.merge(v, on="pgc")
    m["sd"], m["six"] = m.pgc.isin(sd.pgc) & ~m.pgc.isin(six.pgc), m.pgc.isin(six.pgc) & ~m.pgc.isin(sd.pgc)
    out = {"schema": "htt.r157.input_audit/1", "n_vizier_galaxies": len(v), "n_edd_galaxies": len(e), "n_common": len(m),
           "galaxy_redshift_max_abs_difference": float((m.cz - m.Vcmb).abs().max())}
    ind = {}
    for k, c1, c2 in (("TF", "tf", "DMtf"), ("SNIa", "sn", "DMsnIa")):
        d = (m[c1] - m[c2]).dropna()
        ind[k] = {"n": len(d), "mean_difference": float(d.mean()), "sd_difference": float(d.std())}
    for k, w in (("SDSS_FP", m.sd), ("6dF_FP", m.six), ("other_FP", ~m.sd & ~m.six & ~(m.pgc.isin(sd.pgc) & m.pgc.isin(six.pgc)))):
        q = m[w & m.DMfp.notna() & m.fp.notna()]
        h = ci.hubble_modulus(q.Vcmb)
        s, c = np.polyfit(q.DMfp - h, q.fp - h, 1)
        ind[k] = {"n": len(q), "mean_difference": float((q.fp - q.DMfp).mean()), "sd_difference": float((q.fp - q.DMfp).std()),
                  "hubble_residual_slope_vizier_on_edd": float(s), "hubble_residual_offset": float(c),
                  "hubble_residual_correlation": float(np.corrcoef(q.DMfp - h, q.fp - h)[0, 1]),
                  "sd_hubble_residual_vizier": float((q.fp - h).std()), "sd_hubble_residual_edd": float((q.DMfp - h).std())}
    out["vizier_minus_edd_moduli"] = ind
    # SDSS public release: log10(dz/dH) -> DM = 5 log10(dz) - 5 logdist
    hdr = open(ci.RAW / "SDSS_PV_public.dat").readline().lstrip("#").split()
    P = pd.read_csv(ci.RAW / "SDSS_PV_public.dat", sep=r"\s+", comment="#", names=hdr)
    x = m.merge(P[["PGC", "zcmb", "zcmb_group", "logdist_corr", "logdist"]], left_on="pgc", right_on="PGC")
    sds = {}
    for zn in ("zcmb", "zcmb_group"):
        base = ci.hubble_modulus(x[zn] * C)
        for name, col in (("edd", "DMfp"), ("vizier", "fp")):
            r = (x[col] - base)
            ok = np.isfinite(r)
            b = np.polyfit(x.logdist_corr[ok], r[ok], 1)
            sds[f"{name}_vs_{zn}"] = {"n": int(ok.sum()), "slope_on_logdist_corr": float(b[0]), "expected_from_definition": -5.0,
                                      "scatter": float(np.std(r[ok] - np.polyval(b, x.logdist_corr[ok])))}
    out["sdss_public_release"] = sds
    # independent distances in the same groups
    m = m[m.Vcmb > 1500].copy()
    m["h"] = ci.hubble_modulus(m.groupby("1PGC").Vcmb.transform("mean"))
    s = m[m.sd & m.DMfp.notna() & m.fp.notna()]
    w = s.eDMfp.to_numpy() ** -2.0
    ge, gv = groupmean(s["1PGC"].to_numpy(), (s.DMfp - s.h).to_numpy(), w), groupmean(s["1PGC"].to_numpy(), (s.fp - s.h).to_numpy(), w)
    comp = {}
    for lab, col, ec, extra in (("TF", "DMtf", "eDMtf", True), ("SNIa", "DMsnIa", "eDMsn1", True), ("6dF_FP", "DMfp", "eDMfp", m.six)):
        o = m[m[col].notna() & extra]
        go = groupmean(o["1PGC"].to_numpy(), (o[col] - o.h).to_numpy(), o[ec].to_numpy() ** -2.0)
        r = {}
        for nm, g in (("edd", ge), ("vizier", gv)):
            j = g.join(go, how="inner", rsuffix="o")
            wt = 1 / (j.s ** 2 + j.so ** 2)
            d = j.x - j.xo
            mu = (wt * d).sum() / wt.sum()
            r[nm] = {"groups": len(j), "chi2_after_one_offset": float((wt * (d - mu) ** 2).sum()), "offset_mag": float(mu),
                     "slope_sdss_on_other": float(np.polyfit(j.xo, j.x, 1, w=np.sqrt(wt))[0]), "correlation": float(np.corrcoef(j.x, j.xo)[0, 1])}
        comp[lab] = r
    q = sd.merge(six, on="pgc", suffixes=("", "_6"))
    h = ci.hubble_modulus(q.czcmb)
    qv = q.merge(v, on="pgc")
    comp["galaxies_in_sdss_and_6df"] = {"n": len(q), "correlation_sdss_release_6dF": float(np.corrcoef(q.DMc75 - h, q.DM75 - h)[0, 1])}
    out["same_group_indicators"] = comp
    # velocity maps
    s = s.copy()
    s["cz_g"] = s.groupby("1PGC").Vcmb.transform("mean")
    n = unit(s.RA, s.DE)
    nsg = r104.to_galactic(n) @ r104.galactic_to_supergalactic().T
    cz = s.cz_g.to_numpy()
    s2 = (s.eDMfp.to_numpy() * MAG) ** 2 + (250 * (1 + cz / C) / cz) ** 2
    maps = {}
    for f in ("2MPP_redshift", "2MRS_redshift", "2MPP_SDSS", "2MPP_SDSS_6dF"):
        cube = pf.load_text(PV / f"{f}.txt")
        vel, ok = pf.interpolate(cube, nsg * cz[:, None])
        pred = (1 + cz / C) / cz * np.einsum("ij,ij->i", np.nan_to_num(vel), nsg)
        maps[f] = {}
        for nm, col in (("edd", "DMfp"), ("vizier", "fp")):
            y = -(s[col] - s.h).to_numpy() * MAG
            maps[f][nm] = {}
            for lo, hi in ((1500, 8000), (8000, 12000), (12000, 16000), (16000, 19900), (1500, 19900)):
                k = ok & (cz >= lo) & (cz < hi)
                b, se = slope(pred[k], y[k], s2[k], ((cz[k] - lo) // 1000).astype(int))
                maps[f][nm][f"{lo}-{hi}"] = {"n": int(k.sum()), "slope": b, "se": se}
    out["velocity_map_slope_expected_plus_one"] = maps
    # group redshifts
    ids, mu, emu, gcz, fv, *_ = ci.old.catalog()
    g = ci.edd("kcf4allvel").set_index("pgc")
    sel = np.isin(ids, g.index) & (gcz / C >= .01) & (gcz / C <= .10)
    t = pd.DataFrame({"g": ids[sel], "V": gcz[sel], "E": g.loc[ids[sel]].Vcmb.to_numpy(float)})
    mem = e.groupby("1PGC").agg(mv=("Vcmb", "mean"), nm=("pgc", "size"), t17=("T17", "max"))
    sg = sd.groupby("1PGC").agg(gz=("gczcmb", "mean"), ng=("Ngt17", "max"))
    t = t.join(mem, on="g").join(sg, on="g")
    red = {}
    for nm, k in (("all", t.V > 0), ("in_Tempel_group", t.t17 > 0), ("not_in_Tempel_group", ~(t.t17 > 0)), ("with_SDSS_group_redshift", t.gz.notna())):
        r = t[k]
        red[nm] = {"groups": len(r), "vizier_minus_edd_mean": float((r.V - r.E).mean()), "vizier_minus_edd_sd": float((r.V - r.E).std()),
                   "vizier_minus_member_mean": float((r.V - r.mv).mean()), "edd_minus_member_mean": float((r.E - r.mv).mean()),
                   "vizier_minus_sdss_group": float((r.V - r.gz).mean()), "edd_minus_sdss_group": float((r.E - r.gz).mean()),
                   "fraction_differing_gt_5kms": float(((r.V - r.E).abs() > 5).mean())}
    r = t[(t.V - t.E).abs() > 5]
    z = r.E / C
    b = np.polyfit(z, r.V / r.E - 1, 1)
    red["relative_shift_of_differing_groups_vs_z"] = {"groups": len(r), "fit_slope": float(b[0]), "fit_intercept": float(b[1]),
                                                      "median_shift_over_z": float(np.median((r.V / r.E - 1) / z))}
    out["group_redshifts"] = red
    a.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
