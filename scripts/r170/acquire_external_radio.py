"""R170 Step 1: Idempotent, SHA-256-verified acquisition of public RACS metadata,
CSIRO DAP 78906/60982 archives, MeerKLASS DR1, FIRST, and public injection/PAF repos
onto `/mnt/extdrive/htt_downloads/htt_r170/`.

Never writes downloaded data inside the git repository.
Always queries permanent DAP/TAP/archive URLs (never caches expiring S3 signed URLs).
Run with <= 8 cores (`taskset -c 0-7`) and PYTHONDONTWRITEBYTECODE=1.
"""
from __future__ import annotations

import concurrent.futures
import csv
import gzip
import hashlib
import io
import json
import subprocess
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import yaml

from scripts.r165 import radio_cross as r165

REPO_ROOT = Path(__file__).resolve().parents[2]
EXT_ROOT = Path("/mnt/extdrive/htt_downloads/htt_r170")
OUT_DOC_DIR = (
    REPO_ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204"
)

CASDA_TAP_SYNC = "https://casda.csiro.au/casda_vo_tools/tap/sync"

DIRECT_DOWNLOADS = [
    # Priority 2: CSIRO DAP collection 78906 (DOI: 10.25919/632w-cs51)
    {
        "key": "dap_78906_support_readme",
        "subdir": "csiro_dap",
        "filename": "dap_78906_support_readme.txt",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/support/9743",
        "expected_bytes": None,
        "expected_sha256": None,
    },
    {
        "key": "racs_mid1_paf_tar",
        "subdir": "csiro_dap",
        "filename": "RACS-mid1_PAF_temperature_series.tar",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/data/104153627",
        "expected_bytes": 626462720,
        "expected_sha256": None,
    },
    {
        "key": "racs_mid1_iqr_hpx",
        "subdir": "csiro_dap",
        "filename": "RACS-mid1.iqr.hpx",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/data/104153625",
        "expected_bytes": 100670400,
        "expected_sha256": "d0448fdaafb348e572e3ac897845de3e59a9f93d8922eb7a023518ccb3bfeb82",
    },
    {
        "key": "racs_mid1_noscale_srl_fits",
        "subdir": "csiro_dap",
        "filename": "RACS-mid1_noscale_srl.fits",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/data/104153629",
        "expected_bytes": 1540319040,
        "expected_sha256": "a3eeba1fb5df389b1b7ec536076d23265d12d639b8489c4de29a44e44d88696a",
    },
    {
        "key": "racs_low3_paf_tar",
        "subdir": "csiro_dap",
        "filename": "RACS-low3_PAF_temperature_series.tar",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/data/104153624",
        "expected_bytes": 125276160,
        "expected_sha256": None,
    },
    {
        "key": "racs_low3_iqr_hpx",
        "subdir": "csiro_dap",
        "filename": "RACS-low3.iqr.hpx",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/data/104153626",
        "expected_bytes": 402661440,
        "expected_sha256": "738f6584dac9d2b21b36d5de107fe8e158e9139f5be4f5d49240a72b73a2f4f1",
    },
    {
        "key": "racs_low3_sources_fits",
        "subdir": "csiro_dap",
        "filename": "RACS-low3_sources.fits",
        "url": "https://data.csiro.au/dap/ws/v2/collections/78906/data/104153628",
        "expected_bytes": 1461312000,
        "expected_sha256": "7fa137fd34e4b0ba28741dbc2a01dfbb9d98da57ddf65dc1a37a190e421308f1",
    },
    # Priority 2b: CSIRO DAP collection 60982 (RACS-mid1 time-domain / duplicate observations, DOI: 10.25919/p8ns-da63)
    {
        "key": "racs_mid_time_domain_sources_fits",
        "subdir": "csiro_dap",
        "filename": "RACS-mid_time_domain_sources.fits",
        "url": "https://data.csiro.au/dap/ws/v2/collections/60982/data/67386677",
        "expected_bytes": 1475582400,
        "expected_sha256": None,
    },
    # Priority 3: MeerKLASS L-band DR1 (1284 MHz, DOI: 10.48479/h9k3-7294)
    {
        "key": "meerklass_lband_dr1_srl_fits",
        "subdir": "external_surveys",
        "filename": "MeerKLASS_Lband_DR1_SRL.fits",
        "url": "https://archive-gw-1.kat.ac.za/public/repository/10.48479/h9k3-7294/data/MeerKLASS_Lband_DR1/MeerKLASS_Lband_DR1_SRL.fits",
        "expected_bytes": 15318720,
        "expected_sha256": None,
    },
    {
        "key": "meerklass_lband_dr1_gaul_fits",
        "subdir": "external_surveys",
        "filename": "MeerKLASS_Lband_DR1_GAUL.fits",
        "url": "https://archive-gw-1.kat.ac.za/public/repository/10.48479/h9k3-7294/data/MeerKLASS_Lband_DR1/MeerKLASS_Lband_DR1_GAUL.fits",
        "expected_bytes": 16462080,
        "expected_sha256": None,
    },
    {
        "key": "meerklass_lband_dr1_images_index",
        "subdir": "external_surveys",
        "filename": "MeerKLASS_Lband_DR1_images_index.html",
        "url": "https://archive-gw-1.kat.ac.za/public/repository/10.48479/h9k3-7294/data/MeerKLASS_Lband_DR1_images/index.html",
        "expected_bytes": None,
        "expected_sha256": None,
    },
    # Priority 4: FIRST (1400 MHz VLA 5" northern morphology/splitting reference)
    {
        "key": "first_14dec17_fits_gz",
        "subdir": "external_surveys",
        "filename": "first_14dec17.fits.gz",
        "url": "https://sundog.stsci.edu/first/catalogs/first_14dec17.fits.gz",
        "expected_bytes": 69006762,
        "expected_sha256": None,
    },
    {
        "key": "first_coverage_north_fits",
        "subdir": "external_surveys",
        "filename": "coverage-north-3arcmin-14dec17.fits",
        "url": "https://sundog.stsci.edu/first/catalogs/coverage-north-3arcmin-14dec17.fits",
        "expected_bytes": 14114880,
        "expected_sha256": None,
    },
    # Priority 1b: Official RACS-mid1 & RACS-high1 raw observation HTML pages
    {
        "key": "racs_mid1_raw_data_html",
        "subdir": "tap_and_obstables",
        "filename": "racs_mid1_raw_data.html",
        "url": "https://research.csiro.au/racs/home/data-2/racs-mid1-raw-data/",
        "expected_bytes": None,
        "expected_sha256": None,
    },
    {
        "key": "racs_high1_raw_data_html",
        "subdir": "tap_and_obstables",
        "filename": "racs_high1_raw_data.html",
        "url": "https://research.csiro.au/racs/racs-high1-dr1-raw-data/",
        "expected_bytes": None,
        "expected_sha256": None,
    },
]

