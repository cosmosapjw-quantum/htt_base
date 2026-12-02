"""Evaluate an R160 sample-matched STF cross-covariance sensitivity curve."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .cross_covariance import minimum_discrepancy, variance_cancellation_witness


def source_blocks():
    """Replay the original R160 all-groups 2M++ fit on the analysis host."""
    from scripts.r160 import verify as v

    cube = v.pf.load_text(v.sw.PV / "2MPP_redshift.txt")
    coras = v.Coras()
    with v.cr.use():
        h = v.old.r95._load_h03()
        ids, mu, emu, cz, vel, *_, n, _ = v.cr.catalog()
        j = v.cr.selected()
        sample = v.ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], vel[j])
        t, u, design, c1, obs, _, _, c2, _ = v.prepared(h, sample, cube, coras)
        residual = (obs - design @ (v.sw.conv(t) * u))[v.STF]
    ix = np.ix_(v.STF, v.STF)
    return {
        "schema": "htt.r161.r160-stf-input/1",
        "residual": residual.tolist(),
        "measurement_covariance": c1[ix].tolist(),
        "map_proxy_covariance": c2[ix].tolist(),
        "n_groups": len(t.ids),
        "group_id_order_sha256": hashlib.sha256(np.asarray(t.ids, dtype="<i8").tobytes()).hexdigest(),
        "stf_indices": v.STF.tolist(),
        "map": "2MPP_redshift",
        "conditional_coras_realizations": len(coras.res),
    }


def evaluate(blocks, rhos):
    expected = [9 * k + s for k in range(4) for s in range(4, 9)]
    if blocks.get("schema") != "htt.r161.r160-stf-input/1" or blocks.get("stf_indices") != expected:
        raise ValueError("R160 schema and window-major STF index order required")
    if blocks.get("map") != "2MPP_redshift" or blocks.get("conditional_coras_realizations") != 256:
        raise ValueError("this adapter requires the R160 2M++ map and 256 conditional CORAS draws")
    residual = np.asarray(blocks["residual"], dtype=float)
    if residual.shape != (20,):
        raise ValueError("R160 requires four windows and five STF channels each")
    first = blocks["measurement_covariance"]
    second = blocks["map_proxy_covariance"]
    curve = []
    for rho in rhos:
        bound = minimum_discrepancy(residual, first, second, rho)
        curve.append({
            "rho": float(rho), "minimum_quadratic": bound.minimum,
            "witness_relative_residual": bound.witness_relative_residual,
        })
    return {
        "schema": "htt.r161.r160-cross-sensitivity/1",
        "n_groups": blocks["n_groups"], "group_id_order_sha256": blocks["group_id_order_sha256"],
        "stf_dimension": 20, "conditional_coras_realizations": 256, "map": blocks["map"],
        "status": "conditional_on_fixed_measurement_and_CORAS_proxy_marginals",
        "curve": curve,
        "rho_one_unbounded_upper_witness": variance_cancellation_witness(residual, first, second),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path, help="portable JSON emitted by --save-input")
    group.add_argument("--from-r160", action="store_true", help="read local CF4, PVHub, CORAS inputs")
    parser.add_argument("--save-input", type=Path)
    parser.add_argument("--rho", type=float, nargs="+", default=[0., .25, .5, .75, 1.])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    blocks = source_blocks() if args.from_r160 else json.loads(args.input.read_text())
    report = evaluate(blocks, args.rho)
    if args.save_input:
        args.save_input.write_text(json.dumps(blocks, indent=2) + "\n")
    encoded = json.dumps(report, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
