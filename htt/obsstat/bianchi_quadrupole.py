"""Quadrupole tensor of regular Bianchi skies in the R105 Commander estimator.

At first order in the spatial curvature a regular Bianchi history of any type
has the sky (BASS research/r155_cloud_convergent_closure/THEORY.md, D1)

    Delta T / T (n) = g_T Sigma_ab n_a n_b,   E tensor = g_E Sigma_ab,   B = 0,

where Sigma_ab is the present Hubble-normalized shear, Sigma = -c S(N, A), S is
the trace-free 3-curvature of the algebra, and g_T, g_E depend only on the
background cosmology and the ionization history.  The fifteen R105 coefficients
(T, E, B; real basis m0, sqrt2 Re/Im Y21, Y22) are then linear in the five
components of one trace-free tensor.  This module estimates that tensor.

It supplies arithmetic only.  Whether the simulation bank is an adequate null for
the polarization channels is a separate obligation (SQ-CMB-NULL).
"""
from dataclasses import dataclass

import numpy as np
from scipy.linalg import cholesky, solve_triangular

from htt.obsstat.ensemble_response import loo_mahalanobis, upper_tail_counts

T_CMB_UK = 2.72548e6
NORM = np.sqrt(15.0 / (8.0 * np.pi))  # |tensor|_F = NORM * |coefficients|
CHANNELS = {"T": slice(0, 5), "E": slice(5, 10), "B": slice(10, 15)}


def _unit(i, j):
    m = np.zeros((3, 3))
    m[i, j] = m[j, i] = 1.0
    return m


_A = np.sqrt(5.0 / (16.0 * np.pi))
_B = np.sqrt(15.0 / (4.0 * np.pi))
# real_quadrupoles of scripts/r105/commander_transfer.py as matrices, R_k(n) = M_k : n n.
BASIS = np.stack([_A * np.diag([-1.0, -1.0, 2.0]), -0.5 * _B * _unit(0, 2),
                  -0.5 * _B * _unit(1, 2), 0.5 * _B * np.diag([1.0, -1.0, 0.0]),
                  0.5 * _B * _unit(0, 1)])
BASIS.setflags(write=False)
_EPS = np.zeros((3, 3, 3))
for _i, _j, _k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
    _EPS[_i, _j, _k], _EPS[_i, _k, _j] = 1.0, -1.0


def _finite(value, shape, name):
    array = np.asarray(value, dtype=float)
    if array.shape[-len(shape):] != shape or not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite with trailing shape {shape}")
    return array


def coefficients(tensor):
    """Real-basis coefficients of T_ab n_a n_b for a symmetric trace-free tensor."""
    t = _finite(tensor, (3, 3), "tensor")
    scale = max(float(np.max(np.abs(t))), np.finfo(float).tiny)
    if (np.max(np.abs(t - np.swapaxes(t, -1, -2))) > 1e-12 * scale
            or np.max(np.abs(np.trace(t, axis1=-2, axis2=-1))) > 1e-12 * scale):
        raise ValueError("tensor must be symmetric and trace-free")
    return 8.0 * np.pi / 15.0 * np.einsum("...ab,kab->...k", t, BASIS)


def tensor(q):
    """Inverse of `coefficients`."""
    return np.einsum("...k,kab->...ab", _finite(q, (5,), "coefficients"), BASIS)


def curvature_stf(n, a):
    """Trace-free Hubble-normalized 3-curvature S_ab of a Bianchi algebra (N_ab, A_a).

    b_ab = 2 N_ac N_cb - (tr N) N_ab,  S = b - 2 eps_cd(a N_b)c A_d - trace, the
    convention of the BASS final state (`curvature_stf`).
    """
    n = _finite(n, (3, 3), "n")
    a = _finite(a, (3,), "a")
    if np.max(np.abs(n - n.T)) > 1e-12 * max(np.max(np.abs(n)), np.finfo(float).tiny):
        raise ValueError("n must be symmetric")
    twist = np.einsum("cda,bc,d->ab", _EPS, n, a)
    s = 2.0 * n @ n - np.trace(n) * n - (twist + twist.T)
    return s - np.trace(s) / 3.0 * np.eye(3)


