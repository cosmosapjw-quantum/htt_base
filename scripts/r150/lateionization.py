"""HTT-owned, endpoint-preserving low-z ionization sensitivity scenarios.

The inherited REC/REI rows are copied bit for bit. The appended rows are
explicit conditional electron-completion laws, not new producer predictions.
All arrays use eta=log(a/a_emit) and electrons per hydrogen nucleus.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from types import MappingProxyType
from typing import Mapping

import numpy as np


C_SIGMA_T_M3_S = 1.994356946945426e-20


@dataclass(frozen=True)
class TailSpec:
    name: str
    z_mid: float | None
    width: float | None


TAILS = MappingProxyType({
    "hold": TailSpec("hold", None, None),
    "he25": TailSpec("he25", 2.5, 0.3),
    "he30": TailSpec("he30", 3.0, 0.3),
    "he35": TailSpec("he35", 3.5, 0.3),
})


def _positive(value, name):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be a finite positive number")
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return value


def electron_ceiling(helium_mass_fraction=0.2454):
    """1+2 n_He/n_H for fully ionized hydrogen and helium."""
    y = float(helium_mass_fraction)
    if not math.isfinite(y) or not 0 <= y < 1:
        raise ValueError("helium mass fraction must satisfy 0 <= Yp < 1")
    return 1 + y / (2 * (1 - y))


def _spec(tail):
    if not isinstance(tail, str) or tail not in TAILS:
        raise ValueError(f"tail must be one of {tuple(TAILS)}")
    return TAILS[tail]


def _source_array(table, xmax):
    x = np.asarray(table)
    if x.dtype != np.dtype(np.float64):
        raise ValueError("source table must have native float64 dtype for byte preservation")
    if x.ndim != 2 or x.shape[1] != 2 or len(x) < 2:
        raise ValueError("source table must be an N by 2 array, N >= 2")
    if not np.isfinite(x).all():
        raise ValueError("source table must be finite")
    if x[0, 0] != 0 or not np.all(np.diff(x[:, 0]) > 0):
        raise ValueError("source eta must start at zero and increase strictly")
    if np.any(x[:, 1] < 0) or np.any(x[:, 1] > xmax):
        raise ValueError("source electron fraction is outside the H/He count interval")
    return x


def tail_electron_fraction(z, x_e_join, tail, *, z_join=4.0,
                           helium_mass_fraction=0.2454):
    """Evaluate one conditional analytic tail, including exact endpoints.

    The normalized tanh is anchored to the supplied join redshift. No value
    outside [0,z_join] is extrapolated or silently clipped.
    """
    spec = _spec(tail)
    zj = _positive(z_join, "join redshift")
    xmax = electron_ceiling(helium_mass_fraction)
    xj = float(x_e_join)
    if not math.isfinite(xj) or not 0 <= xj <= xmax:
        raise ValueError("join electron fraction is outside the H/He count interval")
    zz = np.asarray(z, dtype=float)
    if not np.isfinite(zz).all() or np.any(zz < 0) or np.any(zz > zj):
        raise ValueError("tail redshifts must be finite and inside [0,z_join]")
    if spec.name == "hold":
        ans = np.full_like(zz, xj)
    else:
        # Named scenarios have fixed, finite widths; no cancellation-prone
        # arbitrary-width extrapolation is offered by this API.
        sj = np.tanh((spec.z_mid - zj) / spec.width)
        s0 = np.tanh(spec.z_mid / spec.width)
        den = s0 - sj
        if not den > 0:
            raise ValueError("completion profile has an unresolved normalization")
        b = (np.tanh((spec.z_mid - zz) / spec.width) - sj) / den
        ans = xj + (xmax - xj) * b
        ans = np.where(zz == zj, xj, ans)
        ans = np.where(zz == 0, xmax, ans)
    return float(ans) if ans.ndim == 0 else ans


def tail_lipschitz_eta(x_e_join, tail, *, z_join=4.0,
                        helium_mass_fraction=0.2454):
    """An analytic upper bound for |d xe/d eta| over the tail."""
    spec = _spec(tail)
    # Reuse domain validation, including the join fraction and helium count.
    tail_electron_fraction([0., z_join], x_e_join, tail, z_join=z_join,
                           helium_mass_fraction=helium_mass_fraction)
    if spec.name == "hold":
        return 0.0
    den = (math.tanh(spec.z_mid / spec.width)
           - math.tanh((spec.z_mid - z_join) / spec.width)) / 2
    return ((electron_ceiling(helium_mass_fraction) - x_e_join)
            * (1 + z_join) / (2 * spec.width * den))


def extend_to_present(table, tail, *, n_tail=256, z_emit=1600.0,
                      z_join=4.0, helium_mass_fraction=0.2454,
                      source_owner="supplied_REC_REI_table"):
    """Append n_tail rows through z=0 and return (array, JSON-safe metadata).

    Every prior float64 bit, including the sign bit of a zero, is preserved.
    The prior endpoint may differ from the nominal eta_join by at most eight
    machine ulps. Its exact value and realized redshift define the tail join.
    """
    spec = _spec(tail)
    ze = _positive(z_emit, "emission redshift")
    zj = _positive(z_join, "join redshift")
    if ze <= zj:
        raise ValueError("emission redshift must exceed join redshift")
    if isinstance(n_tail, (bool, np.bool_)) or not isinstance(n_tail, (int, np.integer)) or n_tail < 2:
        raise ValueError("n_tail must be an integer >= 2")
    if not isinstance(source_owner, str) or not source_owner.strip():
        raise ValueError("source_owner must be nonempty")
    xmax = electron_ceiling(helium_mass_fraction)
    src = _source_array(table, xmax)
    eta_join = float(src[-1, 0])
    nominal_join = math.log((1 + ze) / (1 + zj))
    if abs(eta_join - nominal_join) > 8 * np.spacing(nominal_join):
        raise ValueError("source endpoint does not match the declared join redshift")
    eta_end = math.log1p(ze)
    realized_join = math.expm1(eta_end - eta_join)
    extra_eta = np.linspace(eta_join, eta_end, int(n_tail) + 1)[1:]
    extra_eta[-1] = eta_end
    zz = np.expm1(eta_end - extra_eta)
    xx = tail_electron_fraction(zz, float(src[-1, 1]), tail,
                               z_join=realized_join,
                               helium_mass_fraction=helium_mass_fraction)
    extended = np.concatenate((src.copy(), np.column_stack((extra_eta, xx))))
    if not np.array_equal(extended[:len(src)].view(np.uint64), src.view(np.uint64)):
        raise RuntimeError("source byte preservation failed")
    max_interval = float(np.max(np.diff(np.r_[eta_join, extra_eta])))
    lip = tail_lipschitz_eta(float(src[-1, 1]), tail,
                             z_join=realized_join,
                             helium_mass_fraction=helium_mass_fraction)
    metadata = {
        "schema": "htt.r150.late_ionization.v1",
        "tail": asdict(spec),
        "source_owner": source_owner,
        "tail_owner": "htt_base_conditional_lowz_electron_completion",
        "source_rows": len(src),
        "source_array_sha256": sha256(np.ascontiguousarray(src).tobytes()).hexdigest(),
        "source_identity_kind": "native_float64_array_bytes_not_source_file_bytes",
        "source_rows_bitwise_preserved": True,
        "tail_rows_added": int(n_tail),
        "z_emit": ze,
        "z_join_nominal": zj,
        "z_join_realized": realized_join,
        "eta_join": eta_join,
        "eta_end": eta_end,
        "helium_mass_fraction": float(helium_mass_fraction),
        "x_e_join": float(src[-1, 1]),
        "x_e_end": float(extended[-1, 1]),
        "x_e_ceiling": xmax,
        "max_tail_delta_eta": max_interval,
        "tail_lipschitz_eta_bound": lip,
        "linear_interpolation_sup_bound_exact_real": lip * max_interval / 2,
        "scope": "conditional low-z source intervention; earlier donor rows unchanged",
    }
    return extended, metadata


def _anchors(anchors: Mapping, z_emit):
    ze = _positive(z_emit, "emission redshift")
    he = _positive(anchors["h_emit_s"], "H_emit [s^-1]")
    omegas = np.array([anchors[k] for k in
                      ("omega_radiation_emit", "omega_matter_emit", "omega_lambda_emit")], float)
    if not np.isfinite(omegas).all() or np.any(omegas < 0):
        raise ValueError("reference density fractions must be finite and nonnegative")
    if abs(float(omegas.sum()) - 1) > 1e-12:
        raise ValueError("flat reference emission density fractions must sum to one")
    if "z_emit" in anchors and float(anchors["z_emit"]) != ze:
        raise ValueError("reference anchor and declared emission redshift disagree")
    if "n_h0_m3" in anchors:
        n0 = _positive(anchors["n_h0_m3"], "n_H0 [m^-3]")
        if "n_h_emit_m3" in anchors:
            ne = _positive(anchors["n_h_emit_m3"], "n_H_emit [m^-3]")
            if not math.isclose(ne, n0 * (1 + ze)**3, rel_tol=2e-13, abs_tol=0.):
                raise ValueError("reference hydrogen-density anchors disagree")
    else:
        n0 = _positive(anchors["n_h_emit_m3"], "n_H_emit [m^-3]") / (1 + ze)**3
    return ze, he, n0, omegas


def _quad(func, lo, hi, *, epsabs, epsrel, points=None):
    from scipy.integrate import quad
    epsabs = _positive(epsabs, "quadrature epsabs")
    epsrel = _positive(epsrel, "quadrature epsrel")
    points = [] if points is None else list(points)
    ans = quad(func, lo, hi, epsabs=epsabs, epsrel=epsrel,
               points=points, limit=max(100, len(points) + 50), full_output=1)
    if len(ans) != 3:
        raise ArithmeticError(f"reference quadrature did not converge: {ans[3]}")
    value, error, info = ans
    if not math.isfinite(value) or not math.isfinite(error) or value < 0:
        raise ArithmeticError("invalid reference optical depth")
    return float(value), float(error), int(info["neval"])


def reference_tail_depth(anchors, x_e_join, tail, *, z_emit=1600.0,
                          z_join=4.0, helium_mass_fraction=0.2454,
                          c_sigma_t=C_SIGMA_T_M3_S,
                          epsabs=1e-12, epsrel=1e-11):
    """Independent adaptive-z integral of the analytic conditional tail.

    Returned quadrature error is the numerical integrator's estimate, not a
    rigorous error bound or uncertainty of the astrophysical source law.
    """
    ze, he, n0, (orad, omat, olam) = _anchors(anchors, z_emit)
    cs = _positive(c_sigma_t, "c sigma_T [m^3 s^-1]")
    zj = _positive(z_join, "join redshift")
    if zj >= ze:
        raise ValueError("join redshift must lie below emission redshift")
    tail_electron_fraction([0., zj], x_e_join, tail, z_join=zj,
                           helium_mass_fraction=helium_mass_fraction)

    def weight(z):
        r = (1 + z) / (1 + ze)
        h = he * math.sqrt(orad * r**4 + omat * r**3 + olam)
        return cs * n0 * (1 + z)**2 / h

    val, err, calls = _quad(
        lambda z: weight(z) * tail_electron_fraction(
            z, x_e_join, tail, z_join=zj,
            helium_mass_fraction=helium_mass_fraction),
        0., zj, epsabs=epsabs, epsrel=epsrel)
    unit, unit_err, _ = _quad(weight, 0., zj, epsabs=epsabs, epsrel=epsrel)
    xmax = electron_ceiling(helium_mass_fraction)
    return {
        "tau": val,
        "quad_abs_error_estimate": err,
        "quad_evaluations": calls,
        "unit_electron_depth": unit,
        "unit_quad_abs_error_estimate": unit_err,
        "monotone_lower_depth": float(x_e_join) * unit,
        "monotone_upper_depth": xmax * unit,
        "c_sigma_T_m3_s": cs,
        "scope": "flat reference-H proper-time depth of analytic conditional tail",
    }


def reference_table_depth(table, anchors, *, eta_min=None, eta_max=None,
                           z_emit=1600.0, helium_mass_fraction=0.2454,
                           c_sigma_t=C_SIGMA_T_M3_S,
                           epsabs=1e-12, epsrel=1e-11):
    """Independent adaptive-eta integral of the actual linear-in-eta table.

    Each knot is an integration breakpoint. This tests the appended numerical
    table independently of the analytic-z tail integral.
    """
    src = _source_array(table, electron_ceiling(helium_mass_fraction))
    ze, he, n0, (orad, omat, olam) = _anchors(anchors, z_emit)
    cs = _positive(c_sigma_t, "c sigma_T [m^3 s^-1]")
    lo = float(src[0, 0] if eta_min is None else eta_min)
    hi = float(src[-1, 0] if eta_max is None else eta_max)
    if not math.isfinite(lo) or not math.isfinite(hi) or not src[0, 0] <= lo < hi <= src[-1, 0]:
        raise ValueError("integration interval must lie strictly inside table coverage")
    if hi > math.log1p(ze) + 8 * np.spacing(math.log1p(ze)):
        raise ValueError("reference integration does not extend to negative redshift")
    ne = n0 * (1 + ze)**3

    def integrand(eta):
        h = he * math.sqrt(orad * math.exp(-4 * eta)
                          + omat * math.exp(-3 * eta) + olam)
        return cs * ne * math.exp(-3 * eta) * np.interp(eta, src[:, 0], src[:, 1]) / h

    points = src[(src[:, 0] > lo) & (src[:, 0] < hi), 0]
    val, err, calls = _quad(integrand, lo, hi, epsabs=epsabs,
                            epsrel=epsrel, points=points)
    return {
        "tau": val,
        "quad_abs_error_estimate": err,
        "quad_evaluations": calls,
        "eta_min": lo,
        "eta_max": hi,
        "scope": "flat reference-H proper-time depth of actual linear-in-eta table",
    }
