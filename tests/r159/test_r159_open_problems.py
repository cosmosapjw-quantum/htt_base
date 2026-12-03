"""R159 regression and invariant tests for CF4 open-problem root-cause analyses."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from scripts import cf4_release as cr
from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import sdss_mocks as sm
from scripts.r157 import stf_windows as sw
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
R159_DIR = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201"


def _assert_finite_json(obj, path=""):
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float at {path}: {obj}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_finite_json(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _assert_finite_json(v, f"{path}[{i}]")


def test_baseline_reproduction_artifact():
    data = json.loads((R159_DIR / "BASELINE_REPRO.json").read_text())
    assert data["vizier_r98"]["n_selected"] == 35970
    assert data["vizier_r98"]["max_abs_diff_coef_4x9"] < 1e-12
    assert data["vizier_r98"]["max_abs_diff_cov_36x36"] < 1e-12
    assert data["edd_r158"]["n_selected_edd"] == 35932
    r_all = data["edd_r158"]["rows"]["all"]
    assert abs(r_all["stf_20"] - 35.83770136766467) < 1e-9
    assert abs(r_all["dipole_12"] - 20.572210663405414) < 1e-9
    assert abs(r_all["s"] - 1.345690199092624) < 1e-9


def test_subsample_coras_psd_and_mahalanobis_symmetry():
    mock_path = Path("/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz")
    if not mock_path.exists() or not (ci.EDD / "kallcf4.csv").exists():
        pytest.skip("requires /mnt/extdrive mount")
    M = np.load(mock_path)
    obs_m = M["obs"]
    _, _, x_pos, _, _, _ = sm.data_coefficients(sign=1.0)
    _, _, x_neg, _, _, _ = sm.data_coefficients(sign=-1.0)
    d2_pos = sm.mahalanobis(x_pos, obs_m, sm.STF)["d2"]
    d2_neg = sm.mahalanobis(x_neg, obs_m, sm.STF)["d2"]
    Y = obs_m[:, sm.STF]
    mean_Y = Y.mean(0)
    P_inv = np.linalg.inv(np.cov(Y.T))
    exact_diff = float(4.0 * (x_pos[sm.STF] @ P_inv @ mean_Y))
    assert abs((d2_neg - d2_pos) - exact_diff) < 1e-10

    p4 = json.loads((R159_DIR / "P4_COVARIANCE.json").read_text())
    tr = p4["part1_covariance_ladder"]["component_traces_stf20"]
    assert 0.0 < tr["vc_sub_grw"] < tr["vc_all"]


def test_cf4_fits_axis_divergence_parity():
    from astropy.io import fits

    local_raw = Path("/home/cosmosapjw/workdir/htt_external_physics_20261015/raw")
    vel_path = ci.RAW / "CF4_new_128-z008_velocity.fits"
    delta_path = ci.RAW / "CF4_new_128-z008_delta.fits"
    if not (vel_path.exists() and delta_path.exists()):
        vel_path = local_raw / "CF4_new_128-z008_velocity.fits"
        delta_path = local_raw / "CF4_new_128-z008_delta.fits"
    if not (vel_path.exists() and delta_path.exists()):
        pytest.skip("requires CF4 128^3 FITS velocity/delta cubes")

    vel = fits.getdata(vel_path).astype(float) * cif.CF4_UNIT_KMS
    delta = fits.getdata(delta_path).astype(float)
    step = cif.STEP
    div_raw = (
        np.gradient(vel[0], step, axis=0)
        + np.gradient(vel[1], step, axis=1)
        + np.gradient(vel[2], step, axis=2)
    )
    vel_zyx = np.transpose(vel, (0, 3, 2, 1))
    div_zyx = (
        np.gradient(vel_zyx[0], step, axis=0)
        + np.gradient(vel_zyx[1], step, axis=1)
        + np.gradient(vel_zyx[2], step, axis=2)
    )
    m = np.zeros_like(delta, dtype=bool)
    m[10:-10, 10:-10, 10:-10] = True
    corr_raw = float(np.corrcoef(div_raw[m], delta[m])[0, 1])
    corr_zyx = float(np.corrcoef(div_zyx[m], delta[m])[0, 1])
    assert corr_raw < -0.999
    assert corr_zyx > -0.5


def test_synthetic_scale_and_selection_recovery():
    p1 = json.loads((R159_DIR / "P1_MAP_SCALE.json").read_text())
    malm = p1["part4_mock_and_synthetic_injection"]["cf4_synthetic_malmquist_and_selection"]
    assert malm["zero_err"]["s_homo_malmquist"] == 1.0
    sel = p1["part4_mock_and_synthetic_injection"]["cf4_synthetic_radial_selection_slope"]
    assert sel["alpha_-0.20_mag"] > 1.0 > sel["alpha_+0.20_mag"]


@pytest.mark.parametrize(
    "fname,schema",
    [
        ("BASELINE_REPRO.json", "htt.r159.baseline_repro/1"),
        ("AUDIT_DEFECTS.json", "htt.r159.audit_defects/1"),
        ("P1_MAP_SCALE.json", "htt.r159.p1_map_scale/1"),
        ("P2_TF_DIPOLE.json", "htt.r159.p2_tf_dipole/1"),
        ("P3_SKY_CUT_STF.json", "htt.r159.p3_sky_cut_stf/1"),
        ("P4_COVARIANCE.json", "htt.r159.p4_covariance/1"),
        ("P5_CF4PP_CUBE.json", "htt.r159.p5_cf4pp_cube/1"),
        ("P6_VIZIER_MECHANISM.json", "htt.r159.p6_vizier_mechanism/1"),
        ("P7_IMPACT_INVENTORY.json", "htt.r159.p7_impact_inventory/1"),
    ],
)
def test_r159_json_artifacts_valid_and_finite(fname, schema):
    p = R159_DIR / fname
    assert p.exists(), f"Missing {p}"
    data = json.loads(p.read_text())
    assert data.get("schema") == schema
    _assert_finite_json(data, fname)
