"""Build the R151 science-program overlay from verified, unchanged authorities.

Reads canonical R78/R149/R150 inputs and one explicit completed or incomplete
R151 aggregate. Writes only three new files inside the fixed R151 document root.
It does not execute native jobs, transfer data, promote scientific acceptances,
change old evidence, or overwrite an earlier handoff.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shlex


BASE = Path("docs/research_program/observational_publication_20261015")
R149 = BASE / "R149_SCIENCE_COMPLETION_BRIDGE_20261130"
R150 = BASE / "R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130"
R151 = BASE / "R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130"
DAG = BASE / "R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"
PUBLICATION = BASE / "PUBLICATION_DAG.json"
DAG_SHA = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"
ORIGINAL42_SHA = "e3264e105cabf78ddac37addc36cacc3cfa05ee942e33e54b431b22e3e87de0d"
LOCKED_REUSE = {
    str(R150 / "PROGRAM_MAPPING.json"): "2b0cb706f9ef9c9f90284603b1c20a1f789b2375cc2199a2116b65ddf80f991b",
    str(R149 / "DOWNLOAD_SOURCES.json"): "914817aeccfbcc5472d5b19e86e3abf4ab6a3dd98c5ccf8ef877be6110da6c4c",
    str(R149 / "DOWNLOAD_INVENTORY.json"): "7873a34522ab80742552dd152409435d5cea24f11f6bd40f55ae4480bbac9599",
    str(R150 / "ADDITIONAL_INPUTS.json"): "1a4d197ad9193598691d3c6ffcb31e589bdbdc331ab7b21e3352a9a4c1aee5a0",
}
DIRECT = {
    "X01": ("provenance", "같은 source/geometry/observer의 고차 모멘트, 관측 응답과 실제 실행의 identity를 연결한다."),
    "X02": ("literature", "기존 temperature-transform/편광 모멘트 방법과 Bianchi 응용의 새 계산을 구별한다."),
    "V03": ("history_response", "REC·REI·후기 이온화 이력의 주파수별 signed 응답을 endpoint-only boost와 비교할 입력으로 제공한다."),
    "B02": ("native_spectral_transfer", "VIh/VIIh native photon transfer에 직접 M0…M6와 같은 HFI 응답을 연결한다."),
    "SQ-FRAME": ("frame_moments", "모든 차수의 Doppler binomial shift와 화면 congruence, 고정된 instrument reference를 제공한다."),
    "SQ-PHOTON-FLUX": ("photon_spectral_moments", "직접 수송한 signed photon log moments와 B3/B4를 함께 보존한다. total-matter flux는 별도 입력이다."),
    "SQ-NATIVE": ("native_consumer", "BASS의 고정 기하·충돌 schedule에 REC/REI source를 적용하는 소비자 코드를 확장했다."),
    "PHY-02": ("photon_moment_consistency", "같은 프레임의 photon moments와 realizability 진단을 normal-frame 제약 검토에 공급한다."),
    "PHY-06": ("geometry_source_spectral_response", "같은 기하에서 source history·관측자·분광 차수 응답을 비교하는 재현 가능한 배열을 공급한다."),
}
PREREQUISITE = {
    "S01", "L01", "L02", "V01", "V02", "V04", "B01", "B03", "B04", "B05",
    "K01", "K04", "SQ-LIE-FLUX", "SQ-OPTICAL", "PHY-03", "PHY-04", "PHY-05",
}
ADDED_GAPS = {
    "X02": ["novelty_comparator"],
    "V03": ["spectral_remainder", "thermal_redistribution", "late_history"],
    "B02": ["spectral_remainder", "native_resolution", "native_realizability", "planck_operator"],
    "SQ-FRAME": ["normal_multifluid"],
    "SQ-PHOTON-FLUX": ["spectral_remainder", "thermal_redistribution", "normal_multifluid"],
    "SQ-NATIVE": ["native_resolution", "native_realizability", "thermal_redistribution"],
    "PHY-02": ["native_realizability", "normal_multifluid", "spectral_remainder"],
    "PHY-06": ["spectral_remainder", "native_resolution", "late_history", "optical_drift"],
    "L01": ["spectral_remainder", "planck_operator"],
    "L02": ["firas_covariance", "planck_operator"],
    "B03": ["planck_operator", "cmb_null"],
    "B04": ["planck_operator", "cmb_null"],
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def _relative(path, root):
    return str(Path(path).resolve().relative_to(Path(root).resolve()))


def source_record(root, relative):
    path = root / relative
    return {"path": str(relative), "sha256": sha(path), "bytes": path.stat().st_size}


def validate_authority(dag, publication, previous):
    """Validate exact populations and preserved scientific strings, not truth."""
    nodes = dag["nodes"]
    ids = [n["id"] for n in nodes]
    old = {n["id"]: n for n in previous["nodes"]}
    if len(ids) != 60 or len(set(ids)) != 60 or set(ids) != set(old) or len(dag["edges"]) != 129:
        raise ValueError("canonical 60-node/129-edge population changed")
    if len(publication["nodes"]) != 42:
        raise ValueError("original science-node population changed")
    payload = hashlib.sha256(json.dumps(publication["nodes"], sort_keys=True).encode()).hexdigest()
    if payload != ORIGINAL42_SHA or dag["original_42_payload_sha256"] != ORIGINAL42_SHA:
        raise ValueError("original42 scientific payload changed")
    for node in nodes:
        prior = old[node["id"]]
        for source_key, preserved_key in (("state", "canonical_state"),
                                           ("objective", "canonical_objective"),
                                           ("acceptance", "canonical_acceptance")):
            if prior[preserved_key] != node[source_key]:
                raise ValueError(f"R150 canonical {source_key} mismatch: {node['id']}")
    if previous["edges"] != dag["edges"]:
        raise ValueError("R150 edge payload differs from canonical DAG")
    if not set(DIRECT).isdisjoint(PREREQUISITE) or not set(DIRECT).union(PREREQUISITE) <= set(ids):
        raise ValueError("R151 relation catalogue has invalid IDs")
    return old


def execution_snapshot(root, aggregate_path, plan):
    """Consume the aggregator's verified receipt; do not infer runs from PLAN."""
    aggregate = read_json(aggregate_path)
    if aggregate.get("schema") != "htt.r151.campaign_aggregate.1":
        raise ValueError("unexpected aggregate schema")
    ids = {j["id"] for j in plan["jobs"]}
    if len(ids) != len(plan["jobs"]) or len(ids) != 33:
        raise ValueError("R151 fixed experiment must contain 33 distinct planned jobs")
    planned, completed = aggregate.get("planned_jobs"), aggregate.get("completed_jobs")
    if type(planned) is not int or type(completed) is not int or planned != len(ids) or not 0 <= completed <= planned:
        raise ValueError("aggregate counts do not match the fixed plan")
    provenance = aggregate.get("selected_provenance", [])
    chosen = [r["id"] for r in provenance]
    if len(chosen) != completed or len(set(chosen)) != completed or not set(chosen) <= ids:
        raise ValueError("aggregate selected provenance and completed count disagree")
    states = aggregate.get("attempt_states", [])
    state_ids = [row["id"] for row in states]
    if len(set(state_ids)) != len(ids) or set(state_ids) != ids:
        raise ValueError("aggregate does not account for every planned job")
    plan_sha = sha(root / R151 / "PLAN.json")
    if aggregate.get("plan_sha256") is not None and aggregate["plan_sha256"] != plan_sha:
        raise ValueError("aggregate is bound to a different PLAN")
    status = aggregate.get("status")
    if status not in ("complete", "incomplete") or (status == "complete") != (completed == planned):
        raise ValueError("aggregate status disagrees with its verified count")
    return {
        "aggregate": source_record(root, _relative(aggregate_path, root)),
        "status": status, "planned_jobs": planned, "completed_jobs": completed,
        "not_completed_jobs": planned - completed,
        "plan_sha256": plan_sha,
        "groups": dict(Counter(j["group"] for j in plan["jobs"])),
        "attempt_states": states,
        "selected_provenance": provenance,
        "claim": "Counts come from the explicit aggregate of validated attempts; no science acceptance is inferred.",
        "portable_inputs": ["RUN.json", "NATIVE.json", "FIELDS.npz", "ANALYSIS.json",
                            "OBSERVABLES.npz", "PARITY.json", "FIRAS.json", "FIRAS.npz"],
        "portable_results_pattern": str(R151 / "RESULTS/{job_id}/attempt_{index:04d}"),
        "aggregation_cli": ".venv/bin/python -m scripts.r151.aggregate --plan \"$HTT_R151_DOC/PLAN.json\" --results-root \"$HTT_R151_DOC/RESULTS\" --output-dir \"$HTT_R151_REPORT\" --require-complete",
        "native_cli": ".venv/bin/python -m scripts.r151.campaign [--execute] [--group GROUP] [--job ID] [--retry]",
        "native_dry_run_requires_binary": True,
        "aggregate_outputs": ["AGGREGATE.json", "JOB_SUMMARY.csv", "SPECTRAL_SUMMARY.csv",
                              "COMPARISONS.csv", "REPORT.md"],
    }


