#!/usr/bin/env python3
"""R154 C7: does a committed REC species reference cover an early start?

Reads every committed REC reference slice, lists its redshift range and helium
owner, records the uncovered ranges for z_i in {1e4, 1e5}, and checks that BASS
refuses an early run on a reference that ends too soon (nothing is extrapolated).
The covered z = 2800 -> 1650 helium slice is run once per closure as an execution
check of the initial-data path with species chemistry; it is not an early start.
"""
import argparse
import glob
import gzip
import math
import os

from common import Lane, common_summary, component_gaps, composition, rotate, write

ap = argparse.ArgumentParser()
ap.add_argument("--run-root", required=True)
ap.add_argument("--work", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
lane = Lane(a.run_root, a.work, 1, 4)
refs = []
for f in sorted(glob.glob(os.path.join(a.run_root, "src/rec/research/r116_species_thermal/*.tsv.gz"))):
    text = gzip.open(f, "rt").read()
    lines = text.splitlines()
    first, last = lines[4].split(), lines[-1].split()
    z0 = float(first[7]) / 2.7255 - 1
    refs.append({"file": os.path.basename(f), "helium": lines[2], "z_start": z0, "duration": float(last[0]),
                 "z_end": (1 + z0) * math.exp(-float(last[0])) - 1, "n_h_m3": float(first[5]), "h_s": float(first[6])})
    open(lane.path(os.path.basename(f)[:-3]), "w").write(text)
top = max(r["z_start"] for r in refs)
out = {"schema": "htt.r154.c7_species_coverage/1", **lane.provenance(), "references": refs, "status": "BLOCKED_INPUT",
       "missing_redshift_ranges": {"z_i=1e4": [[top, 1.0e4]], "z_i=1e5": [[top, 1.0e5]],
                                   "both": "1650 to 1600 (no committed slice) and 20 to 0; one run accepts one helium owner phase, so even the covered phases cannot be chained"},
       "missing_physics": "a HeIII kinetic owner above the He I phase (REC HeliumModel rejects x_HeIII != 0 outside 'supplied' rates; R116-B)",
       "refusal_probes": [], "execution_checks": []}
n6, a3 = rotate([0, 2.4e-5, 1.6e-5, 0, 0, 0], [0, 0, 0])
for z in (1e4, 1e5):
    for closure in ("species-thermal", "species-sdirk"):
        comp = composition(z)
        tag = f"refuse_{z:g}_{closure}"
        args = ["--initial", lane.ic(f"ic_{z:g}", n6, a3), "--duration", repr(math.log(1 + z)), "--steps", "64", "--nmu", "10", "--nphi", "24",
                "--feedback", "recoil", "--expansion-equation", "gauss-reduced", "--dust-fraction", repr(comp["dust_fraction"]),
                "--baryon-fraction", "0.157", "--neutrino-fraction", repr(comp["neutrino_fraction"]), "--omega-lambda", repr(comp["omega_lambda"]),
                "--recombination", closure, "--species-reference", lane.path("helium.tsv"), "--collision", "sdirk2", "--lie-update", "congruence"]
        try:
            lane.run(tag, args)
            out["refusal_probes"].append({"tag": tag, "accepted": True})
        except RuntimeError as e:
            out["refusal_probes"].append({"tag": tag, "accepted": False, "error": str(e)[:400]})
        print(out["refusal_probes"][-1], flush=True)
h = next(r for r in refs if r["file"] == "helium.tsv.gz")
comp = composition(h["z_start"])
n6, a3 = rotate([0, 3.6e-4, 2.4e-4, 0, 0, 0], [0, 0, 0])
runs = {}
for closure in ("species-thermal", "species-sdirk"):
    for steps in (256, 512):
        tag = f"he_{closure}_{steps}"
        args = ["--initial", lane.ic("ic_he", n6, a3), "--duration", repr(h["duration"]), "--steps", str(steps), "--nmu", "12", "--nphi", "28",
                "--feedback", "recoil", "--expansion-equation", "gauss-reduced", "--dust-fraction", repr(comp["dust_fraction"]),
                "--baryon-fraction", "0.157", "--neutrino-fraction", repr(comp["neutrino_fraction"]), "--omega-lambda", repr(comp["omega_lambda"]),
                "--recombination", closure, "--species-reference", lane.path("helium.tsv"), "--collision", "sdirk2", "--lie-update", "congruence",
                "--los-lmax", "8", "--los-ntheta", "16", "--los-nphi", "32"]
        try:
            lane.run(tag, args)
            r = lane.load(tag)
            runs[tag] = r
            out["execution_checks"].append({"tag": tag, **common_summary(r)})
        except RuntimeError as e:
            out["execution_checks"].append({"tag": tag, "error": str(e)[:500]})
        print(tag, out["execution_checks"][-1].get("error", "ok"), flush=True)
for c in ("species-thermal", "species-sdirk"):
    x, y = runs.get(f"he_{c}_256"), runs.get(f"he_{c}_512")
    if x and y:
        out[f"step_gap_{c}"] = component_gaps(y["los"], x["los"], 2, 8)
write(a.out, out)
