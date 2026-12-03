"""Conditional Gaussian calibration with uncertain cross covariance.

The covariance envelope is a reuse of the Hanebeck--Horn bounded-correlation
construction, not a novelty claim.  Real-data calls reuse
``scripts.r161.cross_covariance.minimum_discrepancy``.  An independent
generalized-eigenvalue implementation is provided for synthetic calibration.

Probability statements require the assumptions in each function's docstring.
In particular, supplying empirical matrices does not make them known population
covariances.  No catalogue data are downloaded or read by this module.

References:
  Hanebeck & Horn (2003), https://skoge.folk.ntnu.no/prost/proceedings/ecc03/pdfs/444.pdf
  Sellentin & Heavens (2016), eq. 19, https://arxiv.org/html/1511.05969v2
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.linalg import eigh
from scipy.stats import chi2, f, norm


FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class GaussianEnvelopeResult:
    """A conservative p-value under the fixed known-covariance model."""

    dimension: int
    rho: float
    q_lower: float
    p_upper: float
    production_minimum: float
    production_witness_relative_residual: float
    envelope_scale: float
    calibration: str = "fixed_known_marginals_gaussian_null_only"


@dataclass(frozen=True)
class DirectionalResult:
    projected_difference: float
    marginal_variance_1: float
    marginal_variance_2: float
    minimum_variance: float
    maximum_variance: float
    z_worst: float
    p_upper: float
    calibration: str = "direction_fixed_independently_of_test_vector"


@dataclass(frozen=True)
class WishartResult:
    dimension: int
    covariance_df: int
    quadratic: float
    mean_variance_inflation: float
    f_statistic: float
    f_df1: int
    f_df2: int
    p_value: float
    calibration: str = "independent_exact_gaussian_wishart_experiment"


def _rho(value: float) -> float:
    value = float(value)
    if not np.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError("rho must be finite and lie in [0, 1]")
    return value


def _spd(value: ArrayLike, name: str) -> FloatArray:
    matrix = np.asarray(value, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or not matrix.size:
        raise ValueError(f"{name} must be a nonempty square matrix")
    if not np.isfinite(matrix).all():
        raise ValueError(f"{name} must be finite")
    scale = float(np.max(np.abs(matrix)))
    if scale == 0 or np.max(np.abs(matrix - matrix.T)) > 1e-12 * scale:
        raise ValueError(f"{name} must be symmetric to relative tolerance 1e-12")
    matrix = (matrix + matrix.T) / 2.0
    try:
        np.linalg.cholesky(matrix)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"{name} must be positive definite; no jitter is added") from exc
    return matrix


def _vector(value: ArrayLike, p: int, name: str = "d") -> FloatArray:
    vector = np.asarray(value, dtype=np.float64)
    if vector.shape != (p,) or not np.isfinite(vector).all():
        raise ValueError(f"{name} must be a finite vector of length {p}")
    return vector


def _marginals(c1: ArrayLike, c2: ArrayLike) -> tuple[FloatArray, FloatArray]:
    first, second = _spd(c1, "C1"), _spd(c2, "C2")
    if first.shape != second.shape:
        raise ValueError("C1 and C2 must have the same shape")
    return first, second


def envelope_lower_bound(
    d: ArrayLike, c1: ArrayLike, c2: ArrayLike, rho: float, scale: float
) -> float:
    """Return an optimizer-safe lower bound on the minimum discrepancy.

    For any scale t>0, H=(1+rho*t)C1+(1+rho/t)C2 dominates every allowed
    difference covariance S.  Thus d'H^-1d <= min_S d'S^-1d.  We evaluate
    the equivalent variational lower bound 2d'w-w'Hw with w=solve(H,d),
    so imperfect linear-solve convergence cannot invalidate the algebraic
    inequality.  Ordinary floating-point roundoff is not interval-certified.
    """
    first, second = _marginals(c1, c2)
    delta = _vector(d, len(first))
    cap = _rho(rho)
    scale = float(scale)
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("scale must be finite and positive")
    envelope = (1.0 + cap * scale) * first + (1.0 + cap / scale) * second
    direction = np.linalg.solve(envelope, delta)
    lower = 2.0 * float(delta @ direction) - float(direction @ envelope @ direction)
    if not np.isfinite(lower):
        raise FloatingPointError("nonfinite envelope quadratic")
    return max(0.0, lower)


def known_covariance_gaussian_test(
    d: ArrayLike,
    c1: ArrayLike,
    c2: ArrayLike,
    *,
    rho: float,
    minimum_discrepancy_fn: Callable | None = None,
) -> GaussianEnvelopeResult:
    """Use the existing R161 solver, then safely calibrate its envelope.

    Null assumptions: the unselected p-vector d has mean zero and is Gaussian;
    C1,C2 are fixed known population marginal covariances; the actual cross
    block is C1^.5 K C2^.5 with ||K||_2 <= rho.  Under these assumptions,
    P(p_upper <= alpha) <= alpha uniformly in K.  The p-value is an envelope,
    not the exact distribution of an adaptively selected covariance estimate.

    It remains conservative at rho=1 for singular true difference covariance
    by the Gaussian quadratic domination argument; C1,C2 must remain SPD.
    There is no automatic correction for estimated marginals, fitted means,
    selected coordinates, or multiple variants.

    ``minimum_discrepancy_fn`` is dependency injection for integration/tests;
    its documented result fields are minimum, dual_direction, cross_block,
    witness_relative_residual.  With no injection this imports R161 lazily.
    """
    first, second = _marginals(c1, c2)
    delta = _vector(d, len(first))
    cap = _rho(rho)
    if minimum_discrepancy_fn is None:
        from scripts.r161.cross_covariance import minimum_discrepancy

        minimum_discrepancy_fn = minimum_discrepancy
    result = minimum_discrepancy_fn(delta, first, second, rho=cap)
    direction = _vector(result.dual_direction, len(delta), "dual_direction")
    if np.all(delta == 0):
        scale, lower = 1.0, 0.0
    else:
        a = float(direction @ first @ direction)
        b = float(direction @ second @ direction)
        if not (np.isfinite(a) and np.isfinite(b) and a > 0 and b > 0):
            raise ValueError("production solver returned a zero or invalid dual direction")
        scale = float(np.sqrt(b / a))
        lower = envelope_lower_bound(delta, first, second, cap, scale)
    return GaussianEnvelopeResult(
        dimension=len(delta), rho=cap, q_lower=lower,
        p_upper=float(chi2.sf(lower, len(delta))),
        production_minimum=float(result.minimum),
        production_witness_relative_residual=float(result.witness_relative_residual),
        envelope_scale=scale,
    )


def directional_gaussian_test(
    d: ArrayLike, c1: ArrayLike, c2: ArrayLike, direction: ArrayLike, *, rho: float
) -> DirectionalResult:
    """Sharp two-sided Gaussian p bound for a prechosen nonzero direction.

    The direction must be fixed before seeing d, or selected using a genuinely
    independent training experiment.  Optimizing this direction on the same d
    and using the returned one-dimensional p-value is invalid.  Spatially
    disjoint catalog subsets are not automatically independent experiments.
    """
    first, second = _marginals(c1, c2)
    delta = _vector(d, len(first))
    w = _vector(direction, len(first), "direction")
    if not np.any(w):
        raise ValueError("direction must be nonzero")
    cap = _rho(rho)
    # Directional normalization prevents arbitrary scale from overflowing.
    w = w / np.max(np.abs(w))
    a, b = float(w @ first @ w), float(w @ second @ w)
    cross = 2.0 * cap * np.sqrt(a) * np.sqrt(b)
    vmin, vmax = max(0.0, a + b - cross), a + b + cross
    projected = float(w @ delta)
    z = projected / np.sqrt(vmax)
    return DirectionalResult(projected, a, b, vmin, vmax, float(z),
                             float(2.0 * norm.sf(abs(z))))


def wishart_quadratic_test(
    residual: ArrayLike,
    covariance_estimate: ArrayLike,
    *,
    covariance_df: int,
    estimated_mean_n: int | None = None,
) -> WishartResult:
    """Exact independent-Gaussian/Wishart F calibration.

    Require nu*Chat ~ Wishart_p(Sigma,nu), independent of the Gaussian target
    vector.  If covariance uses N simulations centered by their sample mean,
    nu=N-1.  If the target residual subtracts that independent simulation mean
    based on n=estimated_mean_n simulations, its covariance is
    (1+1/n)*Sigma; the Gaussian sample mean is independent of Chat.

    The result is exact unconditionally over target and covariance simulations.
    It is not an exact F correction for a sum of separately estimated marginal
    covariances, heterogeneous spatial blocks, or B bootstrap resamples from
    one observed catalog.  B is not the Wishart degrees of freedom.
    """
    estimate = _spd(covariance_estimate, "covariance_estimate")
    delta = _vector(residual, len(estimate), "residual")
    p = len(delta)
    if isinstance(covariance_df, bool) or int(covariance_df) != covariance_df:
        raise ValueError("covariance_df must be an integer")
    nu = int(covariance_df)
    if nu < p:
        raise ValueError("covariance_df must be >= dimension for invertibility")
    inflation = 1.0
    if estimated_mean_n is not None:
        if (isinstance(estimated_mean_n, bool)
                or int(estimated_mean_n) != estimated_mean_n or estimated_mean_n < 1):
            raise ValueError("estimated_mean_n must be a positive integer")
        inflation += 1.0 / int(estimated_mean_n)
    quadratic = float(delta @ np.linalg.solve(estimate, delta))
    df2 = nu - p + 1
    statistic = df2 * quadratic / (nu * p * inflation)
    return WishartResult(p, nu, quadratic, inflation, statistic, p, df2,
                         float(f.sf(statistic, p, df2)))


class SyntheticEigenEnvelope:
    """Independent vectorized solver for synthetic calibration experiments.

    Eigh(C2,C1) yields V'C1V=I, V'C2V=diag(lambda).  For rows d, z=dV and
    q(t)=sum_j z_j^2/[1+rho*t+lambda_j*(1+rho/t)].  Its maximum is the exact
    covariance-envelope discrepancy.  Bisection brackets t between the square
    roots of the smallest/largest generalized eigenvalue.  The derivative has
    the sign of sum z_j^2*(lambda_j-t^2)/h_j(t)^2.

    This implementation is for independent validation, not the real-data path.
    No fitted covariances or actual catalog assumptions are inferred here.
    """

    def __init__(self, c1: ArrayLike, c2: ArrayLike, rho: float):
        self.c1, self.c2 = _marginals(c1, c2)
        self.rho = _rho(rho)
        self.eigenvalues, self.vectors = eigh(self.c2, self.c1, check_finite=True)
        if not np.isfinite(self.eigenvalues).all() or np.any(self.eigenvalues <= 0):
            raise FloatingPointError("invalid generalized eigenvalues")

    def evaluate(self, differences: ArrayLike, *, iterations: int = 64) -> tuple[FloatArray, FloatArray]:
        """Return per-row q_lower and scale, retaining a scalar input's shape."""
        values = np.asarray(differences, dtype=np.float64)
        p = len(self.c1)
        if values.ndim < 1 or values.shape[-1] != p or not np.isfinite(values).all():
            raise ValueError(f"differences must have final dimension {p} and be finite")
        if isinstance(iterations, bool) or int(iterations) != iterations or iterations < 1:
            raise ValueError("iterations must be a positive integer")
        shape = values.shape[:-1]
        z2 = np.square(values.reshape(-1, p) @ self.vectors)
        lam = self.eigenvalues
        if self.rho == 0:
            q = np.sum(z2 / (1.0 + lam), axis=1)
            return q.reshape(shape), np.ones(len(z2)).reshape(shape)
        low = np.full(len(z2), 0.5 * np.log(lam[0]))
        high = np.full(len(z2), 0.5 * np.log(lam[-1]))
        for _ in range(int(iterations)):
            middle = (low + high) / 2.0
            scale = np.exp(middle)
            h = ((1.0 + self.rho * scale[:, None])
                 + (1.0 + self.rho / scale[:, None]) * lam)
            g = np.sum((z2 / np.square(h)) * (np.square(scale[:, None]) - lam), axis=1)
            low = np.where(g < 0, middle, low)
            high = np.where(g >= 0, middle, high)
        scale = np.exp((low + high) / 2.0)
        h = ((1.0 + self.rho * scale[:, None])
             + (1.0 + self.rho / scale[:, None]) * lam)
        q = np.sum(z2 / h, axis=1)
        if not np.isfinite(q).all():
            raise FloatingPointError("nonfinite synthetic envelope result")
        return q.reshape(shape), scale.reshape(shape)


