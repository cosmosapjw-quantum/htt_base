"""Low-l template likelihood on synthetic skies."""
import numpy as np
import pytest
from scipy.integrate import quad

hp = pytest.importorskip("healpy")
from htt.obsstat import lowl_template as lt  # noqa: E402

NSIDE, LMAX = 8, 23
FWHM = np.radians(15.0)


def spectrum():
    ell = np.arange(LMAX + 1)
    cl = np.zeros(LMAX + 1)
    cl[2:] = 2 * np.pi * 1000.0 / (ell[2:] * (ell[2:] + 1.0))     # D_l = 1000 uK^2
    return cl


def band_mask():
    theta = hp.pix2ang(NSIDE, np.arange(hp.nside2npix(NSIDE)))[0]
    return np.abs(np.cos(theta)) > 0.2


def even_m_template(rng, lmax_template=6, scale=1.0e-5):
    """A random pattern invariant under a half turn about the pole."""
    alm = np.zeros(hp.Alm.getsize(LMAX), complex)
    for l in range(2, lmax_template + 1):
        for m in range(0, l + 1, 2):
            value = rng.normal() + (1j * rng.normal() if m else 0.0)
            alm[hp.Alm.getidx(LMAX, l, m)] = scale * value / l
    return alm


@pytest.fixture(scope="module")
def setup():
    rng = np.random.default_rng(20261201)
    like = lt.Likelihood(NSIDE, spectrum(), FWHM, band_mask(), noise_uk=1.0, lmax=LMAX)
    return rng, like, even_m_template(rng)


def test_axis_to_pole_moves_x_to_the_pole():
    spot = np.zeros(hp.Alm.getsize(LMAX), complex)
    for l in range(LMAX + 1):
        spot[hp.Alm.getidx(LMAX, l, 0)] = np.sqrt((2 * l + 1) / (4 * np.pi)) * np.exp(-0.01 * l * (l + 1))
    on_x = spot.copy()
    hp.rotate_alm(on_x, 0.0, 0.5 * np.pi, 0.0, lmax=LMAX)       # pole -> +x
    peak = hp.pix2vec(NSIDE, int(np.argmax(hp.alm2map(on_x, NSIDE, lmax=LMAX))))
    assert peak[0] > 0.95
    back = hp.alm2map(lt.axis_to_pole(on_x, LMAX), NSIDE, lmax=LMAX)
    assert hp.pix2vec(NSIDE, int(np.argmax(back)))[2] > 0.95


def test_rotation_sends_the_pole_to_theta_phi(setup):
    _, like, _ = setup
    spot = np.zeros(hp.Alm.getsize(LMAX), complex)
    for l in range(LMAX + 1):
        spot[hp.Alm.getidx(LMAX, l, 0)] = np.sqrt((2 * l + 1) / (4 * np.pi)) * np.exp(-0.01 * l * (l + 1))
    full = lt.Likelihood(NSIDE, spectrum(), 1e-4, np.ones(hp.nside2npix(NSIDE), bool), 1.0, LMAX)
    theta, phi = 0.9, 2.3
    peak = hp.pix2vec(NSIDE, int(np.argmax(full.template(spot, (0.4, theta, phi)))))
    assert np.dot(peak, hp.ang2vec(theta, phi)) > 0.98


def test_half_turn_and_mirror(setup):
    _, like, alm = setup
    assert lt.odd_m_fraction(alm, LMAX) == 0.0
    a = like.template(alm, (0.3, 1.1, 0.7))
    b = like.template(alm, (0.3 + np.pi, 1.1, 0.7))
    np.testing.assert_allclose(a, b, atol=1e-9 * np.abs(a).max())
    mirrored = hp.alm2map(lt.mirror(alm, LMAX), NSIDE, lmax=LMAX)
    direct = hp.alm2map(alm, NSIDE, lmax=LMAX)
    opposite = hp.vec2pix(NSIDE, *(-np.array(hp.pix2vec(NSIDE, np.arange(hp.nside2npix(NSIDE))))))
    np.testing.assert_allclose(mirrored, direct[opposite], atol=1e-9 * np.abs(direct).max())


