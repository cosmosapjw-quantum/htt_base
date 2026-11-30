"""Direct log-temperature moments for finite polarized spectral reconstruction.

Moments use shape ``(degree + 1, ray, 3)`` with final axis I,Q,U.  Their
temperature coordinate is ``u=ln(T/T_ref)`` and ``x=h*nu/(k_B*T_ref)``.  All
quantities here are dimensionless; the instrument adapter supplies kelvin units.
The native screen has trace I and an unpolarized unit screen is P/2.

Polynomial translations are exact formulas.  Spectral reconstructions are
finite Taylor approximations, not exact spectra or inferred positive measures.
Signed moments and polarized first central moments are retained without clipping.
"""
from __future__ import annotations

from functools import lru_cache
from math import comb, factorial
from numbers import Integral
import numpy as np

__all__ = [
    "planck_derivatives", "planck_shift_difference", "shift_moments",
    "center_moments", "spectral_residual_orders", "spectral_residual",
    "support_free_second_order_bound",
]

_MAX_DERIVATIVE = 7
_MAX_RECONSTRUCTION = 6
_SMALL_X = 0.35
_BERNOULLI = (
    (1, 12), (-1, 720), (1, 30240), (-1, 1209600),
    (1, 47900160), (-691, 1307674368000), (1, 74724249600),
    (-3617, 10670622842880000), (43867, 5109094217170944000),
    (-174611, 802857662698291200000),
    (854513, 155112100433309859840000),
    (-236364091, 1693824136731743669452800000),
)


def _finite(value, name):
    if np.iscomplexobj(value):
        raise ValueError(f"{name} must be real")
    try:
        out = np.asarray(value, dtype=np.float64)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must contain real finite numbers") from exc
    if not np.isfinite(out).all():
        raise ValueError(f"{name} must be finite")
    return out


def _order(value, maximum, name="order"):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    value = int(value)
    if not 0 <= value <= maximum:
        raise ValueError(f"{name} must be between 0 and {maximum}")
    return value


def _checked_float(value, context):
    with np.errstate(over="ignore", invalid="ignore"):
        out = np.asarray(value, dtype=np.float64)
    if not np.isfinite(out).all():
        raise ValueError(f"{context} overflows or is nonfinite")
    return out


def _moments(value):
    out = _finite(value, "moments")
    if out.ndim != 3 or out.shape[0] < 1 or out.shape[1] < 1 or out.shape[2] != 3:
        raise ValueError("moments must have shape (degree+1, ray, 3), with nonempty axes")
    return out


def _per_ray(value, rays, name):
    out = _finite(value, name)
    if out.ndim == 0:
        return np.full(rays, float(out))
    if out.shape != (rays,):
        raise ValueError(f"{name} must be scalar or have shape ({rays},)")
    return out.copy()


def _frequencies(value):
    x = _finite(value, "x")
    if x.ndim == 0:
        x = x.reshape(1)
    if x.ndim != 1 or len(x) == 0 or np.any(x <= 0):
        raise ValueError("x must be a nonempty positive scalar or 1D frequency array")
    return x


@lru_cache(None)
def _stirling(n, k):
    if n == k == 0:
        return 1
    if n < 0 or k < 1 or k > n:
        return 0
    return k * _stirling(n - 1, k) + _stirling(n - 1, k - 1)


@lru_cache(None)
def _eulerian(n):
    if n == 1:
        return (1,)
    prev = _eulerian(n - 1)
    return tuple((k + 1) * (prev[k] if k < len(prev) else 0)
                 + (n - k) * (prev[k - 1] if k else 0)
                 for k in range(n))


def planck_derivatives(x, max_order=7):
    """Return ``D**k n_P(x)`` for k=0..max_order, ``D=-x*d/dx``.

    Positive scalar or arbitrary-shaped x is accepted.  Output has shape
    ``(max_order+1,) + x.shape``; scalar x therefore yields a 1D array.  The
    finite occupation at x>0 is evaluated, so x=0 is rejected.  Bandpass callers
    must use the separate exact zero limit of ``nu**3 D**k n_P``.

    Twelve Bernoulli terms are used below x=0.35; the Eulerian/Stirling rational
    representation is used above it.  Extended accumulator precision reduces
    cancellation when NumPy's longdouble is wider than float64.  Finite results
    are returned as float64.  The Wien tail underflows to zero when appropriate;
    positive x whose occupation overflows float64 raises ValueError.
    """
    max_order = _order(max_order, _MAX_DERIVATIVE, "max_order")
    original = _finite(x, "x")
    if np.any(original <= 0):
        raise ValueError("positive dimensionless frequencies are required")
    values = original.reshape(-1).astype(np.longdouble)
    out = np.zeros((max_order + 1, values.size), dtype=np.longdouble)
    small = values < _SMALL_X
    xs = values[small]
    xs2 = xs * xs
    with np.errstate(over="ignore", invalid="ignore", divide="ignore", under="ignore"):
        for k in range(max_order + 1):
            polynomial = np.zeros_like(xs)
            for r in range(len(_BERNOULLI), 0, -1):
                num, den = _BERNOULLI[r - 1]
                coefficient = np.longdouble(num) / np.longdouble(den)
                polynomial = polynomial * xs2 + coefficient * (-(2 * r - 1)) ** k
            out[k, small] = 1 / xs - (np.longdouble(0.5) if k == 0 else 0) + xs * polynomial

        # For k<=7, x>=1000 is far below the smallest float64 subnormal even
        # after multiplication by the largest relevant polynomial power.
        moderate = (~small) & (values < 1000)
        xl = values[moderate]
        q = np.exp(-xl)
        denominator = -np.expm1(-xl)
        out[0, moderate] = q / denominator
        terms = {}
        ratio = xl / denominator
        ratio_power = np.ones_like(ratio)
        for j in range(1, max_order + 1):
            ratio_power *= ratio
            terms[j] = out[0, moderate] * ratio_power * np.polynomial.polynomial.polyval(q, _eulerian(j))
        for k in range(1, max_order + 1):
            value = np.zeros_like(xl)
            for j in range(1, k + 1):
                value += (-1) ** (k + j) * _stirling(k, j) * terms[j]
            out[k, moderate] = value
    return _checked_float(out, "Planck derivative").reshape((max_order + 1,) + original.shape)


