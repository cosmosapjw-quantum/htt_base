"""Attach R163 solver-free deliverables to the immutable R78 60-node science graph."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[2] / "docs/research_program/observational_publication_20261015"
ROUND = PROGRAM / "R163_SOLVERFREE_CONTINUATION_20261203"
GRAPH = PROGRAM / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
PARENT = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202/PROGRAM_EVIDENCE.json"
GRAPH_HASH = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
PARENT_HASH = "690edbb26d3da84e7debcf416868d4821d4c0984f0df86fb8199397be7aaa595"

# Bind only verified R163 solver-free artifacts to the graph nodes they directly inform.
APPLICATIONS = {
    "REORGANIZATION_LEDGER.json": (
        "solver_free_backlog_and_input_census",
        "SQ-CF4 SQ-GAIA SQ-RADIO SQ-NATIVE",
    ),
    "TWISTED_FULL_CAMPAIGN.json": (
        "full_73_commander_and_37_smica_PR3_twisted_likelihood_rows",
        "B02 B03 B04 B05 SQ-NATIVE",
    ),
    "PLANCK_MULTICOMPONENT_CLOSURE.json": (
        "PR3_multicomponent_L2_L6_drift_null_and_pixel_OLS_closure",
        "L02 L03 L04 B03 B04 SQ-CMB-NULL",
    ),
    "PANTHEON_WINDOW_OPTICS.json": (
        "window_integrated_K_L_optics_CID_disjoint_Pantheon_holdouts_and_3D_shell_scale_separation",
        "S03 S05 H03 H04 H05 SQ-P1-ANCHOR SQ-FRAME SQ-OPTICAL PHY-01 PHY-07",
    ),
    "CF4_R54_R94_RECONCILIATION.json": (
        "historical_R54_R94_VizieR_to_EDD_reconciliation_and_manuscript_quarantine",
        "S05 H05 K06 SQ-CF4",
    ),
    "DOSSIER_VIII_X_VERIFICATION.json": (
        "standalone_symbolic_and_numerical_checks_volumes_VIII_IX_X",
        "B01 B02 B04 SQ-OPTICAL SQ-FRAME SQ-PHOTON-FLUX SQ-LIE-FLUX PHY-02 PHY-06",
    ),
    "README.md": (
        "r163_solver_free_synthesis",
        "S05 S06 L05 L06 H05 H06 V06 B05 K06",
    ),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    if sha(GRAPH) != GRAPH_HASH:
        raise ValueError("immutable R78 science graph hash mismatch")
    if sha(PARENT) != PARENT_HASH:
        raise ValueError("parent R162 PROGRAM_EVIDENCE.json hash mismatch")

    graph = json.loads(GRAPH.read_bytes())
    parent = json.loads(PARENT.read_bytes())
    old = {x["id"]: x for x in parent["nodes"]}
    graph_ids = [row["id"] for row in graph["nodes"]]
    if set(old) != set(graph_ids) or len(old) != 60 or len(graph["edges"]) != 129:
        raise ValueError("authority graph and R162 parent evidence register disagree")

    inputs = {}
    links: dict[str, list[str]] = defaultdict(list)
    for filename, (role, targets) in APPLICATIONS.items():
        path = ROUND / filename
        if not path.is_file():
            raise FileNotFoundError(f"missing R163 artifact: {path}")
        if path.suffix == ".json":
            json.loads(path.read_bytes())
        inputs[filename] = {"sha256": sha(path), "bytes": path.stat().st_size, "role": role}
        for target in targets.split():
            if target not in old:
                raise ValueError(f"unknown graph ID {target}")
            links[target].append(filename)

    nodes = []
    for row in graph["nodes"]:
        key = row["id"]
        prior = old[key]
        if row["state"] != prior["state"] or row["acceptance"] != prior["acceptance"]:
            raise ValueError(f"gate mismatch in {key}")
        nodes.append(
            {
                "id": key,
                "paper": row["paper"],
                "state": row["state"],
                "acceptance": row["acceptance"],
                "depends_on": row["depends_on"],
                "disposition_r155": prior["disposition_r155"],
                "prior_r161_diagnostics": prior["prior_r161_diagnostics"],
                "prior_r162_evidence": prior["r162_evidence"],
                "r163_evidence": links[key],
            }
        )

    return {
        "schema": "htt.r163.program-evidence/1",
        "graph_sha256": GRAPH_HASH,
        "parent_r162_evidence_sha256": PARENT_HASH,
        "canonical_state_changes": 0,
        "canonical_next": graph["next_action_id"],
        "count_original": graph["count_original_science"],
        "source_qualifiers": 11,
        "paper_ids": graph["papers"],
        "research_axes": graph["seven_R67_research_axes"],
        "cross_routes": graph["seven_R77_PHY_combinations"],
        "edge_count": len(graph["edges"]),
        "node_count": len(nodes),
        "canonical_state_counts": dict(Counter(n["state"] for n in nodes)),
        "nodes_receiving_r163_evidence": sum(bool(n["r163_evidence"]) for n in nodes),
        "nodes_receiving_r162_or_r163_evidence": sum(
            bool(n["prior_r162_evidence"] or n["r163_evidence"]) for n in nodes
        ),
        "inputs": inputs,
        "nodes": nodes,
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="verify an existing PROGRAM_EVIDENCE.json")
    parser.add_argument("--write", type=Path, help="write PROGRAM_EVIDENCE.json to path")
    args = parser.parse_args(argv)

    record = build()
    if args.check is not None:
        if json.loads(args.check.read_bytes()) != record:
            raise SystemExit("R163 evidence register no longer matches canonical inputs")
        print(
            f"{record['node_count']} nodes, {record['edge_count']} edges, "
            f"{len(record['inputs'])} R163 product hashes verified "
            f"(nodes with R163 evidence: {record['nodes_receiving_r163_evidence']})"
        )
    elif args.write is not None:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        print(f"wrote {args.write} ({record['nodes_receiving_r163_evidence']} nodes linked)")
    else:
        print(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
