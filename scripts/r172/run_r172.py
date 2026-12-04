"""Orchestrator for R172: runs Steps 1-3 end-to-end and saves all machine-readable JSON outputs."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from scripts.r171.run_joint import serial
from scripts.r172.failure_mechanisms import run_failure_mechanisms
from scripts.r172.frozen_target_transport import run_frozen_target_transport
from scripts.r172.mock_injection_validation import run_mock_injection_validation
from scripts.r172.raw_indicator_audit import OUT, audit_raw_edd_tables, write_baseline_json
from scripts.r172.source_reproducibility import run_source_reproducibility


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Run full R172 source-only audit, transport, and mock validation.")
    p.add_argument("--out-dir", type=Path, default=OUT)
    args = p.parse_args(argv)
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.monotonic()
    baseline = write_baseline_json(out_dir)
    audit, tables, s, feat = audit_raw_edd_tables(out_dir)
    repro = run_source_reproducibility(tables, s, feat, out_dir)
    mechs, runtime = run_failure_mechanisms(tables, s, feat, out_dir)
    trans, d_sn, _ = run_frozen_target_transport(s, feat, repro, runtime)
    mocks = run_mock_injection_validation(s, feat, d_sn, repro, runtime)

    combined = {
        "schema": "htt.r172.transport_and_mocks/1",
        "observation_downloads": 0,
        "parent_commit": baseline["parent_commit"],
        "frozen_target_transport": trans,
        "mock_injection_validation": mocks,
        "total_elapsed_seconds": float(time.monotonic() - t0),
    }
    (out_dir / "R172_TRANSPORT_AND_MOCKS.json").write_text(json.dumps(serial(combined), indent=2, allow_nan=False) + "\n")

    # Compact stdout summary for RUN_LOG.txt
    prim_sr = trans["primary_239rows_196cids_endpoint"]["results"]["survey_radial"]
    prim_fb = trans["primary_239rows_196cids_endpoint"]["results"]["plus_free_bulk"]
    summary = {
        "status": "completed",
        "total_seconds": round(combined["total_seconds"], 2) if "total_seconds" in combined else round(combined["total_elapsed_seconds"], 2),
        "r171_parity_max_err": trans["r171_exact_parity_check"]["max_abs_err"],
        "primary_239_survey_radial_cid5": {
            k: {
                "plugin": round(v["plugin"]["cid5_sum"], 4),
                "RAquad": round(v["plugin"]["RAquadrant_sum"], 4),
                "int_tot": round(v["integrated_total"]["cid5_sum"], 4),
                "int_z0": round(v["integrated_zero_mean_broadening"]["cid5_sum"], 4),
                "int_mean": round(v["integrated_mean_pattern_gain"]["cid5_sum"], 4),
            }
            for k, v in prim_sr.items()
        },
        "primary_239_plus_free_bulk_cid5": {
            k: {
                "plugin": round(v["plugin"]["cid5_sum"], 4),
                "int_tot": round(v["integrated_total"]["cid5_sum"], 4),
                "int_mean": round(v["integrated_mean_pattern_gain"]["cid5_sum"], 4),
            }
            for k, v in prim_fb.items()
        },
    }
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
