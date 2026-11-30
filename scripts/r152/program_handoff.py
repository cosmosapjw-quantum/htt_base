"""Attach completed R152 applications to the unchanged 60-node science DAG.

This builder consumes existing results. It performs no native run, acquisition,
scientific acceptance update, or inference from missing output. All four C7
application reports are required. The original R78 node objects and edges are
compared with the current, pinned R151 handoff before any output is written.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path


PROGRAM_ROOT = Path("docs/research_program/observational_publication_20261015")
R149 = PROGRAM_ROOT / "R149_SCIENCE_COMPLETION_BRIDGE_20261130"
R151 = PROGRAM_ROOT / "R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130"
R152 = PROGRAM_ROOT / "R152_FRG_COMMON_LAW_APPLICATION_20261130"
DAG = PROGRAM_ROOT / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
BASE_COMMIT = "88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d"
PINS = {
    str(DAG): "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11",
    str(R151 / "PROGRAM_MAPPING.json"): "2bf0aa234b17996d9d2837fbdbf2171ec0cc9a35a4303ab7269eb79875c08d12",
    str(R151 / "INPUT_GAPS.json"): "d5b78d065a0e7a84b6136fb0f1c1b636d8b097bbad135d1b0d76b6552fdd901a",
}
APPLICATIONS = {
    "P1": ("P1/P1_LAW_APPLICATION.json", "htt.r152.p1_law_application.1"),
    "FIRAS": ("FIRAS/FIRAS_IDENTIFIABILITY.json", "htt.r152.firas_identifiability_application.1"),
    "NATIVE": ("NATIVE/NATIVE_MOMENT_APPLICATION.json", "htt.r152.native_selected_moment_application.1"),
    "OBSERVATION": ("OBSERVATION/OBSERVATION_ERROR_APPLICATION.json", "htt.r152.observation_error_application.1"),
}
MATRICES = "FIRAS/FIRAS_IDENTIFIABILITY_MATRICES.npz"
OUTPUT_NAMES = ("PROGRAM_MAPPING.json", "INPUT_GAPS.json", "LOCAL_ANALYSIS_HANDOFF.md")
DIRECT = frozenset(("X01", "S02", "S03", "S04", "B02", "SQ-PHOTON-FLUX", "SQ-NATIVE", "PHY-02", "PHY-06"))
PREREQUISITE = frozenset((
    "X02", "S01", "S05", "L01", "L02", "V01", "V02", "V03", "V04", "B01", "B03", "B04", "B05",
    "K01", "K04", "SQ-FRAME", "SQ-P1-ANCHOR", "SQ-CROSS-COV", "SQ-LIE-FLUX", "PHY-03", "PHY-04", "PHY-05", "PHY-07",
))
P1_NODES = frozenset(("S01", "S02", "S03", "S04", "S05", "SQ-P1-ANCHOR", "PHY-07"))
MOMENT_NODES = frozenset(("B01", "B02", "SQ-NATIVE", "SQ-PHOTON-FLUX", "PHY-02", "PHY-06", "SQ-FRAME", "V01", "K01"))
QUOTIENT_NODES = frozenset(("L01", "L02", "V02", "V03", "V04", "B03", "B04", "B05", "K04", "SQ-CROSS-COV", "SQ-LIE-FLUX", "PHY-03", "PHY-04", "PHY-05"))


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def _json_object(pairs):
    value = {}
    for key, item in pairs:
        _require(key not in value, "duplicate JSON key: " + key)
        value[key] = item
    return value


def _reject_constant(value):
    raise ValueError("nonfinite JSON number: " + value)


class Sources:
    def __init__(self, root):
        self.root = root
        self.receipts = {}

    def identity(self, relative):
        relative = str(relative)
        path = self.root / relative
        if not path.is_file():
            raise FileNotFoundError("required handoff input is absent: " + str(path))
        receipt = {"path": relative, "bytes": path.stat().st_size, "sha256": _sha(path)}
        if relative in PINS:
            _require(receipt["sha256"] == PINS[relative], "pinned historical input changed: " + relative)
        self.receipts[relative] = receipt
        return receipt

    def read(self, relative):
        self.identity(relative)
        value = json.loads((self.root / relative).read_text(encoding="utf-8"),
                           object_pairs_hook=_json_object, parse_constant=_reject_constant)
        _require(isinstance(value, dict), "expected JSON object: " + str(relative))
        return value


def _canonical_graph(mapping, dag):
    nodes, originals = mapping["nodes"], dag["nodes"]
    _require(len(nodes) == len(originals) == 60, "science graph must have exactly 60 nodes")
    _require(len(mapping["edges"]) == len(dag["edges"]) == 129, "science graph must have 129 edges")
    by_id = {node["id"]: node for node in originals}
    _require(len(by_id) == 60 and len({node["id"] for node in nodes}) == 60, "duplicate canonical node ID")
    _require({node["id"] for node in nodes} == set(by_id), "canonical node ID set changed")
    for node in nodes:
        original = by_id[node["id"]]
        _require(node["canonical_node"] == original, "canonical node payload changed: " + node["id"])
        _require(node["canonical_state"] == original["state"], "canonical state changed: " + node["id"])
        _require(node["canonical_acceptance"] == original["acceptance"], "canonical acceptance changed: " + node["id"])
        _require(node["canonical_objective"] == original["objective"], "canonical objective changed: " + node["id"])
        inbound = [edge for edge in dag["edges"] if edge["to"] == node["id"]]
        _require(node["all_inbound_edges"] == inbound, "canonical inbound edges changed: " + node["id"])
    _require(mapping["edges"] == dag["edges"], "canonical edges/order changed")
    _require(len(mapping["classification"]["papers"]) == 6, "six paper themes required")
    _require(len(mapping["classification"]["R67_axes"]) == 7, "seven R67 axes required")
    _require(len(mapping["classification"]["PHY_routes"]) == 7, "seven PHY routes required")
    _require(not (DIRECT & PREREQUISITE) and DIRECT | PREREQUISITE <= set(by_id), "invalid relation registry")


def _applications(sources, source_lock, application_lock):
    values, paths = {}, {}
    for key, (relative, schema) in APPLICATIONS.items():
        path = R152 / "C7_APPLICATIONS" / relative
        value = sources.read(path)
        _require(value.get("schema") == schema, "unexpected " + key + " result schema")
        values[key], paths[key] = value, str(path)
    matrix_id = sources.identity(R152 / "C7_APPLICATIONS" / MATRICES)
    p1, firas, native, observation = (values[key] for key in ("P1", "FIRAS", "NATIVE", "OBSERVATION"))
    app_sha = sources.receipts[str(R152 / "APPLICATION_SOURCE_LOCK.json")]["sha256"]
    _require(source_lock.get("base_commit") == BASE_COMMIT, "R152 base source changed")
    _require(application_lock.get("base_commit") == BASE_COMMIT, "R152 application base source changed")
    _require(p1.get("source_lock_sha256") == app_sha, "P1 application source lock differs")
    for key in ("FIRAS", "OBSERVATION"):
        _require(values[key].get("source_lock", {}).get("sha256") == app_sha, key + " application source lock differs")
    _require(native.get("source_lock", {}).get("sha256") == app_sha, "native application source lock differs")
    selected_identity = sources.identity(R152 / "THEORY/SELECTED_NATIVE_INPUTS.json")
    _require(native.get("selected_inputs", {}).get("sha256") == selected_identity["sha256"], "native selected inputs differ")
    _require(p1.get("sample_count") == 2048 and len(p1.get("rows", [])) == 10, "incomplete P1 application")
    _require(p1.get("sample_ids_preserved") is True and p1.get("physical_unknown_mass") == 1.0,
             "P1 source/physical-unknown scope changed")
    _require(p1.get("physical_Pi") is None and p1.get("iid_confidence_claim") is False,
             "P1 physical or IID claim differs")
    for row in p1["rows"]:
        _require(set(row.get("information", {})) == {"1", "2", "3"}, "P1 history information incomplete")
        _require(set(row.get("queries", {})) == {"at_least_two", "all_four", "endpoint_upcrossing"}, "P1 event list differs")
        for query in row["queries"].values():
            _require(all(query.get(name, {}).get("status") == "optimal" for name in ("pairwise_region", "triple_region")),
                     "P1 common-law completion unresolved")
    _require(set(p1.get("joint_threshold_bins", {}).get("information", {})) == {"1", "2", "3"},
             "P1 joint-threshold history missing")
    _require(firas.get("selected_case_count") == firas.get("declared_case_count") == 33 and
             firas.get("covariance_context_count") == 2 and firas.get("result_count") == len(firas.get("results", [])) == 66,
             "FIRAS full two-metric application is required")
    _require(firas.get("explicit_subset") is False, "FIRAS subset cannot stand for the full application")
    firas_jobs = {row["job_id"] for row in firas["results"]}
    models = {row["covariance_model"] for row in firas["results"]}
    _require(len(firas_jobs) == 33 and len(models) == 2 and
             len({(row["job_id"], row["covariance_model"]) for row in firas["results"]}) == 66,
             "FIRAS job-by-model coverage differs")
    _require(native.get("status") == "completed" and native.get("planned_jobs") == 33 and
             len(native.get("verified_native_files", [])) == 33, "native source verification incomplete")
    for key, expected in (("prior_negative_jobs_recomputed", 29), ("new_jobs_with_selected_full3D_negative_witness", 4),
                          ("jobs_with_selected_full3D_negative_witness", 33), ("selected_rays_examined", 14),
                          ("selected_reduced_feasible_count", 14)):
        _require(native.get(key) == expected, "native scoped coverage changed: " + key)
    _require(native.get("selected_reduced_rank_counts") == {"8": 14}, "native reduced rank coverage differs")
    for key in ("all_ray_classification", "native_support_authority_supplied", "full_B3B4_same_witness_established",
                "native_continuum_positivity_inferred", "science_acceptance_changed"):
        _require(native.get(key) is False, "native application scope changed: " + key)
    _require(native.get("native_jobs_executed") == 0, "this handoff requires preserved native outputs")
    _require(observation.get("selected_case_count") == 33 and observation.get("covariance_model_count") == 2 and
             observation.get("explicit_subset") is False, "observation-error full application missing")
    for count, records in (("covariance_comparison_count", "covariance_comparisons"),
                           ("pointwise_covariance_record_count", "pointwise_covariance_records"),
                           ("mean_shift_record_count", "mean_shift_records")):
        _require(observation.get(count) == len(observation.get(records, [])) > 0, "observation-error coverage differs: " + count)
    _require(observation.get("law_kind") == "working_gaussian" and observation.get("physical_Pi") is None and
             observation.get("posterior_TV_upper") is None, "observation-error law/claim scope changed")
    _require(observation.get("uniform_spectral_error_budget", {}).get("status") == "unresolved",
             "uniform forward-error budget requires a new handoff contract")
    _require(observation.get("firas_input", {}).get("report_sha256") == sources.receipts[paths["FIRAS"]]["sha256"] and
             observation["firas_input"].get("matrices_sha256") == matrix_id["sha256"], "observation input differs from C7 FIRAS")
    for value in (firas, observation):
        _require(value.get("native_runs_started") == 0 and value.get("historical_inputs_modified") is False,
                 "application historical-input scope changed")
    facts = {
        "P1": {"result_path": paths["P1"], "sample_count": p1["sample_count"], "threshold_count": len(p1["rows"]),
               "physical_unknown_mass": p1["physical_unknown_mass"], "physical_Pi": None,
               "joint_bin_cartesian_size": p1["joint_threshold_bins"]["cartesian_size"],
               "maximum_binary_first_order_KL_nats": max(row["information"]["1"]["KL_nats"] for row in p1["rows"]),
               "joint_threshold_information": copy.deepcopy(p1["joint_threshold_bins"]["information"]),
               "scope": p1["scientific_scope"]},
        "FIRAS": {"result_path": paths["FIRAS"], "matrix_path": matrix_id["path"],
                  "selected_case_count": firas["selected_case_count"], "covariance_context_count": firas["covariance_context_count"],
                  "result_count": firas["result_count"], "status_counts": firas["status_counts"],
                  "whitening_preparations": firas["whitening_preparations"], "whitening_reuse_count": firas["whitening_reuse_count"],
                  "covariance_models": sorted(models), "scope": firas["scope"]},
        "NATIVE": {"result_path": paths["NATIVE"], "verified_jobs": native["planned_jobs"],
                   "source_lock": copy.deepcopy(native["source_lock"]),
                   "prior_selected_negative_jobs_recomputed": native["prior_negative_jobs_recomputed"],
                   "new_selected_negative_jobs": native["new_jobs_with_selected_full3D_negative_witness"],
                   "selected_negative_jobs": native["jobs_with_selected_full3D_negative_witness"],
                   "selected_rays": native["selected_rays_examined"], "reduced_polynomial_feasible": native["selected_reduced_feasible_count"],
                   "near_roundoff_scale_context": copy.deepcopy(native["near_roundoff_scale_context"]), "scope": native["scope"]},
        "OBSERVATION": {"result_path": paths["OBSERVATION"], "selected_case_count": observation["selected_case_count"],
                        "covariance_model_count": observation["covariance_model_count"],
                        **{key: observation[key] for key in ("covariance_comparison_count", "pointwise_covariance_record_count", "mean_shift_record_count")},
                        "uniform_spectral_error_budget": copy.deepcopy(observation["uniform_spectral_error_budget"]),
                        "scope": observation["statistical_scope"]},
    }
    # Replay is additional provenance; absent replay never becomes a pass.
    replay_paths = [R152 / "C8_REPLAY" / relative for relative, _ in APPLICATIONS.values()] + [R152 / "C8_REPLAY" / MATRICES]
    present = [path for path in replay_paths if (sources.root / path).is_file()]
    replay = {"state": "not_consumed", "reason": "complete C8 replay artifact set absent"}
    if len(present) == len(replay_paths):
        replay = {"state": "artifacts_present_only", "receipts": [sources.identity(path) for path in replay_paths],
                  "scope": "byte identities recorded; semantic replay acceptance belongs to the C8 validation receipt"}
    return facts, paths, replay


def _gap_record(theory, actual, validation, need, next_action, sources):
    return {"theory_status": theory, "actual_input_status": actual, "model_or_forward_error_status": validation,
            "remaining_input": need, "next_local_analysis": next_action, "source_paths": sources}


def _input_gaps(sources, prior, facts, paths):
    result = copy.deepcopy(prior)
    result["schema"] = "htt.r152.input_gaps.1"
    result["scope"] = "Current inputs and scientific/model obligations after four actual R152 applications; no science acceptance changes."
    result["r151_source"] = sources.receipts[str(R151 / "INPUT_GAPS.json")]
    result["canonical_acceptances_changed"] = 0
    result["classification"] = {
        "theory_developed": "A stated mathematical/finite computational contract exists; this is not an observed physical law.",
        "actual_data_missing": "A named source, parameter, covariance or physical anchor is not supplied.",
        "model_or_forward_error_validation": "Inputs exist, but response, calibration, null adequacy or uniform numerical/physical error must be justified.",
        "existing_input_available": "Verified existing input is reused; no repeated acquisition is implied.",
    }
    plan = sources.read(R152 / "DOWNLOAD_PLAN.json")
    _require(plan.get("status") == "executed_inventory_plan" and plan.get("new_transfer_executed") is False and
             plan.get("result", {}).get("network_calls") == 0 and plan["result"].get("download_executed") is False,
             "C4 acquisition-plan scope differs")
    products = plan["result"]["sources"]
    verified = [item for item in products if item.get("existing_verified") is not None]
    _require(len(products) == 7 and len(verified) == 5, "C4 prepared/verified product coverage changed")
    by_id = {item["id"]: item for item in products}
    for item in result["prepared_downloads"]:
        item["r151_acquisition_status"] = item.get("acquisition_status")
        current = by_id[item["id"]]
        item["r152_inventory_plan_source"] = str(R152 / "DOWNLOAD_PLAN.json")
        item["expected_bytes"] = current["expected_bytes"]
        item["checksum"] = copy.deepcopy(current["checksum"])
        item["url"] = current["url"]
        if current.get("existing_verified"):
            item["acquisition_status"] = "existing_verified_reuse"
            item["r152_existing_verified"] = copy.deepcopy(current["existing_verified"])
            item["next_action"] = "Reuse the C4 checksum-verified location; no new transfer is needed."
            item["r152_download_required"] = False
        else:
            item["acquisition_status"] = "no_verified_match_in_c4_plan"
            item["next_action"] = ("Select the named published version, determine its byte budget, and run the existing acquisition command. "
                                   "A null plan match does not distinguish absence from a release/checksum mismatch.")
            item["r152_download_required"] = "conditional_on_selected_analysis_and_version"
            item["r152_selected_download_cli_template"] = item["r151_selected_download_cli_template"]
    result["r152_download_preparation"] = {
        "receipt": sources.receipts[str(R152 / "DOWNLOAD_PLAN.json")], "prepared_products": len(products),
        "verified_existing_products": len(verified), "verified_product_ids": [item["id"] for item in verified],
        "no_verified_match_ids": [item["id"] for item in products if not item.get("existing_verified")],
        "network_calls": 0, "download_executed": False,
        "interpretation": "Manifest products and inventory keys are different counts. Null verification is not acquisition success.",
    }
    gaia_path = R149 / "GAIA_FRAME_INPUT/GAIA_FRAME_INPUT_PROVENANCE.json"
    gaia = sources.read(gaia_path)
    gaia_fits = sources.identity(R149 / "GAIA_FRAME_INPUT/ICRF3SX_FRAME_INPUT.fits")
    _require(gaia.get("rows") == 3142 and gaia["output"]["sha256"] == gaia_fits["sha256"] and
             gaia["output"]["bytes"] == gaia_fits["bytes"], "recovered Gaia input identity differs")
    result["gaia_recovered_input"] = {
        "state": "existing_input_available", "rows": gaia["rows"], "file": gaia_fits,
        "provenance": sources.receipts[str(gaia_path)], "selected_id_sha256_i64_little_endian": gaia["selected_id_sha256_i64_little_endian"],
        "historical_comparison": gaia["historical_comparison"], "new_download_needed_for_this_input": False,
        "remaining": "Source-motion/AGN/scan-law/frame null, finite-z optical response and held-out calibration remain model obligations.",
    }
    correlation = sources.read(R152 / "FIRAS_FREQUENCY_CORRELATION.json")
    paper = sources.read(R152 / "FIRAS_CORRELATION_SOURCE_RECEIPT.json")
    _require(len(correlation.get("lag_correlations", [])) == 43 and correlation.get("source_pdf_sha256") == paper.get("sha256"),
             "FIRAS correlation source identity differs")
    table_id = sources.identity(correlation["table_path"])
    _require(table_id["sha256"] == correlation["table_sha256"] and
             correlation.get("table4_identity_checks") == {"frequency": True, "residual": True, "sigma": True, "galaxy": True, "rows": 43},
             "FIRAS released-table relation differs")
    result["firas_correlation_recovery"] = {
        "state": "partially_resolved", "lag_count": 43, "covariance_formula": correlation["covariance_formula"],
        "units": correlation["units"], "numeric_input": sources.receipts[str(R152 / "FIRAS_FREQUENCY_CORRELATION.json")],
        "primary_source_receipt": sources.receipts[str(R152 / "FIRAS_CORRELATION_SOURCE_RECEIPT.json")],
        "table": table_id, "source_scope": correlation["scope"], "calibrated_likelihood_promoted": False,
        "remaining_inputs": copy.deepcopy(correlation["remaining_inputs"]),
    }
    gaps = result["gaps"]
    for key, gap in gaps.items():
        gap["r151_definition"] = copy.deepcopy(prior["gaps"][key])
        gap["r152_theory_status"] = "inherited_theory_and_source_contract"
        gap["r152_actual_input_status"] = "partially_available_named_inputs_remain"
        gap["r152_model_or_forward_error_status"] = "unresolved"
        gap["r152_obligation_classes"] = ["actual_data_missing", "model_or_forward_error_validation"]
    for key in ("native_resolution", "spectral_remainder", "native_realizability", "gaia_source", "novelty_comparator"):
        gaps[key]["r152_actual_input_status"] = "existing_input_available"
        gaps[key]["r152_obligation_classes"] = ["existing_input_available", "model_or_forward_error_validation"]
    for key in ("physical_anchor", "cross_cov", "spectral_remainder", "native_realizability", "firas_covariance"):
        gaps[key]["r152_theory_status"] = "theory_developed_with_explicit_assumptions"
        gaps[key]["r152_obligation_classes"].insert(0, "theory_developed")
    gaps["gaia_source"]["available"] = "복구된 3,142-row ICRF3 S/X FITS의 현재 bytes/hash와 source-ID provenance를 검증하여 재사용한다."
    gaps["physical_anchor"]["available"] = "P1 2,048 coupled draws, 10 thresholds, common-law pair/triple bounds와 history information을 실제 계산했다. Physical unknown mass는 1이다."
    gaps["physical_anchor"]["next"] = "같은 selected source의 optical/kinematic anchor와 calibration/selection law를 확보하고, 현재 apparent-law completion과 물리적 pushforward를 구별하여 비교한다."
    gaps["native_realizability"]["resolved_theory_and_computation"] = (
        "Exact Hamburger shifted-kernel extension, interval range/Loewner criterion and rational operator witness are implemented. "
        "All 33 jobs have a selected stored-full3D exact negative witness (29 reused/recomputed, 4 additional); "
        "the 14 selected exact reduced-screen tuples have rank-8 polynomial witnesses.")
    gaps["native_realizability"]["remaining"] = (
        "Native time/angular/roundoff forward-error control, physical screen/source interpretation, and a single positive witness "
        "matching M0..M6 and B3/B4. Selected stored tuples do not decide all rays or continuum physical realizability.")
    gaps["native_realizability"]["next_local_analysis"] = (
        "같은 source·ray에서 원래 3D negative certificate와 exact reduced-screen operator를 함께 읽고, "
        "이미 보존한 time/angular/source 비교에서 결함의 변화를 계산한다. 근소한 음수를 clip하거나 roundoff 원인으로 단정하지 않는다.")
    gaps["spectral_remainder"]["r152_available"] = "Support-authorized conditional spectral envelope and same-atom B3/B4 checks; native physical support and uniform remainder remain unsupplied."
    gaps["firas_covariance"]["r152_actual_input_status"] = "partially_resolved"
    gaps["firas_covariance"]["available"] = (
        "공식 43-row spectrum/residual/sigma/Galaxy와 Fixsen et al. (1996)의 43 lag coefficients를 확보했다. "
        "원래 bin 순서의 Cij=sigma_i sigma_j Q_|i-j| 및 diagonal working metric을 33 templates에 각각 적용했다.")
    gaps["firas_covariance"]["remaining"] = "실제 spectral response, calibration/foreground/selection model, 물리 parameter response와 uniform forward-error budget의 검증. Published estimated covariance alone is not a calibrated cosmological likelihood."
    gaps["firas_covariance"]["next_local_analysis"] = "동일 native template와 nuisance에서 두 covariance의 target rank·retained norm·estimate·Gaussian law 차이를 비교하고, 필요한 response/calibration sensitivity를 별도 모형으로 평가한다."
    gaps["firas_covariance"]["source_paths"] = list(dict.fromkeys(gaps["firas_covariance"].get("source_paths", []) +
        [str(R152 / "C2.md"), str(R152 / "FIRAS_FREQUENCY_CORRELATION.json"), paths["FIRAS"], paths["OBSERVATION"]]))
    new = {
        "common_law_completion": _gap_record("theory_developed_and_finite_application_checked", "P1_apparent_working_law_available",
            "physical_selected_law_unresolved", "Physical anchor, source-selection/calibration law and admissible common candidates.",
            "보존된 같은 draw와 weights에서 pair/triple completion interval을 비교하고, 추가 source 제약이 허용될 때 같은 candidate law에 함께 부과한다.", [paths["P1"]]),
        "history_markovization": _gap_record("theory_developed_and_information_identity_checked", "joint_threshold_history_available",
            "physical_history_interpretation_unresolved", "A justified history law and validation of any Markov-order approximation in the intended physical domain.",
            "10개 threshold별 정보 손실과 모든 threshold를 보존하는 joint-bin history의 order1/2/3 KL·CMI를 비교한다.", [paths["P1"]]),
        "nuisance_identifiability": _gap_record("theory_developed_and_two_metric_application_checked", "33_fixed_templates_and_two_working_metrics_available",
            "physical_parameter_response_and_calibrated_likelihood_unresolved", "Actual physical response columns, qualified covariance/null and parameter-domain error control.",
            "같은 template의 두 covariance에서 nuisance quotient의 rank와 retained norm을 비교하고, physical family response가 확보되면 동일 관측 연산자로 검증한다.", [paths["FIRAS"]]),
        "observation_forward_error": _gap_record("conditional_Gaussian_TV_KL_and_event_band_theory_developed", "pointwise_working_Gaussian_comparisons_available",
            "uniform_forward_error_and_posterior_transfer_unresolved", "Source-authorized joint spectral/error box, response norm and uniform parameter/nuisance-domain budget.",
            "실제 A/y와 두 covariance의 pointwise KL/TV·log-ratio를 비교하고, 근거 있는 uniform error box가 생긴 경우에만 likelihood/posterior transfer bound를 평가한다.", [paths["OBSERVATION"], paths["P1"]]),
        "joint_spectral_measure": _gap_record("exact_polynomial_extension_and_same_atom_verifier_developed", "14_reduced_polynomial_witnesses_available",
            "native_same_witness_B3_B4_unresolved", "One positive matrix measure matching the same raw polynomial moments and B3/B4; polynomial feasibility alone is insufficient.",
            "선택한 raw tuple의 polynomial certificate와 B3/B4를 같은 source·frame·normalization에서 비교하고, 후보가 있으면 같은 nodes/weights를 검증한다.", [paths["NATIVE"], str(R152 / "MOMENT_API_CONTRACT.md")]),
        "moment_support": _gap_record("singular_interval_range_and_Loewner_bounds_developed", "native_physical_support_not_supplied",
            "physical_support_and_spectral_envelope_application_unresolved", "A physically justified log-temperature interval; no interval is inferred from stored finite moments or fitted atoms.",
            "source physics로 support가 정당화된 분석에만 interval criterion과 조건부 spectral envelope를 적용한다. 현재 native tuple에는 임의 구간을 부여하지 않는다.", [paths["NATIVE"], str(R152 / "MOMENT_API_CONTRACT.md")]),
    }
    for key, value in new.items():
        value["kind"] = ["theory", "physical_input", "model_validation"]
        value["r152_obligation_classes"] = ["theory_developed", "actual_data_missing", "model_or_forward_error_validation"]
        gaps[key] = value
    result["actual_application_facts"] = copy.deepcopy(facts)
    result["network_transfers_by_this_handoff"] = 0
    result["authorization_note"] = "This builder reads verified existing files and prepares local analysis/download commands. It initiates no network transfer or TAP job."
    return result


def _node_addition(node, gaps, paths):
    identifier = node["id"]
    relation = "direct" if identifier in DIRECT else "prerequisite" if identifier in PREREQUISITE else "inherited"
    components, extra_gaps, notes, sources = [], [], [], []
    if identifier in P1_NODES:
        components.append("common_apparent_law_and_history")
        extra_gaps += ["common_law_completion", "history_markovization", "physical_anchor"]
        notes.append("R152 P1의 같은 2,048 draw·weights에서 10개 threshold의 pair/triple completion과 joint-bin KL/CMI를 비교한다. Physical unknown mass 1을 유지한다.")
        sources.append(paths["P1"])
    if identifier in MOMENT_NODES:
        components.append("exact_selected_native_moments")
        extra_gaps += ["native_realizability", "joint_spectral_measure", "moment_support", "spectral_remainder"]
        notes.append("33 jobs의 selected full3D negative ledger와 14개 exact reduced-screen rank-8 certificate를 서로 다른 입력 tuple로 읽고, 같은 source의 보존된 resolution 비교에 연결한다.")
        sources.append(paths["NATIVE"])
    if identifier in QUOTIENT_NODES or identifier in {"B02", "SQ-NATIVE", "PHY-06"}:
        components += ["two_metric_firas_nuisance_quotient", "conditional_observation_error"]
        extra_gaps += ["nuisance_identifiability", "firas_covariance", "observation_forward_error"]
        notes.append("FIRAS 33 fixed templates의 두 working covariance에서 nuisance quotient와 pointwise Gaussian 차이를 비교한다. 이 template 진단이 해당 노드의 물리 response와 likelihood를 대신하지 않는다.")
        sources += [paths["FIRAS"], paths["OBSERVATION"]]
    if identifier == "X01":
        components = ["verified_source_and_result_identity"]
        sources = list(paths.values()) + [str(R152 / "APPLICATION_SOURCE_LOCK.json"), str(R152 / "DOWNLOAD_PLAN.json")]
        notes = ["C7의 네 result와 source lock에서 동일 source·frame·units·sample ID를 확인하고, R149/R151 근거를 보존한 상태로 새 분석의 입력을 선택한다."]
    if identifier == "X02":
        components = ["primary_source_scope_and_existing_mathematics"]
        extra_gaps = ["novelty_comparator"]
        sources = [str(R152 / "C2.md"), str(R152 / "FIRAS_CORRELATION_SOURCE_RECEIPT.json"), str(R152 / "R5.md")]
        notes = ["FIRAS primary-paper covariance와 matrix moment/common-law 기존 정리의 가정을 명시하고, 실제 source별 응답·식별 변화가 주는 기여를 비교한다."]
    obligations = list(dict.fromkeys(node["remaining_obligations"] + extra_gaps))
    remaining = []
    for key in obligations:
        gap = gaps[key]
        remaining.append({"gap_id": key, "classification": gap["r152_obligation_classes"],
                          "required": gap.get("remaining_input", gap.get("remaining", gap.get("need", "Source-specific scientific validation."))),
                          "gap_path": str(R152 / "INPUT_GAPS.json") + "#/gaps/" + key})
    contribution = ("실제 R152 계산이 이 노드의 지정된 부분 문제를 지원한다. " if relation == "direct" else
                    "R152의 조건부 수학·계산 경로를 이 노드의 후속 source-specific 분석에 적용할 수 있다. " if relation == "prerequisite" else
                    "R149/R151의 실제 결과·입력 계약과 후속 분석을 재사용한다. 이 노드에서 새 R152 관측 분석을 실행한 것으로 세지 않는다. ")
    if components:
        contribution += "연결 범위: " + ", ".join(components) + "."
    return {"r152_relation": relation, "r152_component": components, "r152_contribution": contribution,
            "r152_acceptance_change": False, "r151_next_local_analysis": node["next_local_analysis"],
            "remaining_obligations": obligations, "remaining_input": remaining,
            "next_local_analysis": " ".join(notes + [node["next_local_analysis"]]),
            "r152_result_paths": list(dict.fromkeys(sources)),
            "source_citations": list(dict.fromkeys(node["source_citations"] + sources))}


def _handoff_markdown(mapping, gaps):
    facts = mapping["execution"]["applications"]
    p1, firas, native, observation = (facts[key] for key in ("P1", "FIRAS", "NATIVE", "OBSERVATION"))
    counts = mapping["relation_counts"]
    lines = [
        "# R152 로컬 분석 인수인계", "",
        "R152의 네 actual-data application을 원래 6개 논문 주제, 7개 R67 축, 7개 PHY 경로와 60개 노드에 연결했다. "
        "원래 node object·state·acceptance와 129개 edge는 R78 및 현재 R151 handoff와 의미적으로 동일하다. "
        "새 science acceptance는 0개이며, 아래 관계는 계산 기여의 위치다.", "",
        "## 지금 읽을 결과", "",
        "| 분석 | 실제 산출 | 해석 범위 |", "|---|---|---|",
        f"| P1 | 같은 {p1['sample_count']:,} draws, {p1['threshold_count']} thresholds, pair/triple common-law bounds와 joint-bin history information | apparent working law; physical unknown mass={p1['physical_unknown_mass']:g} |",
        f"| FIRAS | {firas['selected_case_count']} templates × {firas['covariance_context_count']} covariance contexts = {firas['result_count']} nuisance quotient 결과 | nominal-frequency fixed-template 진단; calibrated likelihood 아님 |",
        f"| Native moments | {native['verified_jobs']} source jobs 검증; selected full3D negative {native['selected_negative_jobs']} jobs; selected reduced polynomial feasible {native['reduced_polynomial_feasible']}/{native['selected_rays']} | 저장 tuple에 대한 exact 결과; all-ray·continuum·B3/B4 공동 측도는 별도 |",
        f"| Observation error | pointwise covariance {observation['pointwise_covariance_record_count']} records, mean shift {observation['mean_shift_record_count']} records | 명시한 working Gaussian 법칙의 KL/TV; uniform physical error budget 미해결 |", "",
    ]
    for key in ("P1", "FIRAS", "NATIVE", "OBSERVATION"):
        lines += [f"- {key}: `{facts[key]['result_path']}`"]
    info1, info2 = (p1["joint_threshold_information"][key] for key in ("1", "2"))
    lines += ["", f"P1 joint-bin law의 실제 support는 {info1['original_support_size']}개, 선언한 Cartesian carrier는 {p1['joint_bin_cartesian_size']}개다. "
        f"1차 Markov section과의 KL은 {info1['KL_nats']:.12g} nats, path TV는 {info1['path_total_variation']:.12g}; "
        f"2차 KL은 {info2['KL_nats']:.12g} nats다. 개별 binary threshold의 최대 1차 KL {p1['maximum_binary_first_order_KL_nats']:.12g}와 "
        "같은 정보량으로 읽지 않는다. 더 많은 threshold 정보를 함께 보존하면 유한 apparent history의 의존성이 더 드러난다.", "",
        f"FIRAS의 rank 상태는 `{json.dumps(firas['status_counts'], ensure_ascii=False, sort_keys=True)}`다. "
        "수치 rank policy에서 unresolved인 target을 정확한 물리 alias나 검출로 바꾸지 않는다. "
        f"동일 source/units/response context 안에서 whitening {firas['whitening_preparations']}회와 재사용 {firas['whitening_reuse_count']}회를 기록했다.", "",
        f"FIRAS 행렬: `{firas['matrix_path']}`. 전체 source byte identities와 결과 경로는 `PROGRAM_MAPPING.json`의 `source_documents`와 `execution`에 있다.", "",
        "## 첫 분석: 같은 데이터에서 가정이 바꾸는 결과", "",
        "1. P1의 `rows[].queries`에서 observed/first-order/second-order section을 pairwise/triple completion interval과 함께 비교한다. "
        "`joint_threshold_bins.information`은 열 개 threshold를 함께 보존한 history의 order 1·2·3 정보 손실이다. "
        "같은 draw ID와 weights를 유지하고 apparent readout을 physical Q/F/Π로 바꾸지 않는다.",
        "2. FIRAS의 같은 `job_id` 두 행에서 target status·estimate·retained norm을 비교한다. "
        "43 lag correlation은 원 논문의 estimated covariance 근사이며, calibration/foreground/response qualification이 남는다. "
        "OBSERVATION은 같은 mean에서 covariance를 바꾼 법칙과 같은 covariance에서 고정 template mean을 바꾼 법칙을 구분한다.",
        "3. Native `prior_negative_ledger` 29 jobs와 `selected_rows`의 추가 4 jobs를 합쳐 33-job selected witness coverage를 읽는다. "
        "14개 3D tuple의 negative certificate와 exact EᵀM E 2D tuple의 positive polynomial operator는 다른 입력에 대한 결과다. "
        "근소한 음수의 크기는 roundoff-scale 비교 맥락일 뿐 원인 판정이나 forward-error bound가 아니다.",
        "4. 기존 R149 Gaia·CF4·Commander·radio 분석에서 같은 source/selection의 model sensitivity와 held-out prediction을 비교한다. "
        "새 수학 도구가 actual calibration·cross-covariance·physical anchor를 제공하는 것은 아니다.", "",
        "```bash", "cd /home/cosmosapjw/Dropbox/bianchi/htt_base", "export PYTHONPATH=.:htt:htt/src",
        "export OPENBLAS_NUM_THREADS=1", "export OMP_NUM_THREADS=1", f"HTT_R152_DOC={R152}", f"HTT_R151_DOC={R151}", f"HTT_R149_DOC={R149}",
        "HTT_R152_WORK=$(mktemp -d /home/cosmosapjw/htt-r152-local-analysis.XXXXXX)", "```", "",
        "아래 읽기 명령은 기존 결과에서 두 covariance의 template 진단을 나란히 출력한다.", "", "```bash",
        ".venv/bin/python -B - <<'PY'", "import json", "from pathlib import Path",
        f"doc = Path('{R152}')", "r = json.loads((doc/'C7_APPLICATIONS/FIRAS/FIRAS_IDENTIFIABILITY.json').read_text())",
        "print('job\tmetric\tstatus\tretained_norm\testimate')",
        "for row in sorted(r['results'], key=lambda x: (x['job_id'], x['covariance_model'])):",
        "    print(row['job_id'], row['covariance_model'], row['target']['status'],",
        "          row['retained_norm_fraction'], row['target']['estimate'], sep='\t')", "PY", "```", "",
        "## 보존한 입력으로 선택 재계산", "",
        "결과를 다른 local output에 재생성할 필요가 있을 때 사용한다. 모든 명령은 source lock을 확인하고 기존 출력 디렉터리를 덮어쓰지 않는다. "
        "원래 R151 runroot는 제거되어 있지만 FIELDS 배열은 저장소에 보존되어 있으므로 아래 계산에 native 재실행이나 build는 필요 없다.", "", "```bash",
        ".venv/bin/python -B -m scripts.r152.p1_law_application \\",
        "  --repo-root . --source-lock \"$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json\" \\",
        "  --output-dir \"$HTT_R152_WORK/P1\"", "",
        ".venv/bin/python -B -m scripts.r152.firas_identifiability \\",
        "  --repo-root . --source-lock \"$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json\" \\",
        "  --output-dir \"$HTT_R152_WORK/FIRAS\"", "",
        ".venv/bin/python -B -m scripts.r152.observation_error_application \\",
        "  --repo-root . --source-lock \"$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json\" \\",
        "  --firas-output \"$HTT_R152_WORK/FIRAS\" --output-dir \"$HTT_R152_WORK/OBSERVATION\"", "",
        ".venv/bin/python -B -m scripts.r152.native_moment_application \\",
        "  --repo-root . --source-lock \"$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json\" \\",
        "  --selected-inputs \"$HTT_R152_DOC/THEORY/SELECTED_NATIVE_INPUTS.json\" \\",
        "  --output-dir \"$HTT_R152_WORK/NATIVE\"", "```", "",
        "FIRAS `--case-id JOB_ID`로 source를 좁힐 수 있다. 그 출력은 subset이며 33-job 전체 handoff를 대신하지 않는다. "
        "P1와 native adapter는 미리 고정된 10 thresholds 및 14 rays 범위를 따른다.", "",
        "## 기존 주제별 로컬 분석", "",
        "| 주제 | 다음 실제 비교 | 남은 입력 또는 검증 |", "|---|---|---|",
        "| P1 | common-law completion 폭과 history order별 정보 손실, anchor/selection sensitivity | 같은 selected source의 physical anchor·joint calibration law |",
        "| P2 | Commander/SMICA/full-map/split의 signed residual과 nuisance quotient 비교 | same-release foreground·noise·weight-selection joint null |",
        "| P3 | CF4 같은 object/window의 K-band·method·PV·depth contrast | group/shared calibration covariance, changed CF3 metadata, verified 2M++ conventions |",
        "| P4 | 같은 관측공간에서 endpoint boost와 global-history response의 quotient 비교 | 실제 local/global response columns, radio reselection와 cross-covariance |",
        "| P5 | VIh/VIIh source·resolution·spectral-order 차이와 FIRAS template sensitivity | physical family/IC qualification, Planck operator, held-out confusion/injection, forward-error budget |",
        "| P6 | 복구 Gaia 3,142 source의 frame·AGN·scan split과 CF4 identified combinations | Sachs/Jacobi·position-drift response, source-motion null, same-congruence covariance |", "",
        "R149 `r149_analysis_jobs`의 실제 완료/blocked 상태를 노드마다 그대로 보존했다. "
        "다음 명령은 해당 노드가 사용하는 기존 작업을 먼저 표시한다.", "", "```bash",
        ".venv/bin/python -B -m scripts.r149.program_plan run \\",
        "  --plan \"$HTT_R149_DOC/ANALYSIS_PLAN.json\" --node K03", "```", "",
        "새 model/selection 비교가 정해진 작업에만 `--execute`를 붙인다. 보존 plan의 source/code lock이 다르면 "
        "원래 R149 handoff의 fresh-plan 절차에 따라 새 analysis directory를 지정한다. "
        "Gaia recovered FITS는 `R149.../GAIA_FRAME_INPUT/ICRF3SX_FRAME_INPUT.fits`이며 현재 SHA를 확인했다. "
        "3,142 source와 estimator inputs의 복구를 과거 unavailable historical bytes의 exact replay로 표현하지 않는다.", "",
        "## 추가 입력: 이론·자료·검증을 구분", "",
        "- **개발된 이론/계산:** common-law completion, finite history KL/CMI, nuisance quotient, singular matrix moment extension, "
        "same-atom B3/B4 verifier, supplied-support spectral envelope, conditional observation-error bounds.",
        "- **실제 자료가 필요한 항목:** physical P1 anchor, source-selection/calibration/cross-probe covariance, "
        "validated velocity grid와 conventions, thermal/electron history 등 각 `INPUT_GAPS.json`의 named inputs.",
        "- **model/forward-error 검증:** physical response·null adequacy·optical bridge, native time/angular error, "
        "같은 측도의 B3/B4, 물리 support, uniform spectral/parameter-domain budget. 코드 테스트 통과가 이 조건들을 충족하지 않는다.", "",
        "FIRAS의 43 lag coefficients 회복은 covariance gap을 **부분 해결**했다. "
        "Cij=σiσjQ|i−j|는 원래 43개 bin 순서로 만들고, 출력된 주파수 차이를 반올림하여 Q를 보간하지 않는다. "
        "검증된 두 working metrics를 calibrated cosmological likelihood로 승격하지 않았다.", "",
        "C4 inventory plan의 7 prepared products 중 5개(Pantheon catalog/full/stat covariance, SDSS randoms, Planck SMICA)는 "
        "기존 위치에서 checksum 검증되어 재사용한다. Gaia 3,142행은 이 7개 product 목록과 별도이며 이미 복구되어 있다. "
        "SDSS PV catalog/mocks는 C4에서 verified match가 없고 expected byte size도 미정이다. "
        "catalog의 기존 다른 release를 같은 byte version으로 간주하지 않는다.", "",
        "선택한 분석에 SDSS catalog/mocks가 실제로 필요하면 공식 version과 byte budget을 확인한 뒤 기존 downloader를 사용한다. "
        "아래 두 환경변수는 사용할 저장 위치와 허용 byte 수를 뜻한다. 이 handoff는 다운로드를 실행하지 않았다.", "", "```bash",
        ': "${HTT_DATA_ROOT:?set the selected data location}"', ': "${HTT_DOWNLOAD_MAX_BYTES:?set the verified byte budget}"',
        ".venv/bin/python -B -m scripts.r149.acquire \\",
        "  --sources \"$HTT_R149_DOC/DOWNLOAD_SOURCES.json\" --inventory \"$HTT_R149_DOC/DOWNLOAD_INVENTORY.json\" \\",
        "  --download sdss_pv_catalog --output-root \"$HTT_DATA_ROOT\" --max-bytes \"$HTT_DOWNLOAD_MAX_BYTES\"", "",
        ".venv/bin/python -B -m scripts.r149.acquire \\",
        "  --sources \"$HTT_R149_DOC/DOWNLOAD_SOURCES.json\" --inventory \"$HTT_R149_DOC/DOWNLOAD_INVENTORY.json\" \\",
        "  --download sdss_pv_mocks --output-root \"$HTT_DATA_ROOT\" --max-bytes \"$HTT_DOWNLOAD_MAX_BYTES\"", "```", "",
        "공식 source URL·checksum·expected size와 current verification은 `INPUT_GAPS.json`의 `prepared_downloads`에 있다. "
        "CF3 metadata/changed VOT의 semantic version 검토, 2M++ velocity-grid binding, Gaia source-specific null은 각 원래 의무를 유지한다. "
        "Shared sources와 unknown covariance block을 독립 자료로 계산하지 않는다.", "",
        "## 60개 노드의 적용 위치", "",
        f"관계 수: direct {counts.get('direct', 0)}, prerequisite {counts.get('prerequisite', 0)}, inherited {counts.get('inherited', 0)}. "
        "direct는 해당 노드의 명시된 부분 계산에 실제 R152 결과가 있다는 뜻이며 원래 acceptance 판정이 아니다. "
        "각 노드의 canonical objective·acceptance·inbound edges·R149 jobs·remaining_input·next_local_analysis는 `PROGRAM_MAPPING.json`에 있다.", "",
        "| ID | 주제 | canonical state | R152 관계 |", "|---|---|---|---|",
    ]
    for node in mapping["nodes"]:
        lines.append(f"| {node['id']} | {node['paper']} | {node['canonical_state']} | {node['r152_relation']} |")
    lines += ["", "R67 A1–A7와 PHY-01–07은 다른 분류다. 6×7의 새 격자를 만들지 않았다. "
              "기존 수학적 정리와 실제 source별 응용의 기여를 구분하고, 미해결 입력이 있는 노드는 현재 canonical state를 유지한다.", ""]
    return "\n".join(lines)


def build(repo_root):
    """Read and validate all sources, returning mapping/gaps without any writes."""
    root = Path(repo_root).resolve()
    sources = Sources(root)
    prior = sources.read(R151 / "PROGRAM_MAPPING.json")
    prior_gaps = sources.read(R151 / "INPUT_GAPS.json")
    dag = sources.read(DAG)
    _canonical_graph(prior, dag)
    source_lock = sources.read(R152 / "SOURCE_LOCK.json")
    application_lock = sources.read(R152 / "APPLICATION_SOURCE_LOCK.json")
    for path in ("C2.md", "C3.md", "C4.md", "R5.md", "MOMENT_API_CONTRACT.md", "IDENTIFIABILITY_API_CONTRACT.json"):
        sources.identity(R152 / path)
    facts, paths, replay = _applications(sources, source_lock, application_lock)
    gaps = _input_gaps(sources, prior_gaps, facts, paths)
    mapping = copy.deepcopy(prior)
    mapping["schema"] = "htt.r152.science_program_mapping.1"
    mapping.pop("generated_utc", None)
    mapping["scope"] = "Source-bound R152 computational contributions to unchanged original science nodes; no automatic physical acceptance."
    mapping["r151_execution"] = copy.deepcopy(prior["execution"])
    mapping["execution"] = {"status": "four_required_actual_applications_consumed", "applications": facts,
                            "replay": replay, "new_native_jobs": 0, "new_science_acceptances": 0}
    mapping["relation_definitions"] = {
        "direct": "Actual R152 output supports a specifically scoped subproblem of this node; canonical acceptance is unchanged.",
        "prerequisite": "R152 supplies mathematics or a conditional computational route; the node-specific physical/data validation remains.",
        "inherited": "Existing R149/R151 evidence and local-analysis contract reused; no new R152 analysis claimed for this node.",
    }
    for node in mapping["nodes"]:
        node.update(_node_addition(node, gaps["gaps"], paths))
    mapping["directly_supported_nodes"] = [node["id"] for node in mapping["nodes"] if node["r152_relation"] == "direct"]
    mapping["prerequisite_supported_nodes"] = [node["id"] for node in mapping["nodes"] if node["r152_relation"] == "prerequisite"]
    mapping["relation_counts"] = dict(Counter(node["r152_relation"] for node in mapping["nodes"]))
    mapping["input_gaps_path"] = str(R152 / "INPUT_GAPS.json")
    mapping["r151_source_documents"] = copy.deepcopy(prior["source_documents"])
    mapping["source_documents"] = copy.deepcopy(sources.receipts)
    mapping["canonical_preservation"] = {
        "node_count": 60, "edge_count": 129, "canonical_node_semantic_identity": True, "canonical_states_unchanged": True,
        "canonical_acceptances_unchanged": True, "canonical_edges_and_order_unchanged": True,
        "canonical_nodes_semantic_sha256": _canonical_sha(dag["nodes"]), "edges_semantic_sha256": _canonical_sha(dag["edges"]),
        "state_counts": dict(Counter(node["state"] for node in dag["nodes"])), "new_acceptances": 0,
    }
    _canonical_graph(mapping, dag)
    for before, after in zip(prior["nodes"], mapping["nodes"]):
        _require(before["id"] == after["id"] and before["r149_analysis_jobs"] == after["r149_analysis_jobs"],
                 "R149 node-job relation changed")
    gaps["source_documents"] = copy.deepcopy(sources.receipts)
    return mapping, gaps


def run(repo_root, output_dir):
    """Write three handoff files from complete canonical C7 results.

    Historical inputs are read-only. ``output_dir`` may be an existing directory
    only if none of the three output filenames exists. Missing/mismatched source
    or incomplete application results fail before directory creation.
    """
    out = Path(output_dir).resolve()
    for name in OUTPUT_NAMES:
        if (out / name).exists():
            raise FileExistsError("handoff refuses to overwrite: " + str(out / name))
    mapping, gaps = build(repo_root)
    rendered = {
        "PROGRAM_MAPPING.json": json.dumps(mapping, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        "INPUT_GAPS.json": json.dumps(gaps, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        "LOCAL_ANALYSIS_HANDOFF.md": _handoff_markdown(mapping, gaps),
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, text in rendered.items():
        with (out / name).open("x", encoding="utf-8") as stream:
            stream.write(text)
    return {"schema": "htt.r152.program_handoff_result.1", "node_count": 60, "edge_count": 129,
            "relation_counts": mapping["relation_counts"], "new_science_acceptances": 0,
            "canonical_semantics_preserved": True,
            "outputs": [{"path": str(out / name), "sha256": _sha(out / name), "bytes": (out / name).stat().st_size} for name in OUTPUT_NAMES]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    print(json.dumps(run(args.repo_root, args.output_dir), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
