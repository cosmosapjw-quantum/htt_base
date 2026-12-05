"""Finite-simulation confidence regions; no Gaussian likelihood is assumed.

All coverage is conditional on training and residual exchangeability, and marginal
over the calibration bank and a new target. A small score is not a truth probability.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
from scipy.linalg import solve_triangular
from scipy.optimize import brentq


@dataclass
class Metric:
    mean: np.ndarray
    covariance: np.ndarray
    cholesky: np.ndarray

    @classmethod
    def fit(cls, rows):
        rows = np.asarray(rows, dtype=float)
        if rows.ndim != 2 or len(rows) <= rows.shape[1] or not np.isfinite(rows).all():
            raise ValueError("finite training rows > dimension required")
        mean = rows.mean(axis=0)
        covariance = np.atleast_2d(np.cov(rows, rowvar=False, ddof=1))
        return cls(mean, covariance, np.linalg.cholesky(covariance))

    def white(self, values):
        values = np.asarray(values, dtype=float)
        if values.shape[-1] != len(self.mean) or not np.isfinite(values).all():
            raise ValueError("invalid measured vector")
        return solve_triangular(self.cholesky, (values - self.mean).T, lower=True).T

    def score(self, values):
        z = self.white(values)
        return np.sum(z*z, axis=-1)


def threshold(scores, alpha=.05):
    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not len(scores) or not np.isfinite(scores).all() or not 0 < alpha < 1:
        raise ValueError("invalid calibration scores or alpha")
    k = math.ceil((len(scores)+1)*(1-alpha))
    if k > len(scores):
        return math.inf, k
    return float(np.sort(scores)[k-1]), k


def rank_p(observed, calibration):
    calibration = np.asarray(calibration, dtype=float)
    if not np.isfinite(observed) or not np.isfinite(calibration).all():
        raise ValueError("invalid rank score")
    return (1+int(np.sum(calibration >= observed)))/(len(calibration)+1)


def region(metric, observed, response, cutoff):
    """Preimage of a calibrated ellipsoid; SVD retains response-null directions."""
    response = np.asarray(response, dtype=float)
    if response.ndim != 2 or response.shape[0] != len(metric.mean) or not np.isfinite(response).all():
        raise ValueError("invalid response")
    whitened = solve_triangular(metric.cholesky, response, lower=True)
    b = metric.white(observed)
    u, s, vh = np.linalg.svd(whitened, full_matrices=True)
    tol = max(whitened.shape)*np.finfo(float).eps*(s[0] if len(s) else 0.)
    keep = s > tol
    rank = int(np.sum(keep))
    center = vh[:rank].T @ ((u[:, :rank].T @ b)/s[:rank])
    residual = b-whitened@center
    minimum = float(residual@residual)
    budget = float(cutoff-minimum)
    result = {"minimum_score": minimum, "cutoff": float(cutoff), "budget": budget,
              "empty": bool(budget < 0), "rank": rank,
              "parameter_dimension": response.shape[1], "singular_values": s,
              "center": center, "null_basis": vh[rank:].T,
              "numerical_rank_tolerance": tol}
    if rank == response.shape[1]:
        result["covariance_shape"] = (vh.T / (s*s)) @ vh
    else:
        result["covariance_shape"] = None
    return result


def maximum_norm(center, shape, budget):
    """Exact trust-region radius with primal/dual certificate, including hard case."""
    center, shape = np.asarray(center, float), np.asarray(shape, float)
    if budget < 0:
        raise ValueError("empty region has no upper radius")
    if not np.isfinite(budget):
        raise ValueError("finite cutoff required for finite radius")
    vals, vecs = np.linalg.eigh(shape)
    if np.min(vals) <= 0:
        raise ValueError("positive definite identifiable shape required")
    if budget == 0:
        return {"radius": float(np.linalg.norm(center)), "point": center,
                "dual_squared": float(center@center), "duality_gap": 0.,
                "boundary_norm_squared": 0., "hard_case": False}
    p = budget*vals
    a = np.sqrt(p)
    g = a*(vecs.T@center)
    pmax = float(p[-1])
    # Solve dimensionless KKT equations. Absolute tolerances in microkelvin^2
    # would give a different result after changing temperature units to kelvin.
    pn,gn=p/pmax,g/pmax
    top = abs(pn-1.) <= 64*np.finfo(float).eps
    low = ~top
    w0 = np.zeros(len(p))
    w0[low] = gn[low]/(1-pn[low])
    hard = bool(np.linalg.norm(gn[top]) <= 64*np.finfo(float).eps*np.linalg.norm(gn) and w0@w0 <= 1)
    if hard:
        lam = pmax
        w = w0.copy()
        w[np.flatnonzero(top)[0]] = np.sqrt(max(0., 1-float(w@w)))
        correction = float(np.sum(g[low]**2/(pmax-p[low])))
    else:
        def secular(nu):
            return float(np.sum((gn/(nu-pn))**2)-1)
        lower = np.nextafter(1.,np.inf)
        upper = max(2.,float(np.linalg.norm(gn))+2.)
        while secular(upper) > 0:
            upper *= 2
        nu = brentq(secular, lower, upper, xtol=1e-14, rtol=2e-14) if secular(lower)>0 else lower
        lam = pmax*nu
        w = gn/(nu-pn)
        w /= np.linalg.norm(w)  # feasible primal, independently checked by dual gap
        correction = float(np.sum(g*g/(lam-p)))
    point = center+vecs@(a*w)
    primal = float(point@point)
    dual = float(center@center+lam+correction)
    if abs(dual-primal)>1e-9*max(primal,dual,np.finfo(float).tiny):
        raise ArithmeticError("trust-region primal/dual certification failed")
    return {"radius": float(np.sqrt(primal)), "point": point,
            "dual_squared": dual, "duality_gap": dual-primal,
            "boundary_norm_squared": float(w@w), "hard_case": hard,
            "dual_lambda": lam}


def schur_minimum(metric, observed, width):
    """Independent block identity for data ordered (arithmetic common, contrast)."""
    b = np.asarray(observed)-metric.mean
    j, d = b[:width], b[width:]
    J = metric.covariance[:width, :width]
    K = metric.covariance[:width, width:]
    E = metric.covariance[width:, width:]
    ed = np.linalg.solve(E, d)
    return {"minimum": float(d@ed), "center": j-K@ed,
            "shape": J-K@np.linalg.solve(E, K.T)}


def coefficient_to_stf(coefficients, temperature_microK=2725500.):
    """STF B with delta T(n)=-T n^T B n; standard real Condon--Shortley basis."""
    q = np.asarray(coefficients, dtype=float)
    if q.shape != (5,) or not np.isfinite(q).all() or temperature_microK <= 0:
        raise ValueError("five coefficients and positive T required")
    c, d = np.sqrt(5/(16*np.pi)), np.sqrt(15/(16*np.pi))
    basis = np.array([np.diag([-c,-c,2*c]),
                      [[0,0,-d],[0,0,0],[-d,0,0]],
                      [[0,0,0],[0,0,-d],[0,-d,0]],
                      np.diag([d,-d,0]),
                      [[0,d,0],[d,0,0],[0,0,0]]])
    return -np.einsum("i,ijk->jk",q,basis)/temperature_microK


def distance_to_ellipsoid(vector, shape, cutoff):
    """Smallest Euclidean correction to enter a centered metric ellipsoid.

    This is a deterministic sensitivity certificate, not fitted foreground noise.
    """
    vector = np.asarray(vector, float)
    vals, vecs = np.linalg.eigh(shape)
    if np.min(vals) <= 0 or cutoff <= 0:
        raise ValueError("positive shape and cutoff required")
    z = vecs.T@vector
    if np.sum(z*z/vals) <= cutoff:
        return {"distance": 0., "compatible_vector": vector, "correction": np.zeros_like(vector)}
    scale=float(vals[-1])
    p=vals/scale
    normalized_z=z/np.sqrt(scale)
    def equation(nu):
        return float(np.sum(normalized_z**2*p/(p+nu)**2)-cutoff)
    upper = max(float(np.linalg.norm(normalized_z)),1.)
    while equation(upper) > 0:
        upper *= 2
    lam = scale*brentq(equation,0.,upper,xtol=1e-14,rtol=2e-14)
    compatible = vecs@(z*vals/(vals+lam))
    correction = vector-compatible
    return {"distance": float(np.linalg.norm(correction)), "compatible_vector": compatible,
            "correction": correction, "boundary_score": float(np.sum((vecs.T@compatible)**2/vals)),
            "lagrange_multiplier": lam}