def test_covariance_matches_simulations(setup):
    rng, like, _ = setup
    sims = like.simulate(rng, 60)
    chi2 = np.einsum("pi,pi->i", sims, like.solve(sims))
    dof = len(like.pixels) - 4                        # monopole and dipole are marginalized
    assert chi2.mean() == pytest.approx(dof, abs=4 * np.sqrt(2 * dof / 60))


def test_amplitude_is_unbiased_at_known_orientation(setup):
    rng, like, alm = setup
    angles = np.array([[0.5, 1.0, 2.0]])
    t = like.template(alm, angles[0])
    delta = 3.0
    data = like.simulate(rng, 200) + delta * t[:, None]
    a, b = like.scan(alm, angles, data)
    estimate = b[0] / a[0]
    assert estimate.mean() == pytest.approx(delta, abs=4 / np.sqrt(a[0] * 200))
    assert estimate.var(ddof=1) == pytest.approx(1 / a[0], rel=0.35)


def test_scan_equals_the_pixel_computation(setup):
    rng, like, alm = setup
    angles = np.column_stack((rng.uniform(0, np.pi, 7), np.arccos(rng.uniform(-1, 1, 7)),
                              rng.uniform(0, 2 * np.pi, 7)))
    angles[3:5, :2] = angles[2, :2]                  # shared (psi, theta): the phase path
    data = like.simulate(rng, 3)
    maps = np.column_stack([like.template(alm, row) for row in angles])
    weighted = like.solve(maps)
    for cut in (None, 6):                             # the template is band-limited to l = 6
        a, b = like.scan(alm, angles, data, template_lmax=cut)
        np.testing.assert_allclose(a, np.einsum("pi,pi->i", maps, weighted), rtol=1e-9)
        np.testing.assert_allclose(b, weighted.T @ data, rtol=1e-8, atol=1e-9 * np.abs(b).max())
    assert like.retained_power(alm, 6) == pytest.approx(1.0)
    assert 0.0 < like.retained_power(alm, 3) < 1.0
    with pytest.raises(ValueError):
        like.scan(alm, angles, data, template_lmax=LMAX + 1)


def test_scan_finds_the_injected_orientation_and_limits_cover(setup):
    rng, like, alm = setup
    grid = lt.orientations(2, 6)
    assert grid.shape == (48 * 6, 3) and grid[:, 0].max() < np.pi
    a, _ = like.scan(alm, grid, np.zeros(len(like.pixels)))
    delta = 6.0 / np.sqrt(np.median(a))
    truth = 137
    strong = like.simulate(rng, 1)[:, 0] + 4 * delta * like.template(alm, grid[truth])
    _, b = like.scan(alm, grid, strong)
    fit = lt.best_fit(a, b)
    assert fit["orientation"][0] == truth and fit["delta"][0] == pytest.approx(4 * delta, rel=0.3)
    # Coverage of the 95 % limit for signals of limit size at orientations off the grid.
    # The grid must resolve the template: a coarse grid loses overlap and undercovers.
    grid = lt.orientations(4, 12)
    a, _ = like.scan(alm, grid, np.zeros(len(like.pixels)))
    delta = 3.0 / np.sqrt(np.median(a))
    count = 40
    injected = like.simulate(rng, count)
    for j in range(count):
        angles = (rng.uniform(0, np.pi), np.arccos(rng.uniform(-1, 1)), rng.uniform(0, 2 * np.pi))
        injected[:, j] += delta * like.template(alm, angles)
    _, b = like.scan(alm, grid, injected)
    limits = np.array([lt.upper_limit(a, b[:, j]) for j in range(count)])
    assert np.mean(limits >= delta) >= 0.85
    nulls = like.simulate(rng, count)
    _, b0 = like.scan(alm, grid, nulls)
    null_limits = np.array([lt.upper_limit(a, b0[:, j]) for j in range(count)])
    # Without a signal the limit sits a few standard errors up: the orientation is free.
    assert 2.0 < np.median(null_limits) * np.sqrt(np.median(a)) < 8.0


