#!/usr/bin/env python3
"""R154 C1: the z_i, step and route gaps of the ZERO runs separately for every multipole.

The C1 report normalizes by the largest mode of T, E or B over 2 <= l <= 128, which is
the quadrupole. Here each l has its own scale, and the absolute gap is listed so that
the replay floor can be told from a physical difference. Scales below 1e-12 are omitted.
"""
import argparse

from common import CASES, Lane, component_gaps, write

TYPES = ["II", "VI0", "VII0", "VIII", "IX", "IV", "VIh", "III", "VIstar", "VIIh"]
PAIRS = {"z_pair_rays_2560": ("rays_2560_z0", "rays_2560_z1"), "z_pair_h32_2560": ("h32_2560_z0", "h32_2560_z1"),
         "route_rays_h32_2560_z0": ("rays_2560_z0", "h32_2560_z0"),
         "step_rays_2560_1280_z0": ("rays_2560_z0", "rays_1280_z0")}


def per_ell(a, b):
    out = {}
    for l in range(2, 129):
        ks = [k for k in a if k[0] == l]
        for x, cols in (("T", (0, 1)), ("E", (2, 3)), ("B", (4, 5))):
            s = max(abs(a[k][c]) for k in ks for c in cols)
            if s > 1e-12:
                out[x, l] = (max(abs(a[k][c] - b[k][c]) for k in ks for c in cols), s)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-root", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lane = Lane(a.run_root, a.work, 1, 1)
    worst, case = {p: {} for p in PAIRS}, {}
    for n in TYPES:
        for p, (u, v) in PAIRS.items():
            g = per_ell(lane.load(f"{n}_ZERO_{u}")["los"], lane.load(f"{n}_ZERO_{v}")["los"])
            for (x, l), (d, s) in g.items():
                key = f"{x}{l}"
                if d / s > worst[p].get(key, {"relative": -1})["relative"]:
                    worst[p][key] = {"relative": d / s, "absolute": d, "scale": s, "type": n}
        z = lane.load(f"{n}_ZERO_rays_2560_z0")["los"]
        case[n] = {c: component_gaps(z, lane.load(f"{n}_{c}_rays_2560_z0")["los"], 2, 32) for c in CASES[1:]}
    write(a.out, {"schema": "htt.r154.c1_per_ell/1", **lane.provenance(), "worst_over_types": worst,
                  "ax08_case_against_zero_rays_2560_z0": case})
    for p in worst:
        print(p, "max absolute", max(v["absolute"] for k, v in worst[p].items() if int(k[1:]) >= 4))


if __name__ == "__main__":
    main()