def curvature_scalar(n, a):
    """K = (tr N^2 - (tr N)^2 / 2) / 6 + A^2, so that Omega_k = -K."""
    n = _finite(n, (3, 3), "n")
    a = _finite(a, (3,), "a")
    return (np.trace(n @ n) - 0.5 * np.trace(n) ** 2) / 6.0 + a @ a


def shape(t):
    """Frobenius norm and shape chi = sqrt6 tr(T^3) / (tr T^2)^(3/2) in [-1, 1].

    chi = +1: one positive axis (prolate), chi = -1: one negative axis (oblate),
    chi = 0: eigenvalues (+, 0, -).
    """
    t = _finite(t, (3, 3), "tensor")
    norm2 = np.einsum("...ab,...ab->...", t, t)
    cube = np.einsum("...ab,...bc,...ca->...", t, t, t)
    with np.errstate(invalid="ignore", divide="ignore"):
        chi = np.where(norm2 > 0, np.sqrt(6.0) * cube / norm2**1.5, np.nan)
    return np.sqrt(norm2), np.clip(chi, -1.0, 1.0)


# Canonical orthonormal-frame data N = diag(n1, n2, n3), A = (a, 0, 0); for class B,
# a^2 = h n2 n3.  `u`, `v` are free ratios (None where the type has none).
def canonical(bianchi_type, u=1.0, v=1.0, h=None):
    """A representative (N, A) of unit scale for the named type."""
    u, v = float(u), float(v)
    if not (u > 0 and v > 0 and np.isfinite(u) and np.isfinite(v)):
        raise ValueError("ratios must be positive and finite")
    class_a = {"I": (0, 0, 0), "II": (1, 0, 0), "VI0": (0, 1, -u), "VII0": (0, 1, u),
               "VIII": (-v, 1, u), "IX": (v, 1, u)}
    if bianchi_type in class_a:
        return np.diag(np.array(class_a[bianchi_type], dtype=float)), np.zeros(3)
    if bianchi_type == "V":
        return np.zeros((3, 3)), np.array([1.0, 0.0, 0.0])
    if bianchi_type == "IV":
        return np.diag([0.0, 0.0, 1.0]), np.array([u, 0.0, 0.0])
    fixed = {"III": -1.0, "VIstar": -1.0 / 9.0}
    if bianchi_type in fixed:
        bianchi_type, h = "VIh", fixed[bianchi_type]
    if bianchi_type == "VIh":
        if h is None or not h < 0:
            raise ValueError("VIh needs h < 0")
        return np.diag([0.0, 1.0, -u]), np.array([np.sqrt(-h * u), 0.0, 0.0])
    if bianchi_type == "VIIh":
        if h is None or not h > 0:
            raise ValueError("VIIh needs h > 0")
        return np.diag([0.0, 1.0, u]), np.array([np.sqrt(h * u), 0.0, 0.0])
    raise ValueError(f"unknown Bianchi type {bianchi_type!r}")


def shape_of_ratio(r):
    """Shape of S for N = diag(0, n2, n3), A = (a, 0, 0).

    The eigenvalues of S are (n2 - n3)^2 (-1/3, 1/6 + r, 1/6 - r) with
    r = sqrt((n2 + n3)^2 / 4 + a^2) / |n2 - n3|, so chi rises from -1 at r = 0
    through 0 at r = 1/6 to +1 at r = 1/2 and then falls to 0 as r grows.
    """
    r = np.asarray(r, dtype=float)
    return np.sqrt(6.0) * (r * r - 1.0 / 36.0) / (1.0 / 6.0 + 2.0 * r * r) ** 1.5


def curvature_shape_range(bianchi_type, h=None):
    """Closure (chi_min, chi_max) of the shapes of S(N, A) over the named type.

    None when S vanishes identically (I, V).  In the one-ratio types r covers
    VI_0: [0, 1/2), VII_0, VII_h, IV: (1/2, inf), II and III: {1/2}, VI_h: between
    sqrt(|h|)/2 and 1/2.  VIII and IX reach every shape.
    """
    if bianchi_type in ("I", "V"):
        return None
    if bianchi_type in ("II", "III"):
        return (1.0, 1.0)
    if bianchi_type in ("VII0", "VIIh", "IV"):
        return (0.0, 1.0)
    if bianchi_type in ("VI0", "VIII", "IX"):
        return (-1.0, 1.0)
    if bianchi_type == "VIstar":
        h = -1.0 / 9.0
    if bianchi_type in ("VIh", "VIstar"):
        if h is None or not h < 0:
            raise ValueError("VIh needs h < 0")
        return (float(shape_of_ratio(0.5 * np.sqrt(-h))), 1.0)
    raise ValueError(f"unknown Bianchi type {bianchi_type!r}")


