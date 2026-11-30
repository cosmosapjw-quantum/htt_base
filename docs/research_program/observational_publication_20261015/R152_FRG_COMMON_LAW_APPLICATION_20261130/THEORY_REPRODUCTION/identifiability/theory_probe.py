#!/usr/bin/env python3
"""R152 bounded theory discriminator; no native solver or production mutation.

The only source-data computation is a descriptive fixed-template projection of
three already stored R151 spectra against the pinned 43-row FIRAS release.
"""
from pathlib import Path
import hashlib
import json
import platform
import sys

import numpy as np
import sympy as sp

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources"
BASE = SOURCES / "docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130"
sys.path[:0] = [str(SOURCES / "htt/obsstat"), str(SOURCES / "scripts/r151")]
from spectral_moments import planck_derivatives
from bandpasses import H_PLANCK, K_BOLTZMANN, C_LIGHT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_cases():
    checks = []

    def add(name, condition, values):
        if not bool(condition):
            raise AssertionError(name)
        checks.append({"id": name, "result": "pass_scoped", "domain": "exact_rational_or_algebraic", "values": values})

    A, B, C = sp.Matrix([1, 0]), sp.Matrix([1, 1]), sp.Matrix([[4, 1], [1, 1]])
    R = C.inv() - C.inv()*B*(B.T*C.inv()*B).pinv()*B.T*C.inv()
    information = A.T*R*A
    D = information.pinv()*A.T*R
    add("shared_nuisance_blue", D == sp.Matrix([[1, -1]]) and (D*C*D.T)[0] == 3,
        {"estimator": [1, -1], "variance": 3, "diagonal_replacement_variance": 5})

    # A singular common-mode noise law preserves the exact difference.
    Cs = sp.ones(2, 2)
    D = sp.Matrix([[1, -1]])
    Rnaive = Cs.pinv()-Cs.pinv()*B*(B.T*Cs.pinv()*B).pinv()*B.T*Cs.pinv()
    add("singular_common_noise_exact_contrast", D*A == sp.ones(1, 1) and D*B == sp.zeros(1, 1)
        and D*Cs*D.T == sp.zeros(1, 1) and Rnaive == sp.zeros(2, 2),
        {"target": "z=y1-y2", "variance": 0, "naive_Cplus_profile_information": 0})

    # Direct exact/noisy reduction in the singular model C=diag(1,0).
    E = sp.Matrix([[0, 1]])
    g = sp.Matrix([4])
    z0 = E.pinv()*g
    Z = sp.Matrix([1, 0])
    M = sp.Matrix([[1, 0]])
    G = M*Z
    L = sp.Matrix([[0, 1]])
    estimate = L*z0 + L*Z*G.pinv()*(sp.Matrix([3])-M*z0)
    variance = L*Z*(G.T*G).pinv()*Z.T*L.T
    add("singular_exact_second_coordinate", estimate == sp.Matrix([4]) and variance == sp.zeros(1, 1),
        {"C": [[1, 0], [0, 0]], "y": [3, 4], "target_estimate": 4, "target_variance": 0})
    Ebad = sp.zeros(1, 1)
    gbad = sp.Matrix([1])
    add("singular_incompatible_noise_free_data", Ebad*Ebad.pinv()*gbad != gbad,
        {"A": [[1], [0]], "C": [[1, 0], [0, 0]], "y": [2, 1], "status": "incompatible_exact_constraint"})

    # Ellipsoid exact fiber, including a redundant zero constraint.
    Dball = sp.Matrix([[1, 0, 0], [0, 0, 0]])
    d = sp.Matrix([sp.Rational(3, 5), 0])
    u0 = Dball.pinv()*d
    ell = sp.Matrix([0, 1, 0])
    ker = sp.eye(3)-Dball.pinv()*Dball
    upper = (ell.T*u0)[0] + sp.sqrt(1-u0.dot(u0))*sp.sqrt((ker*ell).dot(ker*ell))
    add("rank_deficient_anchor_fiber", Dball*u0 == d and upper == sp.Rational(4, 5),
        {"center": ["3/5", 0, 0], "hidden_interval": ["-4/5", "4/5"]})
    dbad = sp.Matrix([sp.Rational(3, 5), 1])
    add("anchor_range_incompatibility", Dball*Dball.pinv()*dbad != dbad,
        {"constraint": "zero row equals one", "status": "empty_fiber"})
    dface = sp.Matrix([1, 0])
    uface = Dball.pinv()*dface
    add("anchor_exact_boundary", uface.dot(uface) == 1,
        {"hidden_interval": [0, 0], "numeric_near_boundary_requires_separate_budget": True})

    # Nonzero fixed residual cannot be erased when a target is estimable.
    M2 = sp.Matrix([[1, 0], [0, 0]])
    b2 = sp.Matrix([sp.Rational(3, 5), sp.Rational(4, 5)])
    residual = (sp.eye(2)-M2*M2.pinv())*b2
    add("incompatible_residual_budget", residual.dot(residual) == sp.Rational(16, 25),
        {"minimum_residual_norm": "4/5", "rho_below_4_over_5": "empty", "rho_equal_4_over_5": "target1_singleton_3/5"})

    # A dual infimum may have no finite minimizer on an exact boundary fiber.
    v = sp.symbols("v", positive=True)
    expr = sp.sqrt(1+v*v)-v
    add("boundary_dual_nonattainment", sp.limit(expr, v, sp.oo) == 0 and expr.subs(v, 1)>0,
        {"unit_disk_constraint": "z1=1", "target": "z2", "support": 0,
         "dual_sequence": "sqrt(1+v^2)-v -> 0 as v -> infinity"})
    return checks


