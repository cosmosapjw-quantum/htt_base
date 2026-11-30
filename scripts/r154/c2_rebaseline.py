#!/usr/bin/env python3
"""R154 C2: regular-start counterparts of the R119-R151 BASS templates.

Inventory. Every BASS initial slice named by a SCAN_PLAN.json (R120-R134), by the
R119 atlas manifest, by the geometry names of the C4 plans of R145-R148 (R120
points) and by the R150/R151 geometry locks. All of them start at z = 1600 (not
1100) with dust fraction 0.68138752 and free shear; nothing outside the recorded
plans is inferred.

For each distinct (N, A): the regular shear on the z = 1600 slice (from the
initial_state.txt of a one-step BASS run) and a regular history from
z_i = 1601 exp(460 d) - 1 (d = ln 1601/820, about 1.0e5) whose (N, A) at
z = 1600 equals the old one (matrix iteration, mismatch < 1e-6). For each distinct
old slice: a control run that keeps the old slice (N, A, shear, coflow dust) but
uses the new tables, composition and expansion equation, so that the template
difference is the initial condition alone. The archived old modes are compared with
the control to show the size of the operator change.
"""
import argparse
import glob
import json
import math
import os
from collections import OrderedDict

import numpy as np

from common import (ELLS, Lane, bass_args, common_summary, component_gaps, composition, frobenius,
                    mode_scale, vec, write)
from c1_atlas import restart

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../docs/research_program/observational_publication_20261015")
OLD_DUST, OLD_NU, OLD_LAMBDA = 0.6813875213068796, 0.4082846699067635, 3.610288143119805e-10
M = 820
D = math.log(1601.0) / M
NSEG = 460
ZI = 1601.0 * math.exp(NSEG * D) - 1
LOS, GRID = (16, 32, 64), (16, 36)


def inventory():
    rows = []

    def add(rnd, p, name=None):
        rows.append({"round": rnd, "name": name or p["name"], "n": [float(x) for x in p["N6"]],
                     "a": [float(x) for x in p["A3"]], "shear": [float(x) + 0.0 for x in p["shear6"]],
                     "dust_beta": [float(x) for x in p.get("dust_beta", [0, 0, 0])],
                     "expected_type": p.get("expected_type"), "window": p.get("window"),
                     "observer_frame": p.get("observer_frame"), "recombination": p.get("recombination")})
    pts = {}
    for f in sorted(glob.glob(DOCS + "/R1[23][0-9]_*/SCAN_PLAN.json")):
        rnd = os.path.basename(os.path.dirname(f))[:4]
        for p in json.load(open(f))["points"]:
            if rnd == "R120":
                pts[p["name"]] = p
            add(rnd, p)
    man = json.load(open(glob.glob(DOCS + "/R119_*/ATLAS_MANIFEST.json")[0]))
    for name in man["cases"]:
        add("R119", pts[name])
    for r in (145, 146, 147, 148):
        plan = json.load(open(glob.glob(f"{DOCS}/R{r}_*/C4_PLAN.json")[0]))
        seen = []

        def walk(x):
            if isinstance(x, dict):
                g = x.get("geo") or x.get("geometry")
                if isinstance(g, str) and g not in seen:
                    seen.append(g)
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(plan)
        for g in seen:
            if g not in pts:
                raise SystemExit(f"R{r}: geometry {g} is not an R120 point")
            add(f"R{r}", pts[g])
    for r in (150, 151):
        lock = json.load(open(glob.glob(f"{DOCS}/R{r}_*/SOURCE_LOCK.json")[0]))
        for g in lock["geometries"]:
            add(f"R{r}", pts[g])
    return rows


def ricci_stf(n6, a3):
    from f0_independent_checks import ricci, stf
    n = np.array([[n6[0], n6[3], n6[4]], [n6[3], n6[1], n6[5]], [n6[4], n6[5], n6[2]]])
    return np.linalg.norm(stf(ricci(n, np.array(a3))))


def mat(n6):
    return np.array([[n6[0], n6[3], n6[4]], [n6[3], n6[1], n6[5]], [n6[4], n6[5], n6[2]]])


