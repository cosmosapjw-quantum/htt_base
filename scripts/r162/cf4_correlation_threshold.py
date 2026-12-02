"""Invert the R161 conditional discrepancy bound at fixed reference cuts."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.linalg import cholesky, solve_triangular, svdvals
from scipy.optimize import brentq
from scipy.stats import chi2

from scripts.r161.cross_covariance import minimum_discrepancy


def critical_correlation(residual, first, second, reference):
    """Find the smallest admissible whitened cross norm attaining q <= reference."""
    if not np.isfinite(reference) or reference < 0:
        raise ValueError("reference must be finite and nonnegative")
    d = np.asarray(residual, dtype=float)
    a = np.asarray(first, dtype=float)
    b = np.asarray(second, dtype=float)

    def gap(rho):
        return minimum_discrepancy(d, a, b, rho).minimum - reference

    if gap(0.0) <= 0:
        rho, status = 0.0, "attained_at_independence"
    elif gap(1.0) > 0:
        return {"status": "unattainable_on_unit_ball", "rho": None}
    else:
        rho = brentq(gap, 0.0, 1.0, xtol=1e-13)
        status = "boundary_attained"

    witness = minimum_discrepancy(d, a, b, rho)
    la, lb = cholesky(a, lower=True), cholesky(b, lower=True)
    left = solve_triangular(la, witness.cross_block, lower=True)
    norm = svdvals(solve_triangular(lb, left.T, lower=True))[0]
    # For any direction w, its maximum residual variance is at most a+b+2 rho sqrt(ab).
    # Cauchy-Schwarz in the residual covariance then bounds rho from below for every
    # feasible cross block. The optimizing w supplies a matching lower certificate.
    lower = 0.0
    if rho > 0:
        w = witness.dual_direction
        va, vb = float(w @ a @ w), float(w @ b @ w)
        lower = max(0.0, ((w @ d)**2 / reference - va - vb) / (2 * np.sqrt(va * vb)))
    return {"status": status, "rho": float(rho), "quadratic": witness.minimum,
            "directional_lower_bound": float(lower),
            "whitened_witness_norm": float(norm),
            "witness_relative_residual": witness.witness_relative_residual}


def application(source, levels):
    contents = source.read_bytes()
    d = json.loads(contents)
    if (d.get("schema") != "htt.r161.r160-stf-input/1"
            or d.get("map") != "2MPP_redshift" or d.get("n_groups") != 21185
            or d.get("stf_indices") != [9 * i + j for i in range(4) for j in range(4, 9)]
            or d.get("conditional_coras_realizations") != 256
            or d.get("group_id_order_sha256") !=
            "005c7bed2203e65428caad910690beef6d1a4789a83aebca758af6eecb4f508d"):
        raise ValueError("expected R161 four-window sample-matched R160 STF blocks")
    rows = []
    for level in levels:
        if not 0 < level < 1:
            raise ValueError("reference probability must lie strictly between 0 and 1")
        cut = float(chi2.ppf(level, 20))
        row = critical_correlation(d["residual"], d["measurement_covariance"],
                                   d["map_proxy_covariance"], cut)
        rows.append({"reference_probability": level, "chi2_20_reference": cut, **row})
    return {"schema": "htt.r162.cf4-conditional-threshold/1",
            "input_sha256": hashlib.sha256(contents).hexdigest(),
            "group_id_order_sha256": d["group_id_order_sha256"],
            "n_groups": d["n_groups"], "references": rows,
            "scope": "Attainability for the fixed measurement and CORAS proxy marginals. "
                     "The chi-square quantiles are reference cuts. Physical calibration and "
                     "the actual cross covariance remain independent inputs."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--levels", type=float, nargs="+", default=[.50, .90, .95, .99])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(application(args.input, args.levels), indent=2, allow_nan=False)
    if args.output is None:
        print(result)
    else:
        args.output.write_text(result + "\n")


if __name__ == "__main__":
    main()
