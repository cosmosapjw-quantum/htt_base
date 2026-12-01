"""S03: least anchored score of the P1 functional under depth and selection variants.

Every variant is refitted from the CF4 source table of H03 (35,970 groups): four redshift
windows, nine coefficients each, joint 36 x 36 covariance under the H03 diagonal noise
law.  The 2048 registered Sobol draws are pushed through each refit, and the P1 functions
give A_j = |STF_app| / H_app and the score A_j / B_j at the physical anchor
B_j = |K_L(z_j)| L of R155.

Selection variants are those of H03 and P1: the north-weighted fit, the deletion of one
method family, the deletion of one of twelve sky patches.  A density envelope with
bounded ratio (P1, section 4) keeps the support of the draws, so it cannot change the
least score; it is not a separate row.  Depth variants change the width of the Gaussian
redshift windows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "docs/research_program/observational_publication_20261015"
P1 = P / "CONTINUATION_20261018/P1"
SOURCE = (P.parent / "theory_obs_application_20261015/loop6_kinematics/results"
          / "cf4_rawgroup_appHubble_STF2_pooled_methods_v2/selected_source_observables.npz")
sys.path[:0] = [str(P1), str(P1 / "source")]

import functional_sensitivity as fs  # noqa: E402
import h03_tomography as h  # noqa: E402


def refit(src, d, sig, design, velocity, **window):
    theta, linear, size = [], [], []
    for centre in h.CENTERS:
        fit = h.fit(design, velocity, h.window(src.z, sig, centre, **window))
        theta.append(fit["theta"])
        linear.append(fit["A"])
        size.append(fit["nactive"])
    return np.array(theta), h.joint_covariance(np.concatenate(linear), sig)[0], size


def evaluate(theta, covariance, anchors):
    draws = fs.joint_draws(theta, covariance)
    app = fs.ratio(draws)
    out = {"amplitude_fit": fs.ratio(theta).tolist(),
           "amplitude_q05_q50_q95": np.quantile(app, [0.05, 0.5, 0.95], axis=0).tolist(), "anchors": {}}
    for name, anchor in anchors.items():
        score = np.column_stack([fs.anchored_score(app[:, j], anchor[j]) for j in range(4)])
        out["anchors"][name] = {"least_score": float(score.min()),
                                "least_score_by_window": score.min(axis=0).tolist(),
                                "fit_score_by_window": (fs.ratio(theta) / anchor).tolist(),
                                "mass_score_gt_1_by_window": (score > 1).mean(axis=0).tolist(),
                                "mass_score_gt_10_by_window": (score > 10).mean(axis=0).tolist()}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tensor", required=True, type=Path)
    parser.add_argument("--anchor", required=True, type=Path, help="P1_ANCHOR.json (kernel per window)")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    limits = json.loads(args.tensor.read_text())["estimates"]["T"]["shear_norm_upper_limit"]
    kernel = np.array(json.loads(args.anchor.read_text())["distance_kernel_abs"])
    anchors = {f"{level}_{prior}": kernel * limits[level][prior] for level in ("p95", "p99")
               for prior in ("flat_tensor_prior", "flat_norm_prior")}
    src = h.source(args.source)
    d = h.proxy_distance(src.mu)
    sig = h.working_sigma(d, src.e_mu)
    design, velocity = h.velocity_design(d, src.n), h.C_KM_S * src.z
    patches = h.patch_id(src.n)
    variants = {"base": {}, "north_weighted_0.6": {"n": src.n, "alpha": 0.6}}
    for width in (0.008, 0.016):
        variants[f"window_width_{width:g}"] = {"bandwidth": width}
    for m in h.METHODS:
        variants[f"without_method_{m}"] = {"active": src.method != m}
    for k in range(12):
        variants[f"without_patch_{k:02d}"] = {"active": patches != k}
    rows = {}
    for name, window in variants.items():
        theta, covariance, size = refit(src, d, sig, design, velocity, **window)
        rows[name] = {"groups_by_window": size, **evaluate(theta, covariance, anchors)}
        main_row = rows[name]["anchors"]["p95_flat_tensor_prior"]
        print(f"{name:>22} least {main_row['least_score']:9.1f}", [round(v) for v in main_row["least_score_by_window"]],
              flush=True)
    with np.load(P1 / "results/paired_functional_arrays.npz", allow_pickle=False) as z:
        theta, covariance, _ = refit(src, d, sig, design, velocity)
        gap = float(np.max(np.abs(fs.ratio(fs.joint_draws(theta, covariance)) / z["q_app"] - 1)))
    result = {"schema": "htt.r156.p1_variants/1",
              "inputs": {"source_sha256": h.digest(args.source),
                         "tensor_sha256": hashlib.sha256(args.tensor.read_bytes()).hexdigest(),
                         "anchor_sha256": hashlib.sha256(args.anchor.read_bytes()).hexdigest()},
              "base_refit_against_registered_draws_max_relative": gap,
              "anchors": {k: v.tolist() for k, v in anchors.items()}, "variants": rows,
              "least_score_over_variants": {a: min((r["anchors"][a]["least_score"], n) for n, r in rows.items())
                                            for a in anchors}}
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    print(result["least_score_over_variants"], "base refit gap", gap)


if __name__ == "__main__":
    main()
