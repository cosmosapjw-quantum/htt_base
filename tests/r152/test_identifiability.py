"""Independent linear identities and geometric witnesses for R152."""
import json
from pathlib import Path

import numpy as np
import pytest

from htt.obsstat.physical_identifiability import RankPolicy, prepare_nuisance, ellipsoid_fiber_support


def plan(B, C, **kw):
    B = np.asarray(B, float)
    meta = {"source_id": "declared_exact_fixture", "frame_id": "same_frame",
            "observation_units": ["y"]*B.shape[0], "nuisance_units": ["eta"]*B.shape[1]}
    return prepare_nuisance(B, C, covariance_semantics="qualified_covariance", source_metadata=meta, **kw)


def solve(p, A, y, L):
    A, L = np.asarray(A, float), np.asarray(L, float)
    return p.solve(A, y, L, state_units=["z"]*A.shape[1], target_units=["target"]*L.shape[0])


def anchor(op, rhs, direction, center, shape, **kw):
    return ellipsoid_fiber_support(op, rhs, direction, center, shape,
        source_metadata={"source_id": "exact_fixture", "anchor_id": "supplied_ball", "anchor_authority": "declared_mathematical_example"},
        state_units=["dimensionless"]*len(center), target_unit="dimensionless", **kw)


def test_shared_nuisance_blue_retains_actual_cross_covariance():
    p = plan([[1], [1]], [[4, 1], [1, 1]])
    r = solve(p, [[1], [0]], [8, 5], [[1]])
    np.testing.assert_allclose(r["estimate"], [3], atol=2e-14)
    np.testing.assert_allclose(r["covariance"], [[3]], atol=2e-14)
    assert r["target_descends"] is True
    diag = solve(plan([[1], [1]], np.diag([4, 1])), [[1], [0]], [8, 5], [[1]])
    np.testing.assert_allclose(diag["covariance"], [[5]], atol=2e-14)


def test_missing_covariance_is_rejected_not_imputed():
    with pytest.raises(ValueError, match="missing"):
        plan([[1], [1]], None)
    with pytest.raises(ValueError, match="finite"):
        plan([[1], [1]], [[4, np.nan], [np.nan, 1]])


def test_independently_free_nuisance_changes_identifiability():
    r = solve(plan(np.eye(2), [[4, 1], [1, 1]]), [[1], [0]], [8, 5], [[1]])
    assert r["target_descends"] is False
    assert r["estimate"] is None and r["covariance"] is None


def test_rank_deficient_nuisance_keeps_the_same_span():
    B = np.array([[1, 2, 0], [1, 2, 0]], float)
    r = solve(plan(B, [[4, 1], [1, 1]]), [[1], [0]], [8, 5], [[1]])
    np.testing.assert_allclose(r["estimate"], [3], atol=3e-14)
    np.testing.assert_allclose(r["covariance"], [[3]], atol=3e-14)


def test_full_and_hidden_targets_are_not_mixed():
    r = solve(plan(np.empty((1, 0)), [[1]]), [[1, 0]], [2], np.eye(2))
    assert r["estimable_rows_at_declared_rank"] == [True, False]
    assert r["estimate"] is None
    visible = solve(plan(np.empty((1, 0)), [[1]]), [[1, 0]], [2], [[1, 0]])
    assert visible["estimate"] == [2]


def test_nonorthogonal_state_chart_preserves_estimated_target():
    A = np.array([[2, 0, 0], [0, 1, 0]], float)
    L = np.array([[1, 1, 0]], float)
    T = np.array([[2, 1, 1], [0, 1, 0], [0, 0, 3]], float)
    p = plan(np.empty((2, 0)), np.eye(2))
    before = solve(p, A, [1, 1], L)
    after = solve(p, A@np.linalg.inv(T), [1, 1], L@np.linalg.inv(T))
    np.testing.assert_allclose(before["estimate"], after["estimate"], atol=2e-14)
    np.testing.assert_allclose(before["covariance"], after["covariance"], atol=2e-14)


def test_singular_noise_requires_specific_authority():
    with pytest.raises(ValueError, match="noise_free_authority"):
        plan([[1], [1]], np.ones((2, 2)))


