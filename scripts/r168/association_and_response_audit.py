"""R168 Axes A & B: Association provenance, channel-separated step response,
and local observation-level metadata / external radio anchor diagnostics.

Read-only over existing local catalogue snapshots; zero data downloads.
Missing associations are absent reciprocal catalogue records, not physical
non-detections. No absolute flux gain or cosmological dipole is inferred.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
import time
import zipfile
from pathlib import Path

import healpy as hp
import numpy as np
import pandas as pd
from astropy.io import fits
from scipy.spatial import cKDTree

from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167

REPO_ROOT = Path(__file__).resolve().parents[2]
R167_AUDIT_PATH = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R167_RADIO_DRAFT_AND_SELECTION_AUDIT_20261203"
    / "SELECTION_AUDIT.json"
)
R167_BASELINE_PATH = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R167_RADIO_DRAFT_AND_SELECTION_AUDIT_20261203"
    / "BASELINE.json"
)

LOCAL_METADATA_SOURCES = {
    "nvss_catalog_fit": "/mnt/extdrive/workdir/raw/new_acquisitions/radio_hi/NVSS_nrao_20261110/CATALOG.FIT",
    "sumss_v21": "/mnt/extdrive/workdir/raw/new_acquisitions/radio_hi/SUMSS/sumss212.dat.gz",
    "spice_racs_dr2_low3": "/mnt/extdrive/workdir/raw/new_acquisitions/radio_hi/SPICE_RACS_DR2_CDS/sources.dat.gz",
    "racs_sbi_inference_zip": "/mnt/extdrive/workdir/raw/new_acquisitions/radio_hi/RACS_SBI_20261117/inference_products.zip",
    "racs_low_vot_dir": "/mnt/extdrive/htt_downloads/htt_r108/radio/racs_dr1_casda_tap",
}

FAIL_CATEGORIES = (
    "quality_flag_excluded",
    "nonfinite_or_nonpositive",
    "nonreciprocal_within_r",
    "matching_radius_5_to_10_single",
    "matching_radius_10_to_30_single",
    "multiple_within_30",
    "nearest_30_to_120_candidate",
    "absent_within_120_unknown",
)

LOW3_FREQ_MHZ = 943.5
SUMSS_FREQ_MHZ = 843.0


def sha256_file(path: str | Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cr1_fit(X: np.ndarray, Y: np.ndarray, groups: np.ndarray, ids: np.ndarray):
    """Exact OLS + CR1 cluster-robust covariance across outcomes sharing X."""
    if Y.ndim == 1:
        Y = Y[:, None]
    n, p = X.shape
    m = Y.shape[1]
    G = np.array([X[groups == g].T @ X[groups == g] for g in ids])
    R = np.array([X[groups == g].T @ Y[groups == g] for g in ids])
    gram = G.sum(0)
    rhs = R.sum(0)
    coef = np.linalg.solve(gram, rhs)
    qr = np.linalg.lstsq(X, Y, rcond=None)[0]
    qr_err = float(np.max(np.abs(coef - qr)))
    if qr_err > 1e-8:
        raise ValueError(f"normal equations disagree with SVD: {qr_err}")
    scores = R - np.einsum("gij,jk->gik", G, coef)  # (G, p, m)
    IF = np.linalg.solve(
        gram, scores.transpose(1, 0, 2).reshape(p, -1)
    ).reshape(p, len(ids), m).transpose(1, 0, 2)  # (G, p, m)
    corr = (len(ids) / (len(ids) - 1.0)) * ((n - 1.0) / (n - p))
    return coef, IF, corr, float(np.linalg.cond(gram)), qr_err


def load_full_outer_with_raw() -> dict:
    """Load exact R167 outer-band catalogues plus unfiltered raw RACS-mid/high."""
    prov = {}
    for name, (path, expected) in r165.SOURCES.items():
        actual = sha256_file(path)
        if actual != expected:
            raise ValueError(f"source SHA mismatch for {name}")
        prov[name] = {
            "path": path,
            "sha256": actual,
            "bytes": Path(path).stat().st_size,
        }

    with np.load(r165.SOURCES["low"][0], allow_pickle=False) as z:
        low = {
            k: z[k].copy()
            for k in ("id", "ra", "dec", "total_flux_source", "peak_flux", "s_code")
        }

    raw_mid = pd.read_csv(r165.SOURCES["mid"][0])
    raw_high = pd.read_csv(r165.SOURCES["high"][0])
    mid_cols = list(raw_mid.columns)
    high_cols = list(raw_high.columns)

    mid = raw_mid.loc[raw_mid.flag != 2].reset_index(drop=True)
    mid_flag2 = raw_mid.loc[raw_mid.flag == 2].reset_index(drop=True)
    high = raw_high.loc[raw_high.flag != 2].reset_index(drop=True)

    nv = pd.read_csv(
        r165.SOURCES["nvss"][0],
        sep=r"\s+",
        usecols=["ra", "dec", "integrated_flux", "peak_flux"],
    )

    _, _, lat, galb = r165.base.pixel_geometry()
    lp = hp.ang2pix(64, low["ra"], low["dec"], lonlat=True)
    mask, _ = r165.base.racs_mask(np.bincount(lp, minlength=len(lat)), lat, galb)
    if sha256_file(r165.base.CARRIER) != r165.base.CARRIER_SHA:
        raise ValueError("NVSS carrier SHA mismatch")
    with np.load(r165.base.CARRIER, allow_pickle=False) as z:
        mask &= np.isin(np.arange(len(mask)), z["pixel_indices"]) & (
            lat >= r165.base.NVSS_DEC_LO
        )
    if hashlib.sha256(mask.astype("u1").tobytes()).hexdigest() != r165.MASK_SHA:
        raise ValueError("common mask SHA mismatch")

    v = r165.unit(high.ra.to_numpy(), high.dec_corr.to_numpy())
    tree = cKDTree(v)
    dd, _ = tree.query(v, k=2, workers=1)
    isolated = r165.arcsec(dd[:, 1]) > 30.0

    ix, sep, second, mutual = {}, {}, {}, {}
    for key, ra, de in [
        ("low", low["ra"], low["dec"]),
        ("mid", mid.ra.to_numpy(), mid.dec_corr.to_numpy()),
        ("nvss", nv.ra.to_numpy(), nv.dec.to_numpy()),
    ]:
        ix[key], sep[key], second[key], mutual[key] = r165.reciprocal_match(
            v, r165.unit(ra, de), tree
        )

    # Raw flag==2 RACS-mid nearest neighbour to high anchor
    v_mf2 = r165.unit(mid_flag2.ra.to_numpy(), mid_flag2.dec_corr.to_numpy())
    df2, ixf2 = cKDTree(v_mf2).query(v, k=1, workers=1)
    sep_mid_flag2 = r165.arcsec(df2)
    flux_mid_flag2 = mid_flag2.total_flux.to_numpy()[ixf2]
    peak_mid_flag2 = mid_flag2.peak_flux.to_numpy()[ixf2]

    f = np.column_stack(
        (
            low["total_flux_source"][ix["low"]],
            mid.total_flux.to_numpy()[ix["mid"]],
            high.total_flux.to_numpy(),
            nv.integrated_flux.to_numpy()[ix["nvss"]],
        )
    )
    p = np.column_stack(
        (
            low["peak_flux"][ix["low"]],
            mid.peak_flux.to_numpy()[ix["mid"]],
            high.peak_flux.to_numpy(),
            nv.peak_flux.to_numpy()[ix["nvss"]],
        )
    )
    ratio = np.divide(f, p, out=np.full_like(f, np.nan), where=p > 0)
    pix = hp.ang2pix(64, high.ra.to_numpy(), high.dec_corr.to_numpy(), lonlat=True)
    outergood = np.all(
        np.isfinite(f[:, [0, 2]])
        & (f[:, [0, 2]] > 0)
        & np.isfinite(p[:, [0, 2]])
        & (p[:, [0, 2]] > 0),
        axis=1,
    )
    with np.errstate(invalid="ignore", divide="ignore"):
        ref = np.exp(
            np.log(f[:, 0])
            + (np.log(f[:, 2]) - np.log(f[:, 0])) * r167.XNU[1] / r167.XNU[2]
        )
    good = (
        mask[pix]
        & outergood
        & isolated
        & (second["low"] > 30.0)
        & (low["s_code"][ix["low"]] == "S")
        & np.all((ratio[:, [0, 2]] >= 0.8) & (ratio[:, [0, 2]] <= 1.3), axis=1)
        & (ref >= r167.PARENT[0])
        & (ref <= r167.PARENT[1])
    )
    return {
        "provenance": prov,
        "mid_columns": mid_cols,
        "high_columns": high_cols,
        "raw_counts": {
            "low": len(low["ra"]),
            "mid_raw": len(raw_mid),
            "mid_flag2": len(mid_flag2),
            "mid_retained": len(mid),
            "high_raw": len(raw_high),
            "high_retained": len(high),
            "nvss": len(nv),
        },
        "v": v,
        "ra_high": high.ra.to_numpy(),
        "dec_high": high.dec_corr.to_numpy(),
        "flag_high": high.flag.to_numpy(),
        "flag_mid_nearest": mid.flag.to_numpy()[ix["mid"]],
        "low_id_nearest": low["id"][ix["low"]],
        "flux": f,
        "peak": p,
        "ratio": ratio,
        "good": good,
        "ref": ref,
        "ix": ix,
        "sep": sep,
        "second": second,
        "mutual": mutual,
        "sep_mid_flag2": sep_mid_flag2,
        "flux_mid_flag2": flux_mid_flag2,
        "peak_mid_flag2": peak_mid_flag2,
        "n_mask": int(mask.sum()),
    }


def classify_target_failures(
    associated: np.ndarray,
    sep_filt: np.ndarray,
    second_filt: np.ndarray,
    mutual_filt: np.ndarray,
    flux_filt: np.ndarray,
    radius: float,
    sep_flag2: np.ndarray | None = None,
    flux_flag2: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """Mutually exclusive, exhaustive partition of (~associated)."""
    rem = ~associated.copy()
    cats: dict[str, np.ndarray] = {}

    if sep_flag2 is not None and flux_flag2 is not None:
        m_f2 = rem & (sep_flag2 <= radius) & np.isfinite(flux_flag2) & (flux_flag2 > 0)
    else:
        m_f2 = np.zeros_like(rem)
    cats["quality_flag_excluded"] = m_f2
    rem = rem & ~m_f2

    m_nf = (
        rem
        & (sep_filt <= radius)
        & mutual_filt
        & (~np.isfinite(flux_filt) | (flux_filt <= 0))
    )
    cats["nonfinite_or_nonpositive"] = m_nf
    rem = rem & ~m_nf

    m_nr = rem & (sep_filt <= radius) & (~mutual_filt)
    cats["nonreciprocal_within_r"] = m_nr
    rem = rem & ~m_nr

    if radius < 10.0:
        m_5_10 = rem & (sep_filt > radius) & (sep_filt <= 10.0) & (second_filt > 30.0)
        m_10_30 = rem & (sep_filt > 10.0) & (sep_filt <= 30.0) & (second_filt > 30.0)
    else:
        m_5_10 = np.zeros_like(rem)
        m_10_30 = rem & (sep_filt > radius) & (sep_filt <= 30.0) & (second_filt > 30.0)
    cats["matching_radius_5_to_10_single"] = m_5_10
    rem = rem & ~m_5_10
    cats["matching_radius_10_to_30_single"] = m_10_30
    rem = rem & ~m_10_30

    m_mul = rem & (sep_filt > radius) & (sep_filt <= 30.0) & (second_filt <= 30.0)
    cats["multiple_within_30"] = m_mul
    rem = rem & ~m_mul

    m_30_120 = rem & (sep_filt > 30.0) & (sep_filt <= 120.0)
    cats["nearest_30_to_120_candidate"] = m_30_120
    rem = rem & ~m_30_120

    cats["absent_within_120_unknown"] = rem.copy()

    # Exact partition assertions
    total = associated.astype(int) + sum(v.astype(int) for v in cats.values())
    if not np.all(total == 1):
        raise ValueError("target failure partition is not mutually exclusive and exhaustive")
    return cats


def run_axis_a(d: dict, r167_audit: dict, nvss_fit_coords: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None) -> dict:
    """Axis A: Exhaustive association provenance & exact OLS/CR1 sum reconciliation."""
    out = {}
    r167_by_rad = {entry["radius"]: entry for entry in r167_audit["outer_anchor"]}

    for radius in (5, 10):
        parent = d["good"] & (d["sep"]["low"] <= radius) & d["mutual"]["low"]
        pos = np.flatnonzero(parent)
        parent_sha = hashlib.sha256(pos.astype("<i8").tobytes()).hexdigest()
        ref167 = r167_by_rad[radius]
        if parent_sha != ref167["parent_index_sha256"]:
            raise ValueError(f"R167 parent index SHA mismatch at {radius} arcsec")

        v = d["v"][parent]
        dec = d["dec_high"][parent]
        ra = d["ra_high"][parent]
        f = d["flux"][parent]
        ratio = d["ratio"][parent]
        X = r167.common_design(v, f, ratio)
        groups = hp.vec2pix(4, *v.T)
        ids = np.unique(groups)

        M = (
            (d["sep"]["mid"][parent] <= radius)
            & d["mutual"]["mid"][parent]
            & np.isfinite(f[:, 1])
            & (f[:, 1] > 0)
        )
        N = (
            (d["sep"]["nvss"][parent] <= radius)
            & d["mutual"]["nvss"][parent]
            & np.isfinite(f[:, 3])
            & (f[:, 3] > 0)
        )
        both = M & N
        targetcompact = np.all(
            np.isfinite(ratio[:, [1, 3]])
            & (ratio[:, [1, 3]] >= 0.8)
            & (ratio[:, [1, 3]] <= 1.3),
            axis=1,
        )
        clean = (
            both
            & targetcompact
            & (d["second"]["mid"][parent] > 30.0)
            & (d["second"]["nvss"][parent] > 30.0)
        )
        morph_crowd = both & ~clean

        cats_M = classify_target_failures(
            M,
            d["sep"]["mid"][parent],
            d["second"]["mid"][parent],
            d["mutual"]["mid"][parent],
            f[:, 1],
            float(radius),
            d["sep_mid_flag2"][parent],
            d["flux_mid_flag2"][parent],
        )
        cats_N = classify_target_failures(
            N,
            d["sep"]["nvss"][parent],
            d["second"]["nvss"][parent],
            d["mutual"]["nvss"][parent],
            f[:, 3],
            float(radius),
        )

        # Detailed provenance summaries per category
        def cat_summary(cats, sep_arr, flux_arr, flag_arr=None, sep_f2=None, flux_f2=None):
            res = {}
            for name in FAIL_CATEGORIES:
                m = cats[name]
                cnt = int(m.sum())
                entry = {"count": cnt}
                if cnt > 0:
                    entry["mean_dec_deg"] = float(dec[m].mean())
                    entry["min_dec_deg"] = float(dec[m].min())
                    entry["max_dec_deg"] = float(dec[m].max())
                    if name == "quality_flag_excluded" and sep_f2 is not None:
                        entry["sep_arcsec_quantiles"] = np.quantile(sep_f2[m], [0, 0.5, 1]).tolist()
                        entry["flux_mJy_quantiles"] = np.quantile(flux_f2[m], [0, 0.5, 1]).tolist()
                    else:
                        entry["sep_arcsec_quantiles"] = np.quantile(sep_arr[m], [0, 0.5, 1]).tolist()
                        entry["flux_mJy_quantiles"] = np.quantile(flux_arr[m], [0, 0.5, 1]).tolist()
                        if flag_arr is not None:
                            vals, cnts = np.unique(flag_arr[m], return_counts=True)
                            entry["nearest_flag_counts"] = {
                                str(int(vv)): int(cc) for vv, cc in zip(vals, cnts)
                            }
                res[name] = entry
            return res

        mid_fail_summary = cat_summary(
            cats_M,
            d["sep"]["mid"][parent],
            f[:, 1],
            d["flag_mid_nearest"][parent],
            d["sep_mid_flag2"][parent],
            d["flux_mid_flag2"][parent],
        )
        nvss_fail_summary = cat_summary(
            cats_N,
            d["sep"]["nvss"][parent],
            f[:, 3],
        )

        # Active asymmetric channel membership (excludes the 'neither' row(s) present in both ~M and ~N)
        active_mid_only_partition = {}
        active_nvss_only_partition = {}
        for cname in FAIL_CATEGORIES:
            m_mo = M & cats_N[cname]
            m_no = cats_M[cname] & N
            active_mid_only_partition[cname] = {
                "count": int(m_mo.sum()),
                "mean_dec_deg": float(dec[m_mo].mean()) if m_mo.any() else None,
            }
            active_nvss_only_partition[cname] = {
                "count": int(m_no.sum()),
                "mean_dec_deg": float(dec[m_no].mean()) if m_no.any() else None,
            }
        if sum(v["count"] for v in active_mid_only_partition.values()) != int((M & ~N).sum()):
            raise ValueError("active mid_only partition count mismatch")
        if sum(v["count"] for v in active_nvss_only_partition.values()) != int((~M & N).sum()):
            raise ValueError("active nvss_only partition count mismatch")

        # Check missing NVSS rows in raw CATALOG.FIT if provided
        missing_nvss_fit_check = []
        if nvss_fit_coords is not None:
            v_fit, pk_fit, field_fit = nvss_fit_coords
            un_n = np.flatnonzero(~N)
            if len(un_n) > 0:
                tree_fit = cKDTree(v_fit)
                dd_f, ix_f = tree_fit.query(v[un_n], k=1, workers=1)
                sep_f = r165.arcsec(dd_f)
                for idx_local, s_f, i_f in zip(un_n, sep_f, ix_f):
                    cat_name = next(c for c in FAIL_CATEGORIES if cats_N[c][idx_local])
                    missing_nvss_fit_check.append(
                        {
                            "parent_row": int(idx_local),
                            "ra_deg": float(ra[idx_local]),
                            "dec_deg": float(dec[idx_local]),
                            "outer_ref_mJy": float(d["ref"][parent][idx_local]),
                            "mid_associated": bool(M[idx_local]),
                            "full_nvss_sep_arcsec": float(d["sep"]["nvss"][parent][idx_local]),
                            "catalog_fit_sep_arcsec": float(s_f),
                            "catalog_fit_peak_mJy": float(pk_fit[i_f] * 1000.0),
                            "catalog_fit_field": str(field_fit[i_f]).strip(),
                            "category": cat_name,
                        }
                    )

        # Exact OLS & CR1 channel decomposition at 100 and 200 mJy
        with np.errstate(invalid="ignore", divide="ignore"):
            refN = f[:, 3] * np.exp(
                ((np.log(f[:, 2]) - np.log(f[:, 0])) / r167.XNU[2])
                * (r167.XNU[1] - r167.XNU[3])
            )

        marks_decomp = {}
        counterfactual_flag2 = {}
        for t in r167.THRESHOLDS:
            aboveM = f[:, 1] >= t
            aboveN = refN >= t
            total_diff = (M & aboveM).astype(float) - (N & aboveN).astype(float)

            channel_names = ["clean_both_flux_diff", "morph_or_crowd_both_flux_diff"]
            channel_cols = [
                clean.astype(float) * (aboveM.astype(float) - aboveN.astype(float)),
                morph_crowd.astype(float) * (aboveM.astype(float) - aboveN.astype(float)),
            ]
            for c in FAIL_CATEGORIES:
                channel_names.append(f"mid_only__{c}")
                channel_cols.append((M & cats_N[c] & aboveM).astype(float))
            for c in FAIL_CATEGORIES:
                channel_names.append(f"minus_nvss_only__{c}")
                channel_cols.append(-(cats_M[c] & N & aboveN).astype(float))

            Y_ch = np.column_stack(channel_cols)
            if not np.allclose(Y_ch.sum(1), total_diff, atol=1e-15, rtol=0):
                raise ValueError("pointwise channel mark sum failed")

            Y_all = np.column_stack((total_diff, Y_ch))
            coef, IF, corr, cond, qr_err = cr1_fit(X, Y_all, groups, ids)
            z_all = coef[3, :]
            iz = IF[:, 3, :]  # (G, 1 + K)
            cov_all = corr * (iz.T @ iz)
            sd_all = np.sqrt(np.diag(cov_all))

            # Exact OLS and CR1 reconciliation checks
            z_total = float(z_all[0])
            z_ch = z_all[1:]
            ols_sum_err = float(abs(z_total - z_ch.sum()))
            cov_ch = cov_all[1:, 1:]
            cr1_var_err = float(abs(cov_all[0, 0] - cov_ch.sum()))
            if ols_sum_err > 1e-13 or cr1_var_err > 1e-13:
                raise ValueError(
                    f"OLS/CR1 reconciliation failed: {ols_sum_err}, {cr1_var_err}"
                )

            # Reconcile against R167 SELECTION_AUDIT.json
            ref_mark_z = ref167["marks"][str(int(t))]["fit"]["xyz"]
            r167_diff_z = float(ref_mark_z[2][2])
            r167_both_z = float(ref_mark_z[3][2])
            r167_midonly_z = float(ref_mark_z[4][2])
            r167_nvssonly_z = float(ref_mark_z[5][2])
            both_sum = float(z_ch[0] + z_ch[1])
            midonly_sum = float(z_ch[2 : 2 + len(FAIL_CATEGORIES)].sum())
            nvssonly_sum = float(z_ch[2 + len(FAIL_CATEGORIES) :].sum())
            r167_match_err = float(
                max(
                    abs(z_total - r167_diff_z),
                    abs(both_sum - r167_both_z),
                    abs(midonly_sum - r167_midonly_z),
                    abs(nvssonly_sum - r167_nvssonly_z),
                )
            )
            if r167_match_err > 1e-12:
                raise ValueError(f"R167 mark reconciliation mismatch: {r167_match_err}")

            rows = []
            for k, cname in enumerate(channel_names):
                rows.append(
                    {
                        "channel": cname,
                        "event_sum": int(np.round(Y_ch[:, k].sum())),
                        "nonzero_rows": int(np.sum(Y_ch[:, k] != 0)),
                        "xyz": coef[1:4, k + 1].tolist(),
                        "z_coef": float(z_ch[k]),
                        "z_sd_cr1": float(sd_all[k + 1]),
                    }
                )
            marks_decomp[str(int(t))] = {
                "total_diff_xyz": coef[1:4, 0].tolist(),
                "total_diff_z": z_total,
                "total_diff_z_sd_cr1": float(sd_all[0]),
                "ols_sum_abs_error": ols_sum_err,
                "cr1_var_sum_abs_error": cr1_var_err,
                "r167_reconciliation_max_abs_error": r167_match_err,
                "sum_both_z": both_sum,
                "sum_mid_only_z": midonly_sum,
                "sum_minus_nvss_only_z": nvssonly_sum,
                "flag2_share_of_minus_nvss_only": (
                    float(
                        z_ch[2 + len(FAIL_CATEGORIES)] / nvssonly_sum
                    )
                    if abs(nvssonly_sum) > 0
                    else None
                ),
                "channels": rows,
            }

            # Counterfactual sensitivity: retain raw flag==2 RACS-mid records within <= radius
            m_f2 = cats_M["quality_flag_excluded"]
            M_cf = M | m_f2
            fluxM_cf = np.where(m_f2, d["flux_mid_flag2"][parent], f[:, 1])
            Y_cf = r167.paired_marks(M_cf, N, fluxM_cf >= t, aboveN)
            cf_coef, cf_IF, cf_corr, _, _ = cr1_fit(X, Y_cf, groups, ids)
            cf_iz = cf_IF[:, 3, :]
            cf_sd = np.sqrt(np.diag(cf_corr * (cf_iz.T @ cf_iz)))
            counterfactual_flag2[str(int(t))] = {
                "scope": "Sensitivity retaining raw flag==2 RACS-mid records within matching radius; not primary sample.",
                "flag2_retained_count": int(m_f2.sum()),
                "flag2_above_threshold_count": int((m_f2 & (fluxM_cf >= t)).sum()),
                "difference_z": float(cf_coef[3, 2]),
                "difference_z_sd_cr1": float(cf_sd[2]),
                "both_flux_diff_z": float(cf_coef[3, 3]),
                "both_flux_diff_z_sd_cr1": float(cf_sd[3]),
                "mid_only_z": float(cf_coef[3, 4]),
                "minus_nvss_only_z": float(cf_coef[3, 5]),
                "minus_nvss_only_z_sd_cr1": float(cf_sd[5]),
            }

        out[f"{radius}arcsec"] = {
            "radius_arcsec": radius,
            "parent_n": int(parent.sum()),
            "parent_index_sha256": parent_sha,
            "both_associated": int(both.sum()),
            "clean_four_associated": int(clean.sum()),
            "morph_or_crowd_both": int(morph_crowd.sum()),
            "mid_only": int((M & ~N).sum()),
            "nvss_only": int((~M & N).sum()),
            "neither": int((~M & ~N).sum()),
            "mid_unassociated_total": int((~M).sum()),
            "nvss_unassociated_total": int((~N).sum()),
            "mid_failure_partition": mid_fail_summary,
            "nvss_failure_partition": nvss_fail_summary,
            "active_mid_only_partition": active_mid_only_partition,
            "active_nvss_only_partition": active_nvss_only_partition,
            "missing_nvss_catalog_fit_audit": missing_nvss_fit_check,
            "threshold_mark_decomposition": marks_decomp,
            "counterfactual_retain_flag2_sensitivity": counterfactual_flag2,
            "boundary_statement": "Unassociated rows reflect catalogue flag exclusion, matching radius, or multicomponent/unknown snapshot absence, not physical non-detections.",
        }
    return out


def _fit_four_models(X14: np.ndarray, Y: np.ndarray, v: np.ndarray, outcome_names: list[str]) -> dict:
    """Fit M0..M3 on fixed sample and verify exact FWL shift identity."""
    groups = hp.vec2pix(4, *v.T)
    ids = np.unique(groups)
    step = (v[:, 2] < np.sin(np.deg2rad(r167.STEP_DEC))).astype(float)

    X0 = X14[:, [0, 9, 10, 11, 12, 13]]
    X1 = X14
    X2 = np.column_stack((X0, step))
    X3 = np.column_stack((X14, step))

    models_spec = [
        ("outer_only", X0, None, None),
        ("outer_angular", X1, 3, None),
        ("outer_step", X2, None, X2.shape[1] - 1),
        ("outer_angular_step", X3, 3, X3.shape[1] - 1),
    ]
    models_out = {}
    coefs = {}
    for name, D, iz_col, is_col in models_spec:
        c, IF, corr, cond, qr_err = cr1_fit(D, Y, groups, ids)
        coefs[name] = c
        # Fast exact NSIDE=4 LOO MSE via block-Gram subtraction
        G = np.array([D[groups == g].T @ D[groups == g] for g in ids])
        R = np.array([D[groups == g].T @ Y[groups == g] for g in ids])
        Q = np.array([np.sum(Y[groups == g] ** 2, axis=0) for g in ids])
        ng = np.array([int(np.sum(groups == g)) for g in ids], dtype=float)
        G_tot, R_tot = G.sum(0), R.sum(0)
        sse_blk = np.empty((len(ids), Y.shape[1]))
        for idx_g in range(len(ids)):
            b_tr = np.linalg.solve(G_tot - G[idx_g], R_tot - R[idx_g])
            # Exact row-level SSE = Q - 2 b^T R + b^T G b (verify >= 0)
            term = Q[idx_g] - 2.0 * np.sum(b_tr * R[idx_g], axis=0) + np.sum(
                b_tr * (G[idx_g] @ b_tr), axis=0
            )
            sse_blk[idx_g] = term
        src_mse = (sse_blk.sum(0) / len(Y)).tolist()
        blk_mse = np.mean(sse_blk / ng[:, None], axis=0).tolist()

        entry = {
            "p": int(D.shape[1]),
            "gram_condition": cond,
            "qr_max_abs": qr_err,
            "source_mse": src_mse,
            "equal_block_mse": blk_mse,
        }
        if iz_col is not None:
            iz_if = IF[:, iz_col, :]
            entry["z_coef"] = c[iz_col].tolist()
            entry["z_sd_cr1"] = np.sqrt(np.diag(corr * (iz_if.T @ iz_if))).tolist()
            entry["xyz"] = c[1:4].T.tolist()
        if is_col is not None:
            is_if = IF[:, is_col, :]
            entry["step_coef"] = c[is_col].tolist()
            entry["step_sd_cr1"] = np.sqrt(np.diag(corr * (is_if.T @ is_if))).tolist()
        if iz_col is not None and is_col is not None:
            pair = IF[:, [iz_col, is_col], :]
            cov_pair = corr * np.einsum("gia,gja->aij", pair, pair)
            entry["z_step_joint_cr1_cov"] = cov_pair.tolist()
        models_out[name] = entry

    # Exact FWL shift identity check between M1 and M3
    X_other = np.delete(X1, 3, axis=1)
    nz_tilde = X1[:, 3] - X_other @ np.linalg.lstsq(X_other, X1[:, 3], rcond=None)[0]
    h_tilde = step - X_other @ np.linalg.lstsq(X_other, step, rcond=None)[0]
    slope_h_on_z = float((nz_tilde @ h_tilde) / (nz_tilde @ nz_tilde))
    partial_corr = float(
        (nz_tilde @ h_tilde)
        / (np.linalg.norm(nz_tilde) * np.linalg.norm(h_tilde))
    )
    vif = float(1.0 / (1.0 - partial_corr ** 2))
    fwl_lhs = coefs["outer_angular"][3] - coefs["outer_angular_step"][3]
    fwl_rhs = slope_h_on_z * coefs["outer_angular_step"][-1]
    fwl_err = float(np.max(np.abs(fwl_lhs - fwl_rhs)))
    if fwl_err > 1e-12:
        raise ValueError(f"FWL shift identity failed: {fwl_err}")

    return {
        "n": int(len(Y)),
        "blocks": int(len(ids)),
        "outcome_names": outcome_names,
        "step_dec_deg": float(r167.STEP_DEC),
        "partial_design_corr_z_step": partial_corr,
        "fwl_projection_h_on_z": slope_h_on_z,
        "homoscedastic_vif_z": vif,
        "fwl_shift_identity_max_abs_err": fwl_err,
        "models": models_out,
    }


def _declination_profiles(X14: np.ndarray, Y: np.ndarray, dec: np.ndarray, v: np.ndarray) -> dict:
    """Outer-control-residualised declination profiles of r_M, r_N, y1_int, y1_peak."""
    X0 = X14[:, [0, 9, 10, 11, 12, 13]]
    beta0 = np.linalg.lstsq(X0, Y, rcond=None)[0]
    resid = Y - X0 @ beta0
    groups = hp.vec2pix(4, *v.T)

    def bin_stats(edges):
        rows = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (dec >= lo) & (dec < hi if hi < edges[-1] else dec <= hi)
            cnt = int(m.sum())
            if cnt == 0:
                continue
            r_sub = resid[m]
            g_sub = groups[m]
            u_g = np.unique(g_sub)
            mean_val = r_sub.mean(0)
            med_val = np.median(r_sub, axis=0)
            # Block-clustered SE of bin mean via ratio linearization
            if len(u_g) >= 2:
                psi = np.array(
                    [
                        np.sum(r_sub[g_sub == g] - mean_val[None, :], axis=0)
                        for g in u_g
                    ]
                )
                se = np.sqrt(
                    (len(u_g) / (len(u_g) - 1.0)) * np.sum(psi ** 2, axis=0)
                ) / cnt
            else:
                se = np.full(Y.shape[1], np.nan)
            rows.append(
                {
                    "dec_lo": float(lo),
                    "dec_hi": float(hi),
                    "n": cnt,
                    "blocks": int(len(u_g)),
                    "mean_dec_deg": float(dec[m].mean()),
                    "means": mean_val.tolist(),
                    "medians": med_val.tolist(),
                    "block_se": [None if not np.isfinite(x) else float(x) for x in se],
                }
            )
        return rows

    return {
        "outcomes": ["mid_interp", "nvss_interp", "linear_total", "linear_peak", "linear_total_minus_peak"],
        "bins_10deg": bin_stats([-40, -30, -20, -10, 0, 10, 20, 30]),
        "bins_5deg_boundary": bin_stats([-25, -20, -15, -10, -5, 0, 5]),
    }


def _audit_nvss_catalog_fit(v_clean: np.ndarray, dec_clean: np.ndarray, X14: np.ndarray, Y_sub: np.ndarray) -> tuple[dict, tuple]:
    """NVSS CATALOG.FIT observation-level covariates & mosaic-overlap duplicate test."""
    path = LOCAL_METADATA_SOURCES["nvss_catalog_fit"]
    with fits.open(path, memmap=True) as hdul:
        tab = hdul[1].data
        ra_f = np.asarray(tab["RA(2000)"], dtype=np.float64)
        dec_f = np.asarray(tab["DEC(2000)"], dtype=np.float64)
        pk_f = np.asarray(tab["PEAK INT"], dtype=np.float64)
        maj_f = np.asarray(tab["MAJOR AX"], dtype=np.float64)
        min_f = np.asarray(tab["MINOR AX"], dtype=np.float64)
        rms_f = np.asarray(tab["I RMS"], dtype=np.float64)
        res_pk_f = np.asarray(tab["RES PEAK"], dtype=np.float64)
        cx_f = np.asarray(tab["CENTER X"], dtype=np.float64)
        cy_f = np.asarray(tab["CENTER Y"], dtype=np.float64)
        jd_f = np.asarray(tab["JD PROCESSED"], dtype=np.float64)
        fld_f = np.asarray(tab["FIELD"], dtype="U8")

    v_fit = r165.unit(ra_f, dec_f)
    tree_fit = cKDTree(v_fit)
    dd, ix = tree_fit.query(v_clean, k=1, workers=1)
    sep_arcsec = r165.arcsec(dd)

    rms_c = rms_f[ix]
    jd_c = jd_f[ix]
    maj_c = maj_f[ix] * 3600.0
    min_c = min_f[ix] * 3600.0
    res_pk_c = res_pk_f[ix]
    edge_c = np.hypot(cx_f[ix] - 512.0, cy_f[ix] - 512.0)

    south = dec_clean < r167.STEP_DEC
    north = ~south

    # Pure observing/mosaic metadata (excludes target-band fitted source profile MAJOR AX / RES PEAK to avoid collider bias)
    cov_raw = np.column_stack(
        (
            np.log(np.clip(rms_c, 1e-6, None)),
            jd_c,
            edge_c,
        )
    )
    cov_std = (cov_raw - cov_raw.mean(0)) / cov_raw.std(0)
    groups = hp.vec2pix(4, *v_clean.T)
    ids = np.unique(groups)
    step = south.astype(float)

    X1_cov = np.column_stack((X14, cov_std))
    X3_cov = np.column_stack((X14, step, cov_std))
    c1, IF1, corr1, _, _ = cr1_fit(X1_cov, Y_sub, groups, ids)
    c3, IF3, corr3, _, _ = cr1_fit(X3_cov, Y_sub, groups, ids)
    sd1_z = np.sqrt(np.diag(corr1 * (IF1[:, 3, :].T @ IF1[:, 3, :])))
    sd3_z = np.sqrt(np.diag(corr3 * (IF3[:, 3, :].T @ IF3[:, 3, :])))
    sd3_s = np.sqrt(np.diag(corr3 * (IF3[:, 14, :].T @ IF3[:, 14, :])))

    # Non-primary diagnostic showing why target-band fitted MAJOR AX is excluded (collider bias)
    lmaj = np.log(np.clip(maj_c, 1.0, None))
    lmaj_std = (lmaj - lmaj.mean()) / lmaj.std()
    c3_maj, _, _, _, _ = cr1_fit(np.column_stack((X14, step, lmaj_std)), Y_sub, groups, ids)
    c3_base, _, _, _, _ = cr1_fit(np.column_stack((X14, step)), Y_sub, groups, ids)
    collider_diag = {
        "excluded_from_primary_due_to_target_profile_collider_bias": True,
        "M3_plus_log_major_ax_only_step_coef": c3_maj[14].tolist(),
        "M3_step_shift_from_adding_log_major_ax": (c3_maj[14] - c3_base[14]).tolist(),
    }

    # Internal NVSS mosaic-overlap duplicate consistency test (bright sources >= 50 mJy/beam)
    bright = (pk_f >= 0.05) & (dec_f >= -38.0) & (dec_f <= 30.0) & np.isfinite(pk_f)
    vb = v_fit[bright]
    pkb = pk_f[bright]
    majb = maj_f[bright]
    minb = min_f[bright]
    decb = dec_f[bright]
    fldb = fld_f[bright]
    # Parse NVSS FIELD declination tag (e.g. C0000M12 -> -12, C0000P08 -> +8)
    fld_dec = np.array(
        [
            (-1.0 if s[5] == "M" else 1.0) * float(s[6:8])
            if len(s) >= 8 and s[5] in ("M", "P") and s[6:8].isdigit()
            else np.nan
            for s in fldb
        ],
        dtype=np.float64,
    )
    tb = cKDTree(vb)
    chord_10 = 2.0 * np.sin(np.deg2rad(10.0 / 3600.0) / 2.0)
    pairs = tb.query_pairs(r=chord_10, output_type="ndarray")
    dup_info = {"bright_rows_checked": int(bright.sum()), "pairs_within_10arcsec": int(len(pairs))}
    if len(pairs) > 0:
        i0, i1 = pairs[:, 0], pairs[:, 1]
        diff_field = (fldb[i0] != fldb[i1]) & np.isfinite(fld_dec[i0]) & np.isfinite(fld_dec[i1])
        i0, i1 = i0[diff_field], i1[diff_field]
        dlog = np.abs(np.log(pkb[i0] / pkb[i1]))
        s_pair = (fld_dec[i0] < -10.0) & (fld_dec[i1] < -10.0)
        n_pair = (fld_dec[i0] >= -10.0) & (fld_dec[i1] >= -10.0)
        cross_pair = (fld_dec[i0] < -10.0) ^ (fld_dec[i1] < -10.0)
        dup_info["distinct_field_overlap_pairs"] = int(len(i0))
        dup_info["south_pairs"] = {
            "count": int(s_pair.sum()),
            "median_abs_dlog_peak": float(np.median(dlog[s_pair])) if s_pair.any() else None,
            "rms_dlog_peak": float(np.sqrt(np.mean(dlog[s_pair] ** 2))) if s_pair.any() else None,
        }
        dup_info["north_pairs"] = {
            "count": int(n_pair.sum()),
            "median_abs_dlog_peak": float(np.median(dlog[n_pair])) if n_pair.any() else None,
            "rms_dlog_peak": float(np.sqrt(np.mean(dlog[n_pair] ** 2))) if n_pair.any() else None,
        }
        if cross_pair.any():
            # Direct same-source comparison between DnC-array M12 field and D-array M08 field!
            s_idx = np.where(fld_dec[i0[cross_pair]] < -10.0, i0[cross_pair], i1[cross_pair])
            n_idx = np.where(fld_dec[i0[cross_pair]] < -10.0, i1[cross_pair], i0[cross_pair])
            signed_pk = np.log(pkb[s_idx] / pkb[n_idx])
            int_s = pkb[s_idx] * majb[s_idx] * minb[s_idx]
            int_n = pkb[n_idx] * majb[n_idx] * minb[n_idx]
            signed_int = np.log(int_s / int_n)
            se_pk = float(signed_pk.std(ddof=1) / np.sqrt(len(signed_pk))) if len(signed_pk) > 1 else None
            se_int = float(signed_int.std(ddof=1) / np.sqrt(len(signed_int))) if len(signed_int) > 1 else None
            dup_info["cross_minus10_dnc_vs_d_field_pairs"] = {
                "count": int(cross_pair.sum()),
                "field_dec_south_unique": sorted(set(float(x) for x in fld_dec[s_idx])),
                "field_dec_north_unique": sorted(set(float(x) for x in fld_dec[n_idx])),
                "mean_log_dnc_over_d_peak": float(signed_pk.mean()),
                "median_log_dnc_over_d_peak": float(np.median(signed_pk)),
                "se_log_dnc_over_d_peak": se_pk,
                "mean_log_dnc_over_d_gauss_int": float(signed_int.mean()),
                "median_log_dnc_over_d_gauss_int": float(np.median(signed_int)),
                "se_log_dnc_over_d_gauss_int": se_int,
            }
        else:
            dup_info["cross_minus10_dnc_vs_d_field_pairs"] = {"count": 0}

    result = {
        "source_path": path,
        "source_sha256": sha256_file(path),
        "source_bytes": Path(path).stat().st_size,
        "total_rows": int(len(ra_f)),
        "clean10_matched_within_10arcsec": int((sep_arcsec <= 10.0).sum()),
        "clean10_max_sep_arcsec": float(sep_arcsec.max()),
        "north_vs_south_summary": {
            "i_rms_mJy_median_south": float(np.median(rms_c[south]) * 1000.0),
            "i_rms_mJy_median_north": float(np.median(rms_c[north]) * 1000.0),
            "jd_processed_median_south": float(np.median(jd_c[south])),
            "jd_processed_median_north": float(np.median(jd_c[north])),
            "maj_ax_arcsec_median_south": float(np.median(maj_c[south])),
            "maj_ax_arcsec_median_north": float(np.median(maj_c[north])),
            "mosaic_edge_pix_median_south": float(np.median(edge_c[south])),
            "mosaic_edge_pix_median_north": float(np.median(edge_c[north])),
        },
        "covariates_added": ["log_i_rms", "jd_processed", "mosaic_centre_dist_pix"],
        "excluded_target_profile_columns_note": "MAJOR AX and RES PEAK excluded from regression controls to avoid target-band source-profile collider bias.",
        "non_primary_major_ax_collider_diagnostic": collider_diag,
        "outcomes": ["mid_interp", "nvss_interp", "linear_total", "linear_peak"],
        "M1_plus_nvss_meta": {
            "z_coef": c1[3].tolist(),
            "z_sd_cr1": sd1_z.tolist(),
        },
        "M3_plus_nvss_meta": {
            "z_coef": c3[3].tolist(),
            "z_sd_cr1": sd3_z.tolist(),
            "step_coef": c3[14].tolist(),
            "step_sd_cr1": sd3_s.tolist(),
        },
        "mosaic_overlap_duplicates": dup_info,
    }
    return result, (v_fit, pk_f, fld_f)


def _audit_racs_low_votables(low_ids_clean: np.ndarray, dec_clean: np.ndarray, X14: np.ndarray, Y_sub: np.ndarray, v_clean: np.ndarray) -> dict:
    """Stream exact matched RACS-low CASDA VOTable observation metadata by primary key id."""
    vot_dir = Path(LOCAL_METADATA_SOURCES["racs_low_vot_dir"])
    slices = sorted(
        p for p in vot_dir.glob("racs_dr1_galcut_dec_*.vot")
        if any(tag in p.name for tag in ("-040.0_-030.0", "-030.0_-020.0", "-020.0_-010.0", "-010.0_+000.0", "+000.0_+010.0", "+010.0_+020.0", "+020.0_+031.0"))
    )
    target_set = set(int(x) for x in low_ids_clean)
    found: dict[int, tuple[int, float, float, float]] = {}
    td_re = re.compile(r"<TD>([^<]*)</TD>")
    for sl in slices:
        with sl.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "<TR><TD>" not in line:
                    continue
                i0 = line.find("<TR><TD>") + 8
                i1 = line.find("</TD>", i0)
                if i1 < 0:
                    continue
                row_id = int(line[i0:i1])
                if row_id not in target_set:
                    continue
                cols = td_re.findall(line)
                # Fields: 0=id, 4=sbid, 12=maj_axis, 17=separation_tile_centre, 18=noise
                found[row_id] = (
                    int(cols[4]),
                    float(cols[12]),
                    float(cols[17]),
                    float(cols[18]),
                )

    matched_mask = np.array([int(x) in found for x in low_ids_clean], dtype=bool)
    sbid = np.array([found[int(x)][0] if int(x) in found else -1 for x in low_ids_clean])
    maj = np.array([found[int(x)][1] if int(x) in found else np.nan for x in low_ids_clean])
    tsep = np.array([found[int(x)][2] if int(x) in found else np.nan for x in low_ids_clean])
    noise = np.array([found[int(x)][3] if int(x) in found else np.nan for x in low_ids_clean])

    ok = matched_mask & np.isfinite(maj) & np.isfinite(tsep) & np.isfinite(noise) & (noise > 0) & (maj > 0)
    south = dec_clean[ok] < r167.STEP_DEC
    north = ~south

    cov_raw = np.column_stack((tsep[ok], np.log(noise[ok]), np.log(maj[ok])))
    cov_std = (cov_raw - cov_raw.mean(0)) / cov_raw.std(0)
    groups = hp.vec2pix(4, *v_clean[ok].T)
    ids = np.unique(groups)
    step = south.astype(float)

    X1_cov = np.column_stack((X14[ok], cov_std))
    X3_cov = np.column_stack((X14[ok], step, cov_std))
    c1, IF1, corr1, _, _ = cr1_fit(X1_cov, Y_sub[ok], groups, ids)
    c3, IF3, corr3, _, _ = cr1_fit(X3_cov, Y_sub[ok], groups, ids)
    sd1_z = np.sqrt(np.diag(corr1 * (IF1[:, 3, :].T @ IF1[:, 3, :])))
    sd3_z = np.sqrt(np.diag(corr3 * (IF3[:, 3, :].T @ IF3[:, 3, :])))
    sd3_s = np.sqrt(np.diag(corr3 * (IF3[:, 14, :].T @ IF3[:, 14, :])))

    return {
        "slices_scanned": [p.name for p in slices],
        "matched_clean10_rows": int(ok.sum()),
        "total_clean10_rows": int(len(low_ids_clean)),
        "unique_sbids": int(len(np.unique(sbid[ok]))),
        "north_vs_south_summary": {
            "tile_sep_deg_median_south": float(np.median(tsep[ok][south])),
            "tile_sep_deg_median_north": float(np.median(tsep[ok][north])),
            "noise_mJy_median_south": float(np.median(noise[ok][south])),
            "noise_mJy_median_north": float(np.median(noise[ok][north])),
            "maj_axis_arcsec_median_south": float(np.median(maj[ok][south])),
            "maj_axis_arcsec_median_north": float(np.median(maj[ok][north])),
        },
        "covariates_added": ["racs_low_tile_sep_deg", "log_racs_low_noise", "log_racs_low_maj_axis"],
        "outcomes": ["mid_interp", "nvss_interp", "linear_total", "linear_peak"],
        "M1_plus_racs_low_meta": {
            "z_coef": c1[3].tolist(),
            "z_sd_cr1": sd1_z.tolist(),
        },
        "M3_plus_racs_low_meta": {
            "z_coef": c3[3].tolist(),
            "z_sd_cr1": sd3_z.tolist(),
            "step_coef": c3[14].tolist(),
            "step_sd_cr1": sd3_s.tolist(),
        },
    }


def _audit_sumss(v_clean: np.ndarray, dec_clean: np.ndarray, f_clean: np.ndarray) -> dict:
    """SUMSS V2.1 (843 MHz, MOST telescope, dec <= -30 deg) southern hardware anchor."""
    path = LOCAL_METADATA_SOURCES["sumss_v21"]
    ras, decs, sps, sts = [], [], [], []
    with gzip.open(path, "rt", encoding="ascii", errors="replace") as fh:
        for line in fh:
            if len(line) < 62:
                continue
            rah = float(line[0:2])
            ram = float(line[3:5])
            ras_s = float(line[6:11])
            sign = -1.0 if line[13] == "-" else 1.0
            ded = float(line[14:16])
            dem = float(line[17:19])
            des = float(line[20:25])
            sp = float(line[38:45])
            st = float(line[54:62])
            ra_deg = 15.0 * (rah + ram / 60.0 + ras_s / 3600.0)
            dec_deg = sign * (ded + dem / 60.0 + des / 3600.0)
            if dec_deg >= -42.0 and st > 0 and sp > 0:
                ras.append(ra_deg)
                decs.append(dec_deg)
                sps.append(sp)
                sts.append(st)
    ra_s = np.asarray(ras, dtype=np.float64)
    dec_s = np.asarray(decs, dtype=np.float64)
    st_s = np.asarray(sts, dtype=np.float64)
    sp_s = np.asarray(sps, dtype=np.float64)

    south_cap = dec_clean <= -30.0
    v_sub = v_clean[south_cap]
    f_sub = f_clean[south_cap]
    dec_sub = dec_clean[south_cap]

    ix, sep, second, mutual = r165.reciprocal_match(v_sub, r165.unit(ra_s, dec_s))
    m = (sep <= 10.0) & mutual & (second > 30.0)
    st_m = st_s[ix[m]]
    sp_m = sp_s[ix[m]]
    ratio_m = st_m / sp_m
    compact_s = (ratio_m >= 0.8) & (ratio_m <= 1.3)

    # Outer spectral slope from RACS-low (887.5) & RACS-high (1655.5)
    alpha_outer = (np.log(f_sub[m, 2]) - np.log(f_sub[m, 0])) / r167.XNU[2]
    # Extrapolate each band to its frequency relative to SUMSS 843 MHz using outer slope
    d_low_sumss = np.log(f_sub[m, 0] / st_m) - alpha_outer * np.log(r165.FREQUENCIES_MHZ[0] / SUMSS_FREQ_MHZ)
    d_mid_sumss = np.log(f_sub[m, 1] / st_m) - alpha_outer * np.log(r165.FREQUENCIES_MHZ[1] / SUMSS_FREQ_MHZ)
    d_nvss_sumss = np.log(f_sub[m, 3] / st_m) - alpha_outer * np.log(r165.FREQUENCIES_MHZ[3] / SUMSS_FREQ_MHZ)
    d_high_sumss = np.log(f_sub[m, 2] / st_m) - alpha_outer * np.log(r165.FREQUENCIES_MHZ[2] / SUMSS_FREQ_MHZ)
    # Direct interpolated RACS-mid and NVSS residuals using SUMSS (843 MHz) & RACS-high (1655.5 MHz) as outer anchors!
    ln_sh = np.log(r165.FREQUENCIES_MHZ[2] / SUMSS_FREQ_MHZ)
    w_m = np.log(r165.FREQUENCIES_MHZ[1] / SUMSS_FREQ_MHZ) / ln_sh
    w_n = np.log(r165.FREQUENCIES_MHZ[3] / SUMSS_FREQ_MHZ) / ln_sh
    rM_sumss = np.log(f_sub[m, 1]) - (1.0 - w_m) * np.log(st_m) - w_m * np.log(f_sub[m, 2])
    rN_sumss = np.log(f_sub[m, 3]) - (1.0 - w_n) * np.log(st_m) - w_n * np.log(f_sub[m, 2])
    y1_sumss = rM_sumss - rN_sumss

    def summ(arr):
        return {
            "mean": float(np.mean(arr)),
            "median": float(np.median(arr)),
            "sd": float(np.std(arr, ddof=1)),
            "se": float(np.std(arr, ddof=1) / np.sqrt(len(arr))),
        }

    return {
        "source_path": path,
        "source_sha256": sha256_file(path),
        "source_bytes": Path(path).stat().st_size,
        "frequency_mhz": SUMSS_FREQ_MHZ,
        "clean10_dec_le_minus30_n": int(south_cap.sum()),
        "reciprocal_isolated_matches_10arcsec": int(m.sum()),
        "compact_subset_n": int(compact_s.sum()),
        "dec_range_deg": [float(dec_sub[m].min()), float(dec_sub[m].max())],
        "log_ratio_vs_sumss_outer_slope_adjusted": {
            "racs_low_minus_sumss": summ(d_low_sumss),
            "racs_mid_minus_sumss": summ(d_mid_sumss),
            "nvss_minus_sumss": summ(d_nvss_sumss),
            "racs_high_minus_sumss": summ(d_high_sumss),
        },
        "sumss_high_anchor_interpolated_residuals": {
            "rM_given_sumss_high": summ(rM_sumss),
            "rN_given_sumss_high": summ(rN_sumss),
            "y1_mid_minus_nvss_given_sumss_high": summ(y1_sumss),
            "compact_y1_mean": float(np.mean(y1_sumss[compact_s])),
            "compact_rM_mean": float(np.mean(rM_sumss[compact_s])),
            "compact_rN_mean": float(np.mean(rN_sumss[compact_s])),
        },
        "scope": "Southern-cap hardware-independent MOST 843 MHz flux anchor (-37 <= dec <= -30 deg); cannot probe the -10 deg NVSS boundary directly.",
    }


def _audit_spice_racs_low3(
    v_clean: np.ndarray,
    dec_clean: np.ndarray,
    f_clean: np.ndarray,
    p_clean: np.ndarray,
    X14_orig: np.ndarray,
) -> dict:
    """Replace RACS-low DR1 (887.5 MHz) with SPICE-RACS DR2 / RACS-low3 (943.5 MHz)
    and test RACS-low3 observation metadata (Tilesep, Noise, SStart MJD, Maj)."""
    path = LOCAL_METADATA_SOURCES["spice_racs_dr2_low3"]
    ras, decs, ftots, fpks, majs, noises, tseps, mjds, sbids, flags, scodes = (
        [], [], [], [], [], [], [], [], [], [], []
    )
    total_lines = 0
    with gzip.open(path, "rt", encoding="ascii", errors="replace") as fh:
        for line in fh:
            total_lines += 1
            if len(line) < 536:
                continue
            # Fast pre-filter on flux (>= 15 mJy) & dec ([-42, 33]) before full float parsing
            ftot_s = line[152:166]
            if "e-0" in ftot_s or "e+00" in ftot_s:
                continue
            ftot = float(ftot_s)
            if ftot < 15.0:
                continue
            dec_val = float(line[88:103])
            if dec_val < -42.0 or dec_val > 33.0:
                continue
            fpk = float(line[197:211])
            if fpk <= 0:
                continue
            ras.append(float(line[56:71]))
            decs.append(dec_val)
            ftots.append(ftot)
            fpks.append(fpk)
            majs.append(float(line[242:253]))
            noises.append(float(line[390:404]))
            tseps.append(float(line[427:436]))
            mjds.append(float(line[497:513]))
            sbids.append(int(line[531:536]))
            flags.append(int(line[495:496]))
            scodes.append(line[490:491])

    ra_l3 = np.asarray(ras, dtype=np.float64)
    dec_l3 = np.asarray(decs, dtype=np.float64)
    ftot_l3 = np.asarray(ftots, dtype=np.float64)
    fpk_l3 = np.asarray(fpks, dtype=np.float64)
    maj_l3 = np.asarray(majs, dtype=np.float64)
    noise_l3 = np.asarray(noises, dtype=np.float64)
    tsep_l3 = np.asarray(tseps, dtype=np.float64)
    mjd_l3 = np.asarray(mjds, dtype=np.float64)
    sbid_l3 = np.asarray(sbids, dtype=np.int64)
    flag_l3 = np.asarray(flags, dtype=np.int64)
    scode_l3 = np.asarray(scodes)

    ix, sep, second, mutual = r165.reciprocal_match(v_clean, r165.unit(ra_l3, dec_l3))
    # Do not filter on SCode == 'S': higher-SNR 15"-native RACS-low3 PyBDSF labels most bright sources 'M'.
    m = (
        (sep <= 10.0)
        & mutual
        & (second > 30.0)
        & (flag_l3[ix] != 2)
        & np.isfinite(ftot_l3[ix])
        & (ftot_l3[ix] > 0)
        & np.isfinite(fpk_l3[ix])
        & (fpk_l3[ix] > 0)
        & np.isfinite(noise_l3[ix])
        & (noise_l3[ix] > 0)
    )
    rat_l3 = ftot_l3[ix] / fpk_l3[ix]
    m_compact = m & (rat_l3 >= 0.8) & (rat_l3 <= 1.3)
    sc_vals, sc_cnts = np.unique(scode_l3[ix[m]], return_counts=True)
    scode_counts = {str(k): int(v) for k, v in zip(sc_vals, sc_cnts)}
    scode_frac_m = float(scode_counts.get("M", 0) / int(m.sum()))

    # Rebuild 4-band contrasts replacing band 0 (RACS-low 887.5) with RACS-low3 (943.5)
    freqs_l3 = np.array([LOW3_FREQ_MHZ, 1367.5, 1655.5, 1400.0])
    xnu_l3 = np.log(freqs_l3 / freqs_l3[0])
    w_l3 = (xnu_l3[1] - xnu_l3[3]) / xnu_l3[2]
    c1_l3 = np.array([w_l3, 1.0, -w_l3, -1.0])

    f_l3 = f_clean[m].copy()
    p_l3 = p_clean[m].copy()
    f_l3[:, 0] = ftot_l3[ix[m]]
    p_l3[:, 0] = fpk_l3[ix[m]]
    rat4 = f_l3 / p_l3
    ell = np.log(f_l3)
    ell_p = np.log(p_l3)
    rM_l3 = ell[:, 1] - (1.0 - xnu_l3[1] / xnu_l3[2]) * ell[:, 0] - (xnu_l3[1] / xnu_l3[2]) * ell[:, 2]
    rN_l3 = ell[:, 3] - (1.0 - xnu_l3[3] / xnu_l3[2]) * ell[:, 0] - (xnu_l3[3] / xnu_l3[2]) * ell[:, 2]
    y1_l3 = ell @ c1_l3
    y1p_l3 = ell_p @ c1_l3
    # Direct log(RACS-low3 / RACS-low DR1) adjusted from 943.5 to 887.5 via outer slope
    alpha_orig = (np.log(f_clean[m, 2]) - np.log(f_clean[m, 0])) / r167.XNU[2]
    d_low3_low1 = np.log(ftot_l3[ix[m]] / f_clean[m, 0]) - alpha_orig * np.log(LOW3_FREQ_MHZ / r165.FREQUENCIES_MHZ[0])

    # Outer design built with RACS-low3 + RACS-high
    v_m = v_clean[m]
    sky = r165.base.design(v_m, True)
    lf = np.log(f_l3[:, [0, 2]]).mean(1) - np.log(100.0)
    slope = (np.log(f_l3[:, 2]) - np.log(f_l3[:, 0])) / xnu_l3[2]
    X14_l3 = np.column_stack((sky, lf, lf * lf, slope, np.log(rat4[:, [0, 2]])))

    Y_l3 = np.column_stack((rM_l3, rN_l3, y1_l3, y1p_l3, d_low3_low1))
    names_l3 = ["mid_interp_low3", "nvss_interp_low3", "linear_total_low3", "linear_peak_low3", "low3_minus_low1_slope_adj"]
    fit_4m = _fit_four_models(X14_l3, Y_l3, v_m, names_l3)

    # Compact RACS-low3 subset check (0.8 <= Ftot/Fpeak <= 1.3)
    c_sub = m_compact[m]
    fit_4m_compact = _fit_four_models(X14_l3[c_sub], Y_l3[c_sub], v_m[c_sub], names_l3)

    # Pure observing metadata for RACS-low3 (Tilesep, log(Noise), SStart MJD)
    cov_raw = np.column_stack(
        (
            tsep_l3[ix[m]],
            np.log(noise_l3[ix[m]]),
            mjd_l3[ix[m]],
        )
    )
    cov_std = (cov_raw - cov_raw.mean(0)) / cov_raw.std(0)
    groups = hp.vec2pix(4, *v_m.T)
    ids = np.unique(groups)
    step = (dec_clean[m] < r167.STEP_DEC).astype(float)
    c1, IF1, corr1, _, _ = cr1_fit(np.column_stack((X14_l3, cov_std)), Y_l3, groups, ids)
    c3, IF3, corr3, _, _ = cr1_fit(np.column_stack((X14_l3, step, cov_std)), Y_l3, groups, ids)
    sd1_z = np.sqrt(np.diag(corr1 * (IF1[:, 3, :].T @ IF1[:, 3, :])))
    sd3_z = np.sqrt(np.diag(corr3 * (IF3[:, 3, :].T @ IF3[:, 3, :])))
    sd3_s = np.sqrt(np.diag(corr3 * (IF3[:, 14, :].T @ IF3[:, 14, :])))

    return {
        "source_path": path,
        "source_sha256": sha256_file(path),
        "source_bytes": Path(path).stat().st_size,
        "total_catalogue_rows_scanned": int(total_lines),
        "bright_footprint_rows_loaded": int(len(ra_l3)),
        "matched_clean_low3_n": int(m.sum()),
        "matched_compact_low3_n": int(m_compact.sum()),
        "matched_scode_counts": scode_counts,
        "matched_scode_M_fraction": scode_frac_m,
        "unique_sbids": int(len(np.unique(sbid_l3[ix[m]]))),
        "mjd_range": [float(mjd_l3[ix[m]].min()), float(mjd_l3[ix[m]].max())],
        "frequencies_mhz": freqs_l3.tolist(),
        "four_model_comparison": fit_4m,
        "compact_subset_summary": {
            "n": int(m_compact.sum()),
            "M1_z": fit_4m_compact["models"]["outer_angular"]["z_coef"],
            "M1_z_sd_cr1": fit_4m_compact["models"]["outer_angular"]["z_sd_cr1"],
            "M3_z": fit_4m_compact["models"]["outer_angular_step"]["z_coef"],
            "M3_z_sd_cr1": fit_4m_compact["models"]["outer_angular_step"]["z_sd_cr1"],
            "M3_step": fit_4m_compact["models"]["outer_angular_step"]["step_coef"],
            "M3_step_sd_cr1": fit_4m_compact["models"]["outer_angular_step"]["step_sd_cr1"],
        },
        "covariates_added": ["low3_tilesep_deg", "log_low3_noise", "low3_sstart_mjd"],
        "M1_plus_low3_meta": {
            "z_coef": c1[3].tolist(),
            "z_sd_cr1": sd1_z.tolist(),
        },
        "M3_plus_low3_meta": {
            "z_coef": c3[3].tolist(),
            "z_sd_cr1": sd3_z.tolist(),
            "step_coef": c3[14].tolist(),
            "step_sd_cr1": sd3_s.tolist(),
        },
    }


def _audit_missing_racs_mid_high_metadata(d: dict) -> dict:
    """Forensic audit confirming RACS-mid/high per-SBID and PAF temperature metadata are absent locally."""
    zip_path = LOCAL_METADATA_SOURCES["racs_sbi_inference_zip"]
    inner_info = {}
    with zipfile.ZipFile(zip_path) as zf:
        mid_zips = [
            n for n in zf.namelist()
            if "racs_mid1_fiducial" in n and not n.startswith("__MACOSX")
        ]
        if mid_zips:
            with zipfile.ZipFile(io.BytesIO(zf.read(mid_zips[0]))) as inner:
                reg = inner.read("provenance/dataset-registry.yaml").decode("utf-8", "replace")
                paf_man = inner.read("provenance/paf-manifest.yaml").decode("utf-8", "replace")
                n_paf_files = paf_man.count("relative_path:")
                inner_info = {
                    "archive_entry": mid_zips[0],
                    "entries": inner.namelist(),
                    "paf_manifest_file_count": int(n_paf_files),
                    "paf_temperatures_marked_internal_file": "source: Internal file" in reg,
                    "contains_raw_paf_csv": any(e.endswith(".csv") and "paf" in e.lower() for e in inner.namelist()),
                }
    return {
        "racs_mid_local_csv_columns": d["mid_columns"],
        "racs_high_local_csv_columns": d["high_columns"],
        "missing_per_observation_fields": [
            "sbid",
            "tile_id",
            "scan_start_mjd_or_epoch",
            "paf_temperature_T_PAF",
            "separation_tile_centre",
            "local_tile_rms",
            "native_psf_maj_min_pa",
        ],
        "racs_sbi_zip_audit": {
            "path": zip_path,
            "sha256": sha256_file(zip_path),
            "bytes": Path(zip_path).stat().st_size,
            **inner_info,
        },
        "causal_attribution_status": "BLOCKED_MISSING_LOCAL_METADATA",
        "explanation": (
            "Local RACS-mid and RACS-high CSV tables contain only 7 columns "
            "(id, ra, dec, dec_corr, total_flux, peak_flux, flag), and the local "
            "RACS_SBI inference archive contains only downscaled count summaries, "
            "posteriors, and SHA manifests referencing internal per-antenna PAF "
            "temperature and noise-map files. Therefore causal separation between "
            "ASKAP elevation/PAF-temperature drift and NVSS configuration/clean-bias "
            "systematics is formally unidentifiable from local files alone."
        ),
    }


def run_axis_b(d: dict, r167_audit: dict) -> tuple[dict, tuple]:
    """Axis B: Channel-separated M0..M3 FWL analysis, declination profiles, and local metadata."""
    per_radius = {}
    nvss_fit_coords = None
    clean10_payload = None

    for radius in (5, 10):
        parent = d["good"] & (d["sep"]["low"] <= radius) & d["mutual"]["low"]
        v = d["v"][parent]
        dec = d["dec_high"][parent]
        f = d["flux"][parent]
        p = d["peak"][parent]
        ratio = d["ratio"][parent]
        M = (
            (d["sep"]["mid"][parent] <= radius)
            & d["mutual"]["mid"][parent]
            & np.isfinite(f[:, 1])
            & (f[:, 1] > 0)
        )
        N = (
            (d["sep"]["nvss"][parent] <= radius)
            & d["mutual"]["nvss"][parent]
            & np.isfinite(f[:, 3])
            & (f[:, 3] > 0)
        )
        targetcompact = np.all(
            np.isfinite(ratio[:, [1, 3]])
            & (ratio[:, [1, 3]] >= 0.8)
            & (ratio[:, [1, 3]] <= 1.3),
            axis=1,
        )
        clean = (
            M
            & N
            & targetcompact
            & (d["second"]["mid"][parent] > 30.0)
            & (d["second"]["nvss"][parent] > 30.0)
        )

        X14 = r167.common_design(v[clean], f[clean], ratio[clean])
        Y7 = r167.contrasts(f[clean], ratio[clean])
        four_m = _fit_four_models(X14, Y7, v[clean], list(r167.NAMES))
        profiles = _declination_profiles(X14, Y7[:, :5], dec[clean], v[clean])

        # Reconcile clean M1/M3 MSE and coefs against R167 SELECTION_AUDIT.json
        r167_entry = next(e for e in r167_audit["outer_anchor"] if e["radius"] == radius)
        r167_step = r167_entry["contrast_clean"]["step"]
        r167_mse_err = float(
            max(
                np.max(np.abs(np.array(four_m["models"]["outer_only"]["source_mse"]) - np.array(r167_step["source_mse"][0]))),
                np.max(np.abs(np.array(four_m["models"]["outer_angular"]["source_mse"]) - np.array(r167_step["source_mse"][1]))),
                np.max(np.abs(np.array(four_m["models"]["outer_angular_step"]["source_mse"]) - np.array(r167_step["source_mse"][2]))),
                np.max(np.abs(np.array(four_m["models"]["outer_step"]["source_mse"]) - np.array(r167_step["source_mse"][3]))),
            )
        )
        if r167_mse_err > 1e-12:
            raise ValueError(f"R167 four-model MSE mismatch at {radius} arcsec: {r167_mse_err}")

        # Single-Gaussian (flag==0 in both mid & high) subset check
        f0 = (d["flag_mid_nearest"][parent][clean] == 0) & (d["flag_high"][parent][clean] == 0)
        single_gauss = _fit_four_models(X14[f0], Y7[f0, :4], v[clean][f0], list(r167.NAMES[:4]))

        per_radius[f"{radius}arcsec"] = {
            "four_model_comparison": four_m,
            "r167_four_model_mse_max_abs_error": r167_mse_err,
            "declination_profiles": profiles,
            "single_gaussian_flag0_subset": {
                "n": int(f0.sum()),
                "fraction_of_clean": float(f0.mean()),
                "M1_z": single_gauss["models"]["outer_angular"]["z_coef"],
                "M1_z_sd_cr1": single_gauss["models"]["outer_angular"]["z_sd_cr1"],
                "M3_z": single_gauss["models"]["outer_angular_step"]["z_coef"],
                "M3_z_sd_cr1": single_gauss["models"]["outer_angular_step"]["z_sd_cr1"],
                "M3_step": single_gauss["models"]["outer_angular_step"]["step_coef"],
                "M3_step_sd_cr1": single_gauss["models"]["outer_angular_step"]["step_sd_cr1"],
            },
        }
        if radius == 10:
            clean10_payload = (
                v[clean],
                dec[clean],
                f[clean],
                p[clean],
                X14,
                Y7[:, :4],
                d["low_id_nearest"][parent][clean],
            )

    v10, dec10, f10, p10, X14_10, Y4_10, low_id10 = clean10_payload
    nvss_meta, nvss_fit_coords = _audit_nvss_catalog_fit(v10, dec10, X14_10, Y4_10)
    racs_low_meta = _audit_racs_low_votables(low_id10, dec10, X14_10, Y4_10, v10)
    sumss_meta = _audit_sumss(v10, dec10, f10)
    low3_meta = _audit_spice_racs_low3(v10, dec10, f10, p10, X14_10)
    missing_meta = _audit_missing_racs_mid_high_metadata(d)

    axis_b = {
        "per_radius": per_radius,
        "local_metadata_and_external_anchors_clean10": {
            "nvss_catalog_fit": nvss_meta,
            "racs_low_casda_votables": racs_low_meta,
            "sumss_v21_843mhz_southern_cap": sumss_meta,
            "spice_racs_dr2_low3_943mhz_anchor": low3_meta,
            "missing_racs_mid_high_metadata_blocker": missing_meta,
        },
        "step_interpretation_scope": (
            "The -10 degree NVSS configuration boundary is a prespecified competing covariate. "
            "Channel-separated M0..M3 fits show that the -10 degree step term loads on RACS-mid "
            "interpolated residuals (r_M) rather than NVSS interpolated residuals (r_N), while "
            "per-observation RACS-mid/high SBID, tile, and PAF-temperature metadata are locally absent; "
            "therefore no causal attribution to either instrument is claimed."
        ),
    }
    return axis_b, nvss_fit_coords
