"""Regression and mathematical identity tests for R163 Stage 3 (Planck closure & Pantheon+/optics)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.linalg import cho_factor, cho_solve

from scripts.r163 import pantheon_window_optics as pwo

ROOT = Path(__file__).resolve().parents[2]
R163_DIR = (
    ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R163_SOLVERFREE_CONTINUATION_20261203"
)


def test_schur_conditional_matches_posterior_predictive_integral():
    """Verify conditional_log_predictive equals direct Bayesian posterior predictive Gaussian."""
    rng = np.random.default_rng(42)
    n, p = 18, 4
    A = rng.normal(size=(n, n))
    cov = A @ A.T * 0.05 + np.eye(n) * 0.2
    X = rng.normal(size=(n, p))
    prior_var = np.array([2.0, 0.5, 0.25, 1.0])
    y = rng.normal(size=n)
    tr = np.arange(0, 11)
    te = np.arange(11, n)

    got = pwo.conditional_log_predictive(y, cov, X, prior_var, tr, te)

    # Independent computation via explicit joint marginal log p(y_all) - log p(y_train)
    S_all = cov + (X * prior_var[None, :]) @ X.T
    S_tr = S_all[np.ix_(tr, tr)]
    f_all = cho_factor(S_all, lower=True)
    f_tr = cho_factor(S_tr, lower=True)
    lp_all = -0.5 * (
        n * np.log(2.0 * np.pi)
        + 2.0 * np.sum(np.log(np.diag(f_all[0])))
        + float(y @ cho_solve(f_all, y))
    )
    lp_tr = -0.5 * (
        len(tr) * np.log(2.0 * np.pi)
        + 2.0 * np.sum(np.log(np.diag(f_tr[0])))
        + float(y[tr] @ cho_solve(f_tr, y[tr]))
    )
    assert math.isclose(got["log_predictive"], lp_all - lp_tr, rel_tol=1e-12, abs_tol=1e-12)


def test_planck_multicomponent_closure_artifact():
    path = R163_DIR / "PLANCK_MULTICOMPONENT_CLOSURE.json"
    if not path.is_file():
        pytest.skip("PLANCK_MULTICOMPONENT_CLOSURE.json not generated yet")
    data = json.loads(path.read_text())
    assert data["schema"] == "htt.r163.planck-multicomponent-closure/1"
    assert set(data["bandlimit_drift_15d"]) == {"commander", "smica"}
    assert len(data["component_bundles"]) == 6
    # Cross-map temperature 95% shear norm deviation and full spread must be well below 10%
    assert data["max_abs_cross_map_T_shear95_rel"] < 0.05
    assert data["max_full_spread_T_shear95_rel"] < 0.05
    for comp in ("commander", "smica"):
        k = data["kernel_cut_and_pixel_ols"][comp]
        assert abs(k["shear_norm_95_rel_diff_ols_vs_L2"]) < 0.02
        assert 0.0 < k["masked_iter3_256_vs_512_max_abs_uK"] < 1e-4
        assert 0.0 < k["inpainted_iter3_256_vs_512_max_abs_uK"] < 1e-4


def test_pantheon_window_optics_artifact():
    path = R163_DIR / "PANTHEON_WINDOW_OPTICS.json"
    if not path.is_file():
        pytest.skip("PANTHEON_WINDOW_OPTICS.json not generated yet")
    data = json.loads(path.read_text())
    assert data["schema"] == "htt.r163.pantheon-window-optics/1"

    pa = data["part_a_s03_window_optics"]
    env = pa["exact_envelope_on_z_0p01_to_0p10"]
    assert 1.0005 < env["min_abs_K_L"] < env["max_abs_K_L"] < 1.003
    assert env["max_abs_rel_shift_any_density"] < 0.002

    pb = data["part_b_pantheon_cid_holdouts"]
    assert pb["sample"]["n_rows"] == 411
    assert pb["sample"]["n_distinct_cids"] == 349
    for sw_key in ("sigma_phys_0.10_mag", "sigma_phys_0.50_mag"):
        sw = pb["prior_sweeps"][sw_key]
        assert sw["M0_isotropy_survey_zp"]["delta_log_pred_vs_M0"]["cv5_cid_sum"] == 0.0
        # M6_vgrad_400mpch must use the dimensionless velocity_profile(r, 400) scale (not / r_mpch)
        assert sw["M6_vgrad_400mpch"]["delta_log_pred_vs_M0"]["cv5_cid_sum"] < -1.5
        for mname, entry in sw.items():
            assert math.isfinite(entry["cv5_cid_sum_log_predictive"])
            assert entry["cv5_cid_mean_chi2_per_dof"] > 0.0

    # Verify M6 design scaling matches D_stf * velocity_profile(r_mpch, 400.0) directly
    if pwo.PANTHEON_LOCAL_DAT.is_file() and pwo.PANTHEON_LOCAL_COV.is_file():
        loaded = pwo.load_pantheon_local()
        r_mpch = pwo.C_KMS / 100.0 * pwo.comoving(loaded["z_hd"])
        want_vgrad = loaded["D_stf"] * pwo.velocity_profile(r_mpch, 400.0)[:, None]
        np.testing.assert_allclose(loaded["D_vgrad"], want_vgrad, rtol=1e-12, atol=1e-12)

    pc = data["part_c_3d_field_scale_separation"]
    assert len(pc["shells"]) == 5
    for sh in pc["shells"].values():
        for fld in sh["fields"].values():
            s = fld["low_ell_1_2_var_fraction"] + fld["small_scale_ge3_var_fraction"]
            assert math.isclose(s, 1.0, rel_tol=1e-12, abs_tol=1e-12)
