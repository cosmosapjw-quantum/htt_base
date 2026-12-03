"""Build the R163 solver-free takeover and backlog reorganization ledger."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R78_DAG = PROGRAM / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
R162_EVIDENCE = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202/PROGRAM_EVIDENCE.json"
PR_BACKLOG = ROOT / "docs/codex_handoff/pr_backlog.yaml"
PR_STATUS = ROOT / "docs/codex_handoff/pr_status.yaml"
DOSSIER_DIR = ROOT / "docs/solver_free_research_20261014/sources/dossier"

LOCAL_PINNED_INPUTS = {
    "pantheonplus_dat": {
        "path": "/home/cosmosapjw/.cache/sqs_ledger/pantheonplus_sh0es.dat",
        "expected_sha256": "1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8",
    },
    "pantheonplus_cov": {
        "path": "/home/cosmosapjw/.cache/sqs_ledger/pantheonplus_sh0es_stat_sys.cov",
        "expected_sha256": "abf806d966485e64afdb359c87bffc0ecc00d05eff0a31ced66f247385df0fdc",
    },
    "cf4pp_corrected_grid": {
        "path": "/home/cosmosapjw/workdir/htt_external_physics_20261015/raw/new_CF4pp_mean_std_grids.npz",
        "expected_sha256": "b2c8c695c522c286d330a81774334829a2f8b92544990c6978cd8b0d4d43bf3f",
    },
    "cf4_128_velocity_fits": {
        "path": "/home/cosmosapjw/workdir/htt_external_physics_20261015/raw/CF4_new_128-z008_velocity.fits",
        "expected_sha256": None,
    },
    "cf4_128_delta_fits": {
        "path": "/home/cosmosapjw/workdir/htt_external_physics_20261015/raw/CF4_new_128-z008_delta.fits",
        "expected_sha256": None,
    },
    "commander_r300_map": {
        "path": "/home/cosmosapjw/htt-r156-run-20261201/data/COM_CMB_IQU-commander_2048_R3.00_full.fits",
        "expected_sha256": "fe0332e61087ab445656ef272b31578ca4b1edcc7c3784a7662577684e2685a4",
    },
    "smica_r300_map": {
        "path": "/home/cosmosapjw/htt-r156-run-20261201/data/COM_CMB_IQU-smica_2048_R3.00_full.fits",
        "expected_sha256": None,
    },
    "planck_common_mask": {
        "path": "/home/cosmosapjw/htt-r156-run-20261201/data/COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits",
        "expected_sha256": "23f49a3479073408b83a7f1bb2cca490d9be7f934b2e0e891524b6a1d06a5fc4",
    },
    "planck_theory": {
        "path": "/home/cosmosapjw/htt-r156-run-20261201/data/theory.txt",
        "expected_sha256": "50eecd4422e22026070bdacf9fa8a7e7ef3badf4fa50fffea040df669715cf51",
    },
    "r155_twist_templates": {
        "path": str(PROGRAM / "R155_CLOUD_CONVERGENT_CLOSURE_20261201/TWIST_TEMPLATES.npz"),
        "expected_sha256": "24a5706cb32ce4b1cdefe56b55f57afd6ab581f1e6dd6d736e1d9e551f154045",
    },
    "r155_twist_json": {
        "path": str(PROGRAM / "R155_CLOUD_CONVERGENT_CLOSURE_20261201/TWIST.json"),
        "expected_sha256": "b8b3a465a5e94d06a6641f80ae82d536dd80db7730e2ca8a1b4c3f5d0858c1a6",
    },
    "pvhub_2mpp_redshift": {
        "path": "/home/cosmosapjw/htt-r156-run-20261201/data/pvhub/2MPP_redshift.npy",
        "expected_sha256": None,
    },
    "pvhub_2mrs_redshift": {
        "path": "/home/cosmosapjw/htt-r156-run-20261201/data/pvhub/2MRS_redshift.npy",
        "expected_sha256": None,
    },
    "nvss_carrier": {
        "path": str(PROGRAM / "R65_DIPOLE_ANOMALY_20261117/RESULTS/PROVIDER_NVSS_CARRIERS.npz"),
        "expected_sha256": None,
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_rev(ref: str) -> str | None:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--verify", ref],
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip() if proc.returncode == 0 else None


def git_branch() -> str:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def pr_backlog_summary() -> dict:
    backlog = yaml.safe_load(PR_BACKLOG.read_text())
    status = yaml.safe_load(PR_STATUS.read_text())
    prs = backlog["prs"]
    completed = set(status.get("completed") or [])
    by_bucket: dict[str, list[str]] = {
        "completed": sorted(completed),
        "background_in_progress": [],
        "pending": [],
        "blocked": [],
        "dormant_external": [],
    }
    for key in ("background_in_progress", "pending", "blocked", "dormant_external"):
        vals = status.get(key) or []
        ids = [v["id"] if isinstance(v, dict) else str(v) for v in vals]
        by_bucket[key] = ids
    return {
        "total_prs": len(prs),
        "counts": {k: len(v) for k, v in by_bucket.items()},
        "completion_pct": round(100.0 * len(completed) / len(prs), 2),
        "non_completed_by_bucket": {
            k: by_bucket[k]
            for k in ("background_in_progress", "pending", "blocked", "dormant_external")
        },
    }


def science_dag_summary() -> dict:
    dag = json.loads(R78_DAG.read_text())
    pe = json.loads(R162_EVIDENCE.read_text())
    return {
        "integrated_dag_sha256": sha256_file(R78_DAG),
        "r162_program_evidence_sha256": sha256_file(R162_EVIDENCE),
        "node_count": pe["node_count"],
        "edge_count": pe["edge_count"],
        "canonical_state_changes": pe["canonical_state_changes"],
        "canonical_next": pe["canonical_next"],
        "canonical_state_counts": pe["canonical_state_counts"],
        "nodes_receiving_r162_evidence": pe["nodes_receiving_round_evidence"],
        "dag_original_count": len(dag.get("original_nodes", pe.get("nodes", []))) if isinstance(dag, dict) else None,
    }


def probe_storage_and_inputs() -> dict:
    extdrive = Path("/mnt/extdrive")
    extdrive_mounted = extdrive.exists() and any(extdrive.iterdir())
    verified_inputs = {}
    for key, spec in LOCAL_PINNED_INPUTS.items():
        p = Path(spec["path"])
        exists = p.is_file()
        entry = {
            "path": spec["path"],
            "exists": exists,
            "bytes": p.stat().st_size if exists else 0,
            "expected_sha256": spec["expected_sha256"],
        }
        if exists:
            digest = sha256_file(p)
            entry["sha256"] = digest
            if spec["expected_sha256"] is not None:
                entry["sha256_match"] = digest == spec["expected_sha256"]
        verified_inputs[key] = entry

    dossier_volumes = {}
    for name in ("volume_VIII.tex", "volume_IX.tex", "volume_IX_R164.tex", "volume_X.tex"):
        p = DOSSIER_DIR / name
        dossier_volumes[name] = {
            "exists": p.is_file(),
            "bytes": p.stat().st_size if p.is_file() else 0,
            "sha256": sha256_file(p) if p.is_file() else None,
        }
    return {
        "extdrive_mountpoint": str(extdrive),
        "extdrive_mounted": extdrive_mounted,
        "extdrive_device_note": "/dev/sda2 (3.6T ntfs SAMSUNG) unmounted after 2026-12-02 reboot; mount requires interactive admin auth",
        "local_inputs": verified_inputs,
        "dossier_volumes_viii_to_x": dossier_volumes,
    }


def build_reconciliation_items() -> list[dict]:
    return [
        {
            "id": "ITEM-01",
            "origin": "R161/R162",
            "topic": "Pantheon+ STAT+SYS shell contrast and released flow-correction profiling",
            "bucket": "completed_in_r161_r162",
            "evidence": "R161_FRG_FIELD_INFERENCE_20261202/PANTHEON.json; R162_FRG_OBSERVABLE_CLOSURE_20261202/PANTHEON_FLOW.json",
            "nodes": ["H04", "H05", "SQ-FRAME", "PHY-07"],
        },
        {
            "id": "ITEM-02",
            "origin": "R161/R162",
            "topic": "CF4++ 21,185-group / 10,191-cell sharp uncertainty envelope and inverse cross-correlation threshold rho=0.161818",
            "bucket": "completed_in_r161_r162",
            "evidence": "R162_FRG_OBSERVABLE_CLOSURE_20261202/CF4_CELL_BOUNDS.json; CF4_CORRELATION_THRESHOLDS.json",
            "nodes": ["SQ-CF4", "H02", "H04", "H05", "PHY-01"],
        },
        {
            "id": "ITEM-03",
            "origin": "R162",
            "topic": "Manticore 14 named clusters 80-realization shared posterior covariance, RACS-mid/low/NVSS composition dipole, Gaia E2 scan modes, EDD 20-variant P1 refits, ordered Bianchi I optics, VI_h flux bounds",
            "bucket": "completed_in_r161_r162",
            "evidence": "R162_FRG_OBSERVABLE_CLOSURE_20261202/PROGRAM_EVIDENCE.json",
            "nodes": ["S03", "H02", "V05", "K03", "K05", "SQ-RADIO", "SQ-GAIA", "SQ-OPTICAL", "PHY-02", "PHY-05", "PHY-06"],
        },
        {
            "id": "ITEM-04",
            "origin": "Claude Code R156 J2 / R162 LOCAL_ANALYSIS #2",
            "topic": "Complete remaining 69 PR3 Commander twisted-background likelihood rows (73/73 total) plus SMICA cross-component verification on pinned R155 TWIST_TEMPLATES.npz",
            "bucket": "executed_in_r163_solver_free",
            "stage": "R163-S2",
            "nodes": ["B03", "B04", "B05"],
        },
        {
            "id": "ITEM-05",
            "origin": "R155 J1/J3 / R162 LOCAL_ANALYSIS",
            "topic": "Multi-component Planck PR3 low-ell closure (Commander, SMICA, conditional NILC/SEVEM L2..L6 drift, null-treatment, and lmax=256 vs 512 kernel check)",
            "bucket": "executed_in_r163_solver_free",
            "stage": "R163-S3",
            "nodes": ["L03", "L04", "B03", "B04", "SQ-CMB-NULL"],
        },
        {
            "id": "ITEM-06",
            "origin": "R162 PUBLICATION_SYNTHESIS S03/H04/H05/PHY-07 & R160 §4 #1",
            "topic": "Window-integrated regular optical kernel K_L(z) across S03 bandwidths, CID-disjoint Pantheon+ STAT+SYS held-out model competition (M0-M4), and 3D CF4++/CF4/pvhub scale-separation cross-check",
            "bucket": "executed_in_r163_solver_free",
            "stage": "R163-S3",
            "nodes": ["S03", "S05", "H04", "H05", "PHY-07"],
        },
        {
            "id": "ITEM-07",
            "origin": "Claude Code R160 §4 #6",
            "topic": "R54-R94 VizieR->EDD impact reconciliation table and active manuscript quarantine verification without mutating archived receipts",
            "bucket": "executed_in_r163_solver_free",
            "stage": "R163-S4",
            "nodes": ["S05", "H05", "SQ-CF4"],
        },
        {
            "id": "ITEM-08",
            "origin": "2026-12-02 Dossier Volumes VIII, IX, X (R162-R164)",
            "topic": "Independent execution, residual verification, and provenance registration of all 16 standalone generalized-harmonic / observer-boost / positive-filter / class-B bandwidth / Bianchi-IX sky-projection checks",
            "bucket": "executed_in_r163_solver_free",
            "stage": "R163-S5",
            "nodes": ["B02", "B04", "SQ-OPTICAL", "SQ-FRAME", "PHY-02", "PHY-06"],
        },
        {
            "id": "ITEM-09",
            "origin": "R157/R158/R160/R162 local raw tables",
            "topic": "Direct replay of /mnt/extdrive-only raw tables (EDD kallcf4/kcf4allgroup/kcf4allvel CSVs, SDSS_MOCK_WINDOWS.npz, RACS-mid CSV, Gaia scan_null banks, PR4 NPIPE analysis dir)",
            "bucket": "blocked_unmounted_extdrive_sda2",
            "remediation": "Mount /dev/sda2 at /mnt/extdrive (interactive root mount) and re-run R158-R162 full workstation verification; do not query CAPTCHA-gated edd.ifa.hawaii.edu.",
            "nodes": ["SQ-CF4", "SQ-GAIA", "SQ-RADIO", "L03"],
        },
        {
            "id": "ITEM-10",
            "origin": "R161 ACQUISITION.json / R162 LOCAL_ANALYSIS #1,#3,#4",
            "topic": "Synchronized CF4++ HMC cell draws, Manticore N256 3D full-field downloads (remote timeout), DESI DR1 object-level FP VAC (not yet in official DR1 VAC index), CF4++ZOA, PR4 common foreground/instrument residual law, and owner human-decision proof nodes (GR-CAS-04/11/18)",
            "bucket": "blocked_external_upstream_release",
            "nodes": ["SQ-CF4", "H02", "H04", "SQ-CMB-NULL", "SQ-RADIO", "SQ-GAIA", "V05", "K03", "K05"],
        },
        {
            "id": "ITEM-11",
            "origin": "Owner R163 directive ('without BASS solver') & pr_backlog dormant_external (28 PRs)",
            "topic": "Live BASS Boltzmann solver execution, new native polarized/high-ell transfer generation, and Bianchi family-identification claims",
            "bucket": "blocked_native_bass_solver",
            "nodes": ["B02", "B04", "SQ-NATIVE", "SQ-PHOTON-FLUX", "SQ-LIE-FLUX"],
        },
    ]


def build_ledger() -> dict:
    items = build_reconciliation_items()
    bucket_counts: dict[str, int] = {}
    for item in items:
        bucket_counts[item["bucket"]] = bucket_counts.get(item["bucket"], 0) + 1
    return {
        "schema": "htt.r163.reorganization-ledger/1",
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "execution_policy": {
            "solver_free": True,
            "max_cpu_cores": 8,
            "affinity_enforcement": "taskset -c 0-7",
            "existing_checkout": str(ROOT),
            "edd_web_prohibited": "edd.ifa.hawaii.edu carries a human-verification challenge and must never be queried",
        },
        "git_lineage": {
            "active_branch": git_branch(),
            "head_at_ledger_generation": git_rev("HEAD"),
            "origin_main": git_rev("origin/main"),
            "claude_code_r160_tip": "e7bf71200d0250f2607e3473c10016853089b024",
            "r161_c8_remote_tip": git_rev("origin/research/r155-cloud-convergent-closure-20261201"),
            "r162_base_tip": "3b7f8fb81097f606374739dc143d96b811158f9e",
        },
        "pr_backlog": pr_backlog_summary(),
        "science_dag": science_dag_summary(),
        "storage_and_inputs": probe_storage_and_inputs(),
        "bucket_counts": bucket_counts,
        "items": items,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=PROGRAM / "R163_SOLVERFREE_CONTINUATION_20261203/REORGANIZATION_LEDGER.json",
    )
    args = parser.parse_args(argv)
    ledger = build_ledger()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(ledger, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    print(f"Wrote {args.output} ({len(ledger['items'])} items, buckets={ledger['bucket_counts']})")


if __name__ == "__main__":
    main()
