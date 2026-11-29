"""Independent finite-amplitude spectral/bolometric observer kernels.

These functions consume explicitly normalized moments; they do not supply a
physical source history, change a tetrad, or infer spectra from energy alone.
Stokes order is I,Q,U with the outward meridian dyad and V=0.
"""
from __future__ import annotations

import numpy as np


def _finite(value, name):
    value = np.asarray(value, dtype=float)
    if not np.isfinite(value).all():
        raise ValueError(f"{name} must be finite")
    return value


def screen_stokes(screen, outward):
    """Return raw I,Q,U for a real transverse 3x3 coherency tensor.

    The screen has trace I, i.e. an unpolarized unit-intensity screen is P/2.
    At a coordinate pole atan2 fixes the same meridian convention as BASS.
    """
    m = _finite(screen, "screen")
    n = _finite(outward, "outward")
    if m.shape[-2:] != (3, 3) or n.shape[-1:] != (3,) or m.shape[:-2] != n.shape[:-1]:
        raise ValueError("screen and direction shapes differ")
    if np.max(np.abs(np.linalg.norm(n, axis=-1)-1), initial=0) > 1e-10:
        raise ValueError("directions must be unit vectors")
    scale = np.max(np.abs(m), axis=(-2, -1))
    if np.any(np.max(np.abs(m-np.swapaxes(m, -1, -2)), axis=(-2, -1)) > 1e-12*np.maximum(scale, 1e-300)):
        raise ValueError("screen must be symmetric")
    if np.any(np.linalg.norm(np.einsum("...ij,...j->...i", m, n), axis=-1) > 1e-10*np.maximum(scale, 1e-300)):
        raise ValueError("screen must be transverse")
    phi = np.arctan2(n[..., 1], n[..., 0])
    az = np.stack((-np.sin(phi), np.cos(phi), np.zeros_like(phi)), axis=-1)
    mer = np.cross(az, n)
    a = np.einsum("...i,...ij,...j->...", mer, m, mer)
    b = np.einsum("...i,...ij,...j->...", az, m, az)
    c = np.einsum("...i,...ij,...j->...", mer, m, az)
    return np.stack((a+b, a-b, 2*c), axis=-1)


def matrix_bolometric_temperature(stokes):
    """Return coefficients of M**(1/4)-1 for M=I*1+Q*sigma3+U*sigma1.

    Input I,Q,U are divided by ONE declared reference bolometric intensity.
    Positive I and I>=hypot(Q,U) are required. No negative eigenvalue clipping
    is done. The map is a bolometric definition, not spectral thermometry.
    """
    a = _finite(stokes, "stokes")
    if a.shape[-1:] != (3,):
        raise ValueError("last axis must be I,Q,U")
    i, q, u = np.moveaxis(a, -1, 0)
    p = np.hypot(q, u)
    if np.any(i <= 0) or np.any(p > i):
        raise ValueError("positive-semidefinite, positive-trace Stokes matrix required")
    s = p/i
    ri = np.exp(0.25*np.log(i))
    ap = np.power(1+s, 0.25)
    am = np.power(1-s, 0.25)
    # Even series avoids subtracting nearly equal O(s) terms at small s.
    s2 = s*s
    avg_delta = np.where(s < 1e-3,
        s2*(-3/32+s2*(-77/2048+s2*(-1463/65536+s2*(-129789/8388608)))),
        0.5*(ap+am)-1)
    ti = np.expm1(0.25*np.log(i)) + ri*avg_delta
    # (a-b)/(2p) = 1/[(a+b)(a^2+b^2)], including the p=0 limit.
    factor = np.exp(-0.75*np.log(i))/((ap+am)*(ap*ap+am*am))
    return np.stack((ti, factor*q, factor*u), axis=-1)


def native_bolometric_sky(stokes, weights):
    """Replay BASS T=I^.25/<I^.25>-1, (Q,U)/(4<I>) exactly in meaning."""
    s = _finite(stokes, "stokes")
    w = _finite(weights, "weights")
    if s.ndim != 2 or s.shape[1] != 3 or w.shape != (len(s),) or np.any(w <= 0) or np.any(s[:, 0] <= 0):
        raise ValueError("expected positive weighted I,Q,U rows")
    w = w/w.sum()
    roots = np.sqrt(np.sqrt(s[:, 0]))
    tbar = float(w @ roots)
    ibar = float(w @ s[:, 0])
    return np.column_stack((roots/tbar-1, s[:, 1:]/(4*ibar)))


def moment_temperatures(b3, b4, m0=1.0):
    """Number/energy temperatures and log-/energy-excess mixing diagnostics.

    Bp=integral exp(p*xi) q(dxi), with intensity weights q>=0. Returns
    T_N/T_ref, T_E/T_ref, y_log=ln(T_E/T_N) and y_energy=(exp(4y_log)-1)/4.
    Native y_m is y_log. Positivity is reported without clipping; finite-band
    moment projections may fail realizability and must be examined by callers.
    """
    b3, b4, m0 = np.broadcast_arrays(*[_finite(x, n) for x, n in ((b3,"b3"),(b4,"b4"),(m0,"m0"))])
    if np.any(b3 <= 0) or np.any(b4 <= 0) or np.any(m0 <= 0):
        raise ValueError("moments must have positive scalar trace")
    l3, l4 = np.log(b3)-np.log(m0), np.log(b4)-np.log(m0)
    y = l4/4-l3/3
    return {"number_temperature": np.exp(l3/3), "energy_temperature": np.exp(l4/4),
            "y_log": y, "y_energy": np.expm1(4*y)/4}


