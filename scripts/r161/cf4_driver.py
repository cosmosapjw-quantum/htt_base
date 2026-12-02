"""Run from the HTT repository with PYTHONPATH including its root."""
import hashlib
import json
import numpy as np
from scripts.r161.shell_information import completion_diagnostic, direction_fractions, posterior_summary, split_design
from scripts import cf4_release as cr
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r98 import cf4_p1 as old


def cf4_data():
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s0 = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
        u, ok = sw.los(cube, s0)
        s = s0.take(ok)
        a, _, _, y, sig = ci.windows(H, s)
    b = np.eye(4)[np.digitize(s.cz / ci.C, (0.02, 0.03, 0.045))]
    x = (sw.conv(s) * u[ok])[:, None] * b
    result = split_design(x, y, sig, b, a[sw.KEEP])
    result["group_id_sha256_le_i8"] = hashlib.sha256(s.ids.astype('<i8').tobytes()).hexdigest()
    result["n_release_selected"] = len(j)
    result["shell_counts"] = b.sum(axis=0).astype(int).tolist()
    result["direction_fractions"] = direction_fractions(result)
    scalars = {}
    for name in ("full", "window", "complement"):
        f, h = np.sum(result[name]["fisher"]), np.sum(result[name]["score"])
        scalars[name] = [h/f, 1/np.sqrt(f)]
    result["shared_scale_r160_check"] = scalars
    result["scalar_fraction"] = np.sum(result["window"]["fisher"]) / np.sum(result["full"]["fisher"])
    result["independent_shell_priors"] = {str(tau): posterior_summary(result, np.ones(4), np.eye(4)*tau**2)
                                          for tau in (0.25, 0.5, 1., 2.)}
    result["completion_tau_half"] = completion_diagnostic(result, np.ones(4), np.eye(4) * .25)
    return result


if __name__ == "__main__":
    print(json.dumps(cf4_data(), indent=2, allow_nan=False))
