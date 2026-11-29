"""Analyze native R150 host-observer moment fields on their own quadrature.

The result is dimensionless bolometric geometry and cold spectral-moment
diagnostics. It supplies no physical K_CMB, component-separation or null model.
Native LOS and observer-grid projections are compared as measured quantities;
their different angular/source discretizations are retained in the report.
"""
from __future__ import annotations

import json
import math
import numpy as np

from scripts.r150.native_io import screens, sample_geometry
from scripts.r150.projection import ObserverProjector, harmonic_rms
from htt.obsstat.spectral_observables import (
    screen_stokes, matrix_bolometric_temperature, native_bolometric_sky,
    moment_temperatures, lorentz_direction,
)


def _weighted(values, weights):
    x = np.asarray(values, float)
    w = np.asarray(weights, float)
    if x.shape != w.shape or not np.isfinite(x).all():
        raise ValueError("expected one finite scalar per angular sample")
    mean = float(np.dot(w, x) / w.sum())
    return {
        "mean": mean, "min": float(x.min()), "max": float(x.max()),
        "rms": float(np.sqrt(np.dot(w, x*x) / w.sum())),
        "std": float(np.sqrt(np.dot(w, (x-mean)**2) / w.sum())),
    }


def _residual(actual, expected):
    a, b = np.asarray(actual), np.asarray(expected)
    if a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("residual arguments must have matching finite shapes")
    d = a-b
    norm = float(np.linalg.norm(b))
    return {
        "max_abs": float(np.max(np.abs(d), initial=0.)),
        "l2": float(np.linalg.norm(d)),
        "relative_l2": float(np.linalg.norm(d)/norm) if norm > 0 else None,
    }


def _matrix(stokes, identity_shift=False):
    x = np.asarray(stokes, float)
    i, q, u = x.T
    if identity_shift:
        i = i+1
    m = np.empty((len(x), 2, 2))
    m[:, 0, 0] = i+q
    m[:, 1, 1] = i-q
    m[:, 0, 1] = m[:, 1, 0] = u
    return m


def _mode_comparison(a, b):
    delta = a-b
    aa, bb, dd = a[4:], b[4:], delta[4:]
    norm = float(np.linalg.norm(bb))
    bnorm = np.linalg.norm(bb, axis=0)
    dnorm = np.linalg.norm(dd, axis=0)
    return {
        "ell_min": 2, "ell_max": 8,
        "first_channel_rms": harmonic_rms(a).tolist(),
        "second_channel_rms": harmonic_rms(b).tolist(),
        "difference_channel_rms": harmonic_rms(delta).tolist(),
        "difference_joint_rms": float(np.linalg.norm(dd)/np.sqrt(4*np.pi)),
        "difference_relative_joint": float(np.linalg.norm(dd)/norm) if norm > 0 else None,
        "difference_relative_channels": [float(v/d) if d > 0 else None for v, d in zip(dnorm, bnorm)],
        "max_abs_coefficient_difference": float(np.max(abs(dd))),
    }


def _byell(alm):
    return np.array([np.sqrt(np.sum(abs(alm[ell*ell:(ell+1)**2])**2, axis=0)/(4*np.pi))
                     for ell in range(2, 9)])


def _native_report(native):
    keys = [k for k in native if k.startswith("spectral_")]
    keys += [k for k in ("observer_frame", "observer_beta_used", "duration",
                         "steps", "route", "lie_type_initial", "lie_type_final") if k in native]
    out = {}
    for key in keys:
        value = native[key]
        if isinstance(value, np.generic):
            value = value.item()
        if isinstance(value, np.ndarray):
            value = value.tolist()
        out[key] = value
    return out


