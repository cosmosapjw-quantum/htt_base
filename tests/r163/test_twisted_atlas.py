"""Regression and parity tests for R163 twisted-background CMB campaign."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

hp = pytest.importorskip("healpy")
from htt.obsstat import lowl_template as lt
from scripts.r162.twisted_geometry import CachedLikelihood
from scripts.r163.twisted_fast import FastCachedLikelihood, kernel_metadata

ROOT = Path(__file__).resolve().parents[2]
SUMMARY_JSON = (
    ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R163_SOLVERFREE_CONTINUATION_20261203/TWISTED_FULL_CAMPAIGN.json"
)
R162_ARCHIVED = (
    ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R162_FRG_OBSERVABLE_CLOSURE_20261202/TWISTED_COMMANDER.json"
)


def test_fast_cpp_marginal_parity_mirror_and_general():
    pars = (2, np.array([0.0, 0.0, 230.0, 100.0, 80.0, 40.0]), 0.1, np.arange(48) % 4 != 3, 2.0, 5)
    ref = lt.Likelihood(*pars)
    cached = CachedLikelihood(*pars)
    fast = FastCachedLikelihood(*pars, max_threads=4)
    assert 1 <= fast.max_threads <= 8
    meta = kernel_metadata()
    assert len(meta["cpp_source_sha256"]) == 64
    assert len(meta["binary_sha256"]) == 64

    angles = lt.orientations(1, 3)
    rng = np.random.default_rng(9443)
    alm0 = lt._synalm(rng, np.array([0.0, 0.0, 1.0, 1.0, 1.0, 1.0])) * 1e-5
    mirror_alms = [alm0, lt.mirror(alm0, 5)]
    general_alms = [alm0, lt._synalm(rng, np.array([0.0, 0.0, 1.0, 1.0, 1.0, 1.0])) * 1e-5]
    delta = np.linspace(0.0, 4.0, 19)

    for alms in (mirror_alms, general_alms):
        for attempt in range(3):
            data = ref.simulate(rng, 5)
            ang = angles[::-1].copy() if attempt == 2 else angles
            want_ref = ref.marginal(alms, ang, data, delta, 4)
            want_cached = cached.marginal(alms, ang, data, delta, 4)
            got = fast.marginal(alms, ang, data, delta, 4)
            np.testing.assert_allclose(got[0], want_ref[0], atol=2e-12, rtol=1e-13)
            np.testing.assert_allclose(got[0], want_cached[0], atol=2e-12, rtol=1e-13)
            np.testing.assert_allclose(got[2], want_ref[2], atol=1e-12, rtol=1e-13)
            np.testing.assert_allclose(got[1]["delta_chi2"], want_ref[1]["delta_chi2"], atol=1e-12, rtol=1e-13)
            np.testing.assert_array_equal(got[1]["orientation"], want_ref[1]["orientation"])
            np.testing.assert_array_equal(got[1]["template"], want_ref[1]["template"])


def test_fast_cpp_marginal_scalar_tail_zero_data_and_thread_cap():
    pars = (2, np.array([0.0, 0.0, 230.0, 100.0, 80.0, 40.0]), 0.1, np.arange(48) % 4 != 3, 2.0, 5)
    ref = lt.Likelihood(*pars)
    fast = FastCachedLikelihood(*pars, max_threads=16)
    assert fast.max_threads == 8

    rng = np.random.default_rng(12345)
    alm0 = lt._synalm(rng, np.array([0.0, 0.0, 1.0, 1.0, 1.0, 1.0])) * 1e-5
    mirror_alms = [alm0, lt.mirror(alm0, 5)]
    delta = np.linspace(0.0, 3.0, 11)

    # Select (psi, theta) equatorial rings with 8 azimuthal samples and slice to R=5,7
    # so a single ring exercises both the AVX2 4-wide vector loop and the scalar tail.
    base_ang = lt.orientations(2, 3)
    eq_rings = []
    for psi_val in np.unique(base_ang[:, 0])[:2]:
        sub = base_ang[base_ang[:, 0] == psi_val]
        for th_val in np.unique(sub[:, 1]):
            ring = sub[sub[:, 1] == th_val]
            if len(ring) >= 8:
                eq_rings.append(ring)
                break
    assert len(eq_rings) == 2
    for r_odd in (5, 7):
        ang_odd = np.vstack([ring[:r_odd] for ring in eq_rings])
        data = ref.simulate(rng, 3)
        data[:, 0] = 0.0  # exercises all b <= 0 branch
        want = ref.marginal(mirror_alms, ang_odd, data, delta, 3)
        got = fast.marginal(mirror_alms, ang_odd, data, delta, 3)
        np.testing.assert_allclose(got[0], want[0], atol=2e-12, rtol=1e-13)
        np.testing.assert_allclose(got[2], want[2], atol=1e-12, rtol=1e-13)
        np.testing.assert_allclose(got[1]["delta_chi2"], want[1]["delta_chi2"], atol=1e-12, rtol=1e-13)
        np.testing.assert_array_equal(got[1]["orientation"], want[1]["orientation"])
        np.testing.assert_array_equal(got[1]["template"], want[1]["template"])


def test_r163_twisted_campaign_complete_and_archived_preserved():
    if not SUMMARY_JSON.is_file():
        pytest.skip("TWISTED_FULL_CAMPAIGN.json not generated yet")
    data = json.loads(SUMMARY_JSON.read_text())
    assert data["schema"] == "htt.r163.twisted-full-campaign/1"
    cmd = data["commander"]
    assert cmd["requested_total"] == 73
    assert cmd["completed_total"] == 73
    assert cmd["missing"] == []
    assert cmd["acceptance"]["all_coverage_ge_0p90"] is True

    # Verify the 4 archived R162 rows are preserved without drift.
    archived = json.loads(R162_ARCHIVED.read_text())["rows"]
    cmd_index = {(r["campaign_setting"], r["tag"]): r for r in cmd["rows"]}
    for a in archived:
        key = (a["campaign_setting"], a["case"]["tag"])
        assert key in cmd_index
        assert math.isclose(
            cmd_index[key]["shear_norm_95"],
            a["case"]["observed"]["shear_norm_95"],
            rel_tol=1e-12,
            abs_tol=1e-16,
        )
        assert cmd_index[key]["null_count"] == a["case"]["observed"]["delta_chi2_null_count"]

    # Verify SMICA cross-component coverage is present and finite.
    smica = data["smica"]
    assert smica["completed_total"] >= 37
    assert data["commander_vs_smica_paired"]["paired_rows"] == smica["completed_total"]
