"""Run the complete R156/R162 J2 twisted-background CMB campaign within <= 8 CPU cores.

Reuses archived complete rows from R162/TWISTED_COMMANDER.json without
recomputation, preserves exact R155/R162 RNG sequences and receipt schemas,
and isolates each setting in its own child process for bounded memory and
accurate per-setting peak RSS measurement.
"""
from __future__ import annotations

import argparse
import gc
import inspect
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from scripts.r155 import twisted_limit as original
from scripts.r162.twisted_campaign import configurations
from scripts.r162.twisted_resume import advance_skipped_case, digest, publish_new
from scripts.r163.twisted_fast import FastCachedLikelihood, kernel_metadata


def run_setting(args: argparse.Namespace) -> None:
    args.noise_uk, args.power_retained, args.grid_factor = 2.0, 0.999, 1.0
    args.axis_nside_cap, args.delta_range, args.grid = 32, 14.0, 280
    args.output_dir.mkdir(exist_ok=True, parents=True)

    lmax = 3 * args.nside - 1
    wanted = set(args.cases.split(","))
    cases = original.load_cases(args.templates, args.twist, lmax)
    unknown = wanted - {c["tag"] for c in cases}
    if unknown:
        raise ValueError(f"unknown template tags {unknown}")
    if args.rng_origin == "selected-only":
        cases = [c for c in cases if c["tag"] in wanted]

    inputs = {k: digest(getattr(args, k)) for k in ("templates", "twist", "map", "mask", "theory")}
    inputs["r155_likelihood"] = digest(original.lt.__file__)
    inputs["r155_runner"] = digest(original.__file__)

    settings = {
        "mask_threshold": args.mask_threshold,
        "fwhm_arcmin": args.fwhm_arcmin,
        "nside": args.nside,
        "n_sim": args.n_sim,
        "seed": args.seed,
        "noise_uk": args.noise_uk,
        "power_retained": args.power_retained,
        "grid_factor": args.grid_factor,
        "axis_nside_cap": args.axis_nside_cap,
        "delta_range": args.delta_range,
        "grid": args.grid,
        "map_field": "I_STOKES_INP",
        "map_unit_uk": 1.0e6,
        "mask_field": "0",
        "lmax": lmax,
    }
    if args.rng_origin != "full-grid":
        settings["rng_origin"] = args.rng_origin

    files = {tag: args.output_dir / f"{tag}.json" for tag in wanted}
    for tag, path in files.items():
        if path.exists():
            prev = json.loads(path.read_text())
            prev_settings = dict(prev.get("settings", {}))
            prev_settings.pop("cached_geometry", None)
            if (
                prev.get("schema") != "htt.r162.twisted-row/1"
                or prev.get("inputs") != inputs
                or prev_settings != settings
                or prev.get("case", {}).get("tag") != tag
            ):
                raise ValueError(f"incompatible prior receipt {path}")

    if all(path.exists() for path in files.values()):
        print(f"[SKIP] {args.setting_name}: all {len(files)} rows complete", flush=True)
        return

    t_prep = time.perf_counter()
    fwhm = np.radians(args.fwhm_arcmin / 60.0)
    cl = original.lt.read_planck_theory(args.theory, lmax)
    fraction = original.degrade(args.mask, "0", args.nside, lmax, fwhm)
    mask = fraction >= args.mask_threshold
    del fraction
    gc.collect()

    like = FastCachedLikelihood(
        args.nside, cl, fwhm, mask, args.noise_uk, lmax, max_threads=args.threads
    )
    sky = 1.0e6 * original.degrade(args.map, "I_STOKES_INP", args.nside, lmax, fwhm)
    rng = np.random.default_rng(args.seed)
    observed = sky[like.pixels] + args.noise_uk * rng.normal(size=len(like.pixels))
    del sky, mask
    gc.collect()
    prep_seconds = time.perf_counter() - t_prep

    implementation = {
        "cached_geometry": True,
        "fast_cpp_marginal": True,
        "max_threads": like.max_threads,
        "kernel_sha256": digest(inspect.getfile(FastCachedLikelihood)),
        **kernel_metadata(),
    }

    last = max(i for i, c in enumerate(cases) if c["tag"] in wanted)
    for i, case in enumerate(cases[: last + 1]):
        tag = case["tag"]
        if tag not in wanted or files[tag].exists():
            advance_skipped_case(rng, lmax, len(like.pixels), args.n_sim)
            continue
        t_case = time.perf_counter()
        row = original.analyze_case(like, case, observed, rng, args)
        elapsed = time.perf_counter() - t_case
        max_rss_kib = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        receipt = {
            "schema": "htt.r162.twisted-row/1",
            "inputs": inputs,
            "settings": settings,
            "ordinal_zero_based": i,
            "unmasked_pixels": len(like.pixels),
            "preprocess_seconds": prep_seconds,
            "case_seconds": elapsed,
            "max_rss_kib": max_rss_kib,
            "case": row,
            "implementation": implementation,
            "source_scope": f"R155 BASS templates; observed PR3 {args.component} temperature, fiducial Gaussian null",
            "campaign_setting": args.setting_name,
        }
        publish_new(files[tag], receipt)
        print(
            f"[DONE] {args.setting_name}/{tag}: {elapsed:.2f}s | shear95={row['observed']['shear_norm_95']:.4e} "
            f"| null={row['observed']['delta_chi2_null_count']}/{row['observed']['denominator']} "
            f"| cov={row['injection']['coverage_of_95_limit']:.3f} | rss={max_rss_kib/1024:.0f}MiB",
            flush=True,
        )


