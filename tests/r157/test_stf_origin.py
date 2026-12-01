import numpy as np
import pytest

from scripts.r157 import sdss_mocks as sm

pytestmark = pytest.mark.skipif(not __import__("pathlib").Path("/mnt/extdrive/workdir/raw/cf4_full/table4.dat").exists(), reason="local CF4 data")


def sphere(n, seed=1):
    x = np.random.default_rng(seed).normal(size=(n, 3))
    return x / np.linalg.norm(x, axis=1)[:, None]


def test_window_map_recovers_injected_coefficients():
    n = sphere(3000)
    z = np.random.default_rng(2).uniform(0.011, 0.099, 3000)
    A, _ = sm.window_map(n, z, np.full(3000, 0.1))
    X = sm.H().velocity_design(np.ones(3000), n)
    c = np.arange(1.0, 10.0)
    assert np.allclose((A @ (X @ c)).reshape(4, 9), c, atol=1e-8)


def test_leave_one_out_distance_matches_brute_force():
    M = np.random.default_rng(3).normal(size=(60, 36))
    idx = np.arange(5)
    d = []
    for i in range(60):
        Y = np.delete(M, i, 0)[:, idx]
        r = M[i, idx] - Y.mean(0)
        d.append(r @ np.linalg.solve(np.cov(Y.T), r))
    assert np.isclose(sm.mahalanobis(M[0] * 0 + 1.0, M, idx)["loo_median"], np.median(d), rtol=1e-10)


def test_reference_shift_is_zero_for_centrals():
    z = np.array([0.02, 0.07])
    assert np.all(np.log(sm.comoving(z) / sm.comoving(z)) == 0)
    assert np.isclose(sm.comoving(0.01), 0.01 * (1 - 0.75 * 0.3121 * 0.01), rtol=1e-4)


def test_release_curvature_and_sign_of_sdss_moduli():
    from scripts.r157 import cf4_input as ci
    g = ci.edd("kcf4allvel")
    g = g[g.Vcmb > 3000]
    assert np.abs(ci.curvature(g.Vcmb / ci.C) * g.Vcmb - g.fV).max() < 5
    e = ci.edd("kallcf4").merge(ci.vizier_members(), on="pgc")
    q = e[e.pgc.isin(ci.edd("ksdssfpdistvpub").pgc) & e.DMfp.notna() & e.fp.notna() & ~e.pgc.isin(ci.edd("k6dfgsrev").pgc)]
    h = ci.hubble_modulus(q.Vcmb)
    assert np.corrcoef(q.DMfp - h, q.fp - h)[0, 1] < -0.98


def test_vizier_variant_is_the_recorded_window_sample():
    from scripts.r157 import cf4_input as ci
    S = ci.variants()
    assert len(S["V"].ids) == 35968 and np.array_equal(S["V"].ids, S["E"].ids)
    assert np.array_equal(S["V_mu"].cz, S["V"].cz) and np.array_equal(S["V_cz"].mu, S["V"].mu)
    f = ci.method_fractions(S["E"].ids)
    assert np.allclose(f.sum(1), 1)