def _historical_file_availability(records):
    out = []
    for old in records:
        entry = deepcopy(old)
        path = Path(old["path"])
        exists = path.is_file()
        size = path.stat().st_size if exists else None
        entry["r151_presence_check"] = {
            "present": exists, "bytes": size,
            "size_matches_historical_receipt": exists and size == old["bytes"],
            "full_hash_recomputed": False,
            "identity_evidence": "R149 full-checksum receipt reused; current check is existence/size only",
        }
        out.append(entry)
    return out


def input_gaps(root, previous, execution):
    sources = read_json(root / R149 / "DOWNLOAD_SOURCES.json")
    old_additional = read_json(root / R150 / "ADDITIONAL_INPUTS.json")
    references = {r["id"]: r for r in sources["source_references"]}
    r151_literature = read_json(root / R151 / "PRIMARY_SOURCES.json")
    latest_references = {r["id"]: r for r in r151_literature["sources"]}
    gaps = deepcopy(previous["obligations"])
    gaps["spectral_remainder"] = {
        "kind": ["numerical", "theory"],
        "resolved_programming": "직접 M0…M6, exact binomial recentering/frame map, stable order2/4/6 reconstruction, conditional support-free order2 bound 구현",
        "remaining": "각 actual job의 time/angular 오차, signed moment/Gram defects, positive-measure premise와 필요한 고차 remainder. C8_PAIRED_ORDER는 source 응답 자체의 차수 민감도를, C8_REALIZABILITY는 저장된 finite-float moments의 정확한 polynomial witness를 제공한다. 어느 쪽도 연속체 오차상한을 대신하지 않는다.",
        "next_local_analysis": "같은 geometry/source/observer의 raw·centered order2/4/6 채널장을 비교하고 source-paired response의 해상도 차이를 별도로 계산한다.",
        "source_paths": [str(R151 / "R5_DERIVATION.md"), str(R151 / "R9_IMPLEMENTATION_PLAN.md"),
                         execution["aggregate"]["path"]],
    }
    gaps["native_realizability"] = {
        "kind": ["numerical", "theory"],
        "remaining": "SDIRK2 및 유한 angular projection의 고차 모멘트 realizability; finite Gram PSD 검사만으로 전체 양의 측도를 증명할 수 없다.",
        "next_local_analysis": "음의 even moment와 block Gram 고유값을 보존하고 source·각도·시간 해상도에 따른 변화를 평가한다. 음의 C6를 clip해 양의 측도 경계에 넣지 않는다.",
        "source_paths": [str(R151 / "R5_DERIVATION.md"), execution["aggregate"]["path"]],
    }
    gaps["thermal_redistribution"] = {
        "kind": ["physical_input", "theory", "implementation"],
        "resolved_scope": "현재 native application의 cold elastic Thomson finite-moment subsystem",
        "remaining": "전자 온도와 분포·hot-electron history, microscopic recoil/thermal Compton frequency redistribution과 그 편광·에너지 보존 coupling",
        "distinction": "기하·bulk momentum recoil이 포함된 native 배경과 스펙트럼의 microscopic Compton recoil은 같은 모형 항이 아니다.",
        "next_local_analysis": "먼저 Te(z), 적절한 electron distribution과 validity regime를 지정하고 thermal contribution의 규모를 비교한 뒤 별도의 에너지-교환 연산자를 개발한다.",
        "primary_sources": [latest_references[k] for k in ("PitrouStebbins2014", "ChlubaEtAl2026", "CosmoThermDocs") if k in latest_references],
    }
    gaps["firas_covariance"] = {
        "kind": ["observational_input", "statistical_model"],
        "available": "공식 FIRAS 43-row monopole spectrum, residual, diagonal sigma와 Galactic template",
        "remaining": "전체 calibrated frequency covariance, 실제 spectral response 및 calibration/foreground nuisance의 공동 법칙",
        "next_local_analysis": "명시적인 reference-temperature·gray·Galaxy nuisance를 같은 frequency/단위로 비교하고 diagonal-only 점수의 조건부 범위를 유지한다. 반복된 channel을 독립 data로 합산하지 않는다.",
        "primary_urls": ["https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_spect.html",
                         "https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_get.html"],
        "source_paths": [str(R151 / "OBSERVATIONAL_INPUTS/FIRAS_RECEIPT.json")],
    }
    gaps["novelty_comparator"] = {
        "kind": ["scientific_interpretation", "analysis"],
        "remaining": "기존 temperature-transform/편광 hierarchy와 대비한 source-specific Bianchi 예측·수렴·관측 relevance",
        "next_local_analysis": "동일 source와 관측 연산자에서 geometry별 REC/REI·late-tail 응답과 held-out 예측을 비교한다. 모멘트 hierarchy 자체를 새 발명으로 주장하지 않는다.",
        "primary_sources": list(latest_references.values()),
    }
    gaps["late_history"]["new_r151_support"] = "PLAN의 paired_tail 그룹이 동일 수치 설정에서 he25/he30/he35 조건부 이력 응답을 분리한다. 실제 완료·수치는 aggregate를 따른다."
    gaps["late_history"]["primary_urls"] = [
        "https://esdcdoi.esac.esa.int/doi/html/data/astronomy/hst/13013.html",
        "https://arxiv.org/abs/1808.05247",
    ]
    gaps["late_history"]["input_rule"] = "HeII Ly-alpha effective optical depth는 IGM density/temperature/UV-background forward model 없이 평균 xe 또는 Thomson optical depth로 대체할 수 없다."
    gaps["native_resolution"]["new_r151_support"] = "각 PLAN job은 native hierarchy와 독립 spectral replay angle을 구분하며 33개 중 실제 완료 수와 비교 결과는 aggregate에서 읽는다. 기존 temperature-grid mixture의 오차는 직접모멘트 경로를 대신하지 않는다."
    gaps["planck_operator"]["new_r151_support"] = "같은 실제 PR3 HFI common-channel response에 raw·centered order2/4/6를 적용하는 코드는 준비되어 있고 actual execution은 aggregate로 확인한다."
    gaps["planck_operator"]["primary_urls"] = [
        "https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/HFI_RIMO_R3.00.fits",
        references["planck_maps"]["url"], references["planck_mc"]["url"],
    ]
    gaps["cmb_null"]["primary_urls"] = [references[k]["url"] for k in ("planck_mc", "planck_ffp10", "planck_pr4")]
    gaps["cf4_selection"]["primary_urls"] = [references[k]["url"] for k in ("cf4_paper", "cf4_cds", "cf4_current_edd", "sdss_pv", "pantheon")]
    gaps["gaia_source"]["primary_urls"] = [references[k]["url"] for k in ("gaia_crf3", "gaia_astrometry", "gaia_tap", "gaia_model")]
    gaps["radio_selection"]["primary_urls"] = [references[k]["url"] for k in ("nvss", "nvss_cds")]
    hfi = deepcopy(previous["data_acquisition"]["r150_new_acquisition"])
    hfi["receipt"] = str(R150 / "OBSERVATIONAL_INPUTS/HFI_RIMO_RECEIPT.json")
    hfi["availability_in_r151"] = "R150 official-source receipt and file reused; no new transfer claimed"
    firas_path = root / R151 / "OBSERVATIONAL_INPUTS/FIRAS_RECEIPT.json"
    firas = read_json(firas_path)
    firas["receipt"] = source_record(root, R151 / "OBSERVATIONAL_INPUTS/FIRAS_RECEIPT.json")
    firas["availability_in_r151"] = "actual acquired source receipt; supersedes earlier optional not-downloaded note"
    downloads = []
    for source in sources["sources"]:
        row = deepcopy(source)
        # These remain preparation commands. No network transfer is performed.
        row["r151_preparation_cli"] = (
            '.venv/bin/python -m scripts.r149.acquire --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" '
            '--inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --plan'
        )
        row["r151_selected_download_cli_template"] = (
            '.venv/bin/python -m scripts.r149.acquire --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" '
            '--inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --download ' + shlex.quote(source["id"])
            + ' --output-root "$HTT_DATA_ROOT" --max-bytes "$HTT_DOWNLOAD_MAX_BYTES"'
        )
        row["command_state"] = "prepared_not_executed_by_handoff; output root and measured byte budget must be selected"
        downloads.append(row)
    return {
        "schema": "htt.r151.input_gaps.1", "scope": "available programming and actual reused data are separated from remaining physical/data inputs",
        "canonical_acceptances_changed": 0,
        "available_small_sources": [hfi, firas],
        "historical_large_inputs": _historical_file_availability(previous["data_acquisition"]["verified_existing_in_r149"]),
        "prepared_downloads": downloads,
        "gaia_queries_not_submitted": deepcopy(sources["queries_not_submitted"]),
        "cf3_changed_or_missing": deepcopy(previous["data_acquisition"]["cf4_overlap_changed_or_missing"]),
        "twompp": deepcopy(previous["data_acquisition"]["twompp"]),
        "helium_metadata": [r for r in old_additional["specific_remaining"] if r["id"] == "helium_low_z_source_constraints"],
        "legacy_mixture_route": {"state": "its64/128bin spread remains a historical numerical limitation", "r151_action": "bypass its temperature resampling for the direct M0..M6 application; do not relabel old mixture as converged"},
        "gaps": gaps,
        "network_transfers_by_this_handoff": 0,
        "authorization_note": "Commands document selective data acquisition; this builder requests no new approval and starts no transfer. Existing session authorization governs later execution.",
    }


