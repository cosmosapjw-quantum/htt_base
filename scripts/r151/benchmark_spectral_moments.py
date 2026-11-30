"""Matched shared-prefix versus repeated-order evaluation benchmark.

Accepts an actual moment array via --input-npz/--key, or uses an explicitly
synthetic PSD finite-mixture fixture.  This measures only the Python spectral
kernel, not native physics, I/O, HFI interpolation, or a full campaign.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
import time

import numpy as np

try:
    from htt.obsstat import spectral_moments as sm
except ModuleNotFoundError:
    import spectral_moments as sm


def synthetic(rays):
    rng = np.random.default_rng(151)
    nodes = rng.normal(0, 0.006, size=(5, rays))
    weights = rng.uniform(0.1, 1.0, size=(5, rays))
    weights /= weights.sum(axis=0)
    stokes = np.stack([weights, 0.2 * weights * np.sin(nodes * 100),
                       0.15 * weights * np.cos(nodes * 70)], axis=-1)
    return np.stack([np.einsum("nr,nra->ra", nodes ** k, stokes) for k in range(7)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-npz", type=Path)
    parser.add_argument("--key", default="moments_IQU")
    parser.add_argument("--rays", type=int, default=450)
    parser.add_argument("--frequencies", type=int, default=64)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--center", choices=("intensity", "raw"), default="intensity")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("benchmark output already exists")
    if min(args.rays, args.frequencies, args.repeat) < 1:
        raise ValueError("positive problem dimensions and repeat count required")
    if args.input_npz:
        with np.load(args.input_npz, allow_pickle=False) as data:
            moments = np.asarray(data[args.key])
        source = {"kind": "supplied NPZ array", "path": str(args.input_npz), "key": args.key,
                  "sha256": hashlib.sha256(args.input_npz.read_bytes()).hexdigest()}
    else:
        moments = synthetic(args.rays)
        source = {"kind": "synthetic five-node PSD measure", "seed": 151}
    x = np.geomspace(0.5, 16, args.frequencies)
    center = "intensity" if args.center == "intensity" else 0
    orders = (2, 4, 6)
    # Warm up the integer coefficient cache and both code paths, then verify
    # every order's matched output before collecting timing samples.
    shared = sm.spectral_residual_orders(moments, x, orders, center)
    separate = {k: sm.spectral_residual(moments, x, k, center) for k in orders}
    max_difference = max(float(np.max(np.abs(shared[k] - separate[k]))) for k in orders)
    if not all(np.array_equal(shared[k], separate[k]) for k in orders):
        raise AssertionError("shared and separate evaluations changed numerical results")
    shared_times, separate_times = [], []
    # Alternating order prevents assigning every cold/warmer sample to one path.
    for i in range(args.repeat):
        def shared_call():
            t = time.perf_counter()
            sm.spectral_residual_orders(moments, x, orders, center)
            shared_times.append(time.perf_counter() - t)
        def separate_call():
            t = time.perf_counter()
            for k in orders:
                sm.spectral_residual(moments, x, k, center)
            separate_times.append(time.perf_counter() - t)
        for call in ((shared_call, separate_call) if i % 2 == 0 else (separate_call, shared_call)):
            call()
    result = {
        "schema": "htt.r151.spectral_prefix_benchmark.1",
        "status": "completed", "input": source,
        "rays": int(moments.shape[1]), "frequencies": len(x), "orders": list(orders),
        "center": args.center, "repeat": args.repeat,
        "shared_s": shared_times, "separate_s": separate_times,
        "shared_median_s": float(np.median(shared_times)),
        "separate_median_s": float(np.median(separate_times)),
        "repeated_over_shared_ratio": float(np.median(separate_times) / np.median(shared_times)),
        "max_abs_difference": max_difference, "all_outputs_bitwise_equal": True,
        "excludes": ["native physics", "I/O", "initial warmup", "bandpass integration"],
        "kernel_sha256": hashlib.sha256(Path(sm.__file__).read_bytes()).hexdigest(),
        "software": {"python": platform.python_version(), "numpy": np.__version__},
        "machine": {"system": platform.system(), "machine": platform.machine(),
                    "processor": platform.processor()},
        "completed_utc": datetime.now(timezone.utc).isoformat(),
    }
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"output": str(args.output), "ratio": result["repeated_over_shared_ratio"],
                      "max_abs_difference": max_difference, "input_kind": source["kind"]}))


if __name__ == "__main__":
    main()