def test_common_mode_singular_noise_gives_exact_contrast():
    p = plan([[1], [1]], np.ones((2, 2)), noise_free_authority="same_additive_error_exactly")
    r = solve(p, [[1], [0]], [8, 5], [[1]])
    np.testing.assert_allclose(r["estimate"], [3], atol=1e-14)
    np.testing.assert_array_equal(r["covariance"], [[0]])
    assert p.as_dict()["noise_free_channel_count"] == 1
    assert r["reduction"]["exact_constraint_rank"] == 1


def test_singular_exact_second_coordinate_and_noisy_first():
    p = plan(np.empty((2, 0)), np.diag([1, 0]), noise_free_authority="second_coordinate_exact")
    r = solve(p, np.eye(2), [3, 4], np.eye(2))
    np.testing.assert_allclose(r["estimate"], [3, 4], atol=1e-14)
    np.testing.assert_allclose(r["covariance"], np.diag([1, 0]), atol=1e-14)


def test_exact_observation_calibrates_nuisance_before_noisy_fit():
    p = plan([[1], [1]], np.diag([0, 1]), noise_free_authority="first_observation_exact")
    # y0=z+eta, y1=2z+eta+e -> zhat=y1-y0, Var=1.
    r = solve(p, [[1], [2]], [7, 10], [[1]])
    np.testing.assert_allclose(r["estimate"], [3], atol=1e-14)
    np.testing.assert_allclose(r["covariance"], [[1]], atol=1e-14)


def test_incompatible_noise_free_data_are_not_discarded():
    p = plan(np.empty((2, 0)), np.diag([1, 0]), noise_free_authority="second_row_exact_zero")
    r = solve(p, [[1], [0]], [2, 1], [[1]])
    assert r["status"] == "incompatible_exact_constraint"
    assert r["estimate"] is None
    assert r["reduction"]["exact_constraint_residual_norm"] == 1


def test_all_zero_covariance_is_an_exact_system():
    p = plan(np.empty((2, 0)), np.zeros((2, 2)), noise_free_authority="all_equations_exact")
    r = solve(p, [[1], [2]], [3, 6], [[1]])
    np.testing.assert_allclose(r["estimate"], [3], atol=2e-14)
    np.testing.assert_array_equal(r["covariance"], [[0]])
    bad = solve(p, [[1], [2]], [3, 7], [[1]])
    assert bad["status"] == "incompatible_exact_constraint"


@pytest.mark.parametrize("B,C", [([[1], [1]], [[1, 2], [2, 1]]), ([[1], [1]], [[1, .5], [.2, 1]])])
def test_invalid_covariance_is_rejected(B, C):
    with pytest.raises(ValueError):
        plan(B, C, noise_free_authority="not_a_license_for_indefinite_covariance")


def test_small_positive_variance_is_not_automatically_zero_noise():
    p = plan(np.empty((2, 0)), np.diag([1, 1e-20]))
    assert p.as_dict()["covariance_mode"] == "positive_definite"
    r = solve(p, np.eye(2), [2, 3], [[0, 1]])
    np.testing.assert_allclose(r["covariance"], [[1e-20]], atol=0, rtol=1e-14)


def test_near_nuisance_alias_does_not_gain_rank_by_rescaling_residual():
    p = plan([[1], [0]], np.eye(2))
    r = solve(p, [[1], [1e-18]], [1, 2], [[1]])
    assert r["status"] == "numerically_unresolved_target"
    assert r["estimate"] is None
    assert r["reduction"]["singular_values"][0] == 1e-18
    assert r["reduction"]["rank_threshold"] > 1e-18


def test_tiny_target_is_not_zero_by_an_absolute_tolerance():
    r = solve(plan(np.empty((1, 0)), [[1]]), [[0]], [1], [[1e-100]])
    assert r["target_descends"] is False


def test_empty_observation_and_empty_parameter_dimensions():
    p = plan(np.empty((0, 0)), np.empty((0, 0)))
    r = solve(p, np.empty((0, 2)), [], [[1, 0]])
    assert r["estimate"] is None
    zero = solve(p, np.empty((0, 2)), [], [[0, 0]])
    assert zero["estimate"] == [0] and zero["covariance"] == [[0]]
    none = solve(p, np.empty((0, 0)), [], np.empty((1, 0)))
    assert none["estimate"] == [0] and none["covariance"] == [[0]]


