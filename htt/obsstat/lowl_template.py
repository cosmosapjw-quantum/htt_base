"""Low-l temperature likelihood of a deterministic sky template with free orientation.

Model for the masked, beam-smoothed, low-resolution temperature map d (micro-kelvin):

    d = delta * t_R + s + n,     s ~ N(0, S(C_l)),   n ~ N(0, noise^2),

where t_R is the template of unit amplitude rotated by R, S is the isotropic Gaussian
covariance of the fiducial spectrum and n is white regularization noise that is added to
the map.  Monopole and dipole carry a large prior variance, which marginalizes them.
For one orientation the amplitude is a linear parameter:

    A_R = t_R' C^-1 t_R,    B_R = t_R' C^-1 d,    ln L(delta) = delta B_R - delta^2 A_R / 2.

The orientation is integrated with the invariant measure of the rotation group.  Maps
are the band-limited field sampled at pixel centres: no pixel window enters anywhere.

Templates of the twisted homogeneous backgrounds (BASS research/r155, TWIST_TEMPLATES)
are given in a frame whose x axis is the twist axis.  `axis_to_pole` turns that axis to
the pole, after which `orientations` enumerates the axis direction over the sphere and
the angle about the axis over half a turn (the pattern is invariant under a half turn
about the twist axis, and a quarter turn changes the sign of delta).
"""
from __future__ import annotations

import healpy as hp
import numpy as np
from numpy.polynomial.legendre import legval
from scipy.linalg import cho_factor, cho_solve
from scipy.special import log_ndtr, logsumexp

T_CMB_UK = 2.72548e6
MARGINAL_VARIANCE_UK2 = 1.0e8


def healpy_alm(lm, values, lmax):
    """Complex a_lm in healpy order from rows (l, m), all m, of a real field."""
    lm, values = np.asarray(lm), np.asarray(values, complex)
    table = {(int(l), int(m)): v for (l, m), v in zip(lm, values)}
    out = np.zeros(hp.Alm.getsize(lmax), complex)
    worst = 0.0
    for l in range(lmax + 1):
        for m in range(l + 1):
            out[hp.Alm.getidx(lmax, l, m)] = table.get((l, m), 0.0)
            if (l, -m) in table:
                worst = max(worst, abs(table[(l, -m)] - (-1) ** m * np.conj(table.get((l, m), 0.0))))
    scale = np.abs(values).max()
    if scale > 0 and worst > 1e-8 * scale:
        raise ValueError("the coefficients do not describe a real field")
    return out


def axis_to_pole(alm, lmax):
    """Rotate a template whose distinguished axis is x so that the axis is the pole."""
    out = np.array(alm, complex)
    hp.rotate_alm(out, 0.0, -0.5 * np.pi, 0.0, lmax=lmax)
    return out


def mirror(alm, lmax):
    """Point reflection of the sky: the template of the opposite handedness."""
    l = hp.Alm.getlm(lmax)[0]
    return np.asarray(alm) * (-1.0) ** l


def odd_m_fraction(alm, lmax):
    """Power fraction in odd m; zero for a pattern invariant under a half turn about the pole."""
    m = hp.Alm.getlm(lmax)[1]
    weight = np.where(m == 0, 1.0, 2.0) * np.abs(alm) ** 2
    return float(weight[m % 2 == 1].sum() / weight.sum())


def orientations(axis_nside, n_psi, psi_period=np.pi):
    """Euler angles (psi, theta, phi) with equal weights under the invariant measure."""
    theta, phi = hp.pix2ang(axis_nside, np.arange(hp.nside2npix(axis_nside)))
    psi = (np.arange(n_psi) + 0.5) * psi_period / n_psi
    return np.column_stack((np.repeat(psi, len(theta)), np.tile(theta, n_psi), np.tile(phi, n_psi)))


