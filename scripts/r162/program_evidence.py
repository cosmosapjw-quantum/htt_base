"""Attach this round's results to the original science graph without rewriting it."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[2] / "docs/research_program/observational_publication_20261015"
ROUND = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202"
GRAPH = PROGRAM / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
PREVIOUS = PROGRAM / "R161_FRG_FIELD_INFERENCE_20261202/NODE_OVERLAY.json"
GRAPH_HASH = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
PREVIOUS_HASH = "86774a3c156f49a411acfd0feefcb1b1e32805a4373f9dcc0500f218026d2e76"

# Link only to a physical or statistical quantity actually evaluated for this objective.
APPLICATIONS = {
    "FLUX_IDENTIFICATION.json": ("conditional_moment_support", "PHY-02 PHY-05 SQ-LIE-FLUX SQ-PHOTON-FLUX"),
    "RACS_MID_ACQUISITION.json": ("public_external_source_extract", "V05 SQ-RADIO"),
    "ORDERED_BIANCHI.json": ("conditional_theory", "B01 SQ-OPTICAL PHY-06"),
    "CF4_CELL_BOUNDS.json": ("map_uncertainty_bounds", "H02 H04 SQ-CF4 SQ-CROSS-COV PHY-01 PHY-07"),
    "CF4_CORRELATION_THRESHOLDS.json": ("conditional_cross_covariance", "H02 H04 H05 SQ-CF4 SQ-CROSS-COV"),
    "CLUSTER_VELOCITY.json": ("different_population_posterior", "H02 H04 SQ-CF4"),
    "COMMANDER_DRIFT.json": ("PR3_temperature", "L02 L03 L04 SQ-CMB-NULL"),
    "COMMANDER_PR4_B2.json": ("PR4_polarization", "L02 L03 L04 SQ-CMB-NULL"),
    "TWISTED_COMMANDER.json": ("four_PR3_temperature_likelihood_rows", "B02 B03 B04 B05 SQ-NATIVE"),
    "PANTHEON_FLOW.json": ("magnitude_response", "H03 H04 H05 SQ-FRAME PHY-07"),
    "PINNED_RECEIVERS.json": ("model_receivers", "L01 L03 B02 SQ-PHOTON-FLUX SQ-NATIVE PHY-06"),
    "GAIA_SCAN_MODES.json": ("measured_sky_plus_mock_covariances", "K03 K04 K05 SQ-GAIA SQ-FRAME PHY-04"),
    "EDD_P1_SELECTION.json": ("finite_law_on_EDD_owner", "S02 S03 S04 SQ-P1-ANCHOR SQ-CF4"),
    "RADIO_FLUX_COMPOSITION.json": ("source_selection_response", "V04 V05 SQ-RADIO PHY-03"),
    "PUBLICATION_SYNTHESIS.md": ("manuscript_and_acceptance_review", "S05 S06 L05 L06 H05 H06 V06 B05 K06"),
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    if sha(GRAPH) != GRAPH_HASH or sha(PREVIOUS) != PREVIOUS_HASH:
        raise ValueError("science graph or inherited node register changed")
    graph, previous = (json.loads(p.read_bytes()) for p in (GRAPH, PREVIOUS))
    old = {x["id"]: x for x in previous["nodes"]}
    graph_ids = [row["id"] for row in graph["nodes"]]
    if set(old) != set(graph_ids) or len(old) != 60 or len(graph["edges"]) != 129:
        raise ValueError("authority and overlay disagree")
    inputs = {}
    links = defaultdict(list)
    for filename, (role, targets) in APPLICATIONS.items():
        path = ROUND / filename
        if path.suffix == ".json":
            json.loads(path.read_bytes())
        inputs[filename] = {"sha256": sha(path), "role": role}
        for target in targets.split():
            if target not in old:
                raise ValueError(f"unknown graph ID {target}")
            links[target].append(filename)
    nodes = []
    for row in graph["nodes"]:
        key = row["id"]
        prior = old[key]
        if row["state"] != prior["canonical_state"] or row["acceptance"] != prior["acceptance"]:
            raise ValueError(f"gate mismatch in {key}")
        nodes.append(dict(id=key, paper=row["paper"], state=row["state"],
                          acceptance=row["acceptance"], depends_on=row["depends_on"],
                          disposition_r155=prior["disposition_r155"],
                          prior_r161_diagnostics=prior["r161_diagnostics"], r162_evidence=links[key]))
    return dict(graph_sha256=GRAPH_HASH, parent_overlay_sha256=PREVIOUS_HASH,
                canonical_state_changes=0, canonical_next=graph["next_action_id"],
                count_original=graph["count_original_science"], source_qualifiers=11,
                paper_ids=graph["papers"], research_axes=graph["seven_R67_research_axes"],
                cross_routes=graph["seven_R77_PHY_combinations"], edge_count=len(graph["edges"]),
                node_count=len(nodes), canonical_state_counts=dict(Counter(n["state"] for n in nodes)),
                nodes_receiving_round_evidence=sum(bool(n["r162_evidence"]) for n in nodes),
                inputs=inputs, nodes=nodes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="compare an existing evidence register")
    args = parser.parse_args()
    record = build()
    if args.check is not None:
        if json.loads(args.check.read_bytes()) != record:
            raise SystemExit("evidence register no longer matches inputs")
        print(f"{record['node_count']} nodes, {record['edge_count']} edges, product hashes verified")
    else:
        print(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False))
