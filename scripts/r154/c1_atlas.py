#!/usr/bin/env python3
"""R154 C1 (regular atlas) and C3 (polarization against the Thomson depth).

One model per Bianchi type: the R153 representative, rotated off the axes, with
structure scale SCALE at z0 = 1e5. It is run from z0 and, on the evolved algebra
and composition of its own segment z0 -> z1, restarted at z1 = 1e4 on the same
step grid. Every AX08 case gets a REC + REI table with the REC helium fraction.
Routes: rays 16 x 36, harmonic L = 24 and 32. Steps 1280 and 2560 (and 640 for
the ZERO rays, to form a convergence ratio). LoS l <= 128.
"""
import argparse
import itertools
import math

import numpy as np

from common import (CASES, ELLS, Lane, bass_args, cl_table, common_summary, component_gaps,
                    composition, depth_since, frobenius, mode_scale, rotate, vec, write)

ATLAS = [("I", [0, 0, 0], 0.0), ("II", [1, 0, 0], 0.0), ("VI0", [0, 1, -1], 0.0),
         ("VII0", [0, 1.2, 0.8], 0.0), ("VIII", [-1, 1.2, 0.8], 0.0), ("IX", [1, 1.3, 0.7], 0.0),
         ("V", [0, 0, 0], 1.0), ("IV", [0, 0, 1], 1.0), ("VIh", [0, 1, -1], 0.5),
         ("III", [0, 1, -1], 1.0), ("VIstar", [0, 1, -1], 1.0 / 3.0),
         ("VIIh", [0, 1.2, 0.8], math.sqrt(0.25 * 0.96))]
Z0, SCALE, LOS, GRID = 1.0e5, 1.2e-5, (128, 144, 288), (16, 36)
ROUTES = {"rays": [], "h24": ["--route", "harmonic", "--harmonic-lmax", "24"],
          "h32": ["--route", "harmonic", "--harmonic-lmax", "32"]}
DUR = math.log(1 + Z0)


def k1(steps):
    return round(math.log((1 + Z0) / 1.0e4) / (DUR / steps))


def z1(steps):
    return (1 + Z0) * math.exp(-k1(steps) * DUR / steps) - 1


def restart(final):
    g, nu, d = (float(final["omega_" + k]) for k in ("photon", "neutrino", "dust"))
    return {"dust_fraction": d / (d + g + nu), "neutrino_fraction": nu / (g + nu),
            "omega_lambda": float(final["omega_lambda"])}


def jobs(lane):
    comp0 = composition(Z0)
    table0, rep0 = lane.rec_table(Z0)
    seg, main = [], []
    alg = {n: rotate([SCALE * x for x in d] + [0, 0, 0], [SCALE * a, 0, 0]) for n, d, a in ATLAS}
    for name in alg:
        ic0 = lane.ic(f"{name}_z0", *alg[name])
        for s in (640, 1280, 2560):
            seg.append((f"{name}_seg_{s}", bass_args(
                ic0, DUR * k1(s) / s, k1(s), comp0, table0, rep0["n_h_emit_m3"],
                rep0["reference_h_emit_s"], grid=GRID, los=None)))
    for name in alg:
        for case, route, s in itertools.product(CASES + ["RECONLY"], ROUTES, (640, 1280, 2560)):
            if s == 640 and not (case == "ZERO" and route == "rays"):
                continue
            if case == "RECONLY" and route != "rays":
                continue

            def early(name=name, case=case, route=route, s=s):
                t = table0 if case == "RECONLY" else lane.merged(Z0, case)[0]
                return bass_args(lane.path(f"{name}_z0.ic"), DUR, s, comp0, t, rep0["n_h_emit_m3"],
                                 rep0["reference_h_emit_s"], grid=GRID, los=LOS, extra=ROUTES[route])

            def late(name=name, case=case, route=route, s=s):
                f = lane.load(f"{name}_seg_{s}")["final"]
                z = z1(s)
                rec, rep = lane.rec_table(z)
                t = rec if case == "RECONLY" else lane.merged(z, case)[0]
                ic = lane.ic(f"{name}_z1_{s}", vec(f["n"]), vec(f["a"]))
                return bass_args(ic, math.log(1 + z), s - k1(s), restart(f), t, rep["n_h_emit_m3"],
                                 rep0["reference_h_emit_s"] * float(f["hubble_ratio"]), grid=GRID,
                                 los=LOS, extra=ROUTES[route])
            main += [(f"{name}_{case}_{route}_{s}_z0", early), (f"{name}_{case}_{route}_{s}_z1", late)]
    return alg, seg, main


