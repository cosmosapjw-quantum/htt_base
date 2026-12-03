"""Tests for R163 Stage 4 R54-R94 CF4 reconciliation and manuscript quarantine."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REC_JSON = (
    ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R163_SOLVERFREE_CONTINUATION_20261203/CF4_R54_R94_RECONCILIATION.json"
)


def test_r54_r94_reconciliation_and_quarantine():
    if not REC_JSON.is_file():
        pytest.skip("CF4_R54_R94_RECONCILIATION.json not generated yet")
    data = json.loads(REC_JSON.read_text())
    assert data["schema"] == "htt.r163.cf4-r54-r94-reconciliation/1"
    assert data["r54_to_r94_total_directories"] == 39
    assert sum(data["reconciliation_counts"].values()) == 39
    assert all(d["exists_on_disk"] for d in data["r54_to_r94_directories"])
    assert len(data["canonical_edd_replacements"]) == 8
    by_fid = {r["family_id"]: r for r in data["canonical_edd_replacements"]}
    rep8 = by_fid["CF4-REP-08"]
    assert "-0.84" not in rep8["legacy_vizier_value"]
    assert "-0.84" not in rep8["canonical_edd_value"]
    assert "-0.9105" in rep8["canonical_edd_value"]
    assert "CF4_BULK_HDIPOLE_JOINT.json" in rep8["canonical_source"]
    assert "0.018066" in by_fid["CF4-REP-02"]["canonical_edd_value"]

    ms = data["manuscript_quarantine_audit"]
    assert ms["manuscript_tex_count"] == 13
    assert ms["quarantine_guard_intact_in_main_tex"] is True
    assert ms["zero_unquarantined_vizier_35970_numbers"] is True
    assert ms["unquarantined_vizier_35970_violations"] == []