def program_mapping(dag, publication, previous, execution, gap_document, sources):
    old = validate_authority(dag, publication, previous)
    rows = []
    for source_node in dag["nodes"]:
        node_id = source_node["id"]
        prior = old[node_id]
        if node_id in DIRECT:
            relation = "direct_support_within_scope"
            component, contribution = DIRECT[node_id]
            next_action = (
                "먼저 같은 source/observer의 actual aggregate와 portable arrays를 읽고, raw·centered 차수 및 paired source 응답을 수치 해상도별로 비교한다. "
                + prior["next_local_analysis"]
            )
        elif node_id in PREREQUISITE:
            relation, component = "prerequisite_support", "spectral_and_frame_inputs"
            contribution = "직접 수송한 고차 photon moments와 관측 응답을 후속 추론의 입력으로 제공한다. 해당 노드의 전체 관측 법칙이나 acceptance는 별도다."
            next_action = prior["next_local_analysis"]
        else:
            relation, component = "existing_evidence_reused", None
            contribution = "기존 R149/R150 source-bound 결과와 node별 분석 계약을 재사용한다. R151에서 이 노드의 새 데이터 분석을 실행했다고 주장하지 않는다."
            next_action = prior["next_local_analysis"]
        obligations = list(dict.fromkeys([*prior.get("remaining_obligations", []), *ADDED_GAPS.get(node_id, [])]))
        if not set(obligations) <= set(gap_document["gaps"]):
            raise ValueError(f"undefined input obligation for {node_id}")
        citations = [str(DAG), str(R150 / "PROGRAM_MAPPING.json")]
        citations.extend(source_node.get("existing_evidence", []))
        if relation != "existing_evidence_reused":
            citations.extend([str(R151 / "R5_DERIVATION.md"), str(R151 / "PLAN.json"), execution["aggregate"]["path"]])
        if node_id == "X02":
            citations.append(str(R151 / "PRIMARY_SOURCES.json"))
        rows.append({
            "id": node_id, "paper": source_node["paper"], "node_class": prior["node_class"],
            "title": prior["title"], "canonical_node": deepcopy(source_node),
            "canonical_state": source_node["state"], "canonical_objective": source_node["objective"],
            "canonical_acceptance": source_node["acceptance"],
            "all_inbound_edges": [e for e in dag["edges"] if e["to"] == node_id],
            "r151_relation": relation, "r151_component": component,
            "r151_contribution": contribution, "r151_acceptance_change": False,
            "remaining_obligations": obligations, "next_local_analysis": next_action,
            "r149_analysis_jobs": deepcopy(prior.get("r149_analysis_jobs", [])),
            "r150_relation_reused": prior["r150_relation"],
            "source_citations": list(dict.fromkeys(citations)),
        })
    return {
        "schema": "htt.r151.science_program_handoff.1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "date_kst": "2026-11-30",
        "scope": "BASS/REC/REI application to htt_base direct higher-moment spectral observables; 60-node explanatory overlay",
        "canonical_dag": {"path": str(DAG), "sha256": DAG_SHA,
            "original_42_payload_sha256": ORIGINAL42_SHA, "node_count": 60, "edge_count": 129,
            "new_node_acceptances": 0, "original_state_counts": dict(Counter(n["state"] for n in dag["nodes"])),
            "authority_note": "All original scientific states and acceptances remain unchanged. Current user/R101 authorization permits native development despite historical operational wording."},
        "classification": {"papers": deepcopy(publication["papers"]),
            "R67_axes": deepcopy(dag["seven_R67_research_axes"]),
            "PHY_routes": deepcopy(dag["seven_R77_PHY_combinations"]),
            "note": "6 paper themes, 7 R67 axes and7 PHY routes are distinct classifications; no6x7 grid is invented."},
        "directly_supported_nodes": sorted(DIRECT),
        "prerequisite_supported_nodes": sorted(PREREQUISITE),
        "relation_counts": dict(Counter(row["r151_relation"] for row in rows)),
        "execution": execution,
        "source_documents": sources,
        "input_gaps_path": str(R151 / "INPUT_GAPS.json"),
        "nodes": rows, "edges": deepcopy(dag["edges"]),
    }