def test_affine_residual_interval_has_attaining_witnesses():
    p = plan(np.empty((2, 0)), np.eye(2))
    red = p.reduce([[2, 0, 0], [0, 1, 0]], [1, 1], state_units=["z"]*3)
    r = red.interval([1, 1, 0], .6, target_unit="z")
    radius = .6*np.sqrt(1.25)
    np.testing.assert_allclose(r["interval"], [1.5-radius, 1.5+radius], atol=2e-14)
    for sign, key in ((-1, "lower_witness"), (1, "upper_witness")):
        z = np.asarray(r[key])
        np.testing.assert_allclose(np.linalg.norm(np.array([[2, 0, 0], [0, 1, 0]])@z-[1, 1]), .6, atol=1e-14)
        np.testing.assert_allclose(np.array([1, 1, 0])@z, 1.5+sign*radius, atol=1e-14)
    hidden = red.interval([0, 0, 1], .6, target_unit="z")
    assert hidden["status"] == "unbounded_target"


def test_residual_budget_incompatibility_and_boundary_authority():
    red = plan(np.empty((2, 0)), np.eye(2)).reduce([[1], [0]], [.6, .8], state_units=["z"])
    assert red.interval([1], .7, target_unit="z")["status"] == "empty_fiber"
    assert red.interval([1], .8, target_unit="z")["status"] == "boundary_numerically_unresolved"
    boundary = red.interval([1], .8, target_unit="z", boundary_authority="exact_rational_4_over_5")
    np.testing.assert_allclose(boundary["interval"], [.6, .6], atol=1e-14)


def test_ellipsoid_sharp_disk_support_and_dual():
    r = anchor([[1, 0]], [.6], [0, 1], [0, 0], np.eye(2))
    np.testing.assert_allclose(r["interval"], [-.8, .8], atol=1e-14)
    np.testing.assert_allclose(r["witness"], [.6, .8], atol=1e-14)
    np.testing.assert_allclose(r["dual"]["parameter"], [-.75], atol=1e-14)
    assert abs(r["dual"]["gap"]) < 1e-14


def test_rank_deficient_anchor_range_and_norm_incompatibilities():
    op = [[1, 0, 0], [0, 0, 0]]
    good = anchor(op, [.6, 0], [0, 1, 0], [0, 0, 0], np.eye(3))
    np.testing.assert_allclose(good["interval"], [-.8, .8], atol=1e-14)
    assert anchor(op, [.6, 1], [0, 1, 0], [0, 0, 0], np.eye(3))["status"] == "empty_fiber"
    assert anchor(op, [1.2, 0], [0, 1, 0], [0, 0, 0], np.eye(3))["status"] == "empty_fiber"


def test_ellipsoid_boundary_is_explicit_and_dual_need_not_attain():
    args = ([[1, 0]], [1], [0, 1], [0, 0], np.eye(2))
    assert anchor(*args)["status"] == "boundary_numerically_unresolved"
    r = anchor(*args, boundary_authority="known_exact_boundary_z1_equals_1")
    assert r["interval"] == [0, 0]
    assert r["dual"] is None


def test_rectangular_anchor_with_constant_objective_and_empty_constraints():
    r = anchor(np.empty((0, 2)), [], [0, 1], [2, 3], [[1], [0]])
    assert r["interval"] == [3, 3]
    point = anchor([[1, 0]], [2], [1, 1], [2, 3], np.empty((2, 0)))
    assert point["interval"] == [5, 5]


def test_inputs_are_copied_and_results_are_json_finite():
    B, C = np.array([[1], [1.]]), np.array([[4., 1], [1, 1]])
    p = plan(B, C)
    B[:] = 0
    C[:] = 0
    r = solve(p, [[1], [0]], [8, 5], [[1]])
    np.testing.assert_allclose(r["estimate"], [3], atol=1e-14)
    json.dumps(r, allow_nan=False)
    with pytest.raises(ValueError):
        p.C[0, 0] = 100