def read_planck_theory(path, lmax):
    """C_l^TT in micro-kelvin^2 from a Planck best-fit theory table of D_l (columns L, TT, ...)."""
    rows = np.loadtxt(path)
    ell, d_tt = rows[:, 0].astype(int), rows[:, 1]
    if ell[0] != 2 or np.any(np.diff(ell) != 1) or ell[-1] < lmax:
        raise ValueError("expected consecutive multipoles from 2 up to at least lmax")
    if not 300.0 < d_tt[0] < 3000.0:
        raise ValueError("D_2^TT is not of order 10^3 micro-kelvin^2: check the units of the table")
    cl = np.zeros(lmax + 1)
    keep = ell <= lmax
    cl[ell[keep]] = 2 * np.pi * d_tt[keep] / (ell[keep] * (ell[keep] + 1.0))
    return cl


class Likelihood:
    """Gaussian pixel likelihood on the unmasked pixels of a low-resolution map."""

    def __init__(self, nside, cl_uk2, fwhm_rad, mask, noise_uk, lmax=None):
        self.nside, self.lmax = nside, lmax or 3 * nside - 1
        cl = np.asarray(cl_uk2, float)
        if len(cl) <= self.lmax:
            raise ValueError("the spectrum does not reach lmax")
        mask = np.asarray(mask, bool)
        if mask.shape != (hp.nside2npix(nside),):
            raise ValueError("the mask must be a map at the working resolution")
        self.pixels = np.flatnonzero(mask)
        self.beam = hp.gauss_beam(fwhm_rad, lmax=self.lmax)
        self.cl, self.noise = cl[:self.lmax + 1].copy(), float(noise_uk)
        ell = np.arange(self.lmax + 1)
        coefficients = (2 * ell + 1) / (4 * np.pi) * self.cl * self.beam**2
        coefficients[0], coefficients[1] = MARGINAL_VARIANCE_UK2, 3 * MARGINAL_VARIANCE_UK2
        v = np.array(hp.pix2vec(nside, self.pixels)).T
        covariance = legval(np.clip(v @ v.T, -1.0, 1.0), coefficients)
        covariance[np.diag_indices_from(covariance)] += self.noise**2
        self.factor = cho_factor(covariance, lower=True, overwrite_a=True, check_finite=False)
        self._operators = {}

    def solve(self, columns):
        return cho_solve(self.factor, columns, check_finite=False)

    def synthesize(self, alm):
        """Beam-smoothed map of harmonic coefficients on the unmasked pixels."""
        smoothed = hp.almxfl(np.asarray(alm, complex), self.beam)
        return hp.alm2map(smoothed, self.nside, lmax=self.lmax, pixwin=False)[self.pixels]

    def template(self, alm, angles):
        """Unit-amplitude template in micro-kelvin for one Euler triple (psi, theta, phi)."""
        rotated = np.array(alm, complex)
        hp.rotate_alm(rotated, *map(float, angles), lmax=self.lmax)
        return T_CMB_UK * self.synthesize(rotated)

    def simulate(self, rng, count):
        """Null maps: Gaussian sky of the fiducial spectrum plus regularization noise."""
        out = np.empty((len(self.pixels), count))
        for j in range(count):
            out[:, j] = self.synthesize(_synalm(rng, self.cl))
        return out + self.noise * rng.normal(size=out.shape)

    def operator(self, template_lmax):
        """Maps of the real harmonic basis up to template_lmax, and C^-1 applied to them.

        The basis vector of a template is (Re a_lm for m >= 0, Im a_lm for m > 0) in healpy
        order; the maps are in micro-kelvin per unit Delta T / T.
        """
        if template_lmax not in self._operators:
            size = hp.Alm.getsize(template_lmax)
            m = hp.Alm.getlm(template_lmax)[1]
            beam = self.beam[:template_lmax + 1]
            columns = []
            for index, value in [(i, 1.0) for i in range(size)] + [(i, 1j) for i in np.flatnonzero(m > 0)]:
                unit = np.zeros(size, complex)
                unit[index] = value
                columns.append(hp.alm2map(hp.almxfl(unit, beam), self.nside, lmax=template_lmax,
                                          pixwin=False)[self.pixels])
            basis = T_CMB_UK * np.column_stack(columns)
            self._operators[template_lmax] = (basis, self.solve(basis))
        return self._operators[template_lmax]

    def scan(self, alm, angles, data, template_lmax=None):
        """A (n_orient,) and B (n_orient, n_data) for the columns of `data`.

        The template is truncated at template_lmax (default: the working lmax).  Rotations
        that share (psi, theta) are done once; the turn by phi is a phase.  The cost per
        orientation is one quadratic form of size (template_lmax + 1)^2.
        """
        cut, quadratic, linear = self._weights(template_lmax, data)
        angles = np.asarray(angles, float).reshape(-1, 3)
        a = np.empty(len(angles))
        b = np.empty((len(angles), linear.shape[1]))
        for rows, x in self._rotations(alm, angles, cut):
            a[rows] = np.einsum("ij,ij->i", x @ quadratic, x)
            b[rows] = x @ linear
        return a, b

    def marginal(self, alms, angles, data, delta, template_lmax=None):
        """Orientation-averaged likelihood of delta on a grid, without storing the scan.

        `alms` lists templates that share the orientation grid (the two handednesses).
        Returns ln of the mean over templates and orientations of
        exp(delta B - delta^2 A / 2) with shape (len(delta), n_data), the best fit with
        delta >= 0 per data column, and all values of A.
        """
        cut, quadratic, linear = self._weights(template_lmax, data)
        angles = np.asarray(angles, float).reshape(-1, 3)
        delta = np.asarray(delta, float)
        columns = np.arange(linear.shape[1])
        log_sum = np.full((len(delta), len(columns)), -np.inf)
        best = {"delta_chi2": np.zeros(len(columns)), "delta": np.zeros(len(columns)),
                "orientation": np.zeros(len(columns), int), "template": np.zeros(len(columns), int)}
        every_a = []
        for k, alm in enumerate(alms):
            for rows, x in self._rotations(alm, angles, cut):
                a = np.einsum("ij,ij->i", x @ quadratic, x)
                b = x @ linear
                every_a.append(a)
                gain = np.where(b > 0, b * b, 0.0) / a[:, None]
                top = gain.argmax(axis=0)
                better = gain[top, columns] > best["delta_chi2"]
                best["delta_chi2"][better] = gain[top, columns][better]
                best["delta"][better] = (b[top, columns] / a[top])[better]
                best["orientation"][better] = rows[top][better]
                best["template"][better] = k
                exponent = (delta[:, None, None] * b[None, :, :]
                            - 0.5 * (delta**2)[:, None, None] * a[None, :, None])
                log_sum = np.logaddexp(log_sum, logsumexp(exponent, axis=1))
        return log_sum - np.log(len(alms) * len(angles)), best, np.concatenate(every_a)

    def _weights(self, template_lmax, data):
        cut = self.lmax if template_lmax is None else int(template_lmax)
        if not 2 <= cut <= self.lmax:
            raise ValueError("template_lmax must lie between 2 and the working lmax")
        data = np.asarray(data, float).reshape(len(self.pixels), -1)
        basis, weighted = self.operator(cut)
        return cut, basis.T @ weighted, weighted.T @ data

    def _rotations(self, alm, angles, cut):
        """Yield (rows, basis vectors) for the groups of orientations that share (psi, theta)."""
        short = hp.resize_alm(np.asarray(alm, complex), self.lmax, self.lmax, cut, cut)
        m = hp.Alm.getlm(cut)[1]
        order = np.lexsort((angles[:, 1], angles[:, 0]))
        breaks = np.flatnonzero(np.any(np.diff(angles[order, :2], axis=0) != 0, axis=1)) + 1
        for rows in np.split(order, breaks):
            rotated = short.copy()
            hp.rotate_alm(rotated, float(angles[rows[0], 0]), float(angles[rows[0], 1]), 0.0, lmax=cut)
            turned = rotated[None, :] * np.exp(-1j * m[None, :] * angles[rows, 2][:, None])
            yield rows, np.concatenate((turned.real, turned.imag[:, m > 0]), axis=1)

    def retained_power(self, alm, template_lmax):
        """Fraction of the beam-smoothed template power at l <= template_lmax (l >= 2)."""
        l, m = hp.Alm.getlm(self.lmax)
        weight = np.where(m == 0, 1.0, 2.0) * np.abs(np.asarray(alm) * self.beam[l]) ** 2
        weight[l < 2] = 0.0
        return float(weight[l <= template_lmax].sum() / weight.sum())