def source_application():
    table_path = BASE / "OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt"
    assert sha(table_path) == "df793c3dca09ebfa7dbc5aa0ec1951daa8884431bc30eff28a710d7516cf50fa"
    table = np.loadtxt(table_path)
    assert table.shape == (43, 5) and np.all(table[:, 3]>0)
    nu = 100*C_LIGHT*table[:, 0]
    sigma = table[:, 3]
    tref = 2.72548
    pref = 2*H_PLANCK*nu**3/(C_LIGHT**2*1e-23)
    basis = planck_derivatives(H_PLANCK*nu/(K_BOLTZMANN*tref), 1)
    B = np.column_stack((pref*basis[1]/tref, pref*basis[0], table[:, 4]))
    Bw = B/sigma[:, None]
    scales = np.linalg.norm(Bw, axis=0)
    U, singular, _ = np.linalg.svd(Bw/scales, full_matrices=True)
    rtol = 64*max(Bw.shape)*np.finfo(float).eps
    b_rank = int(np.sum(singular > rtol*singular[0]))
    assert b_rank == 3
    Q = U[:, b_rank:]
    records, matrices = [], {"frequency_Hz": nu, "sigma_kJy_sr": sigma,
        "C_work": np.diag(sigma*sigma), "B": B, "nuisance_complement": Q}
    all_columns = []
    for family in ("FLRW", "VIh", "VIIh"):
        job = family+"_actual_he30_s2048_l12_spec12_harmonic"
        src = BASE/"RESULTS"/job/"attempt_0000/FIRAS.npz"
        meta_path = src.with_suffix(".json")
        meta = json.loads(meta_path.read_text())
        assert meta["reference_temperature_K"] == tref and meta["order"] == 6
        assert meta["center"] == "intensity" and meta["nuisance_fit"]["performed"] is False
        with np.load(src, allow_pickle=False) as saved:
            np.testing.assert_array_equal(saved["firas_frequency_Hz"], nu)
            np.testing.assert_array_equal(saved["firas_sigma_kJy_sr"], sigma)
            np.testing.assert_array_equal(saved["firas_released_residual_kJy_sr"], table[:, 2])
            np.testing.assert_array_equal(saved["firas_galactic_template_kJy_sr"], table[:, 4])
            A = saved["model_native_reference_residual_kJy_sr"].copy()
            offset = saved["declared_reference_temperature_offset_kJy_sr"].copy()
            y = table[:, 2]-offset
            np.testing.assert_allclose(y-A, saved["released_minus_model_kJy_sr"], atol=1e-12, rtol=2e-15)
        aw = A/sigma
        m, b = Q.T@aw, Q.T@(y/sigma)
        raw_norm, norm = float(np.linalg.norm(aw)), float(np.linalg.norm(m))
        # This is a declared floating-point guard, not an uncertainty model or
        # a physical signal threshold. Keep the original column unmodified.
        guard = rtol*raw_norm
        separated = norm > guard
        alpha = float(m@b/(m@m)) if separated else None
        vwork = float(1/(m@m)) if separated else None
        rfit = b-m*alpha if separated else None
        coeff, _, rank, _ = np.linalg.lstsq(Bw/scales, (y-A)/sigma, rcond=None)
        equivalent = ((y-A)/sigma)-(Bw/scales)@coeff
        np.testing.assert_allclose(np.linalg.norm(equivalent), np.linalg.norm(b-m), rtol=1e-12, atol=1e-12)
        rec = {
            "job_id": job, "source_npz_sha256": sha(src), "source_json_sha256": sha(meta_path),
            "raw_weighted_norm": raw_norm, "profiled_weighted_norm": norm,
            "retained_norm_fraction": norm/raw_norm if raw_norm else None,
            "floating_point_guard_absolute": guard,
            "rank_at_declared_tolerance": int(separated),
            "exact_physical_rank": "not_certified_by_source_artifact",
            "target_assessment": "numerically_resolved_working_template" if separated else "numerical_nuisance_alias_no_amplitude_returned",
            "working_alpha": alpha, "working_covariance_scale": vwork,
            "descriptive_residual_sum_squares_fixed_alpha1": float(np.linalg.norm(b-m)**2),
            "descriptive_residual_sum_squares_fitted": float(rfit@rfit) if separated else None,
            "source_optional_nuisance_projection_agreement_abs": float(abs(np.linalg.norm(equivalent)-np.linalg.norm(b-m))),
            "source_optional_nuisance_rank": int(rank),
            "column_maxabs_kJy_sr": float(np.max(abs(A))),
            "claim_tier": "working_nominal_frequency_template_diagnostic",
            "physical_parameter_interpretation": "not_supplied",
            "physical_Pi": None,
        }
        records.append(rec)
        matrices.update({family+"_A": A, family+"_y": y, family+"_offset": offset,
                         family+"_M": m, family+"_b": b})
        all_columns.append(m)
    joint = np.column_stack(all_columns)
    sv_joint = np.linalg.svd(joint, compute_uv=False)
    corr = float(all_columns[1]@all_columns[2]/np.linalg.norm(all_columns[1])/np.linalg.norm(all_columns[2]))
    np.savez(HERE/"FIRAS_WORKING_MATRICES.npz", **matrices)
    return {
        "status": "numerically_checked_bounded_theory_prototype",
        "source_commit": "88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d",
        "observation_count": 43, "T_reference_K": tref, "release_T_K": 2.725,
        "response": "one stored native-reference intensity monopole template per separate fit; dimensionless template amplitude",
        "nuisance_columns": ["dBnu/dT at T_reference [kJy sr^-1 K^-1]", "Bnu at T_reference [kJy sr^-1]", "released Galaxy template [kJy sr^-1]"],
        "nuisance_column_scales": scales.tolist(), "nuisance_scaled_singular_values": singular.tolist(),
        "nuisance_rank_at_tolerance": b_rank, "rank_rtol": rtol,
        "roundoff_guard_status": "explicit_heuristic_not_interval_certificate_not_physical_threshold",
        "covariance_semantics": "C_work=diag(tabulated_sigma^2) is the inherited descriptive metric; full covariance is absent",
        "working_covariance_semantics": "curvature/variance scale conditional on C_work, not calibrated parameter uncertainty",
        "native_runs_started": 0, "historical_artifacts_modified": False,
        "records": records, "joint_shape_singular_values_in_original_amplitude_units": sv_joint.tolist(),
        "VIh_VIIh_profiled_template_cosine": corr,
        "joint_shape_interpretation": "geometry diagnostic only; a linear combination of two family templates is not asserted to be an admissible cosmology",
        "matrices_artifact": "FIRAS_WORKING_MATRICES.npz",
    }


def main():
    result = {"schema": "htt.r152.identifiability_theory_probe.1", "exact_cases": exact_cases(),
        "source_application": source_application(),
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "sympy": sp.__version__},
        "implementation_status": "theory_prototype_only; no production-module implementation or native run",
        "general_theory_evidence": "THEORY.md derivations; finite examples do not prove the universal statements"}
    path = HERE/"THEORY_PROBE_RESULTS.json"
    path.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({"output": str(path), "sha256": sha(path), "exact_cases": len(result["exact_cases"]),
        "source_cases": len(result["source_application"]["records"]), "status": "pass_scoped"}, indent=2))


if __name__ == "__main__":
    main()
