"""Permutation-symmetric, finite-ensemble diagnostics on measured real features."""
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
from scipy.linalg import cholesky, solve_triangular
from scipy.linalg.lapack import dpocon
from scipy.stats import rankdata


# R105/R108 observed.fit_uK and paired.fit_uK flatten field first, then real m.
_T = tuple(range(5))
_E = tuple(range(5, 10))
_B = tuple(range(10, 15))
COMMANDER_VIEWS = MappingProxyType({
    "joint15": _T + _E + _B, "T5": _T, "E5": _E, "B5": _B,
    "TE10": _T + _E, "TB10": _T + _B, "EB10": _E + _B,
})


def _real(value, name):
    a = np.asarray(value)
    if a.dtype.kind not in "fiu":
        raise ValueError(f"{name} must contain real numeric values")
    a = np.asarray(a, dtype=np.float64)
    if not np.isfinite(a).all():
        raise ValueError(f"{name} contains non-finite values")
    return a


def _rows(value, name):
    a = _real(value, name)
    if a.ndim != 2 or min(a.shape) == 0:
        raise ValueError(f"{name} must have nonempty shape (rows, features)")
    return a


@dataclass(frozen=True)
class _Scatter:
    offset: np.ndarray
    scale: np.ndarray
    center: np.ndarray
    lower: np.ndarray
    reciprocal_condition: float


def _fit_scatter(x):
    # Canonical order makes floating-point reductions independent of row order.
    # Reuse a single score for exact duplicate rows so their ranks are tied.
    unique, inverse, counts = np.unique(x, axis=0, return_inverse=True, return_counts=True)
    inverse = inverse.reshape(-1)
    n, p = x.shape
    offset = unique[0]
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        differences = unique - offset
        scale = np.max(np.abs(differences), axis=0)
        if np.any(scale == 0):
            raise ValueError("sample scatter is singular (constant feature)")
        scaled = differences / scale
        center = (counts @ scaled) / n
        y = scaled - center
        scatter = y.T @ (counts[:,None] * y)
    try:
        lower = cholesky(scatter, lower=True)
    except np.linalg.LinAlgError as exc:
        raise ValueError("sample scatter is not positive definite") from exc
    rcond, info = dpocon(lower, np.linalg.norm(scatter, ord=1), uplo="L")
    if info != 0 or not np.isfinite(rcond) or rcond <= 16*p*np.finfo(float).eps:
        raise ValueError("sample scatter is numerically rank deficient after column scaling")
    return _Scatter(offset, scale, center, lower, rcond), y, inverse


def _quadratic(centered, lower):
    white = solve_triangular(lower, centered.T, lower=True)
    values = np.einsum("ij,ij->j", white, white)
    if not np.isfinite(values).all():
        raise ValueError("Mahalanobis calculation overflowed")
    return values


def loo_mahalanobis(rows):
    """All-row LOO squared distances using unbiased (N-2 divisor) training covariance.

    Requires N>=p+2 and numerically full-rank scatter for every omission. Each
    score uses the other N-1 rows, including when rows[0] is an observation.
    """
    x = _rows(rows, "pooled features")
    n, p = x.shape
    if n < p + 2:
        raise ValueError("leave-one-out requires N>=p+2")
    fit, y, inverse = _fit_scatter(x)
    leverages = _quadratic(y, fit.lower)
    ratio = n / (n - 1)
    denom = 1. - ratio * leverages
    # Reject numerically unresolved rank-one downdates without adding a ridge.
    guard = 16 * p * np.finfo(float).eps / fit.reciprocal_condition
    if np.any(denom <= guard):
        raise ValueError("at least one leave-one-out scatter is singular or numerically unresolved")
    scores = ratio**2 * (n-2) * leverages / denom
    return scores[inverse]


def fixed_training_scores(training, evaluation):
    """Squared distances using one disjoint training mean and sample covariance.

    The caller owns disjointness and any split rule. The returned distances have
    no calibrated tail probability until a declared evaluation procedure is used.
    """
    train, test = _rows(training, "training"), _rows(evaluation, "evaluation")
    n, p = train.shape
    if n <= p or test.shape[1] != p:
        raise ValueError("fixed training requires N>p and matching feature dimensions")
    fit, _, _ = _fit_scatter(train)
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        centered = (test-fit.offset)/fit.scale - fit.center
    return (n-1) * _quadratic(centered, fit.lower)


def upper_tail_counts(scores):
    """Number of pooled rows >= each score, separately by column, including exact computed ties."""
    scores = _real(scores, "scores")
    if scores.ndim not in (1, 2) or min(scores.shape) == 0:
        raise ValueError("scores must have nonempty shape (N,) or (N,k)")
    return rankdata(-scores, method="max", axis=0).astype(np.int64)


@dataclass(frozen=True)
class ViewScan:
    view_names: tuple
    scores: np.ndarray
    local_counts: np.ndarray
    global_scores: np.ndarray
    global_counts: np.ndarray


def pooled_view_scan(rows, views=COMMANDER_VIEWS):
    """Marginal and all-view inclusive ranks for every row; divide counts by N.

    A view is an ordered list of distinct column indices, or a fixed real
    (input features, output features) matrix. All views must be chosen before
    inspecting scores for any interpretation conditional on that fixed scan.
    """
    x = _rows(rows, "pooled features")
    if views is COMMANDER_VIEWS and x.shape[1] != 15:
        raise ValueError("Commander views require 15 field-major T/E/B features")
    if not views:
        raise ValueError("at least one fixed view is required")
    cols = []
    names = []
    for name, definition in views.items():
        v = np.asarray(definition)
        if v.ndim == 2:
            v = _rows(v, "view projection")
            if v.shape[0] != x.shape[1]:
                raise ValueError("view projection has incompatible input dimension")
            features = x @ v
        elif v.ndim == 1 and v.size and v.dtype.kind in "iu":
            if v.min() < 0 or v.max() >= x.shape[1] or len(np.unique(v)) != v.size:
                raise ValueError("view indices must be distinct and in range")
            features = x[:,v]
        else:
            raise ValueError("view must specify column indices or a real projection matrix")
        names.append(name)
        cols.append(loo_mahalanobis(features))
    scores = np.column_stack(cols)
    counts = upper_tail_counts(scores)
    best_counts = counts.min(axis=1)
    global_scores = -np.log(best_counts / x.shape[0])
    # The integer minimum rank and max(-log p) encode exactly the same ordering.
    return ViewScan(tuple(names), scores, counts, global_scores,
                    upper_tail_counts(-best_counts))
