"""R151 native M0..M6 application to physical polarized frequency observables.

No mixture-grid correction, clipping, fitted observer/source history, or
observational likelihood is introduced. Native signed moments and their
necessary screen-Hankel diagnostics accompany every spectral reconstruction.
"""
from __future__ import annotations

import json
import math
import numpy as np

try:
    from htt.obsstat.spectral_moments import center_moments, planck_derivatives, spectral_residual_orders
except ImportError:
    from spectral_moments import center_moments, planck_derivatives, spectral_residual_orders
try:
    from scripts.r150.projection import ObserverProjector, harmonic_rms
except ImportError:
    from projection import ObserverProjector, harmonic_rms
try:
    from htt.obsstat.spectral_observables import screen_stokes, lorentz_direction
except ImportError:
    from spectral_observables import screen_stokes, lorentz_direction
try:
    from .bandpasses import H_PLANCK, K_BOLTZMANN, HFI_CHANNELS, integrate_bandpass
except ImportError:
    from bandpasses import H_PLANCK, K_BOLTZMANN, HFI_CHANNELS, integrate_bandpass

ORDERS = (2, 4, 6)
FREQUENCIES_GHZ = np.array([30., 70., 100., 143., 217., 353., 545., 857.])
PAIRS = ((0, 0, "xx"), (1, 1, "yy"), (2, 2, "zz"),
         (0, 1, "xy"), (0, 2, "xz"), (1, 2, "yz"))


def _geometry(table):
    required = ["e_x", "e_y", "e_z", "weight"]
    if table.dtype.names is None or any(k not in table.dtype.names for k in required) or len(table) == 0:
        raise ValueError("nonempty structured native direction and weight table required")
    n = -np.column_stack([table["e_"+k] for k in "xyz"])
    w = np.asarray(table["weight"], float)
    if not np.isfinite(n).all() or not np.isfinite(w).all() or np.any(w <= 0) or np.max(abs(np.linalg.norm(n, axis=1)-1)) > 1e-10:
        raise ValueError("finite outward unit directions and positive native solid angles required")
    return n, w


def _screen(table, carrier):
    fields = [carrier+"_"+label for _, _, label in PAIRS]
    if any(k not in table.dtype.names for k in fields):
        raise ValueError(f"missing native {carrier} screen columns")
    result = np.zeros((len(table), 3, 3))
    for i, j, label in PAIRS:
        result[:, i, j] = result[:, j, i] = table[carrier+"_"+label]
    if not np.isfinite(result).all():
        raise ValueError(f"nonfinite native {carrier} screen")
    return result


def _screen_moments(table, outward):
    full = np.stack([_screen(table, f"M{k}") for k in range(7)])
    stokes = np.stack([screen_stokes(m, outward) for m in full])
    if np.any(stokes[0, :, 0] <= 0):
        raise ValueError("positive M0 intensity required for per-ray intensity centering")
    return full, stokes


def _center_screens(screens, center):
    wide = np.asarray(screens, np.longdouble)
    delta = -np.asarray(center, np.longdouble)[:, None, None]
    result = np.empty_like(wide)
    for order in range(len(screens)):
        value = wide[0].copy()
        for k in range(1, order+1):
            value = value*delta+math.comb(order, k)*wide[k]
        result[order] = value
    result = np.asarray(result, float)
    if not np.isfinite(result).all():
        raise ValueError("centered full screen moments overflow")
    return result


def screen_hankel_diagnostics(screens, outward, *, scale=None):
    """Return all eight eigenvalues of the full degree-three 2D block Hankel.

    H[(i,a),(j,b)] = M[i+j,a,b], i,j=0..3, a,b=0..1. For a positive
    matrix-valued temperature measure H must be positive semidefinite. Finite
    sampled PSD is a necessary condition, not a positive-measure certificate.
    A supplied positive scale is a congruence diag(1,s^-1,s^-2,s^-3), not a
    modification of the moments. Signed eigenvalues are returned unchanged.
    """
    m = np.asarray(screens, float)
    n = np.asarray(outward, float)
    if m.shape != (7, len(n), 3, 3) or not np.isfinite(m).all():
        raise ValueError("seven finite full screen moments required")
    phi = np.arctan2(n[:, 1], n[:, 0])
    az = np.column_stack((-np.sin(phi), np.cos(phi), np.zeros(len(n))))
    mer = np.cross(az, n)
    basis = np.stack((mer, az), axis=-1)
    reduced = np.einsum("nia,knij,njb->knab", basis, m, basis)
    if scale is not None:
        scale = np.asarray(scale, float)
        if scale.shape != (len(n),) or not np.isfinite(scale).all() or np.any(scale <= 0):
            raise ValueError("one positive finite dimensionless congruence scale per ray required")
        reduced = reduced / scale[None, :, None, None]**np.arange(7)[:, None, None, None]
    hankel = np.empty((len(n), 8, 8))
    for i in range(4):
        for j in range(4):
            hankel[:, 2*i:2*i+2, 2*j:2*j+2] = reduced[i+j]
    eigenvalues = np.linalg.eigvalsh(hankel)
    if not np.isfinite(eigenvalues).all():
        raise ValueError("nonfinite block-Hankel spectrum")
    return eigenvalues


