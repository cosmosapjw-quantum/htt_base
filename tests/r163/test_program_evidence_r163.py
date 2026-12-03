"""Regression tests for R163 60-node science-graph evidence overlay."""
from __future__ import annotations

import json
from pathlib import Path

from scripts.r163 import program_evidence_r163 as pe

R163_DIR = pe.ROUND
EVIDENCE_JSON = R163_DIR / "PROGRAM_EVIDENCE.json"


def test_r163_program_evidence_matches_immutable_r78_and_r162():
    record = pe.build()
    assert record["schema"] == "htt.r163.program-evidence/1"
    assert record["graph_sha256"] == pe.GRAPH_HASH
    assert record["parent_r162_evidence_sha256"] == pe.PARENT_HASH
    assert record["canonical_state_changes"] == 0
    assert record["canonical_next"] == "SQ-CF4"
    assert record["node_count"] == 60
    assert record["edge_count"] == 129
    assert set(record["inputs"]) == set(pe.APPLICATIONS)
    assert record["nodes_receiving_r163_evidence"] >= 20

    by_id = {n["id"]: n for n in record["nodes"]}
    assert "TWISTED_FULL_CAMPAIGN.json" in by_id["B04"]["r163_evidence"]
    assert "PLANCK_MULTICOMPONENT_CLOSURE.json" in by_id["SQ-CMB-NULL"]["r163_evidence"]
    assert "PANTHEON_WINDOW_OPTICS.json" in by_id["S03"]["r163_evidence"]
    assert "PANTHEON_WINDOW_OPTICS.json" in by_id["PHY-07"]["r163_evidence"]
    assert "CF4_R54_R94_RECONCILIATION.json" in by_id["SQ-CF4"]["r163_evidence"]
    assert "DOSSIER_VIII_X_VERIFICATION.json" in by_id["PHY-06"]["r163_evidence"]


def test_r163_program_evidence_on_disk_is_current():
    assert EVIDENCE_JSON.is_file(), f"missing {EVIDENCE_JSON}"
    disk = json.loads(EVIDENCE_JSON.read_bytes())
    assert disk == pe.build()


def test_r163_all_markdown_claim_firewall():
    md_files = sorted(R163_DIR.glob("*.md"))
    assert len(md_files) >= 7
    banned = (
        "Bianchi geometry detected",
        "Bianchi family identified",
        "model-independent truth certificate",
        "MIO posterior",
        "TSC full solver",
        "Teff full polarisation closure",
        "external transfer validated as native",
    )
    for md_path in md_files:
        lower = md_path.read_text(encoding="utf-8").lower()
        for phrase in banned:
            assert phrase.lower() not in lower, f"banned claim phrase {phrase!r} found in {md_path.name}"
