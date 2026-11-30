"""Pinned FIRAS 43-row input and a conditional intensity-monopole diagnostic.

This small public release supplies neither a full frequency covariance nor a
polarization observable. The functions below never construct a likelihood,
p-value or detection claim. They distinguish the release's 2.725 K reference
from the trajectory's explicitly declared reference temperature.
"""
from __future__ import annotations

import hashlib
import io
from pathlib import Path
import numpy as np

try:
    from htt.obsstat.spectral_moments import planck_derivatives, planck_shift_difference, spectral_residual_orders
except ImportError:
    from spectral_moments import planck_derivatives, planck_shift_difference, spectral_residual_orders
try:
    from .bandpasses import H_PLANCK, K_BOLTZMANN, C_LIGHT
except ImportError:
    from bandpasses import H_PLANCK, K_BOLTZMANN, C_LIGHT

FIRAS_URL = "https://lambda.gsfc.nasa.gov/data/cobe/firas/monopole_spec/firas_monopole_spec_v1.txt"
FIRAS_DESCRIPTION_URL = "https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_spect.html"
FIRAS_SHA256 = "df793c3dca09ebfa7dbc5aa0ec1951daa8884431bc30eff28a710d7516cf50fa"
FIRAS_BYTES = 2388
RELEASE_TEMPERATURE_K = 2.725
MJY_PER_SR_TO_SI = 1e-20
KJY_PER_SR_TO_SI = 1e-23


def acquisition_contract():
    return {
        "url": FIRAS_URL, "description_url": FIRAS_DESCRIPTION_URL,
        "sha256": FIRAS_SHA256, "bytes": FIRAS_BYTES, "rows": 43, "columns": 5,
        "release_version": "v1, May 2005 (file header)",
        "reference_temperature_K": RELEASE_TEMPERATURE_K,
        "usage": "conditional intensity-monopole diagnostic; full covariance and polarization unavailable in this file",
    }


def load_firas(path, *, expected_sha256=FIRAS_SHA256):
    """Return source metadata and all five released numeric columns in order."""
    path = Path(path)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError("FIRAS source checksum mismatch")
    text = raw.decode("ascii")
    data = np.loadtxt(io.StringIO(text), comments="#")
    if data.shape != (43, 5) or not np.isfinite(data).all():
        raise ValueError("exactly 43 finite rows and five released columns required")
    if np.any(data[:, 0] <= 0) or np.any(np.diff(data[:, 0]) <= 0) or np.any(data[:, 3] <= 0):
        raise ValueError("increasing positive wavenumbers and positive tabulated uncertainties required")
    header = [line for line in text.splitlines() if line.startswith("#")]
    if not all(token in text for token in ("2.725 K", "MJy/sr", "kJy/sr", "cm^-1", "May 2005")):
        raise ValueError("FIRAS reference, units or release header differ")
    table = {
        "wavenumber_cm": data[:, 0].copy(),
        "frequency_Hz": 100*C_LIGHT*data[:, 0],
        "monopole_MJy_sr": data[:, 1].copy(),
        "residual_kJy_sr": data[:, 2].copy(),
        "sigma_kJy_sr": data[:, 3].copy(),
        "galactic_template_kJy_sr": data[:, 4].copy(),
    }
    nu = table["frequency_Hz"]
    prefactor = 2*H_PLANCK*nu**3/C_LIGHT**2
    x = H_PLANCK*nu/(K_BOLTZMANN*RELEASE_TEMPERATURE_K)
    blackbody = prefactor*planck_derivatives(x, max_order=0)[0]
    # The released residual column is authoritative. Its independent rounded
    # monopole column need not exactly reproduce current-SI Planck evaluation
    # at the tabulated wavenumbers; record the discrepancy without rewriting it.
    discrepancy = ((table["monopole_MJy_sr"]*MJY_PER_SR_TO_SI-blackbody)
                   /KJY_PER_SR_TO_SI-table["residual_kJy_sr"])
    metadata = dict(acquisition_contract(), path=str(path), sha256=digest,
                    bytes=len(raw), header=header,
                    frequency_conversion="nu_Hz = 100*c_SI*wavenumber_cm^-1",
                    MJy_sr_to_SI=MJY_PER_SR_TO_SI, kJy_sr_to_SI=KJY_PER_SR_TO_SI,
                    SI_units="W m^-2 Hz^-1 sr^-1",
                    released_residual_column="column 3 retained exactly; not recomputed from rounded column 2",
                    column2_current_SI_identity_max_abs_kJy_sr=float(np.max(abs(discrepancy))))
    return metadata, table


def _describe(values, sigma):
    values = np.asarray(values, float)
    weight = 1/np.asarray(sigma, float)**2
    weight /= weight.sum()
    mean = float(weight @ values)
    return {"min_kJy_sr": float(values.min()), "max_kJy_sr": float(values.max()),
            "diagonal_weighted_mean_kJy_sr": mean,
            "diagonal_weighted_rms_kJy_sr": float(np.sqrt(weight @ (values*values)))}


