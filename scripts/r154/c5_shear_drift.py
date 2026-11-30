#!/usr/bin/env python3
"""R154 C5: does the integrated shear account for the drift of CDM p*a to z = 0?

For a free stream d ln(p a)/d eta = -Sigma_ab n_a n_b.  For free-streaming neutrinos
Pi_ab/E = -(8/15) * integral(Sigma_ab) at first order, so the drift must equal
(15/8) (change of neutrino Pi/E)_ab n_a n_b up to second order in the shear.
"""
import argparse
import json
import math

import numpy as np


def kv(path):
    return dict(x.strip().split("=", 1) for x in open(path) if "=" in x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--c5", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    runs = json.load(open(a.c5))["runs"]
    u = np.array([3, 1, -2]) / math.sqrt(14)
    rows = {}
    for t in ("VIIh_cdm1e-05_plasma_host", "VIIh_cdm0.0001_plasma_host",
              "VIIh_cdm0.0001_plasma2_host", "VIIh_cdm0.001_plasma_host"):
        p = [np.array([float(x) for x in kv(f"{a.work}/{t}/{s}_state.txt").get(
            "neutrino_pi_over_e", "0 0 0 0 0 0").split()]) for s in ("initial", "final")]
        d = p[1] - p[0]
        m = np.array([[d[0], d[3], d[4]], [d[3], d[1], d[5]], [d[4], d[5], d[2]]])
        want, got = 15 / 8 * float(u @ m @ u), runs[t]["cdm_p_times_a_ratio_minus_1"]
        rows[t] = {"predicted_from_integrated_shear": want, "measured": got, "residual": got - want}
    with open(a.out, "w") as f:
        json.dump({"schema": "htt.r154.c5_shear_drift/1", "runs": rows}, f, indent=1)
        f.write("\n")
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