def _weighted(values, weights):
    x = np.asarray(values, float)
    w = np.asarray(weights, float)
    if x.shape[0] != len(w) or not np.isfinite(x).all():
        raise ValueError("one finite field row per angular sample required")
    wn = w/w.sum()
    mean = np.tensordot(wn, x, axes=(0, 0))
    return {"mean": np.asarray(mean).tolist(), "min": np.min(x, axis=0).tolist(),
            "max": np.max(x, axis=0).tolist(),
            "rms": np.sqrt(np.tensordot(wn, x*x, axes=(0, 0))).tolist(),
            "std": np.sqrt(np.tensordot(wn, (x-mean)**2, axes=(0, 0))).tolist()}


def _residual(actual, expected, weights=None):
    a, b = np.asarray(actual), np.asarray(expected)
    if a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("matching finite residual fields required")
    delta = a-b
    out = {"max_abs": float(np.max(abs(delta), initial=0)), "l2": float(np.linalg.norm(delta))}
    denominator = float(np.linalg.norm(b))
    out["relative_l2"] = float(np.linalg.norm(delta)/denominator) if denominator else None
    if weights is not None:
        wn = np.asarray(weights, float)/np.sum(weights)
        out["weighted_residual"] = _weighted(delta, weights)
        numerator = float(np.sum(wn*np.sum(delta*delta, axis=-1)))
        reference = float(np.sum(wn*np.sum(b*b, axis=-1)))
        out["relative_joint_rms"] = math.sqrt(numerator/reference) if reference > 0 else None
    return out


def _ranges(table):
    if table.dtype.names is None or len(table) == 0:
        raise ValueError("nonempty structured native history required")
    result = {}
    for key in table.dtype.names:
        value = np.asarray(table[key], float)
        if not np.isfinite(value).all():
            raise ValueError(f"nonfinite native history field {key}")
        result[key] = {"initial": float(value[0]), "final": float(value[-1]),
                       "min": float(value.min()), "max": float(value.max())}
    return result


def _reference_temperature(job):
    required = ("T_reference_K", "T_emit_K", "eta_end")
    if any(k not in job for k in required):
        raise ValueError("job must explicitly provide T_reference_K, T_emit_K and eta_end")
    tref, temit, eta = (float(job[k]) for k in required)
    if not np.isfinite([tref, temit, eta]).all() or min(tref, temit) <= 0:
        raise ValueError("finite clock and positive reference/emission temperatures required")
    expected = temit*math.exp(-eta)
    if not math.isclose(tref, expected, rel_tol=5e-13, abs_tol=0):
        raise ValueError("T_reference_K conflicts with T_emit_K*exp(-eta_end)")
    return tref


def _array_metadata(metadata):
    result = {}
    for key, value in metadata.items():
        if isinstance(value, np.ndarray):
            value = value.tolist()
        elif isinstance(value, np.generic):
            value = value.item()
        if isinstance(value, (str, int, float, bool, list, dict)) or value is None:
            result[key] = value
    return result


