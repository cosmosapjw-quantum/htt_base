"""Join empirical diagnostics to the immutable 60-node graph and R155 disposition register."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

PROGRAM = Path("docs/research_program/observational_publication_20261015")
R78 = "R78_UNIFIED_SCIENCE_DAG_20261119"
R155 = "R155_CLOUD_CONVERGENT_CLOSURE_20261201"
R156 = "R156_LOCAL_R155_EXECUTION_20261201"
R160 = "R160_AUDIT_REVIEW_20261201"
CANON = {
    R78 + "/INTEGRATED_DAG.json": "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11",
    R155 + "/NODE_CLOSURE.json": "cd14979937e82f6379af2ff823f9653aea9ecf15c6606b180052e416dacb5480",
    R160 + "/VERIFY.json": "cbebcd5b085ff44f74f0358e951e2cf5f98694c08935791104677243e18a768b",
}
# These reruns update the evidence and successor task. Canonical states are read from R78.
RECEIPTS = [
    ("S02 S03 S04 SQ-P1-ANCHOR", R156 + "/J4/P1_VARIANTS_PROVISIONAL.json",
     "Condition the P1 regular-mode bound on its Bianchi class and the original draw selection. Compare the optical bound against a newly source-matched EDD apparent STF before transporting it across catalogues."),
    ("L03 SQ-CMB-NULL", R156 + "/J3/NULL_TREATMENT_COMMANDER_L2.json",
     "Keep separate the temperature simulation bank, the foreground-residual uncertainty and the quadrupole polarization null."),
    ("L04 L05", R156 + "/J1/TENSOR_COMPARE_SMICA_PROVISIONAL.json",
     "Interpret component-map sensitivity under the release-matched null and residual assumptions."),
    ("B02 SQ-NATIVE", R156 + "/J8/BASS_AUDIT_LOCAL.json",
     "Local native-solver audit exists. Qualify only the covered mode and multipole ranges; test independent decaying/vortical response where required."),
    ("B03 B04 B05", R156 + "/J2/PARTIAL_VALUES.json",
     "Review partial twisted-map runs by configuration; finish missing grid points and foreground sensitivity before interpreting family preference."),
    ("SQ-OPTICAL", R156 + "/J8/OPTICAL_CODE_CHECK.json",
     "The local regular-history code check is available. Broader histories require their own optical transfer."),
    ("H02 H03 H04 H05 SQ-CF4 PHY-01 PHY-07", R160 + "/VERIFY.json",
     "Use the EDD selection, sample-matched CORAS covariance and explicit field space. Analyse calibration/selection, depth and field-error alternatives on the same group IDs."),
    ("SQ-CF4 H02 H04 H05", R160 + "/PANTHEON_OVERLAP.json",
     "Partition common objects and distance indicators before claiming an independent validation."),
    ("V05 SQ-RADIO PHY-03", R156 + "/J6/RACS_DIPOLE.json",
     "Quantify clustering and flux-threshold response under the actual radio mask and shared-source selection."),
    ("SQ-FRAME", R156 + "/J6/FRAME_REGISTRY.json",
     "Propagate the relevant frame/observer transformation through each selected-sample likelihood."),
    ("K03 K04 K05 SQ-GAIA PHY-04", R156 + "/J7/GAIA_SHELL_E2.json",
     "Use sky selection and frame/scan covariance when interpreting nonradial Gaia shell coefficients; preserve the congruence and template degeneracy."),
]
ROLES = {
    "surveys": ("K03 K04 K05 V05 SQ-GAIA SQ-RADIO PHY-03 PHY-04", ("radio","gaia"), "Source-extraction contrast on the RACS/NVSS overlap, E2 shell differences on shared Gaia delete-one patches; conditional covariance sensitivities"),
    "producers": ("B02 SQ-NATIVE L03", ("pins","sha256","bass_stochastic_temperature_quadrupole","rec_matter_weighted_x","rei_finite_screen"), "Finite mock quadrupole shape, early electron-column proxy, and isolated late screen from the three pinned exports"),
    "shell": ("E1 H02 H03 H04 SQ-CF4 PHY-07", ("n_rows", "shell_counts", "scalar_fraction", "direction_fractions"), "CF4 object-to-window information in the declared diagonal model"),
    "cross": ("H02 H04 SQ-CF4 SQ-CROSS-COV", ("n_groups", "stf_dimension", "status", "curve"), "Sensitivity to unspecified cross-covariance at fixed proxy marginals"),
    "pantheon": ("H03 H04 H05 SQ-CF4", ("sample", "baseline", "norm_estimate_mag", "ellipsoid95"), "Pantheon+ selected magnitude tensor and cross-shell held-out scores under the chosen flow and nuisance model"),
    "cf4pp": ("H02 H03 H04 SQ-CF4", ("n_common", "grid_sha256", "map_correlation", "scales"), "CF4++ release field compared to 2M++ on shared EDD rows; CF4 inputs overlap."),
    "firas": ("S02 SQ-PHOTON-FLUX PHY-06", ("unit_prior_resolved_ranges", "status_counts", "results"), "Nuisance-profiled native spectral templates in the FIRAS monopole; angular photon moments and independent class calibration remain unresolved"),
}

def read_json(path):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()

def build(repo_root, result_dir, applications):
    root = repo_root / PROGRAM
    sources = {}
    hist = {}
    for name, expected in CANON.items():
        hist[name], computed = read_json(root / name)
        if computed != expected:
            raise ValueError(f"pinned authority differs: {name}")
        sources[name] = computed
    graph, closure, verify = hist.values()
    if closure["source_dag_sha256"] != sources[R78 + "/INTEGRATED_DAG.json"]:
        raise ValueError("disposition refers to a different DAG")
    nodes = {n["id"]: n for n in graph["nodes"]}
    rows = {n["id"]: n for n in closure["nodes"]}
    if set(rows) != set(nodes) or len(rows) != len(closure["nodes"]) or len(graph["nodes"]) != 60 or len(graph["edges"]) != 129:
        raise ValueError("incomplete or duplicate node set")
    evidence = {key: [] for key in nodes}
    recent = {key: [] for key in nodes}
    for ids, name, action in RECEIPTS:
        if name not in sources:
            _, sources[name] = read_json(root / name)
        for key in ids.split():
            evidence[key].append({"source": name, "local_analysis": action})
    details = {}
    for role, path in applications.items():
        if path is None:
            continue
        path = (result_dir / path).resolve()
        relative = str(path.relative_to(result_dir.resolve()))
        document, digest = read_json(path)
        ids, required, description = ROLES[role]
        if not isinstance(document, dict) or not document or any(k not in document for k in required):
            raise ValueError(f"missing {role} measurements in {relative}")
        # Refuse NaN/Infinity even if a producer emitted them in a JSON extension.
        json.dumps(document, allow_nan=False)
        if role == "shell" and document["n_rows"] != 21185:
            raise ValueError("shell information uses a different selection")
        if role == "cross" and (document["n_groups"] != 21185 or document["stf_dimension"] != 20):
            raise ValueError("cross sensitivity uses a different selection or basis")
        details[role] = {"relative_to_result_dir": relative, "sha256": digest,
                         "scope": description, "metric_keys": list(required) or sorted(document)}
        for key in ids.split():
            recent[key].append(role)
    output = []
    for key, node in nodes.items():
        disposition = rows[key]
        if node["paper"] != disposition["paper"] or node["state"] != disposition["canonical_state"]:
            raise ValueError(f"identity/state mismatch at {key}")
        output.append({"id": key, "paper": node["paper"], "objective": node["objective"],
                       "acceptance": node["acceptance"], "depends_on": node["depends_on"],
                       "canonical_state": node["state"], "disposition_r155": disposition["disposition"],
                       "r155_remaining": disposition["remaining"], "r155_owner": disposition["next_owner"],
                       "later_evidence_and_next_analysis": evidence[key], "r161_diagnostics": recent[key]})
    matched = verify["samples"]["all"]["2MPP_redshift"]
    return {"schema": "htt.r161.node-overlay/1", "authority_hashes_relative_to_program": sources,
            "papers": graph["papers"], "research_axes": graph["seven_R67_research_axes"],
            "cross_routes": graph["seven_R77_PHY_combinations"],
            "edges": graph["edges"], "node_count": len(output), "edge_count": len(graph["edges"]),
            "canonical_state_changes": 0, "new_nodes": 0, "applications": details,
            "r160_edd_2mpp_redshift_matched_coras": {"n": matched["n"], **matched["matched_covariance"]},
            "r155_counts": dict(Counter(n["disposition_r155"] for n in output)),
            "nodes_with_r161_diagnostics": sum(bool(n["r161_diagnostics"]) for n in output),
            "nodes": output}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--result-dir", type=Path, required=True)
    for role in ROLES:
        parser.add_argument("--" + role, type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.repo_root, args.result_dir, {key: getattr(args, key) for key in ROLES})
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
