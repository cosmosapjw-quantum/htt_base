"""CF4 group inputs for the R98 windows in the VizieR and the EDD releases.

The R98 window sample reads VizieR J/ApJ/944/94 table4.  `variants` returns the same groups
with the distance modulus and the redshift taken from either release:
V (VizieR), V_mu (EDD modulus, VizieR redshift), V_cz (EDD redshift, VizieR modulus), E (EDD).
Zero points differ by 0.01 mag between the releases; a constant is absorbed in the window
monopoles.  No new coefficient definition: `y = ln(fV / H) - (ln 10 / 5) (DM - 25)`.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.r104 import cf4_2mrs_field as r104
from scripts.r98 import cf4_p1 as old

C = 299792.458
MAG = np.log(10.0) / 5.0
RAW = Path("/mnt/extdrive/workdir/raw/2M++")
EDD = RAW / "EDD"
VIZIER = Path("/mnt/extdrive/workdir/raw/cf4_full")
METHODS = ("SDSS_FP", "6dF_FP", "other_FP", "TF", "SN", "other")


def edd(name):
    t = pd.read_csv(EDD / f"{name}.csv")
    t.columns = [c.split(".")[-1] for c in t.columns]
    return t


def vizier_members():
    """PGC, 1PGC, Vcmb, DM, DMsnIa, DMtf, DMfp of table2.dat."""
    f = lambda s: float(s) if s.strip() else np.nan
    rows = [(int(l[:7]), int(l[8:15]), f(l[22:27]), f(l[28:34]), f(l[41:47]), f(l[53:59]), f(l[65:71]))
            for l in (VIZIER / "table2.dat").read_text().splitlines()]
    return pd.DataFrame(rows, columns=["pgc", "g", "cz", "DM", "sn", "tf", "fp"])


def curvature(z):
    """CF4 f_i with q0 from Omega_m = 0.27, Omega_Lambda = 0.73."""
    q0 = 0.5 * 0.27 - 0.73
    return 1 + 0.5 * (1 - q0) * z - (1 - q0 - 3 * q0 ** 2 + 1) * z ** 2 / 6


def hubble_modulus(cz):
    z = np.asarray(cz, float) / C
    return 5 * np.log10(curvature(z) * np.asarray(cz, float) / 74.6) + 25


def galaxy_survey_flags(pgc, sdss=None, six=None):
    sdss = edd("ksdssfpdistvpub").pgc if sdss is None else sdss
    six = edd("k6dfgsrev").pgc if six is None else six
    return np.isin(pgc, sdss), np.isin(pgc, six)


def method_fractions(ids):
    """Inverse-variance shares of each indicator in the group modulus, from kallcf4 members.

    SDSS and 6dF FP members share the FP entry; galaxies in both are put in 'SDSS_FP'.
    """
    a = edd("kallcf4")
    ins, in6 = galaxy_survey_flags(a.pgc)
    fp = a.DMfp.notna().to_numpy()
    cols = {"SDSS_FP": np.where(fp & ins, a.eDMfp ** -2.0, 0), "6dF_FP": np.where(fp & in6 & ~ins, a.eDMfp ** -2.0, 0),
            "other_FP": np.where(fp & ~ins & ~in6, a.eDMfp ** -2.0, 0), "TF": a.eDMtf ** -2.0,
            "SN": a.eDMsn1 ** -2.0}
    other = np.zeros(len(a))
    for c in ("eDMsbf", "eDMsn2", "eDMt", "eDMcep", "eDMmas"):
        other += np.nan_to_num((a[c] ** -2.0).to_numpy(), nan=0.0, posinf=0.0)
    cols["other"] = other
    t = pd.DataFrame({k: np.nan_to_num(np.asarray(v, float), nan=0.0, posinf=0.0) for k, v in cols.items()})
    t["g"] = a["1PGC"]
    s = t.groupby("g").sum().reindex(ids).fillna(0.0)[list(METHODS)].to_numpy()
    tot = s.sum(1, keepdims=True)
    return np.divide(s, tot, out=np.zeros_like(s), where=tot > 0)


@dataclass(frozen=True)
class Sample:
    ids: np.ndarray
    n: np.ndarray          # ICRS unit vectors
    mu: np.ndarray
    emu: np.ndarray
    cz: np.ndarray
    v: np.ndarray          # f V

    def take(self, m):
        return replace(self, **{k: getattr(self, k)[m] for k in self.__dataclass_fields__})

    def supergalactic(self):
        return r104.to_galactic(self.n) @ r104.galactic_to_supergalactic().T

    def galactic(self):
        return r104.to_galactic(self.n)


def variants():
    """R98 groups that both releases contain (35,968), in id order, for the four variants."""
    ids, mu, emu, cz, v, *_, n, _ = old.catalog()
    H = old.r95._load_h03()
    inp = H.source(old.r95.SELECT)
    j = np.flatnonzero((cz / C >= .01) & (cz / C <= .10))
    j = j[np.argsort(ids[j])]
    if not np.array_equal(ids[j], inp.ids):
        raise ValueError("selected row drift")
    g = edd("kcf4allvel").set_index("pgc")
    both = np.isin(ids[j], g.index)
    j = j[both]
    e = g.loc[ids[j]]
    V = Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
    ez, ev, em, ee = (e[c].to_numpy(float) for c in ("Vcmb", "fV", "DMzp", "eDM"))
    ee = np.where(ee > 0, ee, emu[j])      # two anchor groups carry no EDD error
    return {"V": V, "V_mu": replace(V, mu=em, emu=ee), "V_cz": replace(V, cz=ez, v=ev),
            "E": replace(V, mu=em, emu=ee, cz=ez, v=ev)}


def edd_selection():
    """Groups chosen by EDD redshift 0.01 <= z <= 0.10 directly."""
    g = edd("kcf4allvel")
    g = g[(g.Vcmb / C >= .01) & (g.Vcmb / C <= .10) & (g.eDM > 0)].sort_values("pgc")
    ra, de = np.deg2rad(g.RA.to_numpy()), np.deg2rad(g.DE.to_numpy())
    n = np.column_stack((np.cos(ra) * np.cos(de), np.sin(ra) * np.cos(de), np.sin(de)))
    return Sample(g.pgc.to_numpy(), n, *(g[c].to_numpy(float) for c in ("DMzp", "eDM", "Vcmb", "fV")))


def windows(H, s):
    """Influence A (36 x N), measurement covariance, coefficients, y."""
    X, y, sigma, A, cov, obs = old.tomography(H, s.n, s.cz, s.v, s.mu, s.emu)
    return A, cov, obs.reshape(36), y, sigma
