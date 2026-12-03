"""Tests for R163 takeover reorganization ledger and resource/boundary invariants."""
from __future__ import annotations

import json
from pathlib import Path

from scripts.r163 import reorganize_inventory as ri

LEDGER = (
    Path(__file__).resolve().parents[2]
    / "docs/research_program/observational_publication_20261015"
    / "R163_SOLVERFREE_CONTINUATION_20261203/REORGANIZATION_LEDGER.json"
)


def test_reorganization_ledger_schema_and_buckets():
    assert LEDGER.is_file(), f"Missing {LEDGER}"
    data = json.loads(LEDGER.read_text())
    assert data["schema"] == "htt.r163.reorganization-ledger/1"
    assert data["execution_policy"]["solver_free"] is True
    assert data["execution_policy"]["max_cpu_cores"] == 8
    assert data["science_dag"]["node_count"] == 60
    assert data["science_dag"]["edge_count"] == 129
    assert data["science_dag"]["dag_original_count"] == 42
    assert data["science_dag"]["canonical_state_changes"] == 0
    assert data["science_dag"]["canonical_next"] == "SQ-CF4"
    assert data["pr_backlog"]["total_prs"] == 291
    assert data["pr_backlog"]["counts"]["completed"] == 226

    allowed_buckets = {
        "completed_in_r161_r162",
        "executed_in_r163_solver_free",
        "blocked_unmounted_extdrive_sda2",
        "blocked_external_upstream_release",
        "blocked_native_bass_solver",
    }
    ids = [item["id"] for item in data["items"]]
    assert len(ids) == len(set(ids))
    for item in data["items"]:
        assert item["bucket"] in allowed_buckets
    assert sum(data["bucket_counts"].values()) == len(data["items"])


def test_local_pinned_inputs_match_hashes():
    data = json.loads(LEDGER.read_text())
    local = data["storage_and_inputs"]["local_inputs"]
    for key in (
        "pantheonplus_dat",
        "pantheonplus_cov",
        "cf4pp_corrected_grid",
        "commander_r300_map",
        "planck_common_mask",
        "planck_theory",
        "r155_twist_templates",
        "r155_twist_json",
    ):
        assert local[key]["exists"] is True, f"Missing local input {key}"
        assert local[key]["sha256_match"] is True, f"SHA-256 mismatch on {key}"