def _shifted_x(x, center):
    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        z = np.asarray(x, dtype=np.longdouble) * np.exp(-np.asarray(center, dtype=np.longdouble))
    z = _checked_float(z, "centered frequency")
    if np.any(z <= 0):
        raise ValueError("centered frequency underflows to zero")
    return z


def planck_shift_difference(x, center):
    """Stable ``n_P(x*exp(-center))-n_P(x)`` with NumPy broadcasting.

    Both inputs must be finite and x positive.  Zero shift returns exactly zero;
    shifts much smaller than unity use expm1 rather than subtract two backgrounds.
    The result is an occupation difference, with the original x as the fiducial
    instrument reference.  There is no gray normalization.
    """
    x, center = np.broadcast_arrays(_finite(x, "x"), _finite(center, "center"))
    if np.any(x <= 0):
        raise ValueError("positive dimensionless frequencies are required")
    z = _shifted_x(x, center)
    xx, zz, aa = (np.asarray(v, dtype=np.longdouble) for v in (x, z, center))
    with np.errstate(over="ignore", under="ignore", invalid="ignore", divide="ignore"):
        delta = -xx * np.expm1(-aa)
        positive = aa >= 0
        numerator = np.empty_like(xx)
        numerator[positive] = np.exp(-zz[positive]) * -np.expm1(-delta[positive])
        numerator[~positive] = np.exp(-xx[~positive]) * np.expm1(delta[~positive])
        out = numerator / ((-np.expm1(-xx)) * (-np.expm1(-zz)))
    return _checked_float(out, "Planck background difference")


def shift_moments(moments, delta):
    """Translate ``u -> u+delta`` exactly as a finite polynomial formula.

    Delta is scalar or per ray.  Every Stokes component receives the same shift.
    The routine does not assert moment positivity or remove signed roundoff.
    The returned array is independent of the input, including at zero shift.
    """
    m = _moments(moments)
    delta = _per_ray(delta, m.shape[1], "delta")
    if np.all(delta == 0):
        return m.copy()
    mm, d = m.astype(np.longdouble), delta.astype(np.longdouble)[:, None]
    out = np.empty_like(mm)
    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        for k in range(len(mm)):
            # Horner form in delta uses binomial coefficients and preserves
            # all signed lower-order contributions; no temperature resampling.
            value = mm[0].copy()
            for j in range(1, k + 1):
                value = value * d + comb(k, j) * mm[j]
            out[k] = value
    return _checked_float(out, "moment translation")


def center_moments(moments, center="intensity"):
    """Return ``(a, C)`` with ``C_k=integral(u-a)^k Q``.

    ``center='intensity'`` selects ``M1_I/M0_I`` and requires positive M0_I.
    Otherwise center is a scalar or a per-ray array.  No component is forced
    to zero: C1_Q/U remain physical and tiny signed C1_I roundoff is preserved.
    Raw-moment cancellation cannot recover information already lost upstream.
    """
    m = _moments(moments)
    if isinstance(center, str):
        if center != "intensity":
            raise ValueError("the only named center is 'intensity'")
        if len(m) < 2 or np.any(m[0, :, 0] <= 0):
            raise ValueError("intensity centering needs M1 and positive M0_I")
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            a = m[1, :, 0] / m[0, :, 0]
        a = _checked_float(a, "intensity center")
    else:
        a = _per_ray(center, m.shape[1], "center")
    return a, shift_moments(m, -a)


