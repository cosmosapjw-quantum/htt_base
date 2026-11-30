"""Pointwise working-Gaussian sensitivity of the source-locked FIRAS models.

Uses the frozen FIRAS identifiability output and the original source lock.  It
does not interpret fitted aliases as Gaussian models, supply a uniform error
budget, fit nuisance parameters, or compute a physical posterior/detection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

from htt.obsstat.frg_observations import ObservationContext, gaussian_discrepancy
from htt.obsstat.physical_identifiability import prepare_nuisance
from htt.obsstat.spectral_moments import planck_derivatives
from . import firas_identifiability as firas


def _canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _resolve(root, value):
    path = Path(value)
    return path if path.is_absolute() else root/path


def _load_lock(root, source_lock):
    if isinstance(source_lock, (str, Path)):
        path = _resolve(root, source_lock)
        try:
            label = str(path.relative_to(root))
        except ValueError:
            label = path.name
        return firas._json(path), {"path": label, "sha256": firas._sha(path), "identity_kind": "source_file_bytes"}
    lock = json.loads(json.dumps(source_lock, allow_nan=False))
    return lock, {"sha256": _canonical_hash(lock), "identity_kind": "canonical_json_not_original_file_bytes"}


def _equal_array(arrays, key, expected):
    if key not in arrays or not np.array_equal(arrays[key], expected):
        raise ValueError(f"FIRAS output matrix differs from its locked source: {key}")


def _context(source_id, comparison_id, covariance_id, response_id):
    return ObservationContext(source_id=source_id, law_id=comparison_id,
        covariance_id=covariance_id, response_id=response_id, data_unit="kJy/sr",
        law_kind="working_gaussian")


def _point_fields(result):
    keys = ("status", "KL_direction", "KL_nats", "mean_KL_nats", "covariance_KL_nats", "epsilon", "rho",
            "Pinsker_TV_upper", "log_likelihood_ratio_alternate_over_reference",
            "reference_whitened_residual_norm", "likelihood_scope")
    return {k: result[k] for k in keys if k in result}


def run(repo_root, source_lock, firas_output, output_dir):
    """Validate source/matrix identities, then compare explicit finite models.

    Covariance-only KL is computed once for each same-context model pair in
    both directions.  Each actual template also supplies pointwise data ratios
    at alpha=1 and a same-covariance alpha=0 -> alpha=1 mean-shift comparison.
    Every scenario fixes the three nuisance coefficients to zero explicitly.
    """
    started = time.perf_counter()
    root, out = Path(repo_root).resolve(), Path(output_dir)
    if out.exists():
        raise FileExistsError(out)
    lock, lock_identity = _load_lock(root, source_lock)
    index, verified = firas._lock_index(lock), {}
    fpath = _resolve(root, firas_output)
    report_path = fpath/"FIRAS_IDENTIFIABILITY.json" if fpath.is_dir() else fpath
    matrices_path = report_path.parent/"FIRAS_IDENTIFIABILITY_MATRICES.npz"
    report = firas._json(report_path)
    if report.get("schema") != "htt.r152.firas_identifiability_application.1":
        raise ValueError("source FIRAS application schema differs")
    declared_lock = report.get("source_lock", {})
    expected_lock_sha = _canonical_hash(lock) if declared_lock.get("identity_kind") == "canonical_json_not_original_file_bytes" else lock_identity["sha256"]
    if declared_lock.get("sha256") != expected_lock_sha:
        raise ValueError("FIRAS output and observation application use different source locks")
    if report.get("native_runs_started") != 0 or report.get("historical_inputs_modified") is not False:
        raise ValueError("unexpected FIRAS application scope")
    implementation = report.get("implementation", {})
    if implementation.get("adapter_sha256") != firas._sha(Path(firas.__file__)):
        raise ValueError("executing frozen FIRAS adapter differs from output provenance")
    ident_path = Path(sys.modules[prepare_nuisance.__module__].__file__)
    if implementation.get("physical_identifiability_sha256") != firas._sha(ident_path):
        raise ValueError("executing identifiability module differs from output provenance")

    table_path = firas._verify(root, index, firas.TABLE, verified)
    if index[firas.TABLE]["sha256"] != firas.FIRAS_SHA256:
        raise ValueError("official FIRAS table identity differs")
    table = np.loadtxt(table_path)
    if table.shape != (43, 5) or not np.isfinite(table).all() or np.any(table[:, 3] <= 0):
        raise ValueError("finite original 43-row FIRAS table required")
    for rel in firas.SOURCE_CODES:
        firas._verify(root, index, rel, verified)
    spectral_path = Path(sys.modules[planck_derivatives.__module__].__file__)
    if firas._sha(spectral_path) != index["htt/obsstat/spectral_moments.py"]["sha256"]:
        raise ValueError("executing spectral implementation differs from the source lock")
    plan = firas._json(firas._verify(root, index, firas.PLAN, verified))
    plan_ids = {x["id"] for x in plan["jobs"]}
    if report.get("declared_case_count") != len(plan_ids):
        raise ValueError("FIRAS declared count differs from locked PLAN")
    covariance_models = firas.covariance_contexts(root, lock, index, table[:, 3], verified)
    by_model = {x["id"]: x for x in covariance_models}
    if len(by_model) < 2:
        raise ValueError("a separately supplied correlated covariance model is required")
    rows = report.get("results", [])
    jobs = sorted({x["job_id"] for x in rows})
    if not jobs or not set(jobs) <= plan_ids or report.get("selected_case_count") != len(jobs):
        raise ValueError("selected FIRAS cases disagree with locked plan")
    if report.get("explicit_subset") is not True and set(jobs) != plan_ids:
        raise ValueError("non-subset FIRAS output omits planned cases")
    pairs = [(x["job_id"], x["covariance_model"]) for x in rows]
    if len(pairs) != len(set(pairs)) or set(pairs) != {(j, m) for j in jobs for m in by_model}:
        raise ValueError("FIRAS output must contain each selected template in each covariance context")
    if report.get("result_count") != len(rows) or report.get("covariance_context_count") != len(by_model):
        raise ValueError("FIRAS output counters disagree with records")
    group_map = {g["group_id"]: g for g in report["groups"]}
    if len(group_map) != len(report["groups"]):
        raise ValueError("duplicate FIRAS whitening group")
    cases = {}
    for job in jobs:
        source_rows = [x for x in rows if x["job_id"] == job]
        paths = {x["source_npz"]["path"] for x in source_rows}
        if len(paths) != 1:
            raise ValueError("one template has inconsistent source paths across covariance models")
        cases[job] = firas._case(root, index, paths.pop(), table, verified)
        if cases[job]["job_id"] != job:
            raise ValueError("FIRAS record job differs from its original source path")
        for row in source_rows:
            case = cases[job]
            if (row["source_npz"]["sha256"] != case["npz_sha256"]
                or row["source_json"]["sha256"] != case["json_sha256"]
                or row["source_json"]["path"] != case["json_path"]):
                raise ValueError("FIRAS record source hash differs from current locked source")
            if row.get("source_context") != case["context"]:
                raise ValueError("FIRAS record source context differs from its original metadata")
    with np.load(matrices_path, allow_pickle=False) as loaded:
        arrays = {key: loaded[key].copy() for key in loaded.files}
    _equal_array(arrays, "frequency_Hz", 100*firas.C_LIGHT*table[:, 0])
    _equal_array(arrays, "released_residual_kJy_sr", table[:, 2])
    _equal_array(arrays, "sigma_kJy_sr", table[:, 3])
    for row in rows:
        case, model = cases[row["job_id"]], by_model[row["covariance_model"]]
        gid = row["whitening_group"]
        if gid not in group_map or row["job_id"] not in group_map[gid]["case_ids"]:
            raise ValueError("FIRAS source-group membership differs")
        grouping = group_map[gid]["grouping"]
        if (grouping["context"] != case["context"] or grouping["covariance_model"] != model["id"]
            or grouping["B_sha256"] != firas._array_sha(case["B"])
            or grouping["C_sha256"] != firas._array_sha(model["C"])):
            raise ValueError("FIRAS grouping B/C/context differs from supplied sources")
        _equal_array(arrays, gid+"_B", case["B"])
        _equal_array(arrays, gid+"_C", model["C"])
        _equal_array(arrays, case["job_id"]+"_A", case["A"])
        _equal_array(arrays, case["job_id"]+"_y", case["y"])

    covariance_comparisons, pointwise_records, mean_records = {}, [], []
    source_id = "FIRAS_v1_"+firas.FIRAS_SHA256
    baseline = by_model["diagonal_working_metric"]
    zero = np.zeros(43)
    for job in jobs:
        case = cases[job]
        mean = arrays[job+"_A"][:, 0]
        data = arrays[job+"_y"]
        context_id = _canonical_hash(case["context"])
        response_id = case["npz_sha256"]+":fixed_native_template_amplitude"
        for mid, alternate in by_model.items():
            # One common covariance, two explicitly fixed template amplitudes.
            shift_id = f"{job}:{mid}:alpha0_to_alpha1"
            shift = gaussian_discrepancy(zero, alternate["C"], mean, alternate["C"], data=data,
                context=_context(source_id, shift_id, mid, response_id))
            mean_records.append({"job_id": job, "covariance_model": mid,
                "covariance_qualification": alternate["qualification"], "source_context_id": context_id,
                "reference_mean": "alpha=0: zero native-reference residual after the stored blackbody reference offset",
                "alternate_mean": "alpha=1: actual stored native-reference monopole A",
                "nuisance_coefficients": [0.0, 0.0, 0.0], "comparison": shift,
                "source_npz_sha256": case["npz_sha256"]})
            if mid == "diagonal_working_metric":
                continue
            pair_id = context_id+":"+mid
            if pair_id not in covariance_comparisons:
                forward = gaussian_discrepancy(zero, baseline["C"], zero, alternate["C"],
                    context=_context(source_id, pair_id+":diagonal_to_alternate", "diagonal_working_metric->"+mid, "identical_mean_translation_invariance"))
                reverse = gaussian_discrepancy(zero, alternate["C"], zero, baseline["C"],
                    context=_context(source_id, pair_id+":alternate_to_diagonal", mid+"->diagonal_working_metric", "identical_mean_translation_invariance"))
                covariance_comparisons[pair_id] = {"comparison_id": pair_id, "source_context": case["context"],
                    "reference_covariance": "diagonal_working_metric", "alternate_covariance": mid,
                    "alternate_qualification": alternate["qualification"], "alternate_source": alternate["source"],
                    "mean_condition": "the same mean in both laws; covariance-only KL is translation invariant",
                    "forward": forward, "reverse": reverse, "case_ids": []}
            covariance_comparisons[pair_id]["case_ids"].append(job)
            forward_data = gaussian_discrepancy(mean, baseline["C"], mean, alternate["C"], data=data,
                context=_context(source_id, job+":"+mid+":alpha1_covariance_change", "diagonal_working_metric->"+mid, response_id))
            reverse_data = gaussian_discrepancy(mean, alternate["C"], mean, baseline["C"], data=data,
                context=_context(source_id, job+":"+mid+":alpha1_reverse_covariance_change", mid+"->diagonal_working_metric", response_id))
            pointwise_records.append({"job_id": job, "covariance_comparison_id": pair_id,
                "same_mean": "actual stored template A with alpha=1", "data": "actual released residual minus stored reference-temperature offset",
                "nuisance_coefficients": [0.0, 0.0, 0.0], "forward": _point_fields(forward_data),
                "reverse": _point_fields(reverse_data), "source_npz_sha256": case["npz_sha256"]})

    observation_module = Path(sys.modules[gaussian_discrepancy.__module__].__file__)
    scientific_report = {key: value for key, value in report.items() if key != "runtime_seconds"}
    result = {"schema": "htt.r152.observation_error_application.1", "status": "numerically_checked_pointwise_working_models",
        "law_kind": "working_gaussian", "source_lock": lock_identity,
        "firas_input": {"report_path": report_path.name, "report_sha256": firas._sha(report_path),
                        "report_scientific_payload_sha256": _canonical_hash(scientific_report),
                        "report_scientific_payload_exclusions": ["runtime_seconds"],
                        "matrices_path": matrices_path.name, "matrices_sha256": firas._sha(matrices_path),
                        "semantic_source_matrix_verification": "all consumed A/y/B/C and released arrays checked"},
        "declared_case_count": report["declared_case_count"], "selected_case_count": len(jobs),
        "explicit_subset": report["explicit_subset"], "covariance_model_count": len(by_model),
        "covariance_comparison_count": len(covariance_comparisons),
        "pointwise_covariance_record_count": len(pointwise_records), "mean_shift_record_count": len(mean_records),
        "covariance_comparisons": list(covariance_comparisons.values()),
        "pointwise_covariance_records": pointwise_records, "mean_shift_records": mean_records,
        "uniform_spectral_error_budget": {"status": "unresolved", "budget": None,
            "reason": "No source-authorized uniform spectral/parameter-domain error box was supplied; finite template differences are not substituted."},
        "posterior_TV_upper": None, "physical_Pi": None,
        "statistical_scope": "Explicit finite working Gaussian observation models; KL/TV concern the stated laws, and data likelihood ratios are pointwise at stored residuals.",
        "nuisance_scope": "Nuisance coefficients fixed to zero in both compared laws; no profiling or nuisance posterior integration in these comparisons.",
        "norm_envelope_scope": "rho<1 is required only by the norm envelope; the explicitly computed finite Gaussian KL remains usable when that envelope is outside its domain.",
        "physical_claim": "No calibrated cosmological likelihood, physical parameter posterior, family inference, or detection follows from these working scenarios.",
        "verified_consumed_sources": list(verified.values()), "native_runs_started": 0, "historical_inputs_modified": False,
        "runtime_seconds": time.perf_counter()-started,
        "implementation": {"adapter_sha256": firas._sha(Path(__file__)), "frg_observations_sha256": firas._sha(observation_module),
                           "frozen_firas_adapter_sha256": firas._sha(Path(firas.__file__))}}
    encoded = json.dumps(result, indent=2, allow_nan=False)+"\n"
    out.mkdir(parents=True, exist_ok=False)
    (out/"OBSERVATION_ERROR_APPLICATION.json").write_text(encoded, encoding="utf-8")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--source-lock", type=Path, required=True)
    parser.add_argument("--firas-output", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    result = run(args.repo_root, args.source_lock, args.firas_output, args.output_dir)
    print(json.dumps({key: result[key] for key in ("selected_case_count", "covariance_model_count",
        "covariance_comparison_count", "pointwise_covariance_record_count", "mean_shift_record_count")}, indent=2))


if __name__ == "__main__":
    main()