@dataclass(frozen=True)
class Transfer:
    """Quadrupole transfer coefficients of the regular mode."""
    g_t: float
    g_e: float
    t_cmb_uk: float = T_CMB_UK

    def design(self):
        """15 x 5 response of the R105 coefficients (micro-kelvin) to the tensor coefficients."""
        a = np.zeros((15, 5))
        a[CHANNELS["T"]] = self.t_cmb_uk * self.g_t * np.eye(5)
        a[CHANNELS["E"]] = self.t_cmb_uk * self.g_e * np.eye(5)
        return a


def _index(channels):
    if not channels or any(c not in CHANNELS for c in channels) or len(set(channels)) != len(channels):
        raise ValueError("channels must be a nonempty subset of 'TEB' without repeats")
    return np.concatenate([np.arange(15)[CHANNELS[c]] for c in channels])


@dataclass(frozen=True)
class TensorEstimate:
    """Generalized least-squares estimate of the five tensor coefficients."""
    q: np.ndarray
    fisher: np.ndarray
    chi2_null: float
    chi2_min: float
    n_sim: int
    n_data: int
    channels: str

    @property
    def covariance(self):
        return np.linalg.inv(self.fisher)

    @property
    def scale(self):
        """Scale matrix factor of the Sellentin-Heavens t posterior (dof n_sim - 5)."""
        return (self.n_sim - 1.0 + self.chi2_min) / (self.n_sim - 5.0)

    def shear(self):
        return tensor(self.q)

    def log_likelihood(self, q):
        """Marginal log-likelihood of tensor coefficients, up to a constant."""
        d = np.asarray(q, dtype=float) - self.q
        form = np.einsum("...i,ij,...j->...", d, self.fisher, d)
        return -0.5 * self.n_sim * np.log1p(form / (self.n_sim - 1.0 + self.chi2_min))

    def log_bayes_factor(self, prior_sigma):
        """ln B(tensor : none) for a Gaussian prior N(0, prior_sigma^2 I) on the coefficients.

        Gaussian limit of the likelihood (large n_sim).
        """
        s2 = float(prior_sigma) ** 2
        if not s2 > 0:
            raise ValueError("prior_sigma must be positive")
        b = self.fisher @ self.q
        m = self.fisher + np.eye(5) / s2
        _, logdet = np.linalg.slogdet(np.eye(5) + s2 * self.fisher)
        return float(-0.5 * logdet + 0.5 * b @ np.linalg.solve(m, b))


def estimate(observed, simulations, transfer, *, channels="TE", center=True,
             polarization_inflation=1.0):
    """Tensor coefficients from the R105 vector and a simulation bank.

    `center` subtracts the simulation mean from the observation; the covariance is the
    sample covariance of the bank.  `polarization_inflation` multiplies the E and B
    deviations of the bank about their mean (a variance factor f^2), as a declared
    widening of the polarization null.
    """
    y = _finite(observed, (15,), "observed")
    sims = _finite(simulations, (15,), "simulations")
    if sims.ndim != 2 or polarization_inflation <= 0:
        raise ValueError("simulations must have shape (n, 15) and the inflation be positive")
    idx = _index(channels)
    n, p = sims.shape[0], idx.size
    if n < p + 6:
        raise ValueError("the bank is too small for this channel set")
    mean = sims.mean(axis=0)
    widen = np.ones(15)
    widen[5:] = polarization_inflation
    rows = ((sims - mean) * widen)[:, idx]
    data = (y - mean if center else y)[idx]
    design = transfer.design()[idx]
    if np.linalg.matrix_rank(design) < 5:
        raise ValueError("the selected channels do not determine the tensor")
    lower = cholesky(rows.T @ rows / (n - 1.0), lower=True)
    wa = solve_triangular(lower, design, lower=True)
    wy = solve_triangular(lower, data, lower=True)
    fisher = wa.T @ wa
    q = np.linalg.solve(fisher, wa.T @ wy)
    chi2_null = float(wy @ wy)
    resid = wy - wa @ q
    return TensorEstimate(q, fisher, chi2_null, float(resid @ resid), n, p, channels)