def diagnose_monopole(moments, angular_weights, T_reference_K, table, *, order=6,
                      center="intensity", fit_nuisance=False):
    """Compare one supplied sky-average model to the released residual curve.

    The fixed difference B_nu(T_reference)-B_nu(2.725 K) is returned separately
    and added exactly for the release-reference comparison. It is never called
    a spectral distortion. Optional descriptive least squares removes declared
    local temperature, gray amplitude and supplied Galactic-template columns
    using only diagonal 1/sigma^2 weights; it has no likelihood interpretation.
    """
    if type(order) is not int or order not in (2, 4, 6):
        raise ValueError("moment reconstruction order must be 2,4,6")
    if type(fit_nuisance) is not bool:
        raise ValueError("fit_nuisance must be explicitly boolean")
    tref = float(T_reference_K)
    weights = np.asarray(angular_weights, float)
    m = np.asarray(moments, float)
    if m.ndim != 3 or m.shape[-1] != 3 or len(m) < 7 or weights.shape != (m.shape[1],) or not np.isfinite(m).all():
        raise ValueError("finite M0..M6 I,Q,U and matching angular weights required")
    if not np.isfinite(tref) or tref <= 0 or not np.isfinite(weights).all() or np.any(weights <= 0):
        raise ValueError("positive reference temperature and angular weights required")
    nu = np.asarray(table["frequency_Hz"], float)
    released = np.asarray(table["residual_kJy_sr"], float)
    sigma = np.asarray(table["sigma_kJy_sr"], float)
    galaxy = np.asarray(table["galactic_template_kJy_sr"], float)
    if any(value.shape != (43,) or not np.isfinite(value).all() for value in (nu, released, sigma, galaxy)) or np.any(nu <= 0) or np.any(sigma <= 0):
        raise ValueError("43 finite positive frequencies/uncertainties and complete residual/template columns required")
    x = H_PLANCK*nu/(K_BOLTZMANN*tref)
    prefactor_kjy = 2*H_PLANCK*nu**3/(C_LIGHT**2*KJY_PER_SR_TO_SI)
    residual = spectral_residual_orders(m, x, orders=(order,), center=center)[order]
    monopole = prefactor_kjy*np.einsum("r,fr->f", weights/weights.sum(), residual[:, :, 0])
    release_x = H_PLANCK*nu/(K_BOLTZMANN*RELEASE_TEMPERATURE_K)
    offset = prefactor_kjy*planck_shift_difference(release_x, np.log(tref/RELEASE_TEMPERATURE_K))
    model_released = monopole+offset
    difference = released-model_released
    derived = {
        "firas_frequency_Hz": nu.copy(), "firas_released_residual_kJy_sr": released.copy(),
        "firas_sigma_kJy_sr": sigma.copy(), "firas_galactic_template_kJy_sr": galaxy.copy(),
        "model_native_reference_residual_kJy_sr": monopole,
        "declared_reference_temperature_offset_kJy_sr": offset,
        "model_released_reference_residual_kJy_sr": model_released,
        "released_minus_model_kJy_sr": difference,
    }
    summary = {
        "schema": "htt.r151.firas_conditional_monopole.1", "source": acquisition_contract(),
        "reference_temperature_K": tref, "released_reference_temperature_K": RELEASE_TEMPERATURE_K,
        "order": order, "center": center if isinstance(center, (str, int, float)) else "explicit per-ray center",
        "angular_average": "positive native weights divided by their sum; intensity only",
        "model_native_reference_residual": _describe(monopole, sigma),
        "fixed_reference_offset": _describe(offset, sigma),
        "released_minus_model": _describe(difference, sigma),
        "fixed_offset_interpretation": "declared blackbody reference change, not a spectral distortion",
        "conditional_weights": "tabulated diagonal 1/sigma^2 used only for descriptive RMS and optional nuisance fit",
        "scope": "descriptive intensity-monopole curve; no full covariance, likelihood, polarization, p-value or detection claim",
        "nuisance_fit": {"performed": False},
    }
    if fit_nuisance:
        basis = planck_derivatives(x, max_order=1)
        design = np.column_stack((prefactor_kjy*basis[1]/tref, prefactor_kjy*basis[0], galaxy))
        weighted_design = design/sigma[:, None]
        scales = np.linalg.norm(weighted_design, axis=0)
        if np.any(scales == 0):
            raise ValueError("zero descriptive nuisance column")
        coefficient_scaled, _, rank, singular = np.linalg.lstsq(weighted_design/scales, difference/sigma, rcond=None)
        if rank != 3:
            raise ValueError("descriptive temperature/gray/Galactic columns are rank deficient")
        coefficient = coefficient_scaled/scales
        fitted = design@coefficient
        remainder = difference-fitted
        derived.update(nuisance_design_kJy_sr=design, nuisance_coefficients=coefficient,
                       nuisance_fitted_kJy_sr=fitted, released_minus_model_minus_nuisance_kJy_sr=remainder)
        summary["nuisance_fit"] = {
            "performed": True, "columns": ["temperature derivative at model reference", "gray Planck amplitude at model reference", "released Galactic template"],
            "coefficients": coefficient.tolist(), "coefficient_units": ["K", "dimensionless", "dimensionless template amplitude"],
            "rank": int(rank), "scaled_singular_values": singular.tolist(),
            "residual": _describe(remainder, sigma),
            "scope": "linear descriptive projection conditional on supplied columns and diagonal weights; no cosmological parameter fit or significance",
        }
    return summary, derived