def handoff_markdown(mapping, gaps):
    execution = mapping["execution"]
    lines = [
        "# R151 — 고차 photon moments와 60개 과학 노드의 로컬 분석 인수인계", "",
        f"현재 handoff가 읽은 실제 aggregate는 **{execution['completed_jobs']}/{execution['planned_jobs']} completed**, "
        f"**{execution['not_completed_jobs']} not completed**이며 상태는 `{execution['status']}`다. "
        "이 수는 PLAN의 예정 수를 완료 수로 간주한 값이 아니다. 각 attempt의 결과·source identity를 검증한 aggregate를 읽었다.", "",
        f"근거: `{execution['aggregate']['path']}`; SHA256 `{execution['aggregate']['sha256']}`.", "",
        "## 이번에 사용할 계산과 남은 물리", "",
        "BASS의 고정된 기하·충돌 schedule에 geometry-matched REC 이력과 명시적인 REI intervention을 적용하여 "
        "B3/B4와 직접 M0…M6를 얻는 consumer, exact binomial frame/center map, 안정적인 raw·centered order2/4/6 평가를 구현했다. "
        "Temperature-grid remapping의 분산을 새 모멘트로 가져오지 않는다. cold elastic Thomson 모형에서의 유한 모멘트 부분계는 정확히 닫히지만 "
        "주파수 스펙트럼은 여전히 유한 Taylor 근사다. 실제 실행·parity·수렴 수치는 위 aggregate와 각 `RUN.json`을 따른다.", "",
        "전자 열분포·Te(z), thermal Compton 및 microscopic electron-recoil frequency redistribution은 별도의 물리 입력과 연산자다. "
        "native 배경의 bulk momentum recoil과 이 분광 에너지 교환을 같은 효과로 취급하지 않는다. "
        "SDIRK2/유한 angular projection의 signed even moments·Gram defects를 보존하고, 양의 측도 조건이 없는 경우 조건부 remainder bound를 물리 인증으로 사용하지 않는다. "
        "Intensity 중심화로 C1_I가 사라져도 C1_Q/U는 남는다.", "",
        f"유도와 코드 계약: `{R151 / 'R5_DERIVATION.md'}`, `{R151 / 'R9_IMPLEMENTATION_PLAN.md'}`, "
        "`htt/obsstat/spectral_moments.py`. 기존 모멘트 원리는 "
        "[Pitrou–Stebbins](https://arxiv.org/abs/1402.0968v2) 등에서 재사용했으며 source-specific Bianchi 응용의 결과를 별도로 평가한다.", "",
        "## 첫 작업: portable 결과 분석", "",
        "```bash", "cd /home/cosmosapjw/Dropbox/bianchi/htt_base",
        "export PYTHONPATH=.:htt:htt/src", "export OPENBLAS_NUM_THREADS=1", "export OMP_NUM_THREADS=1",
        f"HTT_R151_DOC={R151}", f"HTT_R149_DOC={R149}",
        'HTT_R151_WORK=$(mktemp -d /home/cosmosapjw/htt-r151-local-analysis.XXXXXX)',
        'HTT_R151_REPORT="$HTT_R151_WORK/report"',
        '.venv/bin/python -m scripts.r151.aggregate --plan "$HTT_R151_DOC/PLAN.json" \\',
        '  --results-root "$HTT_R151_DOC/RESULTS" --output-dir "$HTT_R151_REPORT" --require-complete',
        "```", "",
        "위 명령은 보존된 결과를 집계하며 native binary나 network를 필요로 하지 않는다. "
        "`AGGREGATE.json`, `JOB_SUMMARY.csv`, `SPECTRAL_SUMMARY.csv`, `COMPARISONS.csv`, `REPORT.md`를 읽는다. "
        "모든 job 완료가 요구되지 않는 중간 분석에서는 `--require-complete`를 생략하고 missing/failed 상태를 보존한다. "
        "출력 파일이 이미 있는 디렉터리를 덮어쓰지 않는다.", "",
        "각 `RESULTS/<job_id>/attempt_<index>/`의 `FIELDS.npz`는 raw native arrays, `OBSERVABLES.npz`는 파생 관측량이다. "
        "`ANALYSIS.json`, `PARITY.json`, `FIRAS.json`, `RUN.json`으로 단위·source·frame·실행 의미를 확인한다. "
        "새 분석에서 raw carrier와 파생 배열 이름을 바꾸거나 eigenvalue를 clip하지 않는다.", "",
        "분석 순서는 (1) 같은 설정의 REC/REI arm 차이, (2) 같은 source의 time/angular·독립 spectral-angle 차이, "
        "(3) raw/centered와 order2/4/6 차이, (4) paired late-tail 차이, (5) 실제 instrument/background nuisance 비교다. "
        "전체 장의 해상도 차이를 작은 paired response의 오차상한으로 그대로 대체하지 않는다. FLRW 영 근처에서는 절대오차를 사용한다.", "",
        "저장된 native moments에서 주파수·HFI·FIRAS 관측량을 다시 계산할 때는 다음 명령을 쓴다. "
        "native build 없이 입력 receipt와 배열 checksum을 확인하고 새 결과를 별도 디렉터리에 저장한다.", "",
        "```bash", '.venv/bin/python -m scripts.r151.reanalyse \\',
        '  --job VIh_actual_he30_s2048_l12_spec12_harmonic \\',
        '  --output "$HTT_R151_WORK/reanalysis"', "```", "",
        "동일 배열로 차수 공유 최적화를 다시 측정하려면 아래를 쓴다. 이 benchmark는 native solver 전체 속도를 측정하지 않는다.", "",
        "```bash", '.venv/bin/python -m scripts.r151.benchmark_spectral_moments \\',
        '  --input-npz "$HTT_R151_DOC/RESULTS/JOB_ID/attempt_0000/OBSERVABLES.npz" \\',
        '  --key moments_IQU --output "$HTT_R151_REPORT/PREFIX_BENCHMARK.json"', "```", "",
        "`JOB_ID`는 실제 PLAN/aggregate ID로 선택한다. `moments_IQU`가 해당 파일의 배열 목록에 있는지 먼저 확인하고 "
        "다른 schema의 배열을 shape만 맞춰 사용하지 않는다.", "",
        "## native 재실행과 복원", "",
        "수치 비교가 새로운 필요를 드러낸 경우에만 동일 source lock에 묶인 native job을 선택한다. "
        "`campaign`은 default dry run도 binary/build receipt를 검증한다. C10 cleanup 뒤에는 해당 C10 backup/restore receipt에 명시된 "
        "R151 실행 bundle을 먼저 복원하고 source lock을 맞춘다. 이 handoff는 아직 확인되지 않은 restore 명령을 만들어내지 않는다.", "",
        "```bash", ".venv/bin/python -m scripts.r151.campaign --group paired_source",
        ".venv/bin/python -m scripts.r151.campaign --execute --group paired_source --job JOB_ID", "```", "",
        "그룹은 `main`, `refine`, `paired_source`, `paired_tail`, `spectral_angle`, `ray_reference`, `all`이다. "
        "`--retry`는 원인을 해소한 실패 attempt 재실행에 사용한다. 성공한 과거 attempt를 덮어쓰거나 마지막 폴더 이름만으로 성공을 선택하지 않는다.", "",
        "## 여섯 대주제", "",
        "| 주제 | 이번 입력의 역할 | 다음 로컬 분석 |", "|---|---|---|",
        "| P1: signed five-variable inference | source/frame-qualified photon 입력을 제공한다. selected sample의 physical anchor를 자동 생성하지 않는다. | R149의2048 coupled draws·weights·unknown mass를 유지하고 anchor/selection에 따른 identified interval을 비교한다. |",
        "| P2: common-sky low-ell morphology | HFI common-channel에서 고차 분광 재구성과 signed sky를 제공한다. | Commander/SMICA/HM/OE와 같은 연산자에서 foreground/noise/processing model을 비교하고 joint null을 구성한다. |",
        "| P3: CF4 directional expansion | 원래 calibration/PV/selection 분석의 frame·source 의무를 재사용한다. | 같은 selected object/window에서 calibration, PV covariance, depth response를 비교하고 CF3 version/2M++ 입력을 해결한다. |",
        "| P4: local boost/global tilt | source-history별 분광 응답과 exact frame moment map을 제공한다. | endpoint boost와 history response에 동일 nuisance projection을 적용하고 radio의 실제 reselection/cross covariance를 연결한다. |",
        "| P5: Bianchi family identification | VIh/VIIh finite source-response atlas와 spectral/time/angular 비교 입력을 제공한다. | withheld source/IC 예측, family confusion/injection과 calibrated likelihood를 검증한다. 일반 VIh를 exceptional VI−1/9 검증으로 대체하지 않는다. |",
        "| P6: beyond-FLRW kinematics | 같은 photon frame의 moments를 normal-flux 검토에 제공한다. | 복구된 Gaia3142 source의 scan/AGN/frame calibration과 Sachs/Jacobi·position-drift operator를 결합한다. |", "",
        "## 일곱 PHY 교차 경로", "",
        "| 경로 | 연결 | 다음 분석의 특정 입력 |", "|---|---|---|",
        "| PHY-01 | P3·P6·P5 | CF4 selected covariance와 같은 congruence의 finite-z optical/normal-flux response |",
        "| PHY-02 | P2·P6·P5 | 직접 photon moments, radiation fraction와 다른 matter의 normal flux/stress 및 covariance |",
        "| PHY-03 | P2·P4 | photon/radio source별 frequency·selection response와 공통 beta 가정 |",
        "| PHY-04 | P6·P4·P5 | observer clock·source redshift·position-drift Jacobian·Gaia frame null |",
        "| PHY-05 | P5·P6 | exceptional VI−1/9 독립 shear/flux rank와 joint covariance·optical operator |",
        "| PHY-06 | P1·P2·P5·P6 | source-matched moments와 eigenframe/history의 withheld prediction·higher-order remainder |",
        "| PHY-07 | P1·P3·radio | 같은 radial weights의 covariance와 radio reselection·cross-probe calibration |", "",
        "R67의 A1–A7 축과 위 PHY-01–07은 서로 다른 분류다. "
        "`PROGRAM_MAPPING.json`은 원래42 science,11 source qualifier,7 PHY를 모두 보존한다. "
        f"R78 원본 SHA `{DAG_SHA}`, 원래42 payload SHA `{ORIGINAL42_SHA}`; 60개 ID와129개 edges 및 acceptance/state는 변경하지 않았다.", "",
        "## 실제 자료와 추가 취득 준비", "",
        "R150 공식 HFI RIMO는 재사용하며, R151의 FIRAS 43행 source는 실제 `FIRAS_RECEIPT.json`을 따른다. "
        "R149에서 checksum 검증한 Pantheon+ catalog/STAT+SYS/STATONLY, SDSS randoms, Planck PR3 SMICA의 다섯 제품을 다시 다운로드하지 않는다. "
        "`INPUT_GAPS.json`은 해당 과거 hash와 현재 existence/size 확인을 구별한다.", "",
        "```bash", '.venv/bin/python -m scripts.r149.acquire --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" \\',
        '  --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --plan', "```", "",
        "선택한 product의 공식 byte 크기와 사용 목적이 정해지면 아래의 환경변수를 설정하고 명시적인 다운로드 명령을 사용한다. "
        "이 인수인계 생성기는 다운로드나 TAP submission을 실행하지 않는다.", "",
        "```bash", '.venv/bin/python -m scripts.r149.acquire --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" \\',
        '  --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --download sdss_pv_mocks \\',
        '  --output-root "$HTT_DATA_ROOT" --max-bytes "$HTT_DOWNLOAD_MAX_BYTES"', "```", "",
        "| 입력 | 확인된 상태와 다음 조치 |", "|---|---|",
        "| [SDSS PV release6640513](https://zenodo.org/records/6640513) | catalogue release checksum과 기존6824749 파일이 다르다. semantic/version 비교 후 선택하고 mocks는 manifest URL·MD5와 measured byte budget으로 취득한다. CF4 overlap을 독립 holdout으로 취급하지 않는다. |",
        "| CF3/6dFGSv | 과거14개 입력 중9개 exact,3VOT changed,2metadata missing이다. 새 documentation version을 확보하고 table semantic identity를 검사한다. |",
        "| 2M++ | 검증된 velocity grid와 axis·units·box·beta·external velocity·frame binding이 없다. product URL/checksum을 확보하기 전 임의 파일명을 만들지 않는다. |",
        "| [Gaia archive](https://www.cosmos.esa.int/web/gaia-users/archive/programmatic-access) | 3142-row counterpart는 이미 복구됐고 새 missing 입력이 아니다. ADQL은 prepared/not submitted이며 필요할 때 source/calibration 구분을 지정한다. |",
        "| [HFI RIMO](https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/HFI_RIMO_R3.00.fits) | common-channel response는 사용 가능하다. Detector별 polarization/bandpass mismatch·component weights·beam/mask/high-ell·joint covariance가 남는다. |",
        "| [FIRAS](https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_spect.html) | 공식43주파수와 diagonal sigma·Galaxy template를 확보했다. full frequency covariance와 실제 measurement/calibration law는 별도다. |",
        "| [HST HeII proposal13013](https://esdcdoi.esac.esa.int/doi/html/data/astronomy/hst/13013.html) | proposal·DOI가 확인돼 있다. 개별 exposure/calibration manifest와 IGM density/Te/UV-background model을 선택한 뒤 xe history를 제한한다. |", "",
        "CF3 metadata 공식 endpoint: "
        "[J/AJ/152/50](https://vizier.idia.ac.za/viz-bin/VizieR?-source=J/AJ/152/50&-meta.all), "
        "[J/MNRAS/445/2677](https://vizier.idia.ac.za/viz-bin/VizieR?-source=J/MNRAS/445/2677&-meta.all). "
        "HTML documentation을 raw-data downloader의 형식 검사를 해제해서 넣지 않는다.", "",
        "## 60개 node의 정확한 위치", "",
        "아래 상태는 canonical 원문이다. 관계는 이번 결과의 적용 위치이며 acceptance 판정이 아니다. "
        "각 node의 원문 objective·acceptance·전체 inbound edge·기존 jobs·source citations·세부 다음 분석은 `PROGRAM_MAPPING.json`에 있다.", "",
        "| ID | 주제 | canonical state | R151 관계 |", "|---|---|---|---|",
    ]
    for n in mapping["nodes"]:
        lines.append(f"| {n['id']} | {n['paper']} | {n['canonical_state']} | {n['r151_relation']} |")
    lines.extend(["", "과학 상태와 실행 성공, 수치 검산, 백업·push는 서로 다른 근거다. "
                  "이 handoff가 보존한 hash는 입력 identity를 확인하며, 관측 검출이나 60-node 전체 완료를 뜻하지 않는다.", ""])
    return "\n".join(lines)


