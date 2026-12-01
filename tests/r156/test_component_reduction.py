import healpy as hp
import numpy as np
import pytest

from scripts.r156 import component_reduction as cr


@pytest.fixture(scope="module")
def small():
    old = cr.NSIDE
    cr.NSIDE = 32
    theta = hp.pix2ang(32, np.arange(hp.nside2npix(32)))[0]
    mask = np.abs(theta - np.pi / 2) > 0.2
    masks = [mask, mask]
    zero = np.zeros(hp.nside2npix(32))
    gt = np.array([cr.masked_scores(hp.alm2map(cr.unit_alm(*c), 32, lmax=cr.LMAX, pixwin=False), zero, zero, masks)
                   [:len(cr.T_COLS)] for c in cr.T_COLS])
    none = np.zeros(hp.Alm.getsize(cr.LMAX), complex)
    gp = []
    for kind in (0, 1):
        for c in cr.P_COLS:
            u = cr.unit_alm(*c)
            f = hp.alm2map([none, u, none] if kind == 0 else [none, none, u], 32, lmax=cr.LMAX, pol=True, pixwin=False)
            gp.append(cr.masked_scores(*f, masks)[len(cr.T_COLS):])
    yield masks, gt, np.array(gp)
    cr.NSIDE = old


def test_normal_matrix_is_symmetric_positive(small):
    for g in small[1:]:
        assert np.abs(g - g.T).max() < 1e-10 * np.abs(g).max()
        assert np.linalg.eigvalsh(g).min() > 0


@pytest.mark.parametrize("lmax", [2, 3, 4, 6])
def test_recovers_masked_quadrupole(small, lmax):
    masks, gt, gp = small
    rng = np.random.default_rng(lmax)
    alms = [np.zeros(hp.Alm.getsize(cr.LMAX), complex) for _ in range(3)]
    truth = rng.normal(size=15)
    cols = [c for c in cr.P_COLS if c[0] == 2]
    for b, alm in enumerate(alms):
        for k, c in enumerate(cols):
            alm += truth[5 * b + k] * cr.unit_alm(*c)
    f = hp.alm2map(alms, 32, lmax=cr.LMAX, pol=True, pixwin=False)
    f[0] += 3.0
    ones = np.ones((2, cr.LMAX + 1))
    out = cr.fit(cr.masked_scores(*f, masks), gt, gp, ones, lmax)
    assert np.allclose(out, truth, atol=1e-9)


def test_response_divides_the_coefficients(small):
    masks, gt, gp = small
    f = hp.alm2map([cr.unit_alm(2, 1, 1)] * 3, 32, lmax=cr.LMAX, pol=True, pixwin=False)
    s = cr.masked_scores(*f, masks)
    r = np.full((2, cr.LMAX + 1), 0.5)
    assert np.allclose(cr.fit(s, gt, gp, r, 2), 2 * cr.fit(s, gt, gp, np.ones_like(r), 2))


def test_invalid_pixels_are_rejected(small):
    masks = small[0]
    bad = np.zeros(hp.nside2npix(32))
    bad[np.flatnonzero(masks[0])[0]] = hp.UNSEEN
    with pytest.raises(ValueError):
        cr.masked_scores(bad, bad * 0, bad * 0, masks)
