"""How much of the CF4 window dipoles and STF quadrupoles available velocity fields remove.

Fields: the 2MRS neural-network grid of scripts/r104/cf4_2mrs_field.py (no covariance) and
the 256 CORAS constrained realizations of R106 (analytic mean and sample covariance of the
36 window coefficients).  Both are conditional on 2MRS.  The sample is the common subset of
the R98 windows inside 200 Mpc/h.  Quadratic forms use the R98 joint measurement covariance,
alone and with the CORAS sample covariance added (no cross-covariance).  They are
descriptive: calibration and selection covariance are not included.

Also the PHY-07 design property: columns 1, n, STF(5) and (100 Mpc / r) n on the selected
groups, rank and the variance inflation of the two dipoles when both are fitted.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from scripts.r104 import cf4_2mrs_field as r104
from scripts.r98 import cf4_p1 as old

CORAS = Path("docs/research_program/observational_publication_20261015/R106_RESEARCH_20261124/CORAS/CORAS_H02_EXTENDED.json")
BLOCKS = {"dipole": slice(1, 4), "stf": slice(4, 9)}


def parts(vec, cov, w, s):
    idx = np.arange(9 * w, 9 * w + 9)[s]
    x = vec[idx]
    return float(np.linalg.norm(x)), float(x @ np.linalg.solve(cov[np.ix_(idx, idx)], x)), len(idx)


def design(sample_n, r_mpc, weight):
    X = old.r95._load_h03().velocity_design(np.ones(len(sample_n)), sample_n)
    U = (100.0 / r_mpc)[:, None] * sample_n
    rw = np.sqrt(weight)[:, None]
    W = np.column_stack((X, U)) * rw
    norm = np.linalg.norm(W, axis=0)
    s = np.linalg.svd(W / norm, compute_uv=False)
    fixed = np.linalg.svd(np.column_stack((X, (100.0 / np.median(r_mpc)) * sample_n)) * rw / norm, compute_uv=False)
    full = np.linalg.inv(W.T @ W)
    alone_n = np.linalg.inv(W[:, :9].T @ W[:, :9])
    keep = np.r_[0, 4:12]
    alone_u = np.linalg.inv(W[:, keep].T @ W[:, keep])
    corr = [full[1 + a, 9 + a] / np.sqrt(full[1 + a, 1 + a] * full[9 + a, 9 + a]) for a in range(3)]
    return {"groups": int(len(r_mpc)), "rank": int((s > 1e-10 * s[0]).sum()),
            "rank_with_one_radius": int((fixed > 1e-10 * fixed[0]).sum()),
            "condition": float(s[0] / s[-1]),
            "variance_inflation_expansion_dipole": [float(full[1 + a, 1 + a] / alone_n[1 + a, 1 + a]) for a in range(3)],
            "variance_inflation_bulk_dipole": [float(full[9 + a, 9 + a] / alone_u[6 + a, 6 + a]) for a in range(3)],
            "correlation_expansion_bulk_by_axis": [float(c) for c in corr]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    H = old.r95._load_h03()
    inp = H.source(old.r95.SELECT)
    ids, mu, emu, cz, v, _, _, _, n, _ = old.catalog()
    j = np.flatnonzero((cz / old.C >= .01) & (cz / old.C <= .10))
    j = j[np.argsort(ids[j])]
    if not np.array_equal(ids[j], inp.ids):
        raise ValueError("selected row drift")
    aux, nn = r104.cf4_windows(r104.load_field())
    ok = aux["ok"]
    _, _, _, _, covc, _ = old.tomography(H, n[j][ok], cz[j][ok], v[j][ok], mu[j][ok], emu[j][ok])
    obs = np.array(nn["observed_coefficients_common_36"])
    coras = json.loads(CORAS.read_text())
    cfg = [c for c in coras["configs"] if c["n_draws"] == 256][0]
    vc = np.array(cfg["sample_covariance_36x36"])
    fields = {"none": np.zeros(36), "2mrs_nn": np.array(nn["b_2mrs_common_refit_36"]),
              "coras_mean": np.array(cfg["analytic_mean_36"])}
    out = {"schema": "htt.r156.cf4_velocity_removal/1", "n_common": int(ok.sum()),
           "coras_n_common": coras["n_common"], "observed_parity_max_abs": float(np.abs(obs - coras["observed_36"]).max()),
           "missing_influence_fraction": nn["missing_abs_influence_fraction_per_window"], "windows": {}}
    cv = covc + vc
    for w, z in enumerate(H.CENTERS):
        row = {}
        for name, s in BLOCKS.items():
            base = parts(obs, covc, w, s)
            row[name] = {}
            for f, b in fields.items():
                nrm, q, k = parts(obs - b, covc, w, s)
                _, qv, _ = parts(obs - b, cv, w, s)
                row[name][f] = {"norm": nrm, "removed_fraction_of_norm": 1 - nrm / base[0],
                                "chi2_measurement": q, "chi2_measurement_plus_velocity": qv, "dof": k,
                                "gaussian_p_measurement_plus_velocity": float(chi2.sf(qv, k))}
            idx = np.arange(9 * w, 9 * w + 9)[s]
            row[name]["coras_velocity_sd_rms"] = float(np.sqrt(np.trace(vc[np.ix_(idx, idx)]) / len(idx)))
            row[name]["measurement_sd_rms"] = float(np.sqrt(np.trace(covc[np.ix_(idx, idx)]) / len(idx)))
        out["windows"][str(z)] = row
    stf = np.concatenate([np.arange(9 * w, 9 * w + 9)[BLOCKS["stf"]] for w in range(4)])
    dip = np.concatenate([np.arange(9 * w, 9 * w + 9)[BLOCKS["dipole"]] for w in range(4)])
    out["joint"] = {}
    for name, idx in (("stf_20", stf), ("dipole_12", dip), ("all_36", np.arange(36))):
        out["joint"][name] = {f: {"chi2_measurement": float((obs - b)[idx] @ np.linalg.solve(covc[np.ix_(idx, idx)], (obs - b)[idx])),
                                  "chi2_measurement_plus_velocity": float((obs - b)[idx] @ np.linalg.solve(cv[np.ix_(idx, idx)], (obs - b)[idx])),
                                  "dof": len(idx)} for f, b in fields.items()}
    sig = old.log_sigma(v[j], emu[j])
    r = cz[j] / 70.0
    out["phy07"] = {"radius": "cz / (70 km/s/Mpc)", "all": design(n[j], r, sig ** -2),
                    "windows": {str(z): design(n[j], r, H.window(cz[j] / old.C, sig, z)) for z in H.CENTERS}}
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