def analyze_observer(arrays, native):
    """Return a JSON-safe summary and a fixed-schema dictionary of arrays.

    `arrays` is the result of native_io.read_native and `native` its run.txt
    metadata. The expected harmonic layout is signed all-m ell=0..8, T/E/B.
    The exact same host quadrature and projector are used for old and matrix
    fields. Matrix T,Q,U share one monopole normalization, including Q and U.
    """
    for key in ("normal", "observer", "history", "diagnostics", "alm", "cl"):
        if key not in arrays:
            raise ValueError(f"missing native array {key}")
    if native.get("observer_frame") != "host":
        raise ValueError("this analysis expects the declared host-observer frame")
    beta = native.get("observer_beta_used")
    if isinstance(beta, str):
        try:
            beta = json.loads(beta)
        except (TypeError, ValueError) as exc:
            raise ValueError("observer_beta_used must encode three numeric components") from exc
    beta = np.asarray(beta, float)
    if beta.shape != (3,) or not np.isfinite(beta).all():
        raise ValueError("observer_beta_used must have three finite components")

    normal, observer = arrays["normal"], arrays["observer"]
    if len(normal) != len(observer):
        raise ValueError("normal and observer tables must preserve paired rays")
    normal_n, normal_w = sample_geometry(normal)
    n, w = sample_geometry(observer)
    los_alm = np.asarray(arrays["alm"], complex)
    if los_alm.shape != (81, 3) or not np.isfinite(los_alm).all():
        raise ValueError("native LOS requires finite signed all-m ell=0..8 T/E/B")
    diagnostics = arrays["diagnostics"]
    history = arrays["history"]
    if len(diagnostics) == 0 or len(history) == 0:
        raise ValueError("empty native time histories")

    stokes = screen_stokes(screens(observer, "B4"), n)
    ibar = float(np.dot(w, stokes[:, 0]) / w.sum())
    if not math.isfinite(ibar) or ibar <= 0:
        raise ValueError("nonpositive observer mean B4")
    old_tqu = native_bolometric_sky(stokes, w)
    normalized_stokes = stokes / ibar
    theta = matrix_bolometric_temperature(normalized_stokes)
    # Evaluate the common monopole as 1+<theta_I>. The algebraic expression
    # <1+theta_I> is equivalent, but summing the O(1) background and then
    # subtracting it loses precision for an almost isotropic sky.
    mean_theta = float(np.dot(w, theta[:, 0]) / w.sum())
    t0 = 1 + mean_theta
    if not math.isfinite(t0) or t0 <= 0:
        raise ValueError("nonpositive matrix temperature monopole")
    matrix_tqu = theta / t0
    matrix_tqu[:, 0] = (theta[:, 0]-mean_theta)/t0

    # Independent matrix multiplication reconstructs the input fourth moment;
    # this evaluates the algebraic representation, not a spectral closure.
    a_matrix = _matrix(normalized_stokes)
    root_matrix = _matrix(theta, identity_shift=True)
    square = root_matrix @ root_matrix
    reconstructed = square @ square
    renormalized_root = _matrix(matrix_tqu, identity_shift=True)
    renormalized_square = renormalized_root @ renormalized_root
    renormalized_fourth = renormalized_square @ renormalized_square

    projector = ObserverProjector(n, w, lmax=8)
    native_alm, matrix_alm = projector.project(np.stack((old_tqu, matrix_tqu)))
    difference_alm = matrix_alm-native_alm
    moment = moment_temperatures(observer["b3"], observer["b4"], observer["m0"])
    normal_moment = moment_temperatures(normal["b3"], normal["b4"], normal["m0"])

    predicted_e, doppler, solid_angle_ratio = lorentz_direction(-normal_n, beta)
    expected_w = normal_w * solid_angle_ratio
    ln_d = np.log(doppler)
    direction_residual = -n-predicted_e
    weight_residual = w-expected_w
    y_residual = moment["y_log"]-normal_moment["y_log"]
    variance_residual = observer["variance"]-normal["variance"]
    lorentz = {
        "beta": beta.tolist(),
        "beta_norm": float(np.linalg.norm(beta)),
        "doppler_min": float(doppler.min()), "doppler_max": float(doppler.max()),
        "propagation_direction": _residual(-n, predicted_e),
        "solid_angle_weights": _residual(w, expected_w),
        "B3_scalar": _residual(observer["b3"], normal["b3"] * doppler**3),
        "B4_scalar": _residual(observer["b4"], normal["b4"] * doppler**4),
        "M0_scalar": _residual(observer["m0"], normal["m0"]),
        "mean_log_temperature_shift": _residual(observer["mean_log_t"], normal["mean_log_t"] + ln_d),
        "variance_invariance": _residual(observer["variance"], normal["variance"]),
        "y_log_invariance": _residual(moment["y_log"], normal_moment["y_log"]),
        "scope": "paired-ray finite Lorentz transformation; raw residuals without admission threshold",
    }

    history_fields = ("mean_variance", "min_variance", "max_variance", "mean_y_m",
                      "min_y_m", "max_m0_defect", "min_primary_eigenvalue",
                      "min_log_gram_eigenvalue")
    history_ranges = {key: {"initial": float(history[key][0]), "final": float(history[key][-1]),
                            "min": float(np.min(history[key])), "max": float(np.max(history[key]))}
                      for key in history_fields if key in history.dtype.names}
    diagnostics_ranges = {key: {"min": float(np.min(diagnostics[key])),
                                "max": float(np.max(diagnostics[key])),
                                "max_abs": float(np.max(np.abs(diagnostics[key])))}
                          for key in ("gauss", "jacobi_norm", "min_screen_eigenvalue",
                                      "max_screen_leak", "collision_energy_defect")
                          if key in diagnostics.dtype.names}
    if all(key in diagnostics.dtype.names for key in ("codazzi_x", "codazzi_y", "codazzi_z")):
        codazzi = np.sqrt(sum(diagnostics[key]**2 for key in ("codazzi_x", "codazzi_y", "codazzi_z")))
        diagnostics_ranges["codazzi_norm_max"] = float(codazzi.max())
    necessary = {
        "history_ranges": history_ranges,
        "observer_min_primary_eigenvalue": float(observer["min_primary_eigenvalue"].min()),
        "observer_min_log_gram_eigenvalue": float(observer["min_log_gram_eigenvalue"].min()),
        "observer_variance_negative_count": int(np.count_nonzero(observer["variance"] < 0)),
        "observer_y_log_negative_count": int(np.count_nonzero(moment["y_log"] < 0)),
        "scope": "sampled necessary moment diagnostics; signed values retained without clipping",
    }
    summary = {
        "schema": "htt.r150.observer_analysis.v1",
        "scope": "dimensionless bolometric host-observer fields and cold spectral moments on accepted native history",
        "units": "dimensionless; physical K_CMB needs a declared spectrum, temperature and instrument response",
        "sample_count": len(observer),
        "eta_end": float(diagnostics["eta"][-1]),
        "proper_depth_end": float(diagnostics["proper_depth"][-1]),
        "solid_angle": {"normal_sum": float(normal_w.sum()), "observer_sum": float(w.sum()),
                         "normal_minus_4pi": float(normal_w.sum()-4*np.pi),
                         "observer_minus_4pi": float(w.sum()-4*np.pi)},
        "normalization": {
            "Ibar_centered_B4": ibar,
            "matrix_t0_in_Ibar_quarter_power_units": t0,
            "matrix_monopole_in_centered_temperature_units": float(ibar**0.25*t0),
            "native_scalar_monopole_in_centered_temperature_units": float(np.dot(w, stokes[:, 0]**0.25)/w.sum()),
            "native_temperature_mean": float(np.dot(w, old_tqu[:, 0])/w.sum()),
            "matrix_temperature_mean": float(np.dot(w, matrix_tqu[:, 0])/w.sum()),
            "matrix_common_rescaling": "[(1+theta_I)/t0-1,theta_Q/t0,theta_U/t0]",
        },
        "matrix_reconstruction": {
            "before_monopole_rescaling": _residual(reconstructed, a_matrix),
            "after_common_monopole_rescaling": _residual(renormalized_fourth, a_matrix/t0**4),
        },
        "harmonics": {
            "matrix_minus_native_bolometric": _mode_comparison(matrix_alm, native_alm),
            "observer_grid_native_minus_native_LOS": _mode_comparison(native_alm, los_alm),
            "matrix_minus_native_LOS": _mode_comparison(matrix_alm, los_alm),
            "LOS_comparison_scope": "independent spectral-B4 observer-grid projection versus bolometric backward-characteristic native LOS; angular and source-replay differences included",
        },
        "observer_moments": {key: _weighted(value, w) for key, value in moment.items()},
        "normal_moments": {key: _weighted(value, normal_w) for key, value in normal_moment.items()},
        "observer_variance": _weighted(observer["variance"], w),
        "observer_mean_log_temperature": _weighted(observer["mean_log_t"], w),
        "observer_M0": _weighted(observer["m0"], w),
        "moment_definition_residuals": {
            "y_log_vs_native_y_m": _residual(moment["y_log"], observer["y_m"]),
            "screen_trace_vs_native_B4": _residual(stokes[:, 0], observer["b4"]),
        },
        "moment_necessary_diagnostics": necessary,
        "lorentz": lorentz,
        "geometry_diagnostics": diagnostics_ranges,
        "native_report": _native_report(native),
    }
    fields = {
        "observer_outward": n, "observer_weights": w,
        "normal_outward": normal_n, "normal_weights": normal_w,
        "B4_stokes": stokes, "B4_normalized_stokes": normalized_stokes,
        "matrix_theta_before_monopole": theta,
        "native_tqu": old_tqu, "matrix_tqu": matrix_tqu,
        "difference_tqu": matrix_tqu-old_tqu,
        "native_alm": native_alm, "matrix_alm": matrix_alm,
        "difference_alm": difference_alm, "los_alm": los_alm,
        "ell": np.arange(2, 9),
        "native_byell_rms": _byell(native_alm),
        "matrix_byell_rms": _byell(matrix_alm),
        "difference_byell_rms": _byell(difference_alm),
        "number_temperature": moment["number_temperature"],
        "energy_temperature": moment["energy_temperature"],
        "y_log": moment["y_log"], "y_energy": moment["y_energy"],
        "variance": observer["variance"], "mean_log_temperature": observer["mean_log_t"],
        "m0": observer["m0"], "normal_y_log": normal_moment["y_log"],
        "normal_variance": normal["variance"], "doppler": doppler,
        "lorentz_direction_residual": direction_residual,
        "lorentz_weight_residual": weight_residual,
        "lorentz_y_log_residual": y_residual,
        "lorentz_variance_residual": variance_residual,
    }
    # Catch non-serializable/nonfinite reports before they enter a run receipt.
    json.dumps(summary, allow_nan=False)
    return summary, fields
