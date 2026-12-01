"""Count-dipole table of RACS and NVSS against the kinematic expectation.

Reads the output of scripts/r108/radio_racs_dipole.py.  The offset in units of the Poisson
covariance is the quadratic form of (measured - kinematic) with three degrees of freedom;
clustering, systematic and mask terms are not in that covariance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--racs", type=Path, required=True)
    p.add_argument("--q-norm", type=float, default=3.4e-5, help="bound on |Q| of the regular class")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    d = json.loads(args.racs.read_text())
    ra, dec = np.radians(d["assumptions"]["cmb_direction_radec_deg"])
    n = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    rows = []
    for sample, block in d.items():
        if not isinstance(block, dict):
            continue
        for sel in ("count_dipole_integrated_selection", "count_dipole_peak_selection"):
            for model in ("mono_dipole", "mono_dipole_quadrupole"):
                r = block.get(sel, {}).get(model)
                if not r:
                    continue
                v, c, k = (np.array(r["dipole_xyz"]), np.array(r["cov_dipole_poisson"]),
                           np.array(r["kinematic_expected_xyz"]))
                q = float((v - k) @ np.linalg.solve(c, v - k))
                rows.append({"sample": sample, "selection": sel, "model": model,
                             "amplitude": float(np.linalg.norm(v)), "kinematic_amplitude": float(np.linalg.norm(k)),
                             "ratio": float(np.linalg.norm(v) / np.linalg.norm(k)),
                             "ra_deg": float(np.degrees(np.arctan2(v[1], v[0])) % 360),
                             "dec_deg": float(np.degrees(np.arcsin(v[2] / np.linalg.norm(v)))),
                             "angle_to_cmb_deg": float(np.degrees(np.arccos(v @ n / np.linalg.norm(v)))),
                             "along_cmb": float(v @ n), "along_cmb_poisson_se": float(np.sqrt(n @ c @ n)),
                             "pearson_dispersion": r.get("pearson_dispersion"),
                             "quadratic_vs_kinematic_poisson_3": q,
                             "poisson_only_gaussian_tail": float(chi2.sf(q, 3))})
    out = {"schema": "htt.r156.radio_table/1", "regular_class_Q_bound": args.q_norm,
           "tilt_minus_boost_relative_bound": 0.8 * args.q_norm, "rows": rows}
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    for r in rows:
        print(r["sample"], r["selection"][13:17], r["model"], "%.4f ratio %.2f angle %.0f Q %.1f tail %.1e disp %s" % (
            r["amplitude"], r["ratio"], r["angle_to_cmb_deg"], r["quadratic_vs_kinematic_poisson_3"],
            r["poisson_only_gaussian_tail"], r["pearson_dispersion"]))


if __name__ == "__main__":
    main()
