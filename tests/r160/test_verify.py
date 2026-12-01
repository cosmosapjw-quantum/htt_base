from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(not Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4allvel.csv").exists(), reason="local data")


def test_response_types_differ_by_one_over_c_and_bracket_the_recorded_one():
    from scripts.r157 import cf4_input as ci
    from scripts.r160 import verify as v
    z = np.array([0.02, 0.05, 0.08])
    cz = z * ci.C
    s = ci.Sample(np.arange(3), np.eye(3), np.full(3, 36.0), np.full(3, 0.4), cz, cz * ci.curvature(z))
    k = v.responses(s)
    assert np.allclose((k["comoving_FP"] - k["bolometric_flux"]) * ci.C, 1)
    assert np.allclose((k["no_flux_Doppler"] - k["comoving_FP"]) * ci.C, 1)
    assert np.all(k["bolometric_flux"] < k["recorded_(1+v/c)/v"]) and np.all(k["recorded_(1+v/c)/v"] < k["comoving_FP"])
    assert np.allclose(k["audit_A_(1+z)(1/z+f'/f)/c"] / k["no_flux_Doppler"], 1, atol=3e-3)


def test_comoving_response_is_the_mock_definition():
    from scripts.r157 import sdss_mocks as sm
    z, u = 0.05, 1.0
    zc = (1 + z) / (1 + u / sm.C) - 1
    num = np.log(sm.comoving(z) / sm.comoving(zc)) / u
    from scripts.r157 import cf4_input as ci
    from scripts.r160 import verify as v
    s = ci.Sample(np.arange(1), np.eye(1, 3), np.array([36.0]), np.array([0.4]), np.array([z * ci.C]), np.array([z * ci.C * ci.curvature(z)]))
    assert np.isclose(num / v.responses(s)["comoving_FP"][0], 1, atol=2e-3)


def test_member_moduli_are_on_one_zero_point():
    from scripts import cf4_release as cr
    g = cr.table("kcf4allgroup")
    cols = ["DM_SNIa", "DM_FP", "DM_TFR", "DM_SBFo", "DM_SBFir", "DM_SNII"]
    one = np.column_stack([g[c] > 0 for c in cols]).sum(1) == 1
    a = cr.table("kallcf4").set_index("1PGC")
    for c, m, e in (("DM_FP", "DMfp", "eDMfp"), ("DM_TFR", "DMtf", "eDMtf"), ("DM_SNIa", "DMsnIa", "eDMsn1")):
        q = a[a[m].notna()]
        w = q[e] ** -2.0
        mean = (q[m] * w).groupby(level=0).sum() / w.groupby(level=0).sum()
        s = g[one & (g[c] > 0)].set_index("pgc")
        d = (s.DM_av - mean.reindex(s.index)).dropna()
        assert abs(d.median() - 0.1375) < 0.002
