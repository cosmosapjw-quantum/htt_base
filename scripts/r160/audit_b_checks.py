"""Two checks of audit B: the mixed FP+SN sample, and the selection covariance in natural-log units."""
import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from scripts import cf4_release as cr
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r160 import verify as V
from scripts.r98 import cf4_p1 as old


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
    coras = V.Coras()
    out = {}
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s0 = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        g = cr.table("kcf4allgroup").set_index("pgc").loc[s0.ids]
        for lab, off in (("group_columns_as_released", (0.0, 0.0)), ("registered_FP_+0.126", (0.126, 0.0))):
            wf = np.nan_to_num(g.eDM_FP.to_numpy(float) ** -2.0, posinf=0.0)
            ws = np.nan_to_num(g.eDM_SNIa.to_numpy(float) ** -2.0, posinf=0.0)
            k = (wf + ws) > 0
            m = (wf * (np.nan_to_num(g.DM_FP.to_numpy(float)) + off[0]) + ws * np.nan_to_num(g.DM_SNIa.to_numpy(float)))[k] / (wf + ws)[k]
            q = replace(s0.take(k), mu=m, emu=(wf + ws)[k] ** -0.5)
            t, u, A, cov, obs, y, sig, vc, cm = V.prepared(H, q, cube, coras)
            out[f"FP_SN_{lab}"] = {"n": len(t.ids), **V.stat(obs - A @ (sw.conv(t) * u), cov + vc)}
        # calibration + boundary + depth tilt of R98, tilt in natural-log units (R99) or without the factor
        t, u, A, cov, obs, y, sig, vc, cm = V.prepared(H, s0, cube, coras)
        r = obs - A @ (sw.conv(t) * u)
        t3 = old.r97._parse_complete_table3_for_selected(t.ids)
        W = old.magnitude_weights(t3)
        f = old.r97.cf4_p0b.profile_method_offsets(t3["dm_vals_6"], t3["e_vals_6"])
        cal = np.full((7, 7), 0.087 ** 2)
        cal[1:6, 1:6] += f["cov_working_mag2"][1:, 1:]
        cal[6, 6] += 0.25
        T = -ci.MAG * A @ W
        C = cov + vc + T @ cal @ T.T
        full, z, pos = ci.Sample(ids, n, mu, emu, cz, v), cz / ci.C, (cz > 0) & (v > 0)
        sel = (z >= .01) & (z <= .10)
        base = ci.windows(H, full.take(sel))[2]
        J = np.array([ci.windows(H, full.take(sel | (pos & e)))[2] - base for e in (z < .01, z > .10)]).T
        tilt = []
        for k in range(7):
            w = W[:, k] / sig ** 2
            if w.sum() > 0:
                mb = (w * t.mu).sum() / w.sum()
                sd = np.sqrt((w * (t.mu - mb) ** 2).sum() / w.sum())
                tilt.append(A @ (W[:, k] * (t.mu - mb) / max(sd, 1e-3)))
        K = np.array(tilt).T
        for lab, x in (("measurement_and_coras", cov + vc), ("plus_calibration", C), ("plus_boundary_unit", C + J @ J.T),
                       ("plus_boundary_and_tilt_0.05_without_MAG", C + J @ J.T + .05 ** 2 * K @ K.T),
                       ("plus_boundary_and_tilt_0.05_natural_log", C + J @ J.T + (ci.MAG * .05) ** 2 * K @ K.T)):
            out[lab] = V.stat(r, x)
    a.output.write_text(json.dumps(out, indent=1) + "\n")
    for k, x in out.items():
        print(k, {q: round(w, 2) for q, w in x.items()})


if __name__ == "__main__":
    main()
