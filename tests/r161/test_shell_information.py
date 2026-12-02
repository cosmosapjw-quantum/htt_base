"""Independent finite-experiment checks plus R160 regression on the real summary."""
import json
from pathlib import Path
import numpy as np
from numpy.testing import assert_allclose
from scripts.r161.shell_information import direction_fractions, posterior_summary, split_design

def test_projection_and_window_invariance():
    rng = np.random.default_rng(894)
    n = 40
    x, y = rng.normal(size=(n, 4)), rng.normal(size=n)
    sig, b, a = rng.uniform(.2, 3, n), rng.normal(size=(n, 2)), rng.normal(size=(6, n))
    w = np.diag(1 / sig)
    z = w @ b
    r = np.eye(n) - z @ np.linalg.pinv(z)
    m = r @ np.diag(sig) @ a.T
    proj = m @ np.linalg.pinv(m)
    rw = r @ w
    exp_f = x.T @ rw.T @ proj @ rw @ x
    exp_h = x.T @ rw.T @ proj @ rw @ y
    z = split_design(x, y, sig, b, a)
    assert z["window_rank"] == 6 and z["nuisance_rank"] == 2
    assert_allclose(z["window"]["fisher"], exp_f, atol=2e-11)
    assert_allclose(z["window"]["score"], exp_h, atol=2e-11)
    for key in ("fisher", "score"):
        assert_allclose(np.asarray(z["window"][key]) + z["complement"][key],
                        z["full"][key], atol=2e-11)
    z2 = split_design(x + b @ rng.normal(size=(2, 4)), y + b @ [4., -3.], sig,
                      np.column_stack((b, b[:, 1])), np.vstack((a, a[0], a[2] + 2 * a[3])))
    for key in ("fisher", "score"):
        assert_allclose(z["window"][key], z2["window"][key], atol=2e-11)

def test_degenerate_windows_and_complete_window():
    rng = np.random.default_rng(73)
    n = 20
    y, x = rng.normal(size=n), rng.normal(size=(n, 2))
    b, sig = np.ones((n, 1)), rng.uniform(1., 2., n)
    empty = split_design(x, y, sig, b, (b / sig[:, None]**2).T)
    assert empty["window_rank"] == 0
    assert_allclose(direction_fractions(empty), [0., 0.], atol=1e-15)
    full = split_design(x, y, sig, b, np.eye(n))
    assert full["window_rank"] == n - 1
    assert_allclose(direction_fractions(full), [1., 1.])
    res = posterior_summary(full, np.ones(2), np.array([[.2, .1], [.1, .5]]))
    assert_allclose([res["conditional_information_nats"], res["full_to_window_kl_nats"]], 0., atol=1e-13)

def test_analytic_one_mode_and_mean_kl():
    # One window measurement + one independent complement measurement. Under
    # the prior predictive, E KL(post_full || post_window) is the conditional MI.
    a = np.array([[1., 0.]])
    inputs = dict(template=np.array([[1.], [2.]]), sigma=np.ones(2),
                  nuisance=np.empty((2, 0)), windows=a)
    z = split_design(**inputs, response=[1.2, -0.5])
    assert_allclose(direction_fractions(z), [.2])
    out = posterior_summary(z, [1.], [[.25]])
    assert_allclose(out["conditional_information_nats"], .5 * np.log(9/5))
    assert_allclose(out["full_mean"], [(4.+1.2-1.)/9])
    assert_allclose(out["window_mean"], [(4.+1.2)/5])
    # Symmetric sigma points integrate the quadratic posterior KL exactly.
    mean_y = np.array([1., 2.])
    cov_y = np.eye(2) + .25 * np.outer(mean_y, mean_y)
    deviations = np.sqrt(2) * np.linalg.cholesky(cov_y).T
    samples = [mean_y + sign * d for sign in (-1, 1) for d in deviations]
    expected = np.mean([posterior_summary(split_design(**inputs, response=sample),
                                          [1.], [[.25]])["full_to_window_kl_nats"]
                        for sample in samples])
    assert_allclose(expected, out["conditional_information_nats"])

def test_cf4_source_reduction():
    z = json.loads((Path(__file__).resolve().parents[2] / "docs/research_program/observational_publication_20261015/R161_FRG_FIELD_INFERENCE_20261202/CF4_SHELL_INFORMATION.json").read_text())
    assert z["shell_counts"] == [4103, 4470, 5804, 6808] and z["n_rows"] == 21185
    for key in ("fisher", "score"):
        assert_allclose(np.asarray(z["window"][key]) + z["complement"][key], z["full"][key], atol=2e-12)
    assert_allclose(direction_fractions(z), [.03917626, .18073122, .26429251, .38766172], atol=1e-8)
    scalar = sum(z["full"]["score"]) / np.sum(z["full"]["fisher"])
    assert_allclose(scalar, .789139, atol=5e-7)
    out = posterior_summary(z, np.ones(4), np.eye(4) * .25)
    assert_allclose(out["conditional_information_nats"], 3.1688887989)
    assert_allclose(out["full_to_window_kl_nats"], 40.3828177296)

if __name__ == "__main__":
    import unittest
    cases = [unittest.FunctionTestCase(f) for n, f in list(globals().items()) if n.startswith("test_")]
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(cases)).wasSuccessful())