def six(m):
    return [m[0, 0], m[1, 1], m[2, 2], (m[0, 1] + m[1, 0]) / 2, (m[0, 2] + m[2, 0]) / 2, (m[1, 2] + m[2, 1]) / 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-root", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    rows = inventory()
    algebras, slices = OrderedDict(), OrderedDict()
    for r in rows:
        ka = tuple(r["n"] + r["a"])
        ks = tuple(r["n"] + r["a"] + r["shear"] + r["dust_beta"])
        r["algebra"] = algebras.setdefault(ka, f"g{len(algebras):03d}")
        r["slice"] = slices.setdefault(ks, f"s{len(slices):03d}")
    print(len(rows), "rows", len(algebras), "algebras", len(slices), "slices", "z_i", ZI, flush=True)
    if a.list:
        return
    lane = Lane(a.run_root, a.work, a.workers, a.threads)
    comp0 = composition(ZI)
    table0, rep0 = lane.rec_table(ZI)
    merged0, _ = lane.merged(ZI, "ZERO")
    oldc = {"dust_fraction": OLD_DUST, "neutrino_fraction": OLD_NU, "omega_lambda": OLD_LAMBDA}
    errors, info = {}, {}
    table16, rep16 = lane.rec_table(1600.0)
    merged16, _ = lane.merged(1600.0, "ZERO")

    def solve_algebra(item):
        key, gid = item
        n, av = mat(key[:6]), np.array(key[6:9])
        rec = {"n": list(key[:6]), "a": list(key[6:9])}
        try:
            ic = lane.ic(f"{gid}_probe", list(key[:6]), list(key[6:9]))
            lane.run(f"{gid}_probe", bass_args(ic, D, 1, oldc, table16, rep16["n_h_emit_m3"],
                                              rep16["reference_h_emit_s"], grid=GRID, los=None))
            p = lane.load(f"{gid}_probe")
            rec["regular_shear_z1600"] = vec(p["initial"]["shear"])
            rec["regular_shear_norm_z1600"] = frobenius(rec["regular_shear_z1600"])
            rec["regular_c_sigma"] = float(p["initial"]["regular_c_sigma"])
            rec["independent_stf_norm_gap"] = abs(ricci_stf(key[:6], key[6:9]) - float(p["initial"]["curvature_stf_norm"]))
            # the rank of N is a type invariant: class B data of rank one (IV) must not
            # acquire a second eigenvalue from the matching update
            w = np.linalg.eigvalsh(n)
            rank = int(np.sum(abs(w) > 1e-12 * max(abs(w).max(), 1e-300)))
            rk = "r" if rank == 1 and np.linalg.norm(av) > 0 else ""
            g = 60.0
            ni, ai = n / g, av / g
            hist = []
            for it in range(12):
                ic = lane.ic(f"{gid}{rk}_it{it}", six(ni), list(ai))
                lane.run(f"{gid}{rk}_it{it}", bass_args(ic, NSEG * D, NSEG, comp0, table0, rep0["n_h_emit_m3"],
                                                    rep0["reference_h_emit_s"], grid=GRID, los=None))
                f = lane.load(f"{gid}{rk}_it{it}")["final"]
                nf, af = mat(vec(f["n"])), np.array(vec(f["a"]))
                scale = math.sqrt(np.sum(n * n) + av @ av)
                miss = math.sqrt(np.sum((nf - n) ** 2) + np.sum((af - av) ** 2)) / scale if scale else 0.0
                hist.append(miss)
                if miss < 1e-6:
                    break
                grow = math.sqrt(np.sum(nf * nf) + af @ af) / math.sqrt(np.sum(ni * ni) + ai @ ai)
                ni = ni + (n - nf) / grow
                ai = ai + (av - af) / grow
                if np.linalg.norm(ai) > 0:          # keep the Jacobi identity N A = 0 exactly
                    u = ai / np.linalg.norm(ai)
                    pr = np.eye(3) - np.outer(u, u)
                    ni = pr @ ni @ pr
                if rk:
                    lam, vec_ = np.linalg.eigh(ni)
                    k = int(np.argmax(abs(lam)))
                    ni = lam[k] * np.outer(vec_[:, k], vec_[:, k])
            rec["rank_tag"] = rk
            rec.update(match_history=hist, matched=hist[-1] < 1e-6, n_i=six(ni), a_i=list(ai), iteration=len(hist) - 1,
                       evolved_shear_z1600=vec(f["shear"]), evolved_shear_norm_z1600=frobenius(vec(f["shear"])))
            rec["composition_z1600"] = restart(f)
            rec["hubble_ratio_z1600"] = float(f["hubble_ratio"])
            if not rec["matched"]:
                raise RuntimeError(f"no match: {hist}")
            ic = lane.path(f"{gid}{rk}_it{len(hist) - 1}.ic")
            lane.run(f"{gid}{rk}_regular", bass_args(ic, (NSEG + M) * D, NSEG + M, comp0, merged0, rep0["n_h_emit_m3"],
                                                 rep0["reference_h_emit_s"], grid=GRID, los=LOS,
                                                 extra=["--observer-frame", "host"]))
        except Exception as e:
            rec["error"] = repr(e)[-600:]
            print("ALGEBRA FAILED", gid, rec["error"][:300], flush=True)
        return gid, rec

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(a.workers) as ex:
        for i, (gid, rec) in enumerate(ex.map(solve_algebra, algebras.items())):
            info[gid] = rec
            if i % 10 == 0:
                print("algebra", i, gid, rec.get("match_history"), flush=True)

    jobs, slice_info = [], {}
    for ks, sid in slices.items():
        gid = algebras[ks[:9]]
        comp = info[gid].get("composition_z1600")
        if comp is None:
            continue
        h1 = rep0["reference_h_emit_s"] * info[gid]["hubble_ratio_z1600"]
        text = "".join(k + " " + " ".join(repr(float(x)) for x in v) + "\n"
                       for k, v in (("shear", ks[9:15]), ("n", ks[:6]), ("a", ks[6:9])))
        lie = lane.path(f"{sid}.lie")
        if not os.path.exists(lie):
            with open(lie, "x") as f:
                f.write(text)
        base = bass_args("X", M * D, M, comp, merged16, rep16["n_h_emit_m3"], h1, grid=GRID, los=LOS,
                         extra=["--observer-frame", "host"])
        base[base.index("--initial"):base.index("--initial") + 2] = ["--lie-ic", lie]
        if any(ks[15:18]):
            base += ["--dust-beta", ",".join(repr(x) for x in ks[15:18])]
        if not any(ks[:15]):                        # FLRW rows were run with --family FLRW
            i = base.index("--lie-ic")
            base[i:i + 2] = ["--family", "FLRW", "--shear", "0"]
        jobs.append((f"{sid}{info[gid].get('rank_tag', '')}_control", base))
    errors = lane.pool(jobs)

    archived = {}
    for r in rows:
        # archived skies with the unmodified opacity table and the host observer only
        if r["window"] not in (None, "baseline") or r["observer_frame"] not in (None, "host"):
            continue
        for mode in ("fine", "base"):
            d = glob.glob(f"{DOCS}/{r['round']}_*/raw/{mode}/{r['name']}/los_modes.tsv")
            if d and r["slice"] not in archived:
                archived[r["slice"]] = d[0]
    import r153_common as r153
    table, templates = [], {}
    for ks, sid in slices.items():
        gid = algebras[ks[:9]]
        g = info[gid]
        e = {"slice": sid, "algebra": gid, "n": list(ks[:6]), "a": list(ks[6:9]), "shear": list(ks[9:15]),
             "dust_beta": list(ks[15:18]), "old_shear_norm": frobenius(list(ks[9:15])),
             "regular_shear_norm": g.get("regular_shear_norm_z1600"),
             "old_minus_regular_shear_norm": (frobenius([x - y for x, y in zip(ks[9:15], g["regular_shear_z1600"])])
                                              if "regular_shear_z1600" in g else None),
             "rounds": sorted({r["round"] for r in rows if r["slice"] == sid}),
             "names": sorted({r["name"] for r in rows if r["slice"] == sid})[:6],
             "expected_type": next(r["expected_type"] for r in rows if r["slice"] == sid)}
        s, t = e["old_shear_norm"], e["regular_shear_norm"]
        if t is None:
            e["label"] = "BLOCKED"
        elif s == 0 and t == 0:
            e["label"] = "no_shear_either"
        elif t == 0 or s > 3 * t:
            e["label"] = "decaying_mode_model"
        elif s == 0:
            e["label"] = "zero_shear_start"
        elif t > 3 * s:
            e["label"] = "under_sheared_start"
        else:
            e["label"] = "within_factor_3"
        ctag = f"{sid}{g.get('rank_tag', '')}_control"
        if ctag in errors:
            e["control_error"] = errors[ctag]
        if "error" not in g and ctag not in errors and any(j[0] == ctag for j in jobs):
            reg, ctl = lane.load(f"{gid}{g.get('rank_tag', '')}_regular"), lane.load(ctag)
            e["los_gap_control_vs_regular"] = component_gaps(reg["los"], ctl["los"], 2, 8)
            e["cl_regular"] = {str(l): {k: reg["los_cl"][l][i] for k, i in (("TT", 0), ("TE", 1), ("EE", 3), ("BB", 5))} for l in (2, 3, 4)}
            e["cl_control"] = {str(l): {k: ctl["los_cl"][l][i] for k, i in (("TT", 0), ("TE", 1), ("EE", 3), ("BB", 5))} for l in (2, 3, 4)}
            e["dipole_regular_control"] = [mode_scale(reg["los"], 1, 1), mode_scale(ctl["los"], 1, 1)]
            e["regular_run"] = common_summary(reg)
            t = reg["run"]["lie_type_initial"], reg["run"]["lie_type_final"], ctl["run"]["lie_type_initial"], ctl["run"]["lie_type_final"]
            if set(t) != {e["expected_type"]}:
                raise SystemExit(f"{sid}: type labels {t}, expected {e['expected_type']}")
            e["control_run"] = common_summary(ctl)
            templates[f"{gid}_regular"] = reg["los"]
            templates[f"{sid}_control"] = ctl["los"]
            if sid in archived:
                old = r153.read_modes(archived[sid])
                e["archived"] = os.path.relpath(archived[sid], DOCS)
                e["los_gap_archived_vs_control"] = component_gaps(ctl["los"], old, 2, 8)
        table.append(e)
    write(a.out, {"schema": "htt.r154.c2_rebaseline/1", **lane.provenance(), "z_start_old": 1600.0, "z_i": ZI,
                  "note_start_redshift": "handoff text says z = 1100; every recorded R119-R151 plan starts at z = 1600",
                  "steps": [NSEG, M], "errors": errors, "algebras": info, "slices": table,
                  "rows": rows})
    keys = sorted(k for k in next(iter(templates.values())))
    np.savez_compressed(a.out.replace(".json", "_templates.npz"), lm=np.array(keys),
                        **{k: np.array([v[q] for q in keys]) for k, v in templates.items()})


if __name__ == "__main__":
    main()
