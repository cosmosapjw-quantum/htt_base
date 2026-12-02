"""Review the effect of the observation kernel using the R160 two-map cohort."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

from scripts import cf4_release as cr
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r160.verify import projected_split
from scripts.r98 import cf4_p1 as old


def audit(grid_path):
    with grid_path.open("rb") as stream:
        grid_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    if grid_hash != "b2c8c695c522c286d330a81774334829a2f8b92544990c6978cd8b0d4d43bf3f":
        raise ValueError("CF4++ source identity mismatch")
    with cr.use():
        h = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        parent = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        two_mpp, ok = sw.los(pf.load_text(sw.PV/"2MPP_redshift.txt"), parent)
        s = parent.take(ok)
        two_mpp = two_mpp[ok]
        a, _, _, y, sig = ci.windows(h, s)
        dirs = s.supergalactic()
        pos = (dirs*s.cz[:, None]/100+500)*128/1000-.5
        if np.min(pos) < 0 or np.max(pos) > 127:
            raise ValueError("outside the cell-center interpolation support")
        with np.load(grid_path, allow_pickle=False) as grid:
            radial, cartesian = grid["vr_mean"], grid["v_mean"]
        def linear(field):
            return map_coordinates(field, pos.T, order=1, mode="constant", cval=np.nan)
        fields = {
            "nearest_radial": radial[tuple(np.floor(pos+.5).astype(int).T)],
            "trilinear_radial": linear(radial),
            "trilinear_cartesian": np.einsum("ij,ij->i",np.array([linear(c) for c in cartesian]).T, dirs),
        }
        results = {tag: dict(correlation_with_2mpp=float(np.corrcoef(field, two_mpp)[0, 1]),
                             **projected_split(s, field, a, y, sig)) for tag, field in fields.items()}
        return dict(grid_sha256=grid_hash, selected=len(s.ids), axis="cell-centered, supergalactic",
                    ordered_id_sha256=hashlib.sha256(s.ids.astype("<i8").tobytes()).hexdigest(), kernels=results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--grid", type=Path, required=True)
    print(json.dumps(audit(p.parse_args().grid), indent=2, allow_nan=False))