def test_source_units_and_working_semantics_are_required_and_preserved():
    with pytest.raises(ValueError, match="source_id"):
        prepare_nuisance(np.empty((1, 0)), [[1]], covariance_semantics="working_metric", source_metadata={})
    p = prepare_nuisance(np.empty((1, 0)), [[4]], covariance_semantics="working_metric",
        source_metadata={"source_id": "official_table", "frame_id": "host", "observation_units": "kJy/sr", "nuisance_units": []})
    r = p.solve([[2]], [6], [[1]], state_units=["dimensionless"], target_units=["amplitude"])
    assert r["covariance_semantics"] == "working_conditional_covariance"
    assert r["physical_parameter_covariance_automatically_qualified"] is False
    assert r["physical_Pi"] is None

# Original NASA public-domain table bytes, pinned to FIRAS_SHA256.
# The templates constructed below are explicitly synthetic test fixtures.
_FIRAS_B64 = "IyBDT0JFL0ZJUkFTIENNQiBtb25vcG9sZSBzcGVjdHJ1bQojIFJlZmVyZW5jZTEgPSBUYWJsZSA0IG9mIEZpeHNlbiBldCBhbC4gMTk5NiBBcEogNDczLCA1NzYuCiMgUmVmZXJlbmNlMiA9IEZpeHNlbiAmIE1hdGhlciAyMDAyIEFwSiA1ODEsIDgxNy4KIyBDb2x1bW4gMSA9IGZyZXF1ZW5jeSBmcm9tIFRhYmxlIDQgb2YgRml4c2VuIGV0IGFsLiwgdW5pdHMgPSBjbV4tMQojIENvbHVtbiAyID0gRklSQVMgbW9ub3BvbGUgc3BlY3RydW0gY29tcHV0ZWQgYXMgdGhlIHN1bQojICAgICAgICAgICAgIG9mIGEgMi43MjUgSyBCQiBzcGVjdHJ1bSBhbmQgdGhlCiMgICAgICAgICAgICAgcmVzaWR1YWwgaW4gY29sdW1uIDMsIHVuaXRzID0gTUp5L3NyCiMgQ29sdW1uIDMgPSByZXNpZHVhbCBtb25vcG9sZSBzcGVjdHJ1bSBmcm9tIFRhYmxlIDQgb2YgRml4c2VuIGV0IGFsLiwKIyAgICAgICAgICAgICB1bml0cyA9IGtKeS9zcgojIENvbHVtbiA0ID0gc3BlY3RydW0gdW5jZXJ0YWludHkgKDEtc2lnbWEpIGZyb20gVGFibGUgNCBvZiBGaXhzZW4gZXQgYWwuLAojICAgICAgICAgICAgIHVuaXRzID0ga0p5L3NyCiMgQ29sdW1uIDUgPSBtb2RlbGVkIEdhbGF4eSBzcGVjdHJ1bSBhdCB0aGUgR2FsYWN0aWMgcG9sZXMgZnJvbSBUYWJsZSA0IG9mCiMgICAgICAgICAgICAgRml4c2VuIGV0IGFsLiwgdW5pdHMgPSBrSnkvc3IKIwojIAojIFJldmlzaW9uIEhpc3Rvcnk6IAojICB2MSAgOiBpbml0aWFsIHJlbGVhc2UsIE1heSAyMDA1CiMgCiAgMi4yNyAgIDIwMC43MjMgICAgICA1ICAgICAxNCAgICAgIDQKICAyLjcyICAgMjQ5LjUwOCAgICAgIDkgICAgIDE5ICAgICAgMwogIDMuMTggICAyOTMuMDI0ICAgICAxNSAgICAgMjUgICAgIC0xCiAgMy42MyAgIDMyNy43NzAgICAgICA0ICAgICAyMyAgICAgLTEKICA0LjA4ICAgMzU0LjA4MSAgICAgMTkgICAgIDIyICAgICAgMwogIDQuNTQgICAzNzIuMDc5ICAgIC0zMCAgICAgMjEgICAgICA2CiAgNC45OSAgIDM4MS40OTMgICAgLTMwICAgICAxOCAgICAgIDgKICA1LjQ1ICAgMzgzLjQ3OCAgICAtMTAgICAgIDE4ICAgICAgOAogIDUuOTAgICAzNzguOTAxICAgICAzMiAgICAgMTYgICAgIDEwCiAgNi4zNSAgIDM2OC44MzMgICAgICA0ICAgICAxNCAgICAgMTAKICA2LjgxICAgMzU0LjA2MyAgICAgLTIgICAgIDEzICAgICAxMgogIDcuMjYgICAzMzYuMjc4ICAgICAxMyAgICAgMTIgICAgIDIwCiAgNy43MSAgIDMxNi4wNzYgICAgLTIyICAgICAxMSAgICAgMjUKICA4LjE3ICAgMjkzLjkyNCAgICAgIDggICAgIDEwICAgICAzMAogIDguNjIgICAyNzEuNDMyICAgICAgOCAgICAgMTEgICAgIDM2CiAgOS4wOCAgIDI0OC4yMzkgICAgLTIxICAgICAxMiAgICAgNDEKICA5LjUzICAgMjI1Ljk0MCAgICAgIDkgICAgIDE0ICAgICA0NgogIDkuOTggICAyMDQuMzI3ICAgICAxMiAgICAgMTYgICAgIDU3CiAxMC40NCAgIDE4My4yNjIgICAgIDExICAgICAxOCAgICAgNjUKIDEwLjg5ICAgMTYzLjgzMCAgICAtMjkgICAgIDIyICAgICA3MwogMTEuMzQgICAxNDUuNzUwICAgIC00NiAgICAgMjIgICAgIDkzCiAxMS44MCAgIDEyOC44MzUgICAgIDU4ICAgICAyMyAgICAgOTgKIDEyLjI1ICAgMTEzLjU2OCAgICAgIDYgICAgIDIzICAgIDEwNQogMTIuNzEgICAgOTkuNDUxICAgICAtNiAgICAgMjMgICAgMTIxCiAxMy4xNiAgICA4Ny4wMzYgICAgICA2ICAgICAyMiAgICAxMzUKIDEzLjYxICAgIDc1Ljg3NiAgICAtMTcgICAgIDIxICAgIDE0NwogMTQuMDcgICAgNjUuNzY2ICAgICAgNiAgICAgMjAgICAgMTYwCiAxNC41MiAgICA1Ny4wMDggICAgIDI2ICAgICAxOSAgICAxNzgKIDE0Ljk3ICAgIDQ5LjIyMyAgICAtMTIgICAgIDE5ICAgIDE5OQogMTUuNDMgICAgNDIuMjY3ICAgIC0xOSAgICAgMTkgICAgMjIxCiAxNS44OCAgICAzNi4zNTIgICAgICA4ICAgICAyMSAgICAyMjcKIDE2LjM0ICAgIDMxLjA2MiAgICAgIDcgICAgIDIzICAgIDI1MAogMTYuNzkgICAgMjYuNTgwICAgICAxNCAgICAgMjYgICAgMjc1CiAxNy4yNCAgICAyMi42NDQgICAgLTMzICAgICAyOCAgICAyOTUKIDE3LjcwICAgIDE5LjI1NSAgICAgIDYgICAgIDMwICAgIDMxMgogMTguMTUgICAgMTYuMzkxICAgICAyNiAgICAgMzIgICAgMzM2CiAxOC42MSAgICAxMy44MTEgICAgLTI2ICAgICAzMyAgICAzNjMKIDE5LjA2ICAgIDExLjcxNiAgICAgLTYgICAgIDM1ICAgIDQwNQogMTkuNTEgICAgIDkuOTIxICAgICAgOCAgICAgNDEgICAgNDIxCiAxOS45NyAgICAgOC4zNjQgICAgIDI2ICAgICA1NSAgICA0MzUKIDIwLjQyICAgICA3LjA4NyAgICAgNTcgICAgIDg4ICAgIDQ3NwogMjAuODcgICAgIDUuODAxICAgLTExNiAgICAxNTUgICAgNTE5CiAyMS4zMyAgICAgNC41MjMgICAtNDMyICAgIDI4MiAgICA1NzMK"


