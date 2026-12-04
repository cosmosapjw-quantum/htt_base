"""R170 Part 2: External L-band anchors (MeerKLASS L-band DR1 & VLA FIRST)
and injection-recovery / selection-function code readiness audit.

All external datasets are read strictly read-only from /mnt/extdrive/htt_downloads/htt_r170/.
Important scientific guardrails enforced explicitly:
  - MeerKLASS L-band DR1 (1284 MHz, Total_flux in Jy -> mJy in memory) covers a
    268 deg^2 southern patch (Dec in [-36, -26] deg); it is a southern-hemisphere
    consistency check and cannot constrain the north-south gradient or -10 deg step.
    Its public image index provides *-res.fits residual maps, not RMS maps.
  - VLA FIRST (1400 MHz, 5 arcsec beam) shares VLA calibration heritage with NVSS
    and resolves out extended emission; it is used for 5 arcsec morphology auditing
    of target association failures / flag==2 candidates and compact-source internal
    consistency, NOT as an independent absolute flux anchor.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import time
from pathlib import Path

import healpy as hp
import numpy as np
import pandas as pd
from astropy.io import fits
from scipy.spatial import cKDTree

from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167
from scripts.r168 import association_and_response_audit as r168
from scripts.r170.tap_and_paf_response import EXT_ROOT, _cr1_summary, _quantiles

MEERKLASS_SRL_PATH = EXT_ROOT / "external_surveys/MeerKLASS_Lband_DR1_SRL.fits"
MEERKLASS_HTML_PATH = EXT_ROOT / "external_surveys/MeerKLASS_Lband_DR1_images_index.html"
FIRST_CAT_PATH = EXT_ROOT / "external_surveys/first_14dec17.fits.gz"
FIRST_COV_PATH = EXT_ROOT / "external_surveys/coverage-north-3arcmin-14dec17.fits"
CODE_REPOS_DIR = EXT_ROOT / "code_repos"

MEERKLASS_FREQ_MHZ = 1284.0
LOW_FREQ_MHZ = 887.5
MID_FREQ_MHZ = 1367.5
HIGH_FREQ_MHZ = 1655.5
NVSS_FREQ_MHZ = 1400.0
FIRST_FREQ_MHZ = 1400.0


def _block_mean_se(values: np.ndarray, v_unit: np.ndarray, nside: int = 8) -> dict:
    a = np.asarray(values, dtype=np.float64)
    ok = np.isfinite(a)
    a = a[ok]
    if a.size == 0:
        return {"n": 0, "mean": None, "median": None, "sd": None, "se_iid": None, "se_block": None, "blocks": 0}
    mean_v = float(np.mean(a))
    med_v = float(np.median(a))
    sd_v = float(np.std(a, ddof=1)) if a.size > 1 else 0.0
    se_iid = float(sd_v / np.sqrt(a.size)) if a.size > 1 else None

    g = hp.vec2pix(nside, *v_unit[ok].T)
    ug = np.unique(g)
    if len(ug) >= 2:
        psi = np.array([np.sum(a[g == blk] - mean_v) for blk in ug], dtype=np.float64)
        se_blk = float(np.sqrt((len(ug) / (len(ug) - 1.0)) * np.sum(psi ** 2)) / a.size)
    else:
        se_blk = None
    return {
        "n": int(a.size),
        "mean": mean_v,
        "median": med_v,
        "sd": sd_v,
        "se_iid": se_iid,
        "se_block": se_blk,
        "blocks": int(len(ug)),
        "block_nside": int(nside),
    }


def audit_meerklass_lband(shared: dict) -> dict:
    """Reciprocal cross-match of clean10 against MeerKLASS L-band DR1 (1284 MHz)."""
    t0 = time.monotonic()
    with fits.open(MEERKLASS_SRL_PATH, memmap=True) as hdul:
        mk = hdul[1].data
        n_mk = len(mk)
        ra_mk = np.asarray(mk["RA"], dtype=np.float64)
        dec_mk = np.asarray(mk["DEC"], dtype=np.float64)
        # MeerKLASS SRL Total_flux & Peak_flux are in Jy -> convert to mJy in memory
        st_mk = np.asarray(mk["Total_flux"], dtype=np.float64) * 1000.0
        sp_mk = np.asarray(mk["Peak_flux"], dtype=np.float64) * 1000.0
        scode_mk = np.asarray(mk["S_Code"], dtype="U1")
        ngaus_mk = np.asarray(mk["N_gaus"], dtype=np.int64)
        rms_mk = np.asarray(mk["Isl_rms"], dtype=np.float64) * 1000.0

    # Parse public image index HTML to confirm *-res.fits residual-map listing
    html_text = MEERKLASS_HTML_PATH.read_text(encoding="utf-8", errors="replace")
    fits_links = re.findall(r'href="([^"]+\.fits)"', html_text, flags=re.IGNORECASE)
    res_links = [fn for fn in fits_links if "-res.fits" in fn.lower()]
    rms_links = [fn for fn in fits_links if "rms" in fn.lower()]

    v_clean = shared["v_clean"]
    ra_clean = shared["ra_clean"]
    dec_clean = shared["dec_clean"]
    f_clean = shared["f_clean"]
    Y4 = shared["Y4"]
    Y4_unsc = shared["Y4_unsc"]
    ns_matched = shared["ns_matched"]
    s_m_unsc = shared["s_m_unsc"]

    # Approximate patch count (RA wraps across 0 deg: [-29.2, +1.25], Dec in [-36.02, -25.97])
    ra_wrap_c = np.where(ra_clean > 180.0, ra_clean - 360.0, ra_clean)
    in_mk_box = (ra_wrap_c >= -29.2) & (ra_wrap_c <= 1.25) & (dec_clean >= -36.02) & (dec_clean <= -25.97)

    v_mk = r165.unit(ra_mk, dec_mk)
    ix_mk, sep_mk, second_mk, mut_mk = r165.reciprocal_match(v_clean, v_mk)

    matched = (
        (sep_mk <= 10.0)
        & mut_mk
        & (second_mk > 30.0)
        & np.isfinite(st_mk[ix_mk])
        & (st_mk[ix_mk] > 0)
        & np.isfinite(sp_mk[ix_mk])
        & (sp_mk[ix_mk] > 0)
    )
    mk_ratio = np.divide(st_mk[ix_mk], sp_mk[ix_mk], out=np.full(len(v_clean), np.nan), where=sp_mk[ix_mk] > 0)
    compact = (
        matched
        & (scode_mk[ix_mk] == "S")
        & (ngaus_mk[ix_mk] == 1)
        & (mk_ratio >= 0.8)
        & (mk_ratio <= 1.3)
    )

    # Outer-band power-law slope alpha = ln(S_H / S_L) / ln(nu_H / nu_L)
    alpha = (np.log(f_clean[:, 2]) - np.log(f_clean[:, 0])) / np.log(HIGH_FREQ_MHZ / LOW_FREQ_MHZ)
    pred_mk_1284 = f_clean[:, 0] * (MEERKLASS_FREQ_MHZ / LOW_FREQ_MHZ) ** alpha
    s_mk_m = st_mk[ix_mk]

    with np.errstate(divide="ignore", invalid="ignore"):
        r_mk = np.log(s_mk_m / pred_mk_1284)
        # Slope-adjusted flux ratios relative to MeerKLASS 1284 MHz
        dlog_mid_cur_vs_mk = np.log(f_clean[:, 1] / s_mk_m) - alpha * np.log(MID_FREQ_MHZ / MEERKLASS_FREQ_MHZ)
        dlog_mid_unsc_vs_mk = np.log(s_m_unsc / s_mk_m) - alpha * np.log(MID_FREQ_MHZ / MEERKLASS_FREQ_MHZ)
        dlog_nvss_vs_mk = np.log(f_clean[:, 3] / s_mk_m) - alpha * np.log(NVSS_FREQ_MHZ / MEERKLASS_FREQ_MHZ)
        dlog_low_vs_mk = np.log(f_clean[:, 0] / s_mk_m) - alpha * np.log(LOW_FREQ_MHZ / MEERKLASS_FREQ_MHZ)
        dlog_high_vs_mk = np.log(f_clean[:, 2] / s_mk_m) - alpha * np.log(HIGH_FREQ_MHZ / MEERKLASS_FREQ_MHZ)

    def _summarize(mask_s: np.ndarray, label: str) -> dict:
        m_ns = mask_s & ns_matched
        return {
            "label": label,
            "n": int(mask_s.sum()),
            "n_with_noscale": int(m_ns.sum()),
            "sep_arcsec_quantiles": _quantiles(sep_mk[mask_s]),
            "dec_deg_quantiles": _quantiles(dec_clean[mask_s]),
            "r_MK_vs_outer_interp": _block_mean_se(r_mk[mask_s], v_clean[mask_s], nside=8),
            "r_M_curated_on_same_subset": _block_mean_se(Y4[mask_s, 0], v_clean[mask_s], nside=8),
            "r_M_unscaled_on_same_subset": _block_mean_se(Y4_unsc[m_ns, 0], v_clean[m_ns], nside=8),
            "r_N_on_same_subset": _block_mean_se(Y4[mask_s, 1], v_clean[mask_s], nside=8),
            "y1_int_curated_on_same_subset": _block_mean_se(Y4[mask_s, 2], v_clean[mask_s], nside=8),
            "slope_adjusted_ln_S_mid_cur_over_S_MK": _block_mean_se(dlog_mid_cur_vs_mk[mask_s], v_clean[mask_s], nside=8),
            "slope_adjusted_ln_S_mid_unsc_over_S_MK": _block_mean_se(dlog_mid_unsc_vs_mk[m_ns], v_clean[m_ns], nside=8),
            "slope_adjusted_ln_S_NVSS_over_S_MK": _block_mean_se(dlog_nvss_vs_mk[mask_s], v_clean[mask_s], nside=8),
            "slope_adjusted_ln_S_low_over_S_MK": _block_mean_se(dlog_low_vs_mk[mask_s], v_clean[mask_s], nside=8),
            "slope_adjusted_ln_S_high_over_S_MK": _block_mean_se(dlog_high_vs_mk[mask_s], v_clean[mask_s], nside=8),
        }

    return {
        "source_path": str(MEERKLASS_SRL_PATH),
        "source_sha256": r168.sha256_file(MEERKLASS_SRL_PATH),
        "total_meerklass_rows": int(n_mk),
        "clean10_in_patch_bounding_box": int(in_mk_box.sum()),
        "public_images_index_audit": {
            "total_fits_links": len(fits_links),
            "residual_res_fits_links": len(res_links),
            "rms_fits_links": len(rms_links),
            "note": "Public MeerKLASS L-band DR1 images index exposes *-res.fits residual maps, not RMS maps.",
        },
        "subsets": {
            "all_isolated_reciprocal_10arcsec": _summarize(matched, "all_isolated_reciprocal_10arcsec"),
            "compact_S_Ngaus1_ratio0p8_1p3": _summarize(compact, "compact_S_Ngaus1_ratio0p8_1p3"),
        },
        "scope_limits": [
            "Southern patch only (Dec in [-36, -26] deg, ~268 deg^2); cannot test north-south gradient or -10 deg step.",
            "MeerKAT primary flux calibration uses southern standards (PKS B1934-638 / J0408-6545), sharing southern calibrator heritage with ASKAP though independent of northern VLA/NVSS hardware.",
            "Public image directory lists *-res.fits residual maps rather than RMS noise maps.",
        ],
        "elapsed_seconds": float(time.monotonic() - t0),
    }


def _first_north_coverage_lookup(ra_deg: np.ndarray, dec_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Exact pixel lookup into FIRST coverage-north-3arcmin-14dec17.fits (mJy/beam rms > 0)."""
    with fits.open(FIRST_COV_PATH, memmap=True) as hdul:
        hdr = hdul[0].header
        img = np.asarray(hdul[0].data, dtype=np.float32)
        crval1 = float(hdr["CRVAL1"])
        cdelt1 = float(hdr["CDELT1"])
        crpix1 = float(hdr["CRPIX1"])
        crval2 = float(hdr["CRVAL2"])
        cdelt2 = float(hdr["CDELT2"])
        crpix2 = float(hdr["CRPIX2"])
    ny, nx = img.shape
    ix = np.rint((ra_deg - crval1) / cdelt1 + (crpix1 - 1.0)).astype(np.int64)
    iy = np.rint((dec_deg - crval2) / cdelt2 + (crpix2 - 1.0)).astype(np.int64)
    in_bounds = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
    rms = np.zeros(len(ra_deg), dtype=np.float64)
    if np.any(in_bounds):
        rms[in_bounds] = img[iy[in_bounds], ix[in_bounds]]
    covered = in_bounds & np.isfinite(rms) & (rms > 0.0)
    return covered, rms