def planck_kernels(x):
    """Occupation n, G=D n, Y=(D^2-3D)n, D^2 n for x=h nu/(k_B T_ref)>0."""
    x = _finite(x, "x")
    if np.any(x <= 0):
        raise ValueError("positive dimensionless frequency required")
    e = np.exp(-x)
    den = -np.expm1(-x)
    n = e/den
    # Keep each Rayleigh-Jeans factor finite even when den**2 underflows.
    g = (x/den)*(e/den)
    y = g*(x*(1+e)/den-4)
    return {"n": n, "G": g, "Y": y, "D2": y+3*g}


def thermodynamic_calibration(occupation_stokes, x):
    """Linear instrument K_CMB/T_ref calibration of frequency-resolved I,Q,U.

    Input I is total occupation (background included); Q,U are signed
    occupation Stokes. Multiply outputs by an explicit T_ref in kelvin.
    This unit conversion is exact; interpreting it as a finite temperature
    shift requires the spectral model. No bandpass or component separation
    response is included.
    """
    a = _finite(occupation_stokes, "occupation_stokes")
    if a.shape[-1:] != (3,):
        raise ValueError("last axis must be I,Q,U")
    k = planck_kernels(x)
    if np.any(k["G"] == 0):
        raise ValueError("calibration underflows at this frequency")
    difference = a.copy()
    difference[..., 0] -= k["n"]
    return difference/np.asarray(k["G"])[..., None]


def logmoment_spectrum(m0, m1, m2, x):
    """Second-order occupation Stokes: n*M0+G*M1+(D2/2)*M2.

    M_k must be moments of log(T/T_ref) in one common observer frame. The
    function does not assert a remainder bound or realizability from M0..M2.
    """
    values = [_finite(a, n) for a, n in ((m0,"m0"),(m1,"m1"),(m2,"m2"))]
    if any(a.shape != values[0].shape or a.shape[-1:] != (3,) for a in values):
        raise ValueError("equal I,Q,U moment shapes required")
    k = planck_kernels(x)
    return (np.asarray(k["n"])[..., None]*values[0] +
            np.asarray(k["G"])[..., None]*values[1] +
            0.5*np.asarray(k["D2"])[..., None]*values[2])


def logmoment_remainder_bound(x, log_radius, absolute_third_moment):
    """Rigorous scalar Taylor bound when all |log(T/T_ref)|<=log_radius.

    absolute_third_moment=sum positive weights*|log(T/T_ref)|^3.
    For matrix mixtures, the same bound controls spectral norm with trace
    weights. Input support and positivity are premises supplied by caller.
    The elementary envelope intentionally favors auditability over sharpness.
    """
    x, r, m = np.broadcast_arrays(*[_finite(a,n) for a,n in
                          ((x,"x"),(log_radius,"log_radius"),(absolute_third_moment,"absolute_third_moment"))])
    if np.any(x <= 0) or np.any(r < 0) or np.any(m < 0):
        raise ValueError("invalid support or moment")
    low, high = x*np.exp(-r), x*np.exp(r)
    e = np.exp(-low)
    den = -np.expm1(-low)
    envelope = (high**3*e*(1+4*e+e*e)/den**4 +
                3*high**2*e*(1+e)/den**3 + high*e/den**2)
    ans = m*envelope/6
    if not np.isfinite(ans).all():
        raise ValueError("bound overflow; rescale or use higher precision")
    return ans


def lorentz_direction(propagation, beta):
    """Incoming photon direction, Doppler ratio and dOmega'/dOmega.

    beta=v/c is observer velocity relative to the initial tetrad. Thus
    D=gamma*(1-beta.e), with outward sky direction n=-e.
    """
    e = _finite(propagation,"propagation")
    b = _finite(beta,"beta")
    if b.shape != (3,) or e.shape[-1:] != (3,):
        raise ValueError("expected 3-vector beta and final 3 direction axis")
    b2 = float(b @ b)
    if b2 >= 1 or np.max(np.abs(np.linalg.norm(e,axis=-1)-1),initial=0) > 1e-10:
        raise ValueError("subluminal boost and unit directions required")
    gamma = 1/np.sqrt(1-b2)
    dot = e @ b
    doppler = gamma*(1-dot)
    # (gamma-1)/beta^2=gamma^2/(gamma+1) is stable at beta=0.
    transformed = (e+(gamma*gamma/(gamma+1)*dot-gamma)[...,None]*b)/doppler[...,None]
    return transformed, doppler, 1/doppler**2