def sphere_directions(count=8192, seed=20261201):
    """Deterministic, nearly uniform unit vectors on S^4."""
    x = np.random.default_rng(seed).standard_normal((count, 5))
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def axisymmetric_directions(sign, count=4096):
    """Unit coefficient vectors of sign * (n n - 1/3) over a Fibonacci set of axes n."""
    if sign not in (-1, 1):
        raise ValueError("sign must be +1 or -1")
    k = np.arange(count) + 0.5
    z = 1.0 - 2.0 * k / count
    phi = np.pi * (1.0 + np.sqrt(5.0)) * k
    axis = np.stack([np.sqrt(1 - z * z) * np.cos(phi), np.sqrt(1 - z * z) * np.sin(phi), z], 1)
    t = sign * (np.einsum("ia,ib->iab", axis, axis) - np.eye(3) / 3.0)
    q = coefficients(t)
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def norm_upper_limit(fit, probability=0.95, *, directions=None, measure_power=4,
                     r_max=None, grid=1200):
    """Posterior upper limit on the Frobenius norm of the tensor.

    The posterior is integrated on rays r * d over the supplied unit coefficient
    directions `d` (default: all of S^4) with radial measure r^measure_power dr:
    4 is the flat prior on the five coefficients, 2 the induced measure of a
    three-parameter axisymmetric family, 0 a flat prior on the norm itself.
    """
    d = sphere_directions() if directions is None else _finite(directions, (5,), "directions")
    if not 0 < probability < 1 or measure_power < 0:
        raise ValueError("probability must lie in (0, 1) and measure_power be non-negative")
    sigma = np.sqrt(np.max(np.linalg.eigvalsh(fit.covariance)) * fit.scale)
    r_max = r_max or (np.linalg.norm(fit.q) + 12.0 * sigma)
    r = np.linspace(0.0, r_max, grid + 1)
    a = np.einsum("ji,ik,jk->j", d, fit.fisher, d)
    b = d @ (fit.fisher @ fit.q)
    c = fit.q @ fit.fisher @ fit.q
    form = np.maximum(a[:, None] * r**2 - 2.0 * b[:, None] * r + c, 0.0)
    like = np.exp(-0.5 * fit.n_sim * np.log1p(form / (fit.n_sim - 1.0 + fit.chi2_min))).mean(0)
    density = like * r**measure_power
    cdf = np.concatenate([[0.0], np.cumsum(0.5 * (density[1:] + density[:-1]) * np.diff(r))])
    if cdf[-1] <= 0 or density[-1] > 1e-6 * density.max():
        raise ValueError("radial grid does not contain the posterior")
    return float(NORM * np.interp(probability * cdf[-1], cdf, r))


def shape_filter(directions, chi_range):
    """Directions whose tensor shape lies in the closed interval chi_range."""
    lo, hi = chi_range
    _, chi = shape(tensor(directions))
    keep = (chi >= lo) & (chi <= hi)
    if not keep.any():
        raise ValueError("no direction has a shape in the requested interval")
    return directions[keep]


def improvement_rank(observed, simulations, transfer, *, channels="TE"):
    """Exchangeable rank of the template improvement of the observation in the pooled bank.

    The improvement of a row is its squared leave-one-out Mahalanobis distance minus that
    of its projection on the complement of the template subspace, each from the other
    rows of the pooled bank.  Returns (improvement of the observation, number of pooled
    rows with an improvement at least as large, pooled size).  The count is valid as a
    rank only if the observation is exchangeable with the bank under the null.
    """
    y = _finite(observed, (15,), "observed")
    sims = _finite(simulations, (15,), "simulations")
    idx = _index(channels)
    rows = np.vstack([y, sims])[:, idx]
    design = transfer.design()[idx]
    total = loo_mahalanobis(rows)
    if idx.size > 5:
        u, _, _ = np.linalg.svd(design, full_matrices=True)
        total = total - loo_mahalanobis(rows @ u[:, 5:])
    return float(total[0]), int(upper_tail_counts(total)[0]), rows.shape[0]
