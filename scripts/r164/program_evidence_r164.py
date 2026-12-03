"""Attach R164 extdrive census, public acquisitions, and multi-probe closure artifacts to the immutable R78 60-node graph."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[2] / "docs/research_program/observational_publication_20261015"
ROUND = PROGRAM / "R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203"
GRAPH = PROGRAM / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
PARENT = PROGRAM / "R163_SOLVERFREE_CONTINUATION_20261203/PROGRAM_EVIDENCE.json"
GRAPH_HASH = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
PARENT_HASH = "12294c4129577f133e2b7be51ae3f46fbf3c96c3b3c053cf1554dc553682d5f8"

# Bind only verified R164 artifacts to the science-graph nodes they directly inform.
APPLICATIONS = {
    "EXTDRIVE_FULL_INVENTORY.json": (
        "extdrive_full_data_census_and_r162_post_remount_replay_verification",
        "SQ-CF4 SQ-GAIA SQ-RADIO SQ-CMB-NULL SQ-P1-ANCHOR SQ-CROSS-COV",
    ),
    "PUBLIC_DATA_ACQUISITION.json": (
        "public_external_astronomy_acquisition_and_upstream_blocker_probes",
        "SQ-CF4 SQ-RADIO SQ-FRAME H05 V04",
    ),
    "RADIO_THREE_BAND_COMPOSITION.json": (
        "three_band_askap_racs_low_mid_high_and_nvss_brightness_composition_ladder",
        "V02 V03 V04 V05 SQ-RADIO PHY-04",
    ),
    "CF4_GP_W1TF_MANTICORE.json": (
        "cf4_grouped_vs_ungrouped_hmc_velocity_error_cubes_w1tf_2mrs_frame_dipole_and_48_cluster_manticore_covariance",
        "S04 S05 H03 H04 H05 K05 K06 SQ-CF4 SQ-FRAME SQ-CROSS-COV PHY-01 PHY-07",
    ),
    "CMB_AND_GAIA_EXTDRIVE_CLOSURE.json": (
        "pr3_commander_300_pair_merge_multirelease_l2_splits_and_gaia_dr3_d10_agn_cross_id_closure",
        "L02 L03 L04 B03 B04 K02 K03 K04 SQ-CMB-NULL SQ-GAIA PHY-03 PHY-05",
    ),
    "README.md": (
        "r164_extdrive_census_acquisition_and_closure_synthesis",
        "S05 S06 L05 L06 H05 H06 V05 V06 B05 K06",
    ),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    if sha(GRAPH) != GRAPH_HASH:
        raise ValueError("immutable R78 science graph hash mismatch")
    if sha(PARENT) != PARENT_HASH:
        raise ValueError("parent R163 PROGRAM_EVIDENCE.json hash mismatch")

    graph = json.loads(GRAPH.read_bytes())
    parent = json.loads(PARENT.read_bytes())
    old = {x["id"]: x for x in parent["nodes"]}
    graph_ids = [row["id"] for row in graph["nodes"]]
    if set(old) != set(graph_ids) or len(old) != 60 or len(graph["edges"]) != 129:
        raise ValueError("authority graph and R163 parent evidence register disagree")

    inputs = {}
    links: dict[str, list[str]] = defaultdict(list)
    for filename, (role, targets) in APPLICATIONS.items():
        path = ROUND / filename
        if not path.is_file():
            raise FileNotFoundError(f"missing R164 artifact: {path}")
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
                "prior_r162_evidence": prior["prior_r162_evidence"],
                "prior_r163_evidence": prior["r163_evidence"],
                "r164_evidence": links[key],
            }
        )

    return {
        "schema": "htt.r164.program-evidence/1",
        "graph_sha256": GRAPH_HASH,
        "parent_r163_evidence_sha256": PARENT_HASH,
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
        "nodes_receiving_r164_evidence": sum(bool(n["r164_evidence"]) for n in nodes),
        "nodes_receiving_r162_to_r164_evidence": sum(
            bool(n["prior_r162_evidence"] or n["prior_r163_evidence"] or n["r164_evidence"]) for n in nodes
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
            raise SystemExit("R164 evidence register no longer matches canonical inputs")
        print(
            f"{record['node_count']} nodes, {record['edge_count']} edges, "
            f"{len(record['inputs'])} R164 product hashes verified "
            f"(nodes with R164 evidence: {record['nodes_receiving_r164_evidence']})"
        )
    elif args.write is not None:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        print(f"wrote {args.write} ({record['nodes_receiving_r164_evidence']} nodes linked)")
    else:
        print(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
