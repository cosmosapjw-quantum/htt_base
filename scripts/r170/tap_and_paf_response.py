"""R170 Part 1: CASDA TAP observation metadata, 36-antenna ASKAP PAF telemetry,
curated vs unscaled RACS-mid1 comparison, and time-domain duplicate-tile tests.

All external datasets are read strictly read-only from /mnt/extdrive/htt_downloads/htt_r170/.
Critical conventions enforced explicitly and verified numerically:
  1. ASKAP per-antenna PAF CSVs (ak01..ak36) use local ASKAP time (AWST = UTC+8);
     converting to UTC subtracts exactly 8 hours.
  2. The ambient weather CSV (Temperature & Humidity-data-*.csv) uses UTC.
  3. RACS-mid1 scan_start_mjd values in TAP/FITS are UTC MJD despite a FITS/TAP
     unit='yr' metadata typo; verified directly against the official mid1 obs table.
  4. RACS-mid1_noscale_srl.fits fluxes are in Jy (converted to mJy in memory only;
     raw FITS preserved untouched), using corrected declination cDEC.
  5. RACS-high1 field_id -> SBID is NOT globally 1-to-1; unambiguous 1-to-1 fields
     and re-observed multi-SBID fields are tracked and analysed separately.
  6. Raw observation-table PSF/rms are kept strictly distinct from mosaic PSF/noise.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import healpy as hp
import numpy as np
import pandas as pd
from astropy.io import fits
from astropy.time import Time
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167
from scripts.r168 import association_and_response_audit as r168

EXT_ROOT = Path("/mnt/extdrive/htt_downloads/htt_r170")
TAP_MID_PATH = EXT_ROOT / "tap_and_obstables/racs_mid_25arcsec_tap_meta.csv.gz"
TAP_HIGH_PATH = EXT_ROOT / "tap_and_obstables/racs_high_tap_meta.csv.gz"
OBS_MID1_PATH = EXT_ROOT / "tap_and_obstables/racs_mid1_obs_table.csv"
OBS_HIGH1_PATH = EXT_ROOT / "tap_and_obstables/racs_high1_obs_table.csv"
OBSCORE_HIGH1_PATH = EXT_ROOT / "tap_and_obstables/racs_high1_obscore.csv.gz"
PAF_MID1_DIR = EXT_ROOT / "csiro_dap/RACS-mid1_PAF_temperature_series"
NOSCALE_MID1_PATH = EXT_ROOT / "csiro_dap/RACS-mid1_noscale_srl.fits"
IQR_MID1_HPX_PATH = EXT_ROOT / "csiro_dap/RACS-mid1.iqr.hpx"
TIME_DOMAIN_MID_PATH = EXT_ROOT / "csiro_dap/RACS-mid_time_domain_sources.fits"

AWST_OFFSET_DAYS = 8.0 / 24.0
UNIX_EPOCH_MJD = 40587.0  # 1970-01-01 00:00:00 UTC
DEFAULT_MAX_GAP_MINUTES = 60.0
HOT_HINGE_TEMP_C = 25.0


def _quantiles(arr: np.ndarray, qs=(0.0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0)) -> list[float] | None:
    a = np.asarray(arr, dtype=np.float64)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return None
    return [float(x) for x in np.quantile(a, qs)]


def _iso_utc_series_to_mjd(iso_series: pd.Series) -> np.ndarray:
    """Convert UTC ISO timestamp strings to UTC MJD (pandas-resolution independent)."""
    ts = pd.to_datetime(iso_series, format="mixed", utc=True)
    epoch = pd.Timestamp("1970-01-01 00:00:00", tz="UTC")
    return ((ts - epoch) / pd.Timedelta(days=1)).to_numpy(dtype=np.float64) + UNIX_EPOCH_MJD


def _naive_str_to_mjd(str_series: pd.Series, subtract_hours: float = 0.0) -> np.ndarray:
    """Convert naive YYYY-MM-DD HH:MM:SS timestamps to UTC MJD after subtracting tz offset."""
    ts = pd.to_datetime(str_series, format="%Y-%m-%d %H:%M:%S")
    epoch = pd.Timestamp("1970-01-01 00:00:00")
    days = ((ts - epoch) / pd.Timedelta(days=1)).to_numpy(dtype=np.float64)
    return days - (subtract_hours / 24.0) + UNIX_EPOCH_MJD


def load_paf_and_ambient_telemetry(paf_dir: Path = PAF_MID1_DIR) -> dict:
    """Load all 36 ASKAP ak01..ak36 PAF CSVs (AWST->UTC) and ambient weather CSV (UTC)."""
    t0 = time.monotonic()
    ant_series: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    ant_files: list[str] = []

    # Verify MJD conversion identity against astropy.time.Time
    ref_mjd = float(Time("2020-12-20 00:00:00", format="iso", scale="utc").mjd)
    check_mjd = float(_naive_str_to_mjd(pd.Series(["2020-12-20 08:00:00"]), subtract_hours=8.0)[0])
    if abs(check_mjd - ref_mjd) > 1e-11:
        raise ValueError(f"AWST->UTC MJD conversion error: {check_mjd} vs {ref_mjd}")

    # Load all 36 antennas explicitly by ak01..ak36 pattern (never mixing ambient CSV)
    grid_mjd_ref = None
    hourly_sum = None
    hourly_cnt = None
    for idx in range(1, 37):
        ant = f"ak{idx:02d}"
        matches = sorted(paf_dir.glob(f"{ant} ctrl_adc1_pafAvTemp-data-*.csv"))
        if len(matches) != 1:
            raise FileNotFoundError(f"Expected 1 PAF CSV for {ant}, found {len(matches)}")
        csv_path = matches[0]
        ant_files.append(csv_path.name)
        df = pd.read_csv(csv_path)
        t_col = df.columns[0]
        v_col = df.columns[1]
        if grid_mjd_ref is None:
            grid_mjd_ref = _naive_str_to_mjd(df[t_col], subtract_hours=8.0)
            t_mjd_all = grid_mjd_ref
        elif len(df) == len(grid_mjd_ref):
            # Fast check: verify exact start/end timestamps match the uniform 1-min grid
            if (
                str(df[t_col].iloc[0]) == "2020-12-20 00:00:00"
                and str(df[t_col].iloc[-1]) == "2022-06-12 23:59:00"
            ):
                t_mjd_all = grid_mjd_ref
            else:
                t_mjd_all = _naive_str_to_mjd(df[t_col], subtract_hours=8.0)
        else:
            t_mjd_all = _naive_str_to_mjd(df[t_col], subtract_hours=8.0)

        vals = pd.to_numeric(df[v_col], errors="coerce").to_numpy(dtype=np.float64)
        ok = np.isfinite(vals) & np.isfinite(t_mjd_all)
        t_ok = t_mjd_all[ok]
        v_ok = vals[ok]
        order = np.argsort(t_ok)
        ant_series[ant] = (t_ok[order], v_ok[order])

        # Accumulate hourly mean in UTC for empirical timezone verification
        hr_idx = np.floor((t_ok - ref_mjd) * 24.0).astype(np.int64)
        valid_hr = (hr_idx >= 0) & (hr_idx < 14000)
        if hourly_sum is None:
            hourly_sum = np.zeros(14000, dtype=np.float64)
            hourly_cnt = np.zeros(14000, dtype=np.int64)
        np.add.at(hourly_sum, hr_idx[valid_hr], v_ok[valid_hr])
        np.add.at(hourly_cnt, hr_idx[valid_hr], 1)

    # Load ambient site weather CSV (already UTC per Oayda et al. / figx-paf-temp.py)
    amb_matches = sorted(paf_dir.glob("Temperature & Humidity-data-*.csv"))
    if len(amb_matches) != 1:
        raise FileNotFoundError(f"Expected 1 ambient CSV in {paf_dir}, found {len(amb_matches)}")
    amb_df = pd.read_csv(amb_matches[0])
    amb_t = _naive_str_to_mjd(amb_df.iloc[:, 0], subtract_hours=0.0)
    amb_v = pd.to_numeric(amb_df.iloc[:, 1], errors="coerce").to_numpy(dtype=np.float64)
    amb_ok = np.isfinite(amb_t) & np.isfinite(amb_v)
    amb_order = np.argsort(amb_t[amb_ok])
    amb_series = (amb_t[amb_ok][amb_order], amb_v[amb_ok][amb_order])

    # Empirical diurnal lag check between UTC-converted PAF mean and UTC ambient weather
    amb_hr = np.floor((amb_series[0] - ref_mjd) * 24.0).astype(np.int64)
    amb_valid = (amb_hr >= 0) & (amb_hr < 14000)
    amb_hsum = np.zeros(14000, dtype=np.float64)
    amb_hcnt = np.zeros(14000, dtype=np.int64)
    np.add.at(amb_hsum, amb_hr[amb_valid], amb_series[1][amb_valid])
    np.add.at(amb_hcnt, amb_hr[amb_valid], 1)

    paf_hmean = np.divide(hourly_sum, hourly_cnt, out=np.full(14000, np.nan), where=hourly_cnt > 0)
    amb_hmean = np.divide(amb_hsum, amb_hcnt, out=np.full(14000, np.nan), where=amb_hcnt > 0)
    lag_corrs = {}
    for lag_h in range(-18, 19):
        # corr(T_paf_utc(t + lag_h), T_amb_utc(t)) -> positive lag means PAF lags ambient heating.
        # Note on timezone shift sign: T_paf_utc was obtained by subtracting 8h from AWST (UTC+8h).
        # Leaving AWST unshifted (0h) maps nominal UTC hour t to true UTC hour t - 8h -> lag_corrs[-8].
        # Applying the wrong sign (+8h to AWST) maps nominal UTC hour t to true UTC hour t - 16h -> lag_corrs[-16].
        if lag_h >= 0:
            x = amb_hmean[: 14000 - lag_h]
            y = paf_hmean[lag_h:]
        else:
            x = amb_hmean[-lag_h:]
            y = paf_hmean[: 14000 + lag_h]
        m = np.isfinite(x) & np.isfinite(y)
        r = float(np.corrcoef(x[m], y[m])[0, 1]) if m.sum() > 100 else np.nan
        lag_corrs[int(lag_h)] = r

    best_lag_h = max(range(-12, 13), key=lambda k: lag_corrs[k])
    if abs(best_lag_h) > 3:
        raise ValueError(
            f"Unexpected PAF-vs-ambient peak correlation lag {best_lag_h}h; timezone shift suspect"
        )

    return {
        "ant_series": ant_series,
        "amb_series": amb_series,
        "meta": {
            "n_antennas_loaded": len(ant_series),
            "antenna_csv_count": len(ant_files),
            "ambient_csv": amb_matches[0].name,
            "paf_utc_mjd_min": float(min(t[0] for t, _ in ant_series.values())),
            "paf_utc_mjd_max": float(max(t[-1] for t, _ in ant_series.values())),
            "ambient_utc_mjd_min": float(amb_series[0][0]),
            "ambient_utc_mjd_max": float(amb_series[0][-1]),
            "awst_minus_8h_applied_to_antennas": True,
            "ambient_kept_utc": True,
            "empirical_diurnal_lag_check": {
                "best_lag_hours_paf_after_ambient": int(best_lag_h),
                "corr_at_best_lag": float(lag_corrs[best_lag_h]),
                "corr_at_lag_0h_after_minus8h_shift": float(lag_corrs[0]),
                "corr_at_zero_lag_if_awst_unshifted": float(lag_corrs[-8]),
                "corr_at_zero_lag_if_wrong_sign_plus8h": float(lag_corrs[-16]),
                "corr_at_lag_plus8h_if_shifted_minus16h": float(lag_corrs[8]),
            },
            "load_seconds": float(time.monotonic() - t0),
        },
    }


def evaluate_telemetry_for_scans(
    telemetry: dict,
    scan_start_mjd_utc: np.ndarray,
    scan_length_sec: np.ndarray,
    max_gap_minutes: float = DEFAULT_MAX_GAP_MINUTES,
) -> dict[str, np.ndarray]:
    """Evaluate 36-antenna T_PAF (scan-start interp + scan-window mean) and T_amb."""
    t_start = np.asarray(scan_start_mjd_utc, dtype=np.float64)
    t_len_days = np.asarray(scan_length_sec, dtype=np.float64) / 86400.0
    t_end = t_start + t_len_days
    n_scans = len(t_start)
    max_gap_days = max_gap_minutes / 1440.0

    ant_names = sorted(telemetry["ant_series"].keys())
    n_ant = len(ant_names)
    start_mat = np.full((n_ant, n_scans), np.nan, dtype=np.float64)
    mean_mat = np.full((n_ant, n_scans), np.nan, dtype=np.float64)

    def _interp_with_gap(t_arr: np.ndarray, v_arr: np.ndarray, t_q: np.ndarray) -> np.ndarray:
        out = np.full(len(t_q), np.nan, dtype=np.float64)
        idx = np.searchsorted(t_arr, t_q, side="right")
        valid = (idx > 0) & (idx < len(t_arr)) & np.isfinite(t_q)
        i_r = idx[valid]
        i_l = i_r - 1
        dt = t_arr[i_r] - t_arr[i_l]
        ok_gap = dt <= max_gap_days
        if np.any(ok_gap):
            sel = np.flatnonzero(valid)[ok_gap]
            tl = t_arr[i_l[ok_gap]]
            tr = t_arr[i_r[ok_gap]]
            vl = v_arr[i_l[ok_gap]]
            vr = v_arr[i_r[ok_gap]]
            w = np.where(tr > tl, (t_q[sel] - tl) / (tr - tl), 0.0)
            out[sel] = vl + w * (vr - vl)
        # Exact boundary hit
        exact_l = (idx == 0) & np.isfinite(t_q) & (np.abs(t_q - t_arr[0]) <= 1e-6)
        if np.any(exact_l):
            out[exact_l] = v_arr[0]
        exact_r = (idx == len(t_arr)) & np.isfinite(t_q) & (np.abs(t_q - t_arr[-1]) <= 1e-6)
        if np.any(exact_r):
            out[exact_r] = v_arr[-1]
        return out

    t_mid = 0.5 * (t_start + t_end)
    for a_i, ant in enumerate(ant_names):
        t_arr, v_arr = telemetry["ant_series"][ant]
        start_mat[a_i] = _interp_with_gap(t_arr, v_arr, t_start)
        mid_interp = _interp_with_gap(t_arr, v_arr, t_mid)

        # Exact scan-window mean via prefix sums of valid samples in [t_start, t_end]
        csum = np.concatenate(([0.0], np.cumsum(v_arr)))
        i0 = np.searchsorted(t_arr, t_start, side="left")
        i1 = np.searchsorted(t_arr, t_end, side="right")
        cnt = i1 - i0
        w_mean = np.full(n_scans, np.nan, dtype=np.float64)
        has_pts = (cnt > 0) & np.isfinite(t_start) & np.isfinite(t_end)
        w_mean[has_pts] = (csum[i1[has_pts]] - csum[i0[has_pts]]) / cnt[has_pts]
        # Fallback to midpoint interpolation if no 1-min sample landed inside window
        need_fb = (~has_pts) & np.isfinite(mid_interp)
        w_mean[need_fb] = mid_interp[need_fb]
        mean_mat[a_i] = w_mean

    with np.errstate(invalid="ignore"):
        n_ant_start = np.sum(np.isfinite(start_mat), axis=0).astype(np.int64)
        n_ant_mean = np.sum(np.isfinite(mean_mat), axis=0).astype(np.int64)
        t_paf_start = np.where(n_ant_start > 0, np.nanmean(start_mat, axis=0), np.nan)
        t_paf_mean = np.where(n_ant_mean > 0, np.nanmean(mean_mat, axis=0), np.nan)
        t_paf_ant_sd = np.where(n_ant_mean > 1, np.nanstd(mean_mat, axis=0, ddof=1), np.nan)

    amb_t, amb_v = telemetry["amb_series"]
    t_amb_start = _interp_with_gap(amb_t, amb_v, t_start)
    t_amb_mid = _interp_with_gap(amb_t, amb_v, t_mid)

    return {
        "t_paf_start": t_paf_start,
        "t_paf_mean": t_paf_mean,
        "t_paf_ant_sd": t_paf_ant_sd,
        "n_ant_start": n_ant_start,
        "n_ant_mean": n_ant_mean,
        "t_amb_start": t_amb_start,
        "t_amb_mid": t_amb_mid,
    }


def _cr1_summary(X: np.ndarray, Y: np.ndarray, groups: np.ndarray, ids: np.ndarray, col_indices: list[int]) -> dict:
    coef, IF, corr, cond, err = r168.cr1_fit(X, Y, groups, ids)
    out = {"gram_condition": cond, "svd_error": err, "columns": {}}
    for idx in col_indices:
        cov = corr * (IF[:, idx, :].T @ IF[:, idx, :])
        sd = np.sqrt(np.maximum(np.diag(cov), 0.0))
        out["columns"][str(idx)] = {
            "coef": coef[idx].tolist(),
            "sd_cr1": sd.tolist(),
        }
    return out


def _standardise(mat: np.ndarray) -> np.ndarray:
    m = np.asarray(mat, dtype=np.float64)
    if m.ndim == 1:
        m = m[:, None]
    sd = np.std(m, axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    return (m - np.mean(m, axis=0)) / sd


def _collinearity_report(names: list[str], cols: list[np.ndarray]) -> dict:
    mat = np.column_stack(cols)
    ok = np.all(np.isfinite(mat), axis=1)
    mat = mat[ok]
    p = mat.shape[1]
    pearson = np.corrcoef(mat, rowvar=False)
    spear = np.ones((p, p), dtype=np.float64)
    for i in range(p):
        for j in range(i + 1, p):
            r = float(spearmanr(mat[:, i], mat[:, j]).statistic)
            spear[i, j] = r
            spear[j, i] = r
    # VIF via inverse correlation matrix
    try:
        vifs = np.diag(np.linalg.inv(pearson)).tolist()
    except np.linalg.LinAlgError:
        vifs = [None] * p
    return {
        "n_rows": int(ok.sum()),
        "variables": names,
        "pearson_corr": [[float(x) for x in row] for row in pearson],
        "spearman_corr": [[float(x) for x in row] for row in spear],
        "vif": [None if v is None else float(v) for v in vifs],
    }


def _profile_flag_table(df: pd.DataFrame, is_mid: bool) -> dict:
    out = {}
    for flag_val, g in df.groupby("flag"):
        ratio = g["total_flux"].to_numpy() / g["peak_flux"].to_numpy()
        snr = g["peak_flux"].to_numpy() / np.clip(g["noise"].to_numpy(), 1e-9, None)
        sc_counts = {str(k): int(v) for k, v in g["s_code"].value_counts(dropna=False).items()}
        entry = {
            "n": int(len(g)),
            "s_code_counts": sc_counts,
            "n_gaussians_gt1": int((g["n_gaussians"] > 1).sum()),
            "ratio_lt_one": int((ratio < 1.0).sum()),
            "ratio_quantiles": _quantiles(ratio),
            "snr_peak_over_noise_quantiles": _quantiles(snr),
            "noise_mJy_quantiles": _quantiles(g["noise"].to_numpy()),
            "tile_sep_deg_quantiles": _quantiles(g["tile_sep"].to_numpy()),
            "psf_maj_arcsec_quantiles": _quantiles(g["psf_maj"].to_numpy()),
            "dec_corr_quantiles": _quantiles(g["dec_corr"].to_numpy()),
        }
        if is_mid and "e_flux_scale" in g.columns:
            entry["e_flux_scale_quantiles"] = _quantiles(g["e_flux_scale"].to_numpy())
            entry["unique_sbids"] = int(g["sbid"].nunique())
        out[str(int(flag_val))] = entry
    return out


def run_tap_and_paf_analysis(d_base: dict | None = None) -> tuple[dict, dict]:
    """Execute complete TAP join, PAF telemetry, unscaled comparison, and time-domain tests.

    Returns (results_dict, shared_context) where shared_context passes clean10/parent10
    arrays and matched metadata to Part 2 (MeerKLASS / FIRST / selection readiness).
    """
    t0 = time.monotonic()
    if d_base is None:
        d_base = r168.load_full_outer_with_raw()

    # Load raw mid/high snapshots to preserve exact primary key id mapping
    raw_mid = pd.read_csv(r165.SOURCES["mid"][0])
    raw_high = pd.read_csv(r165.SOURCES["high"][0])
    tap_mid = pd.read_csv(TAP_MID_PATH)
    tap_high = pd.read_csv(TAP_HIGH_PATH)
    obs_mid1 = pd.read_csv(OBS_MID1_PATH)
    obs_high1 = pd.read_csv(OBS_HIGH1_PATH)
    obscore_high1 = pd.read_csv(OBSCORE_HIGH1_PATH)

    # 100% exact primary-key id join verification
    mid_joined = raw_mid.merge(
        tap_mid,
        on="id",
        how="left",
        suffixes=("_local", "_tap"),
        validate="one_to_one",
    )
    high_joined = raw_high.merge(
        tap_high,
        on="id",
        how="left",
        suffixes=("_local", "_tap"),
        validate="one_to_one",
    )
    if mid_joined["sbid"].isna().any():
        raise ValueError(f"Unmatched RACS-mid TAP ids: {int(mid_joined['sbid'].isna().sum())}")
    if high_joined["field_id"].isna().any():
        raise ValueError(f"Unmatched RACS-high TAP ids: {int(high_joined['field_id'].isna().sum())}")

    # Verify exact column agreement between local snapshots and TAP downloads
    mid_max_flux_diff = float(np.max(np.abs(mid_joined["total_flux_local"] - mid_joined["total_flux_tap"])))
    high_max_flux_diff = float(np.max(np.abs(high_joined["total_flux_local"] - high_joined["total_flux_tap"])))
    mid_flag_mismatch = int((mid_joined["flag_local"] != mid_joined["flag_tap"]).sum())
    high_flag_mismatch = int((high_joined["flag_local"] != high_joined["flag_tap"]).sum())
    if mid_max_flux_diff > 1e-8 or high_max_flux_diff > 1e-8 or mid_flag_mismatch != 0 or high_flag_mismatch != 0:
        raise ValueError("Local snapshot vs CASDA TAP photometry/flag disagreement!")

    # Clean canonical column names on joined tables
    for df in (mid_joined, high_joined):
        for c in ("ra", "dec_corr", "total_flux", "peak_flux", "flag"):
            df[c] = df[f"{c}_local"]

    # Join official raw observation table for RACS-mid1 by exact SBID
    obs_mid1 = obs_mid1.copy()
    obs_mid1["obs_mjd_utc"] = _iso_utc_series_to_mjd(obs_mid1["date_utc"])
    obs_mid1_by_sbid = obs_mid1.set_index("sbid")
    obs_mid1_field_counts = obs_mid1.groupby("field")["sbid"].nunique()

    mid_sbids_unique = np.sort(mid_joined["sbid"].astype(np.int64).unique())
    mid_sbid_in_obs = np.isin(mid_sbids_unique, obs_mid1["sbid"].to_numpy(dtype=np.int64))

    # Verify scan_start_mjd vs official date_utc (proving UTC MJD despite TAP unit='yr')
    mid_sbid_mjd = (
        mid_joined.groupby("sbid")[["scan_start_mjd", "scan_length"]]
        .median()
        .reset_index()
    )
    mid_sbid_check = mid_sbid_mjd.merge(obs_mid1, on="sbid", how="inner")
    mjd_vs_obs_diff_sec = np.abs(mid_sbid_check["scan_start_mjd"] - mid_sbid_check["obs_mjd_utc"]) * 86400.0

    # Official raw observation table for RACS-high1: separate 1-to-1 vs multi-SBID fields
    obs_high1 = obs_high1.copy()
    obs_high1["obs_mjd_utc"] = _iso_utc_series_to_mjd(obs_high1["date_utc"])
    high_field_sbid_counts = obs_high1.groupby("field")["sbid"].nunique()
    high_1to1_fields = set(high_field_sbid_counts[high_field_sbid_counts == 1].index)
    high_multi_fields = set(high_field_sbid_counts[high_field_sbid_counts > 1].index)
    obs_high1_1to1 = obs_high1.loc[obs_high1["field"].isin(high_1to1_fields)].set_index("field")

    # Cross-check obscore_high1 SBIDs against obs_high1
    obscore_sbids = (
        obscore_high1["obs_id"]
        .astype(str)
        .str.replace("ASKAP-", "", regex=False)
        .astype(np.int64)
        .unique()
    )
    obscore_sbid_overlap = int(np.isin(obs_high1["sbid"].to_numpy(dtype=np.int64), obscore_sbids).sum())

    # Load 36-antenna PAF telemetry and ambient weather (with AWST->UTC verification)
    telemetry = load_paf_and_ambient_telemetry(PAF_MID1_DIR)

    # Evaluate PAF & ambient temperatures for ALL mid1 SBIDs (exact scan_start_mjd & scan_length)
    mid_scan_eval = evaluate_telemetry_for_scans(
        telemetry,
        mid_sbid_mjd["scan_start_mjd"].to_numpy(dtype=np.float64),
        mid_sbid_mjd["scan_length"].to_numpy(dtype=np.float64),
    )
    mid_sbid_paf = pd.DataFrame(
        {
            "sbid": mid_sbid_mjd["sbid"].to_numpy(dtype=np.int64),
            "scan_start_mjd": mid_sbid_mjd["scan_start_mjd"].to_numpy(dtype=np.float64),
            "scan_length": mid_sbid_mjd["scan_length"].to_numpy(dtype=np.float64),
            **mid_scan_eval,
        }
    ).set_index("sbid")

    # Also evaluate PAF & ambient temperatures for ALL 1,584 RACS-high1 SBIDs (900s standard scan)
    high_scan_eval = evaluate_telemetry_for_scans(
        telemetry,
        obs_high1["obs_mjd_utc"].to_numpy(dtype=np.float64),
        np.full(len(obs_high1), 900.0, dtype=np.float64),
    )
    high_sbid_paf = pd.DataFrame(
        {
            "sbid": obs_high1["sbid"].to_numpy(dtype=np.int64),
            "field": obs_high1["field"].to_numpy(),
            "obs_mjd_utc": obs_high1["obs_mjd_utc"].to_numpy(dtype=np.float64),
            "raw_psf_maj_arcsec": obs_high1["psf_maj_arcsec"].to_numpy(dtype=np.float64),
            "raw_psf_min_arcsec": obs_high1["psf_min_arcsec"].to_numpy(dtype=np.float64),
            "raw_rms_ujy": obs_high1["rms_ujy"].to_numpy(dtype=np.float64),
            **high_scan_eval,
        }
    )

    # Rebuild exact R167/R168 filtered high/mid row index alignment
    high_filt = high_joined.loc[high_joined["flag"] != 2].reset_index(drop=True)
    mid_filt = mid_joined.loc[mid_joined["flag"] != 2].reset_index(drop=True)
    mid_flag2_df = mid_joined.loc[mid_joined["flag"] == 2].reset_index(drop=True)

    # Exact parent10 (25,860) and clean10 (25,697) masks matching R167/R168/R169
    radius = 10.0
    parent10 = d_base["good"] & (d_base["sep"]["low"] <= radius) & d_base["mutual"]["low"]
    p_idx = np.flatnonzero(parent10)
    if len(p_idx) != 25860:
        raise ValueError(f"Expected 25,860 parent10 anchors, got {len(p_idx)}")

    m_assoc = (
        (d_base["sep"]["mid"][p_idx] <= radius)
        & d_base["mutual"]["mid"][p_idx]
        & np.isfinite(d_base["flux"][p_idx, 1])
        & (d_base["flux"][p_idx, 1] > 0)
    )
    n_assoc = (
        (d_base["sep"]["nvss"][p_idx] <= radius)
        & d_base["mutual"]["nvss"][p_idx]
        & np.isfinite(d_base["flux"][p_idx, 3])
        & (d_base["flux"][p_idx, 3] > 0)
    )
    f_p = d_base["flux"][p_idx]
    r_p = d_base["ratio"][p_idx]
    clean10_in_parent = (
        m_assoc
        & n_assoc
        & np.all((r_p[:, [1, 3]] >= 0.8) & (r_p[:, [1, 3]] <= 1.3), axis=1)
        & (d_base["second"]["mid"][p_idx] > 30.0)
        & (d_base["second"]["nvss"][p_idx] > 30.0)
    )
    c_idx = p_idx[clean10_in_parent]
    if len(c_idx) != 25697:
        raise ValueError(f"Expected 25,697 clean10 sources, got {len(c_idx)}")

    # Exact 41 RACS-mid flag==2 candidates inside parent10
    cand_f2_in_parent = (
        (~m_assoc)
        & (d_base["sep_mid_flag2"][p_idx] <= radius)
        & np.isfinite(d_base["flux_mid_flag2"][p_idx])
        & (d_base["flux_mid_flag2"][p_idx] > 0)
    )
    if int(cand_f2_in_parent.sum()) != 41:
        raise ValueError(f"Expected 41 flag==2 candidates, got {int(cand_f2_in_parent.sum())}")

    # Find exact mid_flag2_df row index for each of the 41 candidates
    v_mf2 = r165.unit(mid_flag2_df["ra"].to_numpy(), mid_flag2_df["dec_corr"].to_numpy())
    _, ixf2_all = cKDTree(v_mf2).query(d_base["v"][p_idx[cand_f2_in_parent]], k=1, workers=1)
    cand41_mid_df = mid_flag2_df.iloc[ixf2_all].copy().reset_index(drop=True)
    cand41_mid_df["t_paf_mean"] = mid_sbid_paf.reindex(cand41_mid_df["sbid"].astype(np.int64))["t_paf_mean"].to_numpy()
    cand41_mid_df["raw_psf_maj_arcsec"] = obs_mid1_by_sbid.reindex(cand41_mid_df["sbid"].astype(np.int64))["psf_maj_arcsec"].to_numpy()
    cand41_mid_df["raw_rms_ujy"] = obs_mid1_by_sbid.reindex(cand41_mid_df["sbid"].astype(np.int64))["rms_ujy"].to_numpy()
    cand41_snr = cand41_mid_df["peak_flux"].to_numpy() / np.clip(cand41_mid_df["noise"].to_numpy(), 1e-9, None)
    cand41_ratio = cand41_mid_df["total_flux"].to_numpy() / cand41_mid_df["peak_flux"].to_numpy()

    # Compare against clean10 mid sources in [20, 30) deg declination
    mid_c = mid_filt.iloc[d_base["ix"]["mid"][c_idx]].reset_index(drop=True)
    high_c = high_filt.iloc[c_idx].reset_index(drop=True)
    c_north20 = (high_c["dec_corr"].to_numpy() >= 20.0) & (high_c["dec_corr"].to_numpy() < 30.0)
    n20_snr = mid_c.loc[c_north20, "peak_flux"].to_numpy() / np.clip(mid_c.loc[c_north20, "noise"].to_numpy(), 1e-9, None)
    n20_raw_psf = obs_mid1_by_sbid.reindex(mid_c.loc[c_north20, "sbid"].astype(np.int64))["psf_maj_arcsec"].to_numpy()
    n20_tpaf = mid_sbid_paf.reindex(mid_c.loc[c_north20, "sbid"].astype(np.int64))["t_paf_mean"].to_numpy()

    flag_profiles = {
        "raw_mid_by_flag": _profile_flag_table(mid_joined, is_mid=True),
        "raw_high_by_flag": _profile_flag_table(high_joined, is_mid=False),
        "parent10_41_mid_flag2_candidates": {
            "n": 41,
            "s_code_counts": {str(k): int(v) for k, v in cand41_mid_df["s_code"].value_counts(dropna=False).items()},
            "n_gaussians_gt1": int((cand41_mid_df["n_gaussians"] > 1).sum()),
            "unique_sbids": int(cand41_mid_df["sbid"].nunique()),
            "unique_fields": int(cand41_mid_df["field_id"].nunique()),
            "ratio_quantiles": _quantiles(cand41_ratio),
            "snr_peak_over_noise_quantiles": _quantiles(cand41_snr),
            "noise_mJy_quantiles": _quantiles(cand41_mid_df["noise"].to_numpy()),
            "tile_sep_deg_quantiles": _quantiles(cand41_mid_df["tile_sep"].to_numpy()),
            "e_flux_scale_quantiles": _quantiles(cand41_mid_df["e_flux_scale"].to_numpy()),
            "raw_obs_psf_maj_arcsec_quantiles": _quantiles(cand41_mid_df["raw_psf_maj_arcsec"].to_numpy()),
            "t_paf_mean_C_quantiles": _quantiles(cand41_mid_df["t_paf_mean"].to_numpy()),
            "dec_corr_quantiles": _quantiles(cand41_mid_df["dec_corr"].to_numpy()),
            "clean10_dec_20_to_30_reference": {
                "n": int(c_north20.sum()),
                "snr_peak_over_noise_quantiles": _quantiles(n20_snr),
                "noise_mJy_quantiles": _quantiles(mid_c.loc[c_north20, "noise"].to_numpy()),
                "tile_sep_deg_quantiles": _quantiles(mid_c.loc[c_north20, "tile_sep"].to_numpy()),
                "raw_obs_psf_maj_arcsec_quantiles": _quantiles(n20_raw_psf),
                "t_paf_mean_C_quantiles": _quantiles(n20_tpaf),
            },
        },
    }

    # Attach clean10 TAP + obs table + PAF + IQR metadata
    v_clean = d_base["v"][c_idx]
    ra_clean = high_c["ra"].to_numpy(dtype=np.float64)
    dec_clean = high_c["dec_corr"].to_numpy(dtype=np.float64)
    f_clean = d_base["flux"][c_idx]
    r_clean = d_base["ratio"][c_idx]
    X14 = r167.common_design(v_clean, f_clean, r_clean)
    Y5 = r167.contrasts(f_clean, r_clean)  # [mid_interp, nvss_interp, lin_tot, lin_peak, tot-peak]
    Y4 = Y5[:, :4]  # [r_M, r_N, y1_int, y1_peak]
    groups = hp.vec2pix(4, *v_clean.T)
    g_ids = np.unique(groups)
    step_vec = (dec_clean < r167.STEP_DEC).astype(np.float64)
    X_M3 = np.column_stack((X14, step_vec))

    # Baseline R167/R168 parity verification
    base_m1 = _cr1_summary(X14, Y4, groups, g_ids, [3])
    base_m3 = _cr1_summary(X_M3, Y4, groups, g_ids, [3, 14])
    if abs(base_m1["columns"]["3"]["coef"][2] - 0.018962349521) > 1e-8:
        raise ValueError(f"clean10 baseline parity failed: {base_m1['columns']['3']['coef'][2]}")

    # Mid1 TAP + obs-table + PAF arrays on clean10
    mid_sbid_c = mid_c["sbid"].to_numpy(dtype=np.int64)
    mid_paf_c = mid_sbid_paf.reindex(mid_sbid_c)
    mid_obs_c = obs_mid1_by_sbid.reindex(mid_sbid_c)

    t_paf_mid_mean = mid_paf_c["t_paf_mean"].to_numpy(dtype=np.float64)
    t_paf_mid_start = mid_paf_c["t_paf_start"].to_numpy(dtype=np.float64)
    n_ant_mid_mean = mid_paf_c["n_ant_mean"].to_numpy(dtype=np.int64)
    t_amb_mid = mid_paf_c["t_amb_start"].to_numpy(dtype=np.float64)
    hot_paf_mid = np.maximum(t_paf_mid_mean - HOT_HINGE_TEMP_C, 0.0)
    mjd_mid_c = mid_c["scan_start_mjd"].to_numpy(dtype=np.float64)
    tsep_mid_c = mid_c["tile_sep"].to_numpy(dtype=np.float64)
    noise_mid_c = mid_c["noise"].to_numpy(dtype=np.float64)
    raw_psf_maj_mid_c = mid_obs_c["psf_maj_arcsec"].to_numpy(dtype=np.float64)
    raw_psf_min_mid_c = mid_obs_c["psf_min_arcsec"].to_numpy(dtype=np.float64)
    raw_rms_mid_c = mid_obs_c["rms_ujy"].to_numpy(dtype=np.float64)

    # Sample RACS-mid1.iqr.hpx (NSIDE=1024, RING, Celestial, uJy/beam) at clean10 positions
    with fits.open(IQR_MID1_HPX_PATH, memmap=True) as hdul:
        iqr_map = np.asarray(hdul[1].data["I"], dtype=np.float64).ravel()
    pix1024 = hp.ang2pix(1024, ra_clean, dec_clean, nest=False, lonlat=True)
    iqr_mid_ujy = iqr_map[pix1024]
    iqr_valid = np.isfinite(iqr_mid_ujy) & (iqr_mid_ujy > 0) & (iqr_mid_ujy < 1e10)
    iqr_vs_noise_ratio = (iqr_mid_ujy[iqr_valid] / 1000.0) / np.clip(noise_mid_c[iqr_valid], 1e-9, None)

    # RACS-high1 TAP + unambiguous 1-to-1 obs-table + PAF arrays on clean10
    high_fld_c = high_c["field_id"].astype(str).to_numpy()
    high_is_1to1 = np.array([f in high_1to1_fields for f in high_fld_c], dtype=bool)
    high_is_multi = np.array([f in high_multi_fields for f in high_fld_c], dtype=bool)
    high_paf_1to1_by_fld = high_sbid_paf.loc[high_sbid_paf["field"].isin(high_1to1_fields)].set_index("field")
    high_paf_c = high_paf_1to1_by_fld.reindex(high_fld_c)

    t_paf_high_mean = high_paf_c["t_paf_mean"].to_numpy(dtype=np.float64)
    t_paf_high_start = high_paf_c["t_paf_start"].to_numpy(dtype=np.float64)
    n_ant_high_mean = np.nan_to_num(high_paf_c["n_ant_mean"].to_numpy(dtype=np.float64), nan=0.0).astype(np.int64)
    t_amb_high = high_paf_c["t_amb_start"].to_numpy(dtype=np.float64)
    mjd_high_c = high_paf_c["obs_mjd_utc"].to_numpy(dtype=np.float64)
    tsep_high_c = high_c["tile_sep"].to_numpy(dtype=np.float64)
    noise_high_c = high_c["noise"].to_numpy(dtype=np.float64)
    psf_maj_high_c = high_c["psf_maj"].to_numpy(dtype=np.float64)
    psf_min_high_c = high_c["psf_min"].to_numpy(dtype=np.float64)

    # ---- Part B: Curated 25" vs Unscaled RACS-mid1_noscale_srl.fits ----
    with fits.open(NOSCALE_MID1_PATH, memmap=True) as hdul:
        nd = hdul[1].data
        cdec_ns = np.asarray(nd["cDEC"], dtype=np.float64)
        # Keep broad declination band around [-40, +30] for exact >30" isolation
        band_ns = np.isfinite(cdec_ns) & (cdec_ns >= -42.0) & (cdec_ns <= 35.0)
        ra_ns = np.asarray(nd["RA"][band_ns], dtype=np.float64)
        dec_ns = cdec_ns[band_ns]
        # Convert Jy -> mJy strictly in memory (raw FITS untouched)
        st_ns_mjy = np.asarray(nd["Total_flux"][band_ns], dtype=np.float64) * 1000.0
        sp_ns_mjy = np.asarray(nd["Peak_flux"][band_ns], dtype=np.float64) * 1000.0
        rms_ns_mjy = np.asarray(nd["Isl_rms"][band_ns], dtype=np.float64) * 1000.0
        sbid_ns = np.asarray(nd["SBID"][band_ns], dtype=np.int64)
        alt_ns = np.asarray(nd["ALT"][band_ns], dtype=np.float64)
        az_ns = np.asarray(nd["AZ"][band_ns], dtype=np.float64)
        tsep_ns = np.asarray(nd["Tile_centre_sep"][band_ns], dtype=np.float64)
        psfmaj_ns = np.asarray(nd["PSF_Maj"][band_ns], dtype=np.float64)
        psfmin_ns = np.asarray(nd["PSF_Min"][band_ns], dtype=np.float64)
        flag_ns = np.asarray(nd["Flag"][band_ns], dtype=np.int64)
        scode_ns = np.asarray(nd["S_Code"][band_ns], dtype="U1")

    v_ns = r165.unit(ra_ns, dec_ns)
    ix_ns, sep_ns, second_ns, mut_ns = r165.reciprocal_match(v_clean, v_ns)
    ns_matched = (
        (sep_ns <= 10.0)
        & mut_ns
        & np.isfinite(st_ns_mjy[ix_ns])
        & (st_ns_mjy[ix_ns] > 0)
        & np.isfinite(sp_ns_mjy[ix_ns])
        & (sp_ns_mjy[ix_ns] > 0)
    )
    ns_same_sbid = ns_matched & (sbid_ns[ix_ns] == mid_sbid_c)
    ns_compact = (
        ns_matched
        & (second_ns > 30.0)
        & (flag_ns[ix_ns] == 0)
        & (scode_ns[ix_ns] == "S")
        & ((st_ns_mjy[ix_ns] / sp_ns_mjy[ix_ns]) >= 0.8)
        & ((st_ns_mjy[ix_ns] / sp_ns_mjy[ix_ns]) <= 1.3)
    )
    ns_compact_same_sbid = ns_compact & ns_same_sbid

    # Check whether RACS-mid1_noscale_srl.fits is deduplicated (distinct-SBID pairs within 5" for >=50 mJy)
    bright_ns = (st_ns_mjy >= 50.0) & np.isfinite(st_ns_mjy)
    chord_5_ns = 2.0 * np.sin(np.deg2rad(5.0 / 3600.0) / 2.0)
    ns_pairs_raw = cKDTree(v_ns[bright_ns]).query_pairs(r=chord_5_ns, output_type="ndarray")
    if len(ns_pairs_raw) > 0:
        sbid_b_ns = sbid_ns[bright_ns]
        noscale_distinct_sbid_pairs_5arcsec = int((sbid_b_ns[ns_pairs_raw[:, 0]] != sbid_b_ns[ns_pairs_raw[:, 1]]).sum())
    else:
        noscale_distinct_sbid_pairs_5arcsec = 0

    # Compute curated-minus-unscaled log-flux scaling and unscaled contrasts
    s_m_unsc = st_ns_mjy[ix_ns]
    p_m_unsc = sp_ns_mjy[ix_ns]
    alt_clean = np.where(ns_matched, alt_ns[ix_ns], np.nan)
    az_clean = np.where(ns_matched, az_ns[ix_ns], np.nan)
    dlog_cur_minus_unsc = np.where(ns_matched, np.log(f_clean[:, 1] / np.clip(s_m_unsc, 1e-9, None)), np.nan)
    dlog_peak_cur_minus_unsc = np.where(ns_matched, np.log(d_base["peak"][c_idx, 1] / np.clip(p_m_unsc, 1e-9, None)), np.nan)

    # Unscaled contrasts on ns_matched and ns_compact
    f_unsc = f_clean.copy()
    f_unsc[:, 1] = np.where(ns_matched, s_m_unsc, np.nan)
    r_unsc = r_clean.copy()
    r_unsc[:, 1] = np.where(ns_matched, s_m_unsc / np.clip(p_m_unsc, 1e-9, None), np.nan)
    Y5_unsc = np.full_like(Y5, np.nan)
    Y5_unsc[ns_matched] = r167.contrasts(f_unsc[ns_matched], r_unsc[ns_matched])
    Y4_unsc = Y5_unsc[:, :4]

    # Declination profile (10-deg bins) of curated vs unscaled r_M, dlog_cur_minus_unsc, T_PAF, ALT
    dec_edges = [-40.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0]
    dec_profile_rows = []
    for lo, hi in zip(dec_edges[:-1], dec_edges[1:]):
        m_bin = (dec_clean >= lo) & (dec_clean < hi if hi < 30.0 else dec_clean <= hi)
        m_ns_b = m_bin & ns_matched
        m_cmp_b = m_bin & ns_compact_same_sbid
        dec_profile_rows.append(
            {
                "dec_lo": lo,
                "dec_hi": hi,
                "n_clean10": int(m_bin.sum()),
                "n_noscale_matched": int(m_ns_b.sum()),
                "n_noscale_compact_same_sbid": int(m_cmp_b.sum()),
                "mean_rM_curated": float(np.mean(Y4[m_ns_b, 0])),
                "mean_rM_unscaled": float(np.mean(Y4_unsc[m_ns_b, 0])),
                "mean_rN": float(np.mean(Y4[m_ns_b, 1])),
                "mean_y1_curated": float(np.mean(Y4[m_ns_b, 2])),
                "mean_y1_unscaled": float(np.mean(Y4_unsc[m_ns_b, 2])),
                "mean_dlog_cur_minus_unsc_all": float(np.mean(dlog_cur_minus_unsc[m_ns_b])),
                "median_dlog_cur_minus_unsc_all": float(np.median(dlog_cur_minus_unsc[m_ns_b])),
                "mean_dlog_cur_minus_unsc_compact_same_sbid": float(np.mean(dlog_cur_minus_unsc[m_cmp_b])) if m_cmp_b.any() else None,
                "mean_t_paf_mid_C": float(np.nanmean(t_paf_mid_mean[m_bin])),
                "median_t_paf_mid_C": float(np.nanmedian(t_paf_mid_mean[m_bin])),
                "frac_t_paf_gt_25C": float(np.nanmean(t_paf_mid_mean[m_bin] > 25.0)),
                "mean_t_amb_mid_C": float(np.nanmean(t_amb_mid[m_bin])),
                "mean_alt_deg": float(np.nanmean(alt_clean[m_ns_b])),
                "median_raw_psf_maj_mid_arcsec": float(np.nanmedian(raw_psf_maj_mid_c[m_bin])),
                "median_noise_mid_mJy": float(np.nanmedian(noise_mid_c[m_bin])),
                "median_mjd_mid": float(np.nanmedian(mjd_mid_c[m_bin])),
            }
        )

    # CR1 M1 and M3 fits on unscaled RACS-mid1 (all matched & compact same-SBID)
    def _fit_m1_m3(mask_sub: np.ndarray, Y_mat: np.ndarray) -> dict:
        g_s = groups[mask_sub]
        u_s = np.unique(g_s)
        X1_s = X14[mask_sub]
        X3_s = X_M3[mask_sub]
        m1 = _cr1_summary(X1_s, Y_mat[mask_sub], g_s, u_s, [3])
        m3 = _cr1_summary(X3_s, Y_mat[mask_sub], g_s, u_s, [3, 14])
        return {"n": int(mask_sub.sum()), "blocks": int(len(u_s)), "M1": m1, "M3": m3}

    noscale_fits = {
        "outcomes": ["mid_interp", "nvss_interp", "linear_total", "linear_peak"],
        "curated_all_clean10": _fit_m1_m3(np.ones(len(c_idx), dtype=bool), Y4),
        "curated_on_noscale_matched": _fit_m1_m3(ns_matched, Y4),
        "unscaled_on_noscale_matched": _fit_m1_m3(ns_matched, Y4_unsc),
        "curated_on_noscale_compact_same_sbid": _fit_m1_m3(ns_compact_same_sbid, Y4),
        "unscaled_on_noscale_compact_same_sbid": _fit_m1_m3(ns_compact_same_sbid, Y4_unsc),
        "dlog_cur_minus_unsc_on_noscale_matched": _fit_m1_m3(ns_matched, dlog_cur_minus_unsc[:, None]),
        "dlog_cur_minus_unsc_on_compact_same_sbid": _fit_m1_m3(ns_compact_same_sbid, dlog_cur_minus_unsc[:, None]),
    }

    # Direct thermal slope tests: partial d(Y)/d(T_PAF) and d(Y)/d(hot_T_PAF) in deg C^-1
    def _thermal_slope_suite(
        mask_sub: np.ndarray,
        Y_mat: np.ndarray,
        outcome_names: list[str],
        t_vec: np.ndarray | None = None,
    ) -> dict:
        t_use = t_paf_mid_mean if t_vec is None else t_vec
        h_use = np.maximum(t_use - HOT_HINGE_TEMP_C, 0.0)
        ok = mask_sub & np.isfinite(t_use) & np.all(np.isfinite(Y_mat), axis=1)
        g_s = groups[ok]
        u_s = np.unique(g_s)
        t_c = t_use[ok] - 25.0
        h_c = h_use[ok]
        # Unconditional linear & hot-hinge (with intercept)
        lin_unc = _cr1_summary(np.column_stack((np.ones(ok.sum()), t_c)), Y_mat[ok], g_s, u_s, [1])
        hot_unc = _cr1_summary(np.column_stack((np.ones(ok.sum()), h_c)), Y_mat[ok], g_s, u_s, [1])
        # Controlling for full X14 (smooth dipole+quadrupole+outer controls)
        lin_x14 = _cr1_summary(np.column_stack((X14[ok], t_c)), Y_mat[ok], g_s, u_s, [3, 14])
        hot_x14 = _cr1_summary(np.column_stack((X14[ok], h_c)), Y_mat[ok], g_s, u_s, [3, 14])
        # Controlling for X14 + -10 deg step
        lin_m3 = _cr1_summary(np.column_stack((X_M3[ok], t_c)), Y_mat[ok], g_s, u_s, [3, 14, 15])
        hot_m3 = _cr1_summary(np.column_stack((X_M3[ok], h_c)), Y_mat[ok], g_s, u_s, [3, 14, 15])
        # Within-10deg declination bin fixed effects (pure within-dec-band thermal slope)
        dec_b = np.digitize(dec_clean[ok], [-30, -20, -10, 0, 10, 20])
        dummies = np.column_stack([(dec_b == k).astype(np.float64) for k in range(7)])
        lin_decfe = _cr1_summary(np.column_stack((dummies, t_c)), Y_mat[ok], g_s, u_s, [7])
        hot_decfe = _cr1_summary(np.column_stack((dummies, h_c)), Y_mat[ok], g_s, u_s, [7])
        return {
            "n": int(ok.sum()),
            "blocks": int(len(u_s)),
            "outcomes": outcome_names,
            "units_slope": "delta_ln_S_per_degC",
            "unconditional_linear_Tpaf": lin_unc["columns"]["1"],
            "unconditional_hot_hinge_gt25C": hot_unc["columns"]["1"],
            "within_10deg_dec_FE_linear_Tpaf": lin_decfe["columns"]["7"],
            "within_10deg_dec_FE_hot_hinge_gt25C": hot_decfe["columns"]["7"],
            "M1_plus_linear_Tpaf": {"z": lin_x14["columns"]["3"], "slope_Tpaf": lin_x14["columns"]["14"]},
            "M1_plus_hot_hinge_gt25C": {"z": hot_x14["columns"]["3"], "slope_hot_Tpaf": hot_x14["columns"]["14"]},
            "M3_plus_linear_Tpaf": {
                "z": lin_m3["columns"]["3"],
                "step": lin_m3["columns"]["14"],
                "slope_Tpaf": lin_m3["columns"]["15"],
            },
            "M3_plus_hot_hinge_gt25C": {
                "z": hot_m3["columns"]["3"],
                "step": hot_m3["columns"]["14"],
                "slope_hot_Tpaf": hot_m3["columns"]["15"],
            },
        }

    thermal_slopes = {
        "curated_Y4_all_clean10": _thermal_slope_suite(
            np.ones(len(c_idx), dtype=bool), Y4, ["r_M_cur", "r_N", "y1_int_cur", "y1_peak_cur"]
        ),
        "unscaled_Y4_on_noscale_matched": _thermal_slope_suite(
            ns_matched, Y4_unsc, ["r_M_unsc", "r_N", "y1_int_unsc", "y1_peak_unsc"]
        ),
        "unscaled_Y4_on_compact_same_sbid": _thermal_slope_suite(
            ns_compact_same_sbid, Y4_unsc, ["r_M_unsc", "r_N", "y1_int_unsc", "y1_peak_unsc"]
        ),
        "curated_minus_unscaled_logflux": _thermal_slope_suite(
            ns_compact_same_sbid,
            np.column_stack((dlog_cur_minus_unsc, dlog_peak_cur_minus_unsc)),
            ["dlog_total_cur_minus_unsc", "dlog_peak_cur_minus_unsc"],
        ),
        "high1_1to1_Y4_vs_Tpaf_high": _thermal_slope_suite(
            high_is_1to1,
            Y4,
            ["r_M_cur", "r_N", "y1_int_cur", "y1_peak_cur"],
            t_vec=t_paf_high_mean,
        ),
    }

    # ---- Part C: Full ASKAP + NVSS Pure Observation-Metadata Covariate Adjustments ----
    # Load NVSS CATALOG.FIT pure observing metadata (exact R168 definition)
    with fits.open(r168.LOCAL_METADATA_SOURCES["nvss_catalog_fit"], memmap=True) as hdul:
        tab_nv = hdul[1].data
        v_nvfit = r165.unit(
            np.asarray(tab_nv["RA(2000)"], dtype=np.float64),
            np.asarray(tab_nv["DEC(2000)"], dtype=np.float64),
        )
        _, ix_nvfit = cKDTree(v_nvfit).query(v_clean, k=1, workers=1)
        nv_log_rms = np.log(np.clip(np.asarray(tab_nv["I RMS"], dtype=np.float64)[ix_nvfit], 1e-6, None))
        nv_jd = np.asarray(tab_nv["JD PROCESSED"], dtype=np.float64)[ix_nvfit]
        nv_edge = np.hypot(
            np.asarray(tab_nv["CENTER X"], dtype=np.float64)[ix_nvfit] - 512.0,
            np.asarray(tab_nv["CENTER Y"], dtype=np.float64)[ix_nvfit] - 512.0,
        )

    def _run_cov_spec(name: str, mask_sub: np.ndarray, cov_cols: list[np.ndarray], cov_names: list[str]) -> dict:
        cov_raw = np.column_stack(cov_cols)
        ok = mask_sub & np.all(np.isfinite(cov_raw), axis=1)
        cov_std = _standardise(cov_raw[ok])
        g_s = groups[ok]
        u_s = np.unique(g_s)
        m1_base = _cr1_summary(X14[ok], Y4[ok], g_s, u_s, [3])
        m3_base = _cr1_summary(X_M3[ok], Y4[ok], g_s, u_s, [3, 14])
        m1_adj = _cr1_summary(np.column_stack((X14[ok], cov_std)), Y4[ok], g_s, u_s, [3])
        m3_adj = _cr1_summary(np.column_stack((X_M3[ok], cov_std)), Y4[ok], g_s, u_s, [3, 14])
        return {
            "spec": name,
            "n": int(ok.sum()),
            "blocks": int(len(u_s)),
            "covariates": cov_names,
            "outcomes": ["mid_interp", "nvss_interp", "linear_total", "linear_peak"],
            "M1_unadjusted": m1_base["columns"]["3"],
            "M1_adjusted": m1_adj["columns"]["3"],
            "M3_unadjusted": {"z": m3_base["columns"]["3"], "step": m3_base["columns"]["14"]},
            "M3_adjusted": {"z": m3_adj["columns"]["3"], "step": m3_adj["columns"]["14"]},
            "M1_gram_condition": m1_adj["gram_condition"],
            "M3_gram_condition": m3_adj["gram_condition"],
        }

    log_noise_mid = np.log(np.clip(noise_mid_c, 1e-6, None))
    log_iqr_mid = np.where(iqr_valid, np.log(iqr_mid_ujy), np.nan)
    log_raw_psf_area_mid = np.log(np.clip(raw_psf_maj_mid_c * raw_psf_min_mid_c, 1.0, None))
    log_noise_high = np.log(np.clip(noise_high_c, 1e-6, None))
    log_psf_area_high = np.log(np.clip(psf_maj_high_c * psf_min_high_c, 1.0, None))
    hot_paf_high = np.maximum(t_paf_high_mean - HOT_HINGE_TEMP_C, 0.0)

    metadata_adjustments = {
        "mid1_paf_only": _run_cov_spec(
            "mid1_paf_only",
            np.ones(len(c_idx), dtype=bool),
            [t_paf_mid_mean, hot_paf_mid, t_amb_mid],
            ["t_paf_mid_mean", "hot_paf_mid_gt25", "t_amb_mid"],
        ),
        "mid1_noncollinear_tap_paf_iqr": _run_cov_spec(
            "mid1_noncollinear_tap_paf_iqr",
            np.ones(len(c_idx), dtype=bool),
            [t_paf_mid_mean, hot_paf_mid, t_amb_mid, tsep_mid_c, log_noise_mid, log_iqr_mid, mjd_mid_c],
            [
                "t_paf_mid_mean",
                "hot_paf_mid_gt25",
                "t_amb_mid",
                "tile_sep_mid",
                "log_noise_mid",
                "log_iqr_hpx_mid",
                "scan_start_mjd_mid",
            ],
        ),
        "mid1_tap_paf_iqr_full": _run_cov_spec(
            "mid1_tap_paf_iqr_full",
            np.ones(len(c_idx), dtype=bool),
            [t_paf_mid_mean, hot_paf_mid, t_amb_mid, tsep_mid_c, log_noise_mid, log_iqr_mid, mjd_mid_c, log_raw_psf_area_mid],
            [
                "t_paf_mid_mean",
                "hot_paf_mid_gt25",
                "t_amb_mid",
                "tile_sep_mid",
                "log_noise_mid",
                "log_iqr_hpx_mid",
                "scan_start_mjd_mid",
                "log_raw_psf_area_mid",
            ],
        ),
        "mid1_tap_paf_iqr_plus_alt": _run_cov_spec(
            "mid1_tap_paf_iqr_plus_alt",
            ns_matched,
            [t_paf_mid_mean, hot_paf_mid, t_amb_mid, tsep_mid_c, log_noise_mid, log_iqr_mid, mjd_mid_c, log_raw_psf_area_mid, alt_clean],
            [
                "t_paf_mid_mean",
                "hot_paf_mid_gt25",
                "t_amb_mid",
                "tile_sep_mid",
                "log_noise_mid",
                "log_iqr_hpx_mid",
                "scan_start_mjd_mid",
                "log_raw_psf_area_mid",
                "alt_mid_deg",
            ],
        ),
        "high1_tap_mosaic_all": _run_cov_spec(
            "high1_tap_mosaic_all",
            np.ones(len(c_idx), dtype=bool),
            [tsep_high_c, log_noise_high, log_psf_area_high],
            ["tile_sep_high", "log_noise_high", "log_psf_area_high"],
        ),
        "high1_unambiguous_1to1_with_paf": _run_cov_spec(
            "high1_unambiguous_1to1_with_paf",
            high_is_1to1,
            [tsep_high_c, log_noise_high, log_psf_area_high, t_paf_high_mean, hot_paf_high, t_amb_high, mjd_high_c],
            [
                "tile_sep_high",
                "log_noise_high",
                "log_psf_area_high",
                "t_paf_high_mean",
                "hot_paf_high_gt25",
                "t_amb_high",
                "obs_mjd_high",
            ],
        ),
        "joint_noncollinear_mid_high_nvss": _run_cov_spec(
            "joint_noncollinear_mid_high_nvss",
            np.ones(len(c_idx), dtype=bool),
            [
                t_paf_mid_mean,
                hot_paf_mid,
                t_amb_mid,
                tsep_mid_c,
                log_noise_mid,
                log_iqr_mid,
                mjd_mid_c,
                tsep_high_c,
                log_noise_high,
                nv_log_rms,
                nv_jd,
                nv_edge,
            ],
            [
                "t_paf_mid_mean",
                "hot_paf_mid_gt25",
                "t_amb_mid",
                "tile_sep_mid",
                "log_noise_mid",
                "log_iqr_hpx_mid",
                "scan_start_mjd_mid",
                "tile_sep_high",
                "log_noise_high",
                "nvss_log_i_rms",
                "nvss_jd_processed",
                "nvss_mosaic_edge_pix",
            ],
        ),
        "joint_mid1_high1_nvss_pure_meta": _run_cov_spec(
            "joint_mid1_high1_nvss_pure_meta",
            np.ones(len(c_idx), dtype=bool),
            [
                t_paf_mid_mean,
                hot_paf_mid,
                t_amb_mid,
                tsep_mid_c,
                log_noise_mid,
                log_iqr_mid,
                mjd_mid_c,
                log_raw_psf_area_mid,
                tsep_high_c,
                log_noise_high,
                log_psf_area_high,
                nv_log_rms,
                nv_jd,
                nv_edge,
            ],
            [
                "t_paf_mid_mean",
                "hot_paf_mid_gt25",
                "t_amb_mid",
                "tile_sep_mid",
                "log_noise_mid",
                "log_iqr_hpx_mid",
                "scan_start_mjd_mid",
                "log_raw_psf_area_mid",
                "tile_sep_high",
                "log_noise_high",
                "log_psf_area_high",
                "nvss_log_i_rms",
                "nvss_jd_processed",
                "nvss_mosaic_edge_pix",
            ],
        ),
    }

    # Explicit schedule-declination collinearity / confounding matrix
    confounding_matrix = _collinearity_report(
        [
            "n_z",
            "step_dec_lt_m10",
            "t_paf_mid_mean",
            "hot_paf_mid_gt25",
            "t_amb_mid",
            "scan_start_mjd_mid",
            "alt_mid_deg",
            "log_raw_psf_area_mid",
            "log_noise_mid",
            "tile_sep_mid",
        ],
        [
            v_clean[:, 2],
            step_vec,
            t_paf_mid_mean,
            hot_paf_mid,
            t_amb_mid,
            mjd_mid_c,
            alt_clean,
            log_raw_psf_area_mid,
            log_noise_mid,
            tsep_mid_c,
        ],
    )

    # ---- Part D: Same-Source Multi-Epoch Duplicate Tile Test (RACS-mid_time_domain_sources.fits) ----
    td_result = _audit_time_domain_duplicates(
        telemetry=telemetry,
        v_clean=v_clean,
        dec_clean=dec_clean,
        f_clean_mid=f_clean[:, 1],
        mid_sbid_c=mid_sbid_c,
        s_m_unsc=s_m_unsc,
        ns_matched=ns_matched,
        ns_same_sbid=ns_same_sbid,
        X14=X14,
        X_M3=X_M3,
        groups=groups,
        t_paf_mid_mean=t_paf_mid_mean,
    )

    # Summary of TAP & PAF coverage
    south_c = dec_clean < r167.STEP_DEC
    north_c = ~south_c
    tap_and_paf_summary = {
        "racs_mid_25arcsec_tap": {
            "local_rows": int(len(raw_mid)),
            "exact_id_matched_rows": int(len(mid_joined)),
            "max_abs_total_flux_diff_mJy": mid_max_flux_diff,
            "flag_mismatches": mid_flag_mismatch,
            "unique_sbids_in_snapshot": int(len(mid_sbids_unique)),
            "sbids_in_official_obs_table": int(mid_sbid_in_obs.sum()),
            "scan_start_mjd_vs_obs_date_utc_diff_sec_quantiles": _quantiles(mjd_vs_obs_diff_sec),
            "proves_scan_start_mjd_is_utc_mjd_despite_unit_yr": bool(np.max(mjd_vs_obs_diff_sec) < 120.0),
            "official_obs_table_multi_sbid_fields": int((obs_mid1_field_counts > 1).sum()),
            "clean10_unique_sbids": int(len(np.unique(mid_sbid_c))),
            "clean10_paf_valid_rows": int(np.isfinite(t_paf_mid_mean).sum()),
            "clean10_paf_n_ant_quantiles": _quantiles(n_ant_mid_mean),
            "clean10_paf_scan_mean_minus_start_abs_C_quantiles": _quantiles(np.abs(t_paf_mid_mean - t_paf_mid_start)),
            "clean10_t_paf_south_vs_north_C": {
                "south_mean": float(np.nanmean(t_paf_mid_mean[south_c])),
                "south_median": float(np.nanmedian(t_paf_mid_mean[south_c])),
                "north_mean": float(np.nanmean(t_paf_mid_mean[north_c])),
                "north_median": float(np.nanmedian(t_paf_mid_mean[north_c])),
                "south_frac_gt_25C": float(np.nanmean(t_paf_mid_mean[south_c] > 25.0)),
                "north_frac_gt_25C": float(np.nanmean(t_paf_mid_mean[north_c] > 25.0)),
            },
            "iqr_hpx_clean10_valid_rows": int(iqr_valid.sum()),
            "iqr_hpx_to_tap_noise_ratio_quantiles": _quantiles(iqr_vs_noise_ratio),
            "iqr_hpx_vs_tap_noise_log_corr": float(
                np.corrcoef(np.log(iqr_mid_ujy[iqr_valid]), np.log(noise_mid_c[iqr_valid]))[0, 1]
            ),
        },
        "racs_high_tap_and_obs": {
            "local_rows": int(len(raw_high)),
            "exact_id_matched_rows": int(len(high_joined)),
            "max_abs_total_flux_diff_mJy": high_max_flux_diff,
            "flag_mismatches": high_flag_mismatch,
            "official_obs_table_rows": int(len(obs_high1)),
            "official_obs_table_unique_fields": int(len(high_field_sbid_counts)),
            "official_obs_table_1to1_fields": int(len(high_1to1_fields)),
            "official_obs_table_multi_sbid_fields": int(len(high_multi_fields)),
            "obscore_matching_obs_table_sbids": obscore_sbid_overlap,
            "all_high1_sbids_paf_valid": int(np.isfinite(high_sbid_paf["t_paf_mean"]).sum()),
            "all_high1_sbids_paf_n_ant_quantiles": _quantiles(high_sbid_paf["n_ant_mean"].to_numpy()),
            "clean10_unambiguous_1to1_rows": int(high_is_1to1.sum()),
            "clean10_reobserved_multi_sbid_rows": int(high_is_multi.sum()),
            "clean10_1to1_paf_valid_rows": int((high_is_1to1 & np.isfinite(t_paf_high_mean)).sum()),
            "clean10_1to1_t_paf_south_vs_north_C": {
                "south_mean": float(np.nanmean(t_paf_high_mean[high_is_1to1 & south_c])),
                "south_median": float(np.nanmedian(t_paf_high_mean[high_is_1to1 & south_c])),
                "north_mean": float(np.nanmean(t_paf_high_mean[high_is_1to1 & north_c])),
                "north_median": float(np.nanmedian(t_paf_high_mean[high_is_1to1 & north_c])),
            },
        },
        "paf_telemetry_meta": telemetry["meta"],
    }

    noscale_summary = {
        "noscale_source_path": str(NOSCALE_MID1_PATH),
        "noscale_band_rows_loaded": int(len(ra_ns)),
        "noscale_bright50_distinct_sbid_pairs_within_5arcsec": noscale_distinct_sbid_pairs_5arcsec,
        "clean10_reciprocal_10arcsec_matched": int(ns_matched.sum()),
        "clean10_same_sbid_matched": int(ns_same_sbid.sum()),
        "clean10_compact_isolated_same_sbid": int(ns_compact_same_sbid.sum()),
        "noscale_flag_counts_on_matched": {
            str(int(k)): int(v)
            for k, v in zip(*np.unique(flag_ns[ix_ns[ns_matched]], return_counts=True))
        },
        "dlog_curated_minus_unscaled_all_quantiles": _quantiles(dlog_cur_minus_unsc[ns_matched]),
        "dlog_curated_minus_unscaled_compact_same_sbid_quantiles": _quantiles(
            dlog_cur_minus_unsc[ns_compact_same_sbid]
        ),
        "dlog_curated_minus_unscaled_south_vs_north_compact_same_sbid": {
            "south_mean": float(np.mean(dlog_cur_minus_unsc[ns_compact_same_sbid & south_c])),
            "south_median": float(np.median(dlog_cur_minus_unsc[ns_compact_same_sbid & south_c])),
            "north_mean": float(np.mean(dlog_cur_minus_unsc[ns_compact_same_sbid & north_c])),
            "north_median": float(np.median(dlog_cur_minus_unsc[ns_compact_same_sbid & north_c])),
        },
        "declination_profile_10deg": dec_profile_rows,
        "cr1_fits": noscale_fits,
    }

    result = {
        "tap_and_paf_summary": tap_and_paf_summary,
        "flag_profiles": flag_profiles,
        "curated_vs_unscaled_mid1": noscale_summary,
        "thermal_slope_tests": thermal_slopes,
        "metadata_adjustments": metadata_adjustments,
        "schedule_declination_confounding": confounding_matrix,
        "time_domain_duplicate_tile_test": td_result,
        "elapsed_seconds": float(time.monotonic() - t0),
    }

    shared = {
        "d_base": d_base,
        "p_idx": p_idx,
        "c_idx": c_idx,
        "m_assoc": m_assoc,
        "n_assoc": n_assoc,
        "cand_f2_in_parent": cand_f2_in_parent,
        "clean10_in_parent": clean10_in_parent,
        "v_clean": v_clean,
        "ra_clean": ra_clean,
        "dec_clean": dec_clean,
        "f_clean": f_clean,
        "r_clean": r_clean,
        "X14": X14,
        "Y4": Y4,
        "Y4_unsc": Y4_unsc,
        "ns_matched": ns_matched,
        "s_m_unsc": s_m_unsc,
        "t_paf_mid_mean": t_paf_mid_mean,
        "high_filt": high_filt,
    }
    return result, shared


def _audit_time_domain_duplicates(
    telemetry: dict,
    v_clean: np.ndarray,
    dec_clean: np.ndarray,
    f_clean_mid: np.ndarray,
    mid_sbid_c: np.ndarray,
    s_m_unsc: np.ndarray,
    ns_matched: np.ndarray,
    ns_same_sbid: np.ndarray,
    X14: np.ndarray,
    X_M3: np.ndarray,
    groups: np.ndarray,
    t_paf_mid_mean: np.ndarray,
) -> dict:
    """Direct same-source multi-epoch duplicate-tile test from RACS-mid_time_domain_sources.fits,
    plus exact 2-term decomposition of curated-minus-unscaled flux scaling into
    (i) pure tile flux scaling [ln(S_td_scaled / S_noscale)] and
    (ii) 25-arcsec convolution/mosaic step [ln(S_curated_25 / S_td_scaled)].
    """
    t0 = time.monotonic()
    with fits.open(TIME_DOMAIN_MID_PATH, memmap=True) as hdul:
        td = hdul[1].data
        total_rows = len(td)
        st_all = np.asarray(td["Total_flux"], dtype=np.float64)  # already mJy
        sp_all = np.asarray(td["Peak_flux"], dtype=np.float64)
        dec_all = np.asarray(td["Dec_corr"], dtype=np.float64)
        flag_all = np.asarray(td["Flag"], dtype=np.int64)
        scode_all = np.asarray(td["S_Code"], dtype="U1")

        # Broad bright subset (>= 15 mJy in footprint, all S_Code) for exact 3-way same-SBID decomposition
        broad = (
            np.isfinite(st_all)
            & np.isfinite(dec_all)
            & (st_all >= 15.0)
            & (dec_all >= -40.0)
            & (dec_all <= 32.0)
            & (flag_all != 2)
        )
        ra_b = np.asarray(td["RA"][broad], dtype=np.float64)
        dec_b = dec_all[broad]
        st_b = st_all[broad]
        sbid_b = np.asarray(td["SBID"][broad], dtype=np.int64)

        # Keep bright compact sources (>= 20 mJy) across common footprint [-38, 30] for duplicate-tile test
        keep = (
            np.isfinite(st_all)
            & np.isfinite(sp_all)
            & np.isfinite(dec_all)
            & (st_all >= 20.0)
            & (sp_all > 0.0)
            & (dec_all >= -38.0)
            & (dec_all <= 30.0)
            & (flag_all != 2)
            & (scode_all == "S")
            & ((st_all / sp_all) >= 0.8)
            & ((st_all / sp_all) <= 1.3)
        )
        ra = np.asarray(td["RA"][keep], dtype=np.float64)
        dec = dec_all[keep]
        st = st_all[keep]
        sp = sp_all[keep]
        sbid = np.asarray(td["SBID"][keep], dtype=np.int64)
        mjd = np.asarray(td["Scan_start_MJD"][keep], dtype=np.float64)
        slen = np.asarray(td["Scan_length"][keep], dtype=np.float64)
        tsep = np.asarray(td["Tile_sep"][keep], dtype=np.float64)
        noise = np.asarray(td["Noise"][keep], dtype=np.float64)
        psfmaj = np.asarray(td["PSF_Maj"][keep], dtype=np.float64)
        psfmin = np.asarray(td["PSF_Min"][keep], dtype=np.float64)
        efscale = np.asarray(td["E_Flux_scale"][keep], dtype=np.float64)

    # Exact 3-way same-SBID pipeline decomposition:
    # ln(S_cur25 / S_noscale) == ln(S_td_scaled / S_noscale) + ln(S_cur25 / S_td_scaled)
    v_b = r165.unit(ra_b, dec_b)
    tree_b = cKDTree(v_b)
    # Query up to 6 nearest time-domain detections (to pick the exact matching SBID in overlap regions!)
    dd_b, ix_b = tree_b.query(v_clean, k=6, workers=1)
    sep_b = r165.arcsec(dd_b)
    matched_td_flux = np.full(len(v_clean), np.nan, dtype=np.float64)
    for k_col in range(6):
        need = np.isnan(matched_td_flux)
        hit = need & (sep_b[:, k_col] <= 5.0) & (sbid_b[ix_b[:, k_col]] == mid_sbid_c)
        if np.any(hit):
            matched_td_flux[hit] = st_b[ix_b[hit, k_col]]

    tri_ok = ns_same_sbid & np.isfinite(matched_td_flux) & (matched_td_flux > 0) & np.isfinite(t_paf_mid_mean)
    dlog_total_3w = np.log(f_clean_mid[tri_ok] / s_m_unsc[tri_ok])
    dlog_tile_scale_3w = np.log(matched_td_flux[tri_ok] / s_m_unsc[tri_ok])
    dlog_conv25_3w = np.log(f_clean_mid[tri_ok] / matched_td_flux[tri_ok])
    identity_err_3w = float(np.max(np.abs(dlog_total_3w - (dlog_tile_scale_3w + dlog_conv25_3w))))
    if identity_err_3w > 1e-13:
        raise ValueError(f"3-way decomposition identity error: {identity_err_3w}")

    Y_3w = np.column_stack((dlog_total_3w, dlog_tile_scale_3w, dlog_conv25_3w))
    g_3w = groups[tri_ok]
    u_3w = np.unique(g_3w)
    m1_3w = _cr1_summary(X14[tri_ok], Y_3w, g_3w, u_3w, [3])
    m3_3w = _cr1_summary(X_M3[tri_ok], Y_3w, g_3w, u_3w, [3, 14])
    dec_b3 = np.digitize(dec_clean[tri_ok], [-30, -20, -10, 0, 10, 20])
    dum_3w = np.column_stack([(dec_b3 == k).astype(np.float64) for k in range(7)])
    tpaf_3w = t_paf_mid_mean[tri_ok] - 25.0
    th_decfe_3w = _cr1_summary(np.column_stack((dum_3w, tpaf_3w)), Y_3w, g_3w, u_3w, [7])
    th_m1_3w = _cr1_summary(np.column_stack((X14[tri_ok], tpaf_3w)), Y_3w, g_3w, u_3w, [3, 14])
    del v_b, tree_b, ra_b, dec_b, st_b, sbid_b

    dec_bins_3w = []
    for lo, hi in zip([-40, -30, -20, -10, 0, 10, 20], [-30, -20, -10, 0, 10, 20, 30]):
        mb = (dec_clean[tri_ok] >= lo) & (dec_clean[tri_ok] < hi if hi < 30 else dec_clean[tri_ok] <= hi)
        dec_bins_3w.append(
            {
                "dec_lo": float(lo),
                "dec_hi": float(hi),
                "n": int(mb.sum()),
                "mean_total_cur_minus_unsc": float(np.mean(dlog_total_3w[mb])),
                "mean_tile_scaling_td_minus_unsc": float(np.mean(dlog_tile_scale_3w[mb])),
                "mean_conv25_cur_minus_td": float(np.mean(dlog_conv25_3w[mb])),
            }
        )

    pipeline_two_term_decomposition = {
        "n_same_sbid_triplets": int(tri_ok.sum()),
        "blocks": int(len(u_3w)),
        "exact_identity_max_abs_err": identity_err_3w,
        "outcomes": [
            "total_ln_cur25_over_noscale",
            "pure_tile_scaling_ln_td_over_noscale",
            "pure_25arcsec_conv_ln_cur25_over_td",
        ],
        "M1_z": m1_3w["columns"]["3"],
        "M3_z": m3_3w["columns"]["3"],
        "M3_step_dec_lt_m10": m3_3w["columns"]["14"],
        "thermal_slope_within_10deg_dec_FE": th_decfe_3w["columns"]["7"],
        "thermal_slope_M1_plus_Tpaf": th_m1_3w["columns"]["14"],
        "declination_bins_10deg": dec_bins_3w,
    }

    v_td = r165.unit(ra, dec)
    tree_td = cKDTree(v_td)
    dd_chk, ix_chk = tree_td.query(v_clean, k=1, workers=1)
    sep_chk = r165.arcsec(dd_chk)
    same_sbid_chk = (sep_chk <= 5.0) & (sbid[ix_chk] == mid_sbid_c) & ns_matched
    dlog_td_vs_cur = np.log(st[ix_chk[same_sbid_chk]] / f_clean_mid[same_sbid_chk])
    dlog_td_vs_unsc = np.log(st[ix_chk[same_sbid_chk]] / s_m_unsc[same_sbid_chk])
    flux_scale_check = {
        "n_clean10_same_sbid_5arcsec": int(same_sbid_chk.sum()),
        "dlog_td_over_curated_25arcsec_quantiles": _quantiles(dlog_td_vs_cur),
        "dlog_td_over_noscale_multires_quantiles": _quantiles(dlog_td_vs_unsc),
        "median_abs_dlog_td_vs_curated": float(np.median(np.abs(dlog_td_vs_cur))),
        "median_abs_dlog_td_vs_noscale": float(np.median(np.abs(dlog_td_vs_unsc))),
        "interpretation": (
            "RACS-mid_time_domain_sources.fits is multi-resolution tile-flux-scaled "
            "(closer to curated scale than unscaled noscale) if median_abs_dlog_td_vs_curated < median_abs_dlog_td_vs_noscale; "
            "compare directly with exact quantiles above."
        ),
    }

    # Evaluate PAF & ambient temperature per unique SBID in time-domain subset
    td_sbid_df = (
        pd.DataFrame({"sbid": sbid, "mjd": mjd, "slen": slen})
        .groupby("sbid", as_index=False)
        .median()
    )
    td_eval = evaluate_telemetry_for_scans(
        telemetry,
        td_sbid_df["mjd"].to_numpy(dtype=np.float64),
        td_sbid_df["slen"].to_numpy(dtype=np.float64),
    )
    sbid_to_tpaf = dict(zip(td_sbid_df["sbid"].to_numpy(dtype=np.int64), td_eval["t_paf_mean"]))
    sbid_to_nant = dict(zip(td_sbid_df["sbid"].to_numpy(dtype=np.int64), td_eval["n_ant_mean"]))
    sbid_to_tamb = dict(zip(td_sbid_df["sbid"].to_numpy(dtype=np.int64), td_eval["t_amb_start"]))

    tpaf_row = np.array([sbid_to_tpaf.get(int(s), np.nan) for s in sbid], dtype=np.float64)
    nant_row = np.array([sbid_to_nant.get(int(s), 0) for s in sbid], dtype=np.int64)
    tamb_row = np.array([sbid_to_tamb.get(int(s), np.nan) for s in sbid], dtype=np.float64)

    # Pair same-source observations within 5" having distinct SBIDs
    chord_5 = 2.0 * np.sin(np.deg2rad(5.0 / 3600.0) / 2.0)
    raw_pairs = tree_td.query_pairs(r=chord_5, output_type="ndarray")
    if len(raw_pairs) == 0:
        return {"total_rows": total_rows, "kept_rows": int(len(ra)), "pairs": 0}

    i0 = raw_pairs[:, 0]
    i1 = raw_pairs[:, 1]
    valid_pair = (
        (sbid[i0] != sbid[i1])
        & np.isfinite(tpaf_row[i0])
        & np.isfinite(tpaf_row[i1])
        & (nant_row[i0] >= 18)
        & (nant_row[i1] >= 18)
    )
    i0 = i0[valid_pair]
    i1 = i1[valid_pair]

    # Deterministic canonical orientation: SBID_high > SBID_low (verify exact sign invariance)
    swap = sbid[i0] < sbid[i1]
    a_idx = np.where(swap, i1, i0)
    b_idx = np.where(swap, i0, i1)

    def _fit_pairs(mask_p: np.ndarray, label: str) -> dict:
        ia = a_idx[mask_p]
        ib = b_idx[mask_p]
        if len(ia) < 30:
            return {"label": label, "n_pairs": int(len(ia)), "insufficient_pairs": True}

        dlog_st = np.log(st[ia] / st[ib])
        dlog_sp = np.log(sp[ia] / sp[ib])
        dt_paf = tpaf_row[ia] - tpaf_row[ib]
        dhot = np.maximum(tpaf_row[ia] - HOT_HINGE_TEMP_C, 0.0) - np.maximum(tpaf_row[ib] - HOT_HINGE_TEMP_C, 0.0)
        dt_amb = tamb_row[ia] - tamb_row[ib]
        dtsep = tsep[ia] - tsep[ib]
        dlpsf = np.log(psfmaj[ia] * psfmin[ia]) - np.log(psfmaj[ib] * psfmin[ib])
        dlnoise = np.log(np.clip(noise[ia], 1e-6, None)) - np.log(np.clip(noise[ib], 1e-6, None))
        dmjd = mjd[ia] - mjd[ib]

        # Cluster on NSIDE=4 sky blocks AND check SBID-pair clustering
        v_mid = 0.5 * (v_td[ia] + v_td[ib])
        v_mid /= np.linalg.norm(v_mid, axis=1, keepdims=True)
        grp_sky = hp.vec2pix(4, *v_mid.T)
        u_sky = np.unique(grp_sky)
        # SBID-pair cluster id
        sbid_pair_keys = sbid[ia].astype(np.int64) * 10_000_000 + sbid[ib].astype(np.int64)
        _, grp_sp = np.unique(sbid_pair_keys, return_inverse=True)
        u_sp = np.unique(grp_sp)

        Y_p = np.column_stack((dlog_st, dlog_sp))
        # Through-the-origin models (exact antisymmetry under pair swap (a,b) <-> (b,a))
        X_lin = dt_paf[:, None]
        X_hot = dhot[:, None]
        X_full = np.column_stack((dt_paf, dtsep, dlpsf, dlnoise, dmjd))
        X_hot_full = np.column_stack((dhot, dtsep, dlpsf, dlnoise, dmjd))

        # Exact pair-swap invariance check on X_lin
        c_fwd, _, _, _, _ = r168.cr1_fit(X_lin, Y_p, grp_sky, u_sky)
        c_rev, _, _, _, _ = r168.cr1_fit(-X_lin, -Y_p, grp_sky, u_sky)
        swap_err = float(np.max(np.abs(c_fwd - c_rev)))
        if swap_err > 1e-13:
            raise ValueError(f"Pair-swap invariance failed: {swap_err}")

        lin_sky = _cr1_summary(X_lin, Y_p, grp_sky, u_sky, [0])
        lin_sp = _cr1_summary(X_lin, Y_p, grp_sp, u_sp, [0])
        hot_sky = _cr1_summary(X_hot, Y_p, grp_sky, u_sky, [0])
        hot_sp = _cr1_summary(X_hot, Y_p, grp_sp, u_sp, [0])
        full_sky = _cr1_summary(X_full, Y_p, grp_sky, u_sky, [0, 1, 2, 3, 4])
        full_sp = _cr1_summary(X_full, Y_p, grp_sp, u_sp, [0, 1, 2, 3, 4])
        hfull_sky = _cr1_summary(X_hot_full, Y_p, grp_sky, u_sky, [0])
        hfull_sp = _cr1_summary(X_hot_full, Y_p, grp_sp, u_sp, [0])

        # Also check binned mean of dlog_st by |dt_paf| > 2 C oriented so T_a > T_b
        hotter_a = dt_paf > 0
        signed_dlog = np.where(hotter_a, dlog_st, -dlog_st)
        abs_dt = np.abs(dt_paf)
        big_dt = abs_dt >= 2.0

        return {
            "label": label,
            "n_pairs": int(len(ia)),
            "unique_sbid_pairs": int(len(u_sp)),
            "sky_blocks_nside4": int(len(u_sky)),
            "pair_swap_invariance_err": swap_err,
            "abs_dlog_total_quantiles": _quantiles(np.abs(dlog_st)),
            "abs_dt_paf_C_quantiles": _quantiles(abs_dt),
            "pairs_with_abs_dt_ge_2C": {
                "count": int(big_dt.sum()),
                "mean_dlog_hotter_minus_cooler": float(np.mean(signed_dlog[big_dt])) if big_dt.any() else None,
                "median_dlog_hotter_minus_cooler": float(np.median(signed_dlog[big_dt])) if big_dt.any() else None,
                "mean_abs_dt_C": float(np.mean(abs_dt[big_dt])) if big_dt.any() else None,
            },
            "outcomes": ["dlog_total_flux", "dlog_peak_flux"],
            "units_slope": "delta_ln_S_per_degC",
            "linear_dt_paf_only": {
                "coef": lin_sky["columns"]["0"]["coef"],
                "sd_cr1_sky": lin_sky["columns"]["0"]["sd_cr1"],
                "sd_cr1_sbid_pair": lin_sp["columns"]["0"]["sd_cr1"],
            },
            "hot_hinge_gt25C_only": {
                "coef": hot_sky["columns"]["0"]["coef"],
                "sd_cr1_sky": hot_sky["columns"]["0"]["sd_cr1"],
                "sd_cr1_sbid_pair": hot_sp["columns"]["0"]["sd_cr1"],
            },
            "linear_dt_paf_plus_tile_psf_noise_mjd": {
                "dt_paf_coef": full_sky["columns"]["0"]["coef"],
                "dt_paf_sd_cr1_sky": full_sky["columns"]["0"]["sd_cr1"],
                "dt_paf_sd_cr1_sbid_pair": full_sp["columns"]["0"]["sd_cr1"],
                "dt_sep_coef": full_sky["columns"]["1"]["coef"],
                "dt_sep_sd_cr1_sbid_pair": full_sp["columns"]["1"]["sd_cr1"],
                "dl_psf_area_coef": full_sky["columns"]["2"]["coef"],
                "dl_psf_area_sd_cr1_sbid_pair": full_sp["columns"]["2"]["sd_cr1"],
            },
            "hot_hinge_gt25C_plus_tile_psf_noise_mjd": {
                "dhot_coef": hfull_sky["columns"]["0"]["coef"],
                "dhot_sd_cr1_sky": hfull_sky["columns"]["0"]["sd_cr1"],
                "dhot_sd_cr1_sbid_pair": hfull_sp["columns"]["0"]["sd_cr1"],
            },
        }

    # Subsets: bright >=50 mJy (primary), >=20 mJy (broader), south/north of -10 deg, same-field reobservations vs adjacent-tile overlaps
    m50 = (st[a_idx] >= 50.0) & (st[b_idx] >= 50.0)
    m20 = np.ones(len(a_idx), dtype=bool)
    m50_south = m50 & (dec[a_idx] < r167.STEP_DEC)
    m50_north = m50 & (dec[a_idx] >= r167.STEP_DEC)
    # Also check pairs where BOTH observations are within 2 deg of their tile centre (avoiding primary-beam edge)
    m50_inner = m50 & (tsep[a_idx] <= 2.5) & (tsep[b_idx] <= 2.5)

    return {
        "source_path": str(TIME_DOMAIN_MID_PATH),
        "total_catalog_rows": int(total_rows),
        "compact_ge20mJy_footprint_rows": int(len(ra)),
        "unique_sbids_in_subset": int(len(td_sbid_df)),
        "flux_scale_verification_vs_curated_and_noscale": flux_scale_check,
        "pipeline_two_term_decomposition": pipeline_two_term_decomposition,
        "subsets": {
            "bright_ge50mJy_all": _fit_pairs(m50, "bright_ge50mJy_all"),
            "bright_ge50mJy_inner_tile_le2p5deg": _fit_pairs(m50_inner, "bright_ge50mJy_inner_tile_le2p5deg"),
            "bright_ge50mJy_south_lt_m10": _fit_pairs(m50_south, "bright_ge50mJy_south_lt_m10"),
            "bright_ge50mJy_north_ge_m10": _fit_pairs(m50_north, "bright_ge50mJy_north_ge_m10"),
            "compact_ge20mJy_all": _fit_pairs(m20, "compact_ge20mJy_all"),
        },
        "elapsed_seconds": float(time.monotonic() - t0),
    }


if __name__ == "__main__":
    res, _ = run_tap_and_paf_analysis()
    print(
        json.dumps(
            {
                "elapsed_seconds": round(res["elapsed_seconds"], 2),
                "lag_check": res["tap_and_paf_summary"]["paf_telemetry_meta"]["empirical_diurnal_lag_check"],
                "mid_tap": res["tap_and_paf_summary"]["racs_mid_25arcsec_tap"],
                "high_tap": res["tap_and_paf_summary"]["racs_high_tap_and_obs"],
                "noscale_matched": res["curated_vs_unscaled_mid1"]["clean10_reciprocal_10arcsec_matched"],
                "noscale_same_sbid": res["curated_vs_unscaled_mid1"]["clean10_same_sbid_matched"],
                "td_flux_check": res["time_domain_duplicate_tile_test"]["flux_scale_verification_vs_curated_and_noscale"],
                "td_50": res["time_domain_duplicate_tile_test"]["subsets"]["bright_ge50mJy_all"],
            },
            indent=2,
        )
    )
