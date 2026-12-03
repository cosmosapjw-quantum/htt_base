"""Four-survey / three-ASKAP-frequency (RACS-low/mid/high + NVSS) brightness-composition dipole ladder."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import healpy as hp
import numpy as np
import pandas as pd

from scripts.r108 import radio_racs_dipole as base
from scripts.r162 import radio_flux_composition as r162_rad

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R164_DIR = PROGRAM / "R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203"

DEFAULT_LOW = Path("/mnt/extdrive/htt_downloads/htt_r108/radio/derived/racs_dr1_galcut_v01_columns.npz")
DEFAULT_MID = Path("/mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv")
DEFAULT_HIGH = Path("/mnt/extdrive/htt_downloads/htt_r164/radio/racs_high_v01_15mjy.csv")

EXPECTED_LOW_SHA = "80aa50ecbf0172ba7571b95a5c99df29eabb8359cd91ee298d1d7280881db4e7"
EXPECTED_MID_SHA = "f9697561baed9b059960b97ddd8fcf0946d0340f97a8d08393c952a4ae3cff91"
EXPECTED_HIGH_SHA = "ec11479fa40a9f7949746bdca1eb3377acc2d563242054ede6063a6c998355e8"
EXPECTED_MASK_SHA = "1c4b81c16f5620c59ded044a53f6bb7b560dd3285c5ee4bf83b6f31d41bd1f19"

NU_MID_MHZ = 1367.5
NU_HIGH_MHZ = 1655.5


def _load_casda_csv(path: Path, expected_sha: str | None = None) -> tuple[pd.DataFrame, dict]:
    sha = base.sha256(path)
    if expected_sha is not None and sha != expected_sha:
        raise ValueError(f"{path.name}: SHA-256 mismatch {sha} != {expected_sha}")
    df = pd.read_csv(path)
    if df["id"].duplicated().any() or not df["flag"].isin([0, 1, 2]).all():
        raise ValueError(f"{path.name}: unexpected source id uniqueness or flag values")
    good = df["flag"] != 2
    if not np.isfinite(df.loc[good, ["ra", "dec_corr", "peak_flux", "total_flux"]]).all().all():
        raise ValueError(f"{path.name}: non-finite coordinates or fluxes on retained rows")
    info = {
        "path": str(path),
        "sha256": sha,
        "n_parent": int(len(df)),
        "n_retained_flag_0_1": int(good.sum()),
        "flag_counts": {str(k): int(v) for k, v in df["flag"].value_counts().sort_index().items()},
        "retained_flag_values": [0, 1],
        "declination_field": "dec_corr",
    }
    return df.loc[good].reset_index(drop=True), info


def analyse_three_band(
    low_path: Path = DEFAULT_LOW,
    mid_path: Path = DEFAULT_MID,
    high_path: Path = DEFAULT_HIGH,
) -> dict:
    if base.sha256(low_path) != EXPECTED_LOW_SHA or base.sha256(base.CARRIER) != base.CARRIER_SHA:
        raise ValueError("RACS-low cache or NVSS carrier SHA-256 mismatch")

    with np.load(low_path, allow_pickle=False) as src:
        ra, dec, total_low, peak_low = (src[k] for k in ("ra", "dec", "total_flux_source", "peak_flux"))
    if len(ra) != 2123638:
        raise ValueError(f"Unexpected RACS-low row count: {len(ra)}")

    pix_low = hp.ang2pix(base.NSIDE, ra, dec, lonlat=True)
    vec, _, lat, gb = base.pixel_geometry()
    mask, _ = base.racs_mask(np.bincount(pix_low, minlength=len(vec)), lat, gb)
    with np.load(base.CARRIER, allow_pickle=False) as z:
        nv_pix, cube = z["pixel_indices"], z["joint_bin_pixel_counts"]
    kept = np.flatnonzero(mask & np.isin(np.arange(len(vec)), nv_pix) & (lat >= base.NVSS_DEC_LO))
    mask_hash = hashlib.sha256(np.isin(np.arange(len(vec)), kept).astype("u1").tobytes()).hexdigest()
    if mask_hash != EXPECTED_MASK_SHA:
        raise ValueError(f"Common sky mask SHA mismatch: {mask_hash}")

    perm = np.argsort(nv_pix)
    nv = cube[:, :, perm[np.searchsorted(nv_pix[perm], kept)]]

    maps: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    thresholds: dict[str, list[float]] = {}

    # 1. NVSS (1400 MHz) & RACS-low (887.5 MHz)
    for mode, flux_low, counts_nv in (("integrated", total_low, nv.sum(axis=0)), ("peak", peak_low, nv.sum(axis=1))):
        maps[f"NVSS_{mode}"] = (counts_nv[2:].sum(axis=0), counts_nv[1:].sum(axis=0))
        thresholds[f"NVSS_{mode}"] = [20.0, 40.0]
        for alpha in (0.50, 0.75, 1.00):
            t1, t2 = np.array([20.0, 40.0]) * (base.NU_NVSS / base.NU_RACS) ** alpha
            key = f"RACS_low_{mode}_{alpha:.2f}"
            maps[key] = tuple(np.bincount(pix_low[flux_low >= cut], minlength=len(vec))[kept] for cut in (t2, t1))
            thresholds[key] = [float(t1), float(t2)]

    # 2. RACS-mid (1367.5 MHz)
    mid_df, mid_info = _load_casda_csv(mid_path, expected_sha=EXPECTED_MID_SHA)
    mid_info["frequency_mhz"] = NU_MID_MHZ
    pix_mid = hp.ang2pix(base.NSIDE, mid_df["ra"].to_numpy(), mid_df["dec_corr"].to_numpy(), lonlat=True)
    for mode, col in (("integrated", "total_flux"), ("peak", "peak_flux")):
        flux = mid_df[col].to_numpy()
        for alpha in (0.00, 0.50, 0.75, 1.00):
            t1, t2 = np.array([20.0, 40.0]) * (base.NU_NVSS / NU_MID_MHZ) ** alpha
            key = f"RACS_mid_{mode}_{alpha:.2f}"
            maps[key] = tuple(np.bincount(pix_mid[flux >= cut], minlength=len(vec))[kept] for cut in (t2, t1))
            thresholds[key] = [float(t1), float(t2)]

    # 3. RACS-high (1655.5 MHz) — download floor is 15 mJy, strictly below t1 = 16.91 mJy (alpha=1.00)
    high_df, high_info = _load_casda_csv(high_path, expected_sha=EXPECTED_HIGH_SHA)
    high_info["frequency_mhz"] = NU_HIGH_MHZ
    pix_high = hp.ang2pix(base.NSIDE, high_df["ra"].to_numpy(), high_df["dec_corr"].to_numpy(), lonlat=True)
    for mode, col in (("integrated", "total_flux"), ("peak", "peak_flux")):
        flux = high_df[col].to_numpy()
        for alpha in (0.00, 0.50, 0.75, 1.00):
            t1, t2 = np.array([20.0, 40.0]) * (base.NU_NVSS / NU_HIGH_MHZ) ** alpha
            assert t1 > 15.0, f"threshold {t1} below 15 mJy selection floor"
            key = f"RACS_high_{mode}_{alpha:.2f}"
            maps[key] = tuple(np.bincount(pix_high[flux >= cut], minlength=len(vec))[kept] for cut in (t2, t1))
            thresholds[key] = [float(t1), float(t2)]

    x = base.design(vec[kept], True)
    blocks = hp.vec2pix(4, *vec[kept].T)
    ids, block_sizes = np.unique(blocks, return_counts=True)

    fitted = {}
    jackknife = {}
    fits_out = {}
    for key, (k_cnt, n_cnt) in maps.items():
        b = r162_rad.fit_composition(k_cnt, n_cnt, x)
        full = b[1:4]
        jk = np.stack([
            r162_rad.fit_composition(k_cnt[blocks != blk], n_cnt[blocks != blk], x[blocks != blk], b)[1:4]
            for blk in ids
        ])
        fitted[key] = full
        jackknife[key] = jk
        fits_out[key] = {
            "bright": int(k_cnt.sum()),
            "selected": int(n_cnt.sum()),
            "bright_fraction": float(k_cnt.sum() / n_cnt.sum()),
            "thresholds_mJy": thresholds[key],
            "composition_log_odds_xyz": full.tolist(),
            "dipole_norm": float(np.linalg.norm(full)),
        }

    # Paired full-sky (x, y, z) contrasts
    contrasts = {}
    ring_pairs = []
    for mode in ("integrated", "peak"):
        # Primary alpha = 0.75 three-band ladder
        low_k = f"RACS_low_{mode}_0.75"
        mid_k = f"RACS_mid_{mode}_0.75"
        high_k = f"RACS_high_{mode}_0.75"
        nv_k = f"NVSS_{mode}"
        for label, lhs, rhs in (
            (f"low_minus_nvss_{mode}", low_k, nv_k),
            (f"mid_minus_nvss_{mode}", mid_k, nv_k),
            (f"high_minus_nvss_{mode}", high_k, nv_k),
            (f"high_minus_mid_{mode}", high_k, mid_k),
            (f"high_minus_low_{mode}", high_k, low_k),
            (f"mid_minus_low_{mode}", mid_k, low_k),
        ):
            contrasts[label] = r162_rad.paired_summary(fitted[lhs] - fitted[rhs], jackknife[lhs] - jackknife[rhs])
            ring_pairs.append((label, lhs, rhs))
        # Spectral-index sensitivity for RACS-high vs NVSS and RACS-mid
        for alpha in (0.00, 0.50, 1.00):
            hk = f"RACS_high_{mode}_{alpha:.2f}"
            mk = f"RACS_mid_{mode}_{alpha:.2f}"
            contrasts[f"high_minus_nvss_{mode}_alpha_{alpha:.2f}"] = r162_rad.paired_summary(
                fitted[hk] - fitted[nv_k], jackknife[hk] - jackknife[nv_k]
            )
            contrasts[f"high_minus_mid_{mode}_alpha_{alpha:.2f}"] = r162_rad.paired_summary(
                fitted[hk] - fitted[mk], jackknife[hk] - jackknife[mk]
            )

    # 103 iso-latitude declination rings (ICRS z and m=0 quadrupole absorbed per ring)
    rings = hp.pix2ring(base.NSIDE, kept).astype(int)
    angular = x[:, [1, 2, 4, 5, 6, 7]]
    ring_cache: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    ring_result = {}
    for label, lhs, rhs in ring_pairs:
        ests = []
        jks = []
        for key in (lhs, rhs):
            if key not in ring_cache:
                k_cnt, n_cnt = maps[key]
                est_full = r162_rad.ring_fit(k_cnt, n_cnt, angular, rings)[:2]
                reps = []
                for blk in ids:
                    keep_b = blocks != blk
                    reps.append(r162_rad.ring_fit(k_cnt[keep_b], n_cnt[keep_b], angular[keep_b], rings[keep_b])[:2])
                ring_cache[key] = (est_full, np.stack(reps))
            ests.append(ring_cache[key][0])
            jks.append(ring_cache[key][1])
        r = r162_rad.paired_summary(ests[0] - ests[1], jks[0] - jks[1])
        ring_result[label] = {
            "delta_log_odds_xy": r["delta_log_odds_xyz"],
            "jackknife_cov_xy": r["jackknife_cov_xyz"],
            "jackknife_sd_xy": r["jackknife_sd_xyz"],
        }

    return {
        "schema": "htt.r164.radio-three-band-composition/1",
        "mask_sha256": mask_hash,
        "n_pixels": int(len(kept)),
        "n_rings": int(len(np.unique(rings))),
        "n_blocks": int(len(ids)),
        "patch_pixel_range": [int(block_sizes.min()), int(block_sizes.max())],
        "frequencies_mhz": {
            "RACS_low": float(base.NU_RACS),
            "RACS_mid": NU_MID_MHZ,
            "NVSS": float(base.NU_NVSS),
            "RACS_high": NU_HIGH_MHZ,
        },
        "sources": {
            "RACS_low_sha256": EXPECTED_LOW_SHA,
            "NVSS_R65_sha256": base.CARRIER_SHA,
            "RACS_mid": mid_info,
            "RACS_high": high_info,
        },
        "fits": fits_out,
        "contrasts": contrasts,
        "ring_profiled_alpha_0p75": ring_result,
        "scope": (
            "Brightness-composition log-odds dipoles on the exact R156/R162 21,935-pixel overlap mask "
            "and 103 iso-latitude declination rings across three ASKAP RACS frequencies (887.5, 1367.5, "
            "1655.5 MHz) plus NVSS (1400 MHz). Measures frequency-, resolution-, and declination-dependent "
            "flux-selection systematics; does not separate a cosmological radio-count dipole from "
            "survey completeness, clustering, or angular-size resolution effects."
        ),
    }


def render_markdown(data: dict) -> str:
    lines = [
        "# Three-Band ASKAP RACS (Low / Mid / High) & NVSS Brightness-Composition Ladder",
        "",
        f"Evaluated on the exact `{data['n_pixels']:,}` common pixels (`mask_sha256 = {data['mask_sha256'][:16]}...`), "
        f"`{data['n_blocks']}` `NSIDE = 4` sky-deletion jackknife blocks, and `{data['n_rings']}` iso-latitude declination rings "
        f"across `RACS-low` (`887.5 MHz`), `RACS-mid` (`1367.5 MHz`), `NVSS` (`1400 MHz`), and newly acquired `RACS-high` (`1655.5 MHz`).",
        "",
        "## 1. Per-Survey Composition Fits (`α = 0.75` Scaled to NVSS `20 / 40 mJy`)",
        "",
        "| Survey / Mode | Freq (MHz) | Cuts (mJy) | Selected `N` | Bright `K` | `K/N` | `Δ log-odds (x, y, z)` | `‖d‖` |",
        "|---|---:|---|---:|---:|---:|---|---:|",
    ]
    freq_map = {"RACS_low": 887.5, "RACS_mid": 1367.5, "NVSS": 1400.0, "RACS_high": 1655.5}
    for key in (
        "RACS_low_integrated_0.75",
        "RACS_mid_integrated_0.75",
        "NVSS_integrated",
        "RACS_high_integrated_0.75",
        "RACS_low_peak_0.75",
        "RACS_mid_peak_0.75",
        "NVSS_peak",
        "RACS_high_peak_0.75",
    ):
        f = data["fits"][key]
        pref = next(p for p in freq_map if key.startswith(p))
        xyz = ", ".join(f"{v:+.5f}" for v in f["composition_log_odds_xyz"])
        t1, t2 = f["thresholds_mJy"]
        lines.append(
            f"| `{key}` | {freq_map[pref]:.1f} | `{t1:.2f} / {t2:.2f}` | {f['selected']:,} | {f['bright']:,} "
            f"| {f['bright_fraction']:.4f} | `({xyz})` | {f['dipole_norm']:.5f} |"
        )

    lines += [
        "",
        "## 2. Paired Frequency Contrasts (`α = 0.75`, Same Sky Deletions)",
        "",
        "| Contrast | `Δz` (Declination) ± JK SD | Full `‖Δ‖` | Ring-Profiled `(Δx, Δy)` ± JK SD |",
        "|---|---:|---:|---|",
    ]
    for mode in ("integrated", "peak"):
        for base_lbl in ("low_minus_nvss", "mid_minus_nvss", "high_minus_nvss", "high_minus_mid", "high_minus_low"):
            lbl = f"{base_lbl}_{mode}"
            c = data["contrasts"][lbl]
            rp = data["ring_profiled_alpha_0p75"][lbl]
            dz, sdz = c["delta_log_odds_xyz"][2], c["jackknife_sd_xyz"][2]
            rx, ry = rp["delta_log_odds_xy"]
            srx, sry = rp["jackknife_sd_xy"]
            lines.append(
                f"| `{lbl}` | `{dz:+.5f} ± {sdz:.5f}` | `{c['norm']:.5f}` | "
                f"`({rx:+.5f} ± {srx:.5f}, {ry:+.5f} ± {sry:.5f})` |"
            )

    lines += [
        "",
        "## 3. Spectral-Index Sensitivity of `RACS-high − NVSS` (Integrated)",
        "",
        "| `α` | `Δz` ± JK SD | Full `‖Δ‖` |",
        "|---:|---:|---:|",
    ]
    for a_lbl, key in (
        ("0.00 (unscaled)", "high_minus_nvss_integrated_alpha_0.00"),
        ("0.50", "high_minus_nvss_integrated_alpha_0.50"),
        ("0.75", "high_minus_nvss_integrated"),
        ("1.00", "high_minus_nvss_integrated_alpha_1.00"),
    ):
        c = data["contrasts"][key]
        lines.append(
            f"| `{a_lbl}` | `{c['delta_log_odds_xyz'][2]:+.5f} ± {c['jackknife_sd_xyz'][2]:.5f}` | `{c['norm']:.5f}` |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--low", type=Path, default=DEFAULT_LOW)
    p.add_argument("--mid", type=Path, default=DEFAULT_MID)
    p.add_argument("--high", type=Path, default=DEFAULT_HIGH)
    p.add_argument("--out-json", type=Path, default=R164_DIR / "RADIO_THREE_BAND_COMPOSITION.json")
    p.add_argument("--out-md", type=Path, default=R164_DIR / "RADIO_THREE_BAND_COMPOSITION.md")
    args = p.parse_args(argv)

    res = analyse_three_band(args.low, args.mid, args.high)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(res, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(res))
    h_int = res["contrasts"]["high_minus_nvss_integrated"]["delta_log_odds_xyz"][2]
    m_int = res["contrasts"]["mid_minus_nvss_integrated"]["delta_log_odds_xyz"][2]
    l_int = res["contrasts"]["low_minus_nvss_integrated"]["delta_log_odds_xyz"][2]
    print(f"Wrote {args.out_json}: dz(low/mid/high - NVSS, int) = {l_int:+.5f} / {m_int:+.5f} / {h_int:+.5f}")


if __name__ == "__main__":
    main()