def firas_fixture(tmp_path):
    import base64
    import hashlib
    import sys
    from scripts.r152 import firas_identifiability as app
    from htt.obsstat.spectral_moments import planck_derivatives, planck_shift_difference
    root = tmp_path/"repository"
    root.mkdir()
    table_path = root/app.TABLE
    table_path.parent.mkdir(parents=True)
    table_path.write_bytes(base64.b64decode(_FIRAS_B64))
    table = np.loadtxt(table_path)
    assert hashlib.sha256(table_path.read_bytes()).hexdigest() == app.FIRAS_SHA256
    src = Path(sys.modules[planck_derivatives.__module__].__file__)
    for rel in app.SOURCE_CODES:
        p = root/rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(src.read_bytes() if rel.endswith("spectral_moments.py") else b"# Declared test source only.\n")
    nu, sigma, tref = 100*app.C_LIGHT*table[:, 0], table[:, 3], 2.72548
    pref = 2*app.H_PLANCK*nu**3/(app.C_LIGHT**2*1e-23)
    x = app.H_PLANCK*nu/(app.K_BOLTZMANN*tref)
    bb = pref*planck_derivatives(x, 1)[0]
    offset = pref*planck_shift_difference(app.H_PLANCK*nu/(app.K_BOLTZMANN*2.725), np.log(tref/2.725))
    jobs = ["fixture_signal", "fixture_alias"]
    for job, a in zip(jobs, (np.linspace(-10, 10, 43)**2, bb*1e-10)):
        folder = root/app.BASE/"RESULTS"/job/"attempt_0000"
        folder.mkdir(parents=True)
        model = a+offset
        np.savez(folder/"FIRAS.npz", firas_frequency_Hz=nu, firas_released_residual_kJy_sr=table[:, 2],
            firas_sigma_kJy_sr=sigma, firas_galactic_template_kJy_sr=table[:, 4],
            model_native_reference_residual_kJy_sr=a, declared_reference_temperature_offset_kJy_sr=offset,
            model_released_reference_residual_kJy_sr=model, released_minus_model_kJy_sr=table[:, 2]-model)
        (folder/"FIRAS.json").write_text(json.dumps({"schema": "explicit_synthetic_template_test_fixture",
            "source": {"sha256": app.FIRAS_SHA256}, "reference_temperature_K": tref,
            "released_reference_temperature_K": 2.725, "order": 6, "center": "intensity",
            "angular_average": "synthetic fixed-template fixture", "observer_frame": "synthetic_fixture_frame"}))
    (root/app.PLAN).write_text(json.dumps({"jobs": [{"id": job} for job in jobs]}))
    corr_rel = "covariance_fixture.json"
    (root/corr_rel).write_text(json.dumps({"lag_correlations": (.2**np.arange(43)).tolist(),
        "table_sha256": app.FIRAS_SHA256, "scope": "synthetic AR1 test covariance, not published FIRAS values"}))
    files = [{"path": str(p.relative_to(root)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
              "bytes": p.stat().st_size} for p in sorted(root.rglob("*")) if p.is_file()]
    corr_sha = next(x["sha256"] for x in files if x["path"] == corr_rel)
    lock = {"schema": "htt.r152.application_source_lock.1", "base_commit": "explicit_test_fixture", "files": files,
        "covariance_models": [{"id": "ar1_fixture", "kind": "lag_correlation", "path": corr_rel,
            "sha256": corr_sha, "coefficients_key": "lag_correlations", "qualification": "synthetic_covariance_fixture"}]}
    return root, lock


def test_firas_adapter_source_locked_metrics_reuse_and_projection_parity(tmp_path):
    from scripts.r152.firas_identifiability import run
    root, lock = firas_fixture(tmp_path)
    out = tmp_path/"results"
    result = run(root, out, lock)
    assert (result["selected_case_count"], result["covariance_context_count"], result["result_count"]) == (2, 2, 4)
    assert result["whitening_preparations"] == 2 and result["whitening_reuse_count"] == 2
    for row in result["results"]:
        assert row["projection_parity"]["result"] == "pass_scoped"
        assert row["physical_Pi"] is None
        if row["job_id"] == "fixture_alias":
            assert row["target"]["estimate"] is None
        else:
            assert row["target"]["status"] == "estimable_at_declared_rank"
    json.dumps(result, allow_nan=False)
    assert (out/"FIRAS_IDENTIFIABILITY.json").is_file()
    with pytest.raises(FileExistsError):
        run(root, out, lock)


def test_firas_adapter_rejects_changed_source_before_writing(tmp_path):
    from scripts.r152.firas_identifiability import run, TABLE
    root, lock = firas_fixture(tmp_path)
    with (root/TABLE).open("ab") as f:
        f.write(b"\n")
    out = tmp_path/"results"
    with pytest.raises(ValueError, match="SHA256"):
        run(root, out, lock)
    assert not out.exists()


def test_firas_adapter_semantic_sigma_change_is_rejected_even_if_relocked(tmp_path):
    import hashlib
    from scripts.r152.firas_identifiability import run
    root, lock = firas_fixture(tmp_path)
    row = next(x for x in lock["files"] if "fixture_signal" in x["path"] and x["path"].endswith("FIRAS.npz"))
    path = root/row["path"]
    with np.load(path, allow_pickle=False) as loaded:
        arrays = {key: loaded[key].copy() for key in loaded.files}
    arrays["firas_sigma_kJy_sr"][0] *= 1.1
    np.savez(path, **arrays)
    row.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size)
    with pytest.raises(ValueError, match="exact released source array differs"):
        run(root, tmp_path/"results", lock)


