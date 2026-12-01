"""Limits on the regular tensor mode of twisted homogeneous backgrounds from a low-l map.

For every template of BASS research/r155 (TWIST_TEMPLATES.npz: N = diag(0, n(1+d), n(1-d)),
A = (sqrt(h) n, 0, 0), sky per unit d) the amplitude d is bounded with the orientation and
the handedness free, using the temperature likelihood of htt/obsstat/lowl_template.py.

Data mode needs a temperature map and a mask in Galactic coordinates (FITS) and the
Planck best-fit theory table.  The map must be free of Galactic residuals before it is
smoothed (use the inpainted field of the component-separated map).

Synthetic mode (--synthetic) needs no data: a plateau spectrum D_l = 1000 uK^2, a band
mask and a simulated "observation".  It validates the chain and gives the order of the
expected limits; it is not a result about the sky.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import healpy as hp
import numpy as np

from htt.obsstat import lowl_template as lt


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cases(templates_path, twist_path, lmax, wanted=None):
    """One template per (h, n): the run with the smallest amplitude, in the pole frame."""
    twist = json.loads(Path(twist_path).read_text())
    if twist["schema"] != "bass.r155.twist/1":
        raise ValueError("expected the BASS R155 twist report")
    chosen = {}
    for case in twist["cases"]:
        if "error" not in case:
            key = (case["h"], case["n_today"])
            if key not in chosen or case["delta"] < chosen[key]["delta"]:
                chosen[key] = case
    out = []
    with np.load(templates_path, allow_pickle=False) as bundle:
        lm = bundle["lm"]
        for case in chosen.values():
            if wanted and case["tag"] not in wanted:
                continue
            values = bundle[case["tag"]][:, 0] + 1j * bundle[case["tag"]][:, 1]
            keep = lm[:, 0] <= lmax
            alm = lt.axis_to_pole(lt.healpy_alm(lm[keep], values[keep], lmax), lmax)
            out.append({"tag": case["tag"], "h": case["h"], "n_today": case["n_today"],
                        "shear_norm_per_delta": case["shear_today"] / case["delta"],
                        "curvature_norm_per_delta": case["curvature_stf_today"] / case["delta"],
                        "alm": alm})
    return out


def field_index(path, field):
    """Column of the first table extension, given as an index or as a column name."""
    if str(field).lstrip("-").isdigit():
        return int(field)
    from astropy.io import fits
    with fits.open(path, memmap=True) as hdus:
        names = [name.upper() for name in hdus[1].columns.names]
    if str(field).upper() not in names:
        raise ValueError(f"{path} has columns {names}, not {field}")
    return names.index(str(field).upper())


def degrade(path, field, nside, lmax, fwhm_rad):
    """Band-limited, beam-smoothed map sampled at the centres of the low-resolution pixels."""
    high = hp.read_map(path, field=field_index(path, field), dtype=np.float64)
    alm = hp.map2alm(high, lmax=lmax, iter=3, pol=False)
    return hp.alm2map(hp.almxfl(alm, hp.gauss_beam(fwhm_rad, lmax=lmax)), nside, lmax=lmax, pixwin=False)


def smallest_l(like, alm, fraction, floor=2):
    for l in range(floor, like.lmax + 1):
        if like.retained_power(alm, l) >= fraction:
            return l
    return like.lmax


def analyze_case(like, case, observed, rng, args):
    alm = case["alm"]
    pair = [alm, lt.mirror(alm, like.lmax)]
    cut = smallest_l(like, alm, args.power_retained, floor=4)
    l_eff = smallest_l(like, alm, 0.95)
    spacing = args.grid_factor / l_eff
    axis_nside = 1
    while hp.nside2resol(axis_nside) > spacing and axis_nside < args.axis_nside_cap:
        axis_nside *= 2
    resolution = hp.nside2resol(axis_nside)
    grid = lt.orientations(axis_nside, int(np.ceil(np.pi / resolution)))
    reference = like.scan(alm, grid[:1], np.zeros(len(like.pixels)), template_lmax=cut)[0][0]
    delta = np.linspace(0.0, args.delta_range / np.sqrt(reference), args.grid)
    nulls = like.simulate(rng, args.n_sim)
    log_like, best, a = like.marginal(pair, grid, np.column_stack((observed, nulls)), delta, cut)
    limits = np.array([lt.grid_limit(delta, log_like[:, j])[0] for j in range(1 + args.n_sim)])
    expected = float(np.median(limits[1:]))
    injected = like.simulate(rng, args.n_sim)
    for j in range(args.n_sim):
        angles = (rng.uniform(0, np.pi), np.arccos(rng.uniform(-1, 1)), rng.uniform(0, 2 * np.pi))
        injected[:, j] += expected * like.template(pair[rng.integers(2)], angles)
    recovered = like.marginal(pair, grid, injected, delta, cut)[0]
    covered = np.mean([lt.grid_limit(delta, recovered[:, j])[0] >= expected for j in range(args.n_sim)])
    psi, theta, phi = grid[best["orientation"][0]]
    step = np.gradient(delta)
    evidence = {}
    for factor in (1.0, 3.0):
        scale = factor * expected
        prior = 2.0 / (scale * np.sqrt(2 * np.pi)) * np.exp(-0.5 * (delta / scale) ** 2)
        peak = log_like[:, 0].max()
        evidence[f"half_normal_scale_{factor:g}_expected_limit"] = float(
            peak + np.log(np.sum(prior * np.exp(log_like[:, 0] - peak) * step)))
    limit_99, tail = lt.grid_limit(delta, log_like[:, 0], 0.99)
    per_delta = case["shear_norm_per_delta"]
    return {
        "tag": case["tag"], "h": case["h"], "n_today": case["n_today"],
        "shear_norm_per_delta": per_delta, "curvature_norm_per_delta": case["curvature_norm_per_delta"],
        "template_lmax": cut, "retained_power": like.retained_power(alm, cut), "l_95": l_eff,
        "odd_m_power_fraction": lt.odd_m_fraction(alm, like.lmax),
        "axis_nside": axis_nside, "n_psi": int(np.ceil(np.pi / resolution)),
        "orientations": 2 * len(grid), "grid_resolves_template": bool(resolution <= spacing),
        "a_min_median_max": [float(a.min()), float(np.median(a)), float(a.max())],
        "observed": {
            "delta_95": float(limits[0]), "delta_99": limit_99, "grid_tail": tail,
            "delta_95_flat_amplitude_prior": lt.grid_limit(delta, log_like[:, 0], 0.95, 0)[0],
            "shear_norm_95": float(limits[0] * per_delta),
            "best_fit": {"delta": float(best["delta"][0]), "delta_chi2": float(best["delta_chi2"][0]),
                         "axis_galactic_l_b_deg": [float(np.degrees(phi)), float(90 - np.degrees(theta))],
                         "psi_deg": float(np.degrees(psi)),
                         "handedness": "as computed" if best["template"][0] == 0 else "mirrored"},
            "delta_chi2_null_count": int(1 + np.sum(best["delta_chi2"][1:] >= best["delta_chi2"][0])),
            "denominator": 1 + args.n_sim, "log_evidence_ratio": evidence},
        "expected_null": {"delta_95_q16_q50_q84": np.quantile(limits[1:], [0.16, 0.5, 0.84]).tolist(),
                          "shear_norm_95_median": expected * per_delta},
        "injection": {"delta": expected, "coverage_of_95_limit": float(covered), "n": args.n_sim}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--templates", required=True, type=Path)
    parser.add_argument("--twist", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--map", type=Path)
    parser.add_argument("--map-field", default="0", help="column index or name, e.g. I_STOKES_INP")
    parser.add_argument("--map-unit-uk", type=float, default=1.0e6, help="micro-kelvin per map unit")
    parser.add_argument("--mask", type=Path)
    parser.add_argument("--mask-field", default="0", help="column index or name")
    parser.add_argument("--mask-threshold", type=float, default=0.9)
    parser.add_argument("--theory", type=Path)
    parser.add_argument("--nside", type=int, default=16)
    parser.add_argument("--fwhm-arcmin", type=float, default=440.0)
    parser.add_argument("--noise-uk", type=float, default=2.0)
    parser.add_argument("--n-sim", type=int, default=100)
    parser.add_argument("--seed", type=int, default=155)
    parser.add_argument("--power-retained", type=float, default=0.999)
    parser.add_argument("--grid-factor", type=float, default=1.0, help="axis spacing times l_95, radians")
    parser.add_argument("--axis-nside-cap", type=int, default=32)
    parser.add_argument("--delta-range", type=float, default=14.0, help="grid end in standard errors")
    parser.add_argument("--grid", type=int, default=280)
    parser.add_argument("--cases", help="comma-separated template tags")
    args = parser.parse_args(argv)
    rng = np.random.default_rng(args.seed)
    lmax, fwhm = 3 * args.nside - 1, np.radians(args.fwhm_arcmin / 60.0)
    inputs = {"templates_sha256": sha(args.templates), "twist_sha256": sha(args.twist)}
    if args.synthetic:
        ell = np.arange(lmax + 1)
        cl = np.zeros(lmax + 1)
        cl[2:] = 2 * np.pi * 1000.0 / (ell[2:] * (ell[2:] + 1.0))
        theta = hp.pix2ang(args.nside, np.arange(hp.nside2npix(args.nside)))[0]
        mask = np.abs(np.cos(theta)) > 0.17
        like = lt.Likelihood(args.nside, cl, fwhm, mask, args.noise_uk, lmax)
        observed = like.simulate(rng, 1)[:, 0]
        inputs["mode"] = "synthetic: plateau spectrum, band mask |sin b| > 0.17, simulated observation"
    else:
        if not (args.map and args.mask and args.theory):
            raise SystemExit("data mode needs --map, --mask and --theory")
        cl = lt.read_planck_theory(args.theory, lmax)
        fraction = degrade(args.mask, args.mask_field, args.nside, lmax, fwhm)
        mask = fraction >= args.mask_threshold
        like = lt.Likelihood(args.nside, cl, fwhm, mask, args.noise_uk, lmax)
        sky = args.map_unit_uk * degrade(args.map, args.map_field, args.nside, lmax, fwhm)
        observed = sky[like.pixels] + args.noise_uk * rng.normal(size=len(like.pixels))
        inputs.update(mode="data", map_sha256=sha(args.map), map_field=args.map_field,
                      mask_sha256=sha(args.mask), mask_field=args.mask_field,
                      theory_sha256=sha(args.theory))
    wanted = set(args.cases.split(",")) if args.cases else None
    rows = []
    for case in load_cases(args.templates, args.twist, lmax, wanted):
        rows.append(analyze_case(like, case, observed, rng, args))
        r = rows[-1]
        print(f"{r['tag']:>22} lmax {r['template_lmax']:2d} orient {r['orientations']:7d} "
              f"d95 {r['observed']['delta_95']:.3e} shear95 {r['observed']['shear_norm_95']:.3e} "
              f"expected {r['expected_null']['delta_95_q16_q50_q84'][1]:.3e} "
              f"cover {r['injection']['coverage_of_95_limit']:.2f}", flush=True)
    result = {"schema": "htt.r155.twisted_limit/1", "inputs": inputs,
              "settings": {"nside": args.nside, "lmax": lmax, "fwhm_arcmin": args.fwhm_arcmin,
                           "noise_uk": args.noise_uk, "n_sim": args.n_sim, "seed": args.seed,
                           "unmasked_fraction": float(len(like.pixels) / hp.nside2npix(args.nside)),
                           "power_retained": args.power_retained, "grid_factor": args.grid_factor,
                           "axis_nside_cap": args.axis_nside_cap, "prior": "delta d delta, delta >= 0, "
                           "orientation and handedness uniform"},
              "cases": rows,
              "scope": "Temperature only, fiducial spectrum fixed, regular tensor mode of the "
                       "listed twisted backgrounds. A limit is valid for a case only if its grid "
                       "resolves the template and the injected signals are covered."}
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
