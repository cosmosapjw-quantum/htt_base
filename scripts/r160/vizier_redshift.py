"""Closed form of the VizieR group redshift shift: quadratic, comoving, look-back and related candidates."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import cf4_release as cr
from scripts.r98 import cf4_p1 as old

C = cr.C


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    vid, _, _, vcz, *_ = old.catalog()
    g = cr.groups().set_index("pgc")
    k = np.isin(vid, g.index)
    V, E = vcz[k], g.Vcmb.loc[vid[k]].to_numpy(float)
    nm = cr.table("kallcf4").groupby("1PGC").size().reindex(vid[k]).to_numpy()
    sel = (np.abs(V - E) > 5) & (E > 3000)
    V, E, nm = V[sel], E[sel], nm[sel]
    z = E / C
    grid = np.linspace(0, 0.12, 20001)

    def dc(om):
        e = 1 / np.sqrt(om * (1 + grid) ** 3 + 1 - om)
        return np.interp(z, grid, np.concatenate(([0], np.cumsum(0.5 * (e[1:] + e[:-1]) * np.diff(grid))))) * C

    q = lambda q0: C * z * (1 - 0.5 * (1 + q0) * z)
    q3 = lambda om: C * z * (1 - 0.75 * om * z + (0.5 * (3 * (0.5 * 3 * om - 1) ** 2 + (0.5 * 3 * om - 1) - 1) / 3 * z ** 2 + 0.0))
    cand = {f"comoving_Om{om:.3f}": dc(om) for om in (0.27, 0.3, 0.305, 0.308, 0.31, 0.315)}
    cand |= {f"quadratic_q0_Om{om:.3f}": q(1.5 * om - 1) for om in (0.27, 0.3, 0.305, 0.308, 0.31, 0.315)}
    # free quadratic coefficient: fraction maximized
    ks = np.arange(0.200, 0.260, 0.0005)
    fr = [float(np.mean(np.abs(V - C * (z - x * z * z)) <= 2)) for x in ks]
    b = float(ks[int(np.argmax(fr))])
    cand["quadratic_best_k"] = C * (z - b * z * z)
    res = {n: {"within_1_2_5_kms_all": [float(np.mean(np.abs(V - m) <= t)) for t in (1, 2, 5)],
               "within_2_kms_single_member": float(np.mean(np.abs(V - m)[nm == 1] <= 2)), "rms": float(np.sqrt(np.mean((V - m) ** 2)))} for n, m in cand.items()}
    m = cand["quadratic_best_k"]
    far = np.abs(V - m) > 2
    out = {"affected": int(sel.sum()), "best_k": b, "candidates": res, "residual_of_best_gt_2kms": {"n": int(far.sum()), "single_member_share": float(np.mean(nm[far] == 1)),
           "single_member_share_of_others": float(np.mean(nm[~far] == 1)), "median_kms": float(np.median(np.abs(V - m)[far]))}}
    a.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=0)[:2600])


if __name__ == "__main__":
    main()
