"""Source-bound finite observation-error calculations for the R152 FRG bridge.

The formulas are conditional mathematical results. A numerical evaluation does
not establish its input error budget, Gaussian model, or physical calibration.
Floating results are not outward-rounded interval certificates.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import product
import math

import numpy as np
from scipy.linalg import solve_triangular


@dataclass(frozen=True)
class ObservationContext:
    source_id: str
    law_id: str
    covariance_id: str
    response_id: str
    data_unit: str
    law_kind: str = "working_gaussian"

    def __post_init__(self):
        for field in ("source_id", "law_id", "covariance_id", "response_id", "data_unit"):
            _identity(getattr(self, field), field)
        if self.law_kind not in ("working_gaussian", "qualified_gaussian", "working_metric", "qualified_covariance"):
            raise ValueError("an explicitly declared observation law/metric kind is required")


def _identity(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty source/definition identifier")
    return value


def _number(value, name, *, minimum=None):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be numeric, not boolean")
    x = float(value)
    if not math.isfinite(x) or (minimum is not None and x < minimum):
        raise ValueError(f"{name} is outside its finite domain")
    return x


def _array(value, name, ndim=None):
    raw = np.asarray(value)
    if raw.dtype.kind not in "iuf" or raw.dtype.kind == "f" and raw.dtype.itemsize > 8:
        raise ValueError(f"{name} requires real finite values representable in float64")
    a = np.array(raw, dtype=float, copy=True)
    if ndim is not None and a.ndim != ndim or not np.all(np.isfinite(a)):
        raise ValueError(f"{name} has invalid shape or nonfinite values")
    return a


def _chol(covariance, dimension, name):
    c = _array(covariance, name, 2)
    if c.shape != (dimension, dimension) or not np.array_equal(c, c.T):
        raise ValueError(f"{name} must be an explicitly symmetric {dimension} by {dimension} covariance")
    try:
        return c, np.linalg.cholesky(c)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"{name} must be positive definite; singular noise uses the quotient API") from exc


def _finite_result(value, name):
    x = float(value)
    if not math.isfinite(x):
        raise ArithmeticError(f"{name} exceeded float64 range; no finite certificate returned")
    return x


def _covariance_term(delta):
    """f(delta)=(1+delta)^-1-1+log(1+delta), stable near zero."""
    d = _number(delta, "relative covariance eigenvalue displacement")
    if d <= -1:
        raise ArithmeticError("relative covariance lost positive definiteness numerically")
    if abs(d) < 1e-3:
        # The first omitted term is O(d^13); avoids subtracting O(d) terms.
        return math.fsum(((-1.0) ** k) * ((k - 1) / k) * d**k for k in range(2, 13))
    return -d / (1 + d) + math.log1p(d)


def gaussian_norm_envelope(dimension, rho, epsilon):
    """Sharp KL envelope from operator-norm covariance and mean-error bounds.

This is a conditional norm bound, not evidence that supplied norms are uniform
over a parameter domain. See the separate uniform likelihood API below.
"""
    if isinstance(dimension, bool) or not isinstance(dimension, (int, np.integer)) or dimension <= 0:
        raise ValueError("positive observation dimension required")
    rho = _number(rho, "rho", minimum=0)
    epsilon = _number(epsilon, "epsilon", minimum=0)
    if rho >= 1:
        return {"status": "outside_norm_envelope_domain", "KL_upper": None,
                "rho": rho, "epsilon": epsilon, "required": "rho < 1"}
    sharp = dimension * _covariance_term(-rho) / 2 + epsilon**2 / (2 * (1 - rho))
    coarse = dimension * rho**2 / (4 * (1 - rho)**2) + epsilon**2 / (2 * (1 - rho))
    sharp = _finite_result(sharp, "KL envelope")
    return {"status": "analytic_bound_evaluated_float", "KL_upper": sharp,
            "conservative_KL_upper": _finite_result(coarse, "coarse KL envelope"),
            "TV_upper": min(1.0, math.sqrt(sharp / 2)), "rho": rho, "epsilon": epsilon,
            "dimension": int(dimension), "scope": "conditional_supplied_norms"}


def gaussian_discrepancy(mean, covariance, alternate_mean, alternate_covariance, *, context, data=None):
    """Forward D(N(mean,C)||N(alternate_mean,Ctilde)) and optional log Ltilde/L.