def analyze(arrays, native, job, bandpasses=None):
    """Return a JSON-safe summary and arrays for one native R151 endpoint.

    All frequency fields retain their physical monopole and dipole. Statistics
    use weights/sum(weights); harmonic coefficients use the original supplied
    solid angles and signed all-m ell<=8. Only the declared harmonic route is
    projected. In particular a 4x8 ray run remains a coarse ray-field result.
    """
    for key in ("normal", "observer", "history", "diagnostics"):
        if key not in arrays:
            raise ValueError(f"missing native array {key}")
    if native.get("observer_frame") != "host" or str(native.get("log_moment_order")) != "6":
        raise ValueError("declared host observer and native log_moment_order=6 required")
    route = native.get("spectral_route")
    if route not in ("harmonic", "rays") or job.get("spectral_route", route) != route:
        raise ValueError("matching declared harmonic/rays native and job routes required")
    tref = _reference_temperature(job)
    observer, normal = arrays["observer"], arrays["normal"]
    if len(observer) != len(normal):
        raise ValueError("normal and observer outputs must preserve paired rays")
    outward, weights = _geometry(observer)
    normal_outward, normal_weights = _geometry(normal)
    full, moments = _screen_moments(observer, outward)
    normal_full, normal_moments = _screen_moments(normal, normal_outward)
    center, central = center_moments(moments, center="intensity")
    normal_center, normal_central = center_moments(normal_moments, center="intensity")
    central_full = _center_screens(full, center)
    raw_eigen = screen_hankel_diagnostics(full, outward)
    centered_eigen = screen_hankel_diagnostics(central_full, outward)
    # A positive, dimensionless scale from even intensity moments. abs here
    # chooses a conditioning scale only; signed original moments/eigenvalues
    # remain recorded and are never repaired or regularized.
    width = np.max(np.stack([np.abs(central[k, :, 0]/central[0, :, 0])**(1/k)
                             for k in (2, 4, 6)]), axis=0)
    width[width == 0] = 1.0
    scaled_eigen = screen_hankel_diagnostics(central_full, outward, scale=width)
    derived = {
        "outward": outward, "angular_weights": weights,
        "moments_IQU": moments, "moments_screen": full,
        "center_log_temperature": center,
        "centered_moments_IQU": central, "centered_moments_screen": central_full,
        "normal_outward": normal_outward, "normal_angular_weights": normal_weights,
        "normal_moments_IQU": normal_moments, "normal_center_log_temperature": normal_center,
        "normal_centered_moments_IQU": normal_central,
        "hankel_raw_eigenvalues": raw_eigen, "hankel_centered_eigenvalues": centered_eigen,
        "hankel_centered_scaled_eigenvalues": scaled_eigen, "hankel_centered_scale": width,
        "frequencies_GHz": FREQUENCIES_GHZ.copy(),
    }
    summary = {
        "schema": "htt.r151.native_moment_application.1", "job": _array_metadata(job),
        "native_metadata": _array_metadata(native), "observer_frame": "host",
        "T_reference_K": tref, "orders": list(ORDERS), "frequencies_GHz": FREQUENCIES_GHZ.tolist(),
        "spectral_route": route, "rays": len(outward),
        "solid_angle_sum": float(weights.sum()),
        "statistics_weights": "native solid angles divided by their sum for ray statistics only",
        "spectral_units": "K_CMB calibrated at the explicit T_reference_K",
        "physical_scope": "cold Thomson polarized temperature mixing in the supplied finite native trajectory",
        "remainder_status": "order differences and independent Mellin closure are diagnostics, not full Planck-spectrum error bounds",
        "history_ranges": _ranges(arrays["history"]),
        "diagnostic_ranges": _ranges(arrays["diagnostics"]),
        "spectra": {representation: {} for representation in ("raw", "centered")},
        "truncation": {}, "mellin_closure": {}, "hfi_responses": {},
    }
    summary["moment_diagnostics"] = {
        "intensity_center": _weighted(center, weights),
        "centered_intensity_moments": {str(k): _weighted(central[k, :, 0], weights) for k in range(7)},
        "M0_I_defect": _weighted(moments[0, :, 0]-1, weights),
        "M0_polarization": _weighted(moments[0, :, 1:], weights),
        "central_C1_polarization": _weighted(central[1, :, 1:], weights),
        "central_even_intensity_negative_counts": {str(k): int(np.count_nonzero(central[k, :, 0] < 0)) for k in (2, 4, 6)},
        "hankel": {name: {"minimum": float(values[:, 0].min()),
                             "negative_minimum_count": int(np.count_nonzero(values[:, 0] < 0)),
                             "minimum_by_ray": _weighted(values[:, 0], weights)}
                   for name, values in (("raw", raw_eigen), ("centered", centered_eigen), ("centered_scaled", scaled_eigen))},
        "hankel_scale": _weighted(width, weights),
        "hankel_scale_definition": "max_k |C_k,I/C_0,I|^(1/k), k=2,4,6; exact-zero width uses1",
        "hankel_scope": "full degree-three 8x8 block matrix on the 2D screen; sampled necessary PSD condition, not proof of a positive measure",
        "signed_values": "all moment and eigenvalue signs retained without clipping",
    }

    beta = native.get("observer_beta_used")
    if isinstance(beta, str):
        beta = json.loads(beta)
    beta = np.asarray(beta, float)
    if beta.shape != (3,) or not np.isfinite(beta).all():
        raise ValueError("explicit finite observer_beta_used required")
    expected_e, doppler, weight_ratio = lorentz_direction(-normal_outward, beta)
    summary["lorentz_trace_checks"] = {
        "beta": beta.tolist(), "direction": _residual(-outward, expected_e),
        "weight": _residual(weights, normal_weights*weight_ratio),
        "intensity_center_shift": _residual(center, normal_center+np.log(doppler)),
        "centered_intensity_invariance": {str(k): _residual(central[k, :, 0], normal_central[k, :, 0]) for k in range(7)},
        "scope": "paired native rays; scalar central moments only, since the polarization dyad transforms",
    }

    # One cached projector services the whole batch, only on the harmonic route.
    projector = ObserverProjector(outward, weights, lmax=8) if route == "harmonic" else None
    summary["projection"] = {
        "performed": projector is not None, "ell_max": 8 if projector is not None else None,
        "mode_layout": "index ell*(ell+1)+m, signed m, T/E/B" if projector is not None else None,
        "weights": "native solid angles without 4pi renormalization",
        "scope": "declared harmonic observer quadrature" if projector is not None else "coarse ray fields only; no all-m coefficients inferred",
    }
    def record(key, values):
        derived[key+"_K_IQU"] = values
        batched = values.ndim == 3
        stats = [_weighted(value, weights) for value in values] if batched else _weighted(values, weights)
        if projector is not None:
            alm = projector.project(values)
            derived[key+"_alm_K_TEB"] = alm
            rms = harmonic_rms(alm)
            if batched:
                for row, value in zip(stats, rms):
                    row["ell2_to_8_rms_K_TEB"] = value.tolist()
            else:
                stats["ell2_to_8_rms_K_TEB"] = rms.tolist()
        return stats

    x = H_PLANCK*(FREQUENCIES_GHZ*1e9)/(K_BOLTZMANN*tref)
    g = planck_derivatives(x, max_order=1)[1]
    if np.any(g <= 0) or not np.isfinite(g).all():
        raise ValueError("monochromatic calibration underflow or nonfinite derivative")
    for representation, choice in (("raw", 0), ("centered", "intensity")):
        residuals = spectral_residual_orders(moments, x, orders=ORDERS, center=choice)
        for order in ORDERS:
            fields = tref*residuals[order]/g[:, None, None]
            if not np.isfinite(fields).all():
                raise ValueError("nonfinite monochromatic calibrated spectrum")
            summary["spectra"][representation][f"order{order}"] = {
                "monochromatic": record(f"monochromatic_{representation}_order{order}", fields), "hfi": {}}

    if bandpasses is not None:
        mapped = {int(key): value for key, value in bandpasses.items()}
        if len(mapped) != len(bandpasses) or set(mapped) != set(HFI_CHANNELS):
            raise ValueError("exact common HFI channels 100,143,217,353 required")
        for channel in HFI_CHANNELS:
            metadata, fields = integrate_bandpass(moments, mapped[channel], tref)
            summary["hfi_responses"][str(channel)] = metadata
            for representation in ("raw", "centered"):
                for order in ORDERS:
                    source_key = f"{representation}_order{order}_K_IQU"
                    summary["spectra"][representation][f"order{order}"]["hfi"][str(channel)] = record(
                        f"hfi{channel}_{representation}_order{order}", fields[source_key])

    # Frequency reconstruction differences retain the signed I,Q,U arrays.
    prefixes = ["monochromatic"] + [f"hfi{c}" for c in HFI_CHANNELS if str(c) in summary["hfi_responses"]]
    for prefix in prefixes:
        differences = {}
        for representation in ("raw", "centered"):
            for high, low in ((4, 2), (6, 4)):
                key = f"{representation}_order{high}_minus_order{low}"
                value = derived[f"{prefix}_{representation}_order{high}_K_IQU"]-derived[f"{prefix}_{representation}_order{low}_K_IQU"]
                differences[key] = record(f"{prefix}_{key}", value)
        for order in ORDERS:
            key = f"centered_minus_raw_order{order}"
            value = derived[f"{prefix}_centered_order{order}_K_IQU"]-derived[f"{prefix}_raw_order{order}_K_IQU"]
            differences[key] = record(f"{prefix}_{key}", value)
        summary["truncation"][prefix] = differences

    # B3/B4 are independently evolved native carriers. These checks compare
    # finite exponential moment reconstructions with those carriers, not with
    # an unprovided exact frequency spectrum.
    for representation, a, selected in (("raw", np.zeros(len(center)), moments), ("centered", center, central)):
        summary["mellin_closure"][representation] = {}
        for order in ORDERS:
            checks = {}
            for p in (3, 4):
                actual = screen_stokes(_screen(observer, f"B{p}"), outward)
                reconstructed = np.exp(p*a)[:, None]*sum((p**k/math.factorial(k))*selected[k] for k in range(order+1))
                checks[f"B{p}"] = _residual(reconstructed, actual, weights)
                derived[f"mellin_B{p}_{representation}_order{order}_IQU"] = reconstructed
                derived[f"mellin_B{p}_{representation}_order{order}_residual_IQU"] = reconstructed-actual
            summary["mellin_closure"][representation][f"order{order}"] = checks
    summary["mellin_closure_scope"] = "comparison with independently evolved B3/B4; dimensionless I,Q,U weighted residuals, not a Planck-spectrum error bound"
    return summary, derived