def gaps(a, b):
    g = component_gaps(a["los"], b["los"], 2, LOS[0])
    return {k: g[k] for k in ("T", "E", "B")}


def analyze(lane, alg, errors, out, npz):
    rep = {"schema": "htt.r154.c1_regular_atlas/1", **lane.provenance(), "z0": Z0, "z1": z1(1280),
           "structure_scale_z0": SCALE, "los": LOS, "grid": GRID, "routes": list(ROUTES),
           "errors": errors, "types": {}}
    pol = {"schema": "htt.r154.c3_polarization/1", "types": {}}
    arrays = {}
    for name in alg:
        e = {"n": alg[name][0], "a": alg[name][1], "cases": {}}
        load = {}

        def get(case, route, s, z):
            key = f"{name}_{case}_{route}_{s}_{z}"
            if key not in load:
                load[key] = lane.load(key)
            return load[key]
        for case in CASES:
            c = {"z_pair": {}, "step_pair": {}, "route_pair": {}, "runs": {}}
            for route in ROUTES:
                for s in (1280, 2560):
                    a, b = get(case, route, s, "z0"), get(case, route, s, "z1")
                    c["z_pair"][f"{route}_{s}"] = gaps(a, b)
                    for z, r in (("z0", a), ("z1", b)):
                        c["runs"][f"{route}_{s}_{z}"] = common_summary(r)
                for z in ("z0", "z1"):
                    c["step_pair"][f"{route}_{z}_2560_vs_1280"] = gaps(
                        get(case, route, 2560, z), get(case, route, 1280, z))
            for s, z in itertools.product((1280, 2560), ("z0", "z1")):
                for p, q in (("rays", "h24"), ("rays", "h32"), ("h24", "h32")):
                    c["route_pair"][f"{p}_vs_{q}_{s}_{z}"] = gaps(get(case, p, s, z), get(case, q, s, z))
            ref = get(case, "rays", 2560, "z0")
            c["cl"] = cl_table(ref, ELLS)
            c["max_abs_alm_by_l"] = {str(l): mode_scale(ref["los"], l, l) for l in ELLS}
            c["teb_scales"] = {k: v for k, v in component_gaps(ref["los"], ref["los"], 2, 128).items()
                               if k.endswith("_scale")}
            e["cases"][case] = c
            keys = sorted(k for k in ref["los"] if k[0] <= 32)
            arrays[f"{name}_{case}_alm"] = np.array([ref["los"][k] for k in keys])
            arrays["lm"] = np.array(keys)
            if case != "ZERO":
                for key in [k for k in load if f"_{case}_" in k and "_rays_2560_z0" not in k]:
                    del load[key]
        conv = {}
        for z in ("z0", "z1"):
            r = [get("ZERO", "rays", s, z) for s in (640, 1280, 2560)]
            g01, g12 = (component_gaps(r[2]["los"], r[2]["los"], 2, 128), None)
            d01 = {x: 0.0 for x in "TEB"}
            d12 = dict(d01)
            for key in r[0]["los"]:
                if 2 <= key[0] <= 128:
                    for x, cols in (("T", (0, 1)), ("E", (2, 3)), ("B", (4, 5))):
                        for col in cols:
                            d01[x] = max(d01[x], abs(r[0]["los"][key][col] - r[1]["los"][key][col]))
                            d12[x] = max(d12[x], abs(r[1]["los"][key][col] - r[2]["los"][key][col]))
            conv[z] = {"successive_ratio": {x: d01[x] / d12[x] if d12[x] > 0 and g01[x + "_scale"] > 1e-12 else None
                                            for x in "TEB"},
                       "abs_640_1280": d01, "abs_1280_2560": d12,
                       "gauss": [x["max_abs_gauss"] for x in r], "codazzi": [x["max_codazzi"] for x in r]}
        e["convergence_zero_rays"] = conv
        rep["types"][name] = e
        # C3
        p = {"cases": {}}
        none = {s: lane.load(f"{name}_RECONLY_rays_{s}_z0") for s in (1280, 2560)}
        for case in CASES + ["RECONLY"]:
            r = none[2560] if case == "RECONLY" else get(case, "rays", 2560, "z0")
            lo = none[1280] if case == "RECONLY" else lane.load(f"{name}_{case}_rays_1280_z0")
            q = {"depth_z50": depth_since(r, Z0, 50.0), "depth_z800": depth_since(r, Z0, 800.0),
                 "cl": cl_table(r, [2, 3, 4, 6, 8]), "step_pair": gaps(r, lo)}
            if case != "RECONLY":
                diff = {x: 0.0 for x in "TEB"}
                for key, v in r["los"].items():
                    if 2 <= key[0] <= 32:
                        for x, cols in (("T", (0, 1)), ("E", (2, 3)), ("B", (4, 5))):
                            for col in cols:
                                diff[x] = max(diff[x], abs(v[col] - none[2560]["los"][key][col]))
                q["max_abs_alm"] = {x: max(abs(v[c]) for k, v in r["los"].items() if 2 <= k[0] <= 32 for c in cols)
                                    for x, cols in (("T", (0, 1)), ("E", (2, 3)), ("B", (4, 5)))}
                q["max_abs_alm_minus_reconly"] = diff
                # recombination amplitude seen through the extra depth, and the rest
                dt = q["depth_z50"] - depth_since(none[2560], Z0, 50.0)
                q["extra_depth"] = dt
                q["recombination_E_screened"] = {}
                for l in (2, 3, 4):
                    tot = r["los_cl"][l][3]
                    rec = none[2560]["los_cl"][l][3] * math.exp(-2 * dt)
                    q["recombination_E_screened"][str(l)] = {"EE_total": tot, "EE_rec_screened": rec,
                                                             "fraction": rec / tot if tot > 1e-24 else None}
                    tot, rec = r["los_cl"][l][5], none[2560]["los_cl"][l][5] * math.exp(-2 * dt)
                    q["recombination_E_screened"][str(l)]["BB_fraction"] = rec / tot if tot > 1e-24 else None
                q["ee2_over_tau2_tt2"] = (r["los_cl"][2][3] / (q["depth_z50"] ** 2 * r["los_cl"][2][0])
                                          if r["los_cl"][2][0] > 1e-24 else None)
            p["cases"][case] = q
        pol["types"][name] = p
        print(name, "analyzed", flush=True)
    write(out + "_C1.json", rep)
    write(out + "_C3.json", pol)
    np.savez_compressed(npz, **arrays)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-root", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--no-analysis", action="store_true")
    a = ap.parse_args()
    lane = Lane(a.run_root, a.work, a.workers, a.threads)
    for c in CASES:
        for z in (Z0, z1(640), z1(1280), z1(2560)):
            lane.merged(z, c)
    alg, seg, main = jobs(lane)
    if a.only:
        main = [j for j in main if any(o in j[0] for o in a.only)]
    print(len(seg), "segments", len(main), "runs", flush=True)
    main.sort(key=lambda j: ("_ZERO_" not in j[0], "_RECONLY_" not in j[0]))
    err = lane.pool(seg)
    err.update(lane.pool(main))
    if err:
        print("errors", len(err), flush=True)
    if not a.no_analysis and not a.only:
        analyze(lane, alg, err, a.out, a.out + "_templates.npz")
