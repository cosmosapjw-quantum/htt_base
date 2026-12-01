"""The P1 apparent-amplitude functionals evaluated at a physical anchor.

P1 (CONTINUATION_20261018/P1) carries 2048 equally weighted joint draws of the apparent
CF4 quadrupole amplitude A_j = |STF_app| / H_app in four depth windows, and evaluates
them against declared anchors B.  R155 supplies a physical value for one sector: the
regular homogeneous shear cannot produce an apparent amplitude above

    B_j = |K_L(z_j)| * L,

with L the limit on the present shear norm from the Commander temperature quadrupole and
K_L the distance kernel (REGULAR_OPTICS.json).  The H03 basis is orthonormal in the
Frobenius product, so A_j and B_j are norms of the same kind.

The script applies the P1 functions themselves.  It bounds one sector only; tilt,
vorticity, decaying modes, inhomogeneity and survey systematics keep unknown mass one.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

from scripts.r103.p1_joint_patterns import ARRAY, ARRAY_SHA

ROOT = Path(__file__).resolve().parents[2]
P1_MODULE = ROOT / ARRAY.parents[1] / "functional_sensitivity.py"


def p1_functions():
    spec = importlib.util.spec_from_file_location("p1_functional_sensitivity", P1_MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.anchored_score, module.floor_depth


def analyze(tensor_path, optics_path):
    raw = (ROOT / ARRAY).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARRAY_SHA:
        raise ValueError("the P1 array is not the registered one")
    with np.load(ROOT / ARRAY, allow_pickle=False) as bundle:
        q, weights, centers = bundle["q_app"], bundle["weights"], bundle["centers"]
        floors, stored = bundle["floors"], bundle["floor_depth_app_ratios"]
    if q.shape != (2048, 4) or not np.all(weights == 1 / 2048):
        raise ValueError("unexpected P1 draws or weights")
    anchored_score, floor_depth = p1_functions()
    tensor = json.loads(Path(tensor_path).read_text())
    optics = json.loads(Path(optics_path).read_text())
    limits = tensor["estimates"]["T"]["shear_norm_upper_limit"]
    kernel = {w["z_centre"]: w["regular_ceiling"] / optics["shear_norm_limit_95"]
              for w in optics["p1_apparent_stf_against_kernel_ceiling"]["windows"]}
    k = np.array([kernel[float(c)] for c in centers])
    variants = {}
    for level in ("p95", "p99"):
        for prior in ("flat_tensor_prior", "flat_norm_prior"):
            anchor = k * limits[level][prior]
            score = np.column_stack([anchored_score(q[:, j], anchor[j]) for j in range(4)])
            variants[f"{level}_{prior}"] = {
                "anchor_by_window": anchor.tolist(),
                "strict_mass_score_gt_1_by_window": (score > 1).mean(axis=0).tolist(),
                "score_min_by_window": score.min(axis=0).tolist(),
                "score_median_by_window": np.median(score, axis=0).tolist(),
                "regular_share_of_amplitude_max_by_window": (1 / score.min(axis=0)).tolist(),
                "regular_share_of_amplitude_max_any_window": float(1 / score.min())}
    # The floor-depth functional at the physical anchor: the floor B * delta never binds.
    reference = float(k[0] * limits["p95"]["flat_tensor_prior"])
    plain = q[:, 1:] / q[:, :1]
    depth = []
    for floor in floors:
        contrast = floor_depth(q, reference, floor)
        depth.append({"floor": float(floor), "amplitude_floor": reference * float(floor),
                      "max_abs_difference_from_plain_ratio": float(np.abs(contrast - plain).max())})
    binding = float(q.min() / reference)
    return {
        "schema": "htt.r155.p1_anchor/1",
        "inputs": {"p1_array_sha256": ARRAY_SHA,
                   "tensor_sha256": hashlib.sha256(Path(tensor_path).read_bytes()).hexdigest(),
                   "optics_sha256": hashlib.sha256(Path(optics_path).read_bytes()).hexdigest()},
        "window_centres": centers.tolist(), "distance_kernel_abs": k.tolist(),
        "n_draws": int(len(q)), "weight": 1 / 2048,
        "anchor_variants": variants,
        "floor_depth_at_physical_anchor": {
            "anchor": reference, "rows": depth,
            "floor_needed_to_bind_any_draw": binding,
            "declared_anchor_range_of_p1": [0.025, 0.1],
            "stored_p1_contrasts_shape": list(stored.shape)},
        "regular_sector_interval_95": {
            "shear_norm": [0.0, limits["p95"]["flat_tensor_prior"]],
            "sigma2_std": [0.0, limits["p95"]["flat_tensor_prior"] ** 2 / 6.0]},
        "unknown_mass_of_other_sectors": 1.0,
        "reading": "In every draw and window the apparent amplitude exceeds what a regular "
                   "homogeneous shear can produce; the regular share of the amplitude is below "
                   "the stated maximum. The anchor comes from the CMB and is independent of the "
                   "CF4 source. It does not measure x_C: the other sectors stay unmeasured.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tensor", required=True, type=Path)
    parser.add_argument("--optics", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    result = analyze(args.tensor, args.optics)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    for name, row in result["anchor_variants"].items():
        print(name, "min score", [round(v) for v in row["score_min_by_window"]],
              "max regular share", f"{row['regular_share_of_amplitude_max_any_window']:.2e}")
    print("floor needed to bind", round(result["floor_depth_at_physical_anchor"]["floor_needed_to_bind_any_draw"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