def run_campaign(args: argparse.Namespace) -> None:
    cases = {}
    for c in json.loads(args.twist.read_text())["cases"]:
        if "error" in c:
            continue
        key = (c["h"], c["n_today"])
        if key not in cases or c["delta"] < cases[key]["delta"]:
            cases[key] = c
    high_tag = cases[(0, 3)]["tag"]

    prior = {}
    if args.prior_rows and args.component == "commander":
        bundle = json.loads(args.prior_rows.read_text())
        if bundle["schema"] != "htt.r162.j2-commander/1":
            raise ValueError("unrecognized archived receipt schema")
        for row in bundle["rows"]:
            prior[(row["campaign_setting"], row["case"]["tag"])] = row

    only_settings = set(args.only_settings.split(",")) if args.only_settings else None
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Keep healpy single-threaded so small Nside=16 alm2map/rotate_alm calls avoid
    # OpenMP barrier spinning; FastCachedLikelihood explicitly passes num_threads(args.threads)
    # (<= 8) to the AVX2 C++ marginal accumulation kernel.
    env["OMP_NUM_THREADS"] = "1"
    env["OMP_WAIT_POLICY"] = "PASSIVE"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["NUMEXPR_NUM_THREADS"] = "1"
    env["VECLIB_MAXIMUM_THREADS"] = "1"

    for name, threshold, beam, nside, theory, only in configurations(args.component, high_tag):
        if only_settings is not None and name not in only_settings:
            continue
        wanted = [only] if only else [c["tag"] for c in cases.values()]
        out = args.output_dir / name
        out.mkdir(exist_ok=True, parents=True)

        # Restore archived complete R162 rows atomically without recomputation.
        for tag in wanted:
            if (name, tag) in prior:
                dest = out / f"{tag}.json"
                if not dest.exists():
                    publish_new(dest, prior[(name, tag)])

        missing = [tag for tag in wanted if not (out / f"{tag}.json").is_file()]
        if not missing:
            print(f"[OK] {name}: all {len(wanted)} rows present", flush=True)
            continue

        # For Nside=32 (~10k pixels), use up to 8 OpenBLAS threads during Cholesky/solve,
        # while keeping total cores strictly bounded by taskset -c 0-7.
        child_env = dict(env)
        if nside >= 32:
            child_env["OPENBLAS_NUM_THREADS"] = str(args.threads)

        cmd = [
            "taskset", "-c", "0-7",
            sys.executable, "-B", "-m", "scripts.r163.run_twisted_parallel",
            "--worker",
            "--component", args.component,
            "--setting-name", name,
            "--templates", str(args.templates),
            "--twist", str(args.twist),
            "--map", str(args.data_root / f"COM_CMB_IQU-{args.component}_2048_R3.00_full.fits"),
            "--mask", str(args.data_root / "COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits"),
            "--theory", str(args.data_root / theory),
            "--nside", str(nside),
            "--fwhm-arcmin", str(beam),
            "--mask-threshold", str(threshold),
            "--cases", ",".join(wanted),
            "--output-dir", str(out),
            "--rng-origin", "selected-only" if only else "full-grid",
            "--threads", str(args.threads),
        ]
        print(f"[RUN] {name} ({len(missing)}/{len(wanted)} remaining, threads={args.threads})", flush=True)
        subprocess.run(cmd, check=True, env=child_env)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", action="store_true")
    p.add_argument("--component", choices=("commander", "smica"), default="commander")
    p.add_argument("--setting-name", default="")
    p.add_argument("--templates", required=True, type=Path)
    p.add_argument("--twist", required=True, type=Path)
    p.add_argument("--data-root", type=Path)
    p.add_argument("--map", type=Path)
    p.add_argument("--mask", type=Path)
    p.add_argument("--theory", type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--prior-rows", type=Path)
    p.add_argument("--cases", default="")
    p.add_argument("--only-settings", default="")
    p.add_argument("--rng-origin", choices=("full-grid", "selected-only"), default="full-grid")
    p.add_argument("--mask-threshold", type=float, default=0.9)
    p.add_argument("--fwhm-arcmin", type=float, default=440.0)
    p.add_argument("--nside", type=int, default=16)
    p.add_argument("--n-sim", type=int, default=200)
    p.add_argument("--seed", type=int, default=155)
    p.add_argument("--threads", type=int, default=8)
    args = p.parse_args(argv)
    args.threads = max(1, min(8, int(args.threads)))
    if args.worker:
        run_setting(args)
    else:
        run_campaign(args)


if __name__ == "__main__":
    main()