def spectral_residual_orders(moments, x, orders=(2, 4, 6), center="intensity"):
    """Reconstruct several Taylor orders while sharing derivatives and prefixes.

    Input moments have shape ``(K+1,nray,3)``.  x is a positive scalar or 1D
    frequency array.  The returned dictionary maps each requested order to an
    independent ``(nfreq,nray,3)`` array.  A scalar x gives nfreq=1.

    I has the fiducial ``n_P(x)`` subtracted; Q and U have no background
    subtraction.  The intensity center changes the expansion point only:
    calibration remains at the original x.  The gray M0 term is preserved,
    as are C1_Q/U.  This returns finite-order sensitivity, not a remainder
    certificate.  Screen/moment realizability is a separate input property.
    """
    m = _moments(moments)
    x = _frequencies(x)
    try:
        requested = tuple(_order(k, min(_MAX_RECONSTRUCTION, len(m) - 1)) for k in orders)
    except TypeError as exc:
        raise ValueError("orders must be a nonempty iterable of integers") from exc
    if not requested or len(set(requested)) != len(requested):
        raise ValueError("orders must be nonempty and distinct")
    maximum = max(requested)
    # Center uses all supplied moments only for the named M1/M0 definition;
    # numerical prefix construction below uses no moments above maximum.
    a, cm = center_moments(m, center)
    # A shared center has one frequency basis, including the raw center=0
    # comparison.  Broadcast it across rays instead of recomputing it per ray.
    frequency_center = a[:1] if np.all(a == a[0]) else a
    xa = _shifted_x(x[:, None], frequency_center[None, :])
    derivatives = planck_derivatives(xa, maximum)
    current = derivatives[0, :, :, None] * cm[0][None, :, :]
    # Avoid subtracting two O(1) occupations when gray and temperature shifts
    # are tiny.  The original C0_I is kept exactly in meaning.
    current[:, :, 0] = (planck_shift_difference(x[:, None], frequency_center[None, :])
                       + derivatives[0] * (cm[0, :, 0] - 1)[None, :])
    computed = {}
    if 0 in requested:
        computed[0] = current.copy()
    with np.errstate(over="ignore", invalid="ignore", under="ignore"):
        for k in range(1, maximum + 1):
            current = current + derivatives[k, :, :, None] * cm[k][None, :, :] / factorial(k)
            if k in requested:
                computed[k] = _checked_float(current, "spectral reconstruction").copy()
    for value in computed.values():
        if not np.isfinite(value).all():
            raise ValueError("spectral reconstruction overflows or is nonfinite")
    return {k: computed[k] for k in requested}


def spectral_residual(moments, x, order=6, center="intensity"):
    """Single-order convenience wrapper with the same shape/units contract."""
    return spectral_residual_orders(moments, x, (order,), center)[order]


@lru_cache(None)
def _global_euler_constant(order):
    # From 1-exp(-z)>=z/(1+z) and the maximum of
    # (1+z)^(j+1) exp[-(m+1)z] over z>=0.  This is an analytic envelope,
    # numerically evaluated here, not a sampled maximization.
    value = 0.0
    for j in range(1, order + 1):
        for m, coefficient in enumerate(_eulerian(j)):
            value += (_stirling(order, j) * coefficient
                      * ((j + 1) / (m + 1)) ** (j + 1) * np.exp(m - j))
    return float(value)


def support_free_second_order_bound(moments, b3_I, x, center="intensity"):
    """Conditional bound on each Stokes error of the order-two reconstruction.

    Requires an actual PSD coherency measure with the supplied M0..M6 and B3.
    Finite PSD/Gram diagnostics alone do not establish that premise.  Under it,
    no finite-support assumption is needed:

      C3/(6*x_a) * sqrt(C6_I) * sqrt(M0_I+M0_I^(1/3)*B3a_I^(2/3)).

    C3=38.72808338099023 is a conservative analytic Planck-derivative envelope;
    B3a=exp(-3*a)*B3.  Returns shape (nfreq,nray), in occupation units.  It
    controls the conditional model's Taylor remainder, not time/angular/native
    discretization error.  Negative C6_I is rejected, never clipped.  The bound
    is evaluated numerically in float64, not interval-certified arithmetic.
    """
    m = _moments(moments)
    if len(m) < 7:
        raise ValueError("the support-free second-order bound requires M0..M6")
    frequencies = _frequencies(x)
    b3 = _per_ray(b3_I, m.shape[1], "B3 intensity")
    a, cm = center_moments(m, center)
    m0, c6 = cm[0, :, 0], cm[6, :, 0]
    if np.any(m0 <= 0) or np.any(b3 <= 0):
        raise ValueError("positive M0_I and B3_I are required")
    if np.any(c6 < 0):
        raise ValueError("negative centered C6_I: positive-measure bound unavailable")
    bound = np.zeros((len(frequencies), len(a)))
    positive = c6 > 0
    if not np.any(positive):
        return bound
    with np.errstate(over="ignore", under="ignore", invalid="ignore", divide="ignore"):
        logm0 = np.log(m0[positive])
        logb3a = np.log(b3[positive]) - 3 * a[positive]
        lognorm = np.logaddexp(logm0, logm0 / 3 + 2 * logb3a / 3)
        logarithm = (np.log(_global_euler_constant(3) / 6)
                     - np.log(frequencies)[:, None] + a[positive][None, :]
                     + 0.5 * (np.log(c6[positive]) + lognorm)[None, :])
        value = np.exp(logarithm)
    if np.any(value == 0):
        raise ValueError("positive remainder bound underflows float64")
    bound[:, positive] = _checked_float(value, "remainder bound")
    return bound
