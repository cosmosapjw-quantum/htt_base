"""Temperature tensor limits of one or more COMMANDER_INPUTS.npz bundles under several priors.

The twisted-template likelihood of scripts/r155/twisted_limit.py has a fixed tensor shape
and the prior delta d delta.  In its small-n limit the template is the quadrupole of one
shape, so the comparable quantity of the tensor analysis is the norm limit on random
rotations of that shape with radial measure r dr.  The flat tensor prior (r^4 dr over
S^4) is the quoted cloud number.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from htt.obsstat import bianchi_quadrupole as bq


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--bundle", action="append", required=True, help="label=path")
    p.add_argument("--transfer", type=Path, required=True)
    p.add_argument("--twist", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--rotations", type=int, default=8192)
    args = p.parse_args(argv)
    ref = json.loads(args.transfer.read_text())["scalar_system"]["with_reionization"]
    transfer = bq.Transfer(g_t=ref["g_T"], g_e=ref["g_E"])
    case = json.loads(args.twist.read_text())["cases"][0]
    # Quadrupole tensor of the n = 0.05 template in the R105 real basis (m = 0, 1, 2 order).
    shape = np.diag([0.0, 1.0, -1.0]) / np.sqrt(2)
    rot = Rotation.random(args.rotations, random_state=156).as_matrix()
    tensors = np.einsum("nia,ab,njb->nij", rot, shape, rot)
    q = bq.coefficients(0.5 * (tensors + np.swapaxes(tensors, 1, 2)))
    fixed = q / np.linalg.norm(q, axis=1)[:, None]
    flat = bq.sphere_directions()
    out = {"schema": "htt.r156.tensor_compare/1", "twist_case": case["tag"],
           "fixed_shape": "diag(0, 1, -1)", "rows": {}}
    for item in args.bundle:
        label, path = item.split("=", 1)
        with np.load(path, allow_pickle=False) as z:
            y, bank = z["observed"].copy(), z["paired"].copy()
        row = {"sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}
        for name in ("T", "TE"):
            fit = bq.estimate(y, bank, transfer, channels=name)
            value, count, size = bq.improvement_rank(y, bank, transfer, channels=name)
            lim = lambda d, m, pr=0.95: bq.norm_upper_limit(fit, pr, directions=d, measure_power=m)
            row[name] = {
                "best_fit_shear_norm": float(bq.NORM * np.linalg.norm(fit.q)),
                "p95_flat_tensor": lim(flat, 4), "p95_flat_norm": lim(flat, 0),
                "p95_fixed_shape_r_dr": lim(fixed, 1), "p95_fixed_shape_r2_dr": lim(fixed, 2),
                "p95_flat_tensor_directions_r_dr": lim(flat, 1),
                "improvement_upper_count": int(count), "pool": int(size),
                "ln_B_max": float(max(fit.log_bayes_factor(s) for s in np.geomspace(1e-7, 1e-3, 81)))}
        row["observed_T_uK"] = y[:5].tolist()
        row["C2_T_uK2_observed"] = float((y[:5] ** 2).sum() / 5)
        row["C2_T_uK2_bank_mean"] = float(((bank[:, :5] - bank[:, :5].mean(0)) ** 2).sum(1).mean() / 5)
        out["rows"][label] = row
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    for k, r in out["rows"].items():
        print(k, json.dumps({c: {a: (float(f"{b:.4g}") if isinstance(b, float) else b) for a, b in r[c].items()}
                             for c in ("T", "TE")}), r["C2_T_uK2_observed"], r["C2_T_uK2_bank_mean"])


if __name__ == "__main__":
    main()
