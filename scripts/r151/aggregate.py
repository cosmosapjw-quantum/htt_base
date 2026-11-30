"""Aggregate verified R151 native spectra without modifying input attempts.

All temperature tables and plots use microkelvin explicitly. Harmonic contrasts
subtract signed common ell<=8 coefficients even when ray grids differ. Coarse
ray runs supply their own scalar statistics and never invented all-m fields.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import numpy as np

SCHEMA = "htt.r151.campaign_aggregate.1"
ORDERS = (2, 4, 6)
REPRESENTATIONS = ("raw", "centered")
FREQUENCIES = (30., 70., 100., 143., 217., 353., 545., 857.)
CHANNELS = (100, 143, 217, 353)
REQUIRED_ARTIFACTS = {"START.json", "NATIVE.json", "FIELDS.npz", "ANALYSIS.json",
                      "OBSERVABLES.npz", "PARITY.json", "FIRAS.json", "FIRAS.npz"}
SCOPE = ("geometry", "z_observer", "arm", "tail", "steps", "harmonic_lmax",
         "ntheta", "nphi", "spectral_lmax", "spectral_route", "spectral_ntheta",
         "spectral_nphi", "eta_end", "T_emit_K", "T_reference_K")
ATTEMPT = re.compile(r"attempt_(\d{4,})$")
SHA256 = re.compile(r"[0-9a-f]{64}$")


def _sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _json(path):
    def reject(value):
        raise ValueError(f"nonfinite JSON constant {value}")
    return json.loads(Path(path).read_text(), parse_constant=reject)


def _safe_name(value):
    if not isinstance(value, str) or not value or Path(value).name != value or value in (".", "..") or "\\" in value:
        raise ValueError("simple job/artifact name required")
    return value


def _path(value, *keys):
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return value


def _ratio(numerator, denominator):
    a, b = np.broadcast_arrays(np.asarray(numerator, float), np.asarray(denominator, float))
    if a.ndim == 0:
        return float(a/b) if b != 0 else None
    return [_ratio(x, y) for x, y in zip(a, b)]


def _array(fields, name, shape):
    if name not in fields:
        raise ValueError(f"missing observable {name}")
    value = fields[name]
    if value.shape != shape or value.dtype.kind not in "biufc" or not np.isfinite(value).all():
        raise ValueError(f"invalid finite observable shape/type: {name}")
    return value


def _validate_fields(fields, analysis, job):
    n = job["spectral_ntheta"]*job["spectral_nphi"]
    directions = _array(fields, "outward", (n, 3))
    weights = _array(fields, "angular_weights", (n,))
    if np.iscomplexobj(directions) or np.iscomplexobj(weights) or np.any(weights <= 0) or np.max(abs(np.linalg.norm(directions, axis=1)-1)) > 1e-10:
        raise ValueError("positive weights and outward unit directions required")
    if not np.array_equal(_array(fields, "frequencies_GHz", (8,)), FREQUENCIES):
        raise ValueError("monochromatic frequency contract differs")
    for key in ("moments_IQU", "centered_moments_IQU"):
        _array(fields, key, (7, n, 3))
    for key in ("hankel_raw_eigenvalues", "hankel_centered_eigenvalues", "hankel_centered_scaled_eigenvalues"):
        _array(fields, key, (n, 8))
    hfi = analysis.get("hfi_responses", {})
    if set(hfi) != {str(c) for c in CHANNELS}:
        raise ValueError("completed campaign analysis requires all four common HFI responses")
    harmonic = job["spectral_route"] == "harmonic"
    if not harmonic and any("_alm_" in name for name in fields):
        raise ValueError("coarse ray route must not carry inferred all-m spectra")
    for representation in REPRESENTATIONS:
        for order in ORDERS:
            prefix = f"monochromatic_{representation}_order{order}"
            _array(fields, prefix+"_K_IQU", (8, n, 3))
            if harmonic:
                _array(fields, prefix+"_alm_K_TEB", (8, 81, 3))
            for channel in CHANNELS:
                prefix = f"hfi{channel}_{representation}_order{order}"
                _array(fields, prefix+"_K_IQU", (n, 3))
                if harmonic:
                    _array(fields, prefix+"_alm_K_TEB", (81, 3))
            for p in (3, 4):
                prefix = f"mellin_B{p}_{representation}_order{order}"
                _array(fields, prefix+"_IQU", (n, 3))
                _array(fields, prefix+"_residual_IQU", (n, 3))
    if harmonic:
        for name, a in fields.items():
            if not name.endswith("_alm_K_TEB"):
                continue
            if a.shape[-2:] != (81, 3) or not np.isfinite(a).all():
                raise ValueError("invalid signed all-m observable")
            for ell in range(9):
                middle = ell*(ell+1)
                if np.any(a[..., middle, :].imag != 0):
                    raise ValueError("m=0 real-field convention differs")
                for mode in range(1, ell+1):
                    if not np.array_equal(a[..., middle-mode, :], (-1)**mode*a[..., middle+mode, :].conj()):
                        raise ValueError("signed negative-m convention differs")


def load_latest_completed(results_root, job, plan, *, plan_sha256=None):
    """Select the latest numeric completed attempt; corruption never falls back."""
    directory = Path(results_root)/_safe_name(job["id"])
    if directory.is_symlink():
        raise ValueError("linked job directory is not accepted")
    attempts = []
    if directory.exists():
        for path in directory.iterdir():
            match = ATTEMPT.fullmatch(path.name)
            if not match:
                continue
            if not path.is_dir() or path.is_symlink():
                raise ValueError("invalid or linked native attempt directory")
            receipt = path/"RUN.json"
            if receipt.is_symlink():
                raise ValueError("linked attempt receipt")
            run = _json(receipt) if receipt.exists() else {}
            attempts.append({"attempt": path.name, "index": int(match[1]),
                             "status": run.get("status", "missing_receipt"), "run": run, "path": path})
    attempts.sort(key=lambda item: item["index"])
    history = [{k: item[k] for k in ("attempt", "index", "status")} for item in attempts]
    completed = [item for item in attempts if item["status"] == "completed"]
    if not completed:
        return None, history
    selected = completed[-1]
    path, run = selected["path"], selected["run"]
    if run.get("schema") != "htt.r151.native_attempt.1" or run.get("exit_code") != 0 or run.get("job") != job or run.get("attempt") != path.name:
        raise ValueError(f"invalid completed execution contract: {job['id']}")
    inputs = run.get("inputs")
    if not isinstance(inputs, dict) or run.get("inputs_after") != inputs:
        raise ValueError("completed attempt changed its recorded inputs")
    expected = {"source_lock_sha256": plan["source_lock_sha256"],
                "theory_contract_sha256": plan["theory_contract_sha256"],
                "native_build_receipt_sha256": plan["native_build_receipt_sha256"],
                "binary_sha256": plan["binary"]["sha256"],
                "table_sha256": plan["tables"][job["table_key"]]["sha256"]}
    if plan_sha256 is not None:
        expected["plan_sha256"] = plan_sha256
    if any(inputs.get(key) != value for key, value in expected.items()):
        raise ValueError("completed input identities differ from this plan")
    code = inputs.get("code_sha256")
    if not isinstance(code, dict) or not code or any(not isinstance(value, str) or SHA256.fullmatch(value) is None for value in code.values()):
        raise ValueError("completed analysis code identity is missing")
    parity = run.get("parity_summary", {})
    if job.get("prior_id") is None:
        if parity.get("status") != "not_available":
            raise ValueError("unexpected prior parity claim")
    elif (parity.get("status") != "compared" or parity.get("scope") != job["parity_scope"] or parity.get("all_within_tolerance") is not True):
        raise ValueError("required prior comparison is not completed within its declared tolerance")
    artifacts = run.get("artifacts")
    if not isinstance(artifacts, dict) or not REQUIRED_ARTIFACTS <= set(artifacts):
        raise ValueError("completed receipt lacks portable application artifacts")
    for name, identity in artifacts.items():
        item = path/_safe_name(name)
        if item.is_symlink() or not item.is_file() or item.stat().st_size != identity["bytes"] or _sha(item) != identity["sha256"]:
            raise ValueError(f"completed artifact identity mismatch: {item}")
    analysis = _json(path/"ANALYSIS.json")
    if (analysis.get("schema") != "htt.r151.native_moment_application.1" or analysis.get("job") != job
            or analysis.get("spectral_route") != job["spectral_route"]
            or analysis.get("T_reference_K") != job["T_reference_K"]):
        raise ValueError("analysis metadata differs from the completed planned job")
    with np.load(path/"OBSERVABLES.npz", allow_pickle=False) as data:
        fields = {key: data[key] for key in data.files}
    _validate_fields(fields, analysis, job)
    return {"job": job, "attempt": path.name, "run": run, "analysis": analysis,
            "fields": fields, "path": str(path), "receipt_sha256": _sha(path/"RUN.json")}, history


def _weighted(values, weights):
    x = np.asarray(values, float)
    normalized = weights/weights.sum()
    return {"mean": np.einsum("r,rc->c", normalized, x),
            "rms": np.sqrt(np.einsum("r,rc->c", normalized, x*x))}


def _ray_metrics(kelvin, weights):
    values = np.asarray(kelvin)*1e6
    stats = _weighted(values, weights)
    return {"mean_uK_IQU": stats["mean"].tolist(), "rms_uK_IQU": stats["rms"].tolist(),
            "polarized_rms_uK": float(np.hypot(*stats["rms"][1:])),
            "max_abs_uK_IQU": np.max(abs(values), axis=0).tolist()}


def _harmonic_metrics(alm):
    values = np.asarray(alm)*1e6
    channel = np.sqrt(np.sum(abs(values[4:])**2, axis=0)/(4*np.pi))
    return {"ell2_to_8_rms_uK_TEB": channel.tolist(),
            "ell2_to_8_joint_rms_uK": float(np.linalg.norm(channel)),
            "monopole_T_uK": float(values[0, 0].real/np.sqrt(4*np.pi)),
            "dipole_T_rms_uK": float(np.linalg.norm(values[1:4, 0])/np.sqrt(4*np.pi)),
            "ell2_to_8_max_abs_alm_uK": float(np.max(abs(values[4:])))}


def _contrast_metrics(delta, reference, *, absolute_only=False):
    out = _harmonic_metrics(delta)
    ref = _harmonic_metrics(reference)
    out["reference_ell2_to_8_rms_uK_TEB"] = ref["ell2_to_8_rms_uK_TEB"]
    out["relative_rms_TEB"] = None if absolute_only else _ratio(out["ell2_to_8_rms_uK_TEB"], ref["ell2_to_8_rms_uK_TEB"])
    out["relative_joint_rms"] = None if absolute_only else _ratio(out["ell2_to_8_joint_rms_uK"], ref["ell2_to_8_joint_rms_uK"])
    return out


def _views(record, representation, order):
    fields = record["fields"]
    harmonic = record["job"]["spectral_route"] == "harmonic"
    result = {}
    prefix = f"monochromatic_{representation}_order{order}"
    for index, frequency in enumerate(FREQUENCIES):
        result[f"mono{int(frequency)}"] = {
            "observable": f"mono{int(frequency)}", "domain": "monochromatic", "frequency_GHz": frequency,
            "ray": fields[prefix+"_K_IQU"][index],
            "alm": fields[prefix+"_alm_K_TEB"][index] if harmonic else None,
            "prefix": "monochromatic", "index": index}
    for channel in CHANNELS:
        prefix = f"hfi{channel}_{representation}_order{order}"
        result[f"hfi{channel}"] = {
            "observable": f"hfi{channel}", "domain": "HFI", "frequency_GHz": float(channel),
            "ray": fields[prefix+"_K_IQU"], "alm": fields[prefix+"_alm_K_TEB"] if harmonic else None,
            "prefix": f"hfi{channel}", "index": None}
    return result


def _view_identity(view):
    return {key: view[key] for key in ("observable", "domain", "frequency_GHz")}


def _mellin_rows(record):
    rows = []
    weights = record["fields"]["angular_weights"]
    for representation in REPRESENTATIONS:
        for order in ORDERS:
            for p in (3, 4):
                prefix = f"mellin_B{p}_{representation}_order{order}"
                residual = record["fields"][prefix+"_residual_IQU"]
                native = record["fields"][prefix+"_IQU"]-residual
                residual_stats, native_stats = _weighted(residual, weights), _weighted(native, weights)
                rows.append({"id": record["job"]["id"], "representation": representation, "order": order, "carrier": f"B{p}",
                             "weighted_residual_mean_IQU": residual_stats["mean"].tolist(),
                             "weighted_residual_rms_IQU": residual_stats["rms"].tolist(),
                             "relative_joint_rms": _ratio(np.linalg.norm(residual_stats["rms"]), np.linalg.norm(native_stats["rms"])),
                             "units": "dimensionless native Mellin Stokes, not temperature"})
    return rows


def _job_row(record, mellin):
    job, fields, analysis, run = (record[key] for key in ("job", "fields", "analysis", "run"))
    weights = fields["angular_weights"]
    central = fields["centered_moments_IQU"]
    row = {key: job[key] for key in ("id", "group", "geometry", "arm", "tail", "steps", "harmonic_lmax", "spectral_lmax", "spectral_route")}
    row.update(status="completed", attempt=record["attempt"], rays=len(weights),
               native_wall_s=run.get("native_wall_s"), wall_s=run.get("wall_s"),
               solid_angle_sum=float(weights.sum()), T_reference_K=job["T_reference_K"],
               centered_C2_I_mean=float(weights @ central[2, :, 0]/weights.sum()),
               centered_C2_I_min=float(central[2, :, 0].min()),
               centered_C4_I_min=float(central[4, :, 0].min()),
               centered_C6_I_min=float(central[6, :, 0].min()),
               prior_parity_status=run["parity_summary"]["status"],
               prior_parity_scope=run["parity_summary"].get("scope"),
               proper_depth_end=_path(analysis, "diagnostic_ranges", "proper_depth", "final"))
    for kind in ("raw", "centered", "centered_scaled"):
        value = fields[f"hankel_{kind}_eigenvalues"][:, 0]
        row[f"hankel_{kind}_minimum"] = float(value.min())
        row[f"hankel_{kind}_negative_minimum_count"] = int(np.count_nonzero(value < 0))
    for representation in REPRESENTATIONS:
        for p in (3, 4):
            selected = next(item for item in mellin if item["representation"] == representation and item["order"] == 6 and item["carrier"] == f"B{p}")
            row[f"{representation}_order6_B{p}_relative_joint_rms"] = selected["relative_joint_rms"]
    return row


def _spectral_rows(record):
    result = []
    weights = record["fields"]["angular_weights"]
    for representation in REPRESENTATIONS:
        for order in ORDERS:
            for view in _views(record, representation, order).values():
                row = dict(_view_identity(view), id=record["job"]["id"], representation=representation, order=order,
                           ray_statistics=_ray_metrics(view["ray"], weights), harmonic_statistics=None)
                if view["alm"] is not None:
                    row["harmonic_statistics"] = _harmonic_metrics(view["alm"])
                result.append(row)
    return result


def _within_rows(record):
    definitions = [(f"{rep}_order{high}_minus_order{low}", rep, high, rep, low)
                   for rep in REPRESENTATIONS for high, low in ((4, 2), (6, 4))]
    definitions += [(f"centered_minus_raw_order{order}", "centered", order, "raw", order) for order in ORDERS]
    fields = record["fields"]
    result = []
    for label, first_rep, first_order, second_rep, second_order in definitions:
        first, second = _views(record, first_rep, first_order), _views(record, second_rep, second_order)
        for name, a in first.items():
            b = second[name]
            row = dict(_view_identity(a), id=record["job"]["id"], comparison=label,
                       ray_difference=_ray_metrics(a["ray"]-b["ray"], fields["angular_weights"]), harmonic_difference=None)
            if a["alm"] is not None:
                key = a["prefix"]+"_"+label+"_alm_K_TEB"
                if key in fields:
                    delta = fields[key] if a["index"] is None else fields[key][a["index"]]
                    row["difference_evaluation"] = "stored projection of signed ray-field difference"
                else:
                    delta = a["alm"]-b["alm"]
                    row["difference_evaluation"] = "difference of signed harmonic coefficients"
                row["harmonic_difference"] = _contrast_metrics(delta, b["alm"], absolute_only=record["job"]["geometry"] == "FLRW")
            result.append(row)
    return result


def _find(jobs, base, changes):
    target = {key: changes.get(key, base[key]) for key in SCOPE}
    found = [job for job in jobs if all(job[key] == value for key, value in target.items())]
    if len(found) > 1:
        raise ValueError("ambiguous planned physical/numerical comparison scope")
    return found[0] if found else None


def pair_definitions(jobs):
    pairs = []
    def add(kind, first, second, scope):
        if first is None or second is None:
            return
        pairs.append({"kind": kind, "first": first["id"], "second": second["id"],
                      "geometry": first["geometry"], "steps_first": first["steps"], "steps_second": second["steps"],
                      "direction": "first minus second", "scope": scope})
    for job in jobs:
        if job["arm"] == "actual":
            add("REC_source", job, _find(jobs, job, {"arm": "raw"}), "geometry-specific actual REC history minus raw, at matching source-tail and numerical settings")
        if job["arm"] == "actual_rei":
            add("REI_source", job, _find(jobs, job, {"arm": "actual"}), "actual plus declared REI increment minus actual, at matching numerical settings")
        if job["tail"] in ("he25", "he35"):
            add("late_tail_"+job["tail"], job, _find(jobs, job, {"tail": "he30"}), "alternative conditional late electron history minus he30")
        if job["steps"] in (4096, 8192):
            low = 2048 if job["steps"] == 4096 else 4096
            add(f"time_{low}_{job['steps']}", job, _find(jobs, job, {"steps": low}), "time-step count only, with background/spectral angular settings and source fixed")
        if job["harmonic_lmax"] == 16 and job["spectral_lmax"] == 16 and job["spectral_route"] == "harmonic":
            add("background_and_spectral_angle_12_16", job,
                _find(jobs, job, {"harmonic_lmax": 12, "ntheta": 15, "nphi": 30, "spectral_lmax": 12, "spectral_ntheta": 15, "spectral_nphi": 30}),
                "background and spectral harmonic limits plus corresponding quadratures jointly change; not a hierarchy-only or spectral-only contrast")
        if job["spectral_lmax"] == 20 and job["spectral_route"] == "harmonic":
            add("spectral_angle_16_20", job, _find(jobs, job, {"spectral_lmax": 16, "spectral_ntheta": 19, "spectral_nphi": 38}),
                "spectral hierarchy and its collision/projection quadrature only; background l16 fixed")
        if job["spectral_route"] == "rays":
            lmax = job["spectral_lmax"]
            add("coarse_ray_reference", job, _find(jobs, job, {"spectral_route": "harmonic", "spectral_ntheta": lmax+3, "spectral_nphi": 2*(lmax+3)}),
                "coarse 4x8 ray-model scalar statistics against harmonic statistics; no pointwise or all-m ray difference")
    keys = [(pair["kind"], pair["first"], pair["second"]) for pair in pairs]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate planned comparison")
    return pairs


def _pair_result(pair, records):
    first, second = records.get(pair["first"]), records.get(pair["second"])
    result = dict(pair)
    if first is None or second is None:
        result.update(status="missing_completed_input", missing=[key for key in (pair["first"], pair["second"]) if key not in records])
        return result
    harmonic = first["job"]["spectral_route"] == second["job"]["spectral_route"] == "harmonic"
    result.update(status="computed" if harmonic else "computed_scalar_statistics_only",
                  first_attempt=first["attempt"], second_attempt=second["attempt"], observables=[],
                  spatial_comparison="signed common all-m ell<=8" if harmonic else "separate weighted scalar statistics only")
    for representation in REPRESENTATIONS:
        for order in ORDERS:
            av, bv = _views(first, representation, order), _views(second, representation, order)
            for name, a in av.items():
                b = bv[name]
                row = dict(_view_identity(a), representation=representation, order=order)
                if harmonic:
                    row["harmonic_difference"] = _contrast_metrics(a["alm"]-b["alm"], b["alm"], absolute_only=pair["geometry"] == "FLRW")
                else:
                    sa = _ray_metrics(a["ray"], first["fields"]["angular_weights"])
                    sb = _ray_metrics(b["ray"], second["fields"]["angular_weights"])
                    row.update(first_ray_statistics=sa, second_ray_statistics=sb,
                               difference_of_mean_I_uK=sa["mean_uK_IQU"][0]-sb["mean_uK_IQU"][0],
                               difference_of_polarized_rms_uK=sa["polarized_rms_uK"]-sb["polarized_rms_uK"],
                               interpretation="differences of scalar statistics, not the norm of a field difference")
                result["observables"].append(row)
    return result


def _response_convergence(pairs, records, jobs):
    by_id = {job["id"]: job for job in jobs}
    kinds = {"REC_source", "REI_source", "late_tail_he25", "late_tail_he35"}
    output = []
    for high in pairs:
        j = by_id[high["first"]]
        if high["kind"] not in kinds or j["steps"] != 8192 or (j["harmonic_lmax"], j["spectral_lmax"]) != (16, 16):
            continue
        low = [pair for pair in pairs if pair["kind"] == high["kind"] and pair["geometry"] == high["geometry"]
               and by_id[pair["first"]]["steps"] == 4096 and by_id[pair["first"]]["harmonic_lmax"] == 16
               and by_id[pair["first"]]["spectral_lmax"] == 16]
        if len(low) != 1:
            raise ValueError("missing or ambiguous response convergence contract")
        low = low[0]
        names = [high["first"], high["second"], low["first"], low["second"]]
        row = {"kind": high["kind"], "geometry": high["geometry"], "higher_steps": 8192, "lower_steps": 4096,
               "higher_response": [high["first"], high["second"]], "lower_response": [low["first"], low["second"]],
               "direction": "(higher first-higher second)-(lower first-lower second)",
               "scope": "observed discretization change of the paired source/tail response; not observational significance"}
        missing = [name for name in names if name not in records]
        if missing:
            row.update(status="missing_completed_input", missing=missing)
        else:
            row.update(status="computed", observables=[])
            for representation in REPRESENTATIONS:
                for order in ORDERS:
                    views = [_views(records[name], representation, order) for name in names]
                    for name, view in views[0].items():
                        high_response = view["alm"]-views[1][name]["alm"]
                        low_response = views[2][name]["alm"]-views[3][name]["alm"]
                        row["observables"].append(dict(_view_identity(view), representation=representation, order=order,
                            higher_response_statistics=_harmonic_metrics(high_response),
                            lower_response_statistics=_harmonic_metrics(low_response),
                            time_change=_contrast_metrics(high_response-low_response, high_response),
                            relative_reference="higher-step paired response"))
        output.append(row)
    return output


def aggregate(results_root, plan, *, plan_sha256=None):
    """Return measured results and explicit incomplete states; never invent runs."""
    if plan.get("schema") != "htt.r151.experiment.1":
        raise ValueError("unknown R151 experiment schema")
    jobs = plan["jobs"]
    if len(jobs) != 33 or len({job["id"] for job in jobs}) != 33:
        raise ValueError("the fixed R151 plan must contain 33 distinct jobs")
    if any(set(SCOPE)-set(job) for job in jobs):
        raise ValueError("incomplete planned physical/numerical scope")
    if plan_sha256 is not None and SHA256.fullmatch(plan_sha256) is None:
        raise ValueError("invalid plan SHA256")
    records, states = {}, []
    for job in jobs:
        record, history = load_latest_completed(results_root, job, plan, plan_sha256=plan_sha256)
        states.append({"id": job["id"], "status": "completed" if record else "not_completed",
                       "selected_attempt": record["attempt"] if record else None, "attempt_history": history})
        if record:
            records[job["id"]] = record
    cohorts = {json.dumps(record["run"]["inputs"]["code_sha256"], sort_keys=True) for record in records.values()}
    if len(cohorts) > 1:
        raise ValueError("completed jobs have mixed analysis-code identities; one campaign contrast would be ambiguous")
    rows, spectra, within, mellin, provenance = [], [], [], [], []
    for record in records.values():
        closure = _mellin_rows(record)
        mellin.extend(closure)
        rows.append(_job_row(record, closure))
        spectra.extend(_spectral_rows(record))
        within.extend(_within_rows(record))
        provenance.append({"id": record["job"]["id"], "attempt": record["attempt"],
                           "receipt_sha256": record["receipt_sha256"], "path": record["path"],
                           "inputs": record["run"]["inputs"], "artifacts": record["run"]["artifacts"]})
    pairs = pair_definitions(jobs)
    report = {"schema": SCHEMA, "status": "complete" if len(records) == len(jobs) else "incomplete",
              "plan_sha256": plan_sha256, "planned_jobs": len(jobs), "completed_jobs": len(records),
              "not_completed_jobs": len(jobs)-len(records), "attempt_states": states,
              "temperature_units": "microkelvin (uK); native arrays were kelvin and were multiplied by1e6",
              "harmonic_scope": "signed all-m ell0..8 retained; quoted anisotropy RMS uses ell2..8 with original solid angles",
              "job_summary": rows, "spectral_summary": spectra,
              "within_job_comparisons": within, "mellin_closure": mellin,
              "comparisons": [_pair_result(pair, records) for pair in pairs],
              "response_convergence": _response_convergence(pairs, records, jobs),
              "FLRW_absolute_controls": [item for item in spectra if records[item["id"]]["job"]["geometry"] == "FLRW"],
              "selected_provenance": provenance,
              "conditional_bound_application": {
                  "status": "not_applied",
                  "reason": "underlying positive-matrix-measure premise unestablished for finite native harmonic/ray discretization; signed necessary Hankel diagnostics preserved",
                  "implementation": "htt.obsstat.spectral_moments.support_free_second_order_bound",
                  "positive_fixture_validation": "R6_CHECKS.json; R6_WOLFRAM.json",
                  "activation": "neither C6>=0 nor sampled Hankel PSD establishes the required premise"},
              "mellin_relative_norm_scope": "relative joint RMS can be dominated by intensity; absolute signed I/Q/U residual means and component RMS are retained separately",
              "scope": "actual hash-verified native cold-Thomson moment reconstructions and conditional source responses; no inference of continuum convergence, positive-measure existence, observational significance or science-node promotion"}
    json.dumps(report, allow_nan=False)
    return report


def _flatten(value, prefix=""):
    result = {}
    for key, item in value.items():
        name = prefix+key
        if isinstance(item, dict):
            result.update(_flatten(item, name+"_"))
        elif isinstance(item, list) and len(item) == 3 and all(x is None or isinstance(x, (float, int)) for x in item):
            suffixes = "IQU" if "IQU" in name else ("TEB" if "TEB" in name or name.endswith("_TEB") else ("0", "1", "2"))
            for suffix, number in zip(suffixes, item):
                result[name+"_"+suffix] = number
        elif isinstance(item, list):
            result[name] = json.dumps(item, separators=(",", ":"))
        else:
            result[name] = item
    return result


def _csv_text(rows):
    rows = [_flatten(row) for row in rows]
    columns = list(dict.fromkeys(key for row in rows for key in row)) or ["status"]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def _fmt(value):
    return "—" if value is None else f"{value:.6g}"


def _best(report, geometry):
    candidates = [row for row in report["job_summary"] if row["geometry"] == geometry and row["arm"] == "actual"
                  and row["tail"] == "he30" and row["spectral_route"] == "harmonic"]
    return max(candidates, key=lambda row: (row["steps"], row["harmonic_lmax"], row["spectral_lmax"])) if candidates else None


def _selected_observable(item, *, observable="hfi217", representation="centered", order=6):
    return next((row for row in item.get("observables", []) if row["observable"] == observable
                 and row["representation"] == representation and row["order"] == order), None)


def markdown_report(report):
    lines = ["# R151 native higher-moment application results", "",
             f"Verified completed jobs: **{report['completed_jobs']}/{report['planned_jobs']}**. Status: **{report['status']}**.", "",
             "Every reported value comes from the selected completed attempt after verification of all recorded artifact hashes, unchanged execution inputs, and the declared prior-comparison scope. Missing jobs remain missing. All temperature quantities below are **µK**; native moment and Hankel quantities are dimensionless.", "",
             "## Native moments and independent Mellin closure", "",
             "Signed Hankel minima are recorded without clipping. The centered scaled matrix is a positive diagonal congruence used to inspect conditioning. Finite sampled PSD remains a necessary condition, not a measure-existence proof. B3/B4 closure compares with separately evolved native carriers; it is not a full Planck-spectrum error bound. Relative joint Mellin RMS can be dominated by intensity, so the machine-readable report also retains absolute signed I/Q/U residual means and separate component RMS.", "",
             "| Geometry / arm / tail | Steps; background/spectral l | Route | Mean C2,I | Min raw H | Min centered H | Min scaled H | Centered6 B3/B4 relative RMS |",
             "|---|---:|---|---:|---:|---:|---:|---:|"]
    for row in report["job_summary"]:
        lines.append(f"| {row['geometry']} / {row['arm']} / {row['tail']} | {row['steps']}; {row['harmonic_lmax']}/{row['spectral_lmax']} | {row['spectral_route']} | {_fmt(row['centered_C2_I_mean'])} | {_fmt(row['hankel_raw_minimum'])} | {_fmt(row['hankel_centered_minimum'])} | {_fmt(row['hankel_centered_scaled_minimum'])} | {_fmt(row['centered_order6_B3_relative_joint_rms'])} / {_fmt(row['centered_order6_B4_relative_joint_rms'])} |")
    lines += ["", "## Finite moment-order sensitivity", "",
              "The table uses the highest completed actual/he30 time resolution for each geometry and the declared common HFI217 response. Values are ell2–8 RMS of the signed contrast in T/E/B, in µK. The full frequency/order population is retained in the JSON and CSV outputs.", "",
              "| Geometry / selected job | Contrast | T RMS [µK] | E RMS [µK] | B RMS [µK] |", "|---|---|---:|---:|---:|"]
    for geometry in ("VIh", "VIIh"):
        best = _best(report, geometry)
        if not best:
            continue
        for row in report["within_job_comparisons"]:
            if row["id"] == best["id"] and row["observable"] == "hfi217":
                metric = row["harmonic_difference"]["ell2_to_8_rms_uK_TEB"]
                lines.append(f"| {geometry}, s{best['steps']}, l{best['harmonic_lmax']}/s{best['spectral_lmax']} | {row['comparison']} | "+" | ".join(_fmt(x) for x in metric)+" |")
    lines += ["", "## Paired source, tail and numerical contrasts", "",
              "These are centered order6 HFI217 ell2–8 RMS contrasts, in µK. Each direction is first minus second. REC changes the declared history from raw to actual; REI adds the declared source increment; late-tail rows change the named conditional electron history. Different harmonic grids are compared through their common signed coefficients, never by pointwise ray subtraction.", "",
              "| Geometry | Contrast | Steps first/second | T RMS [µK] | E RMS [µK] | B RMS [µK] |", "|---|---|---:|---:|---:|---:|"]
    for item in report["comparisons"]:
        if item["status"] != "computed":
            continue
        row = _selected_observable(item)
        if row:
            metrics = row["harmonic_difference"]["ell2_to_8_rms_uK_TEB"]
            lines.append(f"| {item['geometry']} | {item['kind']} | {item['steps_first']}/{item['steps_second']} | "+" | ".join(_fmt(x) for x in metrics)+" |")
    lines += ["", "## Time refinement of the paired responses", "",
              "The numerical change is the 8192-step source/tail response minus its 4096-step counterpart at fixed background/spectral l16. The denominator is the higher-step paired response. This is a measured stability ratio and carries no observational-significance interpretation.", "",
              "| Geometry | Response | High E/B RMS [µK] | Change E/B RMS [µK] | Relative change E/B |", "|---|---|---:|---:|---:|"]
    for item in report["response_convergence"]:
        if item["status"] != "computed":
            continue
        row = _selected_observable(item)
        high = row["higher_response_statistics"]["ell2_to_8_rms_uK_TEB"]
        change = row["time_change"]["ell2_to_8_rms_uK_TEB"]
        ratio = row["time_change"]["relative_rms_TEB"]
        lines.append(f"| {item['geometry']} | {item['kind']} | {_fmt(high[1])} / {_fmt(high[2])} | {_fmt(change[1])} / {_fmt(change[2])} | {_fmt(ratio[1])} / {_fmt(ratio[2])} |")
    lines += ["", "## Coarse rays and absolute isotropic control", "",
              "The 4x8 ray-model runs have their own weighted scalar statistics. Differences below are differences of scalar statistics, not field-difference norms or all-m observables.", "",
              "| Geometry | Coarse mean I [µK] | Harmonic mean I [µK] | Coarse RMS P [µK] | Harmonic RMS P [µK] |", "|---|---:|---:|---:|---:|"]
    for item in report["comparisons"]:
        if item["status"] != "computed_scalar_statistics_only":
            continue
        row = _selected_observable(item)
        a, b = row["first_ray_statistics"], row["second_ray_statistics"]
        lines.append(f"| {item['geometry']} | {_fmt(a['mean_uK_IQU'][0])} | {_fmt(b['mean_uK_IQU'][0])} | {_fmt(a['polarized_rms_uK'])} | {_fmt(b['polarized_rms_uK'])} |")
    control = [row for row in report["FLRW_absolute_controls"] if row["observable"] == "hfi217" and row["representation"] == "centered" and row["order"] == 6]
    if control:
        values = control[0]["harmonic_statistics"]["ell2_to_8_rms_uK_TEB"]
        lines += ["", "FLRW HFI217 centered6 absolute T/E/B ell2–8 RMS [µK]: "+", ".join(_fmt(value) for value in values)+". No relative-zero normalization is applied."]
    lines += ["", "## Interpretation and provenance", "",
              "The native higher moments provide a frequency-dependent reconstruction on the supplied Bianchi trajectory and named source history. Representation, time, source and angular comparisons are kept distinct. A lower order difference or a smaller Mellin residual supports that measured approximation comparison; it does not by itself establish continuum accuracy or a unique physical temperature measure. The conditional second-order remainder bound is implemented and checked on positive fixtures in R6_CHECKS.json, but is not applied to these native runs because its positive-matrix-measure premise is unestablished; C6>=0 or sampled Hankel PSD cannot activate it. These computations do not supply thermal Comptonization, foreground/noise covariance, a polarization likelihood, or an observational detection claim.", "",
              "`AGGREGATE.json` preserves every selected attempt, receipt SHA256, artifact identity, input/code identity and missing-attempt state. `SPECTRAL_SUMMARY.csv`, `WITHIN_JOB_COMPARISONS.csv`, `COMPARISONS.csv`, `RESPONSE_CONVERGENCE.csv` and `MELLIN_CLOSURE.csv` contain the numerical population behind the tables and plots.", ""]
    return "\n".join(lines)


def _plots(report, output):
    if not report["completed_jobs"]:
        return []
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": .2, "savefig.dpi": 180})
    paths = []
    best = {geometry: _best(report, geometry) for geometry in ("VIh", "VIIh")}
    if any(best.values()):
        fig, axes = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True, constrained_layout=True)
        labels = [("raw_order4_minus_order2", "raw 4−2", "#9d403a", "-"),
                  ("raw_order6_minus_order4", "raw 6−4", "#9d403a", ":"),
                  ("centered_order4_minus_order2", "centered 4−2", "#205e9b", "-"),
                  ("centered_order6_minus_order4", "centered 6−4", "#205e9b", ":")]
        for row_index, geometry in enumerate(("VIh", "VIIh")):
            job = best[geometry]
            for component, name in enumerate("TEB"):
                ax = axes[row_index, component]
                if job:
                    for key, label, color, style in labels:
                        data = [row for row in report["within_job_comparisons"] if row["id"] == job["id"] and row["domain"] == "monochromatic" and row["comparison"] == key]
                        data.sort(key=lambda row: row["frequency_GHz"])
                        x = np.array([row["frequency_GHz"] for row in data])
                        y = np.array([row["harmonic_difference"]["ell2_to_8_rms_uK_TEB"][component] for row in data])
                        positive = y > 0
                        ax.plot(x[positive], y[positive], marker="o", ms=3, color=color, ls=style, label=label)
                    ax.set_title(f"{geometry}, {name}; s{job['steps']}, l{job['harmonic_lmax']}/spec{job['spectral_lmax']}")
                else:
                    ax.text(.5, .5, "No completed input", transform=ax.transAxes, ha="center")
                ax.set(xscale="log", yscale="log", xlabel="Frequency [GHz]", ylabel="ell2–8 contrast RMS [µK]")
        axes[0, 0].legend(fontsize=8)
        fig.suptitle("Native moment-order sensitivity; positive RMS values shown, exact zeros omitted")
        path = output/"MOMENT_ORDER_SENSITIVITY.png"
        fig.savefig(path)
        plt.close(fig)
        paths.append(path)

        fig, axes = plt.subplots(2, 2, figsize=(10, 6.8), constrained_layout=True)
        for row_index, geometry in enumerate(("VIh", "VIIh")):
            job = best[geometry]
            for column, p in enumerate((3, 4)):
                ax = axes[row_index, column]
                if job:
                    for representation, color in (("raw", "#9d403a"), ("centered", "#205e9b")):
                        values = [next(row for row in report["mellin_closure"] if row["id"] == job["id"] and row["representation"] == representation and row["order"] == order and row["carrier"] == f"B{p}")["relative_joint_rms"] for order in ORDERS]
                        values = np.asarray(values, float)
                        good = np.isfinite(values) & (values > 0)
                        ax.plot(np.array(ORDERS)[good], values[good], "o-", color=color, label=representation)
                ax.set_title(f"{geometry}, independent B{p}")
                ax.set(xlabel="Truncation order", ylabel="Relative joint Mellin residual", yscale="log", xticks=ORDERS)
        axes[0, 0].legend()
        fig.suptitle("Native independent-carrier closure; not a Planck-spectrum error bound")
        path = output/"MELLIN_CLOSURE.png"
        fig.savefig(path)
        plt.close(fig)
        paths.append(path)

    available = [item for item in report["response_convergence"] if item["status"] == "computed"]
    if available:
        fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
        colors = {"REC_source": "#205e9b", "REI_source": "#c57916", "late_tail_he25": "#338052", "late_tail_he35": "#8b4d94"}
        for row_index, geometry in enumerate(("VIh", "VIIh")):
            for column, component in enumerate((1, 2)):
                ax = axes[row_index, column]
                for item in available:
                    if item["geometry"] != geometry:
                        continue
                    rows = [row for row in item["observables"] if row["domain"] == "HFI" and row["representation"] == "centered" and row["order"] == 6]
                    rows.sort(key=lambda row: row["frequency_GHz"])
                    x = np.array([row["frequency_GHz"] for row in rows])
                    for field, style in (("higher_response_statistics", "-"), ("time_change", ":")):
                        values = np.array([row[field]["ell2_to_8_rms_uK_TEB"][component] for row in rows])
                        positive = values > 0
                        ax.plot(x[positive], values[positive], marker="o", ms=3, ls=style, color=colors[item["kind"]],
                                label=item["kind"]+(" response" if style == "-" else " time change"))
                ax.set(title=f"{geometry}, {'E' if component == 1 else 'B'}", xlabel="Common HFI channel [GHz]", ylabel="ell2–8 RMS [µK]", yscale="log", xticks=CHANNELS)
        axes[0, 0].legend(fontsize=7, ncol=2)
        fig.suptitle("Paired responses at8192 steps (solid) and8192−4096 response change (dotted)")
        path = output/"SOURCE_RESPONSE_STABILITY.png"
        fig.savefig(path)
        plt.close(fig)
        paths.append(path)
    return paths


def write_report(report, output_dir, *, plots=True):
    """Create one new aggregate directory; input attempts and old reports stay immutable."""
    output = Path(output_dir)
    if output.exists():
        raise FileExistsError("new aggregate output directory required")
    output.mkdir(parents=True)
    comparison_rows = []
    for item in report["comparisons"]:
        base = {key: item[key] for key in ("kind", "geometry", "first", "second", "steps_first", "steps_second", "status")}
        comparison_rows.extend([dict(base, **row) for row in item.get("observables", [])] or [base])
    response_rows = []
    for item in report["response_convergence"]:
        base = {key: item[key] for key in ("kind", "geometry", "higher_steps", "lower_steps", "status")}
        response_rows.extend([dict(base, **row) for row in item.get("observables", [])] or [base])
    contents = {
        "AGGREGATE.json": json.dumps(report, indent=2, allow_nan=False)+"\n",
        "JOB_SUMMARY.csv": _csv_text(report["job_summary"]),
        "SPECTRAL_SUMMARY.csv": _csv_text(report["spectral_summary"]),
        "WITHIN_JOB_COMPARISONS.csv": _csv_text(report["within_job_comparisons"]),
        "COMPARISONS.csv": _csv_text(comparison_rows),
        "RESPONSE_CONVERGENCE.csv": _csv_text(response_rows),
        "MELLIN_CLOSURE.csv": _csv_text(report["mellin_closure"]),
        "REPORT.md": markdown_report(report),
    }
    for name, content in contents.items():
        with (output/name).open("x", newline="") as stream:
            stream.write(content)
    generated = [output/name for name in contents]
    if plots:
        generated.extend(_plots(report, output))
    return {path.name: {"path": str(path), "sha256": _sha(path), "bytes": path.stat().st_size} for path in generated}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--no-plots", action="store_true")
    arguments = parser.parse_args()
    report = aggregate(arguments.results_root, _json(arguments.plan), plan_sha256=_sha(arguments.plan))
    if arguments.require_complete and report["status"] != "complete":
        raise RuntimeError(f"only {report['completed_jobs']}/{report['planned_jobs']} jobs have verified completed artifacts")
    files = write_report(report, arguments.output_dir, plots=not arguments.no_plots)
    print(json.dumps({"status": report["status"], "completed_jobs": report["completed_jobs"],
                      "planned_jobs": report["planned_jobs"], "files": files}, allow_nan=False))


if __name__ == "__main__":
    main()