Cholesky factors are used throughout. No covariance inverse, clipping,
symmetrization, or unprovided covariance entries are introduced.
"""
    if not isinstance(context, ObservationContext):
        raise TypeError("ObservationContext is required")
    if context.law_kind not in ("working_gaussian", "qualified_gaussian"):
        raise ValueError("Gaussian comparison requires an explicitly declared Gaussian model")
    mu, alt = _array(mean, "mean", 1), _array(alternate_mean, "alternate_mean", 1)
    if len(mu) == 0 or alt.shape != mu.shape:
        raise ValueError("nonempty equal-dimensional means required")
    m = len(mu)
    c, lower = _chol(covariance, m, "covariance")
    ct, alt_lower = _chol(alternate_covariance, m, "alternate_covariance")
    same = np.array_equal(c, ct)
    relative_factor = np.eye(m) if same else solve_triangular(lower, alt_lower, lower=True)
    v = solve_triangular(lower, alt - mu, lower=True)
    eigenvalues = np.ones(m) if same else np.linalg.svd(relative_factor, compute_uv=False)**2
    if not np.all(np.isfinite(eigenvalues)) or np.any(eigenvalues <= 0):
        raise ArithmeticError("relative covariance spectrum unresolved in float64")
    whitened_shift = solve_triangular(relative_factor, v, lower=True)
    covariance_kl = math.fsum(_covariance_term(x - 1) for x in eigenvalues) / 2
    mean_kl = float(np.dot(whitened_shift, whitened_shift)) / 2
    kl = _finite_result(covariance_kl + mean_kl, "Gaussian KL")
    if kl < 0:
        raise ArithmeticError("negative computed KL; no clipping performed")
    epsilon = _finite_result(np.linalg.norm(v), "whitened mean norm")
    rho = _finite_result(np.max(np.abs(eigenvalues - 1)), "relative covariance norm")
    result = {"status": "numerically_checked", "context": asdict(context),
              "KL_direction": "reference_to_alternate", "KL_nats": kl,
              "covariance_KL_nats": covariance_kl, "mean_KL_nats": mean_kl,
              "relative_covariance_eigenvalues": eigenvalues.tolist(),
              "epsilon": epsilon, "rho": rho, "same_covariance": same,
              "Pinsker_TV_upper": min(1.0, math.sqrt(kl / 2)),
              "norm_envelope": gaussian_norm_envelope(m, rho, epsilon),
              "physical_qualification": "inherited from supplied context, not established by this calculation"}
    if same:
        result["same_covariance_Gaussian_TV"] = math.erf(epsilon / (2 * math.sqrt(2)))
    if data is not None:
        d = _array(data, "data", 1)
        if d.shape != mu.shape:
            raise ValueError("data shape differs from means")
        r = solve_triangular(lower, d - mu, lower=True)
        shifted = solve_triangular(relative_factor, r - v, lower=True)
        logdet_half = math.fsum(math.log(x) for x in np.diag(relative_factor))
        # Difference-of-squares form avoids cancellation of two large norms.
        logratio = float(np.dot(r - shifted, r + shifted)) / 2 - logdet_half
        if same:
            logratio = float(np.dot(r, v)) - float(np.dot(v, v)) / 2
        result["log_likelihood_ratio_alternate_over_reference"] = _finite_result(logratio, "log likelihood ratio")
        result["reference_whitened_residual_norm"] = _finite_result(np.linalg.norm(r), "residual norm")
        result["likelihood_scope"] = "pointwise_at_supplied_data_and_models"
    return result


def uniform_likelihood_envelope(dimension, rho, epsilon, residual_radius, *, domain_id, bound_authority):
    """Conditional uniform bound when the named authority supplies all budgets."""
    _identity(domain_id, "domain_id"); _identity(bound_authority, "bound_authority")
    base = gaussian_norm_envelope(dimension, rho, epsilon)
    radius = _number(residual_radius, "residual_radius", minimum=0)
    if base["KL_upper"] is None:
        return {**base, "absolute_log_likelihood_ratio_upper": None,
                "domain_id": domain_id, "bound_authority": bound_authority}
    rho, epsilon = base["rho"], base["epsilon"]
    bound = -dimension * math.log1p(-rho) / 2 + (rho * radius**2 + 2 * radius * epsilon + epsilon**2) / (2 * (1 - rho))
    return {**base, "absolute_log_likelihood_ratio_upper": _finite_result(bound, "likelihood envelope"),
            "domain_id": domain_id, "bound_authority": bound_authority,
            "scope": "conditional_on_supplied_uniform_domain_bounds"}


def posterior_tv_envelope(lower, upper, *, prior_id, support_id, domain_id, bound_authority,
                          proper_prior=False, finite_positive_evidence=False):
    """TV <= tanh((upper-lower)/4) for a uniform log likelihood ratio range."""
    for name, value in (("prior_id", prior_id), ("support_id", support_id),
                        ("domain_id", domain_id), ("bound_authority", bound_authority)):
        _identity(value, name)
    if proper_prior is not True or finite_positive_evidence is not True:
        raise ValueError("same proper prior/support and finite positive evidences must be declared")
    lo, hi = _number(lower, "lower"), _number(upper, "upper")
    if hi < lo:
        raise ValueError("ordered uniform log-ratio bounds required")
    return {"status": "analytic_bound_evaluated_float", "posterior_TV_upper": math.tanh(hi / 4 - lo / 4),
            "log_evidence_ratio_interval": [lo, hi], "prior_id": prior_id, "support_id": support_id,
            "domain_id": domain_id, "bound_authority": bound_authority,
            "scope": "conditional_on_uniform_log_ratio_not_a_pointwise_grid_maximum"}


def strict_event_band_bound(values, weights, threshold, tau, law_tv, *, readout_id, law_id, error_authority):
    """Strict-event perturbation bound with the exact half-open band convention.