def test_posterior_is_a_distribution_and_prior_power_orders_limits(setup):
    rng, like, alm = setup
    grid = lt.orientations(1, 4)
    a, b = like.scan(alm, grid, like.simulate(rng, 1))
    delta, cumulative = lt.amplitude_posterior(a, b[:, 0])
    assert cumulative[0] == 0.0 and cumulative[-1] == pytest.approx(1.0)
    assert np.all(np.diff(cumulative) >= 0) and np.all(np.diff(delta) > 0)
    assert lt.upper_limit(a, b[:, 0], measure_power=0) < lt.upper_limit(a, b[:, 0], measure_power=1)
    with pytest.raises(ValueError):
        lt.amplitude_posterior(a, b)


def test_marginal_equals_the_stored_scan(setup):
    rng, like, alm = setup
    grid = lt.orientations(2, 5)
    data = like.simulate(rng, 3)
    data[:, 0] += 2.0 * like.template(lt.mirror(alm, LMAX), grid[33])
    pair = [alm, lt.mirror(alm, LMAX)]
    scans = [like.scan(t, grid, data, template_lmax=6) for t in pair]
    a = np.concatenate([s[0] for s in scans])
    b = np.concatenate([s[1] for s in scans])
    delta = np.linspace(0.0, 8.0 / np.sqrt(np.median(a)), 120)
    log_like, best, every_a = like.marginal(pair, grid, data, delta, template_lmax=6)
    np.testing.assert_allclose(np.sort(every_a), np.sort(a), rtol=1e-12)
    for j in range(3):
        direct = lt.logsumexp(delta[:, None] * b[None, :, j] - 0.5 * delta[:, None] ** 2 * a[None, :],
                              axis=1) - np.log(len(a))
        np.testing.assert_allclose(log_like[:, j], direct, rtol=1e-10, atol=1e-10)
    reference = lt.best_fit(a, b)
    np.testing.assert_allclose(best["delta_chi2"], reference["delta_chi2"], rtol=1e-12)
    assert best["template"][0] == 1 and best["orientation"][0] == 33
    limit, tail = lt.grid_limit(delta, log_like[:, 1])
    assert 0.0 < limit < delta[-1] and tail < 1e-3


def test_log_evidence_ratio_against_quadrature():
    a, b, scale = np.array([2.0, 0.5]), np.array([1.5, -0.7]), 1.3

    def one(ai, bi):
        prior = lambda d: 2 / (scale * np.sqrt(2 * np.pi)) * np.exp(-0.5 * d * d / scale**2)
        return quad(lambda d: prior(d) * np.exp(d * bi - 0.5 * d * d * ai), 0, np.inf)[0]

    expected = np.log(np.mean([one(*pair) for pair in zip(a, b)]))
    assert lt.log_evidence_ratio(a, b, scale) == pytest.approx(expected, abs=1e-9)


def test_healpy_alm_orders_and_checks_reality():
    lm = np.array([(l, m) for l in range(3) for m in range(-l, l + 1)])
    values = np.zeros(len(lm), complex)
    index = {tuple(row): i for i, row in enumerate(lm)}
    values[index[(2, 1)]], values[index[(2, -1)]] = 1 + 2j, -(1 - 2j)
    alm = lt.healpy_alm(lm, values, 4)
    assert alm[hp.Alm.getidx(4, 2, 1)] == 1 + 2j and np.count_nonzero(alm) == 1
    values[index[(2, -1)]] = 1 - 2j
    with pytest.raises(ValueError):
        lt.healpy_alm(lm, values, 4)


def test_read_planck_theory(tmp_path):
    ell = np.arange(2, 40)
    path = tmp_path / "theory.txt"
    np.savetxt(path, np.column_stack((ell, 1000.0 + ell, 0 * ell, 0 * ell, 0 * ell, 0 * ell)),
               header="L TT TE EE BB PP")
    cl = lt.read_planck_theory(path, 30)
    assert cl[0] == cl[1] == 0.0 and cl[10] == pytest.approx(2 * np.pi * 1010.0 / 110.0)
    np.savetxt(path, np.column_stack((ell, 1e-9 + 0 * ell)))
    with pytest.raises(ValueError):
        lt.read_planck_theory(path, 30)
