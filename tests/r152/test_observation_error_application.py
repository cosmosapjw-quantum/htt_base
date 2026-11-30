"""Source-bound working-law adapter checks, independent of its Gaussian formulas."""
import copy
import importlib.util
import json
import math
from pathlib import Path
import shutil

import numpy as np
import pytest

from scripts.r152 import firas_identifiability as firas
from scripts.r152 import observation_error_application as application


def fixture(tmp_path):
    # Reuse the immutable source fixture; its templates and AR1 covariance are
    # explicitly synthetic, while the official 43-row table is byte-identical.
    spec = importlib.util.spec_from_file_location("r152_frozen_source_fixture", Path(__file__).with_name("test_identifiability.py"))
    source_tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source_tests)
    root, lock = source_tests.firas_fixture(tmp_path)
    directory = tmp_path/"firas"
    firas.run(root, directory, lock)
    return root, lock, directory


def test_actual_source_contract_gaussian_covariance_and_mean_formulas(tmp_path):
    root, lock, source = fixture(tmp_path)
    result = application.run(root, lock, source, tmp_path/"observation")
    assert (result["selected_case_count"], result["covariance_model_count"],
            result["covariance_comparison_count"], result["pointwise_covariance_record_count"],
            result["mean_shift_record_count"]) == (2, 2, 1, 2, 4)
    assert result["law_kind"] == "working_gaussian"
    assert result["uniform_spectral_error_budget"]["budget"] is None
    assert result["posterior_TV_upper"] is None and result["physical_Pi"] is None
    assert result["native_runs_started"] == 0
    sigma = np.loadtxt(root/firas.TABLE)[:, 3]
    C = np.diag(sigma**2)
    Q = .2**np.abs(np.arange(43)[:, None]-np.arange(43)[None, :])
    Ct = Q*np.outer(sigma, sigma)
    covariance = result["covariance_comparisons"][0]
    for key, c, ct in (("forward", C, Ct), ("reverse", Ct, C)):
        expected = (np.trace(np.linalg.solve(ct, c))-43+np.linalg.slogdet(ct)[1]-np.linalg.slogdet(c)[1])/2
        np.testing.assert_allclose(covariance[key]["KL_nats"], expected, rtol=1e-12, atol=1e-13)
        assert covariance[key]["mean_KL_nats"] == 0
        assert covariance[key]["context"]["law_kind"] == "working_gaussian"
    np.testing.assert_allclose(sorted(covariance["forward"]["relative_covariance_eigenvalues"]),
                               np.linalg.eigvalsh(Q), rtol=1e-13, atol=1e-13)
    np.testing.assert_allclose(covariance["forward"]["rho"], np.max(np.abs(np.linalg.eigvalsh(Q)-1)), rtol=1e-13)
    with np.load(source/"FIRAS_IDENTIFIABILITY_MATRICES.npz", allow_pickle=False) as arrays:
        for row in result["mean_shift_records"]:
            A = arrays[row["job_id"]+"_A"][:, 0]
            y = arrays[row["job_id"]+"_y"]
            c = C if row["covariance_model"] == "diagonal_working_metric" else Ct
            q = float(A@np.linalg.solve(c, A))
            comparison = row["comparison"]
            np.testing.assert_allclose(comparison["KL_nats"], q/2, rtol=1e-12)
            np.testing.assert_allclose(comparison["same_covariance_Gaussian_TV"], math.erf(math.sqrt(q)/math.sqrt(8)), rtol=1e-12)
            np.testing.assert_allclose(comparison["log_likelihood_ratio_alternate_over_reference"],
                                       y@np.linalg.solve(c, A)-q/2, rtol=1e-12, atol=1e-12)
        for row in result["pointwise_covariance_records"]:
            residual = arrays[row["job_id"]+"_y"]-arrays[row["job_id"]+"_A"][:, 0]
            expected = (residual@np.linalg.solve(C, residual)-residual@np.linalg.solve(Ct, residual)
                        -np.linalg.slogdet(Ct)[1]+np.linalg.slogdet(C)[1])/2
            np.testing.assert_allclose(row["forward"]["log_likelihood_ratio_alternate_over_reference"], expected, rtol=1e-12, atol=1e-11)
            np.testing.assert_allclose(row["reverse"]["log_likelihood_ratio_alternate_over_reference"], -expected, rtol=1e-12, atol=1e-11)
    json.dumps(result, allow_nan=False)


def test_source_tamper_is_rejected_before_output(tmp_path):
    root, lock, source = fixture(tmp_path)
    with (root/firas.TABLE).open("ab") as file:
        file.write(b"\n")
    output = tmp_path/"observation"
    with pytest.raises(ValueError, match="SHA256"):
        application.run(root, lock, source, output)
    assert not output.exists()


def test_saved_matrix_tamper_is_rejected_before_output(tmp_path):
    root, lock, source = fixture(tmp_path)
    path = source/"FIRAS_IDENTIFIABILITY_MATRICES.npz"
    with np.load(path, allow_pickle=False) as loaded:
        arrays = {key: loaded[key].copy() for key in loaded.files}
    arrays["fixture_signal_A"][0, 0] += 1
    np.savez(path, **arrays)
    output = tmp_path/"observation"
    with pytest.raises(ValueError, match="FIRAS output matrix differs"):
        application.run(root, lock, source, output)
    assert not output.exists()


def test_replay_metadata_preserves_bytes_and_scientific_identity(tmp_path):
    root, lock, source = fixture(tmp_path)
    first = application.run(root, lock, source, tmp_path/"first")
    second_source = tmp_path/"second_firas"
    shutil.copytree(source, second_source)
    path = second_source/"FIRAS_IDENTIFIABILITY.json"
    report = json.loads(path.read_text())
    report["runtime_seconds"] += 1
    path.write_text(json.dumps(report, indent=2)+"\n")
    second = application.run(root, lock, second_source, tmp_path/"second")
    assert first["firas_input"]["report_sha256"] != second["firas_input"]["report_sha256"]
    assert first["firas_input"]["report_scientific_payload_sha256"] == second["firas_input"]["report_scientific_payload_sha256"]
    normalized = []
    for result in (first, second):
        value = copy.deepcopy(result)
        del value["runtime_seconds"]
        del value["firas_input"]["report_sha256"]
        normalized.append(value)
    assert normalized[0] == normalized[1]
