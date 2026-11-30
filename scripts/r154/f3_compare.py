#!/usr/bin/env python3
"""R154 F3: compare a local R153 campaign report with the committed one.

Every leaf except wall-clock seconds and binary hashes is compared. Numeric
leaves give |local - cloud| and the deviation relative to |cloud|; leaves whose
key path marks a difference of two skies or a constraint residual ("gap",
"order", "gauss", "codazzi", "jacobi", "residual", "correction") sit on a
roundoff floor and are summarized in a separate class. Nothing is dropped: each
class lists its count and its worst entry.
"""
import argparse
import json
import math

SKIP = ("seconds", "_binary_sha256")
FLOOR = ("gap", "order", "gauss", "codazzi", "jacobi", "residual", "correction", "momentum_3")


def leaves(x, path=()):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, path + (str(k),))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, path + (str(i),))
    elif isinstance(x, str):
        try:
            parts = [float(t) for t in x.replace(",", " ").replace("[", " ").replace("]", " ").replace("Some(", " ").replace(")", " ").split()]
        except ValueError:
            parts = None
        if parts:
            for i, v in enumerate(parts):
                yield path + (f"s{i}",), v
        else:
            yield path, x
    else:
        yield path, x


def compare(local, cloud):
    a, b = dict(leaves(local)), dict(leaves(cloud))
    out = {"missing_local": sorted("/".join(k) for k in b if k not in a and not any(s in "/".join(k) for s in SKIP)),
           "extra_local": sorted("/".join(k) for k in a if k not in b and not any(s in "/".join(k) for s in SKIP)),
           "unequal_nonnumeric": [], "classes": {}}
    acc = {}
    for k in b:
        path = "/".join(k)
        if k not in a or any(s in path for s in SKIP):
            continue
        x, y = a[k], b[k]
        if isinstance(x, bool) or isinstance(y, bool) or not (isinstance(x, (int, float)) and isinstance(y, (int, float))):
            if x != y:
                out["unequal_nonnumeric"].append([path, x, y])
            continue
        low = path.lower()
        small = abs(y) < 1e-13
        cls = "differences_and_residuals" if any(s in low for s in FLOOR) else (
            "values_below_1e-13" if small else "values")
        if cls == "values" and ("/EE" in path or "/BB" in path or "/TE" in path or "/TT" in path or "by_l" in path):
            # C_l of a mode on the a_lm floor: |a| ~ 1e-15, C_l ~ 1e-28 handled above
            cls = "spectra" if abs(y) > 1e-24 else "spectra_on_floor"
        d = abs(x - y)
        r = d / abs(y) if y != 0 else (0.0 if d == 0 else math.inf)
        c = acc.setdefault(cls, {"count": 0, "identical": 0, "max_rel": 0.0, "max_rel_at": None, "max_abs": 0.0, "max_abs_at": None})
        c["count"] += 1
        c["identical"] += d == 0
        if r > c["max_rel"]:
            c["max_rel"], c["max_rel_at"] = r, [path, x, y]
        if d > c["max_abs"]:
            c["max_abs"], c["max_abs_at"] = d, [path, x, y]
    out["classes"] = acc
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=3, action="append", metavar=("NAME", "LOCAL", "CLOUD"), required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rep = {"schema": "htt.r154.f3_compare/1", "reports": {}}
    for name, l, c in a.pair:
        rep["reports"][name] = compare(json.load(open(l)), json.load(open(c)))
    with open(a.out, "x") as f:
        json.dump(rep, f, indent=1)
    for name, r in rep["reports"].items():
        print(name, "missing", len(r["missing_local"]), "extra", len(r["extra_local"]), "nonnumeric", r["unequal_nonnumeric"][:4])
        for cls, v in r["classes"].items():
            print("   ", cls, v["count"], "identical", v["identical"], "max_rel", v["max_rel"], v["max_rel_at"])
