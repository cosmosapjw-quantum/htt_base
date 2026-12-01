"""Owner of the CF4 distances and redshifts used by new analyses.

Release `edd_20261201`: Extragalactic Distance Database tables kcf4allvel (group modulus,
error, redshift, velocities), kcf4allgroup (group moduli per indicator) and kallcf4 (galaxies),
downloaded 2026-12-01.  It replaces VizieR J/ApJ/944/94 table2-4, whose SDSS Fundamental Plane
log distance ratios are reversed and whose redshifts of 56 % of the groups are low by about
z/4 (R157).  The VizieR tables stay available for replay of records R97-R156 only.

EDD leaves the error of 228 groups with only geometric or stellar anchors empty.  They keep the
J/ApJ/944/94 table4 error (their modulus is the same there); no other value is taken from VizieR.
The EDD columns Vpds, Vpwf and Vpec are passed through but not used by the estimators.

Cohort: EDD groups with 0.01 <= Vcmb/c <= 0.10, ordered by PGC.

`use()` is a context manager that points the historical modules (scripts.r95, r97, r98 and
everything importing them) at this release, so their estimators run unchanged:

    with cf4_release.use():
        ...
"""
from __future__ import annotations

import contextlib
import hashlib
import io
from pathlib import Path

import numpy as np

EDD = Path("/mnt/extdrive/workdir/raw/2M++/EDD")
DROPIN = Path("/mnt/extdrive/htt_downloads/htt_r158/cf4_edd")
SHA256 = {
    "kallcf4.csv": "be66e6b5dd0829333245b06caa7f8f12d7c4f104b2cb7d0cbb4cc47e6d418690",
    "kcf4allgroup.csv": "c41f3c480a0d20d45076e6542412650b7449cc08da63989ddf58274144ca4829",
    "kcf4allvel.csv": "d1a658b6d76e571b6f33eb3aab47ccc8344b7b3c43f8c794110aaf34693a5484",
}
Z_MIN, Z_MAX = 0.01, 0.10
C = 299792.458
_TABLES: dict = {}


def table(name):
    """EDD table with unprefixed columns; the content hash is checked once per process."""
    import pandas as pd
    if name not in _TABLES:
        raw = (EDD / f"{name}.csv").read_bytes()
        if hashlib.sha256(raw).hexdigest() != SHA256[f"{name}.csv"]:
            raise ValueError(f"EDD table changed: {name}")
        t = pd.read_csv(io.BytesIO(raw))
        t.columns = [c.split(".")[-1] for c in t.columns]
        _TABLES[name] = t
    return _TABLES[name]


ANCHOR_ERRORS = Path("/mnt/extdrive/workdir/raw/cf4_full/table4.dat")


def groups():
    """kcf4allvel with the anchor-only errors filled, ordered by PGC."""
    if "groups" not in _TABLES:
        t = table("kcf4allvel").sort_values("pgc").reset_index(drop=True).copy()
        miss = ~(t.eDM > 0)
        a = table("kcf4allgroup").set_index("pgc").loc[t.pgc[miss]]
        if not ((a.DM_cal > 0) & ~(a.DM_av > 0)).all():
            raise ValueError("a group without error is not anchor-only")
        err = {int(l[:7]): (float(l[8:14]), float(l[15:20])) for l in ANCHOR_ERRORS.read_text().splitlines() if l.strip()}
        val = [err.get(int(p), (np.nan, np.nan)) for p in t.pgc[miss]]
        if max(abs(v[0] - d) for v, d in zip(val, t.DMzp[miss]) if np.isfinite(v[0])) > 0.0015:
            raise ValueError("anchor modulus differs between the releases")
        t["eDM"] = t.eDM.astype(float)
        t.loc[miss, "eDM"] = [v[1] for v in val]
        _TABLES["groups"] = t[(t.eDM > 0) & np.isfinite(t.DMzp)].reset_index(drop=True)
    return _TABLES["groups"]


