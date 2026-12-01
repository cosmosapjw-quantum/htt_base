"""l = 2 E-type proper motion of the four R98 Quaia shells against the regular-class ceiling.

The 16-coefficient VSH fit (glide, spin, E2, B2) of each shell and its delete-one patch
covariance are those of R98.  The E2 coefficients are mapped to the trace-free tensor S of
the field P S n (P the tangent projector), by regression of that field on the same
templates, and compared with H_0 K_D(z) Sigma0 with |Sigma0|_F at the CMB limit.  Errors
come from the delete-one patch jackknife (48 patches, shared by the 16 coefficients).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from scripts.r69.gaia_e2_b2 import templates
from scripts.r103 import gaia_frame_curvature as g
from scripts.r106 import gaia_null_refit as r106
from scripts.r108.common import sha256_file

SQ2, SQ6 = np.sqrt(2.), np.sqrt(6.)
BASIS = np.array([np.diag([-1, -1, 2]) / SQ6, np.diag([1, -1, 0]) / SQ2,
                  [[0, 1, 0], [1, 0, 0], [0, 0, 0]] / SQ2, [[0, 0, 1], [0, 0, 0], [1, 0, 0]] / SQ2,
                  [[0, 0, 0], [0, 0, 1], [0, 1, 0]] / SQ2])


def tensor_map(n=4000, seed=0):
    """E2 coefficients -> components on BASIS (Frobenius orthonormal), and the regression residual."""
    rng = np.random.default_rng(seed)
    ra, sd = rng.uniform(0, 2 * np.pi, n), rng.uniform(-1, 1, n)
    dec = np.arcsin(sd)
    unit, B = templates(ra, dec)
    n_hat = np.stack((np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), sd), 1)
    east = np.stack((-np.sin(ra), np.cos(ra), 0 * ra), 1)
    north = np.stack((-sd * np.cos(ra), -sd * np.sin(ra), np.cos(dec)), 1)
    cols = np.array([np.stack(((n_hat @ S * east).sum(1), (n_hat @ S * north).sum(1)), 1).ravel() for S in BASIS]).T
    X = B.reshape(-1, 16)
    c, *_ = np.linalg.lstsq(X, cols, rcond=None)
    residual = float(np.abs(X @ c - cols).max())
    outside = float(np.abs(np.delete(c, np.arange(6, 11), axis=0)).max())
    return np.linalg.inv(c[6:11]), residual, outside


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--optics", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    optics = json.loads(args.optics.read_text())
    limit, h0 = optics["shear_norm_limit_95"], optics["h0_uas_per_year"]
    zs = np.array([r["z"] for r in optics["redshifts"]])
    kd = np.array([r["drift_kernel"] for r in optics["redshifts"]])
    src, meta, f, s, nsrc = r106.load_r98()
    z = np.asarray(src["redshift_bin_medians"])
    full, one, _, _ = g.shared_patch_refits(f, s)
    to_s, residual, outside = tensor_map()
    rows = []
    for k in range(4):
        a = full[k, 6:11]
        cov = g.delete_covariance(one[:, k, 6:11], len(one), 1)
        t, ct = to_s @ a, to_s @ cov @ to_s.T
        fisher = np.linalg.inv(f[k].sum(axis=0))[6:11, 6:11] * 1e6
        kdz = float(np.interp(z[k], zs, kd))
        ceiling_tensor = h0 * kdz * limit
        rows.append({
            "z_median": float(z[k]), "drift_kernel": kdz, "E2_coefficients_uas_yr": a.tolist(),
            "E2_jackknife_se": np.sqrt(np.diag(cov)).tolist(),
            "E2_catalogue_se": np.sqrt(np.diag(fisher)).tolist(),
            "tensor_norm_uas_yr": float(np.linalg.norm(t)),
            "tensor_norm_se_rms_component": float(np.sqrt(np.trace(ct) / 5)),
            "noise_expected_norm": float(np.sqrt(np.trace(ct))),
            "chi2_vs_zero_5": float(a @ np.linalg.solve(cov, a)),
            "max_ceiling_drift_uas_yr": float(ceiling_tensor / np.sqrt(2)),
            "ceiling_tensor_norm_uas_yr": float(ceiling_tensor),
            "norm_over_ceiling": float(np.linalg.norm(t) / ceiling_tensor),
            "se_over_ceiling": float(np.sqrt(np.trace(ct) / 5) / ceiling_tensor)})
    out = {"schema": "htt.r156.gaia_shell_e2/1", "h0_uas_per_year": h0, "shear_norm_limit_95": limit,
           "tensor_map_max_residual": residual, "tensor_map_outside_E2": outside, "shells": rows,
           "optics_sha256": sha256_file(args.optics), "patch_cache_sha256": meta["sha256"]}
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
