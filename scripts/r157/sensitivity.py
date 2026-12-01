"""Sensitivity of the residual quadrupole to the measurement variance (chosen after the main run).

Factor 1.24 is the noise variance over the analytic variance in the SDSS PV mocks.  It is
applied to every group or only to groups dominated by SDSS Fundamental Plane distances.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    H = ci.old.r95._load_h03()
    vc = np.array([c for c in json.loads(pf.CORAS.read_text())["configs"] if c["n_draws"] == 256][0]["sample_covariance_36x36"])
    cubes = {m: pf.load_text(sw.PV / f"{m}.txt") for m in ("2MPP_redshift", "2MRS_redshift")}
    S = ci.variants()
    out = {"schema": "htt.r157.sensitivity/1", "variance_factor": 1.24, "chosen_after_main_run": True, "results": {}}
    for nm in ("V", "E"):
        _, ok = sw.los(cubes["2MPP_redshift"], S[nm])
        t = S[nm].take(ok)
        A, cov, obs, _, sig = ci.windows(H, t)
        F = ci.method_fractions(t.ids)
        T = A @ (-ci.MAG * F)
        sd = np.where(F[:, 0] > 0.5, 1.24, 1.0)
        covs = {"analytic": cov, "all_x1.24": 1.24 * cov, "sdss_x1.24": (A * sig * sd) @ (A * sig).T}
        for m, cube in cubes.items():
            b = A @ (sw.conv(t) * sw.los(cube, t)[0])
            for c, M in covs.items():
                for pr in (0.0, 0.02, 0.05):
                    for s in (1.0, "fit"):
                        tot = M + vc + pr ** 2 * T @ T.T
                        sc = 1.0 if s == 1.0 else float(sw.gls(obs[sw.KEEP], b[sw.KEEP][:, None], tot[np.ix_(sw.KEEP, sw.KEEP)])[0][0])
                        r = obs - sc * b
                        out["results"][f"{nm}|{m}|{c}|zp{pr}|s={s}"] = {"s": sc, "stf_20": sw.quad(r, tot, sw.STF), "dipole_12": sw.quad(r, tot, sw.DIP), "both_32": sw.quad(r, tot, sw.KEEP)}
    a.output.write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out["results"].items():
        if k.startswith("E"):
            print(k, {x: round(y, 2) for x, y in v.items()})


if __name__ == "__main__":
    main()