def catalog():
    """Same tuple as scripts.r98.cf4_p1.catalog: ids, mu, emu, cz, fV, Vpds, Vpwf, Vpec, n(ICRS), Vls."""
    t = groups()
    ra, de = np.deg2rad(t.RA.to_numpy(float)), np.deg2rad(t.DE.to_numpy(float))
    n = np.column_stack((np.cos(ra) * np.cos(de), np.sin(ra) * np.cos(de), np.sin(de)))
    col = [t[c].to_numpy(float) for c in ("DMzp", "eDM", "Vcmb", "fV", "Vpds", "Vpwf", "Vpec")]
    ids = t.pgc.to_numpy(np.int64)
    if len(np.unique(ids)) != len(ids):
        raise ValueError("duplicate EDD groups")
    return (ids, *col, n, t.Vls.to_numpy(float))


def selected():
    ids, mu, emu, cz, *_ = catalog()
    return np.flatnonzero((cz / C >= Z_MIN) & (cz / C <= Z_MAX))


_F = lambda v, w, d: " " * w if not np.isfinite(v) else f"{v:{w}.{d}f}"
_I = lambda v, w: " " * w if not np.isfinite(v) else f"{int(round(v)):{w}d}"


def _put(buf, start, text):
    """Place text at a 1-based byte position."""
    buf[start - 1:start - 1 + len(text)] = text


def write_dropin(out=DROPIN):
    """EDD content in the byte layout of J/ApJ/944/94 table2-4 for readers of the old files."""
    out.mkdir(parents=True, exist_ok=True)
    g = groups()
    rows = []
    for r in g.itertuples():
        b = [" "] * 157
        for s, t in ((1, _I(r.pgc, 7)), (9, _F(r.DMzp, 6, 3)), (16, _F(r.eDM, 5, 3)), (22, _F(r.D, 5, 1)), (28, _I(r.Vhel, 5)),
                     (34, _I(r.Vls, 5)), (40, _I(r.Vcmb, 5)), (46, _I(r.fV, 5)), (52, _I(r.Vpds, 6)), (59, _I(r.Vpwf, 5)),
                     (65, _I(r.Vpec, 5)), (71, _F(r.Hi, 5, 1)), (77, _F(r.logH, 6, 3)), (84, _F(r.RA, 8, 4)), (93, _F(r.DE, 8, 4)),
                     (102, _F(r.glon, 8, 4)), (111, _F(r.glat, 8, 4)), (120, _F(r.sgl, 8, 4)), (129, _F(r.sgb, 8, 4)),
                     (138, _I(r.SGX, 6)), (145, _I(r.SGY, 6)), (152, _I(r.SGZ, 6))):
            _put(b, s, t)
        rows.append("".join(b))
    (out / "table4.dat").write_text("\n".join(rows) + "\n")
    q = table("kcf4allgroup").set_index("pgc").loc[g.pgc].reset_index()
    v = g.set_index("pgc")
    rows = []
    for r in q.itertuples():
        b = [" "] * 190
        av = r.DM_av if np.isfinite(r.DM_av) and r.DM_av > 0 else 0.0
        o = lambda x, w: _I(x, w)
        for s, t in ((1, _I(r.pgc, 7)), (9, _F(v.DMzp[r.pgc], 6, 3)), (16, _F(av, 6, 3)), (23, _F(v.eDM[r.pgc], 5, 3)), (29, _I(r.Vcmb, 5)),
                     (35, _F(r.RA, 8, 4)), (44, _F(r.DE, 8, 4)), (53, _F(r.GLong, 8, 4)), (62, _F(r.GLat, 8, 4)), (71, _F(r.SGL, 8, 4)),
                     (80, _F(r.SGB, 8, 4)), (89, o(r.Nc, 2)), (92, _F(r.DM_cal, 6, 3)), (99, o(r.Nsn, 1)), (101, _F(r.DM_SNIa, 6, 3)),
                     (108, _F(r.eDM_SNIa, 5, 3)), (114, o(r.Nfp, 3)), (118, _F(r.DM_FP, 6, 3)), (125, _F(r.eDM_FP, 5, 3)), (131, o(r.Ntf, 2)),
                     (134, _F(r.DM_TFR, 6, 3)), (141, _F(r.eDM_TFR, 5, 3)), (147, o(r.Nsbfo, 3)), (151, _F(r.DM_SBFo, 6, 3)),
                     (158, _F(r.eDM_SBFo, 5, 3)), (164, o(r.Nsbfi, 1)), (166, _F(r.DM_SBFir, 6, 3)), (173, _F(r.eDM_SBFir, 5, 3)),
                     (179, _F(r.DM_SNII, 6, 3)), (186, _F(r.eDM_SNII, 5, 3))):
            _put(b, s, t)
        rows.append("".join(b))
    (out / "table3.dat").write_text("\n".join(rows) + "\n")
    rows = []
    for r in table("kallcf4").sort_values("pgc").itertuples():
        one = getattr(r, "_2", None)
        b = [" "] * 190
        for s, t in ((1, _I(r.pgc, 7)), (9, _I(one, 7)), (17, _I(r.T17, 5)), (23, _I(r.Vcmb, 5)), (29, _F(r.DM, 6, 3)), (36, _F(r.eDM, 5, 3)),
                     (42, _F(r.DMsnIa, 6, 3)), (49, _F(r.eDMsn1, 4, 2)), (54, _F(r.DMtf, 6, 3)), (61, _F(r.eDMtf, 4, 2)),
                     (66, _F(r.DMfp, 6, 3)), (73, _F(r.eDMfp, 4, 2)), (78, _F(r.DMsbf, 6, 3)), (85, _F(r.eDMsbf, 5, 3)),
                     (91, _F(r.DMsnII, 6, 3)), (98, _F(r.eDMsn2, 4, 2)), (103, _F(r.DMtrgb, 5, 2)), (109, _F(r.eDMt, 4, 2)),
                     (114, _F(r.DMcep, 6, 3)), (121, _F(r.eDMcep, 5, 3)), (127, _F(r.DMmas, 5, 2)), (133, _F(r.eDMmas, 4, 2)),
                     (138, _F(r.RA, 8, 4)), (147, _F(r.DE, 8, 4)), (156, _F(r.glon, 8, 4)), (165, _F(r.glat, 8, 4)), (174, _F(r.sgl, 8, 4)), (183, _F(r.sgb, 8, 4))):
            _put(b, s, t)
        rows.append("".join(b))
    (out / "table2.dat").write_text("\n".join(rows) + "\n")
    (out / "ReadMe").write_text("EDD kallcf4/kcf4allgroup/kcf4allvel (2026-12-01) in the byte layout of J/ApJ/944/94 table2-4\n" * 15)
    ids, mu, emu, cz, v_, *_, n, _ = catalog()
    j = selected()
    fam = method_family(ids[j])
    np.savez(out / "selected_source_observables_edd.npz", z_CMB=cz[j] / C, dmzp=mu[j], e_dmzp=emu[j], n_J2000=n[j], method_family=fam, group_id=ids[j])