def audit_first_morphology_and_compact(shared: dict) -> dict:
    """VLA FIRST (1400 MHz, 5 arcsec) morphology audit of association failures/flag==2
    and compact point-source consistency across declination."""
    t0 = time.monotonic()
    with fits.open(FIRST_CAT_PATH, memmap=True) as hdul:
        fd = hdul[1].data
        n_first = len(fd)
        ra_f = np.asarray(fd["RA"], dtype=np.float64)
        dec_f = np.asarray(fd["DEC"], dtype=np.float64)
        fint = np.asarray(fd["FINT"], dtype=np.float64)  # mJy
        fpeak = np.asarray(fd["FPEAK"], dtype=np.float64)  # mJy/beam
        rms_f = np.asarray(fd["RMS"], dtype=np.float64)  # mJy/beam
        maj_f = np.asarray(fd["MAJOR"], dtype=np.float64)  # deconvolved arcsec
        min_f = np.asarray(fd["MINOR"], dtype=np.float64)
        sidep = np.asarray(fd["SIDEPROB"], dtype=np.float64)

    v_f = r165.unit(ra_f, dec_f)
    tree_f = cKDTree(v_f)

    d_base = shared["d_base"]
    p_idx = shared["p_idx"]
    m_assoc = shared["m_assoc"]
    n_assoc = shared["n_assoc"]
    cand_f2 = shared["cand_f2_in_parent"]
    clean_in_p = shared["clean10_in_parent"]

    ra_p = d_base["ra_high"][p_idx]
    dec_p = d_base["dec_high"][p_idx]
    v_p = d_base["v"][p_idx]
    in_cov_p, cov_rms_p = _first_north_coverage_lookup(ra_p, dec_p)

    # ---- Part A: 5" FIRST Morphology Audit of parent10 target groups ----
    chord_30 = 2.0 * np.sin(np.deg2rad(30.0 / 3600.0) / 2.0)

    def _classify_group(mask_in_parent: np.ndarray, label: str, flux_mid_opt: np.ndarray | None = None) -> dict:
        sel = np.flatnonzero(mask_in_parent)
        sel_cov = np.flatnonzero(mask_in_parent & in_cov_p)
        cats = {
            "no_first_within_30": 0,
            "single_compact_within_5": 0,
            "single_extended_within_10": 0,
            "single_offset_10_to_30": 0,
            "multi_component_within_30": 0,
        }
        n_comp_5 = []
        n_comp_10 = []
        n_comp_30 = []
        nearest_sep = []
        nearest_maj = []
        nearest_ratio = []
        nearest_sidep = []
        sum10_flux = []
        sum30_flux = []
        dlog_first_sum10_vs_nvss = []
        dlog_mid_opt_vs_first_sum10 = []
        dlog_mid_opt_vs_first_sum10_slope_adj = []

        nv_flux_p = d_base["flux"][p_idx, 3]
        low_flux_p = d_base["flux"][p_idx, 0]
        high_flux_p = d_base["flux"][p_idx, 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            alpha_p = (np.log(high_flux_p) - np.log(low_flux_p)) / np.log(HIGH_FREQ_MHZ / LOW_FREQ_MHZ)
        for idx_p in sel_cov:
            nbrs = tree_f.query_ball_point(v_p[idx_p], r=chord_30)
            if len(nbrs) == 0:
                cats["no_first_within_30"] += 1
                n_comp_5.append(0)
                n_comp_10.append(0)
                n_comp_30.append(0)
                continue
            nbrs_arr = np.asarray(nbrs, dtype=np.int64)
            seps = r165.arcsec(np.linalg.norm(v_f[nbrs_arr] - v_p[idx_p], axis=1))
            ord_s = np.argsort(seps)
            nbrs_arr = nbrs_arr[ord_s]
            seps = seps[ord_s]
            c5 = int((seps <= 5.0).sum())
            c10 = int((seps <= 10.0).sum())
            c30 = int(len(seps))
            n_comp_5.append(c5)
            n_comp_10.append(c10)
            n_comp_30.append(c30)

            j0 = nbrs_arr[0]
            s0 = float(seps[0])
            maj0 = float(maj_f[j0])
            rat0 = float(fint[j0] / fpeak[j0]) if fpeak[j0] > 0 else np.nan
            nearest_sep.append(s0)
            nearest_maj.append(maj0)
            nearest_ratio.append(rat0)
            nearest_sidep.append(float(sidep[j0]))

            s10 = float(np.sum(fint[nbrs_arr[seps <= 10.0]])) if c10 > 0 else np.nan
            s30 = float(np.sum(fint[nbrs_arr]))
            sum10_flux.append(s10)
            sum30_flux.append(s30)
            if c10 > 0 and np.isfinite(s10) and s10 > 0:
                if n_assoc[idx_p] and np.isfinite(nv_flux_p[idx_p]) and nv_flux_p[idx_p] > 0:
                    dlog_first_sum10_vs_nvss.append(float(np.log(s10 / nv_flux_p[idx_p])))
                if flux_mid_opt is not None and np.isfinite(flux_mid_opt[idx_p]) and flux_mid_opt[idx_p] > 0:
                    raw_lr = float(np.log(flux_mid_opt[idx_p] / s10))
                    dlog_mid_opt_vs_first_sum10.append(raw_lr)
                    if np.isfinite(alpha_p[idx_p]):
                        dlog_mid_opt_vs_first_sum10_slope_adj.append(
                            float(raw_lr - alpha_p[idx_p] * np.log(MID_FREQ_MHZ / FIRST_FREQ_MHZ))
                        )

            if c30 >= 2:
                cats["multi_component_within_30"] += 1
            elif s0 <= 5.0 and maj0 <= 3.0 and np.isfinite(rat0) and rat0 <= 1.3:
                cats["single_compact_within_5"] += 1
            elif s0 <= 10.0:
                cats["single_extended_within_10"] += 1
            else:
                cats["single_offset_10_to_30"] += 1

        n_cov = int(len(sel_cov))
        return {
            "label": label,
            "total_in_parent10": int(len(sel)),
            "in_first_north_coverage": n_cov,
            "categories_within_first_north": cats,
            "frac_single_compact_within_5": float(cats["single_compact_within_5"] / n_cov) if n_cov else None,
            "frac_multi_component_within_30": float(cats["multi_component_within_30"] / n_cov) if n_cov else None,
            "frac_no_first_within_30": float(cats["no_first_within_30"] / n_cov) if n_cov else None,
            "nearest_sep_arcsec_quantiles": _quantiles(np.asarray(nearest_sep)),
            "nearest_deconv_major_arcsec_quantiles": _quantiles(np.asarray(nearest_maj)),
            "nearest_fint_over_fpeak_quantiles": _quantiles(np.asarray(nearest_ratio)),
            "nearest_sideprob_quantiles": _quantiles(np.asarray(nearest_sidep)),
            "ln_first_sum10_over_nvss_quantiles": _quantiles(np.asarray(dlog_first_sum10_vs_nvss)),
            "ln_mid_opt_over_first_sum10_unadjusted_quantiles": _quantiles(np.asarray(dlog_mid_opt_vs_first_sum10)),
            "ln_mid_opt_over_first_sum10_slope_adj_quantiles": _quantiles(
                np.asarray(dlog_mid_opt_vs_first_sum10_slope_adj)
            ),
            "ln_mid_opt_over_first_sum10_slope_adj_mean": (
                float(np.mean(dlog_mid_opt_vs_first_sum10_slope_adj))
                if dlog_mid_opt_vs_first_sum10_slope_adj
                else None
            ),
        }

    # Exact parent10 groups
    mid_other_fail = (~m_assoc) & (~cand_f2)
    nvss_fail = ~n_assoc
    clean10_dec20_30 = clean_in_p & (dec_p >= 20.0) & (dec_p < 30.0)

    morphology_audit = {
        "mid_flag2_41_candidates": _classify_group(
            cand_f2, "mid_flag2_41_candidates", flux_mid_opt=d_base["flux_mid_flag2"][p_idx]
        ),
        "mid_other_86_unassociated": _classify_group(mid_other_fail, "mid_other_86_unassociated"),
        "nvss_5_unassociated": _classify_group(nvss_fail, "nvss_5_unassociated"),
        "clean10_dec20_30_control": _classify_group(
            clean10_dec20_30, "clean10_dec20_30_control", flux_mid_opt=d_base["flux"][p_idx, 1]
        ),
        "clean10_all_first_north_control": _classify_group(
            clean_in_p, "clean10_all_first_north_control", flux_mid_opt=d_base["flux"][p_idx, 1]
        ),
    }

    # ---- Part B: Strictly Unresolved Isolated FIRST Point-Source Photometry Check ----
    v_clean = shared["v_clean"]
    ra_clean = shared["ra_clean"]
    dec_clean = shared["dec_clean"]
    f_clean = shared["f_clean"]
    X14 = shared["X14"]
    Y4 = shared["Y4"]
    Y4_unsc = shared["Y4_unsc"]
    ns_matched = shared["ns_matched"]
    s_m_unsc = shared["s_m_unsc"]
    in_cov_c, _ = _first_north_coverage_lookup(ra_clean, dec_clean)

    # Reciprocal match clean10 to FIRST (pass prebuilt tree_f via manual reciprocal check)
    # Build clean10 tree (only 25,697 points -> instant)
    tree_c = cKDTree(v_clean)
    dd_cf, ix_cf = tree_f.query(v_clean, k=2, workers=1)
    sep_f1 = r165.arcsec(dd_cf[:, 0])
    sep_f2 = r165.arcsec(dd_cf[:, 1])
    # Reciprocity check on candidate nearest FIRST sources
    _, back_idx = tree_c.query(v_f[ix_cf[:, 0]], k=1, workers=1)
    mut_cf = back_idx == np.arange(len(v_clean))

    idx_f0 = ix_cf[:, 0]
    fint_c = fint[idx_f0]
    fpeak_c = fpeak[idx_f0]
    maj_c = maj_f[idx_f0]
    sidep_c = sidep[idx_f0]
    frat_c = np.divide(fint_c, fpeak_c, out=np.full(len(v_clean), np.nan), where=fpeak_c > 0)

    first_point_all = (
        (sep_f1 <= 5.0)
        & mut_cf
        & (sep_f2 > 30.0)
        & (sidep_c < 0.015)
        & (maj_c < 2.0)
        & (frat_c >= 0.85)
        & (frat_c <= 1.15)
        & np.isfinite(fint_c)
        & (fint_c >= 20.0)
    )
    first_point_north = first_point_all & in_cov_c

    alpha = (np.log(f_clean[:, 2]) - np.log(f_clean[:, 0])) / np.log(HIGH_FREQ_MHZ / LOW_FREQ_MHZ)
    with np.errstate(divide="ignore", invalid="ignore"):
        dlog_first_over_nvss = np.log(fint_c / f_clean[:, 3])
        dlog_mid_cur_over_first = np.log(f_clean[:, 1] / fint_c) - alpha * np.log(MID_FREQ_MHZ / FIRST_FREQ_MHZ)
        dlog_mid_unsc_over_first = np.log(s_m_unsc / fint_c) - alpha * np.log(MID_FREQ_MHZ / FIRST_FREQ_MHZ)

    # Declination bins across full FIRST footprint (NGC + SGC equatorial strip) AND strict north coverage map
    dec_bins = [(-12.0, -10.0), (-10.0, 0.0), (0.0, 10.0), (10.0, 20.0), (20.0, 30.0)]
    dec_rows = []
    for lo, hi in dec_bins:
        mb = first_point_all & (dec_clean >= lo) & (dec_clean < hi if hi < 30.0 else dec_clean <= hi)
        mb_ns = mb & ns_matched
        dec_rows.append(
            {
                "dec_lo": lo,
                "dec_hi": hi,
                "n_compact_isolated_all_first": int(mb.sum()),
                "n_in_north_cov_map": int((mb & in_cov_c).sum()),
                "ln_FIRST_over_NVSS": _block_mean_se(dlog_first_over_nvss[mb], v_clean[mb], nside=4),
                "slope_adj_ln_mid_cur_over_FIRST": _block_mean_se(dlog_mid_cur_over_first[mb], v_clean[mb], nside=4),
                "slope_adj_ln_mid_unsc_over_FIRST": _block_mean_se(dlog_mid_unsc_over_first[mb_ns], v_clean[mb_ns], nside=4),
                "y1_int_on_same_subset": _block_mean_se(Y4[mb, 2], v_clean[mb], nside=4),
            }
        )

    dec_bins_north = [(-10.0, 0.0), (0.0, 10.0), (10.0, 20.0), (20.0, 30.0)]
    dec_rows_north = []
    for lo, hi in dec_bins_north:
        mb = first_point_north & (dec_clean >= lo) & (dec_clean < hi if hi < 30.0 else dec_clean <= hi)
        mb_ns = mb & ns_matched
        dec_rows_north.append(
            {
                "dec_lo": lo,
                "dec_hi": hi,
                "n_in_north_cov_map": int(mb.sum()),
                "ln_FIRST_over_NVSS": _block_mean_se(dlog_first_over_nvss[mb], v_clean[mb], nside=4),
                "slope_adj_ln_mid_cur_over_FIRST": _block_mean_se(dlog_mid_cur_over_first[mb], v_clean[mb], nside=4),
                "slope_adj_ln_mid_unsc_over_FIRST": _block_mean_se(dlog_mid_unsc_over_first[mb_ns], v_clean[mb_ns], nside=4),
                "y1_int_on_same_subset": _block_mean_se(Y4[mb, 2], v_clean[mb], nside=4),
            }
        )

    # M1 smooth z-mode on FIRST-north compact point sources
    Y_fp = np.column_stack((dlog_first_over_nvss, dlog_mid_cur_over_first, Y4[:, 0], Y4[:, 1], Y4[:, 2]))
    g_fp = hp.vec2pix(4, *v_clean[first_point_north].T)
    u_fp = np.unique(g_fp)
    m1_fp_north = _cr1_summary(X14[first_point_north], Y_fp[first_point_north], g_fp, u_fp, [3])

    return {
        "source_path": str(FIRST_CAT_PATH),
        "source_sha256": r168.sha256_file(FIRST_CAT_PATH),
        "coverage_map_path": str(FIRST_COV_PATH),
        "total_first_rows": int(n_first),
        "parent10_in_first_north_coverage": int(in_cov_p.sum()),
        "clean10_in_first_north_coverage": int(in_cov_c.sum()),
        "morphology_audit_5arcsec": morphology_audit,
        "compact_point_source_check": {
            "selection_rule": "reciprocal <=5 arcsec, second >30 arcsec, SIDEPROB < 0.015, MAJOR < 2.0 arcsec, 0.85 <= FINT/FPEAK <= 1.15, FINT >= 20 mJy",
            "n_all_first_footprint": int(first_point_all.sum()),
            "n_strict_north_coverage_map": int(first_point_north.sum()),
            "overall_north_cov_ln_FIRST_over_NVSS": _block_mean_se(
                dlog_first_over_nvss[first_point_north], v_clean[first_point_north], nside=4
            ),
            "overall_north_cov_slope_adj_ln_mid_cur_over_FIRST": _block_mean_se(
                dlog_mid_cur_over_first[first_point_north], v_clean[first_point_north], nside=4
            ),
            "overall_all_first_ln_FIRST_over_NVSS": _block_mean_se(
                dlog_first_over_nvss[first_point_all], v_clean[first_point_all], nside=4
            ),
            "overall_all_first_slope_adj_ln_mid_cur_over_FIRST": _block_mean_se(
                dlog_mid_cur_over_first[first_point_all], v_clean[first_point_all], nside=4
            ),
            "declination_bins_north_cov": dec_rows_north,
            "declination_bins_all_first": dec_rows,
            "M1_z_mode_on_first_north_compact": {
                "n": int(first_point_north.sum()),
                "blocks": int(len(u_fp)),
                "outcomes": ["ln_FIRST_over_NVSS", "slope_adj_ln_mid_cur_over_FIRST", "r_M_cur", "r_N", "y1_int"],
                "z_fit": m1_fp_north["columns"]["3"],
                "gram_condition": m1_fp_north["gram_condition"],
            },
            "scope_warning": (
                "FIRST (1400 MHz, VLA B-config, 5 arcsec) shares VLA calibration heritage with NVSS "
                "and loses extended flux relative to 25-45 arcsec beams; it is a 5 arcsec morphology "
                "and compact-source VLA-internal diagnostic, NOT an independent absolute flux anchor."
            ),
        },
        "elapsed_seconds": float(time.monotonic() - t0),
    }


def audit_selection_code_readiness(acq_manifest_path: Path) -> dict:
    """Programmatic audit of cloned public selection-function repositories and runtime readiness."""
    acq = json.loads(acq_manifest_path.read_text())
    repos_info = {}
    for entry in acq.get("code_repositories", []):
        name = entry["name"]
        p = Path(entry["dest"])
        head = subprocess.check_output(["git", "-C", str(p), "rev-parse", "HEAD"], text=True).strip()
        if head != entry["head_commit"]:
            raise ValueError(f"Cloned repo {name} HEAD mismatch: {head} vs {entry['head_commit']}")
        py_files = sorted(str(x.relative_to(p)) for x in p.rglob("*.py"))
        repos_info[name] = {
            "dest": str(p),
            "head_commit": head,
            "py_file_count": len(py_files),
            "key_files_present": {
                k: (p / k).is_file()
                for k in (
                    ["racs_sf/model_injection.py", "scripts/RACS_source_find.py", "racs_sf/source_finding.py"]
                    if name == "racssf"
                    else ["racs_mos/mosaic.py", "racs_mos/convolve.py", "racs_mos/staging.py"]
                    if name == "racsmos"
                    else ["scripts/figx-paf-temp.py", "scripts/figx-racs-nvss-temp.py", "required-data.yaml"]
                    if name == "cracking-into-racs-i"
                    else ["README.md", "python/addkeys_vizier.py"]
                )
            },
        }

    # Check whether PyBDSF / skymodel / reproject are installed in current venv
    pkg_avail = {
        pkg: importlib.util.find_spec(pkg) is not None
        for pkg in ("bdsf", "skymodel", "reproject", "astropy", "healpy", "scipy", "catsim")
    }

    obscore_probe = acq["official_obs_tables_and_obscore"]["racs_high1_obscore"]["unauthenticated_image_datalink_probe"]
    return {
        "cloned_repositories": repos_info,
        "venv_package_availability": pkg_avail,
        "casda_image_staging_probe": obscore_probe,
        "readiness_assessment": {
            "public_single_band_code_acquired": True,
            "ready_made_four_band_selection_function_exists_publicly": False,
            "remaining_requirements_for_full_injection_recovery": [
                "OPAL/CSIRO authenticated CASDA DataLink download of RACS-low, RACS-mid, and RACS-high tile FITS images (public probe returned HTTP 401).",
                "Installation of PyBDSF (bdsf) and skymodel dependencies required by racssf/racs_sf/model_injection.py and racssf/scripts/RACS_source_find.py.",
                "Custom four-band correlated injection-recovery driver coupling RACS-low/high outer-anchor construction with RACS-mid and NVSS target association and 100/200 mJy threshold crossing (RACSsf models single-band per-tile T-RECS/SKADS recovery only).",
            ],
        },
    }


def run_external_anchors_and_readiness(shared: dict, acq_manifest_path: Path) -> dict:
    t0 = time.monotonic()
    mk = audit_meerklass_lband(shared)
    first = audit_first_morphology_and_compact(shared)
    sel = audit_selection_code_readiness(acq_manifest_path)
    return {
        "meerklass_lband_dr1": mk,
        "first_14dec17": first,
        "selection_function_code_readiness": sel,
        "elapsed_seconds": float(time.monotonic() - t0),
    }
