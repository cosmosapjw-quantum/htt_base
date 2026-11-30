"""Complete, signed HFI response applied to native log-temperature moments.

The response and its FLAG column are supplied by the existing R150 RIMO loader.
The same response acts on I, Q, U. No detector leakage, noise, foreground, or
component-separation model is introduced. All returned temperatures are kelvin
in the linear thermodynamic calibration at the explicit reference temperature.
"""
from __future__ import annotations

import numpy as np

try:
    from htt.obsstat.spectral_moments import planck_derivatives, spectral_residual_orders
except ImportError:  # isolated research-code checks before canonical integration
    from spectral_moments import planck_derivatives, spectral_residual_orders

H_PLANCK = 6.62607015e-34
K_BOLTZMANN = 1.380649e-23
C_LIGHT = 299792458.0
HFI_CHANNELS = (100, 143, 217, 353)


def load_common_hfi(path):
    """Reuse the pinned R150 complete-table loader without a second FITS path."""
    from scripts.r150.bandpass import load_rimo
    return {channel: load_rimo(path, channel) for channel in HFI_CHANNELS}


def _trapezoidal_weights(frequency_hz):
    nu = np.asarray(frequency_hz, float)
    if nu.ndim != 1 or len(nu) < 2 or not np.isfinite(nu).all() or np.any(nu < 0) or np.any(np.diff(nu) <= 0):
        raise ValueError("finite, increasing, nonnegative response frequencies required")
    widths = np.empty_like(nu)
    widths[0] = (nu[1]-nu[0])/2
    widths[-1] = (nu[-1]-nu[-2])/2
    widths[1:-1] = (nu[2:]-nu[:-2])/2
    return widths


def integrate_bandpass(moments, bandpass, T_reference_K, *, orders=(2, 4, 6), chunk_size=64):
    """Return (metadata, fields) for raw/mean-centered orders on one response.

    `moments` has shape (7, nray, 3); its entries are the full signed native
    dimensionless I,Q,U moments of log(T/T_reference). Output keys are
    `raw_order2_K_IQU`, ..., `centered_order6_K_IQU`, with shape (nray,3).
    The exact zero of nu^3 times every finite-temperature occupation derivative
    at nu=0 is evaluated before any occupation division. The response sample
    and its trapezoidal endpoint contribution remain part of the functional.
    """
    if type(chunk_size) is not int or not 1 <= chunk_size <= 64:
        raise ValueError("frequency chunk size must be an integer in 1..64")
    tref = float(T_reference_K)
    if not np.isfinite(tref) or tref <= 0:
        raise ValueError("positive finite T_reference_K required")
    m = np.asarray(moments, float)
    orders = tuple(orders)
    if m.ndim != 3 or m.shape[-1] != 3 or len(m) < 7 or not np.isfinite(m).all():
        raise ValueError("finite (at least 7,nray,3) log-moment Stokes required")
    if not orders or any(type(k) is not int or k not in (2, 4, 6) for k in orders) or len(set(orders)) != len(orders):
        raise ValueError("distinct truncation orders chosen from 2,4,6 required")
    nu = np.asarray(bandpass.frequency_hz, float)
    response = np.asarray(bandpass.transmission, float)
    flags = np.asarray(bandpass.flags)
    widths = _trapezoidal_weights(nu)
    if response.shape != nu.shape or not np.isfinite(response).all() or flags.ndim < 1 or flags.shape[0] != len(nu):
        raise ValueError("matching finite response and retained FLAG rows required")
    scale_hz = 1e11
    functional = widths*response*(nu/scale_hz)**3
    x = H_PLANCK*nu/(K_BOLTZMANN*tref)
    positive = nu > 0
    g = np.zeros_like(x)
    g[positive] = planck_derivatives(x[positive], max_order=1)[1]
    denominator = float(functional @ g)
    if not np.isfinite(denominator) or denominator <= 0:
        raise ValueError("nonpositive or nonfinite thermodynamic calibration integral")
    fields = {f"{representation}_order{order}_K_IQU": np.zeros(m.shape[1:])
              for representation in ("raw", "centered") for order in orders}
    for low in range(0, len(nu), chunk_size):
        indices = np.arange(low, min(low+chunk_size, len(nu)))
        indices = indices[positive[indices]]
        if not len(indices):
            continue
        for representation, center in (("raw", 0), ("centered", "intensity")):
            residuals = spectral_residual_orders(m, x[indices], orders=orders, center=center)
            for order in orders:
                fields[f"{representation}_order{order}_K_IQU"] += np.einsum(
                    "f,frs->rs", functional[indices], residuals[order])
    for value in fields.values():
        value *= tref/denominator
        if not np.isfinite(value).all():
            raise ValueError("nonfinite calibrated moment spectrum")
    flag_values, flag_counts = np.unique(flags, return_counts=True)
    metadata = {
        "schema": "htt.r151.complete_signed_hfi_moments.1",
        "input_response": dict(bandpass.metadata),
        "response_rows": len(nu),
        "frequency_range_Hz": [float(nu[0]), float(nu[-1])],
        "zero_frequency_rows": int(np.count_nonzero(~positive)),
        "zero_frequency_rule": "exact zero limit of each complete nu^3 occupation/derivative integrand",
        "negative_response_rows": int(np.count_nonzero(response < 0)),
        "minimum_response": float(response.min()),
        "negative_response_calibration_fraction": float(functional[response < 0] @ g[response < 0])/denominator,
        "flag_values": flag_values.tolist(), "flag_counts": flag_counts.tolist(),
        "flag_shape": list(flags.shape),
        "flag_policy": "all complete-table rows retained; no filtering or clipping",
        "frequency_power_scaling_Hz": scale_hz,
        "calibration_denominator_scaled": denominator,
        "T_reference_K": tref, "chunk_size": chunk_size,
        "orders": list(orders), "rays": m.shape[1],
        "integration": "complete-table composite trapezoid in frequency; identical response on I,Q,U",
        "intensity_background": "stable subtraction of Planck occupation at T_reference_K inside the kernel",
        "scope": "native cold-Thomson finite log-moment reconstruction and common channel response",
    }
    return metadata, fields


integrate_moment_bandpass = integrate_bandpass
