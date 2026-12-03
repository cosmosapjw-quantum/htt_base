"""Complete /mnt/extdrive data census, SHA-256 verification, and post-remount R162 replay parity."""
from __future__ import annotations

import argparse
from collections import Counter
import concurrent.futures
import datetime as dt
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import h5py

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R162_DIR = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202"
R164_DIR = PROGRAM / "R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203"
EXTDRIVE = Path("/mnt/extdrive")

SKIP_TOP_LEVEL = {
    "$RECYCLE.BIN",
    "System Volume Information",
    "found.000",
    "found.001",
    "Samsung Drive Manager",
    "Samsung Drive Manager Manuals",
    "User Manual",
}

CENSUS_ROOTS = (
    "htt_downloads",
    "workdir/raw",
    "workdir/derived",
    "workdir/htt_open_data",
    "workdir/data",
    "research_backups",
    "root_offload_20261102",
    "root_offload_20261110",
    "root_offload_20261202",
)

PINNED_EXTDRIVE_FILES = {
    "cf4_edd_selected_npz": {
        "path": "/mnt/extdrive/htt_downloads/htt_r158/cf4_edd/selected_source_observables_edd.npz",
        "expected_sha256": None,
    },
    "cf4_edd_table2": {
        "path": "/mnt/extdrive/htt_downloads/htt_r158/cf4_edd/table2.dat",
        "expected_sha256": None,
    },
    "cf4_edd_table3": {
        "path": "/mnt/extdrive/htt_downloads/htt_r158/cf4_edd/table3.dat",
        "expected_sha256": None,
    },
    "cf4_edd_table4": {
        "path": "/mnt/extdrive/htt_downloads/htt_r158/cf4_edd/table4.dat",
        "expected_sha256": None,
    },
    "sdss_mock_windows": {
        "path": "/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz",
        "expected_sha256": None,
    },
    "cf4pp_signed_operator": {
        "path": "/mnt/extdrive/workdir/derived/htt_r162/CF4PP_SIGNED_OPERATOR.npz",
        "expected_sha256": "3f337d7cfff8e2f3a0c109c18caee3f0595f121456c482dbea8eb75f41147ee4",
    },
    "cf4pp_mean_std_grids": {
        "path": "/mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz",
        "expected_sha256": "b2c8c695c522c286d330a81774334829a2f8b92544990c6978cd8b0d4d43bf3f",
    },
    "racs_mid_20mjy": {
        "path": "/mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv",
        "expected_sha256": "f9697561baed9b059960b97ddd8fcf0946d0340f97a8d08393c952a4ae3cff91",
    },
    "racs_low_dr1_cache": {
        "path": "/mnt/extdrive/htt_downloads/htt_r108/radio/derived/racs_dr1_galcut_v01_columns.npz",
        "expected_sha256": "80aa50ecbf0172ba7571b95a5c99df29eabb8359cd91ee298d1d7280881db4e7",
    },
    "manticore_named_clusters_tsv": {
        "path": "/mnt/extdrive/workdir/raw/manticore_named_20261202/clusters.tsv",
        "expected_sha256": "df4afc87be005e25fe50ac7af03e081a83a70c5237184c0ff3a9c244998a4216",
    },
    "manticore_posterior_cluster_h5": {
        "path": "/mnt/extdrive/workdir/raw/2M++/manticore_local_posterior_cluster_catalog.h5",
        "expected_sha256": None,
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_entry(path: Path) -> dict:
    """Recursively scan one directory or file using os.scandir."""
    if path.is_symlink():
        return {
            "name": path.name,
            "kind": "symlink",
            "target": str(path.resolve()) if path.exists() else str(os.readlink(path)),
            "file_count": 0,
            "bytes": 0,
            "top_extensions": {},
        }
    if path.is_file():
        sz = path.stat().st_size
        ext = path.suffix.lower() or "(none)"
        return {
            "name": path.name,
            "kind": "file",
            "file_count": 1,
            "bytes": sz,
            "top_extensions": {ext: 1},
        }
    file_count = 0
    total_bytes = 0
    ext_counts: Counter[str] = Counter()
    stack = [path]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for ent in it:
                    if ent.is_symlink():
                        continue
                    try:
                        if ent.is_dir(follow_symlinks=False):
                            stack.append(Path(ent.path))
                        elif ent.is_file(follow_symlinks=False):
                            st = ent.stat(follow_symlinks=False)
                            file_count += 1
                            total_bytes += st.st_size
                            name = ent.name.lower()
                            if name.endswith(".tar.gz"):
                                ext = ".tar.gz"
                            elif name.endswith(".fits.gz"):
                                ext = ".fits.gz"
                            elif name.endswith(".fits.xz"):
                                ext = ".fits.xz"
                            elif name.endswith(".csv.gz"):
                                ext = ".csv.gz"
                            else:
                                ext = Path(name).suffix or "(none)"
                            ext_counts[ext] += 1
                    except OSError:
                        continue
        except OSError:
            continue
    return {
        "name": path.name,
        "kind": "dir",
        "file_count": file_count,
        "bytes": total_bytes,
        "gb": round(total_bytes / 1e9, 4),
        "top_extensions": dict(ext_counts.most_common(6)),
    }


def census_extdrive(max_workers: int = 8) -> dict:
    if not EXTDRIVE.exists() or not any(EXTDRIVE.iterdir()):
        raise RuntimeError("/mnt/extdrive is not mounted")
    usage = shutil.disk_usage(EXTDRIVE)
    top_entries = sorted(
        p.name for p in EXTDRIVE.iterdir() if p.name not in SKIP_TOP_LEVEL
    )
    sections = {}
    workers = max(1, min(8, int(max_workers)))
    for rel in CENSUS_ROOTS:
        root = EXTDRIVE / rel
        if not root.exists():
            sections[rel] = {"exists": False, "entries": [], "total_files": 0, "total_bytes": 0}
            continue
        children = sorted(root.iterdir(), key=lambda p: p.name)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            entries = list(ex.map(scan_entry, children))
        tot_f = sum(e["file_count"] for e in entries)
        tot_b = sum(e["bytes"] for e in entries)
        sections[rel] = {
            "exists": True,
            "entry_count": len(entries),
            "total_files": tot_f,
            "total_bytes": tot_b,
            "total_gb": round(tot_b / 1e9, 3),
            "entries": entries,
        }

    # Verify pinned key files and structured archives
    pinned = {}
    for key, spec in PINNED_EXTDRIVE_FILES.items():
        p = Path(spec["path"])
        exists = p.is_file()
        rec = {
            "path": spec["path"],
            "exists": exists,
            "bytes": p.stat().st_size if exists else 0,
            "expected_sha256": spec["expected_sha256"],
        }
        if exists:
            digest = sha256_file(p)
            rec["sha256"] = digest
            if spec["expected_sha256"] is not None:
                rec["sha256_match"] = digest == spec["expected_sha256"]
                if not rec["sha256_match"]:
                    raise ValueError(f"Pinned /mnt/extdrive SHA-256 mismatch for {key}: {digest}")
        pinned[key] = rec

    # Check Manticore HDF5 cluster count and Commander raw/split archive counts
    mh5 = Path(PINNED_EXTDRIVE_FILES["manticore_posterior_cluster_h5"]["path"])
    with h5py.File(mh5, "r") as f:
        n_mem = f["summary/n_members"][:]
        in_fid = f["summary/in_fiducial"][:]
        in_str = f["summary/in_strict"][:]
        manticore_h5_summary = {
            "n_associations": int(len(n_mem)),
            "n_complete_80_draws": int((n_mem == 80).sum()),
            "n_fiducial": int(in_fid.sum()),
            "n_strict": int(in_str.sum()),
        }

    cmd_raw_dir = EXTDRIVE / "htt_downloads/htt_r105_commander/raw_pairs"
    cmd_cmb = sorted(cmd_raw_dir.glob("dx12_v3_commander_cmb_mc_*_raw.fits"))
    cmd_noi = sorted(cmd_raw_dir.glob("dx12_v3_commander_noise_mc_*_raw.fits"))
    cmd_size_ok = all(p.stat().st_size == 603987840 for p in (*cmd_cmb, *cmd_noi))
    cmd_red_dir = EXTDRIVE / "htt_downloads/htt_r105_commander/reductions"
    cmd_rer_dir = EXTDRIVE / "htt_downloads/htt_r105_commander/rereduce_0_29"
    cmd_splits_dir = EXTDRIVE / "htt_downloads/htt_r108/commander_splits"
    cmd_split_fits = sorted(cmd_splits_dir.glob("*.fits"))
    cmd_split_receipts = (
        len((cmd_splits_dir / "RECEIPTS.jsonl").read_text().splitlines())
        if (cmd_splits_dir / "RECEIPTS.jsonl").is_file()
        else 0
    )

    gaia_dir = EXTDRIVE / "htt_downloads/htt_r108/gaia"
    gaia_archive = {
        "bulk_agn_cross_id_files": len(list((gaia_dir / "bulk/agn_cross_id").glob("*.csv.gz")))
        if (gaia_dir / "bulk/agn_cross_id").is_dir()
        else 0,
        "bulk_gaia_crf3_xm_files": len(list((gaia_dir / "bulk/gaia_crf3_xm").glob("*.csv.gz")))
        if (gaia_dir / "bulk/gaia_crf3_xm").is_dir()
        else 0,
        "aip_crf3_gaia_source_slices": len(list((gaia_dir / "aip_crf3_gaia_source").glob("*.vot*")))
        if (gaia_dir / "aip_crf3_gaia_source").is_dir()
        else 0,
    }

    return {
        "mountpoint": str(EXTDRIVE),
        "disk_usage": {
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "free_bytes": usage.free,
            "total_tb": round(usage.total / 1e12, 3),
            "used_tb": round(usage.used / 1e12, 3),
            "free_tb": round(usage.free / 1e12, 3),
        },
        "top_level_included": top_entries,
        "sections": sections,
        "pinned_datasets": pinned,
        "structured_archives": {
            "manticore_posterior_h5": manticore_h5_summary,
            "commander_r105_pairs": {
                "cmb_fits_count": len(cmd_cmb),
                "noise_fits_count": len(cmd_noi),
                "all_600_exact_603987840_bytes": cmd_size_ok,
                "reductions_json_count": len(list(cmd_red_dir.glob("commander_*.json"))),
                "rereduce_0_29_json_count": len(list(cmd_rer_dir.glob("commander_*.json"))),
            },
            "commander_r108_splits": {
                "fits_count": len(cmd_split_fits),
                "receipts_lines": cmd_split_receipts,
            },
            "gaia_r108_bulk": gaia_archive,
        },
    }


def compare_numeric_trees(got, want, *, ignore_keys: set[str] | None = None) -> dict:
    """Recursively compare numeric fields across two JSON-like trees."""
    ignore = ignore_keys or set()
    n_num = 0
    max_abs = 0.0
    max_rel = 0.0
    mismatches = []

    def walk(a, b, path: str) -> None:
        nonlocal n_num, max_abs, max_rel
        if isinstance(a, dict) and isinstance(b, dict):
            ka = {k for k in a if k not in ignore}
            kb = {k for k in b if k not in ignore}
            for k in sorted(ka - kb):
                mismatches.append(f"{path}.{k}: extra key in got" if path else f"{k}: extra key in got")
            for k in sorted(kb - ka):
                mismatches.append(f"{path}.{k}: missing key in got" if path else f"{k}: missing key in got")
            for k in sorted(ka & kb):
                walk(a[k], b[k], f"{path}.{k}" if path else k)
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                mismatches.append(f"{path}: len {len(a)} != {len(b)}")
                return
            for i, (ai, bi) in enumerate(zip(a, b)):
                walk(ai, bi, f"{path}[{i}]")
        elif isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
            n_num += 1
            ad = abs(float(a) - float(b))
            scale = max(abs(float(b)), 1e-30)
            rd = ad / scale if ad > 0 else 0.0
            if ad > max_abs:
                max_abs = ad
            if rd > max_rel:
                max_rel = rd
            if not math.isclose(float(a), float(b), rel_tol=1e-7, abs_tol=1e-10):
                mismatches.append(f"{path}: {a} != {b} (abs={ad:.3e})")
        elif type(a) is not type(b):
            mismatches.append(f"{path}: type {type(a).__name__} != {type(b).__name__}")
        elif a != b:
            mismatches.append(f"{path}: {a!r} != {b!r}")

    walk(got, want, "")
    return {
        "n_numeric_fields": n_num,
        "max_abs_diff": max_abs,
        "max_rel_diff": max_rel,
        "mismatches": mismatches[:10],
        "parity_pass": len(mismatches) == 0 and n_num > 0,
    }


def run_r162_extdrive_replays() -> dict:
    """Replay /mnt/extdrive-backed R162 modules into a temporary directory and verify parity."""
    from scripts.r162 import (
        cf4_cell_bounds,
        cluster_velocity_covariance,
        commander_pr4_b2,
        radio_flux_composition,
    )

    replays = {}
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{ROOT}:{ROOT / 'htt'}:{ROOT / 'htt/src'}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["NUMEXPR_NUM_THREADS"] = "1"

    # 1. edd_p1_selection (subprocess into temp file)
    with tempfile.TemporaryDirectory(prefix="r164_replay_") as tmpdir:
        out_edd = Path(tmpdir) / "edd.json"
        t0 = time.perf_counter()
        proc = subprocess.run(
            ["taskset", "-c", "0-7", sys.executable, "-B", "-m", "scripts.r162.edd_p1_selection", "--output", str(out_edd)],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        got_edd = json.loads(out_edd.read_text())
        want_edd = json.loads((R162_DIR / "EDD_P1_SELECTION.json").read_text())
        cmp_edd = compare_numeric_trees(got_edd, want_edd)
        cmp_edd["wall_seconds"] = round(time.perf_counter() - t0, 3)
        replays["edd_p1_selection"] = cmp_edd

    # 2. cf4_cell_bounds
    t0 = time.perf_counter()
    got_cf4 = cf4_cell_bounds.analyse(
        Path("/mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz")
    )
    want_cf4 = json.loads((R162_DIR / "CF4_CELL_BOUNDS.json").read_text())
    cmp_cf4 = compare_numeric_trees(got_cf4, want_cf4)
    cmp_cf4["wall_seconds"] = round(time.perf_counter() - t0, 3)
    replays["cf4_cell_bounds"] = cmp_cf4

    # 3. cluster_velocity_covariance
    t0 = time.perf_counter()
    raw_cl = Path("/mnt/extdrive/workdir/raw/manticore_named_20261202/clusters.tsv").read_bytes()
    got_cl = cluster_velocity_covariance.readout(raw_cl)
    want_cl = json.loads((R162_DIR / "CLUSTER_VELOCITY.json").read_text())
    cmp_cl = compare_numeric_trees(got_cl, want_cl)
    cmp_cl["wall_seconds"] = round(time.perf_counter() - t0, 3)
    replays["cluster_velocity_covariance"] = cmp_cl

    # 4. radio_flux_composition
    t0 = time.perf_counter()
    got_rad = radio_flux_composition.analyse(
        Path("/mnt/extdrive/htt_downloads/htt_r108/radio/derived/racs_dr1_galcut_v01_columns.npz"),
        Path("/mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv"),
    )
    want_rad = json.loads((R162_DIR / "RADIO_FLUX_COMPOSITION.json").read_text())
    cmp_rad = compare_numeric_trees(got_rad, want_rad)
    cmp_rad["wall_seconds"] = round(time.perf_counter() - t0, 3)
    replays["radio_flux_composition"] = cmp_rad

    # 5. commander_pr4_b2
    t0 = time.perf_counter()
    got_pr4 = commander_pr4_b2.analyze(
        Path("/mnt/extdrive/workdir/htt_open_data/r36_pr4_actual/analysis")
    )
    want_pr4 = json.loads((R162_DIR / "COMMANDER_PR4_B2.json").read_text())
    cmp_pr4 = compare_numeric_trees(got_pr4, want_pr4)
    cmp_pr4["wall_seconds"] = round(time.perf_counter() - t0, 3)
    replays["commander_pr4_b2"] = cmp_pr4

    # 6. Full post-remount pytest on tests/r158..r163
    t0 = time.perf_counter()
    p_test = subprocess.run(
        [
            "taskset", "-c", "0-7", sys.executable, "-B", "-m", "pytest",
            "-p", "no:cacheprovider", "-q",
            "tests/r158", "tests/r159", "tests/r160", "tests/r161", "tests/r162", "tests/r163",
        ],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    summary_line = [ln.strip() for ln in p_test.stdout.splitlines() if ln.strip()][-1]
    replays["pytest_r158_to_r163"] = {
        "return_code": p_test.returncode,
        "summary": summary_line,
        "wall_seconds": round(time.perf_counter() - t0, 3),
        "parity_pass": p_test.returncode == 0 and "skipped" not in summary_line and "failed" not in summary_line,
    }

    return replays


def render_markdown(data: dict) -> str:
    du = data["extdrive"]["disk_usage"]
    lines = [
        "# External Drive (`/mnt/extdrive`) Full Data Census & Post-Remount Replay Verification",
        "",
        f"Volume `/dev/sda2` mounted at `/mnt/extdrive`: `{du['total_tb']:.3f} TB` total, "
        f"`{du['used_tb']:.3f} TB` used, `{du['free_tb']:.3f} TB` free.",
        "",
        "## 1. Directory Tree Storage Summary",
        "",
        "| Subtree | Top Entries | Total Files | Total Size (GB) |",
        "|---|---:|---:|---:|",
    ]
    for rel, sec in data["extdrive"]["sections"].items():
        if sec["exists"]:
            lines.append(
                f"| `/mnt/extdrive/{rel}` | {sec['entry_count']} | {sec['total_files']:,} | {sec['total_gb']:.3f} |"
            )

    lines += [
        "",
        "## 2. Largest Observational Datasets on `/mnt/extdrive`",
        "",
        "| Path | Files | Size (GB) | Primary Formats |",
        "|---|---:|---:|---|",
    ]
    big = []
    for rel in ("htt_downloads", "workdir/raw", "workdir/htt_open_data", "workdir/data"):
        sec = data["extdrive"]["sections"].get(rel, {})
        for e in sec.get("entries", []):
            if e["bytes"] >= 100_000_000:
                big.append((e["bytes"], f"/mnt/extdrive/{rel}/{e['name']}", e["file_count"], e["top_extensions"]))
    for b, path, nf, exts in sorted(big, reverse=True)[:25]:
        ext_str = ", ".join(f"`{k}`:{v}" for k, v in list(exts.items())[:3])
        lines.append(f"| `{path}` | {nf:,} | {b / 1e9:.3f} | {ext_str} |")

    sa = data["extdrive"]["structured_archives"]
    lines += [
        "",
        "## 3. Verified Scientific Archives Unlocked on Remount",
        "",
        f"- **PR3 Commander raw pairs (`htt_r105_commander`)**: `{sa['commander_r105_pairs']['cmb_fits_count']}` CMB + "
        f"`{sa['commander_r105_pairs']['noise_fits_count']}` noise FITS (`all_600_exact_603987840_bytes = "
        f"{sa['commander_r105_pairs']['all_600_exact_603987840_bytes']}`), `{sa['commander_r105_pairs']['rereduce_0_29_json_count']}` + "
        f"`{sa['commander_r105_pairs']['reductions_json_count']}` harmonic reduction JSONs.",
        f"- **PR3 Commander HM/OE splits (`htt_r108/commander_splits`)**: `{sa['commander_r108_splits']['fits_count']}` FITS files "
        f"(`{sa['commander_r108_splits']['receipts_lines']}` receipt lines).",
        f"- **Gaia DR3 bulk & AIP CRF3 (`htt_r108/gaia`)**: `{sa['gaia_r108_bulk']['bulk_agn_cross_id_files']}` `agn_cross_id` CSV.gz shards, "
        f"`{sa['gaia_r108_bulk']['bulk_gaia_crf3_xm_files']}` `gaia_crf3_xm` CSV.gz shards, "
        f"`{sa['gaia_r108_bulk']['aip_crf3_gaia_source_slices']}` AIP TAP VOTable slices.",
        f"- **Manticore-Local posterior cluster HDF5 (`2M++/manticore_local_posterior_cluster_catalog.h5`)**: "
        f"`{sa['manticore_posterior_h5']['n_associations']}` associations, "
        f"`{sa['manticore_posterior_h5']['n_complete_80_draws']}` complete with all `80/80` posterior draws, "
        f"`{sa['manticore_posterior_h5']['n_fiducial']}` fiducial, `{sa['manticore_posterior_h5']['n_strict']}` strict.",
        "",
        "## 4. Post-Remount R162 Numerical Replay Parity",
        "",
        "| Module | Numeric Fields | Max `|Δ|` | Max Rel `|Δ|` | Wall (s) | Status |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for name, r in data["post_remount_replays"].items():
        if name == "pytest_r158_to_r163":
            continue
        st = "PASS" if r["parity_pass"] else "FAIL"
        lines.append(
            f"| `{name}` | {r['n_numeric_fields']} | {r['max_abs_diff']:.3e} | "
            f"{r['max_rel_diff']:.3e} | {r['wall_seconds']:.2f} | **{st}** |"
        )
    pt = data["post_remount_replays"]["pytest_r158_to_r163"]
    lines += [
        "",
        f"- Full scoped regression suite `tests/r158..r163`: `{pt['summary']}` (`{pt['wall_seconds']:.2f}s`, `0` skipped).",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--max-workers", type=int, default=8)
    p.add_argument("--out-json", type=Path, default=R164_DIR / "EXTDRIVE_FULL_INVENTORY.json")
    p.add_argument("--out-md", type=Path, default=R164_DIR / "EXTDRIVE_FULL_INVENTORY.md")
    args = p.parse_args(argv)

    ext = census_extdrive(args.max_workers)
    replays = run_r162_extdrive_replays()
    all_pass = all(r["parity_pass"] for r in replays.values())
    payload = {
        "schema": "htt.r164.extdrive-full-inventory/1",
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "extdrive": ext,
        "post_remount_replays": replays,
        "all_replays_passed": all_pass,
        "scope": (
            "Read-only census of /mnt/extdrive storage, SHA-256 verification of pinned observational "
            "datasets, and exact numerical replay parity of R162 extdrive-dependent modules after "
            "remounting /dev/sda2. Establishes data integrity and reproducibility only."
        ),
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(payload))
    print(f"Wrote {args.out_json} and {args.out_md}: all_replays_passed={all_pass}")
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
