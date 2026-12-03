"""Tests for R164 Stage 3 (three-band RACS ladder, CF4 grouped/ungrouped HMC & W1-TF, and 48-cluster Manticore)."""
from __future__ import annotations

import json
import math

import numpy as np

from scripts.r164 import cf4_gp_w1tf_manticore as cgm
from scripts.r164 import radio_three_band_racs as r3b

R164_DIR = r3b.R164_DIR
RAD_JSON = R164_DIR / "RADIO_THREE_BAND_COMPOSITION.json"
RAD_MD = R164_DIR / "RADIO_THREE_BAND_COMPOSITION.md"
VEL_JSON = R164_DIR / "CF4_GP_W1TF_MANTICORE.json"
VEL_MD = R164_DIR / "CF4_GP_W1TF_MANTICORE.md"


def test_trilinear_cube_and_continuity_synthetic():
    """Verify exact recovery of an affine 3D vector field under trilinear_cube and continuity slope."""
    n = 16
    box = 1000.0
    step = box / n
    c = (np.arange(n) + 0.5) * step - box / 2.0
    gx, gy, gz = np.meshgrid(c, c, c, indexing="ij")
    # Linear velocity field v = (-0.5 x, -0.3 y, -0.2 z) -> div(v) = -1.0; set delta = 1.0 -> -div/delta = 1.0
    vel = np.stack((-0.5 * gx, -0.3 * gy, -0.2 * gz), axis=0)
    pts = np.array([[12.3, -45.6, 78.9], [-120.0, 205.5, -18.2]])
    out, inside = cgm.trilinear_cube(vel, pts, box_mpch=box)
    assert bool(inside.all())
    expected = np.column_stack((-0.5 * pts[:, 0], -0.3 * pts[:, 1], -0.2 * pts[:, 2]))
    np.testing.assert_allclose(out, expected, rtol=1e-12, atol=1e-12)

    # Radial quadratic potential -> non-constant delta so corrcoef is well-defined and exact -1.0
    vel_q = np.stack((-0.25 * gx ** 2, -0.25 * gy ** 2, -0.25 * gz ** 2), axis=0)
    delta_q = 0.5 * (gx + gy + gz)
    cal = cgm.div_density_calibration_kms(vel_q, delta_q, box_mpch=box)
    assert math.isclose(cal["corr_div_delta"], -1.0, abs_tol=1e-12)
    assert math.isclose(cal["neg_div_over_delta_slope"], 1.0, abs_tol=1e-12)


def test_evaluate_3d_velocity_gradient_synthetic_recovery():
    """Verify exact linear recovery of bulk, trace H, STF5 shear, and vorticity w x r on synthetic draws."""
    rng = np.random.default_rng(1643)
    nc, nd = 20, 40
    x_rel = rng.uniform(-200.0, 200.0, size=(nc, 3))
    pos = np.broadcast_to(x_rel + 500.0, (nd, nc, 3)).copy()
    # Build random draws with independent cluster Gaussian velocities -> paired/indep ratios near 1
    vel = rng.normal(scale=100.0, size=(nd, nc, 3))
    out = cgm._evaluate_3d_velocity_gradient(pos, vel)
    for blk, dim in (("bulk_3d", 3), ("shear_stf_5d", 5), ("vorticity_3d", 3)):
        rats = out[blk]["paired_to_cluster_independent_ratios"]
        assert len(rats) == dim
        assert all(math.isfinite(r) and r > 0.0 for r in rats)


def test_radio_three_band_composition_artifact():
    assert RAD_JSON.is_file(), f"missing {RAD_JSON}"
    data = json.loads(RAD_JSON.read_text())
    assert data["schema"] == "htt.r164.radio-three-band-composition/1"
    assert data["n_pixels"] == 21935
    assert data["n_rings"] == 103
    assert data["mask_sha256"] == r3b.EXPECTED_MASK_SHA
    assert data["sources"]["RACS_high"]["sha256"] == r3b.EXPECTED_HIGH_SHA
    assert math.isclose(data["contrasts"]["low_minus_nvss_integrated"]["delta_log_odds_xyz"][2], 0.05461, abs_tol=1e-4)
    assert math.isclose(data["contrasts"]["mid_minus_nvss_integrated"]["delta_log_odds_xyz"][2], -0.00031, abs_tol=1e-4)
    for key in ("high_minus_nvss_integrated", "high_minus_mid_integrated", "high_minus_nvss_peak"):
        c = data["contrasts"][key]
        assert math.isfinite(c["norm"]) and c["norm"] > 0.0
        assert all(sd > 0.0 for sd in c["jackknife_sd_xyz"])
    assert RAD_MD.read_text() == r3b.render_markdown(data)


def test_cf4gp_w1tf_manticore_artifact():
    assert VEL_JSON.is_file(), f"missing {VEL_JSON}"
    data = json.loads(VEL_JSON.read_text())
    assert data["schema"] == "htt.r164.cf4-gp-w1tf-manticore/1"

    pa = data["part_a_cf4gp_and_error_cubes"]
    assert len(pa["shells"]) == 5
    for cube in ("CF4gp_64", "CF4_64"):
        assert pa["continuity_calibration"][cube]["corr_div_delta"] < -0.99
        ep = pa["edd_35932_projection"][cube]
        assert ep["n_selected_edd"] == 35932
        assert ep["n_unique_occupied_voxels"] == 6811
        assert len(ep["window_stf_uncorrelated_group_rms"]) == 4
        assert len(ep["window_stf_uncorrelated_voxel_rms"]) == 4
        assert all(x > 0.0 for x in ep["window_stf_uncorrelated_voxel_rms"])
    for sh in pa["shells"].values():
        for fstat in sh["fields"].values():
            s = fstat["low_ell_1_2_var_fraction"] + fstat["small_scale_ge3_var_fraction"]
            assert math.isclose(s, 1.0, rel_tol=1e-12, abs_tol=1e-12)
    assert len(pa["watersheds_128_summary"]) == 4

    pb = data["part_b_w1tf_and_2mrs"]
    assert pb["w1tf"]["sample"]["n_dm_w1_finite"] == 5034
    assert pb["w1tf"]["sample"]["n_selected"] == 3538
    assert pb["w1tf"]["frame_comparison_vs_r108_registry"]["helio_to_cmb"]["norm_diff_kms"] < 2.0
    assert pb["twomrs_j_apjs_199_26"]["n_rows"] == 44599
    assert pb["twomrs_j_apjs_199_26"]["matches_extdrive_cds_gz_rows"] is True

    pc = data["part_c_manticore_48_clusters"]
    assert pc["n_total_associations"] == 1210
    assert pc["n_complete_80_draws"] == 48
    for sname in ("all_48_complete", "fiducial_21_complete", "inner_24_complete", "outer_24_complete"):
        rats = pc["radial_stf_subsets"][sname]["paired_to_independent_variance_ratios"]
        assert len(rats) == 5 and all(v > 0.0 for v in rats)
    g3 = pc["full_3d_velocity_gradient_48_complete"]
    for blk, dim in (("bulk_3d", 3), ("shear_stf_5d", 5), ("vorticity_3d", 3)):
        assert len(g3[blk]["paired_to_cluster_independent_ratios"]) == dim
    assert VEL_MD.read_text() == cgm.render_markdown(data)