At ambiguous binary64 endpoint comparisons, Fraction arithmetic compares the
supplied binary values exactly. Tau=0 always has empty boundary mass.
"""
    for name, value in (("readout_id", readout_id), ("law_id", law_id), ("error_authority", error_authority)):
        _identity(value, name)
    v, w = _array(values, "values", 1), _array(weights, "weights", 1)
    if v.shape != w.shape or not len(w) or np.any(w < 0):
        raise ValueError("one nonnegative original mass per finite value is required")
    total = math.fsum(w.tolist())
    if not math.isclose(total, 1.0, rel_tol=0, abs_tol=1e-12):
        raise ValueError("normalized law required; unknown mass cannot be silently discarded")
    t = _number(threshold, "threshold"); tau = _number(tau, "tau", minimum=0)
    eta = _number(law_tv, "law_tv", minimum=0)
    if eta > 1:
        raise ValueError("law_tv must be in [0,1]")
    if tau == 0:
        band = np.zeros(v.shape, dtype=bool)
    else:
        lo, hi = t - tau, t + tau
        band = (v > lo) & (v <= hi)
        ambiguous = (v == lo) | (v == hi)
        exact_lo, exact_hi = Fraction(t) - Fraction(tau), Fraction(t) + Fraction(tau)
        for i in np.flatnonzero(ambiguous):
            value = Fraction(float(v[i]))
            band[i] = exact_lo < value <= exact_hi
    mass = math.fsum(w[band].tolist())
    return {"status": "numerically_checked_finite_law", "boundary_mass": mass,
            "probability_error_upper": min(1.0, eta + mass), "law_TV_upper": eta,
            "threshold": t, "view_uniform_error": tau, "band": "threshold-tau < value <= threshold+tau",
            "ties_at_threshold_mass": math.fsum(w[v == t].tolist()), "input_mass": total,
            "readout_id": readout_id, "law_id": law_id, "error_authority": error_authority,
            "numerical_scope": "exact binary endpoint membership; floating mass summation, not interval arithmetic"}


def whitened_box_error(response, covariance, radii, *, context, error_set_id,
                       error_authority, enumerate_vertices=False, max_vertices=4096):
    """Whiten a supplied componentwise spectral-error box without independence.

An outer box remains an outer set. An exact vertex maximum is computed only
when explicitly requested and within max_vertices; otherwise two analytic norm
bounds are returned. Neither route asserts a physically established error set.
"""
    if not isinstance(context, ObservationContext):
        raise TypeError("ObservationContext is required")
    _identity(error_set_id, "error_set_id"); _identity(error_authority, "error_authority")
    k, radius = _array(response, "response", 2), _array(radii, "radii", 1)
    if k.shape[1] != len(radius) or k.shape[0] == 0 or np.any(radius < 0):
        raise ValueError("response columns and nonnegative radii must agree")
    _, lower = _chol(covariance, k.shape[0], "covariance")
    b = solve_triangular(lower, k, lower=True) * radius
    if not np.all(np.isfinite(b)):
        raise ArithmeticError("whitened error box exceeded float64 range")
    active = np.flatnonzero(radius > 0)
    ba = b[:, active]
    triangle = _finite_result(math.fsum(np.linalg.norm(ba, axis=0).tolist()), "triangle bound")
    spectral = _finite_result(float(np.linalg.norm(ba, 2)) * math.sqrt(len(active)), "spectral bound") if len(active) else 0.0
    result = {"status": "analytic_bound_evaluated_float", "epsilon_upper": min(triangle, spectral),
              "triangle_upper": triangle, "spectral_upper": spectral, "active_coordinates": len(active),
              "context": asdict(context), "error_set_id": error_set_id, "error_authority": error_authority,
              "physical_scope": "conditional_on_supplied_joint_box_or_outer_box"}
    if not enumerate_vertices:
        return result
    if isinstance(max_vertices, bool) or not isinstance(max_vertices, (int, np.integer)) or max_vertices < 1:
        raise ValueError("positive integer max_vertices required")
    if len(active) > int(max_vertices).bit_length() - 1:
        return {**result, "vertex_status": "unresolved_resource_limit", "vertex_maximum": None}
    signs = np.array(list(product((-1.0, 1.0), repeat=len(active)))).reshape(2**len(active), len(active))
    norms = np.linalg.norm(ba @ signs.T, axis=0)
    i = int(np.argmax(norms)); witness = np.zeros_like(radius)
    witness[active] = signs[i] * radius[active]
    value = _finite_result(norms[i], "vertex norm")
    return {**result, "vertex_status": "all_vertices_numerically_evaluated", "vertex_maximum": value,
            "attaining_error": witness.tolist(), "vertices_evaluated": len(norms)}
