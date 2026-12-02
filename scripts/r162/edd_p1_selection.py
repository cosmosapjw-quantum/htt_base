"""Source-locked EDD four-window apparent-distance sensitivity, using R156 estimators."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np



def digest_ids(ids):
    return hashlib.sha256(np.asarray(ids, dtype="<i8").tobytes()).hexdigest()


def selection_cases(src, h):
    yield "base", {}
    yield "north_weighted_0.6", {"n": src.n, "alpha": .6}
    for width in (.008, .016):
        yield f"window_width_{width:g}", {"bandwidth": width}
    for method in h.METHODS:
        yield f"without_method_{method}", {"active": src.method != method}
    patches = h.patch_id(src.n)
    for patch in range(12):
        yield f"without_patch_{patch:02d}", {"active": patches != patch}


def summarize(scores, weights):
    if (scores.shape != (weights.size, 4) or not np.isfinite(scores).all()
            or not np.isfinite(weights).all() or np.any(weights < 0)
            or not np.isclose(weights.sum(), 1.0)):
        raise ValueError("a complete normalized four-window finite law is required")
    strict = scores > 1
    return {
        "minimum_by_window": scores.min(axis=0).tolist(),
        "strict_mass_by_window": (weights @ strict).tolist(),
        "strict_mass_all_four_gt_1": float(weights @ strict.all(axis=1)),
        "strict_mass_all_four_gt_10": float(weights @ (scores > 10).all(axis=1)),
        "threshold_1_tie_mass_any_window": float(weights @ (scores == 1).any(axis=1)),
    }


def main():
    from scripts import cf4_release as edd
    from scripts.r156 import p1_variants as pv

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=edd.DROPIN / "selected_source_observables_edd.npz")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    h, fs = pv.h, pv.fs
    r155 = pv.P / "R155_CLOUD_CONVERGENT_CLOSURE_20261201"
    r158 = pv.P / "R158_CF4_EDD_RELEASE_20261201"
    anchor_file = r155 / "P1_ANCHOR.json"
    tensor_file = r155 / "COMMANDER_TENSOR.json"
    old_variants = pv.P / "R156_LOCAL_R155_EXECUTION_20261201/J4/P1_VARIANTS_PROVISIONAL.json"
    base158 = r158 / "CORE/CF4_P1_RESULTS.json"
    archive = pv.P1 / "results/paired_functional_arrays.npz"
    anchor = json.loads(anchor_file.read_text())
    limits = json.loads(tensor_file.read_text())["estimates"]["T"]["shear_norm_upper_limit"]
    if h.digest(tensor_file) != anchor["inputs"]["tensor_sha256"]:
        raise ValueError("anchor and tensor authority mismatch")
    if h.digest(archive) != anchor["inputs"]["p1_array_sha256"]:
        raise ValueError("registered quadrature archive mismatch")
    kernel = np.asarray(anchor["distance_kernel_abs"])
    if tuple(anchor["window_centres"]) != tuple(h.CENTERS):
        raise ValueError("anchor window ordering mismatch")
    bodies = {f"{level}_{prior}": kernel * limits[level][prior]
              for level in ("p95", "p99") for prior in ("flat_tensor_prior", "flat_norm_prior")}
    expected = json.loads((r158 / "INPUT_HASHES.json").read_text())
    source_hash = h.digest(args.source)
    if source_hash != expected[str(edd.DROPIN / "selected_source_observables_edd.npz")]["sha256"]:
        raise ValueError("EDD selected source differs from the registered release")
    with np.load(args.source, allow_pickle=False) as f:
        src = h.Input(*(f[k].copy() for k in ("z_CMB", "dmzp", "e_dmzp", "n_J2000", "method_family", "group_id")))
    if (len(src.ids) != 35932 or not np.all(np.diff(src.ids) > 0)
            or not np.all((edd.Z_MIN <= src.z) & (src.z <= edd.Z_MAX))
            or not np.allclose(np.linalg.norm(src.n, axis=1), 1, rtol=0, atol=5e-12)):
        raise ValueError("unexpected EDD group identity, redshift selection or directions")
    original = h.source(pv.SOURCE)
    history = json.loads(old_variants.read_text())
    ref = json.loads(base158.read_text())["P1"]
    registered = json.loads((pv.P1 / "source/H03_SOURCE_TOMOGRAPHY.json").read_text())
    mu0 = np.array([win["theta9"] for win in registered["monopole_dipole_STF2_windows"]])
    c0 = np.array(registered["joint_covariance_36x36"])
    with np.load(archive, allow_pickle=False) as z:
        weights = z["weights"].copy()
        floors = z["floors"].copy()
        raw = z["draws"]
        registered_draw_difference = float(np.max(np.abs(fs.joint_draws(mu0, c0) - raw)))
    if not np.array_equal(weights, np.full(2048, 1/2048)) or registered_draw_difference > 1e-9:
        raise ValueError("registered common draw coordinates not reproduced")
    d = h.proxy_distance(src.mu)
    sig = h.working_sigma(d, src.e_mu)
    design, y = h.velocity_design(d, src.n), h.C_KM_S * src.z
    common, new_ix, old_ix = np.intersect1d(src.ids, original.ids, return_indices=True)
    historical_cases = dict(selection_cases(original, h))
    rows, baseline = {}, {}
    for name, options in selection_cases(src, h):
        theta, cov, size = pv.refit(src, d, sig, design, y, **options)
        draws = fs.joint_draws(theta, cov)
        app = fs.ratio(draws)
        selected = src.ids[options.get("active", np.ones(src.ids.size, dtype=bool))]
        previous_active = historical_cases[name].get("active", np.ones(original.ids.size, dtype=bool))
        previous = original.ids[previous_active]
        row = {"groups_by_window": size, "ordered_active_id_sha256": digest_ids(selected),
               "historical_active_count": int(previous.size),
               "historical_ordered_active_id_sha256": digest_ids(previous),
               "shared_active_ids_with_historical_variant": int(np.intersect1d(selected, previous).size),
               "amplitude_median_by_window": np.median(app, axis=0).tolist(),
               "anchors": {key: summarize(app / b, weights) for key, b in bodies.items()}}
        primary = app / bodies["p95_flat_tensor_prior"]
        old_min = history["variants"][name]["anchors"]["p95_flat_tensor_prior"]["least_score"]
        row["old_minimum_p95_flat_tensor"] = old_min
        row["edd_minus_old_minimum_p95_flat_tensor"] = float(primary.min() - old_min)
        row["smallest_score_all_draws_windows_p95_flat_tensor"] = float(primary.min())
        common_anchor = float(bodies["p95_flat_tensor_prior"][0])
        common_scores = app / common_anchor
        plain = app[:, 1:] / app[:, :1]
        row["registered_common_anchor_depth"] = {}
        for floor in floors:
            depth = fs.floor_depth(app, common_anchor, floor)
            row["registered_common_anchor_depth"][str(floor)] = {
                "median_relative_to_first_window": np.median(depth, axis=0).tolist(),
                "max_abs_difference_from_plain_ratio": float(np.max(np.abs(depth - plain)))}
        row["window_specific_anchor_median_score_ratios"] = np.median(
            primary[:, 1:] / primary[:, :1], axis=0).tolist()
        # Illustrative higher floors expose where the statistic responds to clipping.
        # The registered sensitivity range is 0.1--1.5.
        row["exploratory_depth_floor"] = {}
        for floor in (500., 1000.):
            clipped = fs.floor_depth(app, common_anchor, floor)
            row["exploratory_depth_floor"][str(floor)] = {
                "any_clipped_mass": float(weights @ (common_scores < floor).any(axis=1)),
                "max_abs_change_from_plain_ratio": float(np.max(np.abs(clipped - plain))),
                "median_relative_to_first_window": np.median(clipped, axis=0).tolist()}
        rows[name] = row
        if name == "base":
            theta_gap = float(np.max(np.abs(theta - ref["H03_theta_4x9"])))
            cov_gap = float(np.max(np.abs(cov - ref["H03_covariance_36x36"])))
            actual = {str(t): float(weights @ (app > t).all(1)) for t in (.03, .04, .05, .06)}
            if (theta_gap > 1e-9 or cov_gap > 1e-9 or
                    any(v != ref["q_app_tail"][k]["all"] for k, v in actual.items())):
                raise ValueError("failed independent R158 H03 coefficient/covariance/tail comparison")
            baseline = {"R158_max_absolute_theta_difference": theta_gap,
                        "R158_max_absolute_covariance_difference": cov_gap,
                        "unanchored_all_four_tail_mass_reproduced": actual}
    report = {"schema": "htt.r162.edd-p1-selection/1", "source": "edd_20261201",
              "n_groups": int(len(src.ids)), "historical_groups": int(len(original.ids)),
              "group_overlap": int(common.size),
              "method_changed_within_common_ids": int(np.sum(src.method[new_ix] != original.method[old_ix])),
              "edd_id_sha256": digest_ids(src.ids), "old_id_sha256": digest_ids(original.ids),
              "source_sha256": source_hash, "historical_source_sha256": h.digest(pv.SOURCE),
              "historical_variant_result_sha256": h.digest(old_variants),
              "tensor_sha256": h.digest(tensor_file), "anchor_sha256": h.digest(anchor_file),
              "R158_result_sha256": h.digest(base158), "registered_draw_archive_sha256": h.digest(archive),
              "registered_coordinate_replay_max_abs": registered_draw_difference,
              "n_draws": 2048, "equal_weights": True, "sobol_scramble_seed": fs.SEED,
              "centres_z": list(h.CENTERS), "default_width_z": h.WIDTH,
              "source_working_covariance": "shared four-window 36D fit to cz with diagonal assumed source velocity variance",
              "anchors": {k: v.tolist() for k, v in bodies.items()}, "baseline_check": baseline,
              "variants": rows,
              "scope": "Ratios of apparent finite-law coefficients to independent R155 regular-mode centre anchors. "
                       "The same centre anchors are held fixed for width and deletion variants. The depth ratio "
                       "is an apparent score ratio. Physical occupancy and unexplained-sector probability are unidentified."}
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
