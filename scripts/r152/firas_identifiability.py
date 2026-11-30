"""R152 source-locked FIRAS template diagnostics, with reusable whitening.

Consumes existing R151 nominal-frequency curves.  The baseline diagonal metric
and separately supplied published estimated frequency correlation are distinct
working contexts.  No native solver, physical parameter fit, or p-value is run.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import time

import numpy as np

from htt.obsstat.physical_identifiability import RankPolicy, prepare_nuisance
from htt.obsstat.spectral_moments import planck_derivatives, planck_shift_difference

H_PLANCK = 6.62607015e-34
K_BOLTZMANN = 1.380649e-23
C_LIGHT = 299792458.0
FIRAS_SHA256 = "df793c3dca09ebfa7dbc5aa0ec1951daa8884431bc30eff28a710d7516cf50fa"
BASE = "docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130"
TABLE = BASE+"/OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt"
PLAN = BASE+"/PLAN.json"
SOURCE_CODES = ("htt/obsstat/spectral_moments.py", "scripts/r151/firas.py", "scripts/r151/bandpasses.py")


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _array_sha(value):
    a = np.ascontiguousarray(value, dtype="<f8")
    return hashlib.sha256(json.dumps(list(a.shape)).encode()+b"\0"+a.tobytes()).hexdigest()


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _lock_index(lock):
    if not isinstance(lock, dict) or not isinstance(lock.get("files"), list):
        raise ValueError("source lock must contain a files list")
    index = {}
    for row in lock["files"]:
        rel, digest = row.get("path"), row.get("sha256")
        if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("source lock paths must be repository-relative without parent traversal")
        if rel in index or not isinstance(digest, str) or re.fullmatch("[0-9a-f]{64}", digest) is None:
            raise ValueError("source lock has duplicate paths or invalid SHA256")
        index[rel] = dict(row)
    return index


def _verify(root, index, rel, verified):
    if rel not in index:
        raise ValueError(f"required source is absent from source lock: {rel}")
    path = root/rel
    if not path.is_file():
        raise FileNotFoundError(path)
    digest = _sha(path)
    if digest != index[rel]["sha256"]:
        raise ValueError(f"source SHA256 mismatch: {rel}")
    if "bytes" in index[rel] and path.stat().st_size != index[rel]["bytes"]:
        raise ValueError(f"source byte count mismatch: {rel}")
    verified[rel] = {"path": rel, "sha256": digest, "bytes": path.stat().st_size}
    return path


def covariance_contexts(root, lock, index, sigma, verified):
    """Build baseline plus explicit source-authorized covariance approximations.

    Published correlations use integer row-bin lag abs(i-j), never interpolation
    in the independently rounded two-decimal printed frequencies.
    """
    n = len(sigma)
    contexts = [{"id": "diagonal_working_metric", "qualification": "inherited_diagonal_descriptive_metric",
        "C": np.diag(sigma*sigma), "source": {"table_sha256": FIRAS_SHA256,
        "meaning": "same tabulated diagonal sigma weights as scripts/r151/firas.py"}}]
    seen = {contexts[0]["id"]}
    for model in lock.get("covariance_models", []):
        mid = model.get("id")
        if not isinstance(mid, str) or not mid or mid in seen:
            raise ValueError("covariance model IDs must be distinct and nonempty")
        seen.add(mid)
        if model.get("kind") != "lag_correlation":
            raise ValueError("unsupported covariance model; explicit lag_correlation required")
        rel = model.get("path")
        path = _verify(root, index, rel, verified)
        if model.get("sha256") != index[rel]["sha256"]:
            raise ValueError("covariance model source SHA conflicts with files lock")
        source = _json(path)
        if source.get("table_sha256") != FIRAS_SHA256:
            raise ValueError("lag correlation source is not bound to this FIRAS table")
        key = model.get("coefficients_key", "lag_correlations")
        q = np.asarray(source.get(key), dtype=float)
        if q.shape != (n,) or not np.isfinite(q).all() or q[0] != 1 or np.any(abs(q)>1):
            raise ValueError("43 finite lag correlations with Q0=1 are required")
        lag = abs(np.arange(n)[:, None]-np.arange(n)[None, :])
        correlation = q[lag]
        C = correlation*np.outer(sigma, sigma)
        if not np.array_equal(C, C.T):
            raise ValueError("source covariance construction lost binary symmetry")
        # No shrinkage, diagonal loading, clipping, or interpolation.
        np.linalg.cholesky(C)
        contexts.append({"id": mid, "qualification": model.get("qualification", "source_supplied_approximation"),
            "C": C, "source": {"path": rel, "sha256": index[rel]["sha256"],
            "source_url": source.get("source_url", model.get("source_url")),
            "source_version": source.get("source_version"), "formula": "C_ij=Q[abs(i-j)]*sigma_i*sigma_j",
            "frequency_index_rule": "original ordered 43 spectral-bin indices; no printed-frequency interpolation",
            "qualification": model.get("qualification"),
            "correlation_eigenvalues": np.linalg.eigvalsh(correlation).tolist(),
            "scope": source.get("scope"), "remaining_inputs": source.get("remaining_inputs", [])}})
    return contexts


def _case(root, index, npz_rel, table, verified):
    npz_path = _verify(root, index, npz_rel, verified)
    meta_rel = str(Path(npz_rel).with_suffix(".json"))
    meta = _json(_verify(root, index, meta_rel, verified))
    job = Path(npz_rel).parent.parent.name
    if meta.get("source", {}).get("sha256") != FIRAS_SHA256:
        raise ValueError(f"{job}: source table identity changed")
    tref = float(meta["reference_temperature_K"])
    if not np.isfinite(tref) or tref <= 0 or meta.get("released_reference_temperature_K") != 2.725:
        raise ValueError(f"{job}: invalid reference-temperature context")
    if type(meta.get("order")) is not int or meta["order"] not in (2, 4, 6) or not isinstance(meta.get("center"), str):
        raise ValueError(f"{job}: undeclared truncation/centering context")
    expected = {"firas_frequency_Hz": 100*C_LIGHT*table[:, 0],
        "firas_released_residual_kJy_sr": table[:, 2], "firas_sigma_kJy_sr": table[:, 3],
        "firas_galactic_template_kJy_sr": table[:, 4]}
    with np.load(npz_path, allow_pickle=False) as arrays:
        for key, value in expected.items():
            if key not in arrays or not np.array_equal(arrays[key], value):
                raise ValueError(f"{job}: exact released source array differs: {key}")
        names = ("model_native_reference_residual_kJy_sr", "declared_reference_temperature_offset_kJy_sr",
                 "model_released_reference_residual_kJy_sr", "released_minus_model_kJy_sr")
        values = {key: np.array(arrays[key], dtype=float, copy=True) for key in names}
    if any(v.shape != (43,) or not np.isfinite(v).all() for v in values.values()):
        raise ValueError(f"{job}: finite 43-row model and offset arrays required")
    A = values[names[0]]
    offset = values[names[1]]
    np.testing.assert_array_equal(A+offset, values[names[2]])
    np.testing.assert_array_equal(table[:, 2]-values[names[2]], values[names[3]])
    nu = expected["firas_frequency_Hz"]
    prefactor = 2*H_PLANCK*nu**3/(C_LIGHT**2*1e-23)
    basis = planck_derivatives(H_PLANCK*nu/(K_BOLTZMANN*tref), 1)
    B = np.column_stack((prefactor*basis[1]/tref, prefactor*basis[0], table[:, 4]))
    expected_offset = prefactor*planck_shift_difference(H_PLANCK*nu/(K_BOLTZMANN*2.725), np.log(tref/2.725))
    np.testing.assert_allclose(offset, expected_offset, rtol=2e-13, atol=1e-12)
    context = {"reference_temperature_K": tref, "released_reference_temperature_K": 2.725,
        "order": meta["order"], "center": meta["center"], "angular_average": meta.get("angular_average"),
        "frame_id": meta.get("observer_frame", "observer_frame_not_encoded_in_FIRAS_record"),
        "frequency_sha256": _array_sha(nu), "table_sha256": FIRAS_SHA256,
        "offset_sha256": _array_sha(offset), "observation_unit": "kJy/sr"}
    return {"job_id": job, "A": A[:, None], "B": B, "y": table[:, 2]-offset,
        "fixed_difference": values[names[3]], "offset": offset, "context": context,
        "npz_path": npz_rel, "json_path": meta_rel, "npz_sha256": index[npz_rel]["sha256"],
        "json_sha256": index[meta_rel]["sha256"],
        "reference_offset_reproduction_maxabs_kJy_sr": float(np.max(abs(offset-expected_offset)))}


def run(repo_root, output_dir, source_lock, *, case_ids=None, rank_policy=None):
    """Run all locked R151 cases (or an explicit bounded subset) and save JSON.

    ``source_lock`` accepts the parent's APPLICATION_SOURCE_LOCK path or its
    parsed mapping.  All consumed historical files are checked against it.
    Unused P1/moment files in the common lock are not redundantly re-read.
    """
    started = time.perf_counter()
    root, out = Path(repo_root).resolve(), Path(output_dir)
    if out.exists():
        raise FileExistsError(out)
    if isinstance(source_lock, (str, Path)):
        lock_path = Path(source_lock)
        if not lock_path.is_absolute():
            lock_path = root/lock_path
        lock = _json(lock_path)
        lock_id = {"path": str(lock_path), "sha256": _sha(lock_path), "identity_kind": "source_file_bytes"}
    else:
        lock = json.loads(json.dumps(source_lock, allow_nan=False))
        lock_id = {"sha256": hashlib.sha256(json.dumps(lock, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                   "identity_kind": "canonical_json_not_original_file_bytes"}
    index, verified = _lock_index(lock), {}
    table_path = _verify(root, index, TABLE, verified)
    if index[TABLE]["sha256"] != FIRAS_SHA256:
        raise ValueError("official FIRAS input identity differs")
    table = np.loadtxt(table_path)
    if table.shape != (43, 5) or not np.isfinite(table).all() or np.any(table[:, 3] <= 0) or np.any(np.diff(table[:, 0]) <= 0):
        raise ValueError("ordered positive 43-row official FIRAS table required")
    for rel in SOURCE_CODES:
        _verify(root, index, rel, verified)
    imported_spectral_path = Path(sys.modules[planck_derivatives.__module__].__file__)
    if _sha(imported_spectral_path) != index["htt/obsstat/spectral_moments.py"]["sha256"]:
        raise ValueError("executing spectral_moments implementation differs from the locked source")
    all_cases = sorted(rel for rel in index if rel.startswith(BASE+"/RESULTS/") and rel.endswith("/FIRAS.npz"))
    if not all_cases:
        raise ValueError("source lock contains no R151 FIRAS cases")
    planned = _json(_verify(root, index, PLAN, verified))
    plan_ids = [row["id"] for row in planned["jobs"]]
    available_ids = [Path(rel).parent.parent.name for rel in all_cases]
    if len(set(available_ids)) != len(available_ids) or set(available_ids) != set(plan_ids):
        raise ValueError("locked FIRAS cases must exactly match the locked R151 plan job set")
    if case_ids is not None:
        selected = list(case_ids)
        if len(selected) != len(set(selected)) or not selected or not set(selected) <= set(available_ids):
            raise ValueError("case_ids must be a nonempty unique subset of locked R151 jobs")
        paths = [rel for rel in all_cases if Path(rel).parent.parent.name in set(selected)]
    else:
        paths = all_cases
    cases = [_case(root, index, rel, table, verified) for rel in paths]
    contexts = covariance_contexts(root, lock, index, table[:, 3], verified)
    policy = rank_policy if rank_policy is not None else RankPolicy()
    plans, groups, results, matrices = {}, {}, [], {"frequency_Hz": 100*C_LIGHT*table[:, 0],
        "released_residual_kJy_sr": table[:, 2], "sigma_kJy_sr": table[:, 3]}
    for model in contexts:
        for case in cases:
            B, C, A, y = case["B"], model["C"], case["A"], case["y"]
            grouping = {"context": case["context"], "B_sha256": _array_sha(B), "C_sha256": _array_sha(C),
                        "covariance_model": model["id"], "rank_policy": policy.as_dict()}
            group = hashlib.sha256(json.dumps(grouping, sort_keys=True, allow_nan=False).encode()).hexdigest()
            if group not in plans:
                source_meta = {"source_id": "FIRAS_v1_"+FIRAS_SHA256, "frame_id": case["context"]["frame_id"],
                    "observation_units": "kJy/sr", "nuisance_units": ["K", "dimensionless", "dimensionless_Galaxy_amplitude"],
                    "covariance_model": model["id"], "covariance_qualification": model["qualification"],
                    "covariance_source": model["source"], "template_context": case["context"]}
                plans[group] = prepare_nuisance(B, C, covariance_semantics="working_metric", source_metadata=source_meta, rank_policy=policy)
                groups[group] = {"group_id": group, "grouping": grouping, "whitening": plans[group].as_dict(), "case_ids": []}
                matrices[group+"_B"], matrices[group+"_C"] = B, C
            p = plans[group]
            groups[group]["case_ids"].append(case["job_id"])
            reduced = p.reduce(A, y, state_units=["dimensionless_fixed_template_amplitude"])
            result = reduced.target([[1]], target_units=["dimensionless_fixed_template_amplitude"])
            raw_norm = float(np.linalg.norm(p.W@A))
            profiled_norm = float(np.linalg.norm(reduced.M))
            fixed_profiled = reduced.b-reduced.M[:, 0]
            if model["id"] == "diagonal_working_metric":
                # Exact historical optional nuisance algorithm, same data and
                # original diagonal weights.  Its output is a descriptive norm.
                Bw = B/table[:, 3, None]
                scales = np.linalg.norm(Bw, axis=0)
                coeff, _, rank, _ = np.linalg.lstsq(Bw/scales, case["fixed_difference"]/table[:, 3], rcond=None)
                reference = case["fixed_difference"]/table[:, 3]-(Bw/scales)@coeff
                parity_reference = "scripts/r151/firas.py optional scaled-lstsq projection"
                if rank != 3:
                    raise ValueError("historical FIRAS nuisance design is rank deficient")
            else:
                # Independent QR elimination for the correlated supplied model.
                chol = np.linalg.cholesky(C)
                wb = np.linalg.solve(chol, B)
                q, _ = np.linalg.qr(wb, mode="reduced")
                wy = np.linalg.solve(chol, case["fixed_difference"])
                reference = wy-q@(q.T@wy)
                parity_reference = "independent Cholesky plus QR nuisance projection"
            observed_norm, reference_norm = float(np.linalg.norm(fixed_profiled)), float(np.linalg.norm(reference))
            np.testing.assert_allclose(observed_norm, reference_norm, rtol=2e-11, atol=1e-11)
            record = {"job_id": case["job_id"], "covariance_model": model["id"],
                "covariance_qualification": model["qualification"], "whitening_group": group,
                "source_npz": {"path": case["npz_path"], "sha256": case["npz_sha256"]},
                "source_json": {"path": case["json_path"], "sha256": case["json_sha256"]},
                "source_context": case["context"], "target": result,
                "reference_offset_reproduction_maxabs_kJy_sr": case["reference_offset_reproduction_maxabs_kJy_sr"],
                "raw_weighted_template_norm": raw_norm, "profiled_template_norm": profiled_norm,
                "retained_norm_fraction": profiled_norm/raw_norm if raw_norm else None,
                "fixed_amplitude1_descriptive_residual_sum_squares": observed_norm**2,
                "fitted_descriptive_residual_sum_squares": None if result["estimate"] is None else
                    float(np.linalg.norm(reduced.b-reduced.M[:, 0]*result["estimate"][0])**2),
                "projection_parity": {"reference": parity_reference, "absolute_norm_difference": abs(observed_norm-reference_norm),
                    "rtol": 2e-11, "atol": 1e-11, "result": "pass_scoped"},
                "claim_tier": "source_bound_working_template_diagnostic", "physical_Pi": None,
                "physical_family_inference": "not_supplied_by_fixed_template_amplitude"}
            results.append(record)
            matrices[case["job_id"]+"_A"] = A
            matrices[case["job_id"]+"_y"] = y
    summary = {"schema": "htt.r152.firas_identifiability_application.1", "source_lock": lock_id,
        "source_base_commit": lock.get("base_commit"), "declared_case_count": len(all_cases),
        "selected_case_count": len(cases), "explicit_subset": case_ids is not None,
        "covariance_context_count": len(contexts), "result_count": len(results),
        "whitening_preparations": len(plans), "whitening_reuse_count": len(results)-len(plans),
        "status_counts": dict(Counter(row["target"]["status"] for row in results)),
        "covariance_contexts": [{k: v for k, v in context.items() if k != "C"} for context in contexts],
        "groups": list(groups.values()), "results": results,
        "verified_consumed_sources": list(verified.values()),
        "scope": "nominal-frequency fixed-template geometry and conditional working covariance; no calibrated cosmological likelihood or detection",
        "native_runs_started": 0, "historical_inputs_modified": False, "runtime_seconds": time.perf_counter()-started,
        "implementation": {"adapter_sha256": _sha(Path(__file__)),
            "physical_identifiability_sha256": _sha(Path(sys.modules[prepare_nuisance.__module__].__file__)),
            "spectral_moments_source_sha256": index["htt/obsstat/spectral_moments.py"]["sha256"]}}
    # Serialization is checked before creating the result directory.
    text = json.dumps(summary, indent=2, allow_nan=False)+"\n"
    out.mkdir(parents=True, exist_ok=False)
    (out/"FIRAS_IDENTIFIABILITY.json").write_text(text, encoding="utf-8")
    np.savez(out/"FIRAS_IDENTIFIABILITY_MATRICES.npz", **matrices)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-lock", type=Path, required=True)
    parser.add_argument("--case-id", action="append", default=None)
    args = parser.parse_args(argv)
    result = run(args.repo_root, args.output_dir, args.source_lock, case_ids=args.case_id)
    print(json.dumps({key: result[key] for key in ("selected_case_count", "covariance_context_count", "result_count",
        "whitening_preparations", "whitening_reuse_count", "status_counts")}, indent=2))


if __name__ == "__main__":
    main()
