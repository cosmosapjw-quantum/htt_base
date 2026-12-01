"""Regular Bianchi quadrupole tensor from the committed R105 Commander coefficients.

Reads the observed 15-vector and the 300 paired FFP10 simulations of R149
(COMMANDER_INPUTS.npz) and the leading-order transfer coefficients of the regular
mode (BASS R155 TRANSFER.json), and writes the tensor estimate, upper limits on the
present shear for every Bianchi type, exchangeable ranks, Bayes factors, an
injection-recovery table and the ceilings this bound implies for the other probes.

The temperature result rests on a null whose only stochastic part is the CMB
quadrupole itself.  The polarization rows are conditional on the simulated noise and
systematics (SQ-CMB-NULL is not qualified); the B block is reported as a null channel.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from htt.obsstat import bianchi_quadrupole as bq

TYPES = (("II", None), ("III", None), ("VI0", None), ("VIstar", None), ("VIh", -0.25),
         ("IV", None), ("VII0", None), ("VIIh", 0.25), ("VIII", None), ("IX", None))
H0_KM_S_MPC = 67.4
UAS_PER_YEAR_PER_H0 = H0_KM_S_MPC / 3.0856775814913673e19 * 3.15576e7 * 206264806247.1  # H0 in uas/yr
TAU_PLANCK = (0.0544, 0.0073)  # Planck 2018 VI, TT,TE,EE+lowE


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def g_e_of_depth(ladder, depth):
    """g_E at another reionization depth, by interpolation of g_E / depth in the ladder."""
    x = np.array([row["depth_below_50"] for row in ladder])
    ratio = np.array([row["g_E"] / row["depth_below_50"] for row in ladder])
    if not x[0] <= depth <= x[-1]:
        raise ValueError("depth outside the computed ladder")
    return float(depth * np.interp(depth, x, ratio))


def g_t_of_depth(ladder, depth):
    x = np.array([row["depth_below_50"] for row in ladder])
    return float(np.interp(depth, x, [row["g_T"] for row in ladder]))


def describe(fit, directions):
    """Estimate, its tensor and the posterior limits on the Frobenius norm of the shear."""
    limits = {f"p{int(100 * p)}": {
        "flat_tensor_prior": bq.norm_upper_limit(fit, p, directions=directions),
        "flat_norm_prior": bq.norm_upper_limit(fit, p, directions=directions, measure_power=0)}
        for p in (0.68, 0.95, 0.99)}
    return {"channels": fit.channels, "q": fit.q.tolist(),
            "q_standard_error": np.sqrt(np.diag(fit.covariance) * fit.scale).tolist(),
            "shear_tensor": fit.shear().tolist(),
            "shear_norm_estimate": float(bq.NORM * np.linalg.norm(fit.q)),
            "chi2_null": fit.chi2_null, "chi2_min": fit.chi2_min, "n_data": fit.n_data,
            "shear_norm_upper_limit": limits,
            "sigma_over_H_upper_limit_95": limits["p95"]["flat_tensor_prior"] / np.sqrt(2.0)}


def type_limits(fit, c_sigma, directions):
    """Limits conditional on the shapes each type can reach; Sigma = -c_sigma S."""
    rows = {}
    for name, h in TYPES:
        lo, hi = bq.curvature_shape_range(name, h)
        if lo == hi:  # one shape: a three-parameter axisymmetric family
            d = bq.axisymmetric_directions(-int(np.sign(lo)))
            power, family = 2, "axisymmetric"
        elif (lo, hi) == (-1.0, 1.0):
            d, power, family = directions, 4, "all shapes"
        else:  # shape of Sigma is minus the shape of S
            d, power, family = bq.shape_filter(directions, (-hi, -lo)), 4, "shape interval"
        limit = bq.norm_upper_limit(fit, 0.95, directions=d, measure_power=power)
        row = {"h": h, "curvature_shape_range": [lo, hi], "family": family,
               "shear_norm_upper_limit_95": limit,
               "curvature_stf_norm_upper_limit_95": limit / c_sigma}
        n, a = bq.canonical(name, 1.0, 1.0, h)
        unit = np.linalg.norm(bq.curvature_stf(n, a))
        if unit > 1e-12:  # S = scale^2 S(canonical): a limit on the common scale of (N, A)
            scale = float(np.sqrt(limit / c_sigma / unit))
            row["canonical_representative"] = {"n_diagonal": np.diag(n).tolist(), "a": a.tolist(),
                                               "scale_upper_limit_95": scale,
                                               "curvature_scalar_K_at_limit":
                                                   float(scale**2 * bq.curvature_scalar(n, a))}
        rows[name if h is None else f"{name}(h={h:g})"] = row
    return rows


def injection(bank, transfer, norms, channels, directions, rng):
    """Leave-one-out injection: each simulation plays the observation once per amplitude."""
    rows = []
    for norm in norms:
        covered, recovered = [], []
        for i in range(bank.shape[0]):
            direction = rng.standard_normal(5)
            truth = norm / bq.NORM * direction / np.linalg.norm(direction)
            fit = bq.estimate(bank[i] + transfer.design() @ truth, np.delete(bank, i, axis=0),
                              transfer, channels=channels)
            limit = bq.norm_upper_limit(fit, 0.95, directions=directions, grid=400)
            covered.append(limit >= norm)
            recovered.append(fit.q - truth)
        recovered = np.array(recovered)
        rows.append({"shear_norm_injected": norm, "coverage_of_95_limit": float(np.mean(covered)),
                     "mean_bias_over_standard_error": float(np.max(np.abs(
                         recovered.mean(0) / (recovered.std(0, ddof=1) / np.sqrt(len(recovered))))))})
    return rows


def p1_contrast(p1_path, limit, history):
    """Apparent CF4 STF amplitudes of the P1 working law against the regular-shear ceiling.

    `q_app` is A_j = |STF_app| / H_app in the four depth windows of
    CONTINUATION_20261018/P1 (2048 weighted draws of one working Gaussian law).  The
    ceiling is the 95 % limit on the present shear norm times the regular growth
    sigma(z) / sigma(0) at the window centre.  The two sources are different data sets.
    """
    with np.load(p1_path, allow_pickle=False) as z:
        centers, q_app, weights = z["centers"].copy(), z["q_app"].copy(), z["weights"].copy()
    if q_app.shape != (2048, 4) or abs(weights.sum() - 1.0) > 1e-12:
        raise ValueError("unexpected P1 working-law arrays")
    zs = np.array(sorted(history))
    growth = np.interp(centers, zs, [history[x] / history[0.0] for x in zs])
    rows = []
    for j, centre in enumerate(centers):
        order = np.argsort(q_app[:, j])
        cdf = np.cumsum(weights[order])
        quantile = [float(q_app[order, j][np.searchsorted(cdf, p)]) for p in (0.05, 0.5, 0.95)]
        ceiling = float(limit * growth[j])
        rows.append({"z_centre": float(centre), "regular_shear_ceiling": ceiling,
                     "apparent_amplitude_q05_q50_q95": quantile,
                     "apparent_over_ceiling_min": float(q_app[:, j].min() / ceiling),
                     "apparent_over_ceiling_median": quantile[1] / ceiling})
    return {"p1_arrays_sha256": sha(p1_path), "windows": rows,
            "reading": "the apparent amplitude is not a regular homogeneous shear unless the "
                       "ratio is of order one; tilt, vorticity and inhomogeneity stay unknown"}


def twist_limits(twist_path, coefficient_norm_limit):
    """Quadrupole-only limits on the anisotropy d of twisted VII_0 / VII_h backgrounds.

    `coefficient_norm_limit` bounds the norm of the five temperature coefficients of any
    deterministic quadrupole.  Full-sky l = 2 part only: for a twist of 0.8 or more most
    of the signal is at higher l and the cut-sky leakage must be projected with the kernel.
    """
    report = json.loads(Path(twist_path).read_text())
    if report["schema"] != "bass.r155.twist/1":
        raise ValueError("expected the BASS R155 twist report")
    rows = []
    for case in report["cases"]:
        if "error" in case:
            continue
        per_delta = float(np.linalg.norm(case["quadrupole_TEB_per_delta"][0]))
        delta = coefficient_norm_limit / per_delta
        rows.append({"tag": case["tag"], "h": case["h"], "twist_n_today": case["n_today"],
                     "T_power_fraction_l2": case["T_power_fraction_l2"],
                     "T_mean_l": case["T_mean_l"], "delta_upper_limit_95": delta,
                     "shear_norm_today_at_limit": delta * case["shear_today"] / case["delta"]})
    return {"twist_json_sha256": sha(twist_path), "rows": rows}


def analyze(commander_path, transfer_path, p1_path=None, twist_path=None,
            n_injection_directions=1024):
    with np.load(commander_path, allow_pickle=False) as z:
        y, bank = z["observed"].copy(), z["paired"].copy()
        signal, noise = z["signal"].copy(), z["noise"].copy()
    if y.shape != (15,) or bank.shape != (300, 15) or not np.allclose(bank, signal + noise):
        raise ValueError("unexpected R149 Commander bundle")
    report = json.loads(Path(transfer_path).read_text())
    if report["schema"] != "bass.r155.transfer/1":
        raise ValueError("expected the BASS R155 transfer report")
    scalar = report["scalar_system"]
    ref, ladder = scalar["with_reionization"], scalar["reionization_depth_ladder"]
    c_sigma = ref["c_sigma_today"]
    transfer = bq.Transfer(g_t=ref["g_T"], g_e=ref["g_E"])
    directions = bq.sphere_directions()

    # Null channel and simulation mean (inputs to the polarization caveat).
    mean, cov = bank.mean(0), np.cov(bank.T)
    se = np.sqrt(np.diag(cov) / bank.shape[0])
    null = {}
    for name, block in bq.CHANNELS.items():
        inv = np.linalg.inv(cov[block, block])
        null[name] = {
            "observed_uK": y[block].tolist(), "simulation_mean_uK": mean[block].tolist(),
            "simulation_mean_over_its_standard_error": (mean[block] / se[block]).tolist(),
            "chi2_centered": float((y - mean)[block] @ inv @ (y - mean)[block]),
            "chi2_uncentered": float(y[block] @ inv @ y[block]),
            "noise_fraction_of_variance": float(np.trace(np.cov(noise.T)[block, block])
                                                / np.trace(cov[block, block]))}
    inflation = float(np.sqrt(null["B"]["chi2_centered"] / 5.0))

    variants = {
        "T": dict(channels="T"),
        "E": dict(channels="E"),
        "TE": dict(channels="TE"),
        "TE_uncentered": dict(channels="TE", center=False),
        "TE_polarization_widened_by_B": dict(channels="TE", polarization_inflation=inflation),
    }
    estimates = {}
    for name, kw in variants.items():
        fit = bq.estimate(y, bank, transfer, **kw)
        estimates[name] = describe(fit, directions)
        if set(kw) == {"channels"}:
            value, count, size = bq.improvement_rank(y, bank, transfer, channels=kw["channels"])
            estimates[name]["exchangeable_improvement"] = {"value": value, "upper_tail_count": count,
                                                           "pooled_size": size}
            sigma = np.geomspace(1e-7, 1e-3, 81)
            lnb = np.array([fit.log_bayes_factor(s) for s in sigma])
            estimates[name]["log_bayes_factor_gaussian_prior"] = {
                "max": float(lnb.max()), "prior_sigma_at_max": float(sigma[lnb.argmax()]),
                "at_prior_sigma_1e-5": fit.log_bayes_factor(1e-5),
                "at_prior_sigma_1e-4": fit.log_bayes_factor(1e-4)}

    t_fit = bq.estimate(y, bank, transfer, channels="T")
    e_fit = bq.estimate(y, bank, transfer, channels="E")
    diff = t_fit.q - e_fit.q
    consistency = float(diff @ np.linalg.solve(t_fit.covariance + e_fit.covariance, diff))

    depth = []
    for shift in (-2, -1, 0, 1, 2):
        tau = TAU_PLANCK[0] + shift * TAU_PLANCK[1]
        tr = bq.Transfer(g_t=g_t_of_depth(ladder, tau), g_e=g_e_of_depth(ladder, tau))
        fit = bq.estimate(y, bank, tr, channels="TE")
        depth.append({"depth": tau, "g_T": tr.g_t, "g_E": tr.g_e,
                      "shear_norm_upper_limit_95": bq.norm_upper_limit(fit, directions=directions)})

    limit = estimates["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
    history = {row["z"]: row["sigma"] for row in ref["history"]}
    growth = max(abs(v / history[0.0]) for z, v in history.items() if z <= 3.0)
    ceilings = {
        "basis": "temperature-only 95 % limit on the Frobenius norm of the present shear",
        "shear_norm_today": limit,
        "max_regular_shear_over_today_for_z_le_3": growth,
        "directional_hubble_quadrupole_max_eigenvalue": float(np.sqrt(2.0 / 3.0) * limit * growth),
        "position_drift_uas_per_year": float(UAS_PER_YEAR_PER_H0 * limit / np.sqrt(2.0)),
        "h0_uas_per_year": float(UAS_PER_YEAR_PER_H0),
        "note": "leading order at z -> 0: delta H / H = Sigma_ab n_a n_b and a transverse drift "
                "-(Sigma n)_perp H of comoving sources; the finite-redshift kernels T_C, T_G are "
                "those of scripts/r100/optical_drift.py"}

    rng = np.random.default_rng(155)
    small = bq.sphere_directions(n_injection_directions)
    optional = {}
    if p1_path is not None:
        optional["p1_apparent_against_regular_ceiling"] = p1_contrast(p1_path, limit, history)
    if twist_path is not None:
        optional["twisted_backgrounds_quadrupole_only"] = twist_limits(
            twist_path, abs(transfer.g_t) * limit / bq.NORM)
    return {**optional,
        "schema": "htt.r155.commander_tensor/1",
        "inputs": {"commander_npz_sha256": sha(commander_path),
                   "transfer_json_sha256": sha(transfer_path),
                   "bass_binary_sha256": report.get("bass_binary_sha256")},
        "model": "Delta T/T = g_T Sigma_ab n_a n_b, E tensor = g_E Sigma_ab, B = 0; "
                 "Sigma = -c_sigma S(N, A) today",
        "transfer": {"g_T": transfer.g_t, "g_E": transfer.g_e, "c_sigma_today": c_sigma,
                     "depth_below_50": ref["depth_below_50"], "t_cmb_uK": transfer.t_cmb_uk},
        "simulation_bank": {"rows": int(bank.shape[0]), "blocks": null,
                            "polarization_widening_from_B": inflation},
        "estimates": estimates,
        "temperature_polarization_consistency_chi2_5": consistency,
        "reionization_depth": depth,
        "types_temperature_only": type_limits(t_fit, c_sigma, directions),
        "types_temperature_and_E": type_limits(bq.estimate(y, bank, transfer, channels="TE"),
                                               c_sigma, directions),
        "injection_recovery_temperature_only": injection(bank, transfer, (1e-5, 2e-5, 4e-5), "T",
                                                         small, rng),
        "injection_recovery_temperature_and_E": injection(bank, transfer, (1e-5, 2e-5, 4e-5), "TE",
                                                          small, rng),
        "cross_probe_ceilings": ceilings,
        "scope": "Quadrupole regime: structure constants small enough that the sky is the "
                 "quadrupole of one tensor (corrections of relative order 0.6 s^2 in T and of "
                 "order s in l = 3 and in B). Twisted VII_0 / VII_h backgrounds with n of order "
                 "0.4 or more need the multi-l templates of the BASS twist stage.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--commander", required=True, type=Path)
    parser.add_argument("--transfer", required=True, type=Path)
    parser.add_argument("--p1-arrays", type=Path, help="P1 paired_functional_arrays.npz")
    parser.add_argument("--twist", type=Path, help="BASS R155 TWIST.json")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    result = analyze(args.commander, args.transfer, args.p1_arrays, args.twist)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out = args.output_dir / "COMMANDER_TENSOR.json"
    with out.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    t = result["estimates"]["T"]
    print(json.dumps({"output": str(out),
                      "shear_norm_upper_limit_95_T": t["shear_norm_upper_limit"]["p95"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
