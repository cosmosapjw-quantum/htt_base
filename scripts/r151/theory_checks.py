"""Finite algebra and numerical witnesses for the R151 moment derivation.

This standalone program does not consume a native run or establish native
realizability. All positive measures used here are explicitly constructed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from math import comb, factorial
from pathlib import Path
import hashlib
import json
import platform
import time

import mpmath as mp
import numpy as np
import sympy as sp


@lru_cache(None)
def stirling(n, k):
    if n == k == 0:
        return 1
    if n < 0 or k < 1 or k > n:
        return 0
    return k * stirling(n - 1, k) + stirling(n - 1, k - 1)


@lru_cache(None)
def eulerian(n):
    if n == 1:
        return (1,)
    prev = eulerian(n - 1)
    return tuple((k + 1) * (prev[k] if k < len(prev) else 0)
                 + (n - k) * (prev[k - 1] if k > 0 else 0)
                 for k in range(n))


BERNOULLI = tuple(float(sp.bernoulli(2 * r) / sp.factorial(2 * r))
                  for r in range(1, 13))


def planck_derivatives(x, max_order=7):
    """Return D^k n, D=-x*d/dx; no frequency zero is accepted here."""
    x = np.asarray(x, dtype=float)
    if not np.isfinite(x).all() or np.any(x <= 0) or not 0 <= max_order <= 7:
        raise ValueError("finite positive x and derivative order0..7 required")
    result = np.empty((max_order + 1,) + x.shape)
    small = x < 0.35
    xs = x[small]
    xl = x[~small]
    # Bernoulli series converges for |x|<2pi; retain 12 terms at x<0.35.
    for k in range(max_order + 1):
        value = 1 / xs - (0.5 if k == 0 else 0)
        for r, coefficient in enumerate(BERNOULLI, start=1):
            exponent = 2 * r - 1
            value = value + coefficient * (-exponent) ** k * xs ** exponent
        result[k][small] = value
    q = np.exp(-xl)
    denominator = -np.expm1(-xl)
    result[0][~small] = q / denominator
    polylogs = {}
    for j in range(1, max_order + 1):
        polylogs[j] = q * np.polynomial.polynomial.polyval(q, eulerian(j)) / denominator ** (j + 1)
    for k in range(1, max_order + 1):
        value = np.zeros_like(xl)
        for j in range(1, k + 1):
            value += (-1) ** (k + j) * stirling(k, j) * xl ** j * polylogs[j]
        result[k][~small] = value
    return result


def translate(moments, delta):
    """Exact polynomial translation in meaning, floating arithmetic in execution."""
    m = np.asarray(moments, dtype=float)
    return np.array([sum(comb(k, j) * delta ** (k - j) * m[j]
                         for j in range(k + 1)) for k in range(len(m))])


def mixture_moments(nodes, screens, max_order=6):
    return np.array([np.einsum("n,nij->ij", nodes ** k, screens)
                     for k in range(max_order + 1)])


def reconstruct(moments, x, center=0.0, order=None):
    order = len(moments) - 1 if order is None else order
    cm = translate(moments[:order + 1], -center)
    derivatives = planck_derivatives(np.asarray(x) * np.exp(-center), order)
    return np.einsum("kf,kij,k->fij", derivatives, cm,
                     np.array([1 / factorial(k) for k in range(order + 1)]))


def planck_shift_difference(x, center):
    """Stable n(x exp(-a))-n(x), including either sign of a."""
    x, center = np.broadcast_arrays(np.asarray(x, dtype=float),
                                    np.asarray(center, dtype=float))
    if np.any(x <= 0) or not np.isfinite(x).all() or not np.isfinite(center).all():
        raise ValueError("finite positive frequency and finite center required")
    z = x * np.exp(-center)
    delta = -x * np.expm1(-center)
    numerator = np.empty_like(x)
    positive = center >= 0
    numerator[positive] = np.exp(-z[positive]) * -np.expm1(-delta[positive])
    numerator[~positive] = np.exp(-x[~positive]) * np.expm1(delta[~positive])
    return numerator / ((-np.expm1(-x)) * (-np.expm1(-z)))


def derivative_envelope(x, radius, order):
    """Analytic positive envelope on [x exp(-r),x exp(r)], rounded float64."""
    x = np.asarray(x, dtype=float)
    a, b = x * np.exp(-radius), x * np.exp(radius)
    q = np.exp(-a)
    denominator = -np.expm1(-a)
    result = np.zeros_like(x)
    for j in range(1, order + 1):
        polylog = q * np.polynomial.polynomial.polyval(q, eulerian(j)) / denominator ** (j + 1)
        result += stirling(order, j) * b ** j * polylog
    return result


def global_euler_constant(order):
    """Proved envelope |z D^k n(z)| <= C_k on z>0; conservative."""
    result = 0.0
    for j in range(1, order + 1):
        bound = 0.0
        for m, coefficient in enumerate(eulerian(j)):
            r = m + 1
            bound += coefficient * ((j + 1) / r) ** (j + 1) * np.exp(r - j - 1)
        result += stirling(order, j) * bound
    return result


def stokes(a):
    return np.stack((a[..., 0, 0] + a[..., 1, 1],
                     a[..., 0, 0] - a[..., 1, 1],
                     2 * a[..., 0, 1]), axis=-1)


def run():
    started = time.perf_counter()
    mp.mp.dps = 65
    # Algebraic checks: operator identity and translation group law through6.
    x, u, a, b = sp.symbols("x u a b", positive=True)
    n = 1 / (sp.exp(x) - 1)
    symbolic = []
    derivative = n
    for k in range(7):
        taylor = sp.diff(1 / (sp.exp(x * sp.exp(-u)) - 1), u, k).subs(u, 0)
        residual = sp.simplify(taylor - derivative)
        symbolic.append(bool(residual == 0))
        derivative = -x * sp.diff(derivative, x)
    group = []
    symbols = sp.symbols("m0:7")
    for k in range(7):
        lhs = sum(sp.binomial(k, j) * a ** (k - j) *
                  sum(sp.binomial(j, i) * b ** (j - i) * symbols[i]
                      for i in range(j + 1)) for j in range(k + 1))
        rhs = sum(sp.binomial(k, i) * (a + b) ** (k - i) * symbols[i]
                  for i in range(k + 1))
        group.append(bool(sp.expand(lhs - rhs) == 0))
    assert all(symbolic) and all(group)

    # Independent high precision differentiation of f(log-temperature).
    frequencies = np.unique(np.r_[np.geomspace(1e-8, 60, 27), [0.349999, 0.35, 0.350001, 0.5, 1, 3, 6]])
    actual = planck_derivatives(frequencies, 7)
    reference = np.array([[float(mp.diff(lambda v: 1 / mp.expm1(mp.mpf(str(z)) * mp.exp(-v)), 0, k))
                           for z in frequencies] for k in range(8)])
    normalized_error = np.abs(actual - reference) / np.maximum(1, np.abs(reference))
    maximum_derivative_error = float(normalized_error.max())
    assert maximum_derivative_error < 3e-10

    shift_x, shift_a = np.meshgrid(np.geomspace(1e-6, 80, 12),
                                  [-0.1, -1e-6, -1e-12, 0, 1e-12, 1e-6, 0.1])
    shifted_actual = planck_shift_difference(shift_x, shift_a)
    shifted_reference = np.array([float(1 / mp.expm1(mp.mpf(str(z)) * mp.exp(-mp.mpf(str(a))))
                                        - 1 / mp.expm1(mp.mpf(str(z))))
                                  for z, a in zip(shift_x.flat, shift_a.flat)]).reshape(shift_x.shape)
    shift_relative = np.abs(shifted_actual - shifted_reference) / np.maximum(np.abs(shifted_reference), 1e-300)
    shift_max_error = float(shift_relative.max())
    assert shift_max_error < 3e-14

    rng = np.random.default_rng(151)
    nodes = np.array([-0.018, -0.004, 0.006, 0.021, 0.055])
    weights = np.array([0.05, 0.4, 0.4, 0.13, 0.02])
    factors = rng.normal(size=(len(nodes), 2, 2))
    screens = factors @ factors.transpose(0, 2, 1)
    screens *= (weights / np.trace(screens, axis1=1, axis2=2))[:, None, None]
    moments = mixture_moments(nodes, screens)
    center = float(np.trace(moments[1]) / np.trace(moments[0]))
    direct_centered = mixture_moments(nodes - center, screens)
    shifted = translate(moments, -center)
    translation_error = float(np.max(np.abs(direct_centered - shifted)))
    assert translation_error < 1e-16
    beta_shift = 0.17
    j = np.array([[1.1, -0.15], [0.08, 0.95]])
    boosted_moments = np.array([j @ m @ j.T for m in translate(moments, beta_shift)])
    direct_boost = mixture_moments(nodes + beta_shift, j[None] @ screens @ j.T[None])
    boost_error = float(np.max(np.abs(boosted_moments - direct_boost)))
    assert boost_error < 1e-15
    inverse_error = float(np.max(np.abs(translate(translate(moments, beta_shift), -beta_shift) - moments)))
    assert inverse_error < 1e-15

    physical_frequencies_ghz = np.array([30, 70, 100, 143, 217, 353, 545, 857])
    h, kb, t_ref = 6.62607015e-34, 1.380649e-23, 2.7255
    x_values = h * physical_frequencies_ghz * 1e9 / (kb * t_ref)
    occupation = 1 / np.expm1(x_values[:, None] * np.exp(-nodes)[None])
    exact = np.einsum("fn,nij->fij", occupation, screens)
    radius = float(np.max(np.abs(nodes - center)))
    approximation_results = {}
    for order in (2, 4, 6):
        approx = reconstruct(moments, x_values, center, order)
        difference = stokes(approx - exact)
        absolute_next = float(weights @ np.abs(nodes - center) ** (order + 1))
        envelope = derivative_envelope(x_values * np.exp(-center), radius, order + 1)
        bound = envelope * absolute_next / factorial(order + 1)
        assert np.all(np.abs(difference) <= bound[:, None] * (1 + 1e-12) + 2e-16)
        bound_source = "explicit known positive five-node measure"
        if order in (2, 4):
            cauchy = np.sqrt(np.trace(direct_centered[order]) * np.trace(direct_centered[order + 2]))
            assert absolute_next <= cauchy * (1 + 1e-14)
        else:
            cauchy = radius * np.trace(direct_centered[6])
            assert absolute_next <= cauchy * (1 + 1e-14)
        approximation_results[str(order)] = {
            "absolute_stokes_error": np.abs(difference).tolist(),
            "support_bound": bound.tolist(),
            "max_error": float(np.abs(difference).max()),
            "max_error_over_bound": float(np.max(np.abs(difference) / bound[:, None])),
            "absolute_next_moment": absolute_next,
            "moment_only_upper_with_support": float(cauchy),
            "premises": bound_source,
        }

    # Global second-order bound uses M6 and B3, no support premise.
    trace_c6 = float(np.trace(direct_centered[6]))
    centered_b3 = float(weights @ np.exp(3 * (nodes - center)))
    trace_m0 = float(weights.sum())
    global_a = np.sqrt(trace_c6) * np.sqrt(trace_m0 + trace_m0 ** (1 / 3) * centered_b3 ** (2 / 3))
    global_bound = global_euler_constant(3) / (6 * x_values * np.exp(-center)) * global_a
    actual_second = np.abs(stokes(reconstruct(moments, x_values, center, 2) - exact))
    assert np.all(actual_second <= global_bound[:, None])
    sampled_z = np.geomspace(1e-7, 200, 500)
    sampled_derivatives = planck_derivatives(sampled_z, 7)
    global_checks = {}
    for order in (1, 3, 5, 7):
        c = global_euler_constant(order)
        measured = float(np.max(np.abs(sampled_z * sampled_derivatives[order])))
        assert measured <= c
        global_checks[str(order)] = {"analytic_constant": float(c), "finite_sample_max": measured}

    # Known pure Planck measure: central moments vanish in exact arithmetic.
    pure = mixture_moments(np.array([0.023]), np.array([np.eye(2) / 2]))
    pure_c = translate(pure, 0.0 - 0.023)
    pure_error = float(np.max(np.abs(pure_c[1:])))
    assert pure_error < 1e-19
    result = {
        "schema": "htt.r151.constructive_moment_checks.1",
        "status": "completed",
        "assertion_tested": "degree0..6 triangular moment and Doppler translations; D^kPlanck numerical formula k0..7 on34 positive frequencies; explicit positive five-node matrix mixture order2/4/6 Taylor witnesses; analytic-bound finite checks",
        "not_tested": ["native M3..M6", "native moment realizability", "continuum angular/time error", "physical data likelihood", "novelty"],
        "symbolic_operator_identity_degree0_to6": symbolic,
        "symbolic_translation_group_degree0_to6": group,
        "derivative_test_count": int(reference.size),
        "derivative_max_scaled_absolute_error": maximum_derivative_error,
        "stable_planck_shift_max_relative_error": shift_max_error,
        "stable_planck_shift_test_count": int(shifted_reference.size),
        "frequency_x_range": [float(frequencies.min()), float(frequencies.max())],
        "translate_max_abs": translation_error,
        "screen_congruence_and_boost_max_abs": boost_error,
        "translation_inverse_max_abs": inverse_error,
        "pure_blackbody_central_moment_max_abs": pure_error,
        "frequencies_GHz": physical_frequencies_ghz.tolist(),
        "mixture_center": center,
        "mixture_radius": radius,
        "reconstruction": approximation_results,
        "support_free_second_order_bound": global_bound.tolist(),
        "global_derivative_bounds": global_checks,
        "software": {"python": platform.python_version(), "numpy": np.__version__, "sympy": sp.__version__, "mpmath": mp.__version__},
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": time.perf_counter() - started,
        "seed": 151,
    }
    target = Path(__file__).resolve().parents[2] / "docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/R6_CHECKS.json"
    target.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"status": result["status"], "derivative_max_scaled_absolute_error": maximum_derivative_error,
                      "reconstruction_max_errors": {k: v["max_error"] for k, v in approximation_results.items()},
                      "checks_json": str(target), "elapsed_s": result["elapsed_s"]}))


if __name__ == "__main__":
    run()