def _synalm(rng, cl):
    """Gaussian a_lm of a real field with spectrum cl, from a numpy generator."""
    lmax = len(cl) - 1
    l, m = hp.Alm.getlm(lmax)
    real, imag = rng.normal(size=len(l)), rng.normal(size=len(l))
    alm = np.where(m == 0, real, (real + 1j * imag) / np.sqrt(2.0)) * np.sqrt(cl[l])
    return alm.astype(complex)


def best_fit(a, b):
    """Largest improvement of chi^2 over orientations with delta >= 0, per data column."""
    b = np.asarray(b, float).reshape(len(a), -1)
    gain = np.where(b > 0, b**2, 0.0) / a[:, None]
    index = gain.argmax(axis=0)
    columns = np.arange(b.shape[1])
    return {"delta_chi2": gain[index, columns], "orientation": index,
            "delta": np.maximum(b[index, columns], 0.0) / a[index]}


def cumulative_posterior(delta, log_like, measure_power=1):
    """Cumulative distribution of delta on the grid for the prior delta^measure_power.

    The prior power 1 is flat in the two components of the perturbation (amplitude and
    angle about the axis); 0 is flat in the amplitude.
    """
    density = np.exp(log_like - np.max(log_like)) * delta**measure_power
    cumulative = np.concatenate(([0.0], np.cumsum(0.5 * (density[1:] + density[:-1]) * np.diff(delta))))
    return cumulative / cumulative[-1]


