"""CF4 and CF4++ reconstructed velocity cubes on the R98 CF4 windows.

Both cubes are reconstructed from CF4(++) distances, the data whose window dipoles and STF
quadrupoles are projected here.  The result is the share of the apparent coefficients that
the published reconstruction of the same catalogue describes; it is not an independent
prediction.  The independent fields (2MRS neural network, CORAS) are repeated on the same
sample for comparison.

Conventions fixed from the data: array [component, SGX, SGY, SGZ], cell centres at
(i + 1/2) * 1000/128 - 500 Mpc/h, observer at the centre; CF4++ in km/s (v . r_hat equals
the released radial grid), CF4 in units of 52 km/s (divergence-density ratio of both cubes).
Positions follow the release script (cz_CMB / 100) and, as a variant, the comoving radius.
CF4++ per-voxel standard deviations carry no inter-voxel covariance and are used only for
the mean radial error of the sample.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy.stats import chi2

from scripts.r103 import manticore_cf4_pv as pv
from scripts.r104 import cf4_2mrs_field as r104
from scripts.r98 import cf4_p1 as old

N, BOX = 128, 1000.0
STEP = BOX / N
CF4_UNIT_KMS = 52.0
CORAS = Path("docs/research_program/observational_publication_20261015/R106_RESEARCH_20261124/CORAS/CORAS_H02_EXTENDED.json")
BLOCKS = {"dipole": slice(1, 4), "stf": slice(4, 9)}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def interpolate(field, x_sg):
    """Trilinear interpolation of [component, SGX, SGY, SGZ] at supergalactic positions (Mpc/h)."""
    u = np.asarray(x_sg, float) / STEP + (N - 1) / 2.0
    base = np.floor(u).astype(int)
    inside = np.all((base >= 0) & (base <= N - 2), axis=1)
    b = np.clip(base, 0, N - 2)
    f = u - b
    out = np.zeros((len(u), field.shape[0]))
    for corner in np.ndindex(2, 2, 2):
        c = np.array(corner)
        w = np.prod(np.where(c, f, 1 - f), axis=1)
        out += w[:, None] * field[:, b[:, 0] + c[0], b[:, 1] + c[1], b[:, 2] + c[2]].T
    return out, inside


class GalacticGrid:
    """Adapter for scripts.r108.cf4_2mpp_field: Galactic positions and velocities."""

    def __init__(self, cube, rot):
        self.cube, self.rot, self.rmax = cube, rot, 500.0

    def interpolate(self, x_h):
        vel, inside = interpolate(self.cube, np.asarray(x_h, float) @ self.rot.T)
        vel = np.where(inside[:, None], vel, np.nan)
        return vel @ self.rot, inside


def shells(cube, rot):
    """Mean velocity and radial dipole of concentric shells, Galactic directions."""
    x = (np.arange(N) + 0.5) * STEP - BOX / 2
    X = np.stack(np.meshgrid(x, x, x, indexing="ij"))
    R = np.sqrt((X ** 2).sum(0))
    rows = []
    for a, b in ((0, 50), (50, 100), (100, 150), (150, 200), (200, 250), (250, 300)):
        m = (R > a) & (R < b)
        unit = X[:, m] / R[m]
        vr = (cube[:, m] * unit).sum(0)
        rows.append({"r_mpch": [a, b], "mean_velocity_galactic_kms": (rot.T @ cube[:, m].mean(1)).tolist(),
                     "radial_dipole_galactic_kms": (rot.T @ (3 * (unit * vr).mean(1))).tolist(),
                     "radial_monopole_kms": float(vr.mean())})
    return rows


def block_stats(obs, cov, vc, b, w, s):
    idx = np.arange(9 * w, 9 * w + 9)[s]
    r = (obs - b)[idx]
    base = np.linalg.norm(obs[idx])
    c1, c2 = cov[np.ix_(idx, idx)], (cov + vc)[np.ix_(idx, idx)]
    q2 = float(r @ np.linalg.solve(c2, r))
    return {"observed_norm": float(base), "predicted_norm": float(np.linalg.norm(b[idx])),
            "residual_norm": float(np.linalg.norm(r)),
            "removed_fraction_of_norm": float(1 - np.linalg.norm(r) / base),
            "cosine": float(obs[idx] @ b[idx] / base / np.linalg.norm(b[idx])),
            "chi2_measurement": float(r @ np.linalg.solve(c1, r)), "chi2_measurement_plus_coras": q2,
            "dof": int(len(idx)), "gaussian_p_measurement_plus_coras": float(chi2.sf(q2, len(idx)))}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--cf4-velocity", type=Path, required=True)
    p.add_argument("--cf4pp", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    H = old.r95._load_h03()
    inp = H.source(old.r95.SELECT)
    ids, mu, emu, cz, v, _, _, _, n, _ = old.catalog()
    j = np.flatnonzero((cz / old.C >= .01) & (cz / old.C <= .10))
    j = j[np.argsort(ids[j])]
    if not np.array_equal(ids[j], inp.ids):
        raise ValueError("selected row drift")
    sci, *_ = old._load_r30_and_bridge()
    r, g, *_ = sci.background(cz[j] / old.C, 64)
    g0 = float(sci.background(np.array([0.]), 64)[1][0])
    ng = r104.to_galactic(n[j])
    rot = r104.galactic_to_supergalactic()
    nsg = ng @ rot.T
    ratio = pv.velocity_growth_ratio(g, g0)
    z = np.load(args.cf4pp)
    cubes = {"cf4pp": z["v_mean"], "cf4": fits.getdata(args.cf4_velocity).astype(float) * CF4_UNIT_KMS}
    aux, nn = r104.cf4_windows(r104.load_field())
    common = aux["ok"]
    conv = (1. + v[j] / old.C) / v[j]
    samples = {"common_21860": common, "full_35970": np.ones(len(j), bool)}
    coras = json.loads(CORAS.read_text())
    cfg = [c for c in coras["configs"] if c["n_draws"] == 256][0]
    vc = np.array(cfg["sample_covariance_36x36"])
    out = {"schema": "htt.r156.cf4_internal_field/1",
           "independence": "cubes are reconstructed from the CF4(++) distances projected here",
           "input_sha256": {"cf4_velocity": sha(args.cf4_velocity), "cf4pp": sha(args.cf4pp)},
           "variants": {}}
    # Parity of the 2MRS field with the recorded R104 coefficients is checked through `nn`.
    for pos in ("cz_over_100", "comoving"):
        radius = cz[j] / 100.0 if pos == "cz_over_100" else r * r104.H_LITTLE
        for name, cube in cubes.items():
            vel, inside = interpolate(cube, nsg * radius[:, None])
            for growth in ("none", "growth"):
                los = np.einsum("ij,ij->i", vel, nsg) * (ratio if growth == "growth" else 1.0)
                los = np.where(inside, los, 0.0)
                key = f"{name}|{pos}|transport_{growth}"
                row = {"inside_fraction": float(inside.mean()), "samples": {}}
                for sname, mask in samples.items():
                    Xc, yc, sigc, Ac, covc, _ = old.tomography(H, n[j][mask], cz[j][mask], v[j][mask], mu[j][mask], emu[j][mask])
                    obs = Ac @ yc
                    b = Ac @ (conv[mask] * los[mask])
                    sv = vc if sname == "common_21860" else np.zeros_like(vc)
                    row["samples"][sname] = {
                        "los_rms_kms": float(np.sqrt((los[mask] ** 2).mean())),
                        "los_mean_kms": float(los[mask].mean()),
                        "corr_with_2mrs_los": float(np.corrcoef(los[common], aux["vlos"][common])[0, 1]),
                        "joint": {bl: {"chi2_measurement_before": float(obs[i] @ np.linalg.solve(covc[np.ix_(i, i)], obs[i])),
                                       "chi2_measurement_after": float((obs - b)[i] @ np.linalg.solve(covc[np.ix_(i, i)], (obs - b)[i])),
                                       "dof": int(len(i))} for bl, i in
                                  (("stf_20", np.concatenate([np.arange(9 * w, 9 * w + 9)[BLOCKS["stf"]] for w in range(4)])),
                                   ("dipole_12", np.concatenate([np.arange(9 * w, 9 * w + 9)[BLOCKS["dipole"]] for w in range(4)])),
                                   ("all_36", np.arange(36)))},
                        "windows": {str(zc): {bl: block_stats(obs, covc, sv, b, w, s) for bl, s in BLOCKS.items()}
                                    for w, zc in enumerate(H.CENTERS)}}
                out["variants"][key] = row
    from scripts.r108 import cf4_2mpp_field as f2
    ref = json.loads(f2.R104_REF.read_text())
    out["sixdf"] = {"note": "6dFGSv distances are part of CF4(++): no independent holdout",
                    "r104_2mrs": {k: {a: b for a, b in q.items() if a != "folds"}
                                  for k, q in ref["sixdf_holdout"]["link_policies"].items()}}
    for name, cube in cubes.items():
        q = f2.sixdf_folds(GalacticGrid(cube, rot))
        out["sixdf"][name] = {"vpred_kms": q["vpred_kms"], "n_field_defined": q["n_field_defined"],
                              **{k: {a: b for a, b in w.items() if a != "folds"} for k, w in q["link_policies"].items()}}
    out["shells"] = {name: shells(cube, rot) for name, cube in cubes.items()}
    x_sg = nsg * (cz[j] / 100.0)[:, None]
    sd = interpolate(z["vr_std"][None], x_sg)[0][:, 0]
    out["cf4pp_mean_radial_std_kms"] = {"common": float(sd[common].mean()), "full": float(sd.mean())}
    out["n_2mrs_common"] = int(common.sum())
    out["r104_2mrs_reference_n_common"] = nn["n_common"]
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    for k, row in out["variants"].items():
        for sname, q in row["samples"].items():
            print(k, sname, "los rms %.0f corr %.2f" % (q["los_rms_kms"], q["corr_with_2mrs_los"]),
                  {a: (round(b["chi2_measurement_before"], 1), round(b["chi2_measurement_after"], 1)) for a, b in q["joint"].items()})
            for w, x in q["windows"].items():
                print("   ", w, "dip removed %.2f cos %.2f | stf removed %.2f cos %.2f chi2 %.1f->%.1f (dof5)" % (
                    x["dipole"]["removed_fraction_of_norm"], x["dipole"]["cosine"], x["stf"]["removed_fraction_of_norm"],
                    x["stf"]["cosine"], 0, x["stf"]["chi2_measurement_plus_coras"]))


if __name__ == "__main__":
    main()
