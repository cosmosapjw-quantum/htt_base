#!/usr/bin/env python3
"""R154 C2: one table per round from C2_REBASELINE.json (markdown on stdout)."""
import json
import statistics
import sys
from collections import Counter

d = json.load(open(sys.argv[1]))
by = {s["slice"]: s for s in d["slices"]}


def rng(v):
    v = [x for x in v if x is not None]
    return "-" if not v else f"{min(v):.1e} / {statistics.median(v):.1e} / {max(v):.1e}"


print("| 라운드 | 계획점 | 서로 다른 slice | 라벨 (slice 수) | 초기 shear / 정칙 shear (정칙 > 0인 slice, 최소/중앙/최대) | 정칙 shear = 0 인 slice | T 차이 | E 차이 | B 차이 |")
print("|---|---|---|---|---|---|---|---|---|")
for rnd in sorted({r["round"] for r in d["rows"]}):
    rows = [r for r in d["rows"] if r["round"] == rnd]
    ss = [by[x] for x in sorted({r["slice"] for r in rows})]
    lab = Counter(s["label"] for s in ss)
    ratio = [s["old_shear_norm"] / s["regular_shear_norm"] for s in ss if s["regular_shear_norm"] > 1e-12]
    zero = sum(s["regular_shear_norm"] <= 1e-12 for s in ss)
    gap = {c: [s["los_gap_control_vs_regular"][c] for s in ss if s["regular_shear_norm"] > 1e-12
               and s.get("los_gap_control_vs_regular") and s["los_gap_control_vs_regular"][c + "_scale"] > 1e-10] for c in "TEB"}
    print(f"| {rnd} | {len(rows)} | {len(ss)} | " + ", ".join(f"{k} {v}" for k, v in lab.most_common()) +
          f" | {rng(ratio)} | {zero} | " + " | ".join(rng(gap[c]) for c in "TEB") + " |")