def method_family(ids):
    """FP / TF / SN / OTHER by the largest inverse-variance share in kcf4allgroup."""
    q = table("kcf4allgroup").set_index("pgc").loc[ids]
    w = np.nan_to_num(np.column_stack([q[c].to_numpy(float) ** -2.0 for c in ("eDM_FP", "eDM_TFR", "eDM_SNIa", "eDM_SBFo", "eDM_SBFir", "eDM_SNII")]), posinf=0.0)
    o = np.column_stack((w[:, :3], w[:, 3:].sum(1)))
    return np.where(o.sum(1) > 0, np.array(["FP", "TF", "SN", "OTHER"])[o.argmax(1)], "OTHER")


@contextlib.contextmanager
def use():
    """Run the historical CF4 modules on this release."""
    from scripts.r95 import sq_cf4_synthesis as r95
    from scripts.r97 import cf4_genealogy_and_partial_id as r97
    from scripts.r98 import cf4_p1 as r98
    saved = (r95.SELECT, r95._load_h03, r97.RAW_CF4, r98.catalog)
    load = r95._load_h03

    def load_h03():
        H = load()

        def source(path, expected_sha=None):
            with np.load(path, allow_pickle=False) as f:
                return H.Input(*[f[k].copy() for k in ("z_CMB", "dmzp", "e_dmzp", "n_J2000", "method_family", "group_id")])
        H.source = source
        return H
    try:
        r95.SELECT, r95._load_h03 = DROPIN / "selected_source_observables_edd.npz", load_h03
        r97.RAW_CF4, r98.catalog = DROPIN, catalog
        yield
    finally:
        r95.SELECT, r95._load_h03, r97.RAW_CF4, r98.catalog = saved
