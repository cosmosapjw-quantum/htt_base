"""Tests for R164 Stage 1 /mnt/extdrive census and post-remount replay verification."""
from __future__ import annotations

import json

from scripts.r164 import extdrive_census_and_replays as ec

R164_DIR = ec.R164_DIR
INV_JSON = R164_DIR / "EXTDRIVE_FULL_INVENTORY.json"
INV_MD = R164_DIR / "EXTDRIVE_FULL_INVENTORY.md"


def test_compare_numeric_trees_detects_parity_and_structural_mismatches():
    a = {"x": 1.0, "y": [2.0, 3.0 + 1e-12], "s": "ok", "flag": True}
    b = {"x": 1.0, "y": [2.0, 3.0], "s": "ok", "flag": True}
    ok = ec.compare_numeric_trees(a, b)
    assert ok["parity_pass"] is True
    assert ok["n_numeric_fields"] == 3

    bad_num = ec.compare_numeric_trees({"x": 1.0}, {"x": 1.01})
    assert bad_num["parity_pass"] is False
    assert len(bad_num["mismatches"]) == 1

    bad_missing = ec.compare_numeric_trees({"x": 1.0}, {"x": 1.0, "missing_key": 2.0})
    assert bad_missing["parity_pass"] is False
    assert any("missing key" in m for m in bad_missing["mismatches"])

    bad_str = ec.compare_numeric_trees({"x": 1.0, "s": "a"}, {"x": 1.0, "s": "b"})
    assert bad_str["parity_pass"] is False

    bad_type = ec.compare_numeric_trees({"x": 1.0, "v": None}, {"x": 1.0, "v": 2.0})
    assert bad_type["parity_pass"] is False


def test_extdrive_full_inventory_artifact():
    assert INV_JSON.is_file(), f"missing {INV_JSON}"
    data = json.loads(INV_JSON.read_text())
    assert data["schema"] == "htt.r164.extdrive-full-inventory/1"
    assert data["all_replays_passed"] is True
    assert data["extdrive"]["disk_usage"]["free_tb"] > 0.5
    n_pre_pinned = 0
    for key, rec in data["extdrive"]["pinned_datasets"].items():
        assert rec["exists"] is True, f"missing pinned dataset {key}"
        if rec["expected_sha256"] is not None:
            n_pre_pinned += 1
            assert rec["sha256_match"] is True, f"SHA mismatch for {key}"
    assert n_pre_pinned == 5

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
