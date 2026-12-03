"""Tests for R164 Stage 1 /mnt/extdrive census and post-remount replay verification."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.r164 import extdrive_census_and_replays as ec

R164_DIR = ec.R164_DIR
INV_JSON = R164_DIR / "EXTDRIVE_FULL_INVENTORY.json"
INV_MD = R164_DIR / "EXTDRIVE_FULL_INVENTORY.md"


def test_compare_numeric_trees_detects_parity_and_mismatch():
    a = {"x": 1.0, "y": [2.0, 3.0 + 1e-12], "s": "ok"}
    b = {"x": 1.0, "y": [2.0, 3.0], "s": "ok"}
    ok = ec.compare_numeric_trees(a, b)
    assert ok["parity_pass"] is True
    assert ok["n_numeric_fields"] == 3

    bad = ec.compare_numeric_trees({"x": 1.0}, {"x": 1.01})
    assert bad["parity_pass"] is False
    assert len(bad["mismatches"]) == 1


def test_extdrive_full_inventory_artifact():
    if not INV_JSON.is_file():
        pytest.skip("EXTDRIVE_FULL_INVENTORY.json not generated yet")
    data = json.loads(INV_JSON.read_text())
    assert data["schema"] == "htt.r164.extdrive-full-inventory/1"
    assert data["all_replays_passed"] is True
    assert data["extdrive"]["disk_usage"]["free_tb"] > 0.5
    for key, rec in data["extdrive"]["pinned_datasets"].items():
        assert rec["exists"] is True, f"missing pinned dataset {key}"
        if rec["expected_sha256"] is not None:
            assert rec["sha256_match"] is True, f"SHA mismatch for {key}"

    sa = data["extdrive"]["structured_archives"]
    assert sa["commander_r105_pairs"]["cmb_fits_count"] == 300
    assert sa["commander_r105_pairs"]["noise_fits_count"] == 300
    assert sa["commander_r105_pairs"]["all_600_exact_603987840_bytes"] is True
    assert sa["commander_r108_splits"]["fits_count"] == 32
    assert sa["manticore_posterior_h5"]["n_associations"] == 1210
    assert sa["manticore_posterior_h5"]["n_complete_80_draws"] == 48

    for name, r in data["post_remount_replays"].items():
        assert r["parity_pass"] is True, f"replay {name} failed parity"
    assert INV_MD.read_text() == ec.render_markdown(data)
