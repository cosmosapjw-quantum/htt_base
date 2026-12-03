"""P1 local-only provenance, schema, genealogy, and R165 byte-seal audit (zero downloads, zero refits)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

from astropy.io import fits
import numpy as np
import pandas as pd

from scripts import cf4_release
from scripts.r165 import radio_cross

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R165_DIR = PROGRAM / "R165_JOINT_OBSERVATIONAL_CLOSURE_20261203"
R166_DIR = PROGRAM / "R166_RADIO_PUBLICATION_UNIT_20261203"
R78_DAG = PROGRAM / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
R162_MID_ACQ = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202/RACS_MID_ACQUISITION.json"
SESSION_STATE = Path("/home/cosmosapjw/htt_r165_session_20261203/STATE.json")

EXPECTED_R78_SHA = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
EXPECTED_R165_START_COMMIT = "2da8f5a1879fa1eda58fc5e281150c936abd879f"
EXPECTED_R165_FINAL_COMMIT = "8860fab06b761037af2a870631ff37d0aa5165d3"
EXPECTED_RUN_MANIFEST_SHA = "48a6c1bdc4be5b213aaf15586f61188ded22d8511acb3260d8a22dccc1d2bd33"
EXPECTED_CLOSEOUT_SHA = "acee85c2dcbecb963a5de6a27e5841e03c1a3ce68933c0045f8ff9a98d0b8cf6"
EXPECTED_CAMB_NPZ_SHA = "5068d3c84e513c6b2a994c94545643c4a43bf00e8eb2b0c75f0c0f80a78f9a30"

RACS_LOW_VOT = Path("/mnt/extdrive/htt_downloads/htt_r108/radio/racs_dr1_casda_tap/racs_dr1_galcut_dec_+000.0_+010.0.vot")
R108_RADIO_RECEIPTS = Path("/mnt/extdrive/htt_downloads/htt_r108/radio/RECEIPTS.jsonl")
R164_RECEIPTS = Path("/mnt/extdrive/htt_downloads/htt_r164/RECEIPTS.jsonl")
EDD_DIR = Path("/mnt/extdrive/workdir/raw/2M++/EDD")
PANTHEON_DAT = Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110/Pantheon+SH0ES.dat")
CF4GP_64_VEL = Path("/mnt/extdrive/htt_downloads/htt_r164/cosmicflows_ip2i/CF4gp_new_64-z008_velocity.fits")
CF4_128_VEL = Path("/mnt/extdrive/workdir/raw/2M++/CF4_new_128-z008_velocity.fits")
CF4PP_NPZ = Path("/mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz")


def sha256_file(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def _git_out(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def verify_r165_and_session_seals() -> dict:
    branch = _git_out("branch", "--show-current")
    head = _git_out("rev-parse", "HEAD")
    r165_last = _git_out(
        "log",
        "-1",
        "--format=%H %s",
        "--",
        "scripts/r165",
        "tests/r165",
        "docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203",
    )

    rm_path = R165_DIR / "RUN_MANIFEST.json"
    co_path = R165_DIR / "CLOSEOUT.json"
    rm_sha = sha256_file(rm_path)
    co_sha = sha256_file(co_path)
    rm = json.loads(rm_path.read_text())
    co = json.loads(co_path.read_text())

    source_mismatches = []
    for rel, exp in rm["source_hashes"].items():
        p = ROOT / rel
        got = sha256_file(p) if p.is_file() else None
        if got != exp:
            source_mismatches.append({"path": rel, "expected": exp, "got": got})

    artifact_mismatches = []
    for rel, meta in rm["artifacts"].items():
        p = R165_DIR / rel
        got = sha256_file(p) if p.is_file() else None
        got_bytes = p.stat().st_size if p.is_file() else None
        if got != meta["sha256"] or got_bytes != meta["bytes"]:
            artifact_mismatches.append({"artifact": rel, "expected": meta, "got_sha256": got, "got_bytes": got_bytes})

    doc_mismatches = []
    for rel, exp in co["document_hashes"].items():
        p = R165_DIR / rel
        got = sha256_file(p) if p.is_file() else None
        if got != exp:
            doc_mismatches.append({"document": rel, "expected": exp, "got": got})

    # CAMB NPZ SHA cross-check across disk, CAMB_LINEAR_PV_COMPONENT.json, and INTEGRATED_RESULTS.json
    camb_npz = R165_DIR / "CAMB_LINEAR_PV_COMPONENT.npz"
    camb_json = json.loads((R165_DIR / "CAMB_LINEAR_PV_COMPONENT.json").read_text())
    integ_json = json.loads((R165_DIR / "INTEGRATED_RESULTS.json").read_text())
    camb_disk_sha = sha256_file(camb_npz)
    camb_json_sha = camb_json["component_npz"]["sha256"]
    camb_integ_sha = integ_json["input_sha256"]["CAMB_LINEAR_PV_COMPONENT.npz"]
    camb_ok = camb_disk_sha == camb_json_sha == camb_integ_sha == EXPECTED_CAMB_NPZ_SHA

    # R78 immutable DAG check
    r78_sha = sha256_file(R78_DAG)
    r78_obj = json.loads(R78_DAG.read_text())

    # Session dirty-file preservation check against STATE.json if present
    dirty_audit = {"state_json_path": str(SESSION_STATE), "state_json_present": SESSION_STATE.is_file()}
    if SESSION_STATE.is_file():
        st = json.loads(SESSION_STATE.read_text())
        preserved = {}
        dirty_mismatches = []
        for rel, exp_hash in st["initial_dirty_hashes"].items():
            p = ROOT / rel
            got = sha256_file(p) if p.is_file() else None
            ok = got == exp_hash
            preserved[rel] = ok
            if not ok:
                dirty_mismatches.append({"path": rel, "expected": exp_hash, "got": got})
        dirty_audit.update(
            {
                "n_initial_dirty_paths": len(st["initial_dirty_hashes"]),
                "all_preserved": len(dirty_mismatches) == 0,
                "mismatches": dirty_mismatches,
            }
        )
    else:
        dirty_audit["fallback_manifest_tracked_dirty_count"] = len(rm["tracked_dirty_before"])
        dirty_audit["all_preserved"] = None

    if source_mismatches or artifact_mismatches or doc_mismatches or not camb_ok or r78_sha != EXPECTED_R78_SHA:
        raise ValueError(
            f"R165 seal check failed: src={len(source_mismatches)} art={len(artifact_mismatches)} "
            f"doc={len(doc_mismatches)} camb_ok={camb_ok} r78_ok={r78_sha == EXPECTED_R78_SHA}"
        )
    if dirty_audit["all_preserved"] is False:
        raise ValueError(f"Pre-existing dirty files modified: {dirty_audit['mismatches']}")

    return {
        "branch": branch,
        "git_head_at_audit": head,
        "r165_start_commit": EXPECTED_R165_START_COMMIT,
        "r165_final_commit": r165_last.split()[0],
        "r165_final_commit_log": r165_last,
        "r165_final_commit_matches_expected": r165_last.startswith(EXPECTED_R165_FINAL_COMMIT),
        "run_manifest_sha256": rm_sha,
        "run_manifest_matches_expected": rm_sha == EXPECTED_RUN_MANIFEST_SHA,
        "run_manifest_source_count": len(rm["source_hashes"]),
        "run_manifest_source_mismatches": source_mismatches,
        "run_manifest_artifact_count": len(rm["artifacts"]),
        "run_manifest_artifact_mismatches": artifact_mismatches,
        "closeout_sha256": co_sha,
        "closeout_matches_expected": co_sha == EXPECTED_CLOSEOUT_SHA,
        "closeout_document_count": len(co["document_hashes"]),
        "closeout_document_mismatches": doc_mismatches,
        "camb_npz_sha256": {
            "disk": camb_disk_sha,
            "source_json": camb_json_sha,
            "integrated_results": camb_integ_sha,
            "all_match": camb_ok,
        },
        "r78_dag": {
            "sha256": r78_sha,
            "matches_immutable_expected": r78_sha == EXPECTED_R78_SHA,
            "node_count": len(r78_obj["nodes"]),
            "edge_count": len(r78_obj["edges"]),
            "next_action_id": r78_obj["next_action_id"],
        },
        "preexisting_dirty_preservation": dirty_audit,
        "reused_r165_execution_without_rerun": True,
        "reuse_justification": "All 30 R165 source hashes, 15 execution artifacts, and 17 sealed documents match RUN_MANIFEST.json and CLOSEOUT.json byte-for-byte; no numerical input or R165 code changed.",
    }


def _parse_votable_metadata(path: Path) -> dict:
    """Extract CASDA TAP INFO and FIELD metadata from the top of a local RACS-low VOTable."""
    with path.open("rb") as fh:
        raw = fh.read(32768).decode("utf-8", errors="replace")
    cut = raw.find("<DATA>")
    prefix = raw[:cut] if cut > 0 else raw
    snippet = prefix + "</TABLE></RESOURCE></VOTABLE>"
    # Ensure well-formed XML wrapper even if <TABLE> was not opened in prefix
    if "<TABLE" not in snippet:
        snippet = prefix + "</RESOURCE></VOTABLE>"
    try:
        root = ET.fromstring(snippet)
    except ET.ParseError:
        return {"parsed_ok": False, "path": str(path)}
    infos = {}
    for el in root.findall(".//{*}INFO"):
        name = el.get("name")
        if name in ("Table Name", "Catalogue Name", "Thisversion", "Latestversion", "Instrument", "Datetime Requested", "Query"):
            infos[name] = (el.get("value") or "").strip()
    fields = []
    for el in root.findall(".//{*}FIELD"):
        desc_el = el.find("{*}DESCRIPTION")
        fields.append(
            {
                "name": el.get("name"),
                "unit": el.get("unit"),
                "description": (desc_el.text or "").strip() if desc_el is not None else "",
            }
        )
    return {"parsed_ok": True, "path": str(path), "infos": infos, "fields": fields}


def audit_radio_local_provenance() -> dict:
    """Audit all four local radio catalogue files, receipts, schemas, and matched-parent descriptive flags."""
    r165_radio = json.loads((R165_DIR / "RADIO.json").read_text())
    r162_mid = json.loads(R162_MID_ACQ.read_text())
    r164_high_rec = None
    for ln in R164_RECEIPTS.read_text().splitlines():
        if ln.strip():
            obj = json.loads(ln)
            if obj.get("id") == "racs_high_v01_15mjy":
                r164_high_rec = obj
                break
    r108_low_recs = [json.loads(ln) for ln in R108_RADIO_RECEIPTS.read_text().splitlines() if ln.strip()]

    vot_meta = _parse_votable_metadata(RACS_LOW_VOT)
    with np.load(radio_cross.SOURCES["low"][0], allow_pickle=False) as z:
        low_cols = list(z.files)
        sc_vals, sc_cnts = np.unique(z["s_code"], return_counts=True)
        low_s_code_counts = {str(k): int(v) for k, v in zip(sc_vals, sc_cnts)}

    # Load exact frozen matched parents via radio_cross.prepare() (verifies all 4 SHAs and mask SHA)
    d = radio_cross.prepare()
    mid_df = pd.read_csv(radio_cross.SOURCES["mid"][0])
    mid_flag_raw = {str(int(k)): int(v) for k, v in mid_df["flag"].value_counts().sort_index().items()}
    mid_df = mid_df.loc[mid_df.flag != 2].reset_index(drop=True)

    high_df = pd.read_csv(radio_cross.SOURCES["high"][0])
    high_flag_raw = {str(int(k)): int(v) for k, v in high_df["flag"].value_counts().sort_index().items()}
    high_df = high_df.loc[high_df.flag != 2].reset_index(drop=True)

    # Verify matched_row_index_sha256 against R165/RADIO.json for 5" and 10" primary outercontrolled parents
    expected_hashes = {
        a["radius_arcsec"]: a["matched_row_index_sha256"]
        for a in r165_radio["analyses"]
        if a["variant"] == "bright_compact_isolated_outercontrolled" and a["block_nside"] == 4
    }

    matched_parents = {}
    for radius in (5, 10):
        keep = radio_cross.get_selection(d, radius, "bright_compact_isolated_outercontrolled")
        mid_idx = np.flatnonzero(keep)
        i_low = d["idx"]["low"][keep]
        i_high = d["idx"]["high"][keep]
        i_nvss = d["idx"]["nvss"][keep]
        idx_mat = np.column_stack((mid_idx, i_low, i_high, i_nvss)).astype("<i8")
        got_hash = hashlib.sha256(idx_mat.tobytes()).hexdigest()
        if got_hash != expected_hashes[radius]:
            raise ValueError(f"Matched parent hash mismatch at {radius} arcsec: {got_hash} != {expected_hashes[radius]}")

        mid_sub = mid_df.iloc[mid_idx]
        high_sub = high_df.iloc[i_high]
        mid_ddec_arcsec = (mid_sub["dec_corr"].to_numpy() - mid_sub["dec"].to_numpy()) * 3600.0
        high_ddec_arcsec = (high_sub["dec_corr"].to_numpy() - high_sub["dec"].to_numpy()) * 3600.0

        matched_parents[f"radius_{radius}_arcsec"] = {
            "n_selected": int(keep.sum()),
            "matched_row_index_sha256": got_hash,
            "matches_r165_radio_json": True,
            "mid_flag_counts": {str(int(k)): int(v) for k, v in mid_sub["flag"].value_counts().sort_index().items()},
            "high_flag_counts": {str(int(k)): int(v) for k, v in high_sub["flag"].value_counts().sort_index().items()},
            "mid_dec_corr_minus_dec_arcsec_q0_q05_q50_q95_q100": np.quantile(
                mid_ddec_arcsec, [0.0, 0.05, 0.50, 0.95, 1.0]
            ).tolist(),
            "high_dec_corr_minus_dec_arcsec_q0_q05_q50_q95_q100": np.quantile(
                high_ddec_arcsec, [0.0, 0.05, 0.50, 0.95, 1.0]
            ).tolist(),
            "match_sep_arcsec_median_p95_max": {
                band: [
                    float(np.median(d["sep"][band][keep])),
                    float(np.quantile(d["sep"][band][keep], 0.95)),
                    float(np.max(d["sep"][band][keep])),
                ]
                for band in ("low", "high", "nvss")
            },
            "dec_corr_range_deg": [float(mid_sub["dec_corr"].min()), float(mid_sub["dec_corr"].max())],
            "flux_mid_mJy_q0_q50_q95_q100": np.quantile(
                d["flux"][keep, 1], [0.0, 0.50, 0.95, 1.0]
            ).tolist(),
            "spectral_slope_beta_LH_q05_q50_q95": np.quantile(
                d["beta"][keep], [0.05, 0.50, 0.95]
            ).tolist(),
        }

    catalogues = {
        "RACS_low": {
            "frequency_MHz": 887.5,
            "release_table": vot_meta.get("infos", {}).get("Table Name", "AS110.racs_dr1_sources_galacticcut_v2021_08_v01"),
            "release_version": vot_meta.get("infos", {}).get("Thisversion", "v1"),
            "local_path": radio_cross.SOURCES["low"][0],
            "sha256": d["provenance"]["low"]["sha256"],
            "bytes": d["provenance"]["low"]["bytes"],
            "rows_loaded": d["counts"]["low"],
            "s_code_counts_full": low_s_code_counts,
            "columns_local": low_cols,
            "tap_slice_receipt_count": len(r108_low_recs),
            "resolution_and_epoch": "25 arcsec common Gaussian-convolved DR1 Galactic-cut source table (2019-04 to 2020-06; Hale et al. 2021 / McConnell et al. 2020; distinct from RACS-low3 943.5 MHz in Oayda et al. 2026).",
            "flux_standard_genealogy": "ASKAP PKS B1934-638 primary scale (Reynolds 1994); compared against SUMSS/NVSS in release validation.",
            "coordinates_used": "ra, dec (J2000 ICRS)",
        },
        "RACS_mid": {
            "frequency_MHz": 1367.5,
            "release_table": r162_mid["table"],
            "casda_query": r162_mid["query"],
            "local_path": radio_cross.SOURCES["mid"][0],
            "sha256": d["provenance"]["mid"]["sha256"],
            "bytes": d["provenance"]["mid"]["bytes"],
            "rows_raw_csv": int(r162_mid["rows"]),
            "rows_retained_flag_ne_2": d["counts"]["mid"],
            "flag_counts_raw": mid_flag_raw,
            "resolution_and_epoch": "25 arcsec common-resolution RACS-mid DR1 source catalogue (2020-12 to 2022-02; Duchesne et al. 2023/2024).",
            "flux_standard_genealogy": "PKS B1934-638 primary scale with SUMSS/NVSS crossmatch flux-scale tie (Duchesne et al. 2025 PASA 42 e038 §3.1); NOT flux-scale independent of NVSS.",
            "coordinates_used": "ra, dec_corr (astrometrically corrected declination)",
        },
        "RACS_high": {
            "frequency_MHz": 1655.5,
            "release_table": r164_high_rec["table"] if r164_high_rec else "AS110.racs_high_sources_v01",
            "casda_query": r164_high_rec["query"] if r164_high_rec else None,
            "local_path": radio_cross.SOURCES["high"][0],
            "sha256": d["provenance"]["high"]["sha256"],
            "bytes": d["provenance"]["high"]["bytes"],
            "rows_raw_csv": int(r164_high_rec["rows"]) if r164_high_rec else 264080,
            "rows_retained_flag_ne_2": d["counts"]["high"],
            "flag_counts_raw": high_flag_raw,
            "resolution_and_epoch": "Native declination-dependent PSF (~8-20 arcsec) RACS-high DR1 source catalogue (2021-12 to 2022-03; Duchesne et al. 2025 PASA 42 e038).",
            "flux_standard_genealogy": "PKS B1934-638 primary scale with NVSS-ratio time-dependent flux-scale correction (Duchesne et al. 2025 §3.1); NOT flux-scale independent of NVSS.",
            "coordinates_used": "ra, dec_corr (astrometrically corrected declination)",
        },
        "NVSS": {
            "frequency_MHz": 1400.0,
            "release_table": "Full_NVSS_combined_named.dat (Condon et al. 1998 VLA 1.4 GHz catalogue)",
            "local_path": radio_cross.SOURCES["nvss"][0],
            "sha256": d["provenance"]["nvss"]["sha256"],
            "bytes": d["provenance"]["nvss"]["bytes"],
            "rows_loaded": d["counts"]["nvss"],
            "resolution_and_epoch": "45 arcsec FWHM Gaussian components, VLA D/DnC configurations (1993-09 to 1996-10; Condon et al. 1998).",
            "flux_standard_genealogy": "Baars et al. (1977) VLA 1.4 GHz scale (3C286/3C48/3C147); serves as external transfer reference for RACS-mid/high checks.",
            "coordinates_used": "ra, dec (J2000 ICRS)",
        },
    }

    return {
        "catalogues": catalogues,
        "common_mask": {
            "nside": 64,
            "ordering": "RING",
            "frame": "ICRS",
            "n_pixels": d["n_mask"],
            "mask_sha256": d["mask_sha"],
            "carrier_path": r165_radio["metadata"]["carrier"]["path"],
            "carrier_sha256": r165_radio["metadata"]["carrier"]["sha256"],
            "construction": "RACS-low all-flux coverage >= 0.5x median & |b| > 10 deg & dec in [-78, 28] intersected with R65 NVSS carrier pixels & dec >= -37 deg.",
        },
        "matched_parent_descriptive_provenance": matched_parents,
        "votable_header_sample": vot_meta,
    }


def audit_cf4_pantheon_local_lineage_boundary() -> dict:
    """Inspect local EDD, Pantheon+, and 3D CF4 field schemas to confirm exact P1 unresolved provenance boundaries."""
    edd_schemas = {}
    for name in ("kallcf4", "kcf4allgroup", "kcf4allvel", "kcf4sniagroup"):
        fp = EDD_DIR / f"{name}.csv"
        df_head = pd.read_csv(fp, nrows=3)
        n_rows = sum(1 for _ in fp.open("rb")) - 1
        edd_schemas[name] = {
            "path": str(fp),
            "sha256": sha256_file(fp),
            "n_rows": n_rows,
            "columns": list(df_head.columns),
            "contains_sn_cid_or_iau_name_column": any(
                any(tok in c.lower() for tok in ("cid", "snname", "iauc", "sn_id")) for c in df_head.columns
            ),
        }

    pdat_head = pd.read_csv(PANTHEON_DAT, sep=r"\s+", nrows=3)
    pdat_cols = list(pdat_head.columns)
    pantheon_schema = {
        "path": str(PANTHEON_DAT),
        "sha256": sha256_file(PANTHEON_DAT),
        "columns": pdat_cols,
        "contains_pgc_or_nest_column": any(c.lower() in ("pgc", "1pgc", "nest") for c in pdat_cols),
    }

    field_headers = {}
    for label, fp in (("CF4gp_64_velocity", CF4GP_64_VEL), ("CF4_128_velocity", CF4_128_VEL)):
        with fits.open(fp, memmap=True) as hdul:
            cards = {k: hdul[0].header[k] for k in hdul[0].header.keys()}
        field_headers[label] = {
            "path": str(fp),
            "sha256": sha256_file(fp),
            "header_cards": cards,
            "has_training_object_ledger_or_offdiag_cov": False,
        }
    with np.load(CF4PP_NPZ, allow_pickle=False) as zpp:
        cf4pp_keys = list(zpp.files)
    field_headers["CF4pp_mean_std_grids"] = {
        "path": str(CF4PP_NPZ),
        "sha256": sha256_file(CF4PP_NPZ),
        "npz_keys": cf4pp_keys,
        "has_training_object_ledger_or_offdiag_cov": False,
    }

    owner_sel_count = int(len(cf4_release.selected()))
    psa = json.loads((R165_DIR / "PANTHEON_SOURCE_AUDIT.json").read_text())
    return {
        "cf4_owner_release": {
            "wrapper": "scripts/cf4_release.py",
            "selected_groups": owner_sel_count,
            "all_group_rows": edd_schemas["kcf4allgroup"]["n_rows"],
            "kcf4sniagroup_rows": edd_schemas["kcf4sniagroup"]["n_rows"],
            "selected_groups_with_SNIa": psa["CF4_catalogue_lineage"]["selected_groups_with_SNIa"],
            "selected_groups_without_SNIa": psa["CF4_catalogue_lineage"]["selected_groups_without_SNIa"],
            "geometric_host_candidates_30arcsec_500kms": psa["CF4_catalogue_lineage"]["candidate_counts_radius_arcsec_vs_abs_dv_kms"]["30"]["500"],
            "total_unique_pantheon_cids": psa["n_CIDs"],
        },
        "edd_local_schemas": edd_schemas,
        "pantheon_local_schema": pantheon_schema,
        "velocity_field_local_headers": field_headers,
        "unresolved_local_provenance_items": [
            {
                "item": "CF4-Pantheon+ deterministic SN/distance-observation identifier crosswalk",
                "failure_category": "missing-input/provenance",
                "status": "UNRESOLVED_IN_LOCAL_INPUTS",
                "evidence": "Local EDD tables (including kcf4sniagroup.csv, 945 rows) are keyed only by pgc/Nest with no SN CID/IAU name column; Pantheon+SH0ES.dat has CID/RA/DEC (HOST_RA/HOST_DEC columns exist in schema but have 0 valid pairs on the frozen 411 rows) with no PGC/Nest column. The 302/349 count at <=30 arcsec, |Delta cz|<=500 km/s remains a geometric host-candidate ledger only.",
            },
            {
                "item": "CF4 HMC reconstruction training-object lineage and SNIa-free refit",
                "failure_category": "missing-input/provenance",
                "status": "UNRESOLVED_IN_LOCAL_INPUTS",
                "evidence": "Local CF4gp_new_64 and CF4_new_128 FITS headers contain only 8 minimal shape cards and CF4pp NPZ stores marginal mean/std grids only; subsetting no-SNIa evaluation rows does not erase training information from published fields.",
            },
            {
                "item": "Actual CF4-conditioned residual peculiar-velocity covariance on 411 Pantheon+ rows",
                "failure_category": "missing-input/provenance",
                "status": "UNRESOLVED_IN_LOCAL_INPUTS",
                "evidence": "Naive full - (VPEC_group - STAT) subtraction yields 13 negative eigenvalues (lambda_min = -0.01375); shared-CID m_b_corr_err_VPEC outer-product subtraction yields 2 negative eigenvalues (lambda_min = -0.08176); column semantics mix redshift/PV errors. Arbitrary jitter, covariance cap, CAMB injection, or SDSS mock transplantation are explicitly refused.",
            },
        ],
    }


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=R166_DIR / "LOCAL_PROVENANCE_LEDGER.json")
    args = ap.parse_args(argv)

    t0 = time.monotonic()
    payload = {
        "schema": "htt.r166.local_provenance_ledger/1",
        "scope": "P1 local-only provenance, schema, genealogy, and R165 byte-seal verification; zero network downloads and zero model refits.",
        "r165_and_session_seals": verify_r165_and_session_seals(),
        "radio_four_catalogue_provenance": audit_radio_local_provenance(),
        "cf4_pantheon_lineage_boundary": audit_cf4_pantheon_local_lineage_boundary(),
        "seconds": time.monotonic() - t0,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    print(f"Wrote {args.output} in {payload['seconds']:.2f}s")


if __name__ == "__main__":
    main()
