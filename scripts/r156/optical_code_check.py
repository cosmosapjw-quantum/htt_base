"""Code check: the R100 ray tracer on the regular shear history against K_L and K_D of R155.

The tabulated history (BASS R155 REGULAR_HISTORY.json) is handed to OpticalHistory as a
spatially flat background with shear phi(z) Sigma0 and no structure constants.  Rays are
traced for +Sigma0 and -Sigma0; half the difference keeps the first order.  Its projection
on Sigma0:nn (log distance at fixed observed redshift) and on P Sigma0 n (position drift
over H_0) is compared with the kernels.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from bass.transport.finite_redshift_optics import OpticalHistory
from bass.transport.position_drift_optics import finite_redshift_position_drift

from htt.obsstat import regular_optics as ro
from scripts.r155.commander_tensor import UAS_PER_YEAR_PER_H0
from scripts.r155.regular_optics import R100_REDSHIFTS, load_history

H0_SI = 67.4 / 3.0856775814913673e19


def history(z, phi, e, shear, z_max):
    keep = z <= z_max
    n = -np.log1p(z[keep])[::-1]
    h, f = e[keep][::-1], phi[keep][::-1]
    k = len(n)
    return OpticalHistory(n, h, (h * f)[:, None, None] * shear, np.zeros((k, 3)), np.zeros((k, 3, 3)),
                          h_reference_si=H0_SI)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--history", required=True, type=Path)
    parser.add_argument("--norm", type=float, default=1e-4)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    z, phi, e = load_history(args.history)
    k = ro.kernels(z, phi, e)
    rng = np.random.default_rng(156)
    t = rng.normal(size=(3, 3))
    t = t + t.T
    t -= np.eye(3) * np.trace(t) / 3
    sigma0 = args.norm * t / np.linalg.norm(t)
    n = rng.normal(size=(48, 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    targets = np.array(R100_REDSHIFTS)
    beams = [finite_redshift_position_drift(history(z, phi, e, s * sigma0, 4.0), n, targets,
                                            n_min=-np.log(4.0), rtol=1e-12, atol=1e-15, max_step=0.02)
             for s in (1, -1)]
    log_d = 0.5 * np.log(beams[0].luminosity_distance_mpc / beams[1].luminosity_distance_mpc)
    drift = 0.5 * (beams[0].drift_observed_3d_uasyr - beams[1].drift_observed_3d_uasyr)
    radial = np.einsum("ni,ij,nj->n", n, sigma0, n)
    transverse = n @ sigma0 - radial[:, None] * n
    rows = []
    for i, zz in enumerate(targets):
        k_l = float(radial @ log_d[:, i] / (radial @ radial))
        k_d = float(np.sum(transverse * drift[:, i]) / np.sum(transverse**2) / UAS_PER_YEAR_PER_H0)
        r_l, r_d = float(ro.at(zz, z, k["distance"])), float(ro.at(zz, z, k["drift"]))
        rows.append({"z": float(zz), "K_L_tracer": k_l, "K_L_R155": r_l, "K_D_tracer": k_d, "K_D_R155": r_d,
                     "K_L_difference": k_l - r_l, "K_D_difference": k_d - r_d,
                     "distance_pattern_residual": float(np.abs(log_d[:, i] - k_l * radial).max() / np.abs(radial).max()),
                     "drift_pattern_residual": float(np.abs(drift[:, i] - k_d * UAS_PER_YEAR_PER_H0 * transverse).max()
                                                     / np.abs(transverse).max() / UAS_PER_YEAR_PER_H0)})
        print(rows[-1], flush=True)
    result = {"schema": "htt.r156.optical_code_check/1", "shear_norm": args.norm,
              "history_sha256": hashlib.sha256(args.history.read_bytes()).hexdigest(), "rays": len(n), "rows": rows,
              "max_abs_difference": {"K_L": max(abs(r["K_L_difference"]) for r in rows),
                                     "K_D": max(abs(r["K_D_difference"]) for r in rows)}}
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    print(result["max_abs_difference"])


if __name__ == "__main__":
    main()