def build(root, aggregate_path, require_complete=False):
    root = Path(root).resolve()
    doc = root / R151
    aggregate_path = Path(aggregate_path)
    if not aggregate_path.is_absolute():
        aggregate_path = root / aggregate_path
    aggregate_path = aggregate_path.resolve()
    aggregate_path.relative_to(doc.resolve())  # keep the published source durable
    targets = [doc / name for name in ("PROGRAM_MAPPING.json", "INPUT_GAPS.json", "LOCAL_ANALYSIS_HANDOFF.md")]
    if any(path.exists() for path in targets):
        raise FileExistsError("R151 handoff target already exists; preserve the earlier handoff")
    if sha(root / DAG) != DAG_SHA:
        raise ValueError("canonical DAG byte identity changed")
    for relative, expected in LOCKED_REUSE.items():
        if sha(root / relative) != expected:
            raise ValueError(f"reused input changed: {relative}")
    dag, publication = read_json(root / DAG), read_json(root / PUBLICATION)
    previous = read_json(root / R150 / "PROGRAM_MAPPING.json")
    validate_authority(dag, publication, previous)
    plan = read_json(doc / "PLAN.json")
    execution = execution_snapshot(root, aggregate_path, plan)
    if require_complete and execution["status"] != "complete":
        raise ValueError("selected handoff requires every planned attempt to complete")
    gap_document = input_gaps(root, previous, execution)
    source_paths = [str(DAG), str(PUBLICATION), *LOCKED_REUSE,
                    str(R151 / "PLAN.json"), str(R151 / "SOURCE_LOCK.json"),
                    str(R151 / "R5_DERIVATION.md"), str(R151 / "R9_IMPLEMENTATION_PLAN.md"),
                    str(R151 / "PRIMARY_SOURCES.json"), str(R151 / "OBSERVATIONAL_INPUTS/FIRAS_RECEIPT.json"),
                    str(R151 / "C8_PAIRED_ORDER/PAIRED_ORDER.json"),
                    str(R151 / "C8_REALIZABILITY/REALIZABILITY_WITNESSES.json"),
                    str(R150 / "OBSERVATIONAL_INPUTS/HFI_RIMO_RECEIPT.json"),
                    _relative(aggregate_path, root)]
    source_documents = {p: source_record(root, p) for p in dict.fromkeys(source_paths)}
    mapping = program_mapping(dag, publication, previous, execution, gap_document, source_documents)
    payloads = [json.dumps(mapping, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                json.dumps(gap_document, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                handoff_markdown(mapping, gap_document)]
    # All validations and rendering happen before the first write. Exclusive
    # creation prevents replacing another writer's completed handoff.
    for path, payload in zip(targets, payloads):
        with path.open("x") as handle:
            handle.write(payload)
    return {"status": "written", "outputs": [source_record(root, _relative(p, root)) for p in targets],
            "nodes": 60, "edges": 129, "acceptance_changes": 0,
            "execution": {k: execution[k] for k in ("status", "planned_jobs", "completed_jobs", "not_completed_jobs")},
            "relation_counts": mapping["relation_counts"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--aggregate", type=Path, required=True)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build(args.root, args.aggregate, args.require_complete), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