def test_firas_adapter_does_not_silently_drop_locked_plan_jobs(tmp_path):
    from scripts.r152.firas_identifiability import run
    root, lock = firas_fixture(tmp_path)
    lock["files"] = [x for x in lock["files"] if not ("fixture_alias" in x["path"] and x["path"].endswith("FIRAS.npz"))]
    with pytest.raises(ValueError, match="plan job set"):
        run(root, tmp_path/"results", lock)


def test_lag_covariance_uses_bin_ordinal_not_printed_frequency_spacing(tmp_path):
    from scripts.r152.firas_identifiability import covariance_contexts, _lock_index, TABLE
    root, lock = firas_fixture(tmp_path)
    sigma = np.loadtxt(root/TABLE)[:, 3]
    contexts = covariance_contexts(root, lock, _lock_index(lock), sigma, {})
    C = contexts[1]["C"]
    assert np.array_equal(C, C.T)
    assert C[0, 33] == (.2**33)*(sigma[0]*sigma[33])
    assert C[12, 15] == (.2**3)*(sigma[12]*sigma[15])


def test_firas_adapter_respects_explicit_subset_without_claiming_all_jobs(tmp_path):
    from scripts.r152.firas_identifiability import run
    root, lock = firas_fixture(tmp_path)
    result = run(root, tmp_path/"results", lock, case_ids=["fixture_signal"])
    assert result["declared_case_count"] == 2
    assert result["selected_case_count"] == 1 and result["explicit_subset"] is True


def test_rotated_semidefinite_covariance_preserves_exact_state_coordinate():
    Q = np.array([[.6, 0, .8], [.8, 0, -.6], [0, 1, 0]])
    C = Q@np.diag([1, 2, 0])@Q.T
    z = np.array([3, 4, 5.])
    p = plan(np.empty((3, 0)), C, noise_free_authority="known_exact_rotated_nullspace")
    r = solve(p, Q, Q@z, np.eye(3))
    np.testing.assert_allclose(r["estimate"], z, atol=1e-13)
    np.testing.assert_allclose(r["covariance"], np.diag([1, 2, 0]), atol=1e-13)


def test_exact_linear_combination_is_not_lost_to_null_basis_roundoff():
    p = plan(np.empty((2, 0)), np.diag([0, 1]), noise_free_authority="first_row_exact")
    r = solve(p, [[.6, .7, 0], [0, 0, 1]], [2, 3], [[.6, .7, 0]])
    assert r["target_descends"] is True
    np.testing.assert_allclose(r["estimate"], [2], atol=1e-14)
    np.testing.assert_allclose(r["covariance"], [[0]], atol=1e-28)