OPTIONAL_PROBE_DOWNLOADS = [
    {
        "key": "mals_dr2v1_all_csv",
        "subdir": "external_surveys",
        "filename": "catalogue_malsdr2v1_all.csv",
        "url": "https://mals.iucaa.in/catalogue/catalogue_malsdr2v1_all.csv",
    },
    {
        "key": "mals_dr2v1_gauss_csv",
        "subdir": "external_surveys",
        "filename": "catalogue_malsdr2v1_gauss.csv",
        "url": "https://mals.iucaa.in/catalogue/catalogue_malsdr2v1_gauss.csv",
    },
]

CODE_REPOS = [
    ("racssf", "https://gitlab.com/Sunmish/racssf.git"),
    ("racsmos", "https://gitlab.com/Sunmish/racsmos.git"),
    ("cracking-into-racs-i", "https://github.com/o-oayda/cracking-into-racs-i.git"),
    ("TRECS", "https://github.com/abonaldi/TRECS.git"),
]

DEC_SLICES = [
    (-90.0, -60.0),
    (-60.0, -40.0),
    (-40.0, -30.0),
    (-30.0, -20.0),
    (-20.0, -10.0),
    (-10.0, 0.0),
    (0.0, 10.0),
    (10.0, 20.0),
    (20.0, 30.0),
    (30.0, 90.0),
]