def grid_limit(delta, log_like, probability=0.95, measure_power=1):
    """Upper limit from a tabulated likelihood, and the density at the grid end over its maximum.

    A second value that is not small means the grid ends before the posterior does.
    """
    density = np.exp(log_like - np.max(log_like)) * delta**measure_power
    limit = np.interp(probability, cumulative_posterior(delta, log_like, measure_power), delta)
    return float(limit), float(density[-1] / density.max())


def amplitude_posterior(a, b, grid_size=400, measure_power=1):
    """Grid and cumulative posterior of delta >= 0 for one data column of a stored scan."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if b.shape != a.shape:
        raise ValueError("one data column at a time")
    top = float(np.max(np.maximum(b, 0.0) / a + 6.0 / np.sqrt(a)))
    delta = np.linspace(0.0, top, grid_size)
    log_like = logsumexp(delta[:, None] * b[None, :] - 0.5 * delta[:, None] ** 2 * a[None, :], axis=1)
    return delta, cumulative_posterior(delta, log_like, measure_power)


def upper_limit(a, b, probability=0.95, measure_power=1, grid_size=400):
    delta, cumulative = amplitude_posterior(a, b, grid_size, measure_power)
    return float(np.interp(probability, cumulative, delta))


def log_evidence_ratio(a, b, prior_scale):
    """ln of the evidence ratio against delta = 0 for a half-normal prior of the given scale."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    precision = a + 1.0 / prior_scale**2
    # Integral over delta >= 0 of exp(delta b - delta^2 precision / 2) times the prior density.
    per_orientation = (0.5 * b**2 / precision + log_ndtr(b / np.sqrt(precision))
                       + np.log(2.0) - 0.5 * np.log(precision * prior_scale**2))
    return float(logsumexp(per_orientation) - np.log(len(a)))