def paired_block_covariance(
    influence_1: ArrayLike, influence_2: ArrayLike, *, finite_block_correction: bool = True
) -> dict[str, FloatArray | float | int]:
    """Algebraic covariance from shared block multipliers, not its validation.

    Rows must refer to exactly the same fixed spatial/source blocks in both
    catalogs; missing catalog contributions are zero rows.  Entries are
    estimator-scale influence contributions, already including bread/Jacobian
    and normalization.  Both arrays must represent the same output vector.

    Centering and multiplying by G/(G-1) is the usual equal-block correction;
    it is not an exact finite-G correction for arbitrary heterogeneous blocks.
    Consistency requires justified spatial dependence/block assumptions.
    """
    first, second = np.asarray(influence_1, dtype=float), np.asarray(influence_2, dtype=float)
    if (first.ndim != 2 or first.shape != second.shape or first.shape[0] < 2
            or first.shape[1] < 1 or not np.isfinite(first).all() or not np.isfinite(second).all()):
        raise ValueError("influences must be finite matching (G,p) arrays with G>=2,p>=1")
    g = len(first)
    first = first - first.mean(axis=0)
    second = second - second.mean(axis=0)
    factor = g / (g - 1.0) if finite_block_correction else 1.0
    c1, c2, cross = factor * first.T @ first, factor * second.T @ second, factor * first.T @ second
    difference = first - second
    return {"C1": c1, "C2": c2, "X": cross,
            "S": factor * difference.T @ difference, "blocks": g, "factor": factor}
