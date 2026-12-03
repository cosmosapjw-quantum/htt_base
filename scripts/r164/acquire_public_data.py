"""Atomically acquire reachable external public astronomy datasets into /mnt/extdrive/htt_downloads/htt_r164/."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from astropy.io import fits

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R164_DIR = PROGRAM / "R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203"
DOWNLOAD_ROOT = Path("/mnt/extdrive/htt_downloads/htt_r164")
RECEIPTS_PATH = DOWNLOAD_ROOT / "RECEIPTS.jsonl"
UA = {"User-Agent": "htt-r164-public-acquisition/1.0"}

CASDA_TAP = "https://casda.csiro.au/casda_vo_tools/tap/sync"
RACS_HIGH_TABLE = "AS110.racs_high_sources_v01"
RACS_HIGH_COLS = "id,ra,dec,dec_corr,total_flux,peak_flux,flag"
RACS_HIGH_FILTER = "(total_flux >= 15 OR peak_flux >= 15) AND dec BETWEEN -42 AND 33"

VIZIER_CFA = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
IP2I_BASE = "https://projets.ip2i.in2p3.fr/cosmicflows/"
IP2I_FILES = (
    ("CF4gp_new_64-z008_velocity.fits", 3_150_720),
    ("CF4gp_new_64-z008_delta.fits", 1_054_080),
    ("CF4gp_new_64-z008_velocity_cube_error.fits", 2_102_400),
    ("CF4_new_64-z008_velocity.fits", 3_150_720),
    ("CF4_new_64-z008_delta.fits", 1_054_080),
    ("CF4_new_64-z008_velocity_cube_error.fits", 2_102_400),
    ("CF4_new_128-z008_watersheds-fits.zip", 67_127_665),
)


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def append_receipt(rec: dict) -> None:
    DOWNLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    row = dict(rec)
    row["recorded_at_utc"] = now_utc()
    with RECEIPTS_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def _download_with_retries(url: str, dest: Path, *, timeout: int = 180, max_bytes: int = 200_000_000) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(1, 4):
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".r164-", delete=False) as tf:
                tmp = Path(tf.name)
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    cl_hdr = resp.headers.get("Content-Length")
                    expected_len = int(cl_hdr) if cl_hdr and cl_hdr.isdigit() else None
                    final_url = resp.geturl()
                    status = resp.status
                    total = 0
                    sha = hashlib.sha256()
                    while True:
                        chunk = resp.read(1 << 20)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            raise ValueError(f"{dest.name}: exceeded max_bytes={max_bytes}")
                        sha.update(chunk)
                        tf.write(chunk)
                    tf.flush()
                    os.fsync(tf.fileno())
            if expected_len is not None and total != expected_len:
                raise IOError(f"{dest.name}: truncated download {total} != {expected_len}")
            os.replace(tmp, dest)
            tmp = None
            return {
                "status": "FETCHED",
                "http_status": status,
                "url": url,
                "final_url": final_url,
                "bytes": total,
                "sha256": sha.hexdigest(),
            }
        except Exception as e:
            last_err = e
            if tmp is not None:
                tmp.unlink(missing_ok=True)
            if attempt < 3:
                time.sleep(5 * attempt)
    raise RuntimeError(f"Failed downloading {url} after 3 attempts: {last_err}")


def verify_racs_high_csv(path: Path, expected_rows: int | None = None) -> dict:
    cols_want = RACS_HIGH_COLS.split(",")
    flag_counts: dict[str, int] = {}
    last_id = None
    n = 0
    bad_finite = 0
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != cols_want:
            raise ValueError(f"RACS-high schema mismatch: {reader.fieldnames} != {cols_want}")
        for row in reader:
            rid = int(row["id"])
            if last_id is not None and rid <= last_id:
                raise ValueError(f"RACS-high id not strictly ascending at {rid}")
            last_id = rid
            fl = row["flag"].strip()
            flag_counts[fl] = flag_counts.get(fl, 0) + 1
            if fl != "2":
                for col in ("ra", "dec", "dec_corr", "total_flux", "peak_flux"):
                    v = float(row[col])
                    if not (v == v and abs(v) < 1e30):
                        bad_finite += 1
            n += 1
    if expected_rows is not None and n != expected_rows:
        raise ValueError(f"RACS-high row count mismatch: {n} != {expected_rows}")
    if bad_finite != 0:
        raise ValueError(f"RACS-high has {bad_finite} non-finite values on flag != 2 rows")
    return {
        "rows": n,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "flag_counts": dict(sorted(flag_counts.items())),
    }


def acquire_racs_high() -> dict:
    dest_dir = DOWNLOAD_ROOT / "radio"
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / "racs_high_v01_15mjy.csv"

    # Query exact release row count first
    q_count = f"SELECT COUNT(*) AS n FROM {RACS_HIGH_TABLE} WHERE {RACS_HIGH_FILTER}"
    u_count = CASDA_TAP + "?" + urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "votable", "MAXREC": 500000, "QUERY": q_count}
    )
    with urllib.request.urlopen(urllib.request.Request(u_count, headers=UA), timeout=60) as r:
        doc = ET.fromstring(r.read())
    for info in doc.findall(".//{*}INFO[@name='QUERY_STATUS']"):
        if info.get("value") != "OK":
            raise ValueError(f"CASDA count query failed: {info.text}")
    expected_n = int(doc.findtext(".//{*}TR/{*}TD"))
    if not 0 < expected_n <= 500000:
        raise ValueError(f"RACS-high row count out of MAXREC range: {expected_n}")

    q_data = f"SELECT {RACS_HIGH_COLS} FROM {RACS_HIGH_TABLE} WHERE {RACS_HIGH_FILTER} ORDER BY id"
    u_data = CASDA_TAP + "?" + urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "MAXREC": 500000, "QUERY": q_data}
    )

    action = "REUSED"
    if not target.is_file():
        _download_with_retries(u_data, target, timeout=240, max_bytes=100_000_000)
        action = "FETCHED"
    ver = verify_racs_high_csv(target, expected_rows=expected_n)
    rec = {
        "lane": "radio",
        "id": "racs_high_v01_15mjy",
        "action": action,
        "service": CASDA_TAP,
        "table": RACS_HIGH_TABLE,
        "frequency_mhz": 1655.5,
        "query": q_data,
        "path": str(target),
        **ver,
    }
    append_receipt(rec)
    print(f"[RACS-high] {action}: {ver['rows']} rows, {ver['bytes']} bytes, sha256={ver['sha256'][:16]}", flush=True)
    return rec


def parse_vizier_asu_tsv(path: Path, required_cols: tuple[str, ...]) -> dict:
    raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    data_lines = [ln for ln in raw_lines if ln.strip() and not ln.lstrip().startswith("#")]
    if len(data_lines) < 4:
        raise ValueError(f"{path.name}: unexpected short VizieR TSV ({len(data_lines)} lines)")
    header = [c.strip() for c in data_lines[0].split("\t")]
    missing = [c for c in required_cols if c not in header]
    if missing:
        raise ValueError(f"{path.name}: missing columns {missing} in {header}")
    # VizieR asu-tsv format: line 0 = header, line 1 = units, line 2 = dashes, line 3.. = data
    rows = []
    idx_map = [header.index(c) for c in required_cols]
    for ln in data_lines[3:]:
        parts = ln.split("\t")
        if len(parts) < len(header):
            continue
        rows.append(tuple(parts[i].strip() for i in idx_map))
    rows_sorted = sorted(rows)
    canonical_sha = hashlib.sha256(
        json.dumps(rows_sorted, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    return {
        "columns": header,
        "required_columns_verified": list(required_cols),
        "rows": len(rows),
        "bytes": path.stat().st_size,
        "raw_sha256": sha256_file(path),
        "canonical_sorted_rows_sha256": canonical_sha,
    }


def acquire_vizier_frame_tables() -> dict:
    dest_dir = DOWNLOAD_ROOT / "frame"
    dest_dir.mkdir(parents=True, exist_ok=True)
    specs = (
        (
            "cf4_w1tf_table1",
            "J/ApJ/902/145/table1",
            "-out=PGC,Name,HRV,Wmx,e_Wmx,W1mag,QWflag,_RA,_DE&-out.max=unlimited",
            "vizier_J_ApJ_902_145_table1.tsv",
            ("PGC", "HRV", "QWflag", "_RA", "_DE"),
        ),
        (
            "cf4_w1tf_table4",
            "J/ApJ/902/145/table4",
            "-out.all&-out.max=unlimited",
            "vizier_J_ApJ_902_145_table4.tsv",
            ("PGC", "Vls", "Vcmb", "f", "DM-W1", "e_DM-W1"),
        ),
        (
            "twomrs_table3",
            "J/ApJS/199/26/table3",
            "-out=ID,RAJ2000,DEJ2000,Ktmag,Kcmag,E(B-V),cz,type&-out.max=unlimited",
            "vizier_J_ApJS_199_26_table3.tsv",
            ("ID", "RAJ2000", "DEJ2000", "Ktmag", "cz"),
        ),
    )
    out = {}
    for key, src, query_tail, fname, req_cols in specs:
        url = f"{VIZIER_CFA}?-source={src}&{query_tail}"
        target = dest_dir / fname
        action = "REUSED"
        if not target.is_file():
            _download_with_retries(url, target, timeout=180, max_bytes=100_000_000)
            action = "FETCHED"
        parsed = parse_vizier_asu_tsv(target, req_cols)
        if parsed["rows"] < 1000:
            raise ValueError(f"{key}: suspiciously few rows ({parsed['rows']})")
        rec = {
            "lane": "frame",
            "id": key,
            "source": src,
            "url": url,
            "action": action,
            "path": str(target),
            **parsed,
        }
        if key == "twomrs_table3":
            cds_gz = Path("/mnt/extdrive/workdir/raw/jwst_sn/cds_2mrs_table3.dat.gz")
            if cds_gz.is_file():
                with gzip.open(cds_gz, "rt", encoding="utf-8", errors="replace") as gz:
                    n_gz = sum(1 for ln in gz if ln.strip())
                rec["extdrive_cds_2mrs_dat_gz_rows"] = n_gz
                rec["extdrive_cds_2mrs_dat_gz_sha256"] = sha256_file(cds_gz)
                rec["row_count_matches_cds_gz"] = parsed["rows"] == n_gz
        append_receipt(rec)
        print(f"[VizieR {key}] {action}: {parsed['rows']} rows, canonical_sha={parsed['canonical_sorted_rows_sha256'][:16]}", flush=True)
        out[key] = rec
    return out


def inspect_ip2i_file(path: Path) -> dict:
    if path.suffix == ".fits":
        with fits.open(path, memmap=True) as hdul:
            hdul.verify("exception")
            h0 = hdul[0]
            hdr = {
                k: h0.header[k]
                for k in ("NAXIS", "NAXIS1", "NAXIS2", "NAXIS3", "NAXIS4", "CRVAL1", "CDELT1", "CTYPE1", "BUNIT")
                if k in h0.header
            }
            return {
                "format": "fits",
                "n_hdus": len(hdul),
                "primary_shape": list(h0.data.shape) if h0.data is not None else None,
                "primary_dtype": str(h0.data.dtype) if h0.data is not None else None,
                "header_summary": hdr,
            }
    if path.suffix == ".zip":
        with zipfile.ZipFile(path, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise ValueError(f"ZIP CRC error in {path.name} member {bad}")
            members = [{"name": info.filename, "size": info.file_size} for info in zf.infolist()]
            return {"format": "zip", "crc_ok": True, "member_count": len(members), "members": members}
    return {"format": path.suffix}


def acquire_ip2i_cosmicflows() -> dict:
    dest_dir = DOWNLOAD_ROOT / "cosmicflows_ip2i"
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for fname, expected_bytes in IP2I_FILES:
        url = IP2I_BASE + fname
        target = dest_dir / fname
        action = "REUSED"
        if not target.is_file() or target.stat().st_size != expected_bytes:
            _download_with_retries(url, target, timeout=180, max_bytes=expected_bytes + 1024)
            action = "FETCHED"
        sz = target.stat().st_size
        if sz != expected_bytes:
            raise ValueError(f"IP2I {fname}: size {sz} != expected {expected_bytes}")
        meta = inspect_ip2i_file(target)
        rec = {
            "lane": "cosmicflows_ip2i",
            "id": fname,
            "url": url,
            "action": action,
            "path": str(target),
            "bytes": sz,
            "sha256": sha256_file(target),
            **meta,
        }
        append_receipt(rec)
        print(f"[IP2I {fname}] {action}: {sz} bytes, sha256={rec['sha256'][:16]}", flush=True)
        out[fname] = rec
    return out


def acquire_desi_fp_and_route_probes() -> dict:
    dest_dir = DOWNLOAD_ROOT / "desi_fp_dr1"
    dest_dir.mkdir(parents=True, exist_ok=True)

    # 1. Zenodo 17784593 record metadata + README.md
    rec_url = "https://zenodo.org/api/records/17784593"
    rec_path = dest_dir / "zenodo_17784593_record.json"
    act_rec = "REUSED"
    if not rec_path.is_file():
        _download_with_retries(rec_url, rec_path, timeout=30, max_bytes=2_000_000)
        act_rec = "FETCHED"
    zmeta = json.loads(rec_path.read_text(encoding="utf-8"))
    readme_entry = next(f for f in zmeta["files"] if f["key"] == "README.md")
    readme_url = readme_entry["links"]["self"]
    expected_md5 = readme_entry["checksum"].removeprefix("md5:")
    readme_path = dest_dir / "README.md"
    act_rm = "REUSED"
    if not readme_path.is_file():
        _download_with_retries(readme_url, readme_path, timeout=30, max_bytes=1_000_000)
        act_rm = "FETCHED"
    got_md5 = md5_file(readme_path)
    if got_md5 != expected_md5:
        raise ValueError(f"Zenodo 17784593 README.md MD5 mismatch: {got_md5} != {expected_md5}")

    zenodo_rec = {
        "lane": "desi_fp_dr1",
        "id": "zenodo_17784593",
        "title": zmeta.get("metadata", {}).get("title"),
        "doi": zmeta.get("doi"),
        "record_action": act_rec,
        "readme_action": act_rm,
        "readme_path": str(readme_path),
        "readme_bytes": readme_path.stat().st_size,
        "readme_md5": got_md5,
        "readme_md5_match": True,
        "readme_sha256": sha256_file(readme_path),
        "readme_text": readme_path.read_text(encoding="utf-8", errors="replace").strip(),
        "file_count_in_record": len(zmeta.get("files", [])),
    }
    append_receipt(zenodo_rec)

    # 2. Bounded read-only probes of remaining upstream routes (NEVER contact edd.ifa.hawaii.edu)
    probes = {}
    try:
        req = urllib.request.Request("https://data.desi.lbl.gov/public/dr1/vac/dr1/", headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode("utf-8", errors="replace")
            subdirs = sorted(d.rstrip("/") for d in re.findall(r'href="([^"]+/)"', html) if d != "../")
            fp_matches = [d for d in subdirs if any(tok in d.lower() for tok in ("fp", "pv", "peculiar", "tf"))]
            probes["desi_dr1_vac_directory"] = {
                "url": "https://data.desi.lbl.gov/public/dr1/vac/dr1/",
                "http_status": r.status,
                "vac_subdir_count": len(subdirs),
                "vac_subdirs": subdirs,
                "fp_or_pv_vac_present": len(fp_matches) > 0,
                "fp_or_pv_matches": fp_matches,
            }
    except Exception as e:
        probes["desi_dr1_vac_directory"] = {"error": f"{type(e).__name__}: {e}"}

    for pname, purl in (
        ("manticore_local_s3_iap", "https://data-2-osu.iap.fr/manticore-local/R1024/mcmc_0/velocity_fields/N256/field.h5"),
        ("twompp_iap_portal", "https://cosmicflows.iap.fr/download.html"),
    ):
        try:
            req = urllib.request.Request(purl, method="HEAD", headers=UA)
            with urllib.request.urlopen(req, timeout=8) as r:
                probes[pname] = {
                    "url": purl,
                    "reachable": True,
                    "http_status": r.status,
                    "content_length": r.headers.get("Content-Length"),
                }
        except Exception as e:
            probes[pname] = {
                "url": purl,
                "reachable": False,
                "error": f"{type(e).__name__}: {e}",
            }

    probes["edd_hawaii_portal"] = {
        "url": "https://edd.ifa.hawaii.edu/",
        "reachable": None,
        "status": "SKIPPED_CAPTCHA_POLICY",
        "note": "Excluded without network contact because edd.ifa.hawaii.edu serves a human-verification challenge.",
    }
    return {"zenodo_17784593": zenodo_rec, "upstream_route_probes": probes}


def render_markdown(data: dict) -> str:
    rh = data["acquisitions"]["racs_high"]
    viz = data["acquisitions"]["vizier_frame_tables"]
    ip2i = data["acquisitions"]["ip2i_cosmicflows"]
    desi = data["acquisitions"]["desi_fp_and_probes"]
    lines = [
        "# R164 External Public Astronomy Data Acquisition (`/mnt/extdrive/htt_downloads/htt_r164/`)",
        "",
        "All newly downloaded public datasets are stored under `/mnt/extdrive/htt_downloads/htt_r164/` with atomic staging, byte/schema/CRC checks, and append-only SHA-256 receipts in `RECEIPTS.jsonl`.",
        "",
        "## 1. Acquired Public Catalogs & 3D Field Products",
        "",
        "| Lane | Dataset | Source | Rows / Shape | Size (MB) | SHA-256 (prefix) |",
        "|---|---|---|---:|---:|---|",
        f"| `radio` | RACS-high DR1 (`1655.5 MHz`, `>= 15 mJy`) | CASDA TAP `AS110.racs_high_sources_v01` | `{rh['rows']:,}` rows | {rh['bytes']/1e6:.2f} | `{rh['sha256'][:16]}` |",
    ]
    for key, rec in viz.items():
        lines.append(
            f"| `frame` | `{key}` (`{rec['source']}`) | CfA VizieR `asu-tsv` | `{rec['rows']:,}` rows | {rec['bytes']/1e6:.2f} | `{rec['canonical_sorted_rows_sha256'][:16]}` (sorted) |"
        )
    for fname, rec in ip2i.items():
        shape_str = str(rec.get("primary_shape")) if rec.get("format") == "fits" else f"{rec.get('member_count')} ZIP members"
        lines.append(
            f"| `cosmicflows_ip2i` | `{fname}` | IP2I CosmicFlows | `{shape_str}` | {rec['bytes']/1e6:.2f} | `{rec['sha256'][:16]}` |"
        )
    zr = desi["zenodo_17784593"]
    lines.append(
        f"| `desi_fp_dr1` | Zenodo `17784593` (`README.md`) | Zenodo API (`{zr['doi']}`) | `{zr['file_count_in_record']}` file in record | {zr['readme_bytes']/1e6:.4f} | `{zr['readme_sha256'][:16]}` |"
    )

    pr = desi["upstream_route_probes"]
    lines += [
        "",
        "## 2. Live Upstream Route Probes (Non-Acquired / External Blockers)",
        "",
        f"- **DESI DR1 VAC directory (`data.desi.lbl.gov/public/dr1/vac/dr1/`)**: HTTP `{pr['desi_dr1_vac_directory'].get('http_status')}`, "
        f"`{pr['desi_dr1_vac_directory'].get('vac_subdir_count')}` VAC subdirectories listed; object-level FP/PV VAC present: `{pr['desi_dr1_vac_directory'].get('fp_or_pv_vac_present')}`. "
        f"Zenodo `17784593` currently contains only `{zr['file_count_in_record']}` file (`README.md`: `\"{zr['readme_text']}\"`).",
        f"- **Manticore-Local N256 S3 (`data-2-osu.iap.fr`)**: reachable = `{pr['manticore_local_s3_iap'].get('reachable')}` "
        f"(`{pr['manticore_local_s3_iap'].get('error', 'OK')}`).",
        f"- **2M++ IAP portal (`cosmicflows.iap.fr`)**: reachable = `{pr['twompp_iap_portal'].get('reachable')}` "
        f"(`{pr['twompp_iap_portal'].get('error', 'OK')}`).",
        f"- **EDD Hawaii portal (`edd.ifa.hawaii.edu`)**: `{pr['edd_hawaii_portal']['status']}` (excluded without network contact; owner EDD `edd_20261201` tables remain local on `/mnt/extdrive/htt_downloads/htt_r158/cf4_edd/`).",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-json", type=Path, default=R164_DIR / "PUBLIC_DATA_ACQUISITION.json")
    p.add_argument("--out-md", type=Path, default=R164_DIR / "PUBLIC_DATA_ACQUISITION.md")
    args = p.parse_args(argv)

    t0 = time.perf_counter()
    racs_high = acquire_racs_high()
    vizier_tables = acquire_vizier_frame_tables()
    ip2i = acquire_ip2i_cosmicflows()
    desi_probes = acquire_desi_fp_and_route_probes()

    total_bytes = (
        racs_high["bytes"]
        + sum(v["bytes"] for v in vizier_tables.values())
        + sum(v["bytes"] for v in ip2i.values())
        + desi_probes["zenodo_17784593"]["readme_bytes"]
    )
    payload = {
        "schema": "htt.r164.public-data-acquisition/1",
        "generated_utc": now_utc(),
        "download_root": str(DOWNLOAD_ROOT),
        "receipts_jsonl": str(RECEIPTS_PATH),
        "total_acquired_bytes": total_bytes,
        "total_acquired_mb": round(total_bytes / 1e6, 3),
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
        "acquisitions": {
            "racs_high": racs_high,
            "vizier_frame_tables": vizier_tables,
            "ip2i_cosmicflows": ip2i,
            "desi_fp_and_probes": desi_probes,
        },
        "scope": (
            "Public, unauthenticated, non-CAPTCHA astronomy datasets acquired to /mnt/extdrive/htt_downloads/htt_r164/ "
            "with byte/schema/FITS/ZIP verification and SHA-256 receipts."
        ),
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(payload))
    print(f"Wrote {args.out_json} and {args.out_md} ({payload['total_acquired_mb']:.2f} MB verified)")


if __name__ == "__main__":
    main()
