"""Finite-screen inverse-temperature response for comoving collisionless Bianchi I.

The input gives chronological piecewise-constant shears in one Fermi triad.
Their time unit must be the inverse of the duration unit.
"""
import numpy as np


def _real_finite(values, name):
    values = np.asarray(values)
    if np.iscomplexobj(values):
        raise ValueError(f"{name} must be real")
    values = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{name} must be finite")
    return values


def optical_log_shape(shear, duration):
    """Return dimensionless STF X and the condition number of the deformation.

    X is half the symmetric log of the determinant-normalized inverse squared
    temperature form. It is expressed in the observer's Fermi axes. An empty
    history has X=0. Ill-conditioned deformations are explicitly rejected.
    """
    shear = _real_finite(shear, "shear")
    duration = _real_finite(duration, "duration")
    if duration.ndim != 1 or shear.shape != (len(duration), 3, 3):
        raise ValueError("expected shear (steps, 3, 3) and duration (steps,)")
    if np.any(duration <= 0):
        raise ValueError("durations must be strictly positive")
    deformation = np.eye(3)
    for rate, dt in zip(shear, duration):
        scale = np.max(np.abs(rate))
        if scale == 0:
            continue
        normalized = rate / scale
        if (np.max(np.abs(normalized - normalized.T)) > 1e-11
                or abs(np.trace(normalized)) > 1e-11):
            raise ValueError("each shear rate must be symmetric and trace free")
        normalized = (normalized + normalized.T) / 2
        eigenvalues, axes = np.linalg.eigh(normalized)
        with np.errstate(over="ignore"):
            step_size = scale * dt
        if not np.isfinite(step_size):
            raise ValueError("deformation is numerically rank deficient")
        # A scalar factor cancels from the final readout. Removing the
        # largest exponent before exponentiation avoids incidental overflow.
        with np.errstate(over="ignore", under="ignore"):
            weights = np.exp(step_size * (eigenvalues - eigenvalues[-1]))
        deformation = ((axes * weights) @ axes.T) @ deformation
        scale = np.max(np.abs(deformation))
        if not np.isfinite(scale) or scale == 0:
            raise ValueError("deformation exceeds floating-point resolution")
        deformation /= scale
        # A numerically lost direction cannot be recovered by a later
        # contracting/expanding step even if the final condition is modest.
        singular = np.linalg.svd(deformation, compute_uv=False)
        if singular[-1] <= 64 * np.finfo(float).eps * singular[0]:
            raise ValueError("deformation is numerically rank deficient")
    left, singular, _ = np.linalg.svd(deformation)
    log_singular = np.log(singular)
    shape = (left * (log_singular - log_singular.mean())) @ left.T
    return shape, float(singular[0] / singular[-1])


def pressure_response_weights(endpoint_rates, total_clock, clock_fractions):
    """Rotation-principal-frame kernel for first-order pressure about free shear.

    endpoint_rates are the three eigenvalues of the measured/predicted endpoint
    shear S. total_clock=integral (a_o/a)^3 dt is positive, and fractions
    j(t)/J run from emission (0) to observation (1). Output shape is
    (...,3,3). Multiply weights elementwise by anisotropic pressure in that
    same frame, integrate a^3 dt, and multiply by -8 pi G J / (c^2 a_o^3).
    """
    rates = _real_finite(endpoint_rates, "endpoint_rates")
    clock = _real_finite(total_clock, "total_clock")
    fractions = _real_finite(clock_fractions, "clock_fractions")
    if rates.shape != (3,) or clock.ndim != 0 or clock <= 0:
        raise ValueError("three endpoint shear eigenvalues and one positive clock required")
    scale = np.max(np.abs(rates))
    if scale and abs(np.sum(rates/scale)) > 1e-11:
        raise ValueError("endpoint shear eigenvalues must sum to zero")
    if np.any((fractions < 0) | (fractions > 1)):
        raise ValueError("clock fractions must belong to [0,1]")
    with np.errstate(over="ignore", invalid="ignore"):
        unit_rates = rates / scale if scale else rates
        z = np.abs(unit_rates[:, None] - unit_rates[None, :]) * (scale * clock)
    if not np.all(np.isfinite(z)):
        raise ValueError("dimensionless splitting is outside floating-point range")
    fraction = fractions[..., None, None]
    result = np.broadcast_to(fraction, fractions.shape + (3, 3)).copy()
    split = z > 1e-7
    if np.any(split):
        z = z[split]
        f = fractions[..., None]
        # Scaled form avoids overflow for large splitting. The degenerate
        # branch has relative truncation error below double precision scale.
        with np.errstate(over="ignore", under="ignore"):
            result[..., split] = (np.exp(-z*(1-f))
                                  * np.expm1(-2*(z*f))/np.expm1(-2*z))
    return result
