"""Compare the corrected CF4++ mean field with the 2M++ redshift grid on identical EDD rows."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts import cf4_release as cr
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r160.verify import projected_split
from scripts.r98 import cf4_p1 as old

GRID_HASH = "b2c8c695c522c286d330a81774334829a2f8b92544990c6978cd8b0d4d43bf3f"

def sg_indices(galactic, cz):
    """Supergalactic Cartesian cell at the provider's cz/(100 km/s) radius in h^-1 Mpc."""
    def direction(l, b):
        l, b = np.deg2rad([l, b])
        return np.array([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)])
    x, z = direction(137.37, 0), direction(47.37, 6.32)
    basis = np.array([x, np.cross(z, x), z])
    coord = (galactic @ basis.T) * (cz / 100)[:, None]
    ijk = np.floor((coord + 500) * (128 / 1000)).astype(int)
    return ijk, ((ijk >= 0) & (ijk < 128)).all(axis=1)

def compare(grid):
    with grid.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != GRID_HASH:
            raise ValueError("expected corrected CF4++ grid bytes")
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s0 = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        u2m, ok2m = sw.los(pf.load_text(sw.PV / "2MPP_redshift.txt"), s0)
        ijk, inside = sg_indices(s0.galactic(), s0.cz)
        ok = ok2m & inside
        with np.load(grid, allow_pickle=False) as data:
            index = tuple(ijk[ok].T)
            cf = data["vr_mean"][index]
            rms = data["vr_std"][index]
        if not np.isfinite(np.r_[cf, rms]).all() or np.any(rms < 0):
            raise ValueError("invalid CF4++ values on the EDD selection")
        s = s0.take(ok)
        a, _, _, y, sig = ci.windows(H, s)
        counts = np.bincount(np.digitize(s.cz / ci.C, [.02, .03, .045]), minlength=4)
        results = {name: projected_split(s, field, a, y, sig)
                   for name, field in [("cf4pp", cf), ("2MPP_redshift", u2m[ok])]}
    return dict(schema="htt.r161.cf4pp-field/1", grid_sha256=GRID_HASH, n_edd=len(j),
                n_common=len(s.ids), outside_cf4pp=int(np.sum(~inside)), bins=counts.tolist(),
                id_order_sha256=hashlib.sha256(s.ids.astype("<i8").tobytes()).hexdigest(),
                map_correlation=float(np.corrcoef(cf, u2m[ok])[0, 1]),
                median_cell_radial_rms_km_s=float(np.median(rms)),
                distinct_cf4pp_cells=len(np.unique(ijk[ok], axis=0)), scales=results,
                scope="CF4++ is reconstructed using related CF4 data. Scales condition on the maps, four shell offsets and diagonal distance errors. The shared data, the map covariance and calibration preclude an independent significance statement.")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--grid", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(compare(a.grid), indent=2, allow_nan=False))
