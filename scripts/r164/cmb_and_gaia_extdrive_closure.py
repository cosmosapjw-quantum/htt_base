"""R164 Stage 4: PR3 Commander 300-pair merge, multi-release split checks, and Gaia DR3 D10 agn_cross_id closure."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import time

from astropy.io import fits
import healpy as hp
import numpy as np

from scripts.r102.commander_pair_check import DEFAULT_MASK_INT, DEFAULT_MASK_POL
from scripts.r105.commander_ensemble import merge as merge_commander_receipts
from scripts.r105.commander_transfer import chunk_terms, design, fit_vectors
from scripts.r108 import gaia_agn_split as gas
from scripts.r108 import gaia_estimator as ge
from scripts.r162 import commander_pr4_b2 as pr4b2

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R108_DIR = PROGRAM / "R108_LOS_ATLAS_DATA_20261124"
R164_DIR = PROGRAM / "R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203"

CMD_BASE = Path("/mnt/extdrive/htt_downloads/htt_r105_commander")
CMD_REREDUCE = CMD_BASE / "rereduce_0_29"
CMD_REDUCTIONS = CMD_BASE / "reductions"
CMD_RAW_PAIRS = CMD_BASE / "raw_pairs"
CMD_SPLITS_DIR = Path("/mnt/extdrive/htt_downloads/htt_r108/commander_splits")
CMD_SPLIT_JSON = R108_DIR / "COMMANDER/SPLIT_DIFFERENCE.json"
EXPECTED_CMD_ESTIMATOR_SHA = "8cd655f2e95a4cc53027aa67122bdd15265f641222cc91ab6fab60cdd2ee8102"
COMMANDER_RAW_BYTES = 603987840

SMICA_FULL = Path("/mnt/extdrive/workdir/raw/planck_data/COM_CMB_IQU-smica_2048_R3.00_full.fits")
SMICA_HM_DIR = Path("/mnt/extdrive/workdir/raw/planck_pr3_smica_hm_20261015")
NPIPE_SF_DIR = Path("/mnt/extdrive/workdir/raw/planck_npipe_pr4/frequency_maps/Single-frequency")

GAIA_AGN_DIR = Path("/mnt/extdrive/htt_downloads/htt_r108/gaia/bulk/agn_cross_id")
GAIA_AIP_DIR = Path("/mnt/extdrive/htt_downloads/htt_r108/gaia/aip_crf3_gaia_source")
R108_AGN_SPLIT_JSON = R108_DIR / "GAIA/AGN_SPLIT.json"

WISE_UNWISE_CATALOGUES = frozenset(
    {
        "AllWISE (Secrest et al. 2015)",
        "R90 (Assef et al. 2018)",
        "Gaia-unWISE (Shu et al. 2019)",
    }
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _mahalanobis_eval(obs_vec: np.ndarray, sims: np.ndarray, centre: bool, train_mask: np.ndarray | None = None) -> dict:
    """Compute Mahalanobis d^2 and upper-tail rank for 5D quadrupole vectors.

    If train_mask is given (boolean of len N), fit mean/covariance on sims[train_mask] and
    evaluate observation + sims[~train_mask] identically (exchangeable held-out evaluation).
    Otherwise fit on all N simulated skies (in-sample reference summary).
    """
    if train_mask is not None:
        tr = sims[train_mask]
        ev_sims = sims[~train_mask]
        n_tr = len(tr)
        mu = tr.mean(axis=0) if centre else np.zeros(tr.shape[1], dtype=np.float64)
        denom = (n_tr - 1) if centre else n_tr
        cov = (tr - mu).T @ (tr - mu) / denom
        ev = np.vstack([obs_vec[None, :] - mu, ev_sims - mu])
        white = np.linalg.solve(np.linalg.cholesky(cov), ev.T)
        d2 = np.sum(white * white, axis=0)
        obs_d2 = float(d2[0])
        sim_d2 = d2[1:]
        count_ge = int(np.count_nonzero(sim_d2 >= obs_d2))
        return {
            "evaluation": "heldout_even_train_odd_eval",
            "n_train": int(n_tr),
            "n_eval_sims": int(len(sim_d2)),
            "observation_d2": obs_d2,
            "sim_d2_median": float(np.median(sim_d2)),
            "upper_ge_count": count_ge,
            "one_sided_plus_one_rank": float((1 + count_ge) / (1 + len(sim_d2))),
            "resolution": float(1.0 / (1 + len(sim_d2))),
            "covariance_trace_uK2": float(np.trace(cov)),
        }
    n = len(sims)
    mu = sims.mean(axis=0) if centre else np.zeros(sims.shape[1], dtype=np.float64)
    denom = (n - 1) if centre else n
    cov = (sims - mu).T @ (sims - mu) / denom
    ev = np.vstack([obs_vec[None, :] - mu, sims - mu])
    white = np.linalg.solve(np.linalg.cholesky(cov), ev.T)
    d2 = np.sum(white * white, axis=0)
    obs_d2 = float(d2[0])
    sim_d2 = d2[1:]
    count_ge = int(np.count_nonzero(sim_d2 >= obs_d2))
    return {
        "evaluation": "in_sample_all_300",
        "n_pairs": int(n),
        "observation_d2": obs_d2,
        "sim_d2_median": float(np.median(sim_d2)),
        "upper_ge_count": count_ge,
        "one_sided_plus_one_rank": float((1 + count_ge) / (1 + n)),
        "resolution": float(1.0 / (1 + n)),
        "covariance_trace_uK2": float(np.trace(cov)),
    }


def part_a_commander_300_pairs() -> dict:
    paths_30 = [CMD_REREDUCE / f"commander_{i:05d}.json" for i in range(30)]
    paths_270 = [CMD_REDUCTIONS / f"commander_{i:05d}.json" for i in range(30, 300)]
    all_paths = [*paths_30, *paths_270]
    missing = [str(p) for p in all_paths if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing Commander pair receipts: {missing[:5]}")

    receipts_30 = [json.loads(p.read_text()) for p in paths_30]
    receipts_270 = [json.loads(p.read_text()) for p in paths_270]
    receipts_300 = [*receipts_30, *receipts_270]

    # Verify exact agreement across overlap indices 00003..00029 between rereduce_0_29 and reductions
    overlap_max_diff = 0.0
    overlap_id_matches = 0
    for i in range(3, 30):
        idx = f"{i:05d}"
        d_re = receipts_30[i]
        d_rd = json.loads((CMD_REDUCTIONS / f"commander_{idx}.json").read_text())
        if d_re["input_sha256_and_bytes"] != d_rd["input_sha256_and_bytes"]:
            raise ValueError(f"Input identity mismatch on overlap index {idx}")
        overlap_id_matches += 1
        diff = float(
            np.max(
                np.abs(
                    np.asarray(d_re["realizations"][idx]["paired"]["fit_uK"])
                    - np.asarray(d_rd["realizations"][idx]["paired"]["fit_uK"])
                )
            )
        )
        overlap_max_diff = max(overlap_max_diff, diff)

    merged_30 = merge_commander_receipts(receipts_30)
    merged_300 = merge_commander_receipts(receipts_300)
    if merged_300["estimator_sha256"] != EXPECTED_CMD_ESTIMATOR_SHA:
        raise ValueError(f"Unexpected estimator_sha256: {merged_300['estimator_sha256']}")
    if merged_300["indices"] != [f"{i:05d}" for i in range(300)]:
        raise ValueError("Merged Commander indices do not span 00000..00299")

    # Verify all 600 raw FITS files exist with exact expected byte size
    raw_missing = []
    raw_bad_size = []
    for i in range(300):
        for kind in ("cmb", "noise"):
            fp = CMD_RAW_PAIRS / f"dx12_v3_commander_{kind}_mc_{i:05d}_raw.fits"
            if not fp.is_file():
                raw_missing.append(fp.name)
            elif fp.stat().st_size != COMMANDER_RAW_BYTES:
                raw_bad_size.append((fp.name, fp.stat().st_size))
    if raw_missing or raw_bad_size:
        raise ValueError(f"Raw Commander FITS audit failed: missing={raw_missing[:3]}, bad_size={raw_bad_size[:3]}")

    # Extract 300 x 3 x 5 arrays and verify linear split
    obs = np.asarray(receipts_300[0]["observed"]["fit_uK"], dtype=np.float64)
    sig = np.zeros((300, 3, 5), dtype=np.float64)
    noi = np.zeros((300, 3, 5), dtype=np.float64)
    prd = np.zeros((300, 3, 5), dtype=np.float64)
    for i, rec in enumerate(receipts_300):
        idx = f"{i:05d}"
        rlz = rec["realizations"][idx]
        sig[i] = rlz["signal"]["fit_uK"]
        noi[i] = rlz["noise"]["fit_uK"]
        prd[i] = rlz["paired"]["fit_uK"]
    linear_split_max_err = float(np.max(np.abs(prd - (sig + noi))))
    if linear_split_max_err > 1e-11:
        raise ValueError(f"Linear split residual too large: {linear_split_max_err}")

    # Hash the ordered 300 input_identities for compact provenance binding
    id_digest = hashlib.sha256(
        json.dumps(merged_300["input_identities"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    even_train = np.arange(300) % 2 == 0
    fields_out = {}
    for f_idx, fname in enumerate(("T", "E", "B")):
        obs_f = obs[f_idx]
        s_prd = prd[:, f_idx, :]
        s_sig = sig[:, f_idx, :]
        s_noi = noi[:, f_idx, :]
        ms_obs = float(np.mean(obs_f ** 2))
        ms_prd = np.mean(s_prd ** 2, axis=1)
        cov_prd = np.cov(s_prd.T, ddof=1)
        cov_sig = np.cov(s_sig.T, ddof=1)
        cov_noi = np.cov(s_noi.T, ddof=1)
        m_prd = s_prd.mean(axis=0)
        m_sig = s_sig.mean(axis=0)
        m_noi = s_noi.mean(axis=0)
        noi_se = np.sqrt(np.diag(cov_noi) / len(s_noi))
        noi_z = np.abs(m_noi) / np.maximum(noi_se, 1e-30)
        fields_out[fname] = {
            "observed_fit_uK": obs_f.tolist(),
            "sim_300_mean_uK": m_prd.tolist(),
            "signal_300_mean_uK": m_sig.tolist(),
            "noise_300_mean_uK": m_noi.tolist(),
            "noise_mean_max_zscore": float(np.max(noi_z)),
            "observed_mean_square_uK2": ms_obs,
            "sim_300_mean_square_uK2_median": float(np.median(ms_prd)),
            "sim_300_mean_square_uK2_q05_q95": [float(np.quantile(ms_prd, 0.05)), float(np.quantile(ms_prd, 0.95))],
            "unwhitened_rank_30": {
                "upper_ge_count": int(merged_30["rank"]["upper_ge_count"][f_idx]),
                "one_sided_plus_one_rank": float(merged_30["rank"]["one_sided_plus_one_ranks"][f_idx]),
            },
            "unwhitened_rank_300": {
                "upper_ge_count": int(merged_300["rank"]["upper_ge_count"][f_idx]),
                "one_sided_plus_one_rank": float(merged_300["rank"]["one_sided_plus_one_ranks"][f_idx]),
            },
            "covariance_trace_decomposition_uK2": {
                "paired_trace": float(np.trace(cov_prd)),
                "signal_trace": float(np.trace(cov_sig)),
                "noise_trace": float(np.trace(cov_noi)),
                "cross_trace": float(np.trace(cov_prd - cov_sig - cov_noi)),
                "noise_to_paired_trace_fraction": float(np.trace(cov_noi) / np.trace(cov_prd)),
            },
            "mahalanobis_about_zero_heldout_150": _mahalanobis_eval(obs_f, s_prd, centre=False, train_mask=even_train),
            "mahalanobis_centred_heldout_150": _mahalanobis_eval(obs_f, s_prd, centre=True, train_mask=even_train),
            "mahalanobis_about_zero_insample_300": _mahalanobis_eval(obs_f, s_prd, centre=False, train_mask=None),
            "mahalanobis_centred_insample_300": _mahalanobis_eval(obs_f, s_prd, centre=True, train_mask=None),
        }

    # Held-out E2-linear-residual B2 diagnostic (exact R162 commander_pr4_b2.evaluate algebra on PR3 300 pairs)
    e_all = np.vstack([obs[1:2, :], prd[:, 1, :]])
    b_all = np.vstack([obs[2:3, :], prd[:, 2, :]])
    train_flag = np.r_[False, even_train]
    e2_b2_heldout = pr4b2.evaluate(e_all, b_all, train_flag)

    return {
        "estimator_sha256": merged_300["estimator_sha256"],
        "n_pairs": 300,
        "index_range": ["00000", "00299"],
        "overlap_00003_00029_checked": overlap_id_matches,
        "overlap_max_abs_diff_uK": overlap_max_diff,
        "linear_split_max_abs_diff_uK": linear_split_max_err,
        "raw_fits_verified": {"count": 600, "bytes_each": COMMANDER_RAW_BYTES},
        "input_identities_sha256": id_digest,
        "observed_mean_square_uK2_TEB": merged_300["observed_mean_square_uK2"],
        "unwhitened_rank_30_TEB": merged_30["rank"],
        "unwhitened_rank_300_TEB": merged_300["rank"],
        "fields": fields_out,
        "pr3_b2_given_e2_heldout_even_odd": e2_b2_heldout,
        "scope": (
            "Full 300-pair PR3 Commander DX12 cut-sky l=2 T/E/B ensemble merged under one estimator SHA "
            "(1/301 rank resolution). Ranks are conditional on the PR3 Commander DX12 simulation pipeline "
            "and common T/P masks; they are not native Bianchi model likelihoods."
        ),
    }


def _evaluate_multirelease_splits(obs_ms_teb: list[float], chunk: int = 131072) -> dict:
    """Single-pass NSIDE=2048 cut-sky l=2 half-difference fit for SMICA hm and NPIPE 100/143/217 ringhalves."""
    win = np.array([p[2] for p in hp.pixwin(2048, pol=True, lmax=2)], dtype=np.float64)

    with fits.open(SMICA_FULL, memmap=True) as h_sm:
        b_smica = np.array([float(h_sm[2].data[n][2]) for n in ("INT_BEAM", "POL_BEAM")], dtype=np.float64)

    def _gauss_tp_l2(fwhm_arcmin: float) -> np.ndarray:
        gb = hp.gauss_beam(np.deg2rad(fwhm_arcmin / 60.0), lmax=2, pol=True)
        return np.array([float(gb[2, 0]), float(gb[2, 1])], dtype=np.float64)

    specs = [
        {
            "name": "PR3_SMICA_hm1_hm2",
            "p1": SMICA_HM_DIR / "COM_CMB_IQU-smica_2048_R3.00_hm1.fits",
            "p2": SMICA_HM_DIR / "COM_CMB_IQU-smica_2048_R3.00_hm2.fits",
            "beam_tp": b_smica,
            "beam_source": "COM_CMB_IQU-smica_2048_R3.00_full.fits HDU2 INT_BEAM/POL_BEAM[l=2]",
            "check_hits": False,
        },
        {
            "name": "PR4_NPIPE_100GHz_ringhalf",
            "p1": NPIPE_SF_DIR / "HFI_SkyMap_100_2048_R4.00_full-ringhalf-1.fits",
            "p2": NPIPE_SF_DIR / "HFI_SkyMap_100_2048_R4.00_full-ringhalf-2.fits",
            "beam_tp": _gauss_tp_l2(9.68),
            "beam_source": "Gaussian effective beam FWHM=9.68 arcmin at l=2",
            "check_hits": True,
        },
        {
            "name": "PR4_NPIPE_143GHz_ringhalf",
            "p1": NPIPE_SF_DIR / "HFI_SkyMap_143_2048_R4.00_full-ringhalf-1.fits",
            "p2": NPIPE_SF_DIR / "HFI_SkyMap_143_2048_R4.00_full-ringhalf-2.fits",
            "beam_tp": _gauss_tp_l2(7.30),
            "beam_source": "Gaussian effective beam FWHM=7.30 arcmin at l=2",
            "check_hits": True,
        },
        {
            "name": "PR4_NPIPE_217GHz_ringhalf",
            "p1": NPIPE_SF_DIR / "HFI_SkyMap_217_2048_R4.00_full-ringhalf-1.fits",
            "p2": NPIPE_SF_DIR / "HFI_SkyMap_217_2048_R4.00_full-ringhalf-2.fits",
            "beam_tp": _gauss_tp_l2(5.02),
            "beam_source": "Gaussian effective beam FWHM=5.02 arcmin at l=2",
            "check_hits": True,
        },
    ]

    handles = {}
    for sp in specs:
        for key in ("p1", "p2"):
            p = sp[key]
            h = fits.open(p, memmap=True)
            hd = h[1].header
            if hd.get("NSIDE") != 2048 or hd.get("ORDERING") not in ("NESTED", "RING"):
                raise ValueError(f"{p.name}: unexpected HEALPix geometry")
            if hd.get("COORDSYS") not in ("GALACTIC", "G"):
                raise ValueError(f"{p.name}: unexpected COORDSYS {hd.get('COORDSYS')!r}")
            if hd.get("POLCCONV") != "COSMO":
                raise ValueError(f"{p.name}: expected COSMO, got {hd.get('POLCCONV')!r}")
            if any(hd.get(f"TUNIT{k}") != "K_CMB" for k in (1, 2, 3)):
                raise ValueError(f"{p.name}: expected K_CMB units")
            handles[p] = h

    masks = [fits.open(DEFAULT_MASK_INT, memmap=True), fits.open(DEFAULT_MASK_POL, memmap=True)]
    ns = 2048
    npix = hp.nside2npix(ns)
    if chunk % 1024 != 0:
        raise ValueError("chunk must be a multiple of 1024 for sequential FITS block slicing")
    n_sp = len(specs)
    grams = [[np.zeros((9, 9), dtype=np.float64), np.zeros((5, 5), dtype=np.complex128)] for _ in range(n_sp)]
    rhss = [[np.zeros((9, 1), dtype=np.float64), np.zeros((5, 1), dtype=np.complex128)] for _ in range(n_sp)]
    kept_counts = np.zeros((n_sp, 2), dtype=np.int64)
    excluded_counts = np.zeros((n_sp, 2), dtype=np.int64)
    mask_totals = np.zeros(2, dtype=np.int64)

    # Pre-check ordering & row stride for O(chunk) sequential FITS slice reads (avoids O(npix) field() copies per chunk)
    all_hduls = [*handles.values(), *masks]
    row_width = {}
    tbl_data = {}
    for h in all_hduls:
        t = h[1]
        if t.header.get("ORDERING") != "NESTED":
            raise ValueError(f"Expected NESTED ordering for sequential pass, got {t.header.get('ORDERING')!r}")
        d = t.data
        nrows = len(d)
        if npix % nrows != 0:
            raise ValueError(f"Incompatible FITS table rows {nrows} for npix={npix}")
        row_width[id(h)] = npix // nrows
        tbl_data[id(h)] = d

    def _slice_cols(hdul, names: tuple[str, ...], start: int, stop: int) -> list[np.ndarray]:
        w = row_width[id(hdul)]
        sl = tbl_data[id(hdul)][start // w : stop // w]
        return [np.asarray(sl[n], dtype=np.float64).ravel() for n in names]

    try:
        for start in range(0, npix, chunk):
            stop = min(start + chunk, npix)
            nest = np.arange(start, stop)

            base_t = _slice_cols(masks[0], ("TMASK",), start, stop)[0] > 0.5
            base_p = _slice_cols(masks[1], ("PMASK",), start, stop)[0] > 0.5
            mask_totals[0] += int(base_t.sum())
            mask_totals[1] += int(base_p.sum())

            # Unscaled unit-response design in NESTED pixel order; scale fitted l=2 coefficients by 1/response after solve
            x_t, x_p = design(*hp.pix2ang(ns, nest, nest=True), np.array([1.0, 1.0], dtype=np.float64))

            for idx_sp, sp in enumerate(specs):
                h1, h2 = handles[sp["p1"]], handles[sp["p2"]]
                cols = ("I_STOKES", "Q_STOKES", "U_STOKES", "HITS") if sp["check_hits"] else ("I_STOKES", "Q_STOKES", "U_STOKES")
                c1 = _slice_cols(h1, cols, start, stop)
                c2 = _slice_cols(h2, cols, start, stop)
                i1, q1, u1 = c1[0], c1[1], c1[2]
                i2, q2, u2 = c2[0], c2[1], c2[2]

                ok_i = np.isfinite(i1) & np.isfinite(i2) & (i1 > -1e29) & (i2 > -1e29)
                ok_qu = (
                    np.isfinite(q1)
                    & np.isfinite(q2)
                    & np.isfinite(u1)
                    & np.isfinite(u2)
                    & (q1 > -1e29)
                    & (q2 > -1e29)
                    & (u1 > -1e29)
                    & (u2 > -1e29)
                )
                if sp["check_hits"]:
                    hits_ok = (c1[3] > 0) & (c2[3] > 0)
                    ok_i &= hits_ok
                    ok_qu &= hits_ok

                kt = base_t & ok_i
                kp = base_p & ok_qu
                kept_counts[idx_sp, 0] += int(kt.sum())
                kept_counts[idx_sp, 1] += int(kp.sum())
                excluded_counts[idx_sp, 0] += int((base_t & ~ok_i).sum())
                excluded_counts[idx_sp, 1] += int((base_p & ~ok_qu).sum())

                di = (0.5 * (i1 - i2) * 1e6)[:, None]
                dp = (0.5 * ((q1 - q2) + 1j * (u1 - u2)) * 1e6)[:, None]

                gt, rt = chunk_terms(x_t, di, kt)
                gp, rp = chunk_terms(x_p, dp, kp)
                grams[idx_sp][0] += gt
                rhss[idx_sp][0] += rt
                grams[idx_sp][1] += gp
                rhss[idx_sp][1] += rp
    finally:
        for h in [*handles.values(), *masks]:
            h.close()

    results = {}
    for idx_sp, sp in enumerate(specs):
        resp = sp["beam_tp"] * win
        raw_fit = fit_vectors(grams[idx_sp], rhss[idx_sp])[:, :, 0]  # (3, 5)
        scaled = np.vstack([raw_fit[0:1] / resp[0], raw_fit[1:3] / resp[1]])
        ms = np.mean(scaled ** 2, axis=1)
        results[sp["name"]] = {
            "files": [sp["p1"].name, sp["p2"].name],
            "beam_source": sp["beam_source"],
            "response_TP": resp.tolist(),
            "kept_fraction_TP": (kept_counts[idx_sp] / npix).tolist(),
            "n_excluded_in_mask_TP": excluded_counts[idx_sp].tolist(),
            "normal_matrix_condition_TP": [float(np.linalg.cond(grams[idx_sp][0])), float(np.linalg.cond(grams[idx_sp][1]))],
            "fit_uK": scaled.tolist(),
            "mean_square_uK2_TEB": ms.tolist(),
            "ratio_to_commander_full_obs_ms_TEB": [float(ms[k] / obs_ms_teb[k]) for k in range(3)],
        }
    return results


def part_b_multirelease_splits(obs_ms_teb: list[float]) -> dict:
    # 1. Audit committed R108 Commander 32-FITS split difference against /mnt/extdrive files & RECEIPTS.jsonl
    sd = json.loads(CMD_SPLIT_JSON.read_text())
    receipts = {
        json.loads(ln)["id"]: json.loads(ln)
        for ln in (CMD_SPLITS_DIR / "RECEIPTS.jsonl").read_text().splitlines()
        if ln.strip()
    }
    n_verified = 0
    for fname, expected_sha in sd["inputs"].items():
        fp = CMD_SPLITS_DIR / fname
        if not fp.is_file():
            raise FileNotFoundError(f"Missing Commander split FITS: {fp}")
        rec = receipts.get(fname)
        if rec is None or rec.get("sha256") != expected_sha or rec.get("bytes") != fp.stat().st_size:
            raise ValueError(f"Commander split receipt mismatch for {fname}")
        n_verified += 1

    cmd_splits_summary = {}
    for lab, rec in sd["splits"].items():
        obs_ms = rec["observed_mean_square_uK2_TEB"]
        cmd_splits_summary[lab] = {
            "n_noise": int(rec["n_noise"]),
            "observed_mean_square_uK2_TEB": obs_ms,
            "noise_mean_square_uK2_TEB_median": rec["noise_mean_square_uK2_TEB_median"],
            "upper_tail_rank_TEB": rec["upper_tail_rank_TEB"],
            "ratio_to_commander_full_obs_ms_TEB": [float(obs_ms[k] / obs_ms_teb[k]) for k in range(3)],
        }

    # 2. Run cut-sky l=2 half-difference zero-signal estimator on PR3 SMICA hm & PR4 NPIPE 100/143/217 ringhalves
    multi = _evaluate_multirelease_splits(obs_ms_teb)
    return {
        "commander_r108_split_audit": {
            "source_json": str(CMD_SPLIT_JSON.relative_to(ROOT)),
            "source_sha256": sha256_file(CMD_SPLIT_JSON),
            "fits_verified_against_receipts": n_verified,
            "splits": cmd_splits_summary,
        },
        "multirelease_cutsky_l2_half_differences": multi,
        "scope": (
            "Half-difference maps d = (X1 - X2)/2 cancel the true CMB signal and measure residual noise plus "
            "systematics on the identical PR3 common T/P masks. NPIPE single-frequency 100/143/217 GHz maps "
            "are raw frequency maps (CMB + foregrounds cancel in half-differences up to bandpass/calibration leakage)."
        ),
    }


def _scan_agn_shard(args: tuple[Path, frozenset[int]]) -> tuple[int, Counter, dict[int, set[str]]]:
    shard_path, qids = args
    n_rows = 0
    all_cats: Counter = Counter()
    hits: dict[int, set[str]] = {}
    with gzip.open(shard_path, "rt", encoding="utf-8") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for row in rd:
            n_rows += 1
            sid = int(row[1])
            cat = row[2]
            all_cats[cat] += 1
            if sid in qids:
                hits.setdefault(sid, set()).add(cat)
    return n_rows, all_cats, hits


def part_c_gaia_d10_closure(draws: int = 200, seed: int = 164400) -> dict:
    ctx = ge.load_context(with_colour=False)
    q = ctx["q"]
    Y = ge.whiten_field(ctx["L"], q["y"])
    qids_arr = np.asarray(q["source_id"], dtype=np.int64)
    qids_set = frozenset(int(x) for x in qids_arr)

    shards = sorted(GAIA_AGN_DIR.glob("*.csv.gz"))
    if len(shards) != 1971:
        raise ValueError(f"Expected 1971 agn_cross_id shards, found {len(shards)}")
    total_gz_bytes = sum(p.stat().st_size for p in shards)

    total_rows = 0
    full_cat_counts: Counter = Counter()
    quaia_hits: dict[int, set[str]] = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for n_rows, cat_c, hits in ex.map(_scan_agn_shard, [(p, qids_set) for p in shards]):
            total_rows += n_rows
            full_cat_counts.update(cat_c)
            for sid, cats in hits.items():
                quaia_hits.setdefault(sid, set()).update(cats)

    quaia_cat_counts: Counter = Counter()
    in_agn = np.zeros(len(qids_arr), dtype=bool)
    in_allwise = np.zeros(len(qids_arr), dtype=bool)
    in_opt_radio = np.zeros(len(qids_arr), dtype=bool)
    multi_cat_rows = 0
    for idx, sid in enumerate(qids_arr):
        cats = quaia_hits.get(int(sid))
        if cats:
            in_agn[idx] = True
            if len(cats) > 1:
                multi_cat_rows += 1
            for c in cats:
                quaia_cat_counts[c] += 1
            if "AllWISE (Secrest et al. 2015)" in cats:
                in_allwise[idx] = True
            if any(c not in WISE_UNWISE_CATALOGUES for c in cats):
                in_opt_radio[idx] = True

    aip_files = [p for p in GAIA_AIP_DIR.iterdir() if p.is_file()] if GAIA_AIP_DIR.is_dir() else []
    aip_audit = {
        "directory": str(GAIA_AIP_DIR),
        "n_files": len(aip_files),
        "total_bytes": sum(p.stat().st_size for p in aip_files),
    }

    splits_def = {
        "d10_allwise_vs_other": (
            in_allwise,
            "A: primary gaiadr3.agn_cross_id catalogue is AllWISE (Secrest et al. 2015); B: non-AllWISE agn_cross_id catalogues",
        ),
        "d10_optical_radio_vs_wise_only": (
            in_opt_radio,
            "A: gaiadr3.agn_cross_id catalogue outside {AllWISE, R90, Gaia-unWISE} (Milliquas/SDSS/ICRF3/LAMOST/2QZ/LQAC5/OCARS/BZCAT/2WHSP/ALMA); B: WISE/unWISE-only",
        ),
    }
    splits_out = {}
    for s_idx, (sname, (mask_a, desc)) in enumerate(splits_def.items()):
        res_sp = gas.run_split(sname, mask_a, ctx, Y, draws, seed + 1000 * s_idx)
        res_sp["definition"] = desc
        splits_out[sname] = res_sp

    r108_agn = json.loads(R108_AGN_SPLIT_JSON.read_text())
    r108_ref = {
        "source_json": str(R108_AGN_SPLIT_JSON.relative_to(ROOT)),
        "source_sha256": sha256_file(R108_AGN_SPLIT_JSON),
        "previous_in_agn_cross_id": r108_agn["membership"]["in_agn_cross_id"],
        "ruwe_diff_all48_p": {
            k: r108_agn["splits"]["ruwe"]["difference_test"]["all48"][k]["exact_conditional_permutation_p"]
            for k in ("spin6", "magnetic16", "joint32")
        },
        "ident_status": r108_agn["splits"]["ident"]["status"],
        "ident_empty_cells": r108_agn["splits"]["ident"]["A"]["empty_shell_patch_cells"],
    }

    return {
        "d10_agn_cross_id_bulk": {
            "directory": str(GAIA_AGN_DIR),
            "n_shards": len(shards),
            "total_compressed_bytes": total_gz_bytes,
            "total_rows": int(total_rows),
            "quaia_qualified_rows": int(len(qids_arr)),
            "in_agn_cross_id": int(in_agn.sum()),
            "not_in_agn_cross_id": int((~in_agn).sum()),
            "multi_catalogue_quaia_rows": int(multi_cat_rows),
            "full_table_catalogue_counts": dict(full_cat_counts.most_common()),
            "quaia_matched_catalogue_counts": dict(quaia_cat_counts.most_common()),
        },
        "aip_crf3_gaia_source_audit": aip_audit,
        "estimator_replay": ctx["replay"],
        "draws": int(draws),
        "seed": int(seed),
        "splits": splits_out,
        "r108_agn_split_reference": r108_ref,
        "scope": (
            "Completes D10 gaiadr3.agn_cross_id membership directly from all 1,971 ESA bulk CSV.gz shards. "
            "All 634,233 qualified R106 Quaia rows belong to gaiadr3.agn_cross_id (matching gaia_crf3_xm 1-to-1 "
            "by sample construction). Permutation p-values are exact conditional permutation p-values for within-cell "
            "relabeling or within-patch redshift exchangeability, not calibrated cosmological significance."
        ),
    }


def render_markdown(data: dict) -> str:
    pa = data["part_a_commander_300_pairs"]
    pb = data["part_b_multirelease_splits"]
    pc = data["part_c_gaia_d10_closure"]

    lines = [
        "# PR3 Commander 300-Pair Ensemble, Multi-Release Cut-Sky Splits, and Gaia DR3 `D10` `agn_cross_id` Closure",
        "",
        "## 1. PR3 Commander `300`-Pair (`00000..00299`) Cut-Sky `ℓ = 2` Closure",
        "",
        f"- **Estimator SHA-256**: `{pa['estimator_sha256']}` (`{pa['n_pairs']}` pairs, `1/301 = {pa['unwhitened_rank_300_TEB']['resolution']:.5f}` resolution; `{pa['raw_fits_verified']['count']}` raw FITS verified at `{pa['raw_fits_verified']['bytes_each']:,}` bytes each).",
        f"- **Overlap (`00003..00029`) & linearity**: `{pa['overlap_00003_00029_checked']}` overlap pairs max diff = `{pa['overlap_max_abs_diff_uK']:.3e} μK`, `max|paired - (signal + noise)|` = `{pa['linear_split_max_abs_diff_uK']:.3e} μK`.",
        "",
        "| Field | Obs MS (`μK²`) | Sim-300 Median (`μK²`) | Unwhitened Rank (`30` -> `300`) | Held-out `d²` (`about_zero`, `1/151`) | Held-out `d²` (`centred`, `1/151`) | Noise Trace Frac |",
        "|---|---:|---:|---|---:|---:|---:|",
    ]
    for fn in ("T", "E", "B"):
        f = pa["fields"][fn]
        r30 = f["unwhitened_rank_30"]["one_sided_plus_one_rank"]
        r300 = f["unwhitened_rank_300"]["one_sided_plus_one_rank"]
        m0 = f["mahalanobis_about_zero_heldout_150"]
        mc = f["mahalanobis_centred_heldout_150"]
        nf = f["covariance_trace_decomposition_uK2"]["noise_to_paired_trace_fraction"]
        lines.append(
            f"| `{fn}` | `{f['observed_mean_square_uK2']:.4f}` | `{f['sim_300_mean_square_uK2_median']:.4f}` "
            f"| `{r30:.4f}` (`{f['unwhitened_rank_30']['upper_ge_count']}/30`) -> `{r300:.4f}` (`{f['unwhitened_rank_300']['upper_ge_count']}/300`) "
            f"| `{m0['observation_d2']:.2f}` (`p={m0['one_sided_plus_one_rank']:.4f}`) "
            f"| `{mc['observation_d2']:.2f}` (`p={mc['one_sided_plus_one_rank']:.4f}`) | `{nf:.4f}` |"
        )

    b2e2 = pa["pr3_b2_given_e2_heldout_even_odd"]
    lines += [
        "",
        f"- **Held-out PR3 Commander `B2 | E2` (even train `150` / odd held-out `150`, matching R162 PR4 algebra)**: "
        f"marginal `d² = {b2e2['marginal']['observation_d2']:.3f}` (rank `{b2e2['marginal']['upper_rank'][0]}/{b2e2['marginal']['upper_rank'][1]} = {b2e2['marginal']['upper_fraction']:.4f}`), "
        f"`E2_linear_residual` `d² = {b2e2['E2_linear_residual']['observation_d2']:.3f}` (rank `{b2e2['E2_linear_residual']['upper_rank'][0]}/{b2e2['E2_linear_residual']['upper_rank'][1]} = {b2e2['E2_linear_residual']['upper_fraction']:.4f}`).",
        "",
        "## 2. Multi-Release Cut-Sky `ℓ = 2` Half-Difference Zero-Signal Checks",
        "",
        f"- **PR3 Commander R108 splits (`{pb['commander_r108_split_audit']['fits_verified_against_receipts']}` FITS verified against receipts)**:",
    ]
    for lab, srec in pb["commander_r108_split_audit"]["splits"].items():
        ms_s = ", ".join(f"{x:.5f}" for x in srec["observed_mean_square_uK2_TEB"])
        rk_s = ", ".join(f"{x:.3f}" for x in srec["upper_tail_rank_TEB"])
        lines.append(f"  - `Commander {lab}` (`n_noise = {srec['n_noise']}`): obs MS `T, E, B = [{ms_s}] μK²`, upper-tail ranks `[{rk_s}]`.")

    lines += [
        "",
        "| Split Half-Difference (`0.5 (X1 - X2)`) | Kept Frac `(T, P)` | Excluded in Mask `(T, P)` | Half-Diff MS `T, E, B` (`μK²`) | Ratio to Full Commander Obs `T, E, B` |",
        "|---|---|---|---|---|",
    ]
    for sname, srec in pb["multirelease_cutsky_l2_half_differences"].items():
        kf = f"({srec['kept_fraction_TP'][0]:.4f}, {srec['kept_fraction_TP'][1]:.4f})"
        ex = f"({srec['n_excluded_in_mask_TP'][0]:,}, {srec['n_excluded_in_mask_TP'][1]:,})"
        ms_s = ", ".join(f"{x:.5f}" for x in srec["mean_square_uK2_TEB"])
        rt_s = ", ".join(f"{x:.3e}" for x in srec["ratio_to_commander_full_obs_ms_TEB"])
        lines.append(f"| `{sname}` | `{kf}` | `{ex}` | `[{ms_s}]` | `[{rt_s}]` |")

    d10 = pc["d10_agn_cross_id_bulk"]
    lines += [
        "",
        "## 3. Gaia DR3 `D10` `agn_cross_id` Closure on `634,233` R106 Quaia Sources",
        "",
        f"- **ESA bulk `agn_cross_id`**: `{d10['n_shards']:,}` `.csv.gz` shards (`{d10['total_compressed_bytes'] / 1e6:.2f} MB`), `{d10['total_rows']:,}` total rows.",
        f"- **R106 Quaia membership**: `{d10['in_agn_cross_id']:,} / {d10['quaia_qualified_rows']:,}` matched (`{d10['not_in_agn_cross_id']}` unmatched; `{d10['multi_catalogue_quaia_rows']}` multi-catalogue rows), closing R108's `D10 not acquired (BLOCKED)` item.",
        f"- **`aip_crf3_gaia_source` mirror**: `{pc['aip_crf3_gaia_source_audit']['n_files']}` slices (`{pc['aip_crf3_gaia_source_audit']['total_bytes'] / 1e6:.2f} MB`).",
        "",
        "| `D10` Catalogue Split | `n_A` / `n_B` | Status | `all48` Diff Test `p` (`spin6`, `magnetic16`, `joint32`) | `excl_8_47` Diff Test `p` (`spin6`, `magnetic16`, `joint32`) |",
        "|---|---:|---|---|---|",
    ]
    for sname, srec in pc["splits"].items():
        if srec["status"] == "RUN":
            da = srec["difference_test"]["all48"]
            de = srec["difference_test"]["excl_8_47"]
            pa_s = ", ".join(f"{da[k]['exact_conditional_permutation_p']:.4f}" for k in ("spin6", "magnetic16", "joint32"))
            pe_s = ", ".join(f"{de[k]['exact_conditional_permutation_p']:.4f}" for k in ("spin6", "magnetic16", "joint32"))
            lines.append(f"| `{sname}` | `{srec['n_A']:,}` / `{srec['n_B']:,}` | `RUN` | `[{pa_s}]` | `[{pe_s}]` |")
        else:
            lines.append(
                f"| `{sname}` | `{srec['n_A']:,}` / `{srec['n_B']:,}` | `BLOCKED` ({srec['reason']}) | — | — |"
            )
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draws", type=int, default=200)
    p.add_argument("--seed", type=int, default=164400)
    p.add_argument("--out-json", type=Path, default=R164_DIR / "CMB_AND_GAIA_EXTDRIVE_CLOSURE.json")
    p.add_argument("--out-md", type=Path, default=R164_DIR / "CMB_AND_GAIA_EXTDRIVE_CLOSURE.md")
    args = p.parse_args(argv)

    t0 = time.monotonic()
    pa = part_a_commander_300_pairs()
    print(f"[Part A] Commander 300-pair done in {time.monotonic() - t0:.1f}s", flush=True)
    t1 = time.monotonic()
    pb = part_b_multirelease_splits(pa["observed_mean_square_uK2_TEB"])
    print(f"[Part B] Multi-release splits done in {time.monotonic() - t1:.1f}s", flush=True)
    t2 = time.monotonic()
    pc = part_c_gaia_d10_closure(draws=args.draws, seed=args.seed)
    print(f"[Part C] Gaia D10 closure done in {time.monotonic() - t2:.1f}s", flush=True)

    payload = {
        "schema": "htt.r164.cmb-and-gaia-extdrive-closure/1",
        "runtime_s": float(time.monotonic() - t0),
        "part_a_commander_300_pairs": pa,
        "part_b_multirelease_splits": pb,
        "part_c_gaia_d10_closure": pc,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(payload))
    print(f"Wrote {args.out_json} and {args.out_md} (total {payload['runtime_s']:.1f}s)")


if __name__ == "__main__":
    main()
