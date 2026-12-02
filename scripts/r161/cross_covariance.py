"""Least Mahalanobis discrepancy for X-Y with two SPD marginals and unknown coupling."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cholesky, eigh
from scipy.optimize import brentq


@dataclass(frozen=True)
class CrossCovarianceBound:
    """The cross block is Cov(X,Y) in the original coordinates."""

    minimum: float
    dual_direction: np.ndarray
    cross_block: np.ndarray
    witness_relative_residual: float


def _covariance(value, size, name):
    matrix = np.asarray(value, dtype=float)
    if matrix.shape != (size, size) or not np.isfinite(matrix).all():
        raise ValueError(f"{name} must be a finite square matrix matching the residual")
    scale = np.max(np.abs(matrix))
    if np.max(np.abs(matrix - matrix.T)) > 1e-12 * scale:
        raise ValueError(f"{name} must be symmetric")
    matrix = (matrix + matrix.T) * 0.5
    try:
        cholesky(matrix, lower=True)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"{name} must be positive definite on the supplied support") from exc
    return matrix


def minimum_discrepancy(residual, first, second, rho=1.0):
    """Minimize the quadratic discrepancy for d=X-Y over a whitened cross norm <= rho.

    The two symmetric marginal covariances must be positive definite. The result
    includes an attainable, data-dependent cross block; it does not estimate the
    cross covariance of the physical experiment. No covariance ridge is added.
    """
    d = np.asarray(residual, dtype=float)
    if d.ndim != 1 or not d.size or not np.isfinite(d).all():
        raise ValueError("residual must be a nonempty finite vector")
    if not np.isscalar(rho) or not np.isfinite(rho) or not 0 <= rho <= 1:
        raise ValueError("rho must lie in [0, 1]")
    c1 = _covariance(first, d.size, "first covariance")
    c2 = _covariance(second, d.size, "second covariance")
    if not d.any():
        return CrossCovarianceBound(0.0, np.zeros_like(d), np.zeros_like(c1), 0.0)

    # v.T @ c1 @ v = I and v.T @ c2 @ v = diag(lam). One O(p^3)
    # factorization reduces each scalar root evaluation to two dot products.
    lam, v = eigh(c2, c1)
    if lam[0] <= 0:
        raise ValueError("numerically unresolved generalized covariance spectrum")
    # Scale the residual before norms to keep the direction equation homogeneous.
    scale = np.max(np.abs(d))
    d_unit = d / scale
    z = v.T @ d_unit
    if rho == 0:
        coeff = z / (1 + lam)
        cross = np.zeros_like(c1)
    else:
        def coefficients(theta):
            return z / ((1 + rho * np.exp(-theta)) + (1 + rho * np.exp(theta)) * lam)

        def direction_ratio(theta):
            coeff = coefficients(theta)
            weighted = coeff / np.max(np.abs(coeff))
            return theta + 0.5 * np.log(np.dot(lam, weighted**2) / np.dot(weighted, weighted))

        # log(a/b) lies between these generalized Rayleigh extrema.
        left = -0.5 * np.log(lam[-1])
        right = -0.5 * np.log(lam[0])
        if direction_ratio(left) >= 0:
            theta = left
        elif direction_ratio(right) <= 0:
            theta = right
        else:
            theta = brentq(direction_ratio, left, right, xtol=1e-14)
        coeff = coefficients(theta)
        direction = v @ coeff
        sigma1 = np.linalg.norm(coeff)
        sigma2 = np.linalg.norm(np.sqrt(lam) * coeff)
        cross = -rho * np.outer((c1 @ direction) / sigma1, (c2 @ direction) / sigma2)

    w = v @ coeff
    residual_covariance = c1 + c2 - cross - cross.T
    witness_error = np.linalg.norm(residual_covariance @ w - d_unit) / np.linalg.norm(d_unit)
    return CrossCovarianceBound(float(np.dot(d_unit, w) * scale**2), w * scale, cross, float(witness_error))


def variance_cancellation_witness(residual, first, second):
    """Certify an unbounded upper quadratic from a strict generalized spectrum crossing.

    Returns None when this sufficient certificate is unavailable. The unit of
    the direction is set by w.T @ first @ w = 1.
    """
    d = np.asarray(residual, dtype=float)
    if d.ndim != 1 or not d.size or not np.isfinite(d).all():
        raise ValueError("residual must be a nonempty finite vector")
    c1 = _covariance(first, d.size, "first covariance")
    c2 = _covariance(second, d.size, "second covariance")
    lam, v = eigh(c2, c1)
    if lam[0] >= 1 or lam[-1] <= 1:
        return None
    # Bracket unity with one pair of modes. For every mode whose coefficient
    # is observed, try an extreme mode on the other side of unity.
    z = v.T @ d
    for idx in np.argsort(-np.abs(z)):
        if z[idx] == 0:
            return None
        if lam[idx] == 1:
            direction = v[:, idx]
        else:
            opposite = 0 if lam[idx] > 1 else len(lam) - 1
            first_weight = np.sqrt(abs(lam[opposite] - 1))
            second_weight = np.sqrt(abs(lam[idx] - 1))
            sign = 1 if np.sign(z[idx]) == np.sign(z[opposite]) else -1
            direction = (first_weight * v[:, idx] + sign * second_weight * v[:, opposite])
            direction /= np.hypot(first_weight, second_weight)
        projected = float(direction @ d)
        if projected:
            return {
                "normalized_direction": direction.tolist(),
                "projected_residual": projected,
                "first_directional_variance": float(direction @ c1 @ direction),
                "second_directional_variance": float(direction @ c2 @ direction),
                "generalized_eigenvalue_range": [float(lam[0]), float(lam[-1])],
                "divergence_coefficient": 0.5 * projected**2,
            }
    return None
