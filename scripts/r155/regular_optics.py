"""Distance and position-drift kernels of the regular shear history, with CMB ceilings.

The kernels K_L(z) and K_D(z) of htt/obsstat/regular_optics.py are evaluated on the late
shear history of the independent scalar system (BASS research/r155, REGULAR_HISTORY.json)
and multiplied by the 95 % limit on the present shear norm from the Commander temperature
quadrupole.  No optical datum enters: every number is a prediction that the CF4, Gaia and
quasar analyses can test as a null.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from htt.obsstat import regular_optics as ro
from scripts.r155.commander_tensor import UAS_PER_YEAR_PER_H0

# The redshifts of the R100 kernel tables, the P1 window centres and the Quaia shells.
R100_REDSHIFTS = (0.01, 0.025, 0.04, 0.045, 0.06, 0.065, 0.08, 0.085, 0.10,
                  0.50, 0.596, 1.00, 1.171, 1.761, 2.00, 2.461)
MAGNITUDES = 5.0 / np.log(10.0)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_history(path):
    history = json.loads(Path(path).read_text())
    if history["schema"] != "bass.r155.regular_history/1":
        raise ValueError("expected the regular history of the scalar system")
    c = history["cosmology"]
    z = np.asarray(history["z"])
    e = ro.flat_expansion(z, c["omega_m_h2"], c["omega_lambda_h2"],
                          c["omega_gamma_h2"] + c["omega_nu_h2"])
    return z, np.asarray(history["shear_over_today"]), e


def analyze(history_path, tensor_path, p1_path=None):
    z, phi, e = load_history(history_path)
    k = ro.kernels(z, phi, e)
    tensor = json.loads(Path(tensor_path).read_text())
    limit = tensor["estimates"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
    rows = []
    for zz in R100_REDSHIFTS:
        k_l, k_d = float(ro.at(zz, z, k["distance"])), float(ro.at(zz, z, k["drift"]))
        rows.append({
            "z": zz, "shear_over_today": float(np.interp(zz, z, phi)),
            "shear_integral": float(ro.at(zz, z, k["shear_integral"])),
            "h0_comoving_distance": float(ro.at(zz, z, k["comoving_distance"])),
            "distance_kernel": k_l, "drift_kernel": k_d,
            "finite_z_remainder": {"distance": k_l + 1.0, "drift": k_d - 1.0},
            "ceiling_95": {
                "apparent_hubble_stf_over_h_norm": abs(k_l) * limit,
                "distance_modulus_max_mag": MAGNITUDES * abs(k_l) * ro.MAX_RADIAL * limit,
                "distance_modulus_rms_mag": MAGNITUDES * abs(k_l) * ro.RMS_RADIAL * limit,
                "drift_max_uas_per_year": UAS_PER_YEAR_PER_H0 * abs(k_d) * ro.MAX_TRANSVERSE * limit,
                "drift_rms_uas_per_year": UAS_PER_YEAR_PER_H0 * abs(k_d) * ro.RMS_TRANSVERSE * limit}})
    result = {
        "schema": "htt.r155.regular_optics/1",
        "inputs": {"history_sha256": sha(history_path), "tensor_sha256": sha(tensor_path)},
        "law": {"distance": "d ln D_L(z, n) = K_L(z) Sigma0:nn at fixed observed redshift",
                "drift": "dn/dt = H_0 K_D(z) (1 - nn) Sigma0 n for comoving source and observer",
                "today": {"K_L": -1.0, "K_D": 1.0},
                "order": "first order in the shear, zeroth order in the structure scale"},
        "shear_norm_limit_95": limit, "h0_uas_per_year": UAS_PER_YEAR_PER_H0,
        "redshifts": rows,
        "kernel_range_z_le_2p461": {
            name: [float(k[name][z <= 2.461].min()), float(k[name][z <= 2.461].max())]
            for name in ("distance", "drift")},
        "scope": "Regular homogeneous class only. Tilt, vorticity, decaying modes and "
                 "inhomogeneity are outside it. The numbers are ceilings from the CMB, not "
                 "measurements of any optical data set.",
    }
    if p1_path is not None:
        with np.load(p1_path, allow_pickle=False) as bundle:
            centers, q_app, weights = bundle["centers"], bundle["q_app"], bundle["weights"]
        windows = []
        for j, centre in enumerate(centers):
            ceiling = abs(float(ro.at(centre, z, k["distance"]))) * limit
            order = np.argsort(q_app[:, j])
            median = float(q_app[order, j][np.searchsorted(np.cumsum(weights[order]), 0.5)])
            windows.append({"z_centre": float(centre), "regular_ceiling": ceiling,
                            "apparent_over_ceiling_min": float(q_app[:, j].min() / ceiling),
                            "apparent_over_ceiling_median": median / ceiling})
        result["p1_apparent_stf_against_kernel_ceiling"] = {
            "p1_arrays_sha256": sha(p1_path), "windows": windows,
            "note": "COMMANDER_TENSOR.json used the larger factor sigma(z)/sigma(0) in place "
                    "of |K_L|; the ratios here are the ones that follow from the distance law."}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--history", required=True, type=Path)
    parser.add_argument("--tensor", required=True, type=Path)
    parser.add_argument("--p1-arrays", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    result = analyze(args.history, args.tensor, args.p1_arrays)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    for row in result["redshifts"]:
        print(f"{row['z']:6.3f}  K_L {row['distance_kernel']:+.4f}  K_D {row['drift_kernel']:+.4f}  "
              f"drift_max {row['ceiling_95']['drift_max_uas_per_year']:.3e} uas/yr")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
