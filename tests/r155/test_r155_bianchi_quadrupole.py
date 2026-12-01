import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from scipy.stats import chi2

from htt.obsstat import bianchi_quadrupole as bq
from htt.obsstat.ensemble_response import loo_mahalanobis

RNG = np.random.default_rng(155)
TRANSFER = bq.Transfer(g_t=-1.8614, g_e=-6.8431e-3)


def _stf(rng=RNG):
    m = rng.standard_normal((3, 3))
    m = m + m.T
    return m - np.trace(m) / 3 * np.eye(3)


def _r105_quadrupoles(x, y, z):
    """scripts/r105/commander_transfer.py real_quadrupoles, written out again."""
    a, b = np.sqrt(5 / (16 * np.pi)), np.sqrt(15 / (4 * np.pi))
    return np.column_stack((a * (2*z*z - x*x - y*y), -b*x*z, -b*y*z, 0.5*b*(x*x - y*y), b*x*y))


def test_basis_is_the_r105_basis_and_orthonormal():
    n = RNG.standard_normal((2000, 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    from_matrices = np.einsum("kab,ia,ib->ik", bq.BASIS, n, n)
    np.testing.assert_allclose(from_matrices, _r105_quadrupoles(*n.T), atol=1e-14)
    gram = np.einsum("kab,lab->kl", bq.BASIS, bq.BASIS)
    np.testing.assert_allclose(gram, 15 / (8 * np.pi) * np.eye(5), atol=1e-14)


def test_coefficients_round_trip_norm_and_rejection():
    t = _stf()
    q = bq.coefficients(t)
    np.testing.assert_allclose(bq.tensor(q), t, atol=1e-14)
    np.testing.assert_allclose(bq.NORM * np.linalg.norm(q), np.linalg.norm(t), rtol=1e-14)
    with pytest.raises(ValueError):
        bq.coefficients(t + 0.1 * np.eye(3))
    with pytest.raises(ValueError):
        bq.coefficients(t + np.triu(np.ones((3, 3)), 1))


def test_curvature_matches_a_bass_final_state():
    # VII_h final state of a BASS regular history: the n, a, curvature_stf and curvature_k
    # rows of final_state.txt (R153 regular atlas, rotated representative).
    def sym(v):
        return np.array([[v[0], v[3], v[4]], [v[3], v[1], v[5]], [v[4], v[5], v[2]]])
    n = sym([9.93909323099061333e-3, 3.18051761771831563e-3, 9.10737858824308029e-3,
             3.69189741221667873e-3, -6.63297533691850237e-4, -4.29565117117683588e-3])
    a = np.array([-1.62123094180819088e-3, 4.74550106048546999e-3, 2.12022136951420075e-3])
    reference = sym([-2.37364425925537704e-5, 8.84932529053494214e-6, 1.48871173020188012e-5,
                     1.33806403237062020e-5, -4.30666448055787608e-5, -2.43047214435774380e-5])
    s = bq.curvature_stf(n, a)
    np.testing.assert_allclose(s, reference, atol=1e-19)
    assert bq.curvature_scalar(n, a) == pytest.approx(3.12887520400353440e-5, rel=1e-13)
    assert np.linalg.norm(n @ a) < 1e-17  # Jacobi
    assert abs(np.trace(s)) < 1e-18
    rot = Rotation.from_rotvec([0.3, -1.1, 0.7]).as_matrix()
    np.testing.assert_allclose(bq.curvature_stf(rot @ n @ rot.T, rot @ a), rot @ s @ rot.T,
                               atol=1e-18)
    assert bq.curvature_scalar(rot @ n @ rot.T, rot @ a) == pytest.approx(
        bq.curvature_scalar(n, a), rel=1e-13)


@pytest.mark.parametrize("name,h", [("VII0", None), ("VIIh", 0.3), ("IX", None), ("V", None),
                                    ("I", None)])
def test_curvature_vanishes_on_isotropic_geometries(name, h):
    n, a = bq.canonical(name, 1.0, 1.0, h)
    assert np.max(np.abs(bq.curvature_stf(n, a))) < 1e-15
    expected = {"VII0": 0.0, "VIIh": 0.3, "IX": -0.25, "V": 1.0, "I": 0.0}[name]
    assert bq.curvature_scalar(n, a) == pytest.approx(expected, abs=1e-15)


def test_eigenvalues_of_the_one_ratio_family():
    n2, n3, a = 1.3, -0.4, 0.7
    s = bq.curvature_stf(np.diag([0.0, n2, n3]), np.array([a, 0.0, 0.0]))
    d = n2 - n3
    r = np.sqrt((n2 + n3) ** 2 / 4 + a * a) / abs(d)
    np.testing.assert_allclose(np.sort(np.linalg.eigvalsh(s)),
                               np.sort(d * d * np.array([-1 / 3, 1 / 6 + r, 1 / 6 - r])), atol=1e-14)
    assert bq.shape(s)[1] == pytest.approx(bq.shape_of_ratio(r), abs=1e-13)
    np.testing.assert_allclose(bq.shape_of_ratio([0.0, 1 / 6, 0.5]), [-1.0, 0.0, 1.0], atol=1e-15)


@pytest.mark.parametrize("name,h", [("II", None), ("III", None), ("VI0", None), ("VII0", None),
                                    ("IV", None), ("VIh", -0.25), ("VIh", -4.0), ("VIstar", None),
                                    ("VIIh", 0.25), ("VIII", None), ("IX", None)])
def test_shape_range_contains_random_members_and_is_attained(name, h):
    lo, hi = bq.curvature_shape_range(name, h)
    chis = []
    for u, v in np.exp(RNG.uniform(-6, 6, (4000, 2))):
        norm, chi = bq.shape(bq.curvature_stf(*bq.canonical(name, u, v, h)))
        if norm > 1e-9:
            chis.append(float(chi))
    chis = np.array(chis)
    assert chis.min() >= lo - 1e-9 and chis.max() <= hi + 1e-9
    assert chis.max() > hi - 2e-2 and chis.min() < lo + (2e-2 if name not in ("VIII",) else 0.2)


def test_shape_range_of_trivial_and_unknown_types():
    assert bq.curvature_shape_range("I") is None and bq.curvature_shape_range("V") is None
    with pytest.raises(ValueError):
        bq.curvature_shape_range("VIh")
    with pytest.raises(ValueError):
        bq.canonical("X")


def _bank(n, rng, sigma_t=30.0, sigma_p=0.2):
    rows = rng.standard_normal((n, 15))
    rows[:, :5] *= sigma_t
    rows[:, 5:] *= sigma_p
    rows[:, 5:10] += 0.004 * rows[:, :5]  # a TE-like correlation
    return rows


def test_estimate_is_unbiased_and_its_covariance_is_the_inverse_fisher():
    rng = np.random.default_rng(1)
    truth = bq.coefficients(1e-5 * _stf(rng))
    signal = TRANSFER.design() @ truth
    bank = _bank(4000, rng)
    fits = np.array([bq.estimate(signal + row, bank, TRANSFER, center=False).q
                     for row in _bank(600, rng)])
    fit = bq.estimate(signal, bank, TRANSFER, center=False)
    np.testing.assert_allclose(fit.q, truth, rtol=1e-10)
    assert fit.chi2_min == pytest.approx(0.0, abs=1e-12)
    sem = np.sqrt(np.diag(fit.covariance) / 600)
    assert np.all(np.abs(fits.mean(0) - truth) < 4 * sem)
    # Sample covariance of 600 fits: each element within five standard errors.
    np.testing.assert_allclose(np.cov(fits.T), fit.covariance,
                               atol=5 * np.sqrt(2.0 / 600) * np.max(np.diag(fit.covariance)))


def test_estimate_channel_rules_and_identities():
    rng = np.random.default_rng(2)
    bank, y = _bank(300, rng), _bank(1, rng)[0]
    with pytest.raises(ValueError):
        bq.estimate(y, bank, TRANSFER, channels="B")
    with pytest.raises(ValueError):
        bq.estimate(y, bank[:14], TRANSFER, channels="TE")
    t_only = bq.estimate(y, bank, TRANSFER, channels="T")
    assert t_only.chi2_min == pytest.approx(0.0, abs=1e-9)
    np.testing.assert_allclose(t_only.q, (y - bank.mean(0))[:5] / (bq.T_CMB_UK * TRANSFER.g_t),
                               rtol=1e-10)
    joint = bq.estimate(y, bank, TRANSFER, channels="TEB")
    assert joint.chi2_null - joint.chi2_min == pytest.approx(joint.q @ joint.fisher @ joint.q)
    # A widened polarization null removes the weight of E: the estimate tends to T alone.
    wide = bq.estimate(y, bank, TRANSFER, channels="TE", polarization_inflation=1.0e4)
    np.testing.assert_allclose(wide.q, t_only.q, rtol=1e-3, atol=1e-9)


def test_upper_limit_matches_closed_forms_for_an_isotropic_gaussian():
    sigma = 3e-6
    fit = bq.TensorEstimate(np.zeros(5), np.eye(5) / sigma**2, 0.0, 0.0, 10**7, 5, "T")
    flat = bq.norm_upper_limit(fit)
    assert flat == pytest.approx(bq.NORM * sigma * np.sqrt(chi2.ppf(0.95, 5)), rel=2e-3)
    assert bq.norm_upper_limit(fit, measure_power=0) == pytest.approx(
        bq.NORM * sigma * np.sqrt(chi2.ppf(0.95, 1)), rel=2e-3)
    prolate = bq.axisymmetric_directions(+1, 512)
    assert bq.norm_upper_limit(fit, directions=prolate, measure_power=2) == pytest.approx(
        bq.NORM * sigma * np.sqrt(chi2.ppf(0.95, 3)), rel=2e-3)


def test_direction_sets_have_the_declared_shapes():
    for sign in (+1, -1):
        d = bq.axisymmetric_directions(sign, 300)
        np.testing.assert_allclose(np.linalg.norm(d, axis=1), 1.0, atol=1e-14)
        np.testing.assert_allclose(bq.shape(bq.tensor(d))[1], sign, atol=1e-12)
    all_d = bq.sphere_directions(4000)
    kept = bq.shape_filter(all_d, (0.0, 1.0))
    assert 0.4 < len(kept) / len(all_d) < 0.6
    assert np.all(bq.shape(bq.tensor(kept))[1] >= 0)
    with pytest.raises(ValueError):
        bq.axisymmetric_directions(0)


def test_upper_limit_covers_a_true_tensor_at_about_its_level():
    rng = np.random.default_rng(3)
    bank = _bank(300, rng)
    truth = 2.0e-5 * np.array([0.3, -0.5, 0.1, 0.7, 0.4]) / bq.NORM
    signal = TRANSFER.design() @ truth
    directions = bq.sphere_directions(1024)
    covered = [bq.norm_upper_limit(bq.estimate(signal + row, bank, TRANSFER, channels="T"),
                                   directions=directions, grid=400) >= bq.NORM * np.linalg.norm(truth)
               for row in _bank(200, rng)]
    assert np.mean(covered) > 0.9


def test_improvement_rank_is_exchangeable_and_sees_an_injection():
    rng = np.random.default_rng(4)
    bank, y = _bank(120, rng), _bank(1, rng)[0]
    value, count, size = bq.improvement_rank(y, bank, TRANSFER, channels="T")
    assert size == 121 and 1 <= count <= 121
    assert value == pytest.approx(loo_mahalanobis(np.vstack([y, bank])[:, :5])[0])
    again = bq.improvement_rank(y, bank[rng.permutation(120)], TRANSFER, channels="TE")
    assert again[:2] == pytest.approx(bq.improvement_rank(y, bank, TRANSFER, channels="TE")[:2])
    loud = y + TRANSFER.design() @ (1e-4 * np.ones(5))
    assert bq.improvement_rank(loud, bank, TRANSFER, channels="TE")[1] == 1


def test_bayes_factor_penalizes_wide_priors_on_null_data():
    rng = np.random.default_rng(5)
    bank = _bank(400, rng)
    fit = bq.estimate(bank[0], bank[1:], TRANSFER, channels="T")
    assert fit.log_bayes_factor(1e-3) < fit.log_bayes_factor(1e-5) < 5.0
    assert fit.log_bayes_factor(1e-12) == pytest.approx(0.0, abs=1e-8)
    with pytest.raises(ValueError):
        fit.log_bayes_factor(0.0)
