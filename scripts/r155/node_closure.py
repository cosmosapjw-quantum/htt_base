"""Proposed dispositions of the 60 nodes of the R78 science graph after R155.

The graph itself is read, never written: this script adds no node and no edge and
changes no canonical state.  For every node it records what R155 supplies, what remains
and who acts next, so that the remaining work converges on final outputs.

Disposition classes
  unchanged_completed    completed in scope before R155; nothing new is needed
  acceptance_review      R155 supplies the missing piece in scope (regular homogeneous
                         class); the local session replicates and the owner decides
  local_data_analysis    needs a local run of existing code on data that are present
  ceiling_closed         for the regular homogeneous class the signal is bounded by the
                         CMB tensor below the reach of the probe; the data analysis of
                         the node stands only as a null test
  not_needed_for_result  not required by any of the six results at present precision
  drafting               manuscript or decision node downstream of the above
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

CLASSES = ("unchanged_completed", "acceptance_review", "local_data_analysis", "ceiling_closed",
           "not_needed_for_result", "drafting")
DONE = ("unchanged_completed", "completed in scope before R155", "none", "none")

# id: (disposition, R155 evidence, remaining, next owner)
NODES = {
    "E0": DONE, "E1": DONE, "E2": DONE, "E3": DONE, "X01": DONE, "X03": DONE,
    "X02": ("unchanged_completed",
            "comparator rows for P5: Saadeh et al. 2016 (regular tensor 1.0e-6 with a free twist; "
            "closed case not fitted), Pontzen and Challinor 2011 (linear modes, near-isotropic "
            "epochs in all types)", "append the rows when P5 is drafted", "local"),
    # P1
    "S01": DONE,
    "SQ-P1-ANCHOR": ("acceptance_review",
                     "COMMANDER_TENSOR.json: tensor posterior from the actual Commander "
                     "temperature quadrupole with the FFP10 bank; shear norm {limit:.3g} (95 %), "
                     "Sigma:Sigma/6 < {scalar:.2g}. P1_ANCHOR.json: the P1 functions at this "
                     "anchor give strict mass one in all four windows, least score {p1_min:.0f}, "
                     "regular share of the apparent amplitude at most {p1_share:.2%}",
                     "the anchor bounds the regular homogeneous sector and comes from an "
                     "independent source, not from the selected 274-row source; tilt, vorticity "
                     "and inhomogeneity keep their unknown mass", "owner"),
    "S02": ("acceptance_review",
            "P1_ANCHOR.json: the 2048 registered draws with weight 1/2048 evaluated at the "
            "physical anchor by the P1 functions; the other sectors keep unknown mass one",
            "local replication with the registered runner", "owner"),
    "S03": ("local_data_analysis",
            "anchor part done: four anchor variants give least scores {p1_min_low:.0f} to "
            "{p1_min_high:.0f}; a declared floor binds only above {p1_floor:.0f}, so the depth "
            "contrast equals the plain ratio for every declared floor",
            "depth and selection sensitivity need the CF4 source", "local"),
    "S04": ("acceptance_review", "an outer interval from actual data exists for the regular sector",
            "owner decision on the scoped interval", "owner"),
    "S05": ("drafting", "none", "after S02 to S04", "owner"),
    "S06": ("drafting", "none", "after S05", "owner"),
    # P2
    "L01": DONE, "L02": DONE,
    "SQ-CMB-NULL": ("acceptance_review",
                    "temperature block: bank mean within 1.7 standard errors of zero, chi2 "
                    "{chi_t:.2f} on 5; E and B blocks: bank means at up to 11.6 and 38.6 standard "
                    "errors; B chi2 {chi_b:.1f} centred, {chi_b0:.1f} uncentred. "
                    "NULL_TREATMENT.json: B view rank 1/301 centred, {b_zero}/301 about zero, "
                    "{b_free}/301 with a free amplitude of the bank mean",
                    "temperature null usable in scope; the l = 2 polarization null is not "
                    "exchangeable with the observation and needs a nuisance model of the common "
                    "systematics. Not needed for the regular quadrupole: a noise-free E "
                    "quadrupole improves the tensor error by 2.7 %", "local"),
    "L03": ("acceptance_review",
            "NULL_TREATMENT.json: the temperature block of the bank is adequate in scope "
            "(mean chi2 {mean_t:.1f} on 5); the polarization blocks are not exchangeable with "
            "the observation (mean chi2 {mean_e:.0f} and {mean_b:.0f})",
            "the bank holds CMB and noise only: a foreground-residual law is not simulated",
            "owner"),
    "L04": ("acceptance_review",
            "NULL_TREATMENT.json: seven-view scan rank {scan_c}/301 centred, {scan_z}/301 about "
            "zero, {scan_f}/301 with a free amplitude; temperature view upper count {t_up}/301, "
            "lower count {t_low}/301",
            "local replication; the reading is a robust negative", "owner"),
    "L05": ("drafting", "none", "robust negative or null reading after L04", "owner"),
    "L06": ("drafting", "none", "after L05", "owner"),
    "SQ-PHOTON-FLUX": ("ceiling_closed",
                       "regular class: photon flux zero (L(S) = 0), pi/E = (8/15) g_T Sigma0 "
                       "with norm below 1.9e-5", "none for the regular class", "none"),
    # P3
    "H01": DONE, "H03": DONE,
    "SQ-CF4": ("local_data_analysis",
               "2M++ conventions from the release README recorded in DATA_PREPARATION.json",
               "existing jobs cf4_overlap, cf4_kband, cf4_twompp, cf4_joint", "local"),
    "H02": ("local_data_analysis", "none", "method, calibration and velocity covariance model",
            "local"),
    "H04": ("local_data_analysis",
            "REGULAR_OPTICS.json: a regular homogeneous shear gives an apparent STF norm below "
            "{stf:.3g} in the CF4 windows; the apparent amplitude is at least {p1_min:.0f} "
            "times larger in every draw", "peculiar-velocity and survey alternatives", "local"),
    "H05": ("local_data_analysis", "none", "comparison with the 2025-26 CF4 analyses", "local"),
    "H06": ("drafting", "none", "after H05", "owner"),
    # P4
    "V01": DONE, "V02": DONE, "V03": DONE,
    "SQ-RADIO": ("local_data_analysis", "none", "existing jobs radio_c1, radio_racs", "local"),
    "SQ-FRAME": ("local_data_analysis", "none", "frame registry jobs", "local"),
    "V04": ("ceiling_closed",
            "dipole law d = b - (4/5) Q b (BASS AUDIT.json A7): the global-tilt column differs "
            "from the local-boost column by |Q| < 3.4e-5", "state the non-identifiability",
            "owner"),
    "V05": ("local_data_analysis", "none", "radio inference as a kinematic test", "local"),
    "V06": ("drafting", "non-identifiability statement above", "after V05", "owner"),
    # P5
    "B01": DONE,
    "SQ-NATIVE": ("acceptance_review",
                  "independent scalar system against the solver: 1.3e-5 (g_T), 7.7e-7 (g_E); ten "
                  "types share the transfer to 2e-4; convention checked through healpy and the "
                  "R105 design; R154 F0 to F3",
                  "the node text says 'external' (R149 allows internal qualification); decaying "
                  "and vorticity modes are not qualified here", "owner"),
    "B02": ("acceptance_review",
            "regular atlas (R154 C1), twisted VII_0 / VII_h templates to l = 48 "
            "(BASS TWIST_TEMPLATES.npz), corrections measured as powers of the structure scale",
            "local replication", "owner"),
    "B03": ("acceptance_review",
            "quadrupole regime evaluated on the actual vector (exact on the cut sky); twisted "
            "regime: temperature likelihood with free orientation and handedness "
            "(htt/obsstat/lowl_template.py), validated on synthetic skies "
            "(TWISTED_SYNTHETIC.json)",
            "twisted regime on the actual map: scripts/r155/twisted_limit.py in data mode",
            "local"),
    "B04": ("acceptance_review",
            "one tensor class in the quadrupole regime; shape sets per type; ln B <= 0 for every "
            "prior width; coverage of the 95 % limit at least 0.987", "local replication",
            "owner"),
    "B05": ("drafting", "limits for every type in COMMANDER_TENSOR.json",
            "draft after the local replication and the twisted run", "owner"),
    "SQ-LIE-FLUX": ("ceiling_closed", "L(S) = 0: no normal flux in the regular class", "none",
                    "none"),
    # P6
    "K01": DONE, "K02": DONE,
    "SQ-GAIA": ("local_data_analysis", "none", "gaia_replay, gaia_agn_split, gaia_frame",
                "local"),
    "K03": ("local_data_analysis", "none", "nonradial observables and covariance", "local"),
    "SQ-OPTICAL": ("acceptance_review",
                   "REGULAR_OPTICS.json: first-order kernels K_L(z), K_D(z) with K_L(0) = -1, "
                   "K_D(0) = 1, one tensor for distance and drift, finite-z remainder tabulated; "
                   "checked against exact null rays (tests/r155/test_r155_regular_optics.py)",
                   "regular class only; one run of the R100 ray tracer on the regular history "
                   "as a code check; the held-out comparison is the local null test", "owner"),
    "K04": ("ceiling_closed",
            "REGULAR_OPTICS.json: for z <= 2.461 the drift is below {drift_max:.3g} "
            "micro-arcsec per year and the distance-modulus quadrupole below {mag_max:.2g} mag",
            "fit of the available modes as a null test", "local"),
    "SQ-CROSS-COV": ("not_needed_for_result",
                     "the regular signal is below every probe but the CMB, so no cross-probe "
                     "covariance enters its limit", "needed only for an empirical joint null",
                     "none"),
    "K05": ("local_data_analysis", "none", "combination of sectors as a null test", "local"),
    "K06": ("drafting", "none", "after K05", "owner"),
    # cross routes
    "PHY-01": ("ceiling_closed",
               "apparent Hubble quadrupole norm of the regular class below {stf:.3g}",
               "none for the regular class", "none"),
    "PHY-02": ("ceiling_closed", "photon stress and normal flux bounded as in SQ-PHOTON-FLUX",
               "none for the regular class", "none"),
    "PHY-03": ("local_data_analysis", "dipole law of V04",
               "kinematic relation tested on the radio sample", "local"),
    "PHY-04": ("ceiling_closed",
               "an isotropic twist is exact FLRW (S = 0); only the anisotropic part of N is "
               "physical and its curvature is below {curvature:.2g}", "none for the regular class",
               "none"),
    "PHY-05": ("ceiling_closed", "the rank of L matters only for a net flux; the regular class "
               "has none", "none for the regular class", "none"),
    "PHY-06": ("ceiling_closed",
               "frame rotation and l = 4 terms measured: 0.55 s (l = 3), up to 1.3 s (B), "
               "0.3 s^2 (l = 4), with s below 6e-3 at the limit", "none for the regular class",
               "none"),
    "PHY-07": ("local_data_analysis", "none", "design-rank property on the CF4 sample", "local"),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(dag_path, record_dir):
    record_dir = Path(record_dir)
    tensor_path = record_dir / "COMMANDER_TENSOR.json"
    dag = json.loads(Path(dag_path).read_text())
    tensor, null, optics, p1 = (json.loads((record_dir / name).read_text()) for name in (
        "COMMANDER_TENSOR.json", "NULL_TREATMENT.json", "REGULAR_OPTICS.json", "P1_ANCHOR.json"))
    ids = [n["id"] for n in dag["nodes"]]
    if len(ids) != 60 or len(dag["edges"]) != 129 or set(ids) != set(NODES):
        raise ValueError("the graph is not the 60-node, 129-edge R78 graph or the map is incomplete")
    t = tensor["estimates"]["T"]
    limit = t["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
    blocks = tensor["simulation_bank"]["blocks"]
    ceilings = tensor["cross_probe_ceilings"]
    variants = p1["anchor_variants"]
    least = [min(v["score_min_by_window"]) for v in variants.values()]
    views, scans = null["views"], null["global_scans"]
    low_z = [r for r in optics["redshifts"] if r["z"] <= 0.1]
    values = {
        "limit": limit, "scalar": limit**2 / 6.0,
        "p1_min": min(variants["p95_flat_tensor_prior"]["score_min_by_window"]),
        "p1_share": variants["p95_flat_tensor_prior"]["regular_share_of_amplitude_max_any_window"],
        "p1_min_low": min(least), "p1_min_high": max(least),
        "p1_floor": p1["floor_depth_at_physical_anchor"]["floor_needed_to_bind_any_draw"],
        "b_zero": views["B5"]["about_zero"]["upper_count"],
        "b_free": views["B5"]["free_amplitude"]["upper_count"],
        "mean_t": null["bank_mean_by_field"]["T"]["mean_chi2_5"],
        "mean_e": null["bank_mean_by_field"]["E"]["mean_chi2_5"],
        "mean_b": null["bank_mean_by_field"]["B"]["mean_chi2_5"],
        "scan_c": scans["seven_views"]["centred"]["upper_count"],
        "scan_z": scans["seven_views"]["about_zero"]["upper_count"],
        "scan_f": scans["seven_views"]["free_amplitude"]["upper_count"],
        "t_up": views["T5"]["centred"]["upper_count"], "t_low": views["T5"]["centred"]["lower_count"],
        "stf": max(r["ceiling_95"]["apparent_hubble_stf_over_h_norm"] for r in low_z),
        "drift_max": max(r["ceiling_95"]["drift_max_uas_per_year"] for r in optics["redshifts"]),
        "mag_max": max(r["ceiling_95"]["distance_modulus_max_mag"] for r in optics["redshifts"]),
        "chi_t": blocks["T"]["chi2_centered"], "chi_b": blocks["B"]["chi2_centered"],
        "chi_b0": blocks["B"]["chi2_uncentered"],
        "hubble": ceilings["directional_hubble_quadrupole_max_eigenvalue"],
        "drift": ceilings["position_drift_uas_per_year"],
        "curvature": limit / tensor["transfer"]["c_sigma_today"],
    }
    rows, counts = [], {c: 0 for c in CLASSES}
    for node in dag["nodes"]:
        disposition, evidence, remaining, owner = NODES[node["id"]]
        if disposition not in CLASSES:
            raise ValueError(f"unknown class for {node['id']}")
        if disposition == "unchanged_completed" and node["state"] != "completed_scoped":
            raise ValueError(f"{node['id']} is not completed in the graph")
        counts[disposition] += 1
        rows.append({"id": node["id"], "paper": node["paper"], "canonical_state": node["state"],
                     "disposition": disposition, "r155_evidence": evidence.format(**values),
                     "remaining": remaining, "next_owner": owner})
    return {"schema": "htt.r155.node_closure/1", "source_dag_sha256": sha(dag_path),
            "evidence_sha256": {name: sha(record_dir / name) for name in (
                "COMMANDER_TENSOR.json", "NULL_TREATMENT.json", "REGULAR_OPTICS.json",
                "P1_ANCHOR.json")},
            "node_count": len(rows),
            "edge_count": len(dag["edges"]), "new_nodes": 0, "canonical_states_changed": 0,
            "disposition_counts": counts,
            "scope": "Dispositions are proposals for the regular homogeneous (Bianchi) class. "
                     "They change no canonical state; acceptance is the owner's decision after "
                     "local replication.",
            "nodes": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dag", required=True, type=Path)
    parser.add_argument("--record-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    result = build(args.dag, args.record_dir)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print(json.dumps(result["disposition_counts"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
