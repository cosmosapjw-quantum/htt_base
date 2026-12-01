"""Redshift-space 2M++ velocity maps (pvhub) on the R98 CF4 windows.

`2MPP_redshift` is the Carrick et al. 2015 field (beta* = 0.43, V_ext included) moved to
redshift space; `2MRS_redshift` is Lilow & Nusser 2021; the two 2MPP_SDSS maps use the 2M++
density with beta and V_ext refitted to SDSS (and 6dF) distances.  The first two predict the
line of sight from galaxy redshifts alone, apart from a few fitted parameters.  The grid is
supergalactic, cz_CMB in km/s, 129^3 nodes at 312.5 km/s spacing from -20000; a point is
used only where cz < 19900 km/s and all eight neighbours are finite.

The maps need no velocity transport to the window epoch beyond the field's own z = 0
normalization; results are given without and with g(z)/g(0).  Quadratic forms use the R98
measurement covariance (it contains a 250 km/s velocity term), alone and with the CORAS
sample covariance.  They are descriptive: selection, calibration and cross covariance are
not included.  The fits multiply the field by s and add a uniform V_ext, on the
12 dipole and 20 STF coefficients (window monopoles are free zero points).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from scripts.r103 import manticore_cf4_pv as pv
from scripts.r104 import cf4_2mrs_field as r104
from scripts.r98 import cf4_p1 as old

NODES, LOW, BIN, CZ_MAX = 129, -20000.0, 312.5, 19900.0
C = 299792.458
CORAS = Path("docs/research_program/observational_publication_20261015/R106_RESEARCH_20261124/CORAS/CORAS_H02_EXTENDED.json")
BLOCKS = {"dipole": slice(1, 4), "stf": slice(4, 9)}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def load_text(path):
    """vproj, vx, vy, vz on [4, SGX, SGY, SGZ] nodes, from the released table."""
    import pandas as pd
    a = pd.read_csv(path).to_numpy()
    if a.shape != (NODES ** 3, 7):
        raise ValueError("unexpected pvhub table")
    ax = LOW + BIN * np.arange(NODES)
    g = a[:, :3].reshape(NODES, NODES, NODES, 3)
    if not (np.allclose(g[:, 0, 0, 0], ax) and np.allclose(g[0, :, 0, 1], ax) and np.allclose(g[0, 0, :, 2], ax)):
        raise ValueError("unexpected pvhub axis order")
    return a[:, 3:].reshape(NODES, NODES, NODES, 4).transpose(3, 0, 1, 2)


def interpolate(cube, x_kms):
    """Trilinear velocity vector (km/s) and validity at supergalactic redshift positions."""
    u = (np.asarray(x_kms, float) - LOW) / BIN
    base = np.floor(u).astype(int)
    inside = np.all((base >= 0) & (base <= NODES - 2), axis=1) & (np.linalg.norm(x_kms, axis=1) < CZ_MAX)
    b = np.clip(base, 0, NODES - 2)
    f = u - b
    out = np.zeros((len(u), 3))
    finite = inside.copy()
    for corner in np.ndindex(2, 2, 2):
        c = np.array(corner)
        w = np.prod(np.where(c, f, 1 - f), axis=1)
        val = cube[1:, b[:, 0] + c[0], b[:, 1] + c[1], b[:, 2] + c[2]].T
        finite &= np.isfinite(val).all(1)
        out += w[:, None] * np.where(np.isfinite(val), val, 0.0)
    out[~finite] = np.nan
    return out, finite


class RedshiftGrid:
    """Adapter for scripts.r108.cf4_2mpp_field: comoving Galactic positions, Galactic velocities."""

    def __init__(self, cube, rot, radius_to_cz, rmax=205.0):
        self.cube, self.rot, self.radius_to_cz, self.rmax = cube, rot, radius_to_cz, rmax

    def interpolate(self, x_h):
        x = np.asarray(x_h, float)
        r = np.linalg.norm(x, axis=1)
        cz = np.interp(r, *self.radius_to_cz)
        pos = (x / r[:, None] * cz[:, None]) @ self.rot.T
        vel, ok = interpolate(self.cube, pos)
        return np.where(ok[:, None], vel @ self.rot, np.nan), ok


def stats(obs, cov, extra, b, idx):
    r = (obs - b)[idx]
    base = np.linalg.norm(obs[idx])
    c1, c2 = cov[np.ix_(idx, idx)], (cov + extra)[np.ix_(idx, idx)]
    q = float(r @ np.linalg.solve(c2, r))
    return {"observed_norm": float(base), "predicted_norm": float(np.linalg.norm(b[idx])),
            "removed_fraction_of_norm": float(1 - np.linalg.norm(r) / base),
            "cosine": float(obs[idx] @ b[idx] / base / max(np.linalg.norm(b[idx]), 1e-300)),
            "chi2_before_measurement": float(obs[idx] @ np.linalg.solve(c1, obs[idx])),
            "chi2_before_measurement_plus_coras": float(obs[idx] @ np.linalg.solve(c2, obs[idx])),
            "chi2_after_measurement": float(r @ np.linalg.solve(c1, r)), "chi2_after_measurement_plus_coras": q,
            "dof": int(len(idx)), "gaussian_p_after_plus_coras": float(chi2.sf(q, len(idx)))}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--map", action="append", required=True, help="label=path")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    H = old.r95._load_h03()
    inp = H.source(old.r95.SELECT)
    ids, mu, emu, cz, v, _, _, _, n, _ = old.catalog()
    j = np.flatnonzero((cz / C >= .01) & (cz / C <= .10))
    j = j[np.argsort(ids[j])]
    if not np.array_equal(ids[j], inp.ids):
        raise ValueError("selected row drift")
    sci, *_ = old._load_r30_and_bridge()
    zgrid = np.linspace(1e-4, 0.12, 400)
    rg = sci.background(zgrid, 64)[0] * r104.H_LITTLE
    r, g, *_ = sci.background(cz[j] / C, 64)
    ratio = pv.velocity_growth_ratio(g, float(sci.background(np.array([0.]), 64)[1][0]))
    ng = r104.to_galactic(n[j])
    rot = r104.galactic_to_supergalactic()
    nsg = ng @ rot.T
    aux, nn = r104.cf4_windows(r104.load_field())
    common = aux["ok"]
    conv = (1. + v[j] / C) / v[j]
    cfg = [c for c in json.loads(CORAS.read_text())["configs"] if c["n_draws"] == 256][0]
    vc = np.array(cfg["sample_covariance_36x36"])
    out = {"schema": "htt.r156.pvhub_field/1", "maps": {}, "input_sha256": {}, "sixdf": {}, "n_2mrs_common": int(common.sum())}
    stf = np.concatenate([np.arange(9 * w, 9 * w + 9)[BLOCKS["stf"]] for w in range(4)])
    dip = np.concatenate([np.arange(9 * w, 9 * w + 9)[BLOCKS["dipole"]] for w in range(4)])
    los_store = {}
    from scripts.r108 import cf4_2mpp_field as f2
    ref = json.loads(f2.R104_REF.read_text())
    for item in args.map:
        label, path = item.split("=", 1)
        out["input_sha256"][label] = sha(path)
        cube = load_text(path)
        vel, ok = interpolate(cube, nsg * cz[j][:, None])
        los = np.where(ok, np.einsum("ij,ij->i", np.nan_to_num(vel), nsg), 0.0)
        los_store[label] = (los, ok)
        mask_sets = {"defined": ok, "defined_and_2mrs_common": ok & common}
        row = {"defined_groups": int(ok.sum()), "correlation_with_local_2mrs_los": float(np.corrcoef(los[ok & common], aux["vlos"][ok & common])[0, 1]),
               "samples": {}}
        for sname, mask in mask_sets.items():
            X, yc, sigc, Ac, covc, _ = old.tomography(H, n[j][mask], cz[j][mask], v[j][mask], mu[j][mask], emu[j][mask])
            X_full, yf, sigf, Af, covf, _ = old.tomography(H, n[j], cz[j], v[j], mu[j], emu[j])
            absA = np.abs(Af)
            miss = [float(absA.reshape(4, 9, -1)[w][:, ~mask].sum() / absA.reshape(4, 9, -1)[w].sum()) for w in range(4)]
            obs = Ac @ yc
            entry = {"n": int(mask.sum()), "missing_influence_fraction": miss, "variants": {}}
            for tname, t in (("none", 1.0), ("growth", ratio[mask])):
                b = Ac @ (conv[mask] * los[mask] * t)
                var = {"los_rms_kms": float(np.sqrt((los[mask] ** 2).mean())), "windows": {}, "joint": {}}
                for w, zc in enumerate(H.CENTERS):
                    var["windows"][str(zc)] = {bl: stats(obs, covc, vc, b, np.arange(9 * w, 9 * w + 9)[s]) for bl, s in BLOCKS.items()}
                for nm, idx in (("stf_20", stf), ("dipole_12", dip), ("all_36", np.arange(36)),
                                ("stf_10_z0p025_z0p04", stf[:10]), ("dipole_6_z0p025_z0p04", dip[:6])):
                    var["joint"][nm] = stats(obs, covc, vc, b, idx)
                # Scale s and added uniform V_ext (supergalactic x, y, z) on the 12 dipole and 20 STF
                # coefficients; the four window monopoles (distance zero points) are left out.
                keep = np.concatenate([dip, stf])
                U = np.column_stack([b] + [Ac @ (conv[mask] * nsg[mask][:, k]) for k in range(3)])[keep]
                cov2 = (covc + vc)[np.ix_(keep, keep)]
                y32 = obs[keep]
                fits = {}
                for nm, cols in (("scale_and_vext", slice(0, 4)), ("vext_only", slice(1, 4)), ("scale_only", slice(0, 1))):
                    Uc = U[:, cols]
                    F = Uc.T @ np.linalg.solve(cov2, Uc)
                    fit = np.linalg.solve(F, Uc.T @ np.linalg.solve(cov2, y32))
                    res = y32 - Uc @ fit
                    pos = {k: i for i, k in enumerate(keep)}
                    part = lambda idx: float(res[[pos[k] for k in idx]] @ np.linalg.solve(
                        (covc + vc)[np.ix_(idx, idx)], res[[pos[k] for k in idx]]))
                    fits[nm] = {"parameters": fit.tolist(), "se": np.sqrt(np.diag(np.linalg.inv(F))).tolist(),
                                "chi2_after": float(res @ np.linalg.solve(cov2, res)), "dof": int(32 - Uc.shape[1]),
                                "stf_chi2_after": part(stf), "dipole_chi2_after": part(dip)}
                fits["zero_field_chi2"] = float(y32 @ np.linalg.solve(cov2, y32))
                var["fits_dipole_and_stf_32"] = fits
                entry["variants"][tname] = var
            row["samples"][sname] = entry
        out["maps"][label] = row
        q = f2.sixdf_folds(RedshiftGrid(cube, rot, (rg, C * zgrid)))
        out["sixdf"][label] = {"vpred_kms": q["vpred_kms"], "n_field_defined": q["n_field_defined"],
                               "n_parent": q["n_parent"],
                               **{k: {a: b for a, b in w.items() if a != "folds"} for k, w in q["link_policies"].items()}}
    out["sixdf"]["r104_2mrs_local"] = {k: {a: b for a, b in q.items() if a != "folds"}
                                       for k, q in ref["sixdf_holdout"]["link_policies"].items()}
    out["los_cross_correlation"] = {f"{a}|{b}": float(np.corrcoef(los_store[a][0][los_store[a][1] & los_store[b][1]],
                                                                 los_store[b][0][los_store[a][1] & los_store[b][1]])[0, 1])
                                    for i, a in enumerate(los_store) for b in list(los_store)[i + 1:]}
    args.output.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
