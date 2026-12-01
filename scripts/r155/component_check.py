"""The tensor limit with the SMICA quadrupole in place of the Commander one.

R149 converted the masked SMICA scores to the same l = 2 estimator (COMPONENT_FITS.npz).
No SMICA simulation bank is committed, so the Commander FFP10 bank is used for both maps:
for SMICA this is a conditional reference, as R149 states.  In temperature the bank is
dominated by the CMB itself, which the two maps share.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from htt.obsstat import bianchi_quadrupole as bq
from scripts.r155.commander_tensor import describe


def analyze(fits_path, commander_path, transfer_path):
    with np.load(commander_path, allow_pickle=False) as z:
        reference, bank = z["observed"].copy(), z["paired"].copy()
    with np.load(fits_path, allow_pickle=False) as z:
        fits = {name: z[name].reshape(15) for name in z.files}
    if not np.allclose(fits["commander_fit_uK"], reference, atol=1e-11):
        raise ValueError("the Commander fit of R149 is not the observed vector of the bank")
    scalar = json.loads(Path(transfer_path).read_text())["scalar_system"]["with_reionization"]
    transfer = bq.Transfer(g_t=scalar["g_T"], g_e=scalar["g_E"])
    directions = bq.sphere_directions()
    rows = {}
    for name, vector in fits.items():
        rows[name] = {channels: describe(bq.estimate(vector, bank, transfer, channels=channels),
                                         directions) for channels in ("T", "TE")}
    base = rows["commander_fit_uK"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
    return {"schema": "htt.r155.component_check/1",
            "inputs": {"fits_sha256": sha(fits_path), "commander_sha256": sha(commander_path),
                       "transfer_sha256": sha(transfer_path)},
            "bank": "Commander FFP10 pairs for every map (conditional reference for SMICA)",
            "estimates": rows,
            "shear_norm_95_T_relative_to_commander": {
                name: row["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"] / base
                for name, row in rows.items()},
            "temperature_quadrupole_difference_uK": {
                name: (vector[:5] - reference[:5]).tolist() for name, vector in fits.items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--fits", required=True, type=Path)
    parser.add_argument("--commander", required=True, type=Path)
    parser.add_argument("--transfer", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    result = analyze(args.fits, args.commander, args.transfer)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    for name, row in result["estimates"].items():
        print(name, *(f"{c} {row[c]['shear_norm_upper_limit']['p95']['flat_tensor_prior']:.4e}"
                      for c in ("T", "TE")),
              f"ratio {result['shear_norm_95_T_relative_to_commander'][name]:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
