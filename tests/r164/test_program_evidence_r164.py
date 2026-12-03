"""Regression tests for R164 60-node science-graph evidence overlay and claim firewall."""
from __future__ import annotations

import json

from scripts.r164 import program_evidence_r164 as pe

R164_DIR = pe.ROUND
EVIDENCE_JSON = R164_DIR / "PROGRAM_EVIDENCE.json"


def test_r164_program_evidence_matches_immutable_r78_and_r163():
    record = pe.build()
    assert record["schema"] == "htt.r164.program-evidence/1"
    assert record["graph_sha256"] == pe.GRAPH_HASH
    assert record["parent_r163_evidence_sha256"] == pe.PARENT_HASH
    assert record["canonical_state_changes"] == 0
    assert record["canonical_next"] == "SQ-CF4"
    assert record["node_count"] == 60
    assert record["edge_count"] == 129
    assert set(record["inputs"]) == set(pe.APPLICATIONS)
    assert record["nodes_receiving_r164_evidence"] >= 30

    by_id = {n["id"]: n for n in record["nodes"]}
    assert "EXTDRIVE_FULL_INVENTORY.json" in by_id["SQ-CF4"]["r164_evidence"]
    assert "PUBLIC_DATA_ACQUISITION.json" in by_id["SQ-RADIO"]["r164_evidence"]
    assert "RADIO_THREE_BAND_COMPOSITION.json" in by_id["PHY-04"]["r164_evidence"]
    assert "CF4_GP_W1TF_MANTICORE.json" in by_id["PHY-07"]["r164_evidence"]
    assert "CMB_AND_GAIA_EXTDRIVE_CLOSURE.json" in by_id["SQ-CMB-NULL"]["r164_evidence"]
    assert "CMB_AND_GAIA_EXTDRIVE_CLOSURE.json" in by_id["SQ-GAIA"]["r164_evidence"]


def test_r164_program_evidence_on_disk_is_current():
    assert EVIDENCE_JSON.is_file(), f"missing {EVIDENCE_JSON}"
    disk = json.loads(EVIDENCE_JSON.read_bytes())
    assert disk == pe.build()


def test_r164_all_markdown_claim_firewall():
    md_files = sorted(R164_DIR.glob("*.md"))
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
