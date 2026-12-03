"""Build the post-R165 narrow radio observational publication unit (R166 P0/P1).

Reads ONLY the sealed R165 JSON artifacts and the R166 P1 local provenance ledger.
Performs zero model refits, zero new threshold/angular/residual-family exploration,
and zero external downloads. Exports:
  - PUBLICATION_TABLES_AND_PROVENANCE.json (with RFC 6901 JSON pointers for every headline number)
  - tables/T1_data_and_provenance.csv .. tables/T6_referee_response_matrix.csv
  - figures/fig1_radio_contrast_and_variants.{pdf,png}
  - figures/fig2_heldout_scores_and_transport_failures.{pdf,png}
  - figures/fig3_dependence_and_secondary_diagnostics.{pdf,png}
  - FIGURE_MANIFEST.json (htt-plot-provenance compliant)
  - RADIO_PUBLICATION_PACKAGE.md
  - RESULTS_SUMMARY_KO.md
  - README.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path("/home/cosmosapjw/Dropbox/bianchi/htt_base")
R165_DIR = (
    REPO
    / "docs/research_program/observational_publication_20261015"
    / "R165_JOINT_OBSERVATIONAL_CLOSURE_20261203"
)
R166_DIR = (
    REPO
    / "docs/research_program/observational_publication_20261015"
    / "R166_RADIO_PUBLICATION_UNIT_20261203"
)

GENERATE_CMD = (
    "taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 "
    ".venv/bin/python -B -m scripts.r166.build_radio_publication_unit"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_pointer(doc: Any, pointer: str) -> Any:
    if pointer == "" or pointer == "/":
        return doc
    if not pointer.startswith("/"):
        raise ValueError(f"Invalid JSON pointer (must start with '/'): {pointer}")
    cur = doc
    for raw_tok in pointer.lstrip("/").split("/"):
        tok = raw_tok.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            cur = cur[int(tok)]
        elif isinstance(cur, dict):
            cur = cur[tok]
        else:
            raise KeyError(f"Cannot traverse token {tok!r} in {type(cur).__name__} ({pointer})")
    return cur


def load_inputs(r165_dir: Path, r166_dir: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    r165_files = [
        "RADIO.json",
        "RADIO_COUNT_SCATTER.json",
        "RADIO_COUNT_TRUNCATED.json",
        "RADIO_TRUNCATED_CDF_COMPARISON.json",
        "RADIO_COUNT_BLOCK_INFLUENCE.json",
        "RADIO_TRUNCATED_NUMERICAL_CHECKS.json",
        "PANTHEON.json",
        "PANTHEON_SOURCE_AUDIT.json",
        "CAMB_LINEAR_PV_COMPONENT.json",
        "SDSS_PARENT.json",
        "PLANCK.json",
        "CALIBRATION.json",
        "INTEGRATED_RESULTS.json",
        "LITERATURE_SOURCES.json",
        "RUN_MANIFEST.json",
        "CLOSEOUT.json",
    ]
    docs: dict[str, Any] = {}
    meta: dict[str, dict[str, Any]] = {}
    for fname in r165_files:
        p = r165_dir / fname
        docs[fname] = json.loads(p.read_text())
        meta[f"R165/{fname}"] = {
            "path": str(p.relative_to(REPO)),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        }
    prov_path = r166_dir / "LOCAL_PROVENANCE_LEDGER.json"
    docs["LOCAL_PROVENANCE_LEDGER.json"] = json.loads(prov_path.read_text())
    meta["R166/LOCAL_PROVENANCE_LEDGER.json"] = {
        "path": str(prov_path.relative_to(REPO)),
        "sha256": sha256_file(prov_path),
        "bytes": prov_path.stat().st_size,
    }
    return docs, meta


def _find_analysis_index(radio: dict[str, Any], radius: float, nside: int, variant: str) -> int:
    for idx, row in enumerate(radio["analyses"]):
        if (
            abs(float(row["radius_arcsec"]) - radius) < 1e-9
            and int(row["block_nside"]) == nside
            and row["variant"] == variant
        ):
            return idx
    raise KeyError(f"Analysis not found: radius={radius}, nside={nside}, variant={variant}")


def _find_crossfit_index(radio: dict[str, Any], radius: float, variant: str) -> int:
    for idx, row in enumerate(radio["crossfit"]):
        if abs(float(row["radius_arcsec"]) - radius) < 1e-9 and row["variant"] == variant:
            return idx
    raise KeyError(f"Crossfit not found: radius={radius}, variant={variant}")


def build_headline_traceability(docs: dict[str, Any]) -> list[dict[str, Any]]:
    sdss_n_all = int(docs["SDSS_PARENT.json"]["data"]["released_sign_all"]["n"])
    sdss_n_inmask = int(docs["SDSS_PARENT.json"]["data"]["released_sign_inmask"]["n"])
    s10_emp_100 = docs["RADIO_COUNT_SCATTER.json"]["summaries"][1]["models"][1]["count_metrics"][0]
    s10_emp_200 = docs["RADIO_COUNT_SCATTER.json"]["summaries"][1]["models"][1]["count_metrics"][1]
    s10_trn_100 = docs["RADIO_COUNT_TRUNCATED.json"]["summaries"][1]["models"][1]["count_metrics"][0]
    s10_trn_200 = docs["RADIO_COUNT_TRUNCATED.json"]["summaries"][1]["models"][1]["count_metrics"][1]
    emp_bias_100 = s10_emp_100["predicted_count"] - s10_emp_100["observed_count"]
    trn_bias_100 = s10_trn_100["predicted_count"] - s10_trn_100["observed_count"]
    emp_bias_200 = s10_emp_200["predicted_count"] - s10_emp_200["observed_count"]
    trn_bias_200 = s10_trn_200["predicted_count"] - s10_trn_200["observed_count"]
    specs: list[tuple[str, str, str, str, str, int | None, str]] = [
        # (id, artifact_key, json_pointer, estimand, model, sample_n, boundary_note)
        (
            "radio_primary_10arcsec_z_coef",
            "RADIO.json",
            "/analyses/37/rows/2/xyz/2",
            "ICRS z basis coefficient of four-band spectral contrast y = ln(S_M/S_N) - w ln(S_H/S_L)",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 10 arcsec)",
            26047,
            "Relative log-flux basis coefficient on fixed matched parent; NOT full-sky gain or cosmic dipole amplitude.",
        ),
        (
            "radio_primary_10arcsec_z_sd",
            "RADIO.json",
            "/analyses/37/rows/2/sd_xyz/2",
            "Paired NSIDE=4 spatial-bootstrap SD of ICRS z coefficient (20,000 draws)",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 10 arcsec)",
            26047,
            "Paired same-source spatial-block bootstrap SD; conditional on 125 NSIDE=4 sky blocks.",
        ),
        (
            "radio_primary_10arcsec_z_ci95_low",
            "RADIO.json",
            "/analyses/37/rows/2/z_percentile_95/0",
            "Paired bootstrap 2.5th percentile of ICRS z coefficient",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 10 arcsec)",
            26047,
            "Descriptive paired spatial-bootstrap percentile bound.",
        ),
        (
            "radio_primary_10arcsec_z_ci95_high",
            "RADIO.json",
            "/analyses/37/rows/2/z_percentile_95/1",
            "Paired bootstrap 97.5th percentile of ICRS z coefficient",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 10 arcsec)",
            26047,
            "Descriptive paired spatial-bootstrap percentile bound.",
        ),
        (
            "radio_primary_10arcsec_mid_minus_interp_z",
            "RADIO.json",
            "/analyses/37/rows/0/xyz/2",
            "ICRS z coefficient of RACS-mid minus low/high log-linear interpolation",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 10 arcsec)",
            26047,
            "Near zero (+0.000224 ± 0.003471); z contrast localizes in NVSS channel.",
        ),
        (
            "radio_primary_10arcsec_nvss_minus_interp_z",
            "RADIO.json",
            "/analyses/37/rows/1/xyz/2",
            "ICRS z coefficient of NVSS minus low/high log-linear interpolation",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 10 arcsec)",
            26047,
            "Carries the signed z-axis offset (-0.018074 ± 0.003335) relative to RACS low/high anchor.",
        ),
        (
            "radio_primary_5arcsec_z_coef",
            "RADIO.json",
            "/analyses/16/rows/2/xyz/2",
            "ICRS z coefficient of spectral contrast y at 5 arcsec reciprocal radius",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 5 arcsec)",
            25962,
            "Within 2.7e-5 of 10 arcsec estimate; 5/10 arcsec samples differ by 85 rows (0.33%).",
        ),
        (
            "radio_primary_5arcsec_z_sd",
            "RADIO.json",
            "/analyses/16/rows/2/sd_xyz/2",
            "Paired NSIDE=4 spatial-bootstrap SD of ICRS z coefficient at 5 arcsec",
            "bright_compact_isolated_outercontrolled (p=14, NSIDE=4, 5 arcsec)",
            25962,
            "Paired spatial-block bootstrap SD at 5 arcsec matching radius.",
        ),
        (
            "radio_paired_variance_ratio",
            "INTEGRATED_RESULTS.json",
            "/radio/independent_to_paired_z_variance_ratio",
            "Ratio of naive independent-channel z variance to same-source paired z variance",
            "bright_compact_isolated_outercontrolled (10 arcsec, NSIDE=4)",
            26047,
            "Quantifies same-source cross-correlation (r=0.4685) ignored by unpaired comparisons.",
        ),
        (
            "radio_same_source_z_corr",
            "INTEGRATED_RESULTS.json",
            "/radio/same_source_z_cross_correlation",
            "Same-source bootstrap correlation between mid-interp and nvss-interp z coefficients",
            "bright_compact_isolated_outercontrolled (10 arcsec, NSIDE=4)",
            26047,
            "Explains 1.8802x variance inflation if treated as independent channels.",
        ),
        (
            "radio_10arcsec_heldout_mse_reduction",
            "RADIO.json",
            "/crossfit/12/fractional_mse_reduction/2",
            "Heldout leave-one-NSIDE4-block-out fractional MSE reduction in spectral contrast y",
            "outer_angular (p=14) vs outer_only (p=6), 125 blocks, 10 arcsec",
            26047,
            "0.4005% heldout flux MSE reduction (76/125 blocks improved); descriptive predictive point estimate.",
        ),
        (
            "radio_5arcsec_heldout_mse_reduction",
            "RADIO.json",
            "/crossfit/5/fractional_mse_reduction/2",
            "Heldout leave-one-NSIDE4-block-out fractional MSE reduction at 5 arcsec",
            "outer_angular (p=14) vs outer_only (p=6), 125 blocks, 5 arcsec",
            25962,
            "0.3930% heldout flux MSE reduction (76/125 blocks improved).",
        ),
        (
            "radio_10arcsec_det_200mJy_overshoot_verybright",
            "RADIO.json",
            "/crossfit/13/marked_count_xyz_after_train_only_angular_correction/2",
            "Deterministic plug-in 200 mJy bright-mark z after train-only angular flux shift (verybright parent)",
            "verybright_compact_isolated_outercontrolled (n=11,099, 10 arcsec)",
            11099,
            "Preserved failure: overshoots from +0.002573 to -0.009398 due to scatter-neglecting plug-in thresholding.",
        ),
        (
            "radio_10arcsec_det_200mJy_overshoot_primary",
            "RADIO_COUNT_SCATTER.json",
            "/summaries/1/models/1/count_metrics/1/deterministic_train_only_angular_corrected_mark_xyz/2",
            "Deterministic plug-in 200 mJy bright-mark z on primary 50-1000 mJy parent",
            "outer_angular (p=14, 10 arcsec, 200 mJy threshold)",
            26047,
            "Preserved failure: sign-flip overshoot from +0.001638 to -0.002992 on primary parent.",
        ),
        (
            "radio_empcdf_10arcsec_100mJy_delta_brier",
            "RADIO_COUNT_SCATTER.json",
            "/summaries/1/models/1/count_metrics/0/delta_brier_vs_outer_only",
            "Source-weighted heldout Brier improvement (outer_angular vs outer_only) at 100 mJy",
            "empirical_CDF, outer_angular (p=14), 10 arcsec, 100 mJy",
            26047,
            "Positive source-weighted gain (+8.72e-5), while equal-block (macro) score degrades (-2.48e-4).",
        ),
        (
            "radio_empcdf_10arcsec_100mJy_macro_delta_brier",
            "RADIO_COUNT_BLOCK_INFLUENCE.json",
            "/records/4/equal_block_delta",
            "Equal-block (macro) heldout Brier change (outer_angular vs outer_only) at 100 mJy",
            "empirical_CDF, outer_angular (p=14), 10 arcsec, 100 mJy",
            26047,
            "Preserved unfavorable heterogeneity: equal-block mean degrades (-2.48e-4) despite 72/125 improved blocks.",
        ),
        (
            "radio_empcdf_10arcsec_200mJy_delta_brier",
            "RADIO_COUNT_SCATTER.json",
            "/summaries/1/models/1/count_metrics/1/delta_brier_vs_outer_only",
            "Source-weighted heldout Brier improvement (outer_angular vs outer_only) at 200 mJy",
            "empirical_CDF, outer_angular (p=14), 10 arcsec, 200 mJy",
            26047,
            "Positive source-weighted (+1.32e-4) and equal-block (+4.10e-4) Brier gain.",
        ),
        (
            "radio_trunc_accepted_fits",
            "RADIO_COUNT_TRUNCATED.json",
            "/completion/total_accepted_fits",
            "Total accepted truncated-Gaussian MLE folds across 2 radii x 2 models x 125 blocks",
            "gaussian_truncated (50-1000 mJy per-source normalization; n=25,962 at 5'' and n=26,047 at 10'')",
            None,
            "500/500 accepted, 0 failed, 0 sigma bound hits, max projected grad 2.208e-5 <= 5e-5.",
        ),
        (
            "radio_trunc_10arcsec_100mJy_brier",
            "RADIO_COUNT_TRUNCATED.json",
            "/summaries/1/models/1/count_metrics/0/brier",
            "Absolute source-weighted heldout Brier score of truncated Gaussian at 100 mJy (10 arcsec)",
            "gaussian_truncated, outer_angular (p=14), 10 arcsec, 100 mJy",
            26047,
            f"Worse than empirical-CDF (0.029213 vs 0.027994) despite lower 100 mJy count bias ({trn_bias_100:+.1f} vs {emp_bias_100:+.1f}).",
        ),
        (
            "radio_trunc_10arcsec_200mJy_pred_count",
            "RADIO_COUNT_TRUNCATED.json",
            "/summaries/1/models/1/count_metrics/1/predicted_count",
            "Predicted 200 mJy threshold count under truncated Gaussian (observed = 3995)",
            "gaussian_truncated, outer_angular (p=14), 10 arcsec, 200 mJy",
            26047,
            f"Count bias worsens to {trn_bias_200:+.1f} (vs {emp_bias_200:+.1f} empirical-CDF); do NOT attribute change to normalization alone.",
        ),
        (
            "pantheon_cf4_gp64_cid5_delta_logpred",
            "PANTHEON.json",
            "/sum_fivefold_delta_log_predictive/cid5/fixed_cf4_gp64",
            "5-fold CID-grouped heldout Delta log predictive density (fixed CF4 grouped64 vs base_no_flow)",
            "Pantheon+ 411 rows / 349 CIDs, full STAT+SYS covariance",
            411,
            "Positive in CID (+11.92) and sky (+12.91) folds, but NOT independent of CF4 SNIa training lineage.",
        ),
        (
            "pantheon_cf4_gp64_sky5_delta_logpred",
            "PANTHEON.json",
            "/sum_fivefold_delta_log_predictive/sky5/fixed_cf4_gp64",
            "5-fold sky-grouped heldout Delta log predictive density (fixed CF4 grouped64 vs base_no_flow)",
            "Pantheon+ 411 rows / 349 CIDs, full STAT+SYS covariance",
            411,
            "Grouped reconstruction ('gp' is NOT a Gaussian process); field scale is NOT f*sigma8.",
        ),
        (
            "pantheon_cf4_gp64_inner_to_outer",
            "PANTHEON.json",
            "/folds/inner_to_outer/delta_log_predictive/fixed_cf4_gp64",
            "Radial inner-to-outer extrapolation Delta log predictive density (fixed CF4 grouped64)",
            "Pantheon+ 411 rows / 349 CIDs, full STAT+SYS covariance",
            411,
            "Preserved negative extrapolation (-1.072); STF adds no stable predictive gain.",
        ),
        (
            "pantheon_cf4_gp64_bulk_nuisance_cid5",
            "PANTHEON.json",
            "/sensitivity/bulk_nuisance/sum_fivefold_delta_log_predictive/cid5/fixed_cf4_gp64",
            "5-fold CID heldout Delta log predictive after linear bulk-flow nuisance control",
            "Pantheon+ bulk-nuisance sensitivity (fixed CF4 grouped64)",
            411,
            "Drops from +11.915 to +1.049 behind bulk nuisance; bulk motion carries nearly all heldout signal.",
        ),
        (
            "pantheon_geometric_host_candidates",
            "PANTHEON_SOURCE_AUDIT.json",
            "/CF4_catalogue_lineage/candidate_counts_radius_arcsec_vs_abs_dv_kms/30/500",
            "Geometric host candidates (<=30 arcsec, |Delta cz|<=500 km/s) among 349 Pantheon+ CIDs",
            "EDD CF4 owner release (35,932 selected groups)",
            349,
            "Geometric host-candidate ledger ONLY; NOT a verified SN/distance-observation duplicate rate.",
        ),
        (
            "camb_k0p2_stf_sd_ratios",
            "INTEGRATED_RESULTS.json",
            "/camb_same_marginal_diagonalisation/0.2/five_stf_coefficients/full_over_diagonal_sd_ratio",
            "Unconditioned linear CAMB 2.0.5 full/same-marginal-diagonal SD ratios for 5 STF modes (kmax=0.2 h/Mpc)",
            "CAMB 2.0.5 unconditioned linear velocity component on 411 Pantheon+ positions",
            411,
            "Range 2.19-3.05; NOT added to/subtracted from Pantheon+ cov, NOT CF4-conditioned residual cov.",
        ),
        (
            "sdss_grand_mean_design_effect",
            "SDSS_PARENT.json",
            "/dependence/obs/trace_design_effect",
            "256 L-PICOLA parent x 8 observer grand-mean variance design effect (cluster / iid trace)",
            "SDSS_MOCK_WINDOWS.npz 32D monopole-removed diagnostic",
            2048,
            "0.98349; refutes large universal parent penalty on grand mean, NOT tail/covariance df.",
        ),
        (
            "sdss_primary_parent_rank_all",
            "SDSS_PARENT.json",
            "/calibration/both32/suffix0/data/released_sign_all/primary_suffix0_parent_rank",
            "Parent-aware primary (suffix0, 128 heldout parents) rank for SDSS released_sign_all",
            "SDSS 32D window map (128 train / 128 cal distinct parents)",
            sdss_n_all,
            "Rank 56/129 (non-extreme conditional rank under existing SDSS L-PICOLA/HOD mock windows).",
        ),
        (
            "sdss_primary_parent_rank_inmask",
            "SDSS_PARENT.json",
            "/calibration/both32/suffix0/data/released_sign_inmask/primary_suffix0_parent_rank",
            "Parent-aware primary (suffix0, 128 heldout parents) rank for SDSS released_sign_inmask",
            "SDSS 32D window map (128 train / 128 cal distinct parents)",
            sdss_n_inmask,
            "Rank 101/129 (non-extreme conditional rank; do NOT transfer to CF4/Pantheon+).",
        ),
        (
            "planck_T_L2_trace_ratio",
            "PLANCK.json",
            "/levels/2/fields/T/independent_to_paired_trace_ratio",
            "Independent-to-paired covariance trace ratio for Commander - SMICA l=2 T5 difference",
            "Planck 300 same-ID CMB+noise simulations (L=2 nuisance fit)",
            300,
            "309,644x inflation if Commander and SMICA simulations are treated as unpaired.",
        ),
        (
            "planck_global_16view_rank",
            "PLANCK.json",
            "/heldout_all16_global_max_Q_per_dof/rank",
            "Heldout 150 train / 150 cal global max Q/dof rank across 16 (L, field) views",
            "Planck Commander - SMICA same-ID CMB+noise reference bank",
            300,
            "Rank 1/151 (observed max L4_T = 296.25 vs bank max 4.29); NOT a cosmological p-value (missing foreground law).",
        ),
        (
            "camb_npz_sha256",
            "CAMB_LINEAR_PV_COMPONENT.json",
            "/component_npz/sha256",
            "SHA-256 of CAMB_LINEAR_PV_COMPONENT.npz binary velocity-covariance matrix",
            "CAMB 2.0.5 reference velocity component",
            411,
            "Verified byte-identical across disk, CAMB_LINEAR_PV_COMPONENT.json, and INTEGRATED_RESULTS.json.",
        ),
    ]

    entries: list[dict[str, Any]] = []
    for item_id, art, ptr, estimand, model, n_val, note in specs:
        val = resolve_pointer(docs[art], ptr)
        entries.append(
            {
                "id": item_id,
                "source_artifact": f"docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203/{art}",
                "json_pointer": ptr,
                "value": val,
                "estimand": estimand,
                "model": model,
                "sample_n": n_val,
                "claim_tier": "C0",
                "boundary_note": note,
            }
        )
    return entries


def build_table1_data_and_provenance(docs: dict[str, Any]) -> list[dict[str, Any]]:
    prov = docs["LOCAL_PROVENANCE_LEDGER.json"]["radio_four_catalogue_provenance"]
    rad = docs["RADIO.json"]
    cats = prov["catalogues"]
    m10 = prov["matched_parent_descriptive_provenance"]["radius_10_arcsec"]
    m5 = prov["matched_parent_descriptive_provenance"]["radius_5_arcsec"]
    matches = rad["metadata"]["matches"]
    mask_info = prov["common_mask"]

    rows = [
        {
            "catalogue": "RACS-low DR1",
            "role_in_contrast": "Lower outer frequency anchor (S_L, nu_L)",
            "frequency_MHz": cats["RACS_low"]["frequency_MHz"],
            "release_table": cats["RACS_low"]["release_table"],
            "resolution_and_epoch": cats["RACS_low"]["resolution_and_epoch"],
            "flux_standard_genealogy": cats["RACS_low"]["flux_standard_genealogy"],
            "coordinates_used": cats["RACS_low"]["coordinates_used"],
            "loaded_rows": cats["RACS_low"]["rows_loaded"],
            "reciprocal_matches_5arcsec": matches["low"]["reciprocal_within_5_arcsec"],
            "reciprocal_matches_10arcsec": matches["low"]["reciprocal_within_10_arcsec"],
            "median_match_sep_10arcsec_parent": round(m10["match_sep_arcsec_median_p95_max"]["low"][0], 3),
            "p95_match_sep_10arcsec_parent": round(m10["match_sep_arcsec_median_p95_max"]["low"][1], 3),
            "local_sha256_prefix16": cats["RACS_low"]["sha256"][:16],
            "local_bytes": cats["RACS_low"]["bytes"],
        },
        {
            "catalogue": "RACS-mid DR1",
            "role_in_contrast": "Target ASKAP band & matching anchor (S_M, nu_M)",
            "frequency_MHz": cats["RACS_mid"]["frequency_MHz"],
            "release_table": cats["RACS_mid"]["release_table"],
            "resolution_and_epoch": cats["RACS_mid"]["resolution_and_epoch"],
            "flux_standard_genealogy": cats["RACS_mid"]["flux_standard_genealogy"],
            "coordinates_used": cats["RACS_mid"]["coordinates_used"],
            "loaded_rows": cats["RACS_mid"]["rows_retained_flag_ne_2"],
            "reciprocal_matches_5arcsec": cats["RACS_mid"]["rows_retained_flag_ne_2"],
            "reciprocal_matches_10arcsec": cats["RACS_mid"]["rows_retained_flag_ne_2"],
            "median_match_sep_10arcsec_parent": 0.0,
            "p95_match_sep_10arcsec_parent": 0.0,
            "local_sha256_prefix16": cats["RACS_mid"]["sha256"][:16],
            "local_bytes": cats["RACS_mid"]["bytes"],
        },
        {
            "catalogue": "RACS-high DR1",
            "role_in_contrast": "Upper outer frequency anchor (S_H, nu_H)",
            "frequency_MHz": cats["RACS_high"]["frequency_MHz"],
            "release_table": cats["RACS_high"]["release_table"],
            "resolution_and_epoch": cats["RACS_high"]["resolution_and_epoch"],
            "flux_standard_genealogy": cats["RACS_high"]["flux_standard_genealogy"],
            "coordinates_used": cats["RACS_high"]["coordinates_used"],
            "loaded_rows": cats["RACS_high"]["rows_retained_flag_ne_2"],
            "reciprocal_matches_5arcsec": matches["high"]["reciprocal_within_5_arcsec"],
            "reciprocal_matches_10arcsec": matches["high"]["reciprocal_within_10_arcsec"],
            "median_match_sep_10arcsec_parent": round(m10["match_sep_arcsec_median_p95_max"]["high"][0], 3),
            "p95_match_sep_10arcsec_parent": round(m10["match_sep_arcsec_median_p95_max"]["high"][1], 3),
            "local_sha256_prefix16": cats["RACS_high"]["sha256"][:16],
            "local_bytes": cats["RACS_high"]["bytes"],
        },
        {
            "catalogue": "NVSS",
            "role_in_contrast": "Target VLA 1.4 GHz band (S_N, nu_N)",
            "frequency_MHz": cats["NVSS"]["frequency_MHz"],
            "release_table": cats["NVSS"]["release_table"],
            "resolution_and_epoch": cats["NVSS"]["resolution_and_epoch"],
            "flux_standard_genealogy": cats["NVSS"]["flux_standard_genealogy"],
            "coordinates_used": cats["NVSS"]["coordinates_used"],
            "loaded_rows": cats["NVSS"]["rows_loaded"],
            "reciprocal_matches_5arcsec": matches["nvss"]["reciprocal_within_5_arcsec"],
            "reciprocal_matches_10arcsec": matches["nvss"]["reciprocal_within_10_arcsec"],
            "median_match_sep_10arcsec_parent": round(m10["match_sep_arcsec_median_p95_max"]["nvss"][0], 3),
            "p95_match_sep_10arcsec_parent": round(m10["match_sep_arcsec_median_p95_max"]["nvss"][1], 3),
            "local_sha256_prefix16": cats["NVSS"]["sha256"][:16],
            "local_bytes": cats["NVSS"]["bytes"],
        },
        {
            "catalogue": "Common Fixed Parent & Mask",
            "role_in_contrast": "NSIDE=64 RING ICRS mask + compact/isolated RACS-mid 50-1000 mJy selection",
            "frequency_MHz": "887.5/1367.5/1655.5/1400.0",
            "release_table": (
                f"n_mask={mask_info['n_pixels']} px (abs(b)>10 deg, dec in [-37, 28], "
                "RACS-low cov>=0.5x med, R65 NVSS carrier); "
                f"primary 10'' n={m10['n_selected']} (hash {m10['matched_row_index_sha256'][:12]}), "
                f"5'' n={m5['n_selected']} (hash {m5['matched_row_index_sha256'][:12]})"
            ),
            "resolution_and_epoch": (
                f"dec_corr in [{m10['dec_corr_range_deg'][0]:.2f}, {m10['dec_corr_range_deg'][1]:.2f}] deg; "
                f"10'' mid flag 0/1={m10['mid_flag_counts']['0']}/{m10['mid_flag_counts']['1']}, "
                f"high flag 0/1={m10['high_flag_counts']['0']}/{m10['high_flag_counts']['1']}"
            ),
            "flux_standard_genealogy": (
                "Selection: RACS-mid in [50,1000] mJy (verybright [100,1000]); all 4 bands finite >0 & "
                "0.8<=S_tot/S_peak<=1.3; RACS-low s_code=='S'; mid/high flag!=2; isolated >30'' in all 4 bands; "
                f"beta_LH q05/q50/q95=[{m10['spectral_slope_beta_LH_q05_q50_q95'][0]:.3f}, "
                f"{m10['spectral_slope_beta_LH_q05_q50_q95'][1]:.3f}, "
                f"{m10['spectral_slope_beta_LH_q05_q50_q95'][2]:.3f}]"
            ),
            "coordinates_used": "RACS-mid (ra, dec_corr); mid dec_corr-dec [-0.36,+0.50]'', high [-0.29,+0.59]''",
            "loaded_rows": m10["n_selected"],
            "reciprocal_matches_5arcsec": m5["n_selected"],
            "reciprocal_matches_10arcsec": m10["n_selected"],
            "median_match_sep_10arcsec_parent": round(
                max(
                    m10["match_sep_arcsec_median_p95_max"]["low"][0],
                    m10["match_sep_arcsec_median_p95_max"]["high"][0],
                    m10["match_sep_arcsec_median_p95_max"]["nvss"][0],
                ),
                3,
            ),
            "p95_match_sep_10arcsec_parent": round(
                max(
                    m10["match_sep_arcsec_median_p95_max"]["low"][1],
                    m10["match_sep_arcsec_median_p95_max"]["high"][1],
                    m10["match_sep_arcsec_median_p95_max"]["nvss"][1],
                ),
                3,
            ),
            "local_sha256_prefix16": mask_info["mask_sha256"][:16],
            "local_bytes": None,
        },
    ]
    return rows


def build_table2_spectral_contrast(docs: dict[str, Any]) -> list[dict[str, Any]]:
    rad = docs["RADIO.json"]
    rows: list[dict[str, Any]] = []

    # 1. Decomposition of primary 10" NSIDE=4 bright_compact_isolated_outercontrolled (all 3 rows)
    idx_primary = _find_analysis_index(rad, 10.0, 4, "bright_compact_isolated_outercontrolled")
    an_p = rad["analyses"][idx_primary]
    for ch in an_p["rows"]:
        ci = ch.get("z_percentile_95")
        rows.append(
            {
                "section": "primary_decomposition",
                "analysis_index": idx_primary,
                "radius_arcsec": an_p["radius_arcsec"],
                "block_nside": an_p["block_nside"],
                "n_blocks": an_p["blocks"],
                "variant": an_p["variant"],
                "outcome": ch["outcome"],
                "n": an_p["n"],
                "p": an_p["p"],
                "intercept": ch["intercept"],
                "coef_x": ch["xyz"][0],
                "sd_x": ch["sd_xyz"][0],
                "coef_y": ch["xyz"][1],
                "sd_y": ch["sd_xyz"][1],
                "coef_z": ch["xyz"][2],
                "sd_z": ch["sd_xyz"][2],
                "z_ci95_low": ci[0] if ci else None,
                "z_ci95_high": ci[1] if ci else None,
                "z_cluster_t": ch["z_cluster_t"],
                "wald3": ch["wald3"],
                "z_boot_tail_frac": ch.get("z_centered_bootstrap_tail_fraction"),
            }
        )

    # 2. Sensitivity grid on outcome rows[2] (mid_minus_nvss_spectrum_adjusted)
    sens_specs = [
        (5.0, 4, "bright_compact_isolated_outercontrolled", "radius_sensitivity"),
        (10.0, 2, "bright_compact_isolated_outercontrolled", "block_scale_sensitivity"),
        (10.0, 8, "bright_compact_isolated_outercontrolled", "block_scale_sensitivity"),
        (5.0, 2, "bright_compact_isolated_outercontrolled", "block_scale_sensitivity"),
        (5.0, 8, "bright_compact_isolated_outercontrolled", "block_scale_sensitivity"),
        (10.0, 4, "verybright_compact_isolated_outercontrolled", "brightness_cut_sensitivity"),
        (5.0, 4, "verybright_compact_isolated_outercontrolled", "brightness_cut_sensitivity"),
        (10.0, 4, "bright_compact_isolated", "control_tier_sensitivity"),
        (10.0, 4, "bright_compact_isolated_controlled", "control_tier_sensitivity"),
        (10.0, 4, "bright_raw", "control_tier_sensitivity"),
        (10.0, 4, "bright_controlled", "control_tier_sensitivity"),
        (5.0, 4, "bright_compact_isolated", "control_tier_sensitivity"),
        (5.0, 4, "bright_compact_isolated_controlled", "control_tier_sensitivity"),
        (5.0, 4, "bright_raw", "control_tier_sensitivity"),
        (5.0, 4, "bright_controlled", "control_tier_sensitivity"),
    ]
    for radius, nside, variant, sec in sens_specs:
        idx = _find_analysis_index(rad, radius, nside, variant)
        an = rad["analyses"][idx]
        ch = an["rows"][2]
        ci = ch.get("z_percentile_95")
        rows.append(
            {
                "section": sec,
                "analysis_index": idx,
                "radius_arcsec": an["radius_arcsec"],
                "block_nside": an["block_nside"],
                "n_blocks": an["blocks"],
                "variant": an["variant"],
                "outcome": ch["outcome"],
                "n": an["n"],
                "p": an["p"],
                "intercept": ch["intercept"],
                "coef_x": ch["xyz"][0],
                "sd_x": ch["sd_xyz"][0],
                "coef_y": ch["xyz"][1],
                "sd_y": ch["sd_xyz"][1],
                "coef_z": ch["xyz"][2],
                "sd_z": ch["sd_xyz"][2],
                "z_ci95_low": ci[0] if ci else None,
                "z_ci95_high": ci[1] if ci else None,
                "z_cluster_t": ch["z_cluster_t"],
                "wald3": ch["wald3"],
                "z_boot_tail_frac": ch.get("z_centered_bootstrap_tail_fraction"),
            }
        )
    return rows


def build_table3_heldout_scores(docs: dict[str, Any]) -> list[dict[str, Any]]:
    scat = docs["RADIO_COUNT_SCATTER.json"]
    trunc = docs["RADIO_COUNT_TRUNCATED.json"]
    inf = docs["RADIO_COUNT_BLOCK_INFLUENCE.json"]
    rad = docs["RADIO.json"]

    # Index influence lookup by (radius, thr, metric)
    inf_map: dict[tuple[int, int, str], dict[str, Any]] = {}
    for rec in inf["records"]:
        inf_map[(int(rec["radius_arcsec"]), int(rec["threshold_mJy"]), rec["metric"])] = rec

    # Index crossfit flux improved blocks for outer_angular by radius
    flux_imp_blocks = {
        5: rad["crossfit"][_find_crossfit_index(rad, 5.0, "bright_compact_isolated_outercontrolled")][
            "improved_block_counts"
        ][2],
        10: rad["crossfit"][_find_crossfit_index(rad, 10.0, "bright_compact_isolated_outercontrolled")][
            "improved_block_counts"
        ][2],
    }

    rows: list[dict[str, Any]] = []
    # Empirical-CDF rows
    for s in scat["summaries"]:
        radius = int(s["radius_arcsec"])
        n = int(s["n"])
        base_m = s["models"][0]
        base_cm_by_thr = {int(c["threshold_mJy"]): c for c in base_m["count_metrics"]}
        for m in s["models"]:
            for cm in m["count_metrics"]:
                thr = int(cm["threshold_mJy"])
                base_cm = base_cm_by_thr[thr]
                macro_db = base_cm["macro_mean_block_brier"] - cm["macro_mean_block_brier"]
                macro_dl = cm["macro_mean_block_log_score"] - base_cm["macro_mean_block_log_score"]
                inf_b = (
                    inf_map.get((radius, thr, "delta_brier_vs_outer_only"))
                    if m["model"] == "outer_angular"
                    else None
                )
                inf_l = (
                    inf_map.get((radius, thr, "delta_log_score_vs_outer_only"))
                    if m["model"] == "outer_angular"
                    else None
                )
                rows.append(
                    {
                        "residual_family": "empirical_CDF",
                        "radius_arcsec": radius,
                        "n": n,
                        "model": m["model"],
                        "p": m["p"],
                        "threshold_mJy": thr,
                        "heldout_y_mse": m["heldout_y_mse"],
                        "flux_mse_reduction_pct": 100.0 * m["fractional_y_mse_reduction_vs_outer_only"],
                        "flux_improved_blocks_of_125": (
                            flux_imp_blocks[radius] if m["model"] == "outer_angular" else None
                        ),
                        "brier_source_weighted": cm["brier"],
                        "delta_brier_source_weighted": cm["delta_brier_vs_outer_only"],
                        "macro_block_brier": cm["macro_mean_block_brier"],
                        "delta_brier_equal_block": macro_db,
                        "improved_blocks_brier_of_125": cm["improved_block_brier_count"],
                        "log_score_source_weighted": cm["mean_log_score"],
                        "delta_log_score_source_weighted": cm["delta_log_score_vs_outer_only"],
                        "macro_block_log_score": cm["macro_mean_block_log_score"],
                        "delta_log_score_equal_block": macro_dl,
                        "improved_blocks_log_of_125": cm["improved_block_log_score_count"],
                        "delete_one_block_neg_brier": (
                            inf_b["deletions_leading_negative_delta"] if inf_b else None
                        ),
                        "delete_one_block_neg_log": (
                            inf_l["deletions_leading_negative_delta"] if inf_l else None
                        ),
                    }
                )

    # Truncated Gaussian rows
    for s in trunc["summaries"]:
        radius = int(s["radius_arcsec"])
        n = int(s["n"])
        base_m = s["models"][0]
        base_cm_by_thr = {int(c["threshold_mJy"]): c for c in base_m["count_metrics"]}
        for m in s["models"]:
            for cm in m["count_metrics"]:
                thr = int(cm["threshold_mJy"])
                base_cm = base_cm_by_thr[thr]
                macro_db = base_cm["macro_mean_block_brier"] - cm["macro_mean_block_brier"]
                macro_dl = cm["macro_mean_block_log_score"] - base_cm["macro_mean_block_log_score"]
                rows.append(
                    {
                        "residual_family": "gaussian_truncated_50_1000mJy",
                        "radius_arcsec": radius,
                        "n": n,
                        "model": m["model"],
                        "p": m["p"],
                        "threshold_mJy": thr,
                        "heldout_y_mse": None,
                        "flux_mse_reduction_pct": None,
                        "flux_improved_blocks_of_125": None,
                        "brier_source_weighted": cm["brier"],
                        "delta_brier_source_weighted": cm["delta_brier_vs_outer_only"],
                        "macro_block_brier": cm["macro_mean_block_brier"],
                        "delta_brier_equal_block": macro_db,
                        "improved_blocks_brier_of_125": cm["improved_block_brier_count"],
                        "log_score_source_weighted": cm["mean_log_score"],
                        "delta_log_score_source_weighted": cm["delta_log_score_vs_outer_only"],
                        "macro_block_log_score": cm["macro_mean_block_log_score"],
                        "delta_log_score_equal_block": macro_dl,
                        "improved_blocks_log_of_125": cm["improved_block_log_score_count"],
                        "delete_one_block_neg_brier": None,
                        "delete_one_block_neg_log": None,
                    }
                )
    return rows


def build_table4_residual_family_comparison(docs: dict[str, Any]) -> dict[str, Any]:
    cmp = docs["RADIO_TRUNCATED_CDF_COMPARISON.json"]
    rad = docs["RADIO.json"]
    rows: list[dict[str, Any]] = []
    for entry in cmp["rows"]:
        g = entry["gaussian_truncated"]
        e = entry["prior_empirical_CDF"]
        obs = int(e["observed_count"])
        rows.append(
            {
                "radius_arcsec": int(entry["radius_arcsec"]),
                "n": int(entry["n"]),
                "model": entry["model"],
                "threshold_mJy": int(entry["threshold_mJy"]),
                "observed_count": obs,
                "empcdf_brier": e["brier"],
                "trunc_brier": g["brier"],
                "trunc_minus_empcdf_brier": g["brier"] - e["brier"],
                "empcdf_log_score": e["mean_log_score"],
                "trunc_log_score": g["mean_log_score"],
                "trunc_minus_empcdf_log_score": g["mean_log_score"] - e["mean_log_score"],
                "empcdf_count_bias": e["predicted_count"] - obs,
                "trunc_count_bias": g["predicted_count"] - obs,
                "raw_observed_mark_z": e["raw_mark_xyz"][2],
                "deterministic_plugin_mark_z": e["deterministic_train_only_angular_corrected_mark_xyz"][2],
                "empcdf_obs_minus_prob_z": e["heldout_observed_minus_probability_xyz"][2],
                "trunc_obs_minus_prob_z": g["heldout_observed_minus_probability_xyz"][2],
                "trunc_worse_in_both_proper_scores": bool(
                    (g["brier"] > e["brier"]) and (g["mean_log_score"] < e["mean_log_score"])
                ),
            }
        )

    # Preserve initial deterministic 200 mJy overshoot on BOTH verybright (>=100 mJy) and primary (50-1000 mJy) parents
    det_failures = [
        {
            "parent": "verybright_compact_isolated_outercontrolled (5 arcsec, n=11,074)",
            "threshold_mJy": 200,
            "raw_mark_z": rad["crossfit"][6]["marked_count_xyz_before"][2],
            "deterministic_corrected_mark_z": rad["crossfit"][6][
                "marked_count_xyz_after_train_only_angular_correction"
            ][2],
            "failure_category": "theory/physical assumption",
            "mechanism": "Plug-in deterministic thresholding ignores conditional log-flux scatter near the 200 mJy cut and flips sign from +0.00236 to -0.00946.",
        },
        {
            "parent": "verybright_compact_isolated_outercontrolled (10 arcsec, n=11,099)",
            "threshold_mJy": 200,
            "raw_mark_z": rad["crossfit"][13]["marked_count_xyz_before"][2],
            "deterministic_corrected_mark_z": rad["crossfit"][13][
                "marked_count_xyz_after_train_only_angular_correction"
            ][2],
            "failure_category": "theory/physical assumption",
            "mechanism": "Plug-in deterministic thresholding ignores conditional log-flux scatter near the 200 mJy cut and flips sign from +0.00257 to -0.00940.",
        },
        {
            "parent": "bright_compact_isolated_outercontrolled primary (5 arcsec, n=25,962)",
            "threshold_mJy": 200,
            "raw_mark_z": docs["RADIO_COUNT_SCATTER.json"]["summaries"][0]["models"][1]["count_metrics"][1][
                "raw_mark_xyz"
            ][2],
            "deterministic_corrected_mark_z": docs["RADIO_COUNT_SCATTER.json"]["summaries"][0]["models"][1][
                "count_metrics"
            ][1]["deterministic_train_only_angular_corrected_mark_xyz"][2],
            "failure_category": "theory/physical assumption",
            "mechanism": "Even on the 50-1000 mJy primary parent, deterministic plug-in shifting overshoots from +0.00156 to -0.00304.",
        },
        {
            "parent": "bright_compact_isolated_outercontrolled primary (10 arcsec, n=26,047)",
            "threshold_mJy": 200,
            "raw_mark_z": docs["RADIO_COUNT_SCATTER.json"]["summaries"][1]["models"][1]["count_metrics"][1][
                "raw_mark_xyz"
            ][2],
            "deterministic_corrected_mark_z": docs["RADIO_COUNT_SCATTER.json"]["summaries"][1]["models"][1][
                "count_metrics"
            ][1]["deterministic_train_only_angular_corrected_mark_xyz"][2],
            "failure_category": "theory/physical assumption",
            "mechanism": "Even on the 50-1000 mJy primary parent, deterministic plug-in shifting overshoots from +0.00164 to -0.00299.",
        },
    ]
    return {
        "same_parent_identity_verified": cmp["same_parent_identity_verified"],
        "truncated_solver_completion": docs["RADIO_COUNT_TRUNCATED.json"]["completion"],
        "causal_non_separability_warning": (
            "The truncated-Gaussian revision simultaneously replaced (i) empirical residual CDF with a "
            "homoscedastic Gaussian family, (ii) per-source 50-1000 mJy truncation normalization, and "
            "(iii) OLS with truncated-Gaussian MLE coefficients. Score and count-bias changes therefore "
            "cannot be causally attributed to truncation normalization alone."
        ),
        "comparison_rows": rows,
        "deterministic_overshoot_ledger": det_failures,
    }


def build_table5_literature_differentiation(docs: dict[str, Any]) -> list[dict[str, Any]]:
    lit = {s["key"]: s for s in docs["LITERATURE_SOURCES.json"]["sources"]}
    entries = [
        (
            "wagenveld_2023",
            "Wagenveld et al. (2023)",
            "Bayesian number-count dipole estimators on NVSS, RACS-low, and other radio surveys with survey-noise/array nuisance modelling.",
            "Targets full-population sky-count cosmic dipole amplitude using count-in-cells likelihoods.",
            "R165/R166 fixes a reciprocal four-catalogue same-source matched parent (n=26,047), forms an internal four-band spectral log-flux contrast y, and evaluates spatial leave-one-block-out proper scores; makes no cosmic-dipole amplitude claim.",
        ),
        (
            "oayda_2024",
            "Oayda et al. (2024)",
            "Bayesian joint count-dipole inference combining NVSS and RACS-low; 5'' local-source crossmatching is against 2MRS/NED to remove local structure.",
            "Joint multi-catalogue number-count dipole; does not use reciprocal NVSS-to-RACS-low/mid/high four-band same-source flux contrasts.",
            "Our reciprocal 5''/10'' matching links the same radio sources across four bands (887.5/1367.5/1400/1655.5 MHz) to isolate relative inter-catalogue calibration drift and test threshold-transport scatter models.",
        ),
        (
            "wagenveld_2025",
            "Wagenveld et al. (2025)",
            "Joint NVSS, RACS, and CatWISE kinematic/residual count-dipole analysis under a shared residual dipole model.",
            "Estimates global kinematic + residual population dipoles across separate survey catalogues.",
            "Demonstrates that on matched compact/isolated sources, a spatially coherent RACS-mid vs NVSS spectral-adjusted z offset (+0.01830 ± 0.00351) persists across 5''/10'' and outer-band controls, and shows why deterministic plug-in count transport fails.",
        ),
        (
            "landstrykowski_2025",
            "Land-Strykowski et al. (2025; Corr. 2026)",
            "Cross-survey cosmic dipole tensions (CMB vs IR/radio populations), corrected in 2026 for Gaussian vs Poisson likelihood specification.",
            "Evaluates cross-survey population dipole tension and disjoint-footprint significance.",
            "Does not claim a cross-survey tension or joint p-value; instead audits same-source paired covariance (1.88x radio variance inflation; 309,644x Planck T trace inflation) and documents where full-population extrapolation is blocked.",
        ),
        (
            "bohme_2025",
            "Böhme et al. (2025)",
            "Overdispersed radio source counts and excess radio dipole detection driven by source multiplicity / non-Poisson clustering.",
            "Models number-count overdispersion in single-survey population dipoles.",
            "Complementary diagnostic on a fixed bright compact/isolated matched parent: tests conditional log-flux scatter and truncation normalization on heldout threshold-crossing probabilities rather than count-in-cells multiplicity.",
        ),
        (
            "oayda_2026",
            "Oayda et al. (2026)",
            "Simulation-based inference (SBI) of the cosmic dipole in RACS-low3 (943.5 MHz) and RACS-mid1.",
            "Uses RACS-low3 (943.5 MHz) and full-catalogue SBI for population cosmic dipole inference.",
            "Uses local RACS-low DR1 (887.5 MHz), RACS-mid DR1 (1367.5 MHz), RACS-high DR1 (1655.5 MHz), and NVSS (1400 MHz); explicitly flags RACS-low DR1 vs RACS-low3 release difference and makes no SBI population dipole claim.",
        ),
        (
            "duchesne_racshigh_2025",
            "Duchesne et al. (2025)",
            "RACS-high (1655.5 MHz) DR1 catalogue release paper documenting PKS B1934-638 flux scale and NVSS-ratio time-dependent flux-scale checks (§3.1).",
            "Survey release paper and global flux-scale validation across RACS bands.",
            "Directly informs our provenance boundary: RACS-mid and RACS-high are NOT flux-scale independent of NVSS, so our contrast y measures residual spatially structured inter-catalogue differences rather than independent absolute flux calibration.",
        ),
        (
            "hanebeck_horn_2003",
            "Hanebeck & Horn (2003); Wu et al. (2018); Koch (2021, 2025)",
            "Canonical-correlation cross-covariance cap, sharp scalar Mahalanobis envelope under unknown cross-correlations, and robust hypothesis tests with missing correlation blocks.",
            "Established general theory for bounded-correlation / unknown-offdiagonal quadratic forms.",
            "Explicit non-novelty acknowledgment: R161's canonical-correlation cap and sharp scalar envelope are isomorphic to Hanebeck & Horn (2003) after notation translation; uniform conservative chi^2 bounds require fixed known Gaussian covariance and do not certify estimated covariances or actual catalogue nulls.",
        ),
    ]
    rows: list[dict[str, Any]] = []
    for key, label, summary, scope, diff in entries:
        src = lit.get(key, {})
        urls = src.get("urls") or []
        ident = src.get("doi") or src.get("arxiv") or (urls[0] if urls else "see LITERATURE_SOURCES.json")
        rows.append(
            {
                "citation_key": key,
                "reference": label,
                "doi_or_arxiv": ident,
                "verification_status": src.get("status", "checked"),
                "closest_literature_scope": summary,
                "target_estimand_in_literature": scope,
                "exact_differentiation_and_novelty_boundary": diff,
            }
        )
    return rows


def build_table6_referee_matrix(docs: dict[str, Any]) -> list[dict[str, Any]]:
    tnc = docs["RADIO_TRUNCATED_NUMERICAL_CHECKS.json"]
    max_grad_err = max(x["max_scaled_error"] for x in tnc["analytic_gradient"])
    max_quad_err = max(x["quadrature_log_abs_error"] for x in tnc["log_cdf_quadrature"])
    s10_emp_100 = docs["RADIO_COUNT_SCATTER.json"]["summaries"][1]["models"][1]["count_metrics"][0]
    s10_emp_200 = docs["RADIO_COUNT_SCATTER.json"]["summaries"][1]["models"][1]["count_metrics"][1]
    s10_trn_100 = docs["RADIO_COUNT_TRUNCATED.json"]["summaries"][1]["models"][1]["count_metrics"][0]
    s10_trn_200 = docs["RADIO_COUNT_TRUNCATED.json"]["summaries"][1]["models"][1]["count_metrics"][1]
    emp_bias_100 = s10_emp_100["predicted_count"] - s10_emp_100["observed_count"]
    trn_bias_100 = s10_trn_100["predicted_count"] - s10_trn_100["observed_count"]
    emp_bias_200 = s10_emp_200["predicted_count"] - s10_emp_200["observed_count"]
    trn_bias_200 = s10_trn_200["predicted_count"] - s10_trn_200["observed_count"]
    return [
        {
            "id": "REF-01",
            "claim_class": "Observation",
            "statement": (
                "On the frozen 10 arcsec reciprocal four-catalogue compact/isolated matched parent "
                "(n=26,047 across 21,935 NSIDE=64 mask pixels), the outer-band-controlled spectral "
                "contrast y = ln(S_M/S_N) - [ln(nu_M/nu_N)/ln(nu_H/nu_L)] ln(S_H/S_L) has ICRS z "
                "basis coefficient +0.018298 ± 0.003510 (paired NSIDE=4 bootstrap 95% CI [+0.011630, +0.025460]); "
                "at 5 arcsec (n=25,962) it is +0.018271 ± 0.003551."
            ),
            "supporting_evidence": "RADIO.json /analyses/37/rows/2 & /analyses/16/rows/2; LOCAL_PROVENANCE_LEDGER.json matched_row_index_sha256 verified.",
            "anticipated_referee_objection": "Is this driven by mismatched sources, declination astrometry, or unpaired channel variance?",
            "boundary_and_response": (
                "Median match separations are 0.66-0.89 arcsec (p95 <= 2.05 arcsec), so tightening 10'' to 5'' "
                "removes only 85 rows (0.33%) and shifts z by 2.7e-5. Paired same-source bootstrap accounts for "
                "r=0.4685 channel correlation (1.88x variance inflation if unpaired). The coefficient is strictly "
                "a relative log-flux basis weight on the matched parent, not a full-sky gain or cosmic dipole."
            ),
            "failure_category": "not_a_failure_conditional_result",
        },
        {
            "id": "REF-02",
            "claim_class": "Observation",
            "statement": (
                "Decomposing y against the outer-band log-linear interpolation shows ICRS z = +0.000224 ± 0.003471 "
                "for RACS-mid minus interpolation and z = -0.018074 ± 0.003335 for NVSS minus interpolation."
            ),
            "supporting_evidence": "RADIO.json /analyses/37/rows/0 and /analyses/37/rows/1.",
            "anticipated_referee_objection": "Does this prove NVSS has a declination flux-scale error while RACS is exact?",
            "boundary_and_response": (
                "No. Both RACS-mid and RACS-high use PKS B1934-638 with NVSS-tied calibration checks (Duchesne et al. 2025 §3.1), "
                "and RACS-low/mid/high share ASKAP instrument/epoch/processing systematics. The decomposition locates the z offset "
                "between NVSS and the RACS-low/high anchor without identifying absolute physical origin."
            ),
            "failure_category": "not_a_failure_conditional_result",
        },
        {
            "id": "REF-03",
            "claim_class": "Descriptive predictive point estimate",
            "statement": (
                "In 125 leave-one-NSIDE4-block-out cross-validation folds on the 10 arcsec parent (n=26,047), "
                "adding the 8 angular basis terms (p=14 vs p=6 outer_only) reduces heldout log-flux contrast MSE "
                "by 0.4005% (76/125 blocks improved; 0.3930% at 5 arcsec) and improves source-weighted empirical-CDF "
                "Brier/log scores at both 100 mJy (+8.72e-5 / +1.81e-4) and 200 mJy (+1.32e-4 / +2.91e-4)."
            ),
            "supporting_evidence": "RADIO.json /crossfit/12, /crossfit/5; RADIO_COUNT_SCATTER.json; RADIO_COUNT_BLOCK_INFLUENCE.json (0/125 single-block deletions flip sign).",
            "anticipated_referee_objection": "Is the source-weighted improvement uniform across sky blocks or driven by brightness-dependent systematics?",
            "boundary_and_response": (
                "No: at 100 mJy the equal-block (macro) Brier and log scores degrade (-2.48e-4 and -6.74e-4 at 10''), "
                "demonstrating block-level heterogeneity. Adding 3 brightness-interaction terms (p=17) degrades heldout MSE "
                "(0.3755% vs 0.4005%), every source-weighted proper score, and equal-block Brier score at both thresholds, "
                "with negligible (~4-12e-6) equal-block log-score differences and no net predictive gain. No further model-family search is performed."
            ),
            "failure_category": "not_a_failure_conditional_result",
        },
        {
            "id": "REF-04",
            "claim_class": "Conditional calibration",
            "statement": (
                "Deterministic plug-in flux shifting overshoots and flips the sign of the 200 mJy directional mark z "
                "(+0.00257 -> -0.00940 on verybright n=11,099; +0.00164 -> -0.00299 on primary n=26,047 at 10 arcsec), "
                "whereas scatter-aware probabilistic threshold prediction removes the overshoot but exposes a residual-family "
                f"trade-off: properly normalized 50-1000 mJy truncated Gaussian reduces 100 mJy count bias ({emp_bias_100:+.1f} -> {trn_bias_100:+.1f}) "
                f"while worsening 200 mJy count bias ({emp_bias_200:+.1f} -> {trn_bias_200:+.1f}) and yielding worse absolute Brier and log scores than "
                "empirical-CDF in all 8 model x radius x threshold cells."
            ),
            "supporting_evidence": "RADIO.json /crossfit/6,/13; RADIO_COUNT_SCATTER.json; RADIO_COUNT_TRUNCATED.json (500/500 accepted, 0 bound hits, max grad 2.21e-5); RADIO_TRUNCATED_CDF_COMPARISON.json.",
            "anticipated_referee_objection": "Was the truncated-Gaussian failure caused by numerical optimizer non-convergence, or does truncation normalization itself hurt proper scores?",
            "boundary_and_response": (
                f"Numerical optimization is verified clean (500/500 accepted, 0 bound hits, analytic gradient matches FD to <={max_grad_err:.2e} scaled, "
                f"log-CDF quadrature error <={max_quad_err:.2e}), ruling out numerical/implementation failure. However, the truncated Gaussian "
                "changed residual family, truncation normalization, and MLE coefficients simultaneously, so the score loss reflects "
                "restricted Gaussian tail misspecification combined with those changes and cannot be isolated as a normalization-only causal effect."
            ),
            "failure_category": "theory/physical assumption",
        },
        {
            "id": "REF-05",
            "claim_class": "Unresolved physical interpretation",
            "statement": (
                "Because the matched parent selects bright compact/isolated sources in [50, 1000] mJy with flux-scale ties "
                "between RACS-mid/high and NVSS and without a full-survey selection/multiplicity forward model, these results "
                "cannot be extrapolated to a full-population radio cosmic-dipole correction or physical flux-scale attribution."
            ),
            "supporting_evidence": "LOCAL_PROVENANCE_LEDGER.json; RADIO.json metadata & control_semantics; Duchesne et al. (2025) §3.1.",
            "anticipated_referee_objection": "Can you translate z = +0.01830 into a ΔD correction to published NVSS/RACS cosmic dipoles?",
            "boundary_and_response": (
                "No — explicitly refused (P2 stop). Translating a bright matched-parent log-flux contrast into a flux-limited "
                "population dipole shift requires the unmodeled faint-end flux-ratio distribution, Eddington/Malmquist boundary "
                "crossing of unmatched/resolved/multi-component sources, and calibrated sky selection."
            ),
            "failure_category": "missing-input/provenance",
        },
        {
            "id": "REF-06",
            "claim_class": "Secondary branch boundary",
            "statement": (
                "On 411 Pantheon+ rows (349 CIDs) with full STAT+SYS covariance, fixed grouped CF4 (gp64) improves 5-fold "
                "CID (+11.915) and sky (+12.912) heldout log predictive density, but degrades radial inner->outer extrapolation "
                "(-1.072), drops to +1.049 behind a linear bulk-flow nuisance, and gains no stable STF improvement; independent "
                "confirmation and actual CF4-conditioned residual PV covariance remain unresolved in local inputs."
            ),
            "supporting_evidence": "PANTHEON.json; PANTHEON_SOURCE_AUDIT.json; LOCAL_PROVENANCE_LEDGER.json cf4_pantheon_lineage_boundary.",
            "anticipated_referee_objection": "Why not subtract the published VPEC covariance or use the 302/349 matches or CAMB linear PV matrix to build an independent test?",
            "boundary_and_response": (
                "Local EDD tables lack SN CID/IAU names and Pantheon+ lacks PGC/Nest, so 302/349 is only a geometric host-candidate "
                "count; FITS headers lack training-object lineage, so subsetting no-SNIa rows cannot remove training information from "
                "published fields. Naive full - (VPEC_group - STAT) subtraction produces 13 negative eigenvalues (lambda_min=-0.01375) and shared-CID "
                "VPEC-column subtraction yields 2 negative eigenvalues (-0.08176). CAMB 2.0.5 (STF SD ratios 2.19-3.05 at kmax=0.2) is "
                "an unconditioned linear reference component only, not a CF4-conditioned residual covariance."
            ),
            "failure_category": "missing-input/provenance",
        },
        {
            "id": "REF-07",
            "claim_class": "Secondary branch boundary",
            "statement": (
                "Existing SDSS L-PICOLA/HOD mocks (256 parents x 8 observers) give grand-mean variance design effect 0.98349 "
                "and primary parent-aware ranks 56/129 (all) and 101/129 (in-mask), while Planck same-ID Commander-SMICA "
                "simulations show 309,644x independent/paired T L=2 trace inflation and 150/150 heldout global 16-view rank 1/151; "
                "neither supports a cross-probe joint p-value or cosmological discovery."
            ),
            "supporting_evidence": "SDSS_PARENT.json; PLANCK.json; CALIBRATION.json; INTEGRATED_RESULTS.json.",
            "anticipated_referee_objection": "Does Planck rank 1/151 or synthetic calibration (30,000 MC trials) certify a calibrated cosmological anomaly?",
            "boundary_and_response": (
                "No. Planck CMB+noise simulation banks omit a complete foreground-residual law, so rank 1/151 is a conditional "
                "reference discrepancy only. SDSS mean design effect (0.98349) applies only to grand-mean variance, not tail/covariance "
                "df, and cannot be transplanted to CF4/Pantheon+. Synthetic MC validates fixed-covariance math (Hanebeck & Horn 2003 "
                "envelope) under idealized Gaussian nulls and does not certify real catalogue nulls."
            ),
            "failure_category": "missing-input/provenance",
        },
    ]


def _setup_mpl_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.0,
            "axes.titlesize": 10.0,
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "legend.fontsize": 7.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def _save_fig_pair(fig: plt.Figure, out_stem: Path) -> list[dict[str, Any]]:
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    pdf_path = out_stem.with_suffix(".pdf")
    png_path = out_stem.with_suffix(".png")
    fig.savefig(pdf_path, bbox_inches="tight", metadata={"CreationDate": None})
    fig.savefig(png_path, dpi=220, bbox_inches="tight", metadata={"Creation Time": ""})
    plt.close(fig)
    return [
        {
            "path": str(pdf_path.relative_to(REPO)),
            "format": "pdf",
            "bytes": pdf_path.stat().st_size,
            "sha256": sha256_file(pdf_path),
        },
        {
            "path": str(png_path.relative_to(REPO)),
            "format": "png",
            "bytes": png_path.stat().st_size,
            "sha256": sha256_file(png_path),
        },
    ]


def make_figure1(docs: dict[str, Any], fig_dir: Path) -> list[dict[str, Any]]:
    _setup_mpl_style()
    rad = docs["RADIO.json"]
    an_p = rad["analyses"][37]  # 10" NSIDE=4 outercontrolled

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), gridspec_kw={"width_ratios": [1.0, 1.35]})

    # Panel A: 3-channel ICRS (x, y, z) decomposition on primary 10" parent
    channels = [
        ("RACS-mid − interp", an_p["rows"][0], "#4C78A8", -0.22),
        ("NVSS − interp", an_p["rows"][1], "#E45756", 0.0),
        ("Contrast y (mid − NVSS adj.)", an_p["rows"][2], "#2A9D8F", +0.22),
    ]
    axes_idx = np.arange(3)
    for label, row, color, offset in channels:
        vals = np.array(row["xyz"], dtype=float)
        sds = np.array(row["sd_xyz"], dtype=float)
        ax1.errorbar(
            axes_idx + offset,
            vals,
            yerr=sds,
            fmt="o",
            color=color,
            capsize=3.5,
            lw=1.6,
            ms=6.0,
            label=label,
        )
        # Add 95% bootstrap percentile CI bar for z component
        if row.get("z_percentile_95"):
            lo, hi = row["z_percentile_95"]
            ax1.plot([2 + offset, 2 + offset], [lo, hi], color=color, lw=0.9, alpha=0.55)
    ax1.axhline(0.0, color="#333333", lw=0.9, ls=":")
    ax1.set_xticks(axes_idx)
    ax1.set_xticklabels(["ICRS x", "ICRS y", "ICRS z"])
    ax1.set_ylabel("Relative log-flux basis coefficient (±1 SD; thin = z 95% CI)")
    ax1.set_title("A. Channel decomposition (10\" primary, n=26,047)")
    ax1.legend(loc="lower left", frameon=True, framealpha=0.92)
    ax1.annotate(
        f"z = {an_p['rows'][2]['xyz'][2]:+.5f} ± {an_p['rows'][2]['sd_xyz'][2]:.5f}\n"
        f"paired var ratio = 1.88× (r = 0.469)",
        xy=(2.22, an_p["rows"][2]["xyz"][2]),
        xytext=(0.55, 0.0215),
        fontsize=7.8,
        bbox={"boxstyle": "round,pad=0.3", "fc": "#F4FAF9", "ec": "#2A9D8F", "lw": 0.8},
        arrowprops={"arrowstyle": "->", "color": "#2A9D8F", "lw": 0.9},
    )

    # Panel B: Sensitivity forest plot of ICRS z coefficient
    sens_items = [
        ("10\" outercontrolled (NSIDE=4, primary)", 37, "#2A9D8F"),
        ("5\" outercontrolled (NSIDE=4)", 16, "#2A9D8F"),
        ("10\" outercontrolled (NSIDE=2, 40 blk)", 36, "#52B788"),
        ("10\" outercontrolled (NSIDE=8, 431 blk)", 38, "#52B788"),
        ("10\" verybright 100–1000 mJy outerctrl (n=11,099)", 40, "#4C78A8"),
        ("5\" verybright 100–1000 mJy outerctrl (n=11,074)", 19, "#4C78A8"),
        ("10\" compact/isolated no outerctrl (p=9)", 28, "#F58518"),
        ("10\" compact/isolated 4-band ctrl (p=16)", 31, "#F58518"),
        ("10\" bright_raw (n=63,488, p=9)", 22, "#8C564B"),
        ("10\" bright_controlled (n=63,488, p=16)", 25, "#8C564B"),
    ]
    y_pos = np.arange(len(sens_items))[::-1]
    for yp, (lbl, idx, color) in zip(y_pos, sens_items):
        r2 = rad["analyses"][idx]["rows"][2]
        z_val = r2["xyz"][2]
        z_sd = r2["sd_xyz"][2]
        ax2.errorbar(z_val, yp, xerr=z_sd, fmt="s", color=color, capsize=3, lw=1.4, ms=5.2)
        if r2.get("z_percentile_95"):
            lo, hi = r2["z_percentile_95"]
            ax2.plot([lo, hi], [yp, yp], color=color, lw=0.85, alpha=0.5)
    ax2.axvline(0.0, color="#333333", lw=0.9, ls=":")
    ax2.axvline(an_p["rows"][2]["xyz"][2], color="#2A9D8F", lw=0.8, ls="--", alpha=0.6)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([x[0] for x in sens_items])
    ax2.set_xlabel("ICRS z coefficient (±1 SD: NSIDE=4 paired boot, NSIDE=2/8 CR1; thin = 95% CI)")
    ax2.set_title("B. Matching-radius, block-scale, flux-cut & control sensitivity")
    ax2.set_xlim(-0.002, 0.029)

    fig.suptitle(
        "C0 Diagnostic: Same-Source Four-Catalogue Radio Spectral Contrast (NOT a Cosmic Dipole Amplitude)",
        fontsize=10.5,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    return _save_fig_pair(fig, fig_dir / "fig1_radio_contrast_and_variants")


def make_figure2(docs: dict[str, Any], fig_dir: Path) -> list[dict[str, Any]]:
    _setup_mpl_style()
    scat = docs["RADIO_COUNT_SCATTER.json"]
    trunc = docs["RADIO_COUNT_TRUNCATED.json"]
    rad = docs["RADIO.json"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.4, 4.7))

    # Panel A: Source-weighted (micro) vs equal-block (macro) Delta Brier (x1e4) at 10" and 5"
    # Positive = improvement over outer_only (p=6)
    labels_a = [
        "100 mJy\nEmpCDF\n(p=14)",
        "100 mJy\nEmpCDF\n(p=17)",
        "100 mJy\nTruncG\n(p=14)",
        "200 mJy\nEmpCDF\n(p=14)",
        "200 mJy\nEmpCDF\n(p=17)",
        "200 mJy\nTruncG\n(p=14)",
    ]
    s10_e = scat["summaries"][1]
    s10_t = trunc["summaries"][1]
    micro_vals = [
        s10_e["models"][1]["count_metrics"][0]["delta_brier_vs_outer_only"],
        s10_e["models"][2]["count_metrics"][0]["delta_brier_vs_outer_only"],
        s10_t["models"][1]["count_metrics"][0]["delta_brier_vs_outer_only"],
        s10_e["models"][1]["count_metrics"][1]["delta_brier_vs_outer_only"],
        s10_e["models"][2]["count_metrics"][1]["delta_brier_vs_outer_only"],
        s10_t["models"][1]["count_metrics"][1]["delta_brier_vs_outer_only"],
    ]
    macro_vals = [
        s10_e["models"][0]["count_metrics"][0]["macro_mean_block_brier"]
        - s10_e["models"][1]["count_metrics"][0]["macro_mean_block_brier"],
        s10_e["models"][0]["count_metrics"][0]["macro_mean_block_brier"]
        - s10_e["models"][2]["count_metrics"][0]["macro_mean_block_brier"],
        s10_t["models"][0]["count_metrics"][0]["macro_mean_block_brier"]
        - s10_t["models"][1]["count_metrics"][0]["macro_mean_block_brier"],
        s10_e["models"][0]["count_metrics"][1]["macro_mean_block_brier"]
        - s10_e["models"][1]["count_metrics"][1]["macro_mean_block_brier"],
        s10_e["models"][0]["count_metrics"][1]["macro_mean_block_brier"]
        - s10_e["models"][2]["count_metrics"][1]["macro_mean_block_brier"],
        s10_t["models"][0]["count_metrics"][1]["macro_mean_block_brier"]
        - s10_t["models"][1]["count_metrics"][1]["macro_mean_block_brier"],
    ]
    xa = np.arange(len(labels_a))
    w = 0.36
    ax1.bar(xa - w / 2, np.array(micro_vals) * 1e4, width=w, color="#2A9D8F", label="Source-weighted (micro)")
    ax1.bar(xa + w / 2, np.array(macro_vals) * 1e4, width=w, color="#E76F51", label="Equal-block (macro)")
    ax1.axhline(0.0, color="#222222", lw=0.9)
    ax1.set_xticks(xa)
    ax1.set_xticklabels(labels_a, fontsize=7.4)
    ax1.set_ylabel("Δ Brier vs outer_only (×10⁻⁴; >0 improves)")
    ax1.set_title("A. Micro vs equal-block proper score (10\")")
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92)

    # Panel B: Count bias (predicted - observed) and absolute Brier trade-off (EmpCDF vs Truncated Gaussian, outer_angular)
    cells = [
        ("5\" 100mJy", 0, 0),
        ("10\" 100mJy", 1, 0),
        ("5\" 200mJy", 0, 1),
        ("10\" 200mJy", 1, 1),
    ]
    xb = np.arange(len(cells))
    emp_bias = [
        scat["summaries"][r]["models"][1]["count_metrics"][c]["predicted_count"]
        - scat["summaries"][r]["models"][1]["count_metrics"][c]["observed_count"]
        for _, r, c in cells
    ]
    trn_bias = [
        trunc["summaries"][r]["models"][1]["count_metrics"][c]["predicted_count"]
        - trunc["summaries"][r]["models"][1]["count_metrics"][c]["observed_count"]
        for _, r, c in cells
    ]
    emp_brier = [
        scat["summaries"][r]["models"][1]["count_metrics"][c]["brier"] for _, r, c in cells
    ]
    trn_brier = [
        trunc["summaries"][r]["models"][1]["count_metrics"][c]["brier"] for _, r, c in cells
    ]
    ax2.bar(xb - w / 2, emp_bias, width=w, color="#4C78A8", label="Empirical-CDF (better Brier/log)")
    ax2.bar(xb + w / 2, trn_bias, width=w, color="#E45756", label="Truncated Gauss (worse Brier/log)")
    for i in range(len(cells)):
        diff_b = (trn_brier[i] - emp_brier[i]) * 1e3
        top_y = max(emp_bias[i], trn_bias[i])
        ax2.text(
            xb[i],
            top_y + 8.0,
            f"ΔBrier(T−E)\n+{diff_b:.2f}e-3",
            ha="center",
            va="bottom",
            fontsize=7.2,
            color="#9B2226",
        )
    ax2.axhline(0.0, color="#222222", lw=0.9)
    ax2.set_xticks(xb)
    ax2.set_xticklabels([c[0] for c in cells])
    ax2.set_ylim(0, 265)
    ax2.set_ylabel("Count bias: predicted − observed (sources)")
    ax2.set_title("B. Count-bias vs proper-score trade-off (p=14)")
    ax2.legend(loc="upper left", frameon=True, framealpha=0.92)

    # Panel C: Directional z mark transport — preserving deterministic 200 mJy overshoot
    c_labels = [
        "100 mJy\nprimary\n(n=26,047)",
        "200 mJy\nprimary\n(n=26,047)",
        "200 mJy\nverybright\n(n=11,099)",
    ]
    xc = np.arange(len(c_labels))
    raw_z = [
        s10_e["models"][1]["count_metrics"][0]["raw_mark_xyz"][2],
        s10_e["models"][1]["count_metrics"][1]["raw_mark_xyz"][2],
        rad["crossfit"][13]["marked_count_xyz_before"][2],
    ]
    det_z = [
        s10_e["models"][1]["count_metrics"][0]["deterministic_train_only_angular_corrected_mark_xyz"][2],
        s10_e["models"][1]["count_metrics"][1]["deterministic_train_only_angular_corrected_mark_xyz"][2],
        rad["crossfit"][13]["marked_count_xyz_after_train_only_angular_correction"][2],
    ]
    emp_res_z = [
        s10_e["models"][1]["count_metrics"][0]["heldout_observed_minus_probability_xyz"][2],
        s10_e["models"][1]["count_metrics"][1]["heldout_observed_minus_probability_xyz"][2],
        np.nan,
    ]
    trn_res_z = [
        s10_t["models"][1]["count_metrics"][0]["heldout_observed_minus_probability_xyz"][2],
        s10_t["models"][1]["count_metrics"][1]["heldout_observed_minus_probability_xyz"][2],
        np.nan,
    ]
    ax3.scatter(xc - 0.18, raw_z, marker="o", s=55, color="#555555", label="Raw observed mark z", zorder=4)
    ax3.scatter(xc - 0.06, det_z, marker="X", s=70, color="#D62728", label="Deterministic plug-in z (overshoots)", zorder=5)
    ax3.scatter(xc[:2] + 0.08, emp_res_z[:2], marker="s", s=55, color="#4C78A8", label="EmpCDF (obs − prob) z", zorder=4)
    ax3.scatter(xc[:2] + 0.20, trn_res_z[:2], marker="^", s=58, color="#F58518", label="TruncG (obs − prob) z", zorder=4)
    for i in range(3):
        ax3.annotate(
            "",
            xy=(xc[i] - 0.06, det_z[i]),
            xytext=(xc[i] - 0.18, raw_z[i]),
            arrowprops={"arrowstyle": "->", "color": "#D62728", "lw": 1.0, "alpha": 0.7},
        )
    ax3.axhline(0.0, color="#222222", lw=0.9, ls=":")
    ax3.set_xticks(xc)
    ax3.set_xticklabels(c_labels)
    ax3.set_ylabel("Directional mark or residual z component (10\")")
    ax3.set_title("C. Deterministic 200 mJy overshoot vs probabilistic residuals")
    ax3.set_ylim(-0.0118, 0.0125)
    ax3.legend(loc="lower left", frameon=True, framealpha=0.92, fontsize=7.2)

    fig.suptitle(
        "C0 Heldout Evaluation (125 NSIDE=4 Folds): Score Heterogeneity, Family Trade-Offs & Deterministic Overshoot",
        fontsize=10.5,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    return _save_fig_pair(fig, fig_dir / "fig2_heldout_scores_and_transport_failures")


def make_figure3(docs: dict[str, Any], fig_dir: Path) -> list[dict[str, Any]]:
    _setup_mpl_style()
    integ = docs["INTEGRATED_RESULTS.json"]
    pan = docs["PANTHEON.json"]
    sdss = docs["SDSS_PARENT.json"]
    planck = docs["PLANCK.json"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.4, 4.6))

    # Panel A: Separate-probe paired/correlated variance ratios (log scale)
    camb_var_ratios = integ["camb_same_marginal_diagonalisation"]["0.2"]["five_stf_coefficients"][
        "full_over_diagonal_variance_ratio"
    ]
    probe_names = [
        "SDSS grand-mean\ncluster/iid",
        "Radio z\nunpaired/paired",
        "CAMB k=0.2 STF\nmin..max full/diag",
        "Planck L=2 T\nunpaired/paired",
    ]
    probe_vals = [
        integ["sdss"]["grand_mean_variance_ratio_cluster_to_iid"],
        integ["radio"]["independent_to_paired_z_variance_ratio"],
        float(np.median(camb_var_ratios)),
        integ["planck"]["T_L2_independent_to_paired_trace_ratio"],
    ]
    colors_a = ["#4C78A8", "#2A9D8F", "#F58518", "#9B2226"]
    xa = np.arange(len(probe_names))
    ax1.bar(xa, probe_vals, color=colors_a, width=0.55)
    ax1.errorbar(
        [2],
        [probe_vals[2]],
        yerr=[[probe_vals[2] - min(camb_var_ratios)], [max(camb_var_ratios) - probe_vals[2]]],
        fmt="none",
        ecolor="#222222",
        capsize=4,
        lw=1.3,
    )
    ax1.set_yscale("log")
    ax1.axhline(1.0, color="#333333", lw=0.9, ls=":")
    for i, v in enumerate(probe_vals):
        if i == 2:
            top_v = max(camb_var_ratios)
            ax1.text(i, top_v * 1.45, f"{min(camb_var_ratios):.1f}–{max(camb_var_ratios):.1f}×", ha="center", va="bottom", fontsize=7.4)
        else:
            txt = f"{v:.3f}×" if v < 10 else f"{v:,.0f}×"
            ax1.text(i, v * 1.4, txt, ha="center", va="bottom", fontsize=7.6)
    ax1.set_xticks(xa)
    ax1.set_xticklabels(probe_names, fontsize=7.6)
    ax1.set_ylim(0.4, 1.5e6)
    ax1.set_ylabel("Variance ratio (log scale; separate diagnostics)")
    ax1.set_title("A. Dependence diagnostics (NOT a joint likelihood)")

    # Panel B: Pantheon+ x CF4 heldout Delta log predictive across splits
    splits = ["CID 5-fold", "Sky 5-fold", "Bulk-nuisance\nCID 5-fold", "Radial\ninner→outer"]
    xb = np.arange(len(splits))
    models_b = [
        (
            "fixed_cf4_gp64 (grouped)",
            [
                pan["sum_fivefold_delta_log_predictive"]["cid5"]["fixed_cf4_gp64"],
                pan["sum_fivefold_delta_log_predictive"]["sky5"]["fixed_cf4_gp64"],
                pan["sensitivity"]["bulk_nuisance"]["sum_fivefold_delta_log_predictive"]["cid5"][
                    "fixed_cf4_gp64"
                ],
                pan["folds"]["inner_to_outer"]["delta_log_predictive"]["fixed_cf4_gp64"],
            ],
            "#2A9D8F",
        ),
        (
            "fixed_cf4_gp64 + STF",
            [
                pan["sum_fivefold_delta_log_predictive"]["cid5"]["fixed_cf4_gp64_stf"],
                pan["sum_fivefold_delta_log_predictive"]["sky5"]["fixed_cf4_gp64_stf"],
                pan["sensitivity"]["bulk_nuisance"]["sum_fivefold_delta_log_predictive"]["cid5"][
                    "fixed_cf4_gp64_stf"
                ],
                pan["folds"]["inner_to_outer"]["delta_log_predictive"]["fixed_cf4_gp64_stf"],
            ],
            "#4C78A8",
        ),
        (
            "fixed_released_zHD",
            [
                pan["sum_fivefold_delta_log_predictive"]["cid5"]["fixed_released_zHD"],
                pan["sum_fivefold_delta_log_predictive"]["sky5"]["fixed_released_zHD"],
                pan["sensitivity"]["bulk_nuisance"]["sum_fivefold_delta_log_predictive"]["cid5"][
                    "fixed_released_zHD"
                ],
                pan["folds"]["inner_to_outer"]["delta_log_predictive"]["fixed_released_zHD"],
            ],
            "#F58518",
        ),
    ]
    wb = 0.25
    for k, (mlbl, mvals, mcol) in enumerate(models_b):
        ax2.bar(xb + (k - 1) * wb, mvals, width=wb, color=mcol, label=mlbl)
    ax2.axhline(0.0, color="#222222", lw=0.9)
    ax2.set_xticks(xb)
    ax2.set_xticklabels(splits, fontsize=7.8)
    ax2.set_ylabel("Heldout Δ log predictive vs base_no_flow")
    ax2.set_title("B. Pantheon+×CF4 (411 rows; lineage unresolved)")
    ax2.legend(loc="upper right", frameon=True, framealpha=0.92, fontsize=7.4)

    # Panel C: Conditional rank fractions (SDSS parent-aware vs Planck 150/150 heldout)
    rank_items = [
        (
            "SDSS both32 all\n(56/129)",
            sdss["calibration"]["both32"]["suffix0"]["data"]["released_sign_all"][
                "primary_suffix0_parent_rank"
            ],
            "#4C78A8",
        ),
        (
            "SDSS both32 mask\n(101/129)",
            sdss["calibration"]["both32"]["suffix0"]["data"]["released_sign_inmask"][
                "primary_suffix0_parent_rank"
            ],
            "#4C78A8",
        ),
        (
            "SDSS dipole12 all\n(97/129)",
            sdss["calibration"]["dipole12"]["suffix0"]["data"]["released_sign_all"][
                "primary_suffix0_parent_rank"
            ],
            "#72B7B2",
        ),
        (
            "SDSS stf20 all\n(102/129)",
            sdss["calibration"]["stf20"]["suffix0"]["data"]["released_sign_all"][
                "primary_suffix0_parent_rank"
            ],
            "#72B7B2",
        ),
        (
            "Planck 16-view*\n(1/151; no FG law)",
            planck["heldout_all16_global_max_Q_per_dof"]["rank"],
            "#D62728",
        ),
    ]
    yc = np.arange(len(rank_items))[::-1]
    fracs = [r[1][0] / r[1][1] for r in rank_items]
    ax3.barh(yc, fracs, color=[r[2] for r in rank_items], height=0.58)
    ax3.axvline(0.05, color="#333333", lw=0.9, ls="--", label="0.05 reference line")
    for yp, fr, item in zip(yc, fracs, rank_items):
        x_txt = max(fr + 0.02, 0.075)
        ax3.text(x_txt, yp, f"{item[1][0]}/{item[1][1]} ({fr:.3f})", va="center", fontsize=7.6)
    ax3.set_yticks(yc)
    ax3.set_yticklabels([r[0] for r in rank_items], fontsize=7.6)
    ax3.set_xlim(0.0, 1.12)
    ax3.legend(loc="lower right", frameon=True, framealpha=0.92, fontsize=7.3)
    ax3.set_xlabel("Conditional rank / denominator (NOT cosmological p-value)")
    ax3.set_title("C. Conditional reference ranks (SDSS & Planck)")

    fig.suptitle(
        "C0 Secondary-Branch Diagnostics & Unresolved Boundaries (Separate Probes; Zero Joint p-Value)",
        fontsize=10.5,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    return _save_fig_pair(fig, fig_dir / "fig3_dependence_and_secondary_diagnostics")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"Refusing to write empty CSV: {path}")
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return {
        "path": str(path.relative_to(REPO)),
        "rows": len(rows),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def build_figure_manifest(
    fig_records: dict[str, list[dict[str, Any]]],
    input_meta: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    return {
        "schema": "htt.r166.figure_manifest/1",
        "owner": "obsstat",
        "claim_tier": "C0",
        "artifact_mode": "observational_diagnostic_summary",
        "transfer_source": "empirical_proxy",
        "null_status": "paired_spatial_bootstrap_cr1_and_heldout_cv_only_no_physical_survey_null",
        "covariance_status": "paired_block_bootstrap_cr1_and_released_working_covariances_only",
        "allowed_use": [
            "Narrow C0 observational/methodological publication figures documenting R165 same-source radio contrasts, heldout score trade-offs, deterministic overshoot, and secondary-branch boundaries",
        ],
        "forbidden_uses": [
            "Full-population radio cosmic-dipole correction or cosmic dipole amplitude claim",
            "Bianchi family identification or native BASS solver attribution",
            "Joint cross-probe cosmological p-value or independent CF4-Pantheon+ confirmation",
        ],
        "transfer_note": "Purely observational/statistical multi-catalogue diagnostic; zero Bianchi Boltzmann transfer or native BASS solver output.",
        "generating_script": "scripts/r166/build_radio_publication_unit.py",
        "generating_command": GENERATE_CMD,
        "figures": [
            {
                "id": "fig1_radio_contrast_and_variants",
                "title": "Same-Source Four-Catalogue Radio Spectral Contrast Decomposition and Robustness",
                "owner": "obsstat",
                "claim_tier": "C0",
                "artifact_mode": "observational_diagnostic_summary",
                "transfer_source": "empirical_proxy",
                "null_status": "paired_spatial_bootstrap_NSIDE4_and_CR1_NSIDE2_8_not_physical_survey_null",
                "covariance_status": "paired_block_bootstrap_20000_draws_NSIDE4_and_CR1_sandwich_NSIDE2_8",
                "allowed_use": [
                    "Reporting same-source matched-parent relative log-flux contrast coefficients and paired spatial-bootstrap uncertainty",
                    "Demonstrating stability across 5/10 arcsec reciprocal matching, NSIDE=2/4/8 blocks, brightness cuts, and outer-band controls",
                ],
                "forbidden_uses": [
                    "Quoting z=+0.01830 as a cosmic radio dipole amplitude or full-sky gain law",
                    "Claiming physical flux-scale independence between RACS-mid/high and NVSS",
                    "Bianchi family identification or calibrated cosmological p-value",
                ],
                "source_inputs": [
                    input_meta["R165/RADIO.json"],
                    input_meta["R165/INTEGRATED_RESULTS.json"],
                    input_meta["R166/LOCAL_PROVENANCE_LEDGER.json"],
                ],
                "outputs": fig_records["fig1"],
            },
            {
                "id": "fig2_heldout_scores_and_transport_failures",
                "title": "Heldout Proper-Score Heterogeneity, Residual-Family Trade-Offs, and Deterministic 200 mJy Overshoot",
                "owner": "obsstat",
                "claim_tier": "C0",
                "artifact_mode": "observational_diagnostic_summary",
                "transfer_source": "empirical_proxy",
                "null_status": "leave_one_NSIDE4_block_out_cross_validation_125_blocks",
                "covariance_status": "descriptive_fixed_prediction_block_influence_only",
                "allowed_use": [
                    "Comparing source-weighted vs equal-block proper scores on the frozen 50-1000 mJy parent",
                    "Documenting empirical-CDF vs properly normalized 50-1000 mJy truncated Gaussian trade-offs and deterministic plug-in 200 mJy overshoot",
                ],
                "forbidden_uses": [
                    "Attributing truncated-Gaussian vs empirical-CDF differences causally to truncation normalization alone",
                    "Extrapolating matched-parent threshold probabilities to full-survey cosmic dipole corrections",
                ],
                "source_inputs": [
                    input_meta["R165/RADIO.json"],
                    input_meta["R165/RADIO_COUNT_SCATTER.json"],
                    input_meta["R165/RADIO_COUNT_TRUNCATED.json"],
                    input_meta["R165/RADIO_TRUNCATED_CDF_COMPARISON.json"],
                    input_meta["R165/RADIO_COUNT_BLOCK_INFLUENCE.json"],
                ],
                "outputs": fig_records["fig2"],
            },
            {
                "id": "fig3_dependence_and_secondary_diagnostics",
                "title": "Paired-Dependence Diagnostics and Secondary-Branch Boundaries (Pantheon+xCF4, CAMB, SDSS, Planck)",
                "owner": "obsstat",
                "claim_tier": "C0",
                "artifact_mode": "observational_diagnostic_summary",
                "transfer_source": "empirical_proxy",
                "null_status": "separate_probe_conditional_diagnostics_no_joint_null_or_foreground_law",
                "covariance_status": "released_working_covariances_and_unconditioned_linear_reference_only",
                "allowed_use": [
                    "Illustrating separate-probe dependence scales and explicit boundary conditions blocking cross-probe combination",
                    "Documenting Pantheon+xCF4 radial CV drop, SDSS parent-aware ranks, and Planck foreground-incomplete reference rank",
                ],
                "forbidden_uses": [
                    "Forming a joint cross-probe p-value or cosmological discovery claim",
                    "Treating CAMB linear PV matrix as CF4-conditioned residual covariance",
                    "Treating Planck 1/151 rank as calibrated cosmological significance",
                ],
                "source_inputs": [
                    input_meta["R165/INTEGRATED_RESULTS.json"],
                    input_meta["R165/PANTHEON.json"],
                    input_meta["R165/SDSS_PARENT.json"],
                    input_meta["R165/PLANCK.json"],
                    input_meta["R165/CAMB_LINEAR_PV_COMPONENT.json"],
                ],
                "outputs": fig_records["fig3"],
            },
        ],
    }


def _md_cell(val: Any) -> str:
    return str(val).replace("|", r"\|")


def render_english_package(
    docs: dict[str, Any],
    t1: list[dict[str, Any]],
    t2: list[dict[str, Any]],
    t3: list[dict[str, Any]],
    t4_bundle: dict[str, Any],
    t5: list[dict[str, Any]],
    t6: list[dict[str, Any]],
    fig_manifest: dict[str, Any],
) -> str:
    seals = docs["LOCAL_PROVENANCE_LEDGER.json"]["r165_and_session_seals"]
    cf4_b = docs["LOCAL_PROVENANCE_LEDGER.json"]["cf4_pantheon_lineage_boundary"]
    rad = docs["RADIO.json"]
    an_p = rad["analyses"][37]
    an_5 = rad["analyses"][16]
    integ = docs["INTEGRATED_RESULTS.json"]
    pan = docs["PANTHEON.json"]
    sdss = docs["SDSS_PARENT.json"]
    planck = docs["PLANCK.json"]
    tnc = docs["RADIO_TRUNCATED_NUMERICAL_CHECKS.json"]
    nu_L, nu_M, nu_H, nu_N = rad["frequencies_MHz"]
    w_spec = math.log(nu_M / nu_N) / math.log(nu_H / nu_L)
    max_grad_err = max(x["max_scaled_error"] for x in tnc["analytic_gradient"])
    max_quad_err = max(x["quadrature_log_abs_error"] for x in tnc["log_cdf_quadrature"])
    t3_e10_100 = [
        r for r in t3
        if r["residual_family"] == "empirical_CDF" and r["radius_arcsec"] == 10
        and r["model"] == "outer_angular" and r["threshold_mJy"] == 100
    ][0]
    t3_t10_100 = [
        r for r in t3
        if r["residual_family"] == "gaussian_truncated_50_1000mJy" and r["radius_arcsec"] == 10
        and r["model"] == "outer_angular" and r["threshold_mJy"] == 100
    ][0]
    t4_10_100 = [
        r for r in t4_bundle["comparison_rows"]
        if r["radius_arcsec"] == 10 and r["model"] == "outer_angular" and r["threshold_mJy"] == 100
    ][0]
    t4_10_200 = [
        r for r in t4_bundle["comparison_rows"]
        if r["radius_arcsec"] == 10 and r["model"] == "outer_angular" and r["threshold_mJy"] == 200
    ][0]

    lines: list[str] = []
    lines.append("# Narrow Observational & Methodological Publication Unit: Same-Source Four-Catalogue Radio Spectral Contrast and Heldout Threshold-Transport Audit (R166 / Post-R165 Closure)")
    lines.append("")
    lines.append("> **Claim Tier & Scope (`C0` Diagnostic / Methodological Unit):** This document packages the closed R165 observational/statistical evidence without starting a new discovery loop, refitting models, or downloading external data. All radio quantities are **relative log-flux basis coefficients and heldout predictive diagnostics** on a fixed reciprocal four-catalogue compact/isolated parent (`RACS-mid 50–1000 mJy`, `21,935` `NSIDE=64` pixels). They are **not** full-sky flux-gain laws, cosmic radio dipole amplitudes, full-population dipole corrections, Bianchi family identifications, or calibrated cosmological p-values.")
    lines.append("")
    lines.append("## 0. Provenance Anchor & Byte-Identity Verification")
    lines.append("")
    lines.append(f"- **Active branch:** `{seals['branch']}`")
    lines.append(f"- **R165 start commit:** `{seals['r165_start_commit']}`")
    lines.append(f"- **Sealed R165 final commit:** `{seals['r165_final_commit']}` (`{seals['r165_final_commit_log']}`)")
    lines.append(f"- **R165 `RUN_MANIFEST.json` SHA-256:** `{seals['run_manifest_sha256']}` (`{seals['run_manifest_source_count']}/{seals['run_manifest_source_count']}` source hashes and `{seals['run_manifest_artifact_count']}/{seals['run_manifest_artifact_count']}` artifact hashes verified; `0` mismatches)")
    lines.append(f"- **R165 `CLOSEOUT.json` SHA-256:** `{seals['closeout_sha256']}` (`{seals['closeout_document_count']}/{seals['closeout_document_count']}` document hashes verified; `0` mismatches)")
    lines.append(f"- **`CAMB_LINEAR_PV_COMPONENT.npz` SHA-256:** `{seals['camb_npz_sha256']['disk']}` (matched across disk, source JSON, and `INTEGRATED_RESULTS.json`)")
    lines.append(f"- **R78 `INTEGRATED_DAG.json`:** `{seals['r78_dag']['sha256']}` (`{seals['r78_dag']['node_count']}` nodes, `{seals['r78_dag']['edge_count']}` edges, `NEXT_ID={seals['r78_dag']['next_action_id']}`; untouched)")
    lines.append(f"- **Pre-existing dirty paths (`/home/cosmosapjw/htt_r165_session_20261203/STATE.json`):** `{seals['preexisting_dirty_preservation']['n_initial_dirty_paths']}/15` preserved untouched.")
    lines.append("- **Reuse decision:** Because every R165 input, script, and output hash is byte-identical, R165's numerical runs are reused directly without habit re-execution. All tables and figures below trace via RFC 6901 JSON pointers in `PUBLICATION_TABLES_AND_PROVENANCE.json`.")
    lines.append("")

    # Section 1: Table 1
    lines.append("## 1. Estimand, Four-Catalogue Data & Flux-Standard Genealogy (P0.1 & P1)")
    lines.append("")
    lines.append("We study the fixed same-source four-band spectral contrast evaluated on reciprocal matches anchored to `RACS-mid` (`1367.5 MHz`):")
    lines.append("")
    lines.append("$$")
    lines.append(r"y = \ln\!\left(\frac{S_M}{S_N}\right) - \frac{\ln(\nu_M / \nu_N)}{\ln(\nu_H / \nu_L)}\,\ln\!\left(\frac{S_H}{S_L}\right),")
    lines.append("$$")
    lines.append("")
    lines.append(
        f"with nominal band frequencies $\\nu_L = {nu_L:.1f}\\,\\mathrm{{MHz}}$ (`RACS-low DR1`), "
        f"$\\nu_M = {nu_M:.1f}\\,\\mathrm{{MHz}}$ (`RACS-mid DR1`), $\\nu_N = {nu_N:.1f}\\,\\mathrm{{MHz}}$ (`NVSS`), "
        f"and $\\nu_H = {nu_H:.1f}\\,\\mathrm{{MHz}}$ (`RACS-high DR1`), giving fixed spectral interpolation weight "
        f"$\\ln(\\nu_M/\\nu_N)/\\ln(\\nu_H/\\nu_L) = {w_spec:.7f}$."
    )
    lines.append("")
    lines.append("### Table 1 — Data, Flux-Standard Genealogy, Reciprocal Matching, and Fixed Mask (`tables/T1_data_and_provenance.csv`)")
    lines.append("")
    lines.append("| Catalogue | Role | $\\nu$ (MHz) | Release Table & Mask/Selection | Resolution & Epoch | Flux-Standard Genealogy | Loaded Rows | 5\" / 10\" Reciprocal Matches | 10\" Parent Sep. Med / p95 (arcsec) | Local SHA-256 (16) |")
    lines.append("|---|---|---:|---|---|---|---:|---:|---:|---|")
    for r in t1:
        lines.append(
            f"| {_md_cell(r['catalogue'])} | {_md_cell(r['role_in_contrast'])} | {_md_cell(r['frequency_MHz'])} | "
            f"{_md_cell(r['release_table'])} | {_md_cell(r['resolution_and_epoch'])} | "
            f"{_md_cell(r['flux_standard_genealogy'])} | {r['loaded_rows']:,} | "
            f"{r['reciprocal_matches_5arcsec']:,} / {r['reciprocal_matches_10arcsec']:,} | "
            f"{r['median_match_sep_10arcsec_parent']:.3f} / {r['p95_match_sep_10arcsec_parent']:.3f} | "
            f"`{r['local_sha256_prefix16']}` |"
        )
    lines.append("")
    lines.append("**Local P1 provenance findings (`LOCAL_PROVENANCE_LEDGER.json`):**")
    lines.append("1. **Flux-scale non-independence:** `RACS-mid` and `RACS-high` use PKS B1934-638 as primary calibrator with SUMSS/NVSS crossmatch flux-scale ties (`Duchesne et al. 2025`, PASA 42 e038 §3.1). Thus $y$ measures residual spatially structured inter-catalogue differences rather than an independent absolute flux-scale test.")
    lines.append("2. **Release identity:** Local `RACS-low` is DR1 `AS110.racs_dr1_sources_galacticcut_v2021_08_v01` (`887.5 MHz`, `25\"`, `Thisversion=v1`, `Latestversion=v2` per local CASDA VOTable header), distinct from `RACS-low3` (`943.5 MHz`) analyzed in `Oayda et al. (2026)`.")
    lines.append("3. **Sub-arcsecond match tightness:** On the frozen `10\"` primary parent (`n=26,047`, index SHA `3356f2ec11c6...`), median match separations are `0.889\"` (`low`), `0.663\"` (`high`), and `0.828\"` (`NVSS`) with 95th percentiles `<= 2.047\"`, explaining why tightening to `5\"` (`n=25,962`, SHA `e974108fa510...`) removes only `85` sources (`0.33%`).")
    lines.append("4. **Catalogue morphology flags and declination correction:** Both `RACS-mid` and `RACS-high` use `dec_corr` (`dec_corr - dec` spans `[-0.36\", +0.50\"]` in `RACS-mid` and `[-0.29\", +0.59\"]` in `RACS-high`); on the `10\"` parent `RACS-mid` has `flag=0/1 = 23,195/2,852` (`89.1%/10.9%`), whereas `RACS-high` (smaller native `~8–20\"` PSF) has `flag=0/1 = 13,842/12,205` (`53.1%/46.9%`), and the outer-band spectral slope $\\beta_{LH}$ has quantiles `[q05, q50, q95] = [-1.252, -0.880, +0.101]`.")
    lines.append("")

    # Section 2: Table 2 + Fig 1
    lines.append("## 2. Fixed Spectral Contrast, Paired Uncertainty, and Sensitivity (P0.2)")
    lines.append("")
    lines.append(
        f"On the primary `10\"` compact/isolated outer-band-controlled parent (`n={an_p['n']:,}`, `p={an_p['p']}`, `125` `NSIDE=4` blocks), "
        f"the ICRS $z$ basis coefficient of $y$ is **`{an_p['rows'][2]['xyz'][2]:+.8f}`**, with paired spatial-bootstrap SD **`{an_p['rows'][2]['sd_xyz'][2]:.8f}`** "
        f"(`20,000` draws; 95% percentile CI `[{an_p['rows'][2]['z_percentile_95'][0]:+.6f}, {an_p['rows'][2]['z_percentile_95'][1]:+.6f}]`). "
        f"At `5\"` (`n={an_5['n']:,}`), it is **`{an_5['rows'][2]['xyz'][2]:+.8f} ± {an_5['rows'][2]['sd_xyz'][2]:.8f}`**. "
        f"Same-source cross-correlation between `mid - interp` and `nvss - interp` along ICRS $z$ is **`{integ['radio']['same_source_z_cross_correlation']:.4f}`**, "
        f"so treating the two channels as independent inflates variance by **`{integ['radio']['independent_to_paired_z_variance_ratio']:.4f}×`**."
    )
    lines.append("")
    lines.append("![Figure 1: Same-source four-catalogue radio spectral contrast decomposition and sensitivity](figures/fig1_radio_contrast_and_variants.png)")
    lines.append("")
    lines.append("*Figure 1 (`figures/fig1_radio_contrast_and_variants.{pdf,png}`, owner `obsstat`, `C0` diagnostic).* **Left:** ICRS `(x, y, z)` basis coefficients and paired `NSIDE=4` spatial-bootstrap uncertainties for the three linear channels on `n=26,047` (`10\"`). **Right:** Sensitivity of the ICRS `z` contrast coefficient across matching radius, `NSIDE` block scale, brightness threshold, and covariate controls.")
    lines.append("")
    lines.append("### Table 2 — Spectral Contrast Decomposition and Robustness Grid (`tables/T2_spectral_contrast_and_sensitivity.csv`)")
    lines.append("")
    lines.append("| Section | Rad (\") | NSIDE (Blk) | Variant | Outcome | $n$ | $p$ | ICRS $x \\pm \\text{SD}$ | ICRS $y \\pm \\text{SD}$ | ICRS $z \\pm \\text{SD}$ | $z$ 95% Boot CI | Cluster $t_z$ |")
    lines.append("|---|---:|---:|---|---|---:|---:|---|---|---|---|---:|")
    for r in t2:
        ci_str = (
            f"[{r['z_ci95_low']:+.5f}, {r['z_ci95_high']:+.5f}]"
            if r["z_ci95_low"] is not None
            else "—"
        )
        lines.append(
            f"| {r['section']} | {r['radius_arcsec']:.0f} | {r['block_nside']} ({r['n_blocks']}) | "
            f"`{r['variant']}` | `{r['outcome']}` | {r['n']:,} | {r['p']} | "
            f"{r['coef_x']:+.5f} ± {r['sd_x']:.5f} | {r['coef_y']:+.5f} ± {r['sd_y']:.5f} | "
            f"{r['coef_z']:+.6f} ± {r['sd_z']:.6f} | {ci_str} | {r['z_cluster_t']:+.2f} |"
        )
    lines.append("")

    # Section 3: Tables 3 & 4 + Fig 2
    lines.append("## 3. Heldout Flux Prediction, Proper Scores, and Residual-Family Trade-Offs (P0.3 & P0.4)")
    lines.append("")
    lines.append("All predictive metrics below come from the frozen `125`-block `NSIDE=4` spatial leave-one-block-out cross-validation on the fixed `50–1000 mJy` compact/isolated parent (`n=26,047` at `10\"`; `n=25,962` at `5\"`). No additional thresholds, angular basis expansions, or residual families were searched.")
    lines.append("")
    lines.append("### Table 3 — Unified Heldout Flux MSE & `100 / 200 mJy` Source-Weighted and Equal-Block Proper Scores (`tables/T3_heldout_flux_and_proper_scores.csv`)")
    lines.append("")
    lines.append("| Residual Family | Rad (\") | Model ($p$) | Thr (mJy) | Flux MSE Red. (%) | Brier (Micro) | $\\Delta$Brier (Micro) | $\\Delta$Brier (Macro) | Imp. Blk Brier | LogScore (Micro) | $\\Delta$Log (Micro) | $\\Delta$Log (Macro) | Imp. Blk Log | Del-1 Neg Blk |")
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in t3:
        mse_s = f"{r['flux_mse_reduction_pct']:.4f}%" if r["flux_mse_reduction_pct"] is not None else "—"
        d1_s = (
            f"{r['delete_one_block_neg_brier']}/{r['delete_one_block_neg_log']}"
            if r["delete_one_block_neg_brier"] is not None
            else "—"
        )
        lines.append(
            f"| `{r['residual_family']}` | {r['radius_arcsec']} | `{r['model']}` ({r['p']}) | {r['threshold_mJy']} | "
            f"{mse_s} | {r['brier_source_weighted']:.6f} | {r['delta_brier_source_weighted']:+.3e} | "
            f"{r['delta_brier_equal_block']:+.3e} | {r['improved_blocks_brier_of_125']}/125 | "
            f"{r['log_score_source_weighted']:.6f} | {r['delta_log_score_source_weighted']:+.3e} | "
            f"{r['delta_log_score_equal_block']:+.3e} | {r['improved_blocks_log_of_125']}/125 | {d1_s} |"
        )
    lines.append("")
    lines.append("**Key predictive findings preserved in Table 3:**")
    lines.append("- **Flux MSE:** Adding the 8 angular terms (`outer_angular`, `p=14`) reduces heldout contrast MSE by **`0.4005%`** (`76/125` blocks) at `10\"` and **`0.3930%`** (`76/125` blocks) at `5\"`. Adding brightness interactions (`p=17`) degrades MSE (`0.3755%` at `10\"`), every source-weighted (`micro`) proper score, and equal-block (`macro`) Brier score relative to `p=14`, with negligible (`~4–12×10⁻⁶`) equal-block log-score differences and no net predictive gain.")
    lines.append(
        f"- **Micro vs macro (equal-block) heterogeneity at `100 mJy`:** Although source-weighted Brier and log scores improve at both thresholds and `0/125` single-block deletions flip the source-weighted sign (`RADIO_COUNT_BLOCK_INFLUENCE.json`), the equal-block (`macro`) mean at `100 mJy` **worsens** under both empirical-CDF (`{t3_e10_100['delta_brier_equal_block']:+.3e}` Brier / `{t3_e10_100['delta_log_score_equal_block']:+.3e}` log at `10\"`) and truncated Gaussian (`{t3_t10_100['delta_brier_equal_block']:+.3e}` Brier / `{t3_t10_100['delta_log_score_equal_block']:+.3e}` log at `10\"`). At `200 mJy`, both micro and macro scores improve."
    )
    lines.append("")
    lines.append("![Figure 2: Heldout proper scores, residual-family trade-offs, and deterministic 200 mJy overshoot](figures/fig2_heldout_scores_and_transport_failures.png)")
    lines.append("")
    lines.append("*Figure 2 (`figures/fig2_heldout_scores_and_transport_failures.{pdf,png}`, owner `obsstat`, `C0` diagnostic).* **A:** Source-weighted vs equal-block $\\Delta$Brier at `10\"`, displaying `100 mJy` equal-block degradation and null gain from `p=17`. **B:** Count-bias vs absolute Brier trade-off between empirical-CDF and truncated Gaussian (`p=14`). **C:** Preserved deterministic plug-in `200 mJy` sign-flip overshoot compared against probabilistic `(obs - prob)` residuals.")
    lines.append("")
    lines.append("### Table 4 — Empirical Residual-CDF vs Properly Normalized `50–1000 mJy` Truncated Gaussian & Deterministic Overshoot (`tables/T4_residual_family_and_deterministic_failures.csv`)")
    lines.append("")
    lines.append(
        f"Truncated-Gaussian numerical acceptance: **`{t4_bundle['truncated_solver_completion']['total_accepted_fits']}/500` folds accepted**, "
        f"`{t4_bundle['truncated_solver_completion']['total_failed_fits']}` failed, `0` $\\sigma$-bound hits across all fits, "
        f"max projected gradient `2.208e-5 <= 5e-5`, analytic gradient error `<= {max_grad_err:.2e}` scaled, log-CDF quadrature error `<= {max_quad_err:.2e}` (`RADIO_TRUNCATED_NUMERICAL_CHECKS.json`)."
    )
    lines.append("")
    lines.append("| Rad (\") | Model | Thr (mJy) | Obs. Count | EmpCDF Brier | TruncG Brier | $\\Delta$Brier (T−E) | EmpCDF Log | TruncG Log | $\\Delta$Log (T−E) | EmpCDF Bias | TruncG Bias | Raw $z$ | Det. Plug-in $z$ | EmpCDF Res. $z$ | TruncG Res. $z$ |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in t4_bundle["comparison_rows"]:
        lines.append(
            f"| {r['radius_arcsec']} | `{r['model']}` | {r['threshold_mJy']} | {r['observed_count']:,} | "
            f"{r['empcdf_brier']:.6f} | {r['trunc_brier']:.6f} | {r['trunc_minus_empcdf_brier']:+.6f} | "
            f"{r['empcdf_log_score']:.6f} | {r['trunc_log_score']:.6f} | {r['trunc_minus_empcdf_log_score']:+.6f} | "
            f"{r['empcdf_count_bias']:+.1f} | {r['trunc_count_bias']:+.1f} | "
            f"{r['raw_observed_mark_z']:+.5f} | {r['deterministic_plugin_mark_z']:+.5f} | "
            f"{r['empcdf_obs_minus_prob_z']:+.5f} | {r['trunc_obs_minus_prob_z']:+.5f} |"
        )
    lines.append("")
    lines.append("**Preserved deterministic `200 mJy` overshoot ledger (theory/physical assumption failure — neglecting flux scatter):**")
    for drow in t4_bundle["deterministic_overshoot_ledger"]:
        lines.append(
            f"- **{drow['parent']} (`{drow['threshold_mJy']} mJy`):** raw `mark_z = {drow['raw_mark_z']:+.6f}` -> deterministic plug-in `mark_z = {drow['deterministic_corrected_mark_z']:+.6f}` ({drow['mechanism']})."
        )
    lines.append("")
    lines.append(
        f"**Causal non-separability warning:** {t4_bundle['causal_non_separability_warning']} In particular, truncated Gaussian performs "
        "**worse in absolute Brier and log score in all 8 model × radius × threshold cells**, reduces `100 mJy` count bias "
        f"(`{t4_10_100['empcdf_count_bias']:+.1f} -> {t4_10_100['trunc_count_bias']:+.1f}` at `10\"` `outer_angular`), and worsens `200 mJy` count bias "
        f"(`{t4_10_200['empcdf_count_bias']:+.1f} -> {t4_10_200['trunc_count_bias']:+.1f}`)."
    )
    lines.append("")

    # Section 4: Table 5
    lines.append("## 4. Closest Literature and Bounded Novelty Scope (P0.5)")
    lines.append("")
    lines.append("We make **no unverified priority (`\"first\"`) claims**. Within the checked literature corpus (`LITERATURE_SOURCES.json`), our bounded contribution is specifically an observational/methodological audit combining (i) reciprocal four-catalogue same-source spectral contrasts across `RACS-low/mid/high + NVSS`, (ii) paired spatial-block covariance accounting for same-source correlation, and (iii) spatial leave-one-block-out proper-score and residual-family evaluation of threshold transport with explicit negative-result preservation. On the mathematical side, R161's canonical-correlation cap and sharp scalar envelope are explicitly acknowledged as **isomorphic to `Hanebeck & Horn (2003)`** after notation translation.")
    lines.append("")
    lines.append("### Table 5 — Closest Literature Differentiation & Novelty Boundary (`tables/T5_literature_differentiation.csv`)")
    lines.append("")
    lines.append("| Reference | DOI / arXiv | Checked Scope | Target Estimand in Literature | Exact Differentiation & Bounded Novelty Scope |")
    lines.append("|---|---|---|---|---|")
    for r in t5:
        lines.append(
            f"| {_md_cell(r['reference'])} | `{_md_cell(r['doi_or_arxiv'])}` | {_md_cell(r['closest_literature_scope'])} | "
            f"{_md_cell(r['target_estimand_in_literature'])} | {_md_cell(r['exact_differentiation_and_novelty_boundary'])} |"
        )
    lines.append("")

    # Section 5: Table 6
    lines.append("## 5. Sentence-Level Referee-Response Matrix & Five-Way Failure Taxonomy (P0.6)")
    lines.append("")
    lines.append("Every sentence below is tagged with its claim class (`Observation`, `Descriptive predictive point estimate`, `Conditional calibration`, `Unresolved physical interpretation`, or `Secondary branch boundary`) and, where a limitation or failure occurs, classified strictly into the five-way taxonomy (`theory/physical assumption`, `numerical method`, `implementation`, `runtime/environment`, `missing-input/provenance`).")
    lines.append("")
    lines.append("### Table 6 — Referee-Response Matrix (`tables/T6_referee_response_matrix.csv`)")
    lines.append("")
    lines.append("| ID | Claim Class | Publication-Safe Statement | Supporting Evidence | Anticipated Objection & Scoped Response | Failure Category |")
    lines.append("|---|---|---|---|---|---|")
    for r in t6:
        lines.append(
            f"| {_md_cell(r['id'])} | **{_md_cell(r['claim_class'])}** | {_md_cell(r['statement'])} | {_md_cell(r['supporting_evidence'])} | "
            f"*Objection:* {_md_cell(r['anticipated_referee_objection'])} **Response:** {_md_cell(r['boundary_and_response'])} | `{_md_cell(r['failure_category'])}` |"
        )
    lines.append("")

    # Section 6: Secondary branches & P1/P2 boundaries + Fig 3
    lines.append("## 6. Secondary-Branch Boundaries & Explicit P2 Stop (`Pantheon+ × CF4`, `CAMB`, `SDSS`, `Planck`)")
    lines.append("")
    lines.append("The companion branches audited in R165 are recorded strictly as bounded methodological diagnostics and explicit stops (`P2`), **not** combined into a cross-probe significance statistic:")
    lines.append("")
    lines.append(f"1. **`Pantheon+ × CF4` (`411` rows / `349` CIDs, full `STAT+SYS`):** Fixed grouped `CF4gp64` (`gp` = grouped reconstruction, not a Gaussian process; field scale is not $f\\sigma_8$) gives 5-fold `CID` gain `{pan['sum_fivefold_delta_log_predictive']['cid5']['fixed_cf4_gp64']:+.3f}` and `sky` gain `{pan['sum_fivefold_delta_log_predictive']['sky5']['fixed_cf4_gp64']:+.3f}`, but drops to `{pan['folds']['inner_to_outer']['delta_log_predictive']['fixed_cf4_gp64']:+.3f}` on radial `inner -> outer` extrapolation and `{pan['sensitivity']['bulk_nuisance']['sum_fivefold_delta_log_predictive']['cid5']['fixed_cf4_gp64']:+.3f}` behind a linear bulk-flow nuisance, with no stable STF gain. Local P1 schema audit (`LOCAL_PROVENANCE_LEDGER.json`) confirms all three blockers remain **`missing-input/provenance` (`UNRESOLVED_IN_LOCAL_INPUTS`)**:")
    for u in cf4_b["unresolved_local_provenance_items"]:
        lines.append(f"   - **{u['item']}** (`{u['failure_category']}`): {u['evidence']}")
    lines.append(f"2. **`CAMB 2.0.5` unconditioned linear PV component (`CAMB_LINEAR_PV_COMPONENT.npz`, SHA `{seals['camb_npz_sha256']['disk'][:16]}`):** At $k_\\max=0.2\\,h\\,\\mathrm{{Mpc}}^{{-1}}$ on the same 411 Pantheon+ positions, full-vs-same-marginal-diagonal SD ratios for the 5 STF modes span **`2.19–3.05`** (variance ratios `4.80–9.31`). This unconditioned linear reference is neither added to nor subtracted from the released Pantheon+ covariance and is **not** a CF4-conditioned residual covariance.")
    lines.append(f"3. **`SDSS` parent-aware mock windows (`256` L-PICOLA parents × `8` observers):** Grand-mean variance design effect is **`{sdss['dependence']['obs']['trace_design_effect']:.5f}`**; primary parent-aware (`128` heldout distinct parents) ranks are **`56/129`** (`released_sign_all`) and **`101/129`** (`released_sign_inmask`). A large universal parent penalty on the grand mean is not supported, the mean design effect must not be used as tail/covariance degrees of freedom, and SDSS mocks are not transplanted to CF4/Pantheon+.")
    lines.append(f"4. **`Planck` same-ID `Commander − SMICA` (`150` train / `150` cal):** `L=2` $T$ independent/paired trace ratio is **`{planck['levels']['2']['fields']['T']['independent_to_paired_trace_ratio']:,.0f}×`**; heldout global 16-view max $Q/\\mathrm{{dof}}$ rank is **`1/151`** (`L4_T = 296.25` vs bank max `4.29`). Because the CMB+noise bank omits a complete foreground-residual law, this is a conditional reference discrepancy, **not** a cosmological p-value.")
    lines.append("5. **Explicit P2 Stop:** Full-population radio cosmic-dipole correction, independent `CF4–Pantheon+` cosmological confirmation, `Planck–Gaia` joint discovery, and cross-probe combined p-values are **not** supported by the local data and are explicitly halted without further exploratory model search.")
    lines.append("")
    lines.append("![Figure 3: Separate-probe paired dependence diagnostics and secondary-branch boundaries](figures/fig3_dependence_and_secondary_diagnostics.png)")
    lines.append("")
    lines.append("*Figure 3 (`figures/fig3_dependence_and_secondary_diagnostics.{pdf,png}`, owner `obsstat`, `C0` diagnostic).* **A:** Separate-probe variance-inflation ratios (`SDSS`, `Radio`, `CAMB`, `Planck`). **B:** `Pantheon+ × CF4` heldout $\\Delta \\log p$ across CV folds showing radial extrapolation failure and bulk-nuisance collapse. **C:** Conditional reference ranks (`SDSS` parent-aware vs `Planck` foreground-incomplete 16-view max).")
    lines.append("")

    # Section 7: Reproducibility
    lines.append("## 7. Reproducibility & Sealed Artifact Inventory")
    lines.append("")
    lines.append("Reproduce both R166 outputs deterministically from sealed R165 artifacts (zero downloads, zero R165 refits, `<= 8` CPU cores):")
    lines.append("")
    lines.append("```bash")
    lines.append("taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m scripts.r166.local_provenance_audit")
    lines.append(GENERATE_CMD)
    lines.append("taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -q tests/r165 tests/r166")
    lines.append("```")
    lines.append("")
    lines.append("**Figure manifest (`FIGURE_MANIFEST.json`):**")
    for fentry in fig_manifest["figures"]:
        outs = ", ".join(f"`{o['path']}` (`{o['sha256'][:12]}`)" for o in fentry["outputs"])
        lines.append(f"- `{fentry['id']}` (`owner={fentry['owner']}`, `claim_tier={fentry['claim_tier']}`): {outs}")
    lines.append("")
    return "\n".join(lines)


def render_korean_summary(
    docs: dict[str, Any],
    t4_bundle: dict[str, Any],
) -> str:
    seals = docs["LOCAL_PROVENANCE_LEDGER.json"]["r165_and_session_seals"]
    cf4_b = docs["LOCAL_PROVENANCE_LEDGER.json"]["cf4_pantheon_lineage_boundary"]
    rad = docs["RADIO.json"]
    an_p = rad["analyses"][37]
    an_5 = rad["analyses"][16]
    integ = docs["INTEGRATED_RESULTS.json"]
    pan = docs["PANTHEON.json"]
    sdss = docs["SDSS_PARENT.json"]
    planck = docs["PLANCK.json"]
    t4_10_100 = [
        r for r in t4_bundle["comparison_rows"]
        if r["radius_arcsec"] == 10 and r["model"] == "outer_angular" and r["threshold_mJy"] == 100
    ][0]
    t4_10_200 = [
        r for r in t4_bundle["comparison_rows"]
        if r["radius_arcsec"] == 10 and r["model"] == "outer_angular" and r["threshold_mJy"] == 200
    ][0]

    lines = [
        "# R166 관측·통계 좁은 출판 단위 요약 (Post-R165 Closure)",
        "",
        "> **권한·범위 (`C0` 관측·통계 진단 단위):** 본 패키지는 완료된 R165 관측·통계 분석을 재실행 없이 byte-identity 검증으로 인계받아, 동일 source 4-카탈로그 라디오 스펙트럼 대비 결과를 중심으로 출판 가능한 좁은 결과 단위(P0)와 기존 local 메타데이터 기반 provenance 점검(P1)만 완결한다. 새 자료 다운로드, BASS/native solver, 이론 원고 수정, 추가 모델 탐색, 교차-프로브 종합 p-value 구성은 수행하지 않는다(P2 중단).",
        "",
        "## 1. 기준 commit 및 R165 무결성 검증",
        "",
        f"- **작업 branch:** `{seals['branch']}`",
        f"- **R165 시작 HEAD:** `{seals['r165_start_commit']}`",
        f"- **봉인된 R165 최종 commit:** `{seals['r165_final_commit']}`",
        f"- **R165 봉인 검증:** `RUN_MANIFEST.json` (`{seals['run_manifest_sha256'][:16]}...`, source `{seals['run_manifest_source_count']}/30`, artifact `{seals['run_manifest_artifact_count']}/15`, mismatch `0`), `CLOSEOUT.json` (`{seals['closeout_sha256'][:16]}...`, document `{seals['closeout_document_count']}/17`, mismatch `0`), `CAMB_LINEAR_PV_COMPONENT.npz` (`{seals['camb_npz_sha256']['disk'][:16]}...` 3자 일치), `R78/INTEGRATED_DAG.json` (`{seals['r78_dag']['sha256'][:16]}...`, 60 nodes / 129 edges / `NEXT_ID=SQ-CF4`), 기존 `STATE.json` 15개 dirty 경로 전원 보존.",
        "",
        "## 2. P0 핵심 결과 — 좁은 출판 주장과 경계",
        "",
        f"1. **동일 source 4-카탈로그 스펙트럼 대비 (`T1`, `T2`, `Fig 1`):** `RACS-low/mid/high + NVSS` 고정 마스크(`21,935` 픽셀) compact/isolated `RACS-mid 50–1000 mJy` 부모표본(`10\"` `n=26,047`; `5\"` `n=25,962`)에서 고정 대비 $y = \\ln(S_M/S_N) - \\frac{{\\ln(\\nu_M/\\nu_N)}}{{\\ln(\\nu_H/\\nu_L)}}\\ln(S_H/S_L)$의 ICRS $z$ 기저 계수는 **`{an_p['rows'][2]['xyz'][2]:+.8f} ± {an_p['rows'][2]['sd_xyz'][2]:.8f}`** (`95%` bootstrap CI `[{an_p['rows'][2]['z_percentile_95'][0]:+.6f}, {an_p['rows'][2]['z_percentile_95'][1]:+.6f}]`), `5\"`에서는 **`{an_5['rows'][2]['xyz'][2]:+.8f} ± {an_5['rows'][2]['sd_xyz'][2]:.8f}`**다. 채널 분해상 `RACS-mid − interp`은 `{an_p['rows'][0]['xyz'][2]:+.6f} ± {an_p['rows'][0]['sd_xyz'][2]:.6f}`, `NVSS − interp`은 `{an_p['rows'][1]['xyz'][2]:+.6f} ± {an_p['rows'][1]['sd_xyz'][2]:.6f}`이며, 동일 source 상관(`r={integ['radio']['same_source_z_cross_correlation']:.4f}`)을 무시하면 분산이 **`{integ['radio']['independent_to_paired_z_variance_ratio']:.4f}×`** 과대평가된다. 이 값은 고정 매칭 부모표본의 상대 로그-플럭스 기저 계수이며 전천 gain이나 우주론적 dipole 진폭이 아니다.",
        "2. **Heldout 예측 점수 및 블록 이질성 (`T3`, `Fig 2A`):** `125`개 `NSIDE=4` leave-one-block-out 교차검증에서 `outer_angular (p=14)`는 로그-플럭스 MSE를 **`0.4005%`** (`10\"`, `76/125` 블록; `5\"` `0.3930%`) 개선하고 `100/200 mJy` source-weighted Brier/log score를 모두 개선한다(단일 블록 제거 시 부호 반전 `0/125`). 그러나 **`100 mJy` equal-block(macro) 평균 점수는 악화**(`10\"` empirical-CDF Brier `-2.480e-4`, log `-6.740e-4`; truncated Gaussian Brier `-9.244e-5`, log `-5.494e-4`)하고, `p=17` brightness interaction은 MSE·모든 source-weighted proper score·equal-block Brier에서 이득이 없다.",
        f"3. **잔차 패밀리 비교 및 초기 deterministic `200 mJy` overshoot 보존 (`T4`, `Fig 2B–C`):** 산포를 무시한 deterministic plug-in 이동은 `200 mJy` 방향성 mark `z`를 과도보정해 부호를 뒤집는다(`verybright n=11,099`: `+0.00257 -> -0.00940`, `primary n=26,047`: `+0.00164 -> -0.00299`). `50–1000 mJy` source별 정규화를 적용한 truncated Gaussian은 `500/500` fold 수용·bound hit `0`·최대 투영 기울기 `2.21e-5`로 수치적 결함 없이 수렴했으나, `100 mJy` count bias 감소(`{t4_10_100['empcdf_count_bias']:+.1f} -> {t4_10_100['trunc_count_bias']:+.1f}`)와 맞바꿔 `200 mJy` count bias 악화(`{t4_10_200['empcdf_count_bias']:+.1f} -> {t4_10_200['trunc_count_bias']:+.1f}`) 및 **모든 8개 cell에서 empirical-CDF보다 나쁜 절대 Brier/log score**를 보였다. 잔차 분포·정규화·계수 추정이 동시에 바뀌었으므로 차이를 정규화만의 인과 효과로 분리하지 않는다.",
        "4. **근접 문헌 차별점·신규성 경계·심사자 대응표 (`T5`, `T6`):** 확인 범위를 넘는 `\"first\"` 우선권 주장을 배제하고, R161 canonical-correlation cap과 sharp scalar envelope이 `Hanebeck & Horn (2003)`과 동형임을 명시했다. `T6`에서 모든 핵심 문장을 `Observation` / `Descriptive predictive point estimate` / `Conditional calibration` / `Unresolved physical interpretation` / `Secondary branch boundary`로 분리하고 5분류 실패 원인을 태깅했다.",
        "",
        "## 3. P1 기존 local provenance 확인 결과 및 미해소 경계",
        "",
        "- **라디오 4-카탈로그 local 메타데이터 확인(해소):** `RACS-low` local VOTable 헤더(`AS110.racs_dr1_sources_galacticcut_v2021_08_v01`, `887.5 MHz`, `v1`, `Oayda et al. 2026`의 `RACS-low3 943.5 MHz`와 구별), `RACS-mid`/`RACS-high` CASDA 쿼리·`flag` 분포·`dec_corr - dec` 범위(`RACS-mid [-0.36\", +0.50\"]`, `RACS-high [-0.29\", +0.59\"]`), `10\"` 매칭 부모표본의 아크초 미만 중앙 이격거리(`0.66\"–0.89\"`, `p95 <= 2.05\"`), 그리고 `RACS-mid/high`의 NVSS flux-scale 연계(`Duchesne et al. 2025 §3.1`)를 확인·문서화했다.",
        f"- **CF4–Pantheon+ 미해소 항목 (`missing-input/provenance`로 명시 유지):** EDD owner 릴리스(`scripts/cf4_release.py`, `{cf4_b['cf4_owner_release']['selected_groups']:,}` selected groups = `{cf4_b['cf4_owner_release']['selected_groups_with_SNIa']}` SNIa 포함 + `{cf4_b['cf4_owner_release']['selected_groups_without_SNIa']:,}` 미포함)와 `kcf4sniagroup.csv`(`{cf4_b['cf4_owner_release']['kcf4sniagroup_rows']}`행)에는 `pgc`/`Nest`만 있고 SN `CID`/IAU 명칭 열이 없으며, `Pantheon+SH0ES.dat`에는 `PGC`/`Nest` 열이 없다(`HOST_RA/HOST_DEC` 유효쌍도 `411`행에서 `0`). `CF4gp_new_64`/`CF4_new_128` FITS 헤더는 최소 8개 shape 카드뿐이고 `CF4pp` NPZ는 주변 평균·표준편차 격자만 담고 있어 학습 lineage 제거 및 실제 CF4-조건부 잔차 PV 공분산 복원은 현재 local 입력으로 불가하다. 임의 jitter, 공분산 cap, CAMB 주입, SDSS mock 이식은 명시적으로 거부한다.",
        "",
        "## 4. 보조 분기 요약 및 P2 중단 선언 (`Fig 3`)",
        "",
        f"- **`Pantheon+ × CF4` (`411`행 / `349` CID):** `fixed_cf4_gp64` (`gp`=grouped reconstruction, Gaussian process 아님; field scale $\\neq f\\sigma_8$)는 `CID +11.915`, `sky +12.912`이나 radial 외삽 `{pan['folds']['inner_to_outer']['delta_log_predictive']['fixed_cf4_gp64']:+.3f}`, bulk nuisance 뒤 CID `{pan['sensitivity']['bulk_nuisance']['sum_fivefold_delta_log_predictive']['cid5']['fixed_cf4_gp64']:+.3f}`로 축소되며 안정적 STF 추가 이득이 없다. `302/349`는 `30\"/500 km/s` 기하학적 후보 수일 뿐 확정 중복률이 아니다.",
        f"- **`CAMB 2.0.5` / `SDSS` / `Planck`:** CAMB(`kmax=0.2`) 비조건부 선형 PV의 동일-대각 대비 STF SD 비는 `2.19–3.05`이며 released 공분산에 가감하지 않았다. SDSS(`256×8`) grand-mean 분산 설계효과는 `{sdss['dependence']['obs']['trace_design_effect']:.5f}`, primary parent rank는 `56/129`, `101/129`다. Planck(`Commander−SMICA` same-ID)는 `T L=2` trace 비 `{planck['levels']['2']['fields']['T']['independent_to_paired_trace_ratio']:,.0f}×`, 16-view global rank `1/151`이나 완전한 foreground 잔차 법칙이 없어 물리적 p-value가 아니다.",
        "- **P2 중단:** 전천 라디오 우주 dipole 보정, CF4–Pantheon+ 독립 우주론 확증, Planck–Gaia 결합 발견 및 교차-프로브 종합 p-value는 현재 local 자료로 성립하지 않으므로 중단 상태를 유지한다.",
        "",
    ]
    return "\n".join(lines)


def render_readme(docs: dict[str, Any], outputs_meta: dict[str, Any]) -> str:
    seals = docs["LOCAL_PROVENANCE_LEDGER.json"]["r165_and_session_seals"]
    lines = [
        "# R166 — Post-R165 Narrow Radio Publication Unit & Local Provenance Closure",
        "",
        f"- **Parent sealed commit (R165):** `{seals['r165_final_commit']}` (R165 start HEAD: `{seals['r165_start_commit']}`)",
        f"- **Branch:** `{seals['branch']}`",
        "- **Claim tier:** `C0` (narrow observational/methodological result unit; zero cosmic-dipole amplitude claim, zero joint cross-probe p-value, zero BASS/native solver work, zero new downloads).",
        "- **Non-mutation guarantee:** `scripts/r165/*`, `tests/r165/*`, `R165_JOINT_OBSERVATIONAL_CLOSURE_20261203/*`, `R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json`, and all 15 pre-existing dirty files in `/home/cosmosapjw/htt_r165_session_20261203/STATE.json` remain byte-unchanged.",
        "",
        "## Package Contents",
        "",
        "- `RADIO_PUBLICATION_PACKAGE.md` — Complete narrow English observational/methodology result unit (Tables 1–6, Figures 1–3, literature differentiation, sentence-level referee matrix, secondary-branch stops).",
        "- `RESULTS_SUMMARY_KO.md` — Korean closeout summary of P0, P1, and P2 outcomes.",
        "- `LOCAL_PROVENANCE_LEDGER.json` — P1 local-only verification of R165 byte seals, four-catalogue radio genealogy/CASDA/VOTable metadata, and CF4–Pantheon+ local schema boundaries.",
        "- `PUBLICATION_TABLES_AND_PROVENANCE.json` — Machine-readable Tables 1–6 plus RFC 6901 JSON-pointer `headline_traceability` for every headline number.",
        "- `FIGURE_MANIFEST.json` — `htt-plot-provenance` manifest (owner, claim tier, allowed/forbidden uses, source hashes, output hashes) for Figures 1–3.",
        "- `tables/T1_data_and_provenance.csv` .. `tables/T6_referee_response_matrix.csv` — Direct CSV table exports.",
        "- `figures/fig1_radio_contrast_and_variants.{pdf,png}`, `figures/fig2_heldout_scores_and_transport_failures.{pdf,png}`, `figures/fig3_dependence_and_secondary_diagnostics.{pdf,png}` — Deterministic plots.",
        "",
        "## Reproduction Commands (<= 8 cores, single-thread BLAS/OMP)",
        "",
        "```bash",
        "taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m scripts.r166.local_provenance_audit",
        GENERATE_CMD,
        "taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -q tests/r165 tests/r166",
        "```",
        "",
        "## Table CSV Checksums",
        "",
    ]
    for v in outputs_meta["tables"].values():
        lines.append(f"- `{v['path']}` (`{v['rows']}` rows, `{v['bytes']}` B, SHA-256 `{v['sha256'][:16]}...`)")
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--r165-dir", type=Path, default=R165_DIR)
    ap.add_argument("--r166-dir", type=Path, default=R166_DIR)
    args = ap.parse_args(argv)

    t0 = time.monotonic()
    docs, input_meta = load_inputs(args.r165_dir, args.r166_dir)

    # Verify R165 seals from P1 ledger are clean before exporting
    seals = docs["LOCAL_PROVENANCE_LEDGER.json"]["r165_and_session_seals"]
    if (
        seals["run_manifest_source_mismatches"]
        or seals["run_manifest_artifact_mismatches"]
        or seals["closeout_document_mismatches"]
        or not seals["camb_npz_sha256"]["all_match"]
    ):
        raise RuntimeError("R165 seal check failed in LOCAL_PROVENANCE_LEDGER.json; refusing to build R166.")

    headline = build_headline_traceability(docs)
    t1 = build_table1_data_and_provenance(docs)
    t2 = build_table2_spectral_contrast(docs)
    t3 = build_table3_heldout_scores(docs)
    t4_bundle = build_table4_residual_family_comparison(docs)
    t5 = build_table5_literature_differentiation(docs)
    t6 = build_table6_referee_matrix(docs)

    tables_dir = args.r166_dir / "tables"
    figures_dir = args.r166_dir / "figures"

    csv_meta = {
        "T1": write_csv(tables_dir / "T1_data_and_provenance.csv", t1),
        "T2": write_csv(tables_dir / "T2_spectral_contrast_and_sensitivity.csv", t2),
        "T3": write_csv(tables_dir / "T3_heldout_flux_and_proper_scores.csv", t3),
        "T4": write_csv(tables_dir / "T4_residual_family_and_deterministic_failures.csv", t4_bundle["comparison_rows"]),
        "T5": write_csv(tables_dir / "T5_literature_differentiation.csv", t5),
        "T6": write_csv(tables_dir / "T6_referee_response_matrix.csv", t6),
    }

    fig_records = {
        "fig1": make_figure1(docs, figures_dir),
        "fig2": make_figure2(docs, figures_dir),
        "fig3": make_figure3(docs, figures_dir),
    }
    fig_manifest = build_figure_manifest(fig_records, input_meta)
    (args.r166_dir / "FIGURE_MANIFEST.json").write_text(
        json.dumps(fig_manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    pub_payload = {
        "schema": "htt.r166.radio_publication_unit/1",
        "claim_tier": "C0",
        "owner": "obsstat",
        "artifact_mode": "observational_diagnostic_summary",
        "transfer_source": "empirical_proxy",
        "null_status": "paired_spatial_bootstrap_and_leave_one_NSIDE4_block_out_cv_only",
        "covariance_status": "paired_block_bootstrap_and_released_working_covariances_only",
        "allowed_use": [
            "Narrow observational/methodological publication unit reporting same-source four-catalogue radio spectral contrasts, paired spatial-bootstrap uncertainties, heldout proper-score trade-offs, and local provenance boundaries",
            "Reproducible verification of headline values via RFC 6901 JSON pointers into sealed R165 artifacts",
        ],
        "forbidden_uses": [
            "Full-population radio cosmic-dipole correction or cosmic dipole amplitude claim",
            "Bianchi family identification or native BASS solver attribution",
            "Joint cross-probe cosmological p-value or independent CF4-Pantheon+ confirmation",
            "Causal attribution of truncated-Gaussian vs empirical-CDF differences to truncation normalization alone",
        ],
        "r165_parent_commit": seals["r165_final_commit"],
        "r165_run_manifest_sha256": seals["run_manifest_sha256"],
        "r165_closeout_sha256": seals["closeout_sha256"],
        "generating_script": "scripts/r166/build_radio_publication_unit.py",
        "generating_command": GENERATE_CMD,
        "source_inputs": input_meta,
        "headline_traceability": headline,
        "tables": {
            "T1_data_and_provenance": t1,
            "T2_spectral_contrast_and_sensitivity": t2,
            "T3_heldout_flux_and_proper_scores": t3,
            "T4_residual_family_and_deterministic_failures": t4_bundle,
            "T5_literature_differentiation": t5,
            "T6_referee_response_matrix": t6,
        },
        "csv_exports": csv_meta,
        "figure_manifest_path": str((args.r166_dir / "FIGURE_MANIFEST.json").relative_to(REPO)),
        "seconds": time.monotonic() - t0,
    }
    (args.r166_dir / "PUBLICATION_TABLES_AND_PROVENANCE.json").write_text(
        json.dumps(pub_payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    en_md = render_english_package(docs, t1, t2, t3, t4_bundle, t5, t6, fig_manifest)
    (args.r166_dir / "RADIO_PUBLICATION_PACKAGE.md").write_text(en_md, encoding="utf-8")

    ko_md = render_korean_summary(docs, t4_bundle)
    (args.r166_dir / "RESULTS_SUMMARY_KO.md").write_text(ko_md, encoding="utf-8")

    readme_md = render_readme(docs, {"tables": csv_meta})
    (args.r166_dir / "README.md").write_text(readme_md, encoding="utf-8")

    print(
        f"Built R166 radio publication unit in {pub_payload['seconds']:.2f}s: "
        f"{len(headline)} traceable headlines, 6 tables, 3 figure pairs."
    )


if __name__ == "__main__":
    main()