def sha256_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class SimpleTableParser(HTMLParser):
    """Parse standard HTML <table><tr><td> rows cleanly without external HTML deps."""

    def __init__(self):
        super().__init__()
        self.tables = []
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._cur_table = []
        self._cur_row = []
        self._cur_cell = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t == "table":
            self._in_table = True
            self._cur_table = []
        elif t == "tr" and self._in_table:
            self._in_row = True
            self._cur_row = []
        elif t in ("td", "th") and self._in_row:
            self._in_cell = True
            self._cur_cell = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("td", "th") and self._in_cell:
            self._in_cell = False
            self._cur_row.append(" ".join("".join(self._cur_cell).split()))
        elif t == "tr" and self._in_row:
            self._in_row = False
            if self._cur_row:
                self._cur_table.append(self._cur_row)
        elif t == "table" and self._in_table:
            self._in_table = False
            if self._cur_table:
                self.tables.append(self._cur_table)

    def handle_data(self, data):
        if self._in_cell:
            self._cur_cell.append(data)


def download_file_curl(item: dict) -> dict:
    dest = EXT_ROOT / item["subdir"] / item["filename"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    expected_bytes = item.get("expected_bytes")
    expected_sha = item.get("expected_sha256")

    t0 = time.monotonic()
    reused = False
    if dest.exists():
        sz = dest.stat().st_size
        if expected_bytes is None or sz == expected_bytes:
            if expected_sha is None or sha256_file(dest) == expected_sha:
                reused = True

    if not reused:
        cmd = [
            "curl",
            "--http1.1",
            "--fail",
            "--location",
            "--silent",
            "--show-error",
            "--retry",
            "3",
            "--retry-delay",
            "5",
            "--connect-timeout",
            "30",
            "--max-time",
            "900",
            "-C",
            "-",
            item["url"],
            "--output",
            str(tmp),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            # Retry once without -C - in case server rejects resume on fresh temp
            if tmp.exists():
                tmp.unlink()
            cmd_fresh = [c for c in cmd if c not in ("-C", "-")]
            proc = subprocess.run(cmd_fresh, capture_output=True, text=True)
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Download failed for {item['key']} ({item['url']}): {proc.stderr.strip()}"
                )
        tmp.replace(dest)

    actual_bytes = dest.stat().st_size
    if expected_bytes is not None and actual_bytes != expected_bytes:
        raise ValueError(
            f"Byte size mismatch for {item['key']}: got {actual_bytes}, expected {expected_bytes}"
        )
    actual_sha = sha256_file(dest)
    if expected_sha is not None and actual_sha != expected_sha:
        raise ValueError(
            f"SHA-256 mismatch for {item['key']}: got {actual_sha}, expected {expected_sha}"
        )
    return {
        "key": item["key"],
        "url": item["url"],
        "dest": str(dest),
        "status": "reused" if reused else "downloaded",
        "bytes": actual_bytes,
        "expected_bytes": expected_bytes,
        "sha256": actual_sha,
        "expected_sha256": expected_sha,
        "sha256_verified": expected_sha is not None,
        "seconds": round(time.monotonic() - t0, 2),
    }


def probe_optional_downloads() -> list[dict]:
    results = []
    for item in OPTIONAL_PROBE_DOWNLOADS:
        dest = EXT_ROOT / item["subdir"] / item["filename"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.monotonic()
        try:
            req = urllib.request.Request(
                item["url"],
                method="HEAD",
                headers={"User-Agent": "htt-research/1.0"},
            )
            with urllib.request.urlopen(req, timeout=12) as r:
                status = r.status
                cl = r.headers.get("Content-Length")
            # Reachable -> download!
            rec = download_file_curl(
                {
                    **item,
                    "expected_bytes": int(cl) if cl and cl.isdigit() else None,
                    "expected_sha256": None,
                }
            )
            results.append(rec)
        except Exception as exc:
            results.append(
                {
                    "key": item["key"],
                    "url": item["url"],
                    "dest": str(dest),
                    "status": "REMOTE_UNAVAILABLE_AT_RUN",
                    "error": str(exc),
                    "seconds": round(time.monotonic() - t0, 2),
                }
            )
    # Also probe VizieR ASU-TSV for MALS DR1 (J/A+A/690/A163), Apertif DR1 (J/A+A/667/A39), T-RECS (VII/282)
    for key, cat in [
        ("vizier_mals_dr1_probe", "J/A+A/690/A163"),
        ("vizier_apertif_dr1_probe", "J/A+A/667/A39"),
        ("vizier_trecs_probe", "VII/282"),
    ]:
        u = f"https://vizier.cds.unistra.fr/viz-bin/asu-tsv?-source={urllib.parse.quote(cat)}&-out.max=5"
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(
                urllib.request.Request(u, headers={"User-Agent": "htt-research/1.0"}),
                timeout=15,
            ) as r:
                txt = r.read(4096).decode("utf-8", "replace")
            has_table = (not ("not found" in txt.lower() or "no catalogue" in txt.lower())) and len(
                [ln for ln in txt.splitlines() if ln and not ln.startswith("#")]
            ) >= 2
            results.append(
                {
                    "key": key,
                    "catalogue": cat,
                    "url": u,
                    "status": "VIZIER_TABLE_PRESENT" if has_table else "VIZIER_NOT_FOUND_OR_EMPTY",
                    "sample_lines": [ln for ln in txt.splitlines() if ln and not ln.startswith("#")][:4],
                    "seconds": round(time.monotonic() - t0, 2),
                }
            )
        except Exception as exc:
            results.append(
                {
                    "key": key,
                    "catalogue": cat,
                    "url": u,
                    "status": "REMOTE_UNAVAILABLE_AT_RUN",
                    "error": str(exc),
                    "seconds": round(time.monotonic() - t0, 2),
                }
            )
    return results


def clone_code_repos() -> list[dict]:
    repo_base = EXT_ROOT / "code_repos"
    repo_base.mkdir(parents=True, exist_ok=True)
    out = []
    for name, url in CODE_REPOS:
        dest = repo_base / name
        t0 = time.monotonic()
        if not (dest / ".git").exists():
            proc = subprocess.run(
                ["git", "clone", "--depth", "1", url, str(dest)],
                capture_output=True,
                text=True,
                timeout=180,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"git clone failed for {name}: {proc.stderr.strip()}")
            status = "cloned"
        else:
            status = "reused"
        head = subprocess.check_output(
            ["git", "-C", str(dest), "rev-parse", "HEAD"], text=True
        ).strip()
        out.append(
            {
                "name": name,
                "url": url,
                "dest": str(dest),
                "status": status,
                "head_commit": head,
                "seconds": round(time.monotonic() - t0, 2),
            }
        )
    return out


def tap_query_csv(adql: str, timeout: int = 180) -> str:
    data = urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql}
    ).encode("utf-8")
    req = urllib.request.Request(
        CASDA_TAP_SYNC,
        data=data,
        headers={"User-Agent": "htt-research/1.0"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)
    raise RuntimeError("unreachable")


def fetch_casda_tap_metadata() -> dict:
    tap_dir = EXT_ROOT / "tap_and_obstables"
    tap_dir.mkdir(parents=True, exist_ok=True)
    receipt = {}

    specs = [
        (
            "racs_mid_25arcsec",
            "AS110.racs_mid_25arcsec_sources_v01",
            "(total_flux >= 20 OR peak_flux >= 20)",
            [
                "id", "field_id", "source_id", "ra", "dec", "dec_corr",
                "total_flux", "e_total_flux_pybdsf", "e_total_flux",
                "peak_flux", "e_peak_flux", "maj_axis", "min_axis", "pa",
                "dc_maj_axis", "dc_min_axis", "noise", "tile_l", "tile_m",
                "tile_sep", "psf_maj", "psf_min", "psf_pa", "s_code",
                "n_gaussians", "flag", "scan_start_mjd", "scan_length",
                "sbid", "e_flux_scale",
            ],
            Path(r165.SOURCES["mid"][0]),
        ),
        (
            "racs_high",
            "AS110.racs_high_sources_v01",
            "(total_flux >= 15 OR peak_flux >= 15)",
            [
                "id", "field_id", "source_id", "ra", "dec", "dec_corr",
                "total_flux", "e_total_flux_pybdsf", "e_total_flux",
                "peak_flux", "e_peak_flux", "maj_axis", "min_axis", "pa",
                "dc_maj_axis", "dc_min_axis", "noise", "tile_l", "tile_m",
                "tile_sep", "psf_maj", "psf_min", "psf_pa", "s_code",
                "n_gaussians", "flag",
            ],
            Path(r165.SOURCES["high"][0]),
        ),
    ]

    for key, tbl, cut, cols, local_csv in specs:
        merged_path = tap_dir / f"{key}_tap_meta.csv.gz"
        t0 = time.monotonic()
        if not merged_path.exists():
            col_sql = ", ".join(cols)
            frames = []
            slice_counts = {}
            for idx_s, (lo, hi) in enumerate(DEC_SLICES):
                cond = (
                    f"dec >= {lo} AND dec <= {hi}"
                    if idx_s == len(DEC_SLICES) - 1
                    else f"dec >= {lo} AND dec < {hi}"
                )
                adql = f"SELECT {col_sql} FROM {tbl} WHERE {cut} AND {cond}"
                txt = tap_query_csv(adql, timeout=180)
                df_s = pd.read_csv(io.StringIO(txt))
                slice_counts[f"{lo}_{hi}"] = int(len(df_s))
                frames.append(df_s)
            df = pd.concat(frames, ignore_index=True)
            if not df["id"].is_unique:
                df = df.drop_duplicates(subset=["id"]).reset_index(drop=True)
            df.to_csv(merged_path, index=False, compression="gzip")
            status = "queried"
        else:
            df = pd.read_csv(merged_path)
            slice_counts = None
            status = "reused"

        # Verify 100% exact id match to local snapshot
        local_ids = pd.read_csv(local_csv, usecols=["id"])["id"].to_numpy()
        matched = int(pd.Series(local_ids).isin(set(df["id"].to_numpy())).sum())
        if matched != len(local_ids):
            raise ValueError(
                f"TAP id recovery incomplete for {key}: {matched}/{len(local_ids)}"
            )
        receipt[key] = {
            "table": tbl,
            "filter": cut,
            "dest": str(merged_path),
            "status": status,
            "tap_rows": int(len(df)),
            "local_snapshot_rows": int(len(local_ids)),
            "local_id_exact_matches": matched,
            "bytes": merged_path.stat().st_size,
            "sha256": sha256_file(merged_path),
            "slice_counts": slice_counts,
            "seconds": round(time.monotonic() - t0, 2),
        }
    return receipt


def parse_official_obs_tables_and_obscore() -> dict:
    tap_dir = EXT_ROOT / "tap_and_obstables"
    out = {}
    high_sbids = []

    for key, html_name, csv_name in [
        ("racs_mid1_obs_table", "racs_mid1_raw_data.html", "racs_mid1_obs_table.csv"),
        ("racs_high1_obs_table", "racs_high1_raw_data.html", "racs_high1_obs_table.csv"),
    ]:
        html_path = tap_dir / html_name
        csv_path = tap_dir / csv_name
        parser = SimpleTableParser()
        parser.feed(html_path.read_text(encoding="utf-8", errors="replace"))
        # Select the largest table containing RACS field rows
        best = max(parser.tables, key=len)
        header = best[0]
        rows = [r for r in best[1:] if len(r) >= 7 and r[0].startswith("RACS_")]
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["field", "sbid", "date_utc", "psf_maj_arcsec", "psf_min_arcsec", "psf_pa_deg", "rms_ujy"])
            for r in rows:
                w.writerow(r[:7])
        sbids = sorted(set(int(r[1]) for r in rows))
        fields = [r[0] for r in rows]
        field_counts = pd.Series(fields).value_counts()
        if key == "racs_high1_obs_table":
            high_sbids = sbids
        out[key] = {
            "source_html": str(html_path),
            "dest_csv": str(csv_path),
            "header_detected": header[:7],
            "total_obs_rows": int(len(rows)),
            "unique_sbids": int(len(sbids)),
            "unique_fields": int(len(field_counts)),
            "multi_sbid_fields": int((field_counts > 1).sum()),
            "sha256": sha256_file(csv_path),
        }

    # Query ivoa.obscore for RACS-high1 SBIDs to obtain t_min/t_max MJD and confirm HTTP 401 on DataLink
    obs_path = tap_dir / "racs_high1_obscore.csv.gz"
    if not obs_path.exists():
        frames = []
        for i in range(0, len(high_sbids), 150):
            batch = high_sbids[i : i + 150]
            in_list = ",".join(f"'ASKAP-{s}'" for s in batch)
            adql = (
                "SELECT obs_id, filename, t_min, t_max, s_resolution, access_url, access_format "
                f"FROM ivoa.obscore WHERE obs_id IN ({in_list}) AND "
                "(filename LIKE 'image.i.%restored%.fits' OR filename LIKE 'weights.i.%.fits' "
                "OR filename LIKE 'noiseMap.%' OR filename LIKE 'componentResidual.%')"
            )
            txt = tap_query_csv(adql, timeout=180)
            df_b = pd.read_csv(io.StringIO(txt))
            if len(df_b):
                frames.append(df_b)
        df_obs = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        df_obs.to_csv(obs_path, index=False, compression="gzip")
        obs_status = "queried"
    else:
        df_obs = pd.read_csv(obs_path)
        obs_status = "reused"

    # Probe one restored-image DataLink URL without authentication to record exact HTTP status (expected 401)
    auth_probe = {"status": "not_probed"}
    if len(df_obs) and "access_url" in df_obs.columns:
        sample_urls = df_obs.loc[
            df_obs["filename"].astype(str).str.contains("restored", na=False),
            "access_url",
        ].dropna()
        if len(sample_urls):
            probe_url = str(sample_urls.iloc[0])
            try:
                req = urllib.request.Request(probe_url, headers={"User-Agent": "htt-research/1.0"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    auth_probe = {"url": probe_url, "http_status": r.status}
            except urllib.error.HTTPError as e:
                auth_probe = {
                    "url": probe_url,
                    "http_status": e.code,
                    "note": "Public CASDA DataLink image staging requires OPAL/CSIRO login (expected HTTP 401).",
                }
            except Exception as e:
                auth_probe = {"url": probe_url, "error": str(e)}

    out["racs_high1_obscore"] = {
        "dest": str(obs_path),
        "status": obs_status,
        "rows": int(len(df_obs)),
        "unique_obs_ids": int(df_obs["obs_id"].nunique()) if len(df_obs) else 0,
        "bytes": obs_path.stat().st_size,
        "sha256": sha256_file(obs_path),
        "unauthenticated_image_datalink_probe": auth_probe,
    }
    return out


def extract_and_verify_paf_tar() -> dict:
    tar_path = EXT_ROOT / "csiro_dap/RACS-mid1_PAF_temperature_series.tar"
    extract_dir = EXT_ROOT / "csiro_dap/RACS-mid1_PAF_temperature_series"
    extract_dir.mkdir(parents=True, exist_ok=True)
    req_yaml = EXT_ROOT / "code_repos/cracking-into-racs-i/required-data.yaml"
    req_data = yaml.safe_load(req_yaml.read_text(encoding="utf-8"))
    expected_map = {
        entry["filename"]: entry["sha256"]
        for entry in req_data["racs_mid1_paf_temperatures"]["files"]
    }

    with tarfile.open(tar_path, "r") as tf:
        members = [m for m in tf.getmembers() if m.isfile() and m.name.endswith(".csv")]
        for m in members:
            target = extract_dir / Path(m.name).name
            if not target.exists() or target.stat().st_size != m.size:
                with tf.extractfile(m) as src, target.open("wb") as dst:
                    dst.write(src.read())

    verified = {}
    mismatches = []
    for fname, exp_sha in sorted(expected_map.items()):
        p = extract_dir / fname
        if not p.exists():
            mismatches.append({"filename": fname, "error": "missing"})
            continue
        got_sha = sha256_file(p)
        if got_sha != exp_sha:
            mismatches.append({"filename": fname, "expected": exp_sha, "got": got_sha})
        verified[fname] = {"bytes": p.stat().st_size, "sha256": got_sha}

    if mismatches:
        raise ValueError(f"PAF CSV verification mismatches: {mismatches[:3]}")

    # Also extract RACS-low3 PAF tar
    low3_tar = EXT_ROOT / "csiro_dap/RACS-low3_PAF_temperature_series.tar"
    low3_dir = EXT_ROOT / "csiro_dap/RACS-low3_PAF_temperature_series"
    low3_dir.mkdir(parents=True, exist_ok=True)
    low3_count = 0
    with tarfile.open(low3_tar, "r") as tf:
        for m in tf.getmembers():
            if m.isfile() and m.name.endswith(".csv"):
                target = low3_dir / Path(m.name).name
                if not target.exists() or target.stat().st_size != m.size:
                    with tf.extractfile(m) as src, target.open("wb") as dst:
                        dst.write(src.read())
                low3_count += 1

    return {
        "mid1_extract_dir": str(extract_dir),
        "mid1_verified_antenna_csvs": len(verified),
        "mid1_all_36_match_required_data_yaml": len(verified) == 36 and not mismatches,
        "low3_extract_dir": str(low3_dir),
        "low3_extracted_antenna_csvs": low3_count,
    }


def run_acquisition() -> dict:
    t0 = time.monotonic()
    EXT_ROOT.mkdir(parents=True, exist_ok=True)
    OUT_DOC_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Parallel bounded downloads (max 4 workers)
    direct_results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(download_file_curl, item) for item in DIRECT_DOWNLOADS]
        for f in futs:
            direct_results.append(f.result())

    # 2. Clone public code repos onto extdrive
    repo_results = clone_code_repos()

    # 3. Extract and SHA-verify all 36 PAF antenna CSVs against required-data.yaml
    paf_verify = extract_and_verify_paf_tar()

    # 4. Query CASDA TAP metadata (100% exact id recovery) + parse official obs tables + obscore
    tap_results = fetch_casda_tap_metadata()
    obs_results = parse_official_obs_tables_and_obscore()

    # 5. Probe optional/unstable endpoints (MALS / VizieR) without blocking
    optional_results = probe_optional_downloads()

    manifest = {
        "schema": "htt.r170.acquisition_manifest/1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "ext_root": str(EXT_ROOT),
        "direct_downloads": direct_results,
        "casda_tap_metadata": tap_results,
        "official_obs_tables_and_obscore": obs_results,
        "paf_tar_verification": paf_verify,
        "code_repositories": repo_results,
        "optional_endpoint_probes": optional_results,
        "total_seconds": round(time.monotonic() - t0, 2),
    }
    text = json.dumps(manifest, indent=2, allow_nan=False) + "\n"
    (EXT_ROOT / "ACQUISITION_MANIFEST.json").write_text(text, encoding="utf-8")
    (OUT_DOC_DIR / "ACQUISITION_MANIFEST.json").write_text(text, encoding="utf-8")
    return manifest


if __name__ == "__main__":
    m = run_acquisition()
    print(
        json.dumps(
            {
                "total_seconds": m["total_seconds"],
                "direct_ok": len(m["direct_downloads"]),
                "paf_36_verified": m["paf_tar_verification"]["mid1_all_36_match_required_data_yaml"],
                "tap_mid_matched": m["casda_tap_metadata"]["racs_mid_25arcsec"]["local_id_exact_matches"],
                "tap_high_matched": m["casda_tap_metadata"]["racs_high"]["local_id_exact_matches"],
                "obscore_high_obs": m["official_obs_tables_and_obscore"]["racs_high1_obscore"]["unique_obs_ids"],
                "repos": [(r["name"], r["head_commit"][:10]) for r in m["code_repositories"]],
                "optional": [(o["key"], o["status"]) for o in m["optional_endpoint_probes"]],
            },
            indent=2,
        )
    )
