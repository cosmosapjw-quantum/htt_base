"""Bounded massive and multi-species collisionless finite-history extension.

Built strictly on top of frozen R177 Lie/constraint code and the RKTE mass-shell
Liouville equations (GENERAL_RKT_MASS_SHELL_LIOUVILLE_20261110.md).

Explicit pre-computation contract
---------------------------------
1. Frame identification: synchronized hypersurface-orthogonal unit normal
   n = c^{-1} d/dt and time-Fermi propagated spatial orthonormal triad
   {e_1, e_2, e_3} (nabla_n e_i = 0, Omega_i = 0) identified across candidate
   histories on a connected nondegenerate proper-time interval I.
2. Comparison time interval: connected interval I containing t_0 with A(t_0)=1,
   dA/dt = A(t) H(t), H in C^0(I), A(t) > 0, and A nonconstant on I (so
   {A(t)^2 : t in I} contains a nonempty open interval (x_-, x_+) in (0, inf)).
3. Supplied operator data (either suffices):
   (O1) Homogeneous scalar test-photon generator (d ln E_gamma/dt, dk/dt) on
        I x S^2; or
   (O2) Homogeneous fixed-mass-shell generator (dE/dt, dk/dt) on
        I x (m c^2, inf) x S^2 for a known rest mass m > 0.
4. Material law and regularity: finite or countable mixture of separately
   collisionless homogeneous Vlasov species of rest masses m_alpha >= 0,
   represented at t_0 in comoving momentum u = A(t) q in R^3 by nonnegative
   Borel measures nu_{0,alpha} with finite total normal energy at t_0:
       sum_alpha integral_{R^3} sqrt(m_alpha^2 c^4 + c^2 |u|^2) d nu_{0,alpha}(u) < inf,
   plus any additional homogeneous sector satisfying D : pi_other(t) = 0 on I
   (e.g., normal-isotropic fluids, Lambda, or homogeneous scalar field phi(t)).

Scope exclusions: does not cover D = 0, constant A(t), interacting/collisional
radiation, polarization/Jacobi maps, or triaxial (d_1 < d_2 < d_3) finite-interval
existence at s = s_*(D).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import solve_ivp

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "htt/src"), str(ROOT / "htt")]

from scripts.r68.fiveview_geometry import E as STF_BASIS, stf_matrix
from scripts.r177 import bianchi_geometry as bg
from scripts.r177 import coasting_history as ch

RKTE_HANDOFF_PATH = Path(
    "/home/cosmosapjw/Dropbox/RKTE_GENERAL_RKT_HARMONIC_HANDOFF_20261110/"
    "GENERAL_RKT_MASS_SHELL_LIOUVILLE_20261110.md"
)
RKTE_HANDOFF_EXPECTED_SHA256 = (
    "5bc7ca09220dd46a50abd11c8ca9c44e234cbb663bb1b767a2ac68e84fd14c4c"
)


def _nonnegative(value, name):
    x = bg._scalar(value, name)
    if x < 0.0:
        raise ValueError(f"{name} must be nonnegative")
    return x


def _momenta(q):
    q = bg._array(q, "q")
    if q.ndim not in (1, 2) or q.shape[-1] != 3 or q.size == 0:
        raise ValueError("momenta q must have shape (3,) or (n, 3)")
    return q


def _positive_energies(E, mass, c):
    arr = bg._array(E, "E")
    if arr.ndim not in (0, 1):
        raise ValueError("E must be scalar or 1D")
    rest = mass * c**2
    if np.any(arr <= rest):
        raise ValueError("sphere-bundle shell requires E > m c^2")
    return arr


def massive_cartesian_drift(geometry, H, sigma, q, mass, *, c=bg.C_SI):
    """Exact all-type dq/dt in a time-Fermi orthonormal normal triad.

    dq/dt = -(H I + sigma) q - (c^2 / E(q)) (|q|^2 a - (a.q) q + q x (N q)),
    E(q) = sqrt(m^2 c^4 + c^2 |q|^2). Smooth through q = 0 when m > 0.
    Uses the full signed geometry.N directly (never pre-subtracting trace(N)).
    """
    if not isinstance(geometry, bg.LieGeometry):
        raise TypeError("geometry must be a LieGeometry")
    H = bg._scalar(H, "H")
    sigma = bg._stf(sigma, "sigma")
    c = bg._positive(c, "c")
    mass = _nonnegative(mass, "mass")
    q = _momenta(q)

    q2 = np.sum(q * q, axis=-1, keepdims=True)
    if mass == 0.0 and np.any(q2 == 0.0):
        raise ValueError("massless null cone excludes q = 0")
    E = np.sqrt((mass * c**2) ** 2 + (c**2) * q2)
    kinematic = -(H * q + q @ sigma)
    a_dot_q = np.sum(q * geometry.a, axis=-1, keepdims=True)
    horizontal = q2 * geometry.a - a_dot_q * q + np.cross(q, q @ geometry.N)
    return kinematic - (c**2 / E) * horizontal


def massive_sphere_stream(geometry, H, sigma, k, E, mass, *, c=bg.C_SI):
    """Return (d ln E/dt, d ln |q|/dt, dk/dt) on a fixed mass shell E > m c^2."""
    if not isinstance(geometry, bg.LieGeometry):
        raise TypeError("geometry must be a LieGeometry")
    k = bg._directions(k)
    H = bg._scalar(H, "H")
    sigma = bg._stf(sigma, "sigma")
    c = bg._positive(c, "c")
    mass = _nonnegative(mass, "mass")
    E_arr = _positive_energies(E, mass, c)
    if k.ndim == 2 and E_arr.ndim == 1 and E_arr.shape[0] != k.shape[0]:
        raise ValueError("E length must match number of directions k")

    ratio = (mass * c**2) / E_arr
    beta = np.sqrt((1.0 - ratio) * (1.0 + ratio))
    beta_col = beta[..., None] if k.ndim == 2 and np.ndim(beta) == 1 else beta

    s_k = k @ sigma
    k_sigma_k = np.sum(k * s_k, axis=-1)
    dlnq_dt = -H - k_sigma_k
    dlnE_dt = (beta**2) * dlnq_dt
    geometric = bg._project(k, geometry.a) + np.cross(k, k @ geometry.N)
    dk_dt = -bg._project(k, s_k) - c * beta_col * geometric
    return dlnE_dt, dlnq_dt, dk_dt


def invert_massive_shell_stream(k, E, dE_dt, V, mass, *, c=bg.C_SI, rtol=1e-11):
    """Recover (H, sigma, a, N0) from fixed-mass-shell data (E, dE/dt, dk/dt).

    Leaves tau = tr(N)/3 in the exact 1D kernel of the scalar generator,
    identical to the massless photon inverse fibre.
    """
    k = bg._directions(k)
    if k.ndim != 2:
        raise ValueError("sampled rays must have shape (n, 3)")
    c = bg._positive(c, "c")
    mass = _nonnegative(mass, "mass")
    rtol = bg._positive(rtol, "rtol")
    E_arr = _positive_energies(E, mass, c)
    if E_arr.ndim == 0:
        E_vec = np.full(len(k), float(E_arr))
    elif E_arr.shape == (len(k),):
        E_vec = E_arr
    else:
        raise ValueError("E must be scalar or shape (n,)")
    dE_vec = bg._array(dE_dt, "dE_dt", (len(k),))
    V = bg._array(V, "V", k.shape)

    ratio = (mass * c**2) / E_vec
    beta2 = (1.0 - ratio) * (1.0 + ratio)
    beta = np.sqrt(beta2)
    dlnq_dt = dE_vec / (E_vec * beta2)

    quadrupole = np.einsum("ni,aij,nj->na", k, STF_BASIS, k)
    radial_design = np.column_stack((np.ones(len(k)), quadrupole))
    fit, _, rank, radial_sv = np.linalg.lstsq(radial_design, -dlnq_dt, rcond=rtol)
    if rank != 6:
        raise ValueError("ray sample fails to span monopole and shear")
    H = float(fit[0])
    sigma = stf_matrix(fit[1:])

    angular_cols = [
        (beta[:, None] * bg._project(k, e)) for e in bg.I3
    ] + [
        (beta[:, None] * np.cross(k, k @ e)) for e in STF_BASIS
    ]
    angular_design = np.column_stack([col.ravel() for col in angular_cols])
    target = (-V - bg._project(k, k @ sigma)) / c
    coeff, _, rank, _ = np.linalg.lstsq(angular_design, target.ravel(), rcond=rtol)
    if rank != 8:
        raise ValueError("ray sample fails to span a and trace-free N0")

    radial_residual = float(np.linalg.norm(radial_design @ fit + dlnq_dt))
    angular_residual = float(c * np.linalg.norm(angular_design @ coeff - target.ravel()))
    speed_norm = float(np.linalg.norm(V))
    if np.linalg.norm(np.sum(k * V, axis=1)) > rtol * max(1.0, speed_norm):
        raise ValueError("sampled angular field must be tangent to S^2")
    angular_scale = speed_norm + math.sqrt(len(k)) * float(np.linalg.norm(sigma))
    radial_roundoff = 32.0 * bg.EPS * (radial_sv[0] / radial_sv[-1]) * float(np.linalg.norm(dlnq_dt))
    if (
        radial_residual > rtol * max(1.0, float(np.linalg.norm(dlnq_dt)))
        or angular_residual > rtol * max(1.0, angular_scale) + radial_roundoff
    ):
        raise ValueError("sampled massive shell data are inconsistent with a homogeneous generator")

    return bg.RecoveredStream(
        H=H,
        sigma=sigma,
        a=coeff[:3],
        N0=stf_matrix(coeff[3:]),
        radial_residual=radial_residual,
        angular_residual=angular_residual,
    )


def necessary_trace_shift(D0):
    """Exact necessary trace shift s_*(D0) = -2 tr(D0^3) / tr(D0^2)."""
    return ch.massless_history_trace(D0)


def orthogonal_ricci_obstruction(D0):
    """Return B_perp(D0) = 2 (D0^2)_STF + s_*(D0) D0.

    On N = (D0 + s_*(D0) I)/A, the tracefree spatial Ricci is
    Ric_STF(N) = (2 (D0^2)_STF + s_*(D0) D0) / A^2 = B_perp(D0) / A^2.
    By construction D0 : B_perp(D0) = 0. B_perp(D0) vanishes iff D0 is LRS
    (has at least two equal eigenvalues) or zero.
    """
    D0 = bg._stf(D0, "D0")
    if np.max(np.abs(D0)) == 0.0:
        return np.zeros((3, 3))
    s_star = necessary_trace_shift(D0)
    return 2.0 * bg.tracefree(D0 @ D0) + s_star * D0


def radial_casimir_stieltjes(
    scale_squared, masses, u_shells, casimir_weights, *, massless_c0=0.0, c=bg.C_SI
):
    """Evaluate L_kin(x) = c0 + sum_k (u_k / sqrt(m_k^2 c^2 x + u_k^2)) * w_k.

    Here x = A(t)^2 > 0, masses m_k > 0, radial comoving momenta u_k > 0, and
    casimir_weights w_k represent atomic weights of d tilde_mu_alpha(u_k)
    (with units of A^4 D : pi).
    """
    x = np.asarray(scale_squared, dtype=float)
    if np.any(~np.isfinite(x)) or np.any(x <= 0.0):
        raise ValueError("scale_squared must be finite and strictly positive")
    c = bg._positive(c, "c")
    c0 = bg._scalar(massless_c0, "massless_c0")
    m_arr = np.asarray(masses, dtype=float)
    u_arr = np.asarray(u_shells, dtype=float)
    w_arr = np.asarray(casimir_weights, dtype=float)
    if not (m_arr.ndim == u_arr.ndim == w_arr.ndim == 1):
        raise ValueError("masses, u_shells, casimir_weights must be 1D")
    if not (len(m_arr) == len(u_arr) == len(w_arr)):
        raise ValueError("masses, u_shells, casimir_weights must have equal length")
    if np.any(m_arr <= 0.0) or np.any(u_arr <= 0.0):
        raise ValueError("massive Stieltjes shells require m_k > 0 and u_k > 0")

    x_flat = np.atleast_1d(x)[:, None]
    denom = np.sqrt((m_arr[None, :] * c) ** 2 * x_flat + u_arr[None, :] ** 2)
    vals = c0 + np.sum((u_arr[None, :] / denom) * w_arr[None, :], axis=1)
    return float(vals[0]) if x.ndim == 0 else vals


def radial_casimir_derivative(
    scale_squared, masses, u_shells, casimir_weights, *, order=1, c=bg.C_SI
):
    """Exact n-th derivative d^n L_kin(x) / dx^n for x > 0 (order >= 1)."""
    if not isinstance(order, int) or order < 1:
        raise ValueError("order must be an integer >= 1")
    x = np.asarray(scale_squared, dtype=float)
    if np.any(~np.isfinite(x)) or np.any(x <= 0.0):
        raise ValueError("scale_squared must be finite and strictly positive")
    c = bg._positive(c, "c")
    m_arr = np.asarray(masses, dtype=float)
    u_arr = np.asarray(u_shells, dtype=float)
    w_arr = np.asarray(casimir_weights, dtype=float)
    if not (len(m_arr) == len(u_arr) == len(w_arr)):
        raise ValueError("masses, u_shells, casimir_weights must have equal length")
    if np.any(m_arr <= 0.0) or np.any(u_arr <= 0.0):
        raise ValueError("massive Stieltjes shells require m_k > 0 and u_k > 0")

    # d^n/dx^n (a x + b)^{-1/2} = (-1)^n * ((2n-1)!! / 2^n) * a^n * (a x + b)^{-1/2 - n}
    double_fact = 1.0
    for k in range(1, order + 1):
        double_fact *= (2 * k - 1) / 2.0
    pref = ((-1.0) ** order) * double_fact

    a_arr = (m_arr * c) ** 2
    b_arr = u_arr**2
    x_flat = np.atleast_1d(x)[:, None]
    term = (
        pref
        * u_arr[None, :]
        * (a_arr[None, :] ** order)
        * ((a_arr[None, :] * x_flat + b_arr[None, :]) ** (-0.5 - order))
    )
    vals = np.sum(term * w_arr[None, :], axis=1)
    return float(vals[0]) if x.ndim == 0 else vals


def _stress_from_particles(q, weights, mass, scale, *, c=bg.C_SI):
    """Compute physical normal Stress(energy, j, P) from comoving-volume weights.

    At scale A(t), particle number density is A(t)^{-3} w_a, physical momentum
    is q_a (shape (n, 3)), and E_a = sqrt(m^2 c^4 + c^2 |q_a|^2).
    """
    q = _momenta(q)
    w = bg._array(weights, "weights", (len(q),))
    if np.any(w < 0.0):
        raise ValueError("kinetic weights must be nonnegative")
    c = bg._positive(c, "c")
    mass = _nonnegative(mass, "mass")
    A = bg._positive(scale, "scale")

    E = np.sqrt((mass * c**2) ** 2 + (c**2) * np.sum(q * q, axis=1))
    inv_vol = 1.0 / (A**3)
    energy = float(inv_vol * np.sum(w * E))
    j = inv_vol * np.sum((w * c)[:, None] * q, axis=0)
    pressure = inv_vol * np.einsum("n,ni,nj->ij", w * (c**2) / E, q, q)
    pressure = 0.5 * (pressure + pressure.T)
    return bg.Stress(energy, j, pressure)


def finite_grid_collocation_counterexample(
    D0,
    s_wrong,
    scale_factors=(1.0, 2.0, 3.0),
    u_shells=(0.5, 2.0, 8.0),
    mass=1.0,
    *,
    c=1.0,
    G=1.0 / (8.0 * math.pi),
):
    """Construct a strictly positive N-shell massive distribution matching C_wrong A_j^2
    exactly at N discrete scale factors A_j, while violating Einstein balance off-grid.

    Demonstrates constructively why matching a wrong trace shift s != s_*(D0) at
    finitely many scale factors does not contradict Theorem 1 on an open interval.
    """
    D0 = bg._stf(D0, "D0")
    if np.max(np.abs(D0)) == 0.0:
        raise ValueError("D0 must be nonzero")
    s_wrong = bg._scalar(s_wrong, "s_wrong")
    c, kappa = bg._constants(c, G)
    mass = bg._positive(mass, "mass")
    A_grid = np.asarray(scale_factors, dtype=float)
    u_arr = np.asarray(u_shells, dtype=float)
    if A_grid.ndim != 1 or u_arr.ndim != 1 or len(A_grid) != len(u_arr):
        raise ValueError("scale_factors and u_shells must be 1D of equal length N")
    if np.any(A_grid <= 0.0) or np.any(u_arr <= 0.0):
        raise ValueError("scale_factors and u_shells must be strictly positive")

    s_star = necessary_trace_shift(D0)
    C_target = float((2.0 * np.trace(D0 @ D0 @ D0) + s_wrong * np.sum(D0 * D0)) / kappa)
    rhs = C_target * (A_grid**2)

    # Strictly totally positive Cauchy-like collocation matrix M_{jk} = u_k / sqrt(m^2 c^2 A_j^2 + u_k^2)
    M = u_arr[None, :] / np.sqrt((mass * c * A_grid[:, None]) ** 2 + u_arr[None, :] ** 2)
    cond = float(np.linalg.cond(M))
    casimir_weights = np.linalg.solve(M, rhs)

    # Lift signed shell Casimir weights to a STRICTLY POSITIVE antipodal-symmetric
    # atomic distribution in R^3 along principal axes of D0 (giving exact j = 0).
    eigvals, eigvecs = np.linalg.eigh(D0)
    lam_min, v_min = float(eigvals[0]), eigvecs[:, 0]
    lam_max, v_max = float(eigvals[-1]), eigvecs[:, -1]
    if not (lam_min < 0.0 < lam_max):
        raise RuntimeError("nonzero STF tensor must have both negative and positive eigenvalues")

    u_vecs = []
    pos_weights = []
    shell_records = []
    for u_k, w_cas in zip(u_arr, casimir_weights):
        if w_cas >= 0.0:
            axis = v_max
            lam = lam_max
            axis_label = "max_eigenvector"
        else:
            axis = v_min
            lam = lam_min
            axis_label = "min_eigenvector"
        # Antipodal pair (+u_k axis, -u_k axis) each with weight w_pair > 0 => j = 0 exactly.
        total_w = float(w_cas / (c * u_k * lam))
        if total_w < 0.0:
            raise RuntimeError("positive-lift weight unexpectedly negative")
        u_vecs.append(u_k * axis)
        pos_weights.append(0.5 * total_w)
        u_vecs.append(-u_k * axis)
        pos_weights.append(0.5 * total_w)
        shell_records.append(
            {
                "u_shell": float(u_k),
                "casimir_weight_tilde_mu": float(w_cas),
                "positive_number_weight": total_w,
                "axis_choice": axis_label,
                "axis_eigenvalue_of_D0": lam,
            }
        )

    u_vecs = np.asarray(u_vecs, dtype=float)
    pos_weights = np.asarray(pos_weights, dtype=float)

    # Check exact collocation on A_grid and non-zero failure at off-grid scale factors
    eval_points = sorted(set(A_grid.tolist() + [1.5, 2.5, 4.0, 5.0]))
    grid_eval = {}
    max_on_grid_err = 0.0
    min_off_grid_err = math.inf
    max_flux_norm = 0.0
    for A in eval_points:
        # Since each u_vec is an eigenvector of D0, u x (D0 u) = 0 => exact fixed points of flow!
        stress = _stress_from_particles(u_vecs / A, pos_weights, mass, A, c=c)
        lhs = float((A**4) * np.sum(D0 * stress.pi))
        target_val = float(C_target * (A**2))
        stieltjes_val = radial_casimir_stieltjes(
            A**2, np.full(len(u_arr), mass), u_arr, casimir_weights, c=c
        )
        resid = abs(lhs - target_val)
        max_flux_norm = max(max_flux_norm, float(np.linalg.norm(stress.j)))
        if any(abs(A - a0) < 1e-12 for a0 in A_grid):
            max_on_grid_err = max(max_on_grid_err, resid)
        else:
            min_off_grid_err = min(min_off_grid_err, resid)
        grid_eval[f"{A:.2f}"] = {
            "A": float(A),
            "on_collocation_grid": bool(any(abs(A - a0) < 1e-12 for a0 in A_grid)),
            "A4_D_colon_pi": lhs,
            "stieltjes_L_kin": stieltjes_val,
            "required_C_A2": target_val,
            "abs_residual": resid,
            "energy_density": stress.energy,
        }

    energy_t0 = float(
        np.sum(pos_weights * np.sqrt((mass * c**2) ** 2 + (c**2) * np.sum(u_vecs**2, axis=1)))
    )
    tv_norm = float(np.sum(np.abs(casimir_weights)))
    d_op_norm = float(np.linalg.norm(D0, 2))
    return {
        "D0_diag": np.diag(D0).tolist(),
        "s_wrong": float(s_wrong),
        "s_necessary": float(s_star),
        "C_target": C_target,
        "mass": float(mass),
        "scale_factors": A_grid.tolist(),
        "u_shells": u_arr.tolist(),
        "collocation_matrix_condition_number": cond,
        "all_weights_strictly_positive": bool(np.all(pos_weights > 0.0)),
        "max_normal_flux_norm": max_flux_norm,
        "energy_at_t0": energy_t0,
        "casimir_tv_norm": tv_norm,
        "finite_energy_bound_D_op_times_energy": d_op_norm * energy_t0,
        "tv_bound_satisfied": bool(tv_norm <= d_op_norm * energy_t0 * (1.0 + 1e-12)),
        "max_on_grid_abs_residual": max_on_grid_err,
        "min_off_grid_abs_residual": min_off_grid_err,
        "shells": shell_records,
        "evaluations": grid_eval,
    }


def lrs_flat_massive_vlasov_realization(
    d_scale=1.0,
    u_shells=(0.5, 1.5),
    weights=(1.0, 0.75),
    mass=1.0,
    t_span=(1.0, 3.0),
    *,
    c=1.0,
    G=1.0 / (8.0 * math.pi),
):
    """Exact coupled positive isotropic massive Einstein-Vlasov realization at s = s_*(D).

    Uses LRS D = diag(-2, 1, 1) * d_scale, for which s_*(D) = 2 * d_scale and
    N(t) = diag(0, 3, 3) * d_scale / A(t) (Bianchi VII_0 flat-space presentation,
    Ric_3(N) = 0, B_perp(D) = 0). Places strictly positive weights on the 8 cube
    corners (+-1, +-1, +-1)/sqrt(3) per radial shell, so every ray genuinely
    precesses around e_1 at shell-dependent rate omega(t, u_k) while exact cubic
    symmetry keeps j = 0 and pi = 0 identically.
    """
    d_scale = bg._positive(d_scale, "d_scale")
    c, kappa = bg._constants(c, G)
    mass = bg._positive(mass, "mass")
    u_arr = np.asarray(u_shells, dtype=float)
    w_arr = np.asarray(weights, dtype=float)
    if u_arr.ndim != 1 or w_arr.ndim != 1 or len(u_arr) != len(w_arr):
        raise ValueError("u_shells and weights must be 1D of equal length")
    if np.any(u_arr <= 0.0) or np.any(w_arr <= 0.0):
        raise ValueError("u_shells and weights must be strictly positive")

    D0 = np.diag([-2.0, 1.0, 1.0]) * d_scale
    s_star = necessary_trace_shift(D0)
    Nbar = D0 + s_star * bg.I3
    geom0 = bg.LieGeometry(np.zeros(3), Nbar)
    ricci0 = geom0.ricci()
    B_perp = orthogonal_ricci_obstruction(D0)

    corners = np.array(
        [[sx, sy, sz] for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for sz in (-1.0, 1.0)],
        dtype=float,
    ) / math.sqrt(3.0)
    q0_list = []
    w_list = []
    shell_idx = []
    for idx, (u_k, w_k) in enumerate(zip(u_arr, w_arr)):
        for corner in corners:
            q0_list.append(u_k * corner)
            w_list.append(w_k / len(corners))
            shell_idx.append(idx)
    q0 = np.asarray(q0_list, dtype=float)
    w_rays = np.asarray(w_list, dtype=float)
    n_rays = len(q0)

    def energy_and_pressure_exact(A):
        E_shells = np.sqrt((mass * c**2) ** 2 * A**2 + (c**2) * u_arr**2)
        eps = float(np.sum(w_arr * E_shells) / (A**4))
        p_iso = float(np.sum(w_arr * (c**2) * (u_arr**2) / E_shells) / (3.0 * A**4))
        return eps, p_iso

    def rhs(t, y):
        A = y[0]
        q = y[1:].reshape((n_rays, 3))
        eps, _ = energy_and_pressure_exact(A)
        H = c * math.sqrt(kappa * eps / 3.0)
        geom = bg.LieGeometry(np.zeros(3), Nbar / A)
        dq = massive_cartesian_drift(geom, H, np.zeros((3, 3)), q, mass, c=c)
        return np.concatenate(([A * H], dq.ravel()))

    t_grid = np.linspace(float(t_span[0]), float(t_span[1]), 41)
    y0 = np.concatenate(([1.0], q0.ravel()))
    sol = solve_ivp(rhs, (t_grid[0], t_grid[-1]), y0, method="DOP853", t_eval=t_grid, rtol=1e-12, atol=1e-14)
    if not sol.success:
        raise RuntimeError(sol.message)

    max_gauss_res = 0.0
    max_raychaudhuri_res = 0.0
    max_pi_norm = 0.0
    max_flux_norm = 0.0
    max_shell_u_err = 0.0
    max_casimir_err = 0.0
    # Measure actual precession angle of ray 0 (shell 0) vs ray 8 (shell 1)
    precession_angles = []

    for j_t, t_val in enumerate(t_grid):
        A = float(sol.y[0, j_t])
        q = sol.y[1:, j_t].reshape((n_rays, 3))
        u_com = A * q
        stress = _stress_from_particles(q, w_rays, mass, A, c=c)
        eps_exact, p_exact = energy_and_pressure_exact(A)
        H = c * math.sqrt(kappa * eps_exact / 3.0)
        # Hdot from Raychaudhuri: 2 Hdot + 3 H^2 = -c^2 kappa p_iso => Hdot = -c^2 kappa (eps + p_iso)/2
        Hdot = -0.5 * (c**2) * kappa * (eps_exact + p_exact)
        geom = bg.LieGeometry(np.zeros(3), Nbar / A)
        rho_einstein, j_einstein = bg.constraint_sources(geom, H, np.zeros((3, 3)), c=c, G=G)
        gauss_res = abs(stress.energy - rho_einstein)
        raych_res = abs(np.trace(stress.pressure) / 3.0 - (-(2.0 * Hdot + 3.0 * H**2) / (kappa * c**2)))
        max_gauss_res = max(max_gauss_res, gauss_res)
        max_raychaudhuri_res = max(max_raychaudhuri_res, raych_res)
        max_pi_norm = max(max_pi_norm, float(np.linalg.norm(stress.pi)))
        max_flux_norm = max(max_flux_norm, float(np.linalg.norm(stress.j - j_einstein)))
        max_shell_u_err = max(
            max_shell_u_err,
            float(np.max(np.abs(np.linalg.norm(u_com, axis=1) - np.linalg.norm(q0, axis=1)))),
        )
        cas_t = np.einsum("ni,ij,nj->n", u_com, D0, u_com)
        cas_0 = np.einsum("ni,ij,nj->n", q0, D0, q0)
        max_casimir_err = max(max_casimir_err, float(np.max(np.abs(cas_t - cas_0))))
        if len(u_arr) >= 2:
            v0 = u_com[0] / np.linalg.norm(u_com[0])
            v1 = u_com[len(corners)] / np.linalg.norm(u_com[len(corners)])
            cos_th = float(np.clip(np.dot(v0, v1), -1.0, 1.0))
            precession_angles.append(math.acos(cos_th))

    return {
        "D0_diag": np.diag(D0).tolist(),
        "s_necessary": float(s_star),
        "Nbar_diag": np.diag(Nbar).tolist(),
        "bianchi_presentation": "Class A LRS VII_0 flat-space presentation (Ric_3 = 0)",
        "max_spatial_ricci_abs": float(np.max(np.abs(ricci0))),
        "max_B_perp_abs": float(np.max(np.abs(B_perp))),
        "time_interval": [float(t_grid[0]), float(t_grid[-1])],
        "scale_interval": [float(sol.y[0, 0]), float(sol.y[0, -1])],
        "n_rays_integrated": n_rays,
        "all_weights_strictly_positive": True,
        "max_gauss_constraint_residual": max_gauss_res,
        "max_raychaudhuri_pressure_residual": max_raychaudhuri_res,
        "max_anisotropic_stress_norm": max_pi_norm,
        "max_codazzi_flux_residual": max_flux_norm,
        "max_comoving_momentum_norm_error": max_shell_u_err,
        "max_D_casimir_error": max_casimir_err,
        "max_differential_shell_precession_radians": float(max(precession_angles)) if precession_angles else 0.0,
    }


def verify_massive_ode_vs_casimir(
    scale_end=3.0,
    mass=1.0,
    *,
    c=1.0,
    G=1.0 / (8.0 * math.pi),
    ell0=1.0,
):
    """Integrate 3D massive geodesics directly on original signed VIII/IX coasting
    matrices N_pm = (D +- 5/2 I)/(ell0 A) and verify:
      1. Identical (q(t), E(t)) evolution across VIII and IX branches;
      2. Exact agreement between 3D ODE A^4 D:pi(t) and 1D Stieltjes L_kin(A^2);
      3. Genuine differential precession across radial speed shells;
      4. Smooth m -> 0+ convergence to R177's constant radiation Casimir c0;
      5. Non-conservation of A^4 B_perp(D):pi(t) on the triaxial D = diag(-3,1,2).
    """
    c, kappa = bg._constants(c, G)
    D0 = ch.D / ell0
    t0 = ell0 / (3.0 * c)
    t_end = scale_end * t0
    t_grid = np.linspace(t0, t_end, 61)

    # Asymmetric V_4-symmetric (SO(3) Klein four-group) multi-shell distribution:
    # V_4 = {diag(1,1,1), diag(1,-1,-1), diag(-1,1,-1), diag(-1,-1,1)} commutes
    # with both cross-product and diagonal D0, so j(t) = 0 dynamically for all t
    # while D0:pi != 0 and B_perp(D0):pi != 0.
    v4_signs = np.array(
        [
            [1.0, 1.0, 1.0],
            [1.0, -1.0, -1.0],
            [-1.0, 1.0, -1.0],
            [-1.0, -1.0, 1.0],
        ],
        dtype=float,
    )
    base_dirs = np.array(
        [
            [0.2, 0.5, 0.85],
            [-0.4, 0.7, 0.55],
            [0.75, -0.35, 0.55],
        ],
        dtype=float,
    )
    base_dirs /= np.linalg.norm(base_dirs, axis=1)[:, None]
    shell_u = np.array([0.4, 1.4, 4.0], dtype=float)
    shell_dir_weights = np.array(
        [
            [0.6, 0.3, 0.2],
            [0.5, 0.7, 0.4],
            [0.3, 0.4, 0.8],
        ],
        dtype=float,
    )

    u0_list = []
    w_list = []
    u_shell_of_ray = []
    for i_u, u_val in enumerate(shell_u):
        for i_d, dvec in enumerate(base_dirs):
            w_orbit = float(shell_dir_weights[i_u, i_d])
            for sgn in v4_signs:
                u0_list.append(u_val * (sgn * dvec))
                w_list.append(w_orbit / 4.0)
                u_shell_of_ray.append(u_val)

    u0 = np.asarray(u0_list, dtype=float)
    w_rays = np.asarray(w_list, dtype=float)
    u_shell_of_ray = np.asarray(u_shell_of_ray, dtype=float)
    n_rays = len(u0)

    # Precompute 1D radial Stieltjes Casimir weights from t0 data ONLY
    cas_per_ray = w_rays * c * np.einsum("ni,ij,nj->n", u0, D0, u0) / u_shell_of_ray
    shell_cas_weights = np.array(
        [np.sum(cas_per_ray[np.isclose(u_shell_of_ray, u_val)]) for u_val in shell_u],
        dtype=float,
    )
    shell_masses = np.full(len(shell_u), mass, dtype=float)

    sols = {}
    for branch, sign in (("VIII", 1.0), ("IX", -1.0)):
        Nbar = (ch.D + sign * 2.5 * bg.I3) / ell0

        def rhs(t, y):
            A = t / t0
            H = 1.0 / t
            q = y.reshape((n_rays, 3))
            geom = bg.LieGeometry(np.zeros(3), Nbar / A)
            return massive_cartesian_drift(geom, H, np.zeros((3, 3)), q, mass, c=c).ravel()

        sol = solve_ivp(
            rhs, (t0, t_end), u0.ravel(), method="DOP853", t_eval=t_grid, rtol=1e-12, atol=1e-14
        )
        if not sol.success:
            raise RuntimeError(sol.message)
        sols[branch] = sol.y

    max_branch_q_diff = float(np.max(np.abs(sols["VIII"] - sols["IX"])))
    B_perp = orthogonal_ricci_obstruction(D0)

    ode_A4_Dpi = []
    stieltjes_vals = []
    ode_A4_Bperp_pi = []
    max_flux_norm = 0.0
    max_u_norm_err = 0.0
    max_casimir_err = 0.0
    shell_angles = []

    for j_t, t_val in enumerate(t_grid):
        A = float(t_val / t0)
        q = sols["VIII"][:, j_t].reshape((n_rays, 3))
        u_com = A * q
        stress = _stress_from_particles(q, w_rays, mass, A, c=c)
        max_flux_norm = max(max_flux_norm, float(np.linalg.norm(stress.j)))
        max_u_norm_err = max(
            max_u_norm_err, float(np.max(np.abs(np.linalg.norm(u_com, axis=1) - u_shell_of_ray)))
        )
        cas_t = np.einsum("ni,ij,nj->n", u_com, D0, u_com)
        cas_0 = np.einsum("ni,ij,nj->n", u0, D0, u0)
        max_casimir_err = max(max_casimir_err, float(np.max(np.abs(cas_t - cas_0))))

        ode_A4_Dpi.append(float((A**4) * np.sum(D0 * stress.pi)))
        stieltjes_vals.append(
            radial_casimir_stieltjes(A**2, shell_masses, shell_u, shell_cas_weights, c=c)
        )
        ode_A4_Bperp_pi.append(float((A**4) * np.sum(B_perp * stress.pi)))

        # Compare ray 0 (shell 0, dir 0, sgn 0) vs shell 1, dir 0, sgn 0 — initially parallel!
        k0 = u_com[0] / np.linalg.norm(u_com[0])
        k1 = u_com[4 * len(base_dirs)] / np.linalg.norm(u_com[4 * len(base_dirs)])
        shell_angles.append(math.acos(float(np.clip(np.dot(k0, k1), -1.0, 1.0))))

    ode_A4_Dpi = np.asarray(ode_A4_Dpi)
    stieltjes_vals = np.asarray(stieltjes_vals)
    ode_A4_Bperp_pi = np.asarray(ode_A4_Bperp_pi)

    # Check m -> 0+ uniform convergence of L_kin(A^2) to massless constant c0 = sum(shell_cas_weights)
    c0_massless = float(np.sum(shell_cas_weights))
    A_sq_grid = (t_grid / t0) ** 2
    mass_limit_scan = {}
    for m_test in (1.0, 1e-1, 1e-2, 1e-3, 1e-5):
        vals = radial_casimir_stieltjes(
            A_sq_grid, np.full(len(shell_u), m_test), shell_u, shell_cas_weights, c=c
        )
        mass_limit_scan[f"m={m_test:g}"] = {
            "mass": m_test,
            "max_abs_diff_from_massless_c0": float(np.max(np.abs(vals - c0_massless))),
        }

    # Check finite-energy bound and x -> infinity limit
    energy_t0 = float(
        np.sum(w_rays * np.sqrt((mass * c**2) ** 2 + (c**2) * (u_shell_of_ray**2)))
    )
    tv_norm = float(np.sum(np.abs(shell_cas_weights)))
    d_op_norm = float(np.linalg.norm(D0, 2))
    large_x_vals = {
        f"x={x_big:g}": radial_casimir_stieltjes(
            x_big, shell_masses, shell_u, shell_cas_weights, c=c
        )
        for x_big in (1e2, 1e4, 1e6, 1e8)
    }

    return {
        "scale_interval": [1.0, float(scale_end)],
        "mass": float(mass),
        "n_rays_integrated": n_rays,
        "u_shells": shell_u.tolist(),
        "shell_casimir_weights": shell_cas_weights.tolist(),
        "massless_c0_limit": c0_massless,
        "max_VIII_vs_IX_momentum_diff": max_branch_q_diff,
        "max_ODE_vs_Stieltjes_abs_error": float(np.max(np.abs(ode_A4_Dpi - stieltjes_vals))),
        "max_normal_flux_norm": max_flux_norm,
        "max_comoving_momentum_norm_error": max_u_norm_err,
        "max_D_casimir_error": max_casimir_err,
        "max_differential_shell_precession_radians": float(np.max(shell_angles)),
        "A4_D_colon_pi_start": float(ode_A4_Dpi[0]),
        "A4_D_colon_pi_end": float(ode_A4_Dpi[-1]),
        "B_perp_diag": np.diag(B_perp).tolist(),
        "A4_B_perp_colon_pi_range": [
            float(np.min(ode_A4_Bperp_pi)),
            float(np.max(ode_A4_Bperp_pi)),
        ],
        "A4_B_perp_colon_pi_span": float(np.max(ode_A4_Bperp_pi) - np.min(ode_A4_Bperp_pi)),
        "energy_at_t0": energy_t0,
        "casimir_tv_norm": tv_norm,
        "finite_energy_bound_D_op_times_energy": d_op_norm * energy_t0,
        "mass_to_zero_limit_scan": mass_limit_scan,
        "large_x_decay_check": large_x_vals,
    }


def verify_all_type_massive_kinematics():
    """Verify exact tau-independence, rest-locus smoothness, energy-shell invariance,
    m -> 0+ limit against R177 scalar_stream, and fixed-mass-shell invertibility
    across all 16 Bianchi metric strata.
    """
    reps = bg.representatives(1.0)
    rng = np.random.default_rng(17820261205)
    H = 0.7
    sigma = stf_matrix(np.array([0.11, -0.07, 0.05, 0.09, -0.04]))
    dirs = rng.normal(size=(24, 3))
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    q_samples = dirs * np.linspace(0.3, 2.5, 24)[:, None]
    c_val = 1.0
    m_val = 1.3

    max_tau_drift_diff = 0.0
    max_zero_q_drift = 0.0
    max_shell_vs_cart_E_diff = 0.0
    max_shell_vs_cart_k_diff = 0.0
    max_m0_vs_r177_diff = 0.0
    max_inverse_err = 0.0

    for name, geom in reps.items():
        # 1. Rest locus q = 0 smoothness
        dq0 = massive_cartesian_drift(geom, H, sigma, np.zeros(3), m_val, c=c_val)
        max_zero_q_drift = max(max_zero_q_drift, float(np.linalg.norm(dq0)))

        # 2. Exact tau-independence for Class A (a = 0) and algebraically for all types
        # Shift N -> N + delta_tau * I3 on Class A strata (which preserves Jacobi N a = 0)
        if np.max(np.abs(geom.a)) == 0.0:
            geom_shift = bg.LieGeometry(geom.a, geom.N + 1.75 * bg.I3)
            dq_a = massive_cartesian_drift(geom, H, sigma, q_samples, m_val, c=c_val)
            dq_b = massive_cartesian_drift(geom_shift, H, sigma, q_samples, m_val, c=c_val)
            max_tau_drift_diff = max(max_tau_drift_diff, float(np.max(np.abs(dq_a - dq_b))))

        # 3. Consistency between Cartesian dq/dt and sphere-bundle (dlnE/dt, dln|q|/dt, dk/dt)
        dq = massive_cartesian_drift(geom, H, sigma, q_samples, m_val, c=c_val)
        q_norm = np.linalg.norm(q_samples, axis=1)
        E_vec = np.sqrt((m_val * c_val**2) ** 2 + (c_val * q_norm) ** 2)
        dlnE_cart = (c_val**2 * np.sum(q_samples * dq, axis=1)) / (E_vec**2)
        dk_cart = bg._project(dirs, dq) / q_norm[:, None]
        dlnE_sph, _, dk_sph = massive_sphere_stream(geom, H, sigma, dirs, E_vec, m_val, c=c_val)
        max_shell_vs_cart_E_diff = max(
            max_shell_vs_cart_E_diff, float(np.max(np.abs(dlnE_cart - dlnE_sph)))
        )
        max_shell_vs_cart_k_diff = max(
            max_shell_vs_cart_k_diff, float(np.max(np.abs(dk_cart - dk_sph)))
        )

        # 4. m -> 0+ limit against R177 scalar_stream
        r177_rad, r177_ang = bg.scalar_stream(geom, H, sigma, dirs, c=c_val)
        m0_rad, _, m0_ang = massive_sphere_stream(
            geom, H, sigma, dirs, np.full(len(dirs), 1.0), 0.0, c=c_val
        )
        max_m0_vs_r177_diff = max(
            max_m0_vs_r177_diff,
            float(np.max(np.abs(m0_rad - r177_rad))),
            float(np.max(np.abs(m0_ang - r177_ang))),
        )

        # 5. Fixed-mass-shell inverse recovery of (H, sigma, a, N0)
        dE_dt = E_vec * dlnE_sph
        rec = invert_massive_shell_stream(dirs, E_vec, dE_dt, dk_sph, m_val, c=c_val)
        err = max(
            abs(rec.H - H),
            float(np.max(np.abs(rec.sigma - sigma))),
            float(np.max(np.abs(rec.a - geom.a))),
            float(np.max(np.abs(rec.N0 - bg.tracefree(geom.N)))),
        )
        max_inverse_err = max(max_inverse_err, err)

    return {
        "strata_checked": len(reps),
        "max_rest_locus_drift_norm": max_zero_q_drift,
        "max_class_a_tau_shift_drift_diff": max_tau_drift_diff,
        "max_cartesian_vs_sphere_dlnE_diff": max_shell_vs_cart_E_diff,
        "max_cartesian_vs_sphere_dk_diff": max_shell_vs_cart_k_diff,
        "max_massless_limit_vs_r177_diff": max_m0_vs_r177_diff,
        "max_fixed_mass_shell_inverse_error": max_inverse_err,
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run():
    rkte_sha = _sha256_file(RKTE_HANDOFF_PATH) if RKTE_HANDOFF_PATH.exists() else None
    kinematics = verify_all_type_massive_kinematics()
    ode_check = verify_massive_ode_vs_casimir(scale_end=3.0, mass=1.0)
    collocation_VIII = finite_grid_collocation_counterexample(
        ch.D, 2.5, scale_factors=(1.0, 2.0, 3.0), u_shells=(0.5, 2.0, 8.0), mass=1.0
    )
    collocation_IX = finite_grid_collocation_counterexample(
        ch.D, -2.5, scale_factors=(1.0, 2.0, 3.0), u_shells=(0.5, 2.0, 8.0), mass=1.0
    )
    lrs_realization = lrs_flat_massive_vlasov_realization(
        d_scale=1.0, u_shells=(0.5, 1.5), weights=(1.0, 0.75), mass=1.0, t_span=(1.0, 3.0)
    )

    return {
        "schema": "r178.massive_vlasov_finite_history.v1",
        "rkte_source": {
            "path": str(RKTE_HANDOFF_PATH),
            "sha256": rkte_sha,
            "expected_sha256": RKTE_HANDOFF_EXPECTED_SHA256,
            "sha256_matches": bool(rkte_sha == RKTE_HANDOFF_EXPECTED_SHA256),
        },
        "contract": {
            "frame": "Identified synchronized hypersurface-orthogonal normal n = c^{-1} d/dt and time-Fermi spatial orthonormal triad (nabla_n e_i = 0, Omega_i = 0).",
            "interval": "Connected nondegenerate interval I containing t0 with A(t0)=1, A(t)>0, H in C^0(I), and A nonconstant on I.",
            "operator_data": "Either (O1) full homogeneous scalar test-photon generator on I x S^2 or (O2) full homogeneous fixed-mass-shell generator on I x (mc^2, inf) x S^2.",
            "material_law": "Finite or countable mixture of separately collisionless homogeneous Vlasov species (m_alpha >= 0) given by nonnegative Borel measures nu_{0,alpha} on R^3 with finite total normal energy sum_alpha epsilon_alpha(t0) < inf, plus any sector with D : pi_other(t) = 0 on I.",
            "theorem_conclusions": [
                "Ambiguity between two Class-A traces forces sigma = 0 on I and N_r(t) = (D + s_r I)/A(t) with constant STF D and s_1 != s_2.",
                "Despite differential radial-shell precession, A(t)^4 D : pi_kin(t) = L_kin(A(t)^2) extends to a bounded holomorphic function on {Re z > 0} with lim_{x->+inf} L_kin(x) = c0.",
                "If D != 0 and A is nonconstant on I, Einstein shear balance L_kin(x) = C_r x on an open subinterval forces C_r = 0 by the Identity Theorem and boundedness, hence unique s_r = s_*(D) = -2 tr(D^3)/tr(D^2).",
                "At s_r = s_*(D) for a shear-free (sigma = 0) Class-A history, L_kin(z) = 0 forces c0 = 0 and, by double Laplace-Stieltjes injectivity requiring only finite energy, forces the total dimensionless speed-shell Casimir measure d nu(lambda) = 0 identically on (0, inf).",
            ],
            "excluded_cases": [
                "D = 0 (isotropic spatial Ricci; trace ambiguity unconstrained by shear equation)",
                "Constant A(t) (H = 0 on I; single scale factor allows finite-point matching)",
                "Collisional or interacting matter with D : pi_other != 0",
                "Triaxial (d1 < d2 < d3) finite-interval existence at s = s_*(D) where B_perp(D) != 0",
                "Spatial endpoints, optical Jacobi maps, polarization transport, and observational Bianchi type inference",
            ],
        },
        "all_type_massive_kinematics": kinematics,
        "ode_vs_stieltjes_check": ode_check,
        "collocation_counterexamples": {
            "VIII_s_plus_5_over_2": collocation_VIII,
            "IX_s_minus_5_over_2": collocation_IX,
        },
        "lrs_sharpness_realization": lrs_realization,
    }


PROOF_MARKDOWN = r"""# R178 Bounded Massive and Multi-Species Collisionless Finite-History Extension

## 1. Pre-Computation Contract and Hypotheses

We extend R177's massless finite-history trace-uniqueness condition (`R177/review/full_history/PROOF.md`) to arbitrary finite or countable mixtures of separately collisionless massive and massless Vlasov species in Class-A Bianchi spacetimes, using the mass-shell Liouville equations of `GENERAL_RKT_MASS_SHELL_LIOUVILLE_20261110.md` (SHA-256 `5bc7ca09220dd46a50abd11c8ca9c44e234cbb663bb1b767a2ac68e84fd14c4c`) and R177's immutable Lie/constraint conventions.

1. **Normal and time-Fermi frame identification.** Both candidate Class-A histories share the synchronized hypersurface-orthogonal unit normal $n = c^{-1}\partial_t$ (with $a_i = 0$ in Class A; general $a_i$ retained in all-type kinematics) and an identified time-Fermi propagated spatial orthonormal triad $\{e_1,e_2,e_3\}$ ($\nabla_n e_i = 0$, $\Omega_i = 0$) on a connected nondegenerate proper-time interval $I \subset \mathbb{R}$.
2. **Comparison interval and scale factor.** Fix $t_0 \in I$ and define $A(t) = \exp\!\left(\int_{t_0}^t H(s)\,ds\right) > 0$ with $H \in C^0(I)$, $A(t_0)=1$. Assume $A$ is **nonconstant** on $I$, so its continuous image $\{A(t)^2 : t \in I\}$ contains a nonempty open interval $(x_-, x_+) \subset (0,\infty)$.
3. **Supplied operator data.** Assume the two candidate histories agree on $I$ under either:
   - **(O1)** the full homogeneous scalar test-photon characteristic generator $(\mathcal{R}_\gamma, V_\gamma) = (d\ln E_\gamma/dt, \dot k)$ on $I \times S^2$; or
   - **(O2)** the full homogeneous fixed-mass-shell characteristic generator $(dE/dt, \dot k)$ on $I \times (mc^2,\infty) \times S^2$ for a test species of known rest mass $m > 0$.
4. **Material law and finite-energy regularity.** The spacetime stress-energy tensor is the sum of:
   - a finite or countable family of separately collisionless spatially homogeneous Vlasov species of rest masses $m_\alpha \ge 0$, represented at $t_0$ in comoving spatial momentum $\vec{u} = A(t)\vec{q} \in \mathbb{R}^3$ by nonnegative Borel measures $\nu_{0,\alpha}$ on $\mathbb{R}^3$ (permitting smooth densities, singular beams, or cold dust atoms at $\vec{u}=0$) with **finite total normal energy density at $t_0$**:
     $$\sum_\alpha \varepsilon_\alpha(t_0) = \sum_\alpha \int_{\mathbb{R}^3} \sqrt{m_\alpha^2 c^4 + c^2|\vec{u}|^2}\, d\nu_{0,\alpha}(\vec{u}) < \infty,$$
   - plus any additional homogeneous sector whose normal anisotropic stress is orthogonal to $D$ on $I$ ($D:\pi_{\mathrm{other}}(t) = 0$, including normal-isotropic fluids, $\Lambda$, or a homogeneous scalar field $\phi(t)$).

---

## 2. All-Type Massive Characteristics and Identical Trace Kernel

In an oriented orthonormal time-Fermi triad on any Bianchi Lie geometry $(a, N)$ with Koszul coefficients $\Gamma_{ijk} = \frac{1}{2}(C_{ijk} - C_{jki} + C_{kij})$ and $C_{ijk} = \varepsilon_{ijm} N_{mk} + a_i\delta_{jk} - a_j\delta_{ik}$, the RKTE mass-shell geodesic equations for rest mass $m \ge 0$ and physical spatial momentum $\vec{q} \in \mathbb{R}^3$ ($E(\vec{q}) = \sqrt{m^2 c^4 + c^2|\vec{q}|^2} > 0$) take the Cartesian form (smooth across the rest locus $\vec{q}=0$ whenever $m>0$):
$$\frac{d\vec{q}}{dt} = -(H I + \sigma)\vec{q} - \frac{c^2}{E(\vec{q})}\bigl(|\vec{q}|^2 \vec{a} - (\vec{a}\cdot\vec{q})\vec{q} + \vec{q} \times (N\vec{q})\bigr).$$
Since $\vec{q}\times(\tau I \vec{q}) \equiv 0$, the trace $\tau = \operatorname{tr}(N)/3$ drops out identically for all $m \ge 0$ and all $\vec{q} \in \mathbb{R}^3$. For $|\vec{q}|>0$ ($E > mc^2$, $k = \vec{q}/|\vec{q}|$, $\beta = c|\vec{q}|/E \in (0,1]$):
$$\frac{d\ln E}{dt} = -\beta^2(H + k^{\mathsf T}\sigma k), \qquad \frac{d\ln|\vec{q}|}{dt} = -H - k^{\mathsf T}\sigma k, \qquad \dot k = -P_k\sigma k - c\beta(P_k\vec{a} + k\times N_0 k).$$
As $m\to 0^+$ ($\beta\to 1^-$), this converges uniformly on $S^2$ to R177's `scalar_stream`, and on any fixed shell $E > mc^2$ the linear inverse recovers $(H, \sigma, \vec{a}, N_0)$ uniquely with exact 1D kernel $\tau$.

---

## 3. Theorem (Massive & Multi-Species Collisionless Finite-History Trace Uniqueness)

**Theorem.** *Under hypotheses 1--4 above, suppose two Class-A Bianchi histories $(H,\sigma,N_1)$ and $(H,\sigma,N_2)$ share the same operator data (O1) or (O2) on $I$ while $\tau_1(t_*) \ne \tau_2(t_*)$ at some $t_* \in I$. Then:*

1. *(Shear-free reduction.)* $\sigma \equiv 0$ on $I$, and there exist a constant nonzero-or-zero $D \in \mathrm{STF}_2(\mathbb{R}^3)$ and distinct constants $s_1 \ne s_2$ such that $N_r(t) = (D + s_r I)/A(t)$ for $r=1,2$ and all $t \in I$.
2. *(Stieltjes representation and bounded holomorphicity.)* For every $t \in I$,
   $$A(t)^4\, D:\pi_{\mathrm{kin}}(t) = c_0 + \sum_{m_\alpha>0} \int_{(0,\infty)} \frac{u}{\sqrt{m_\alpha^2 c^2 A(t)^2 + u^2}}\, d\tilde\mu_\alpha(u) =: L_{\mathrm{kin}}\bigl(A(t)^2\bigr),$$
   where $c_0 \in \mathbb{R}$ is the massless Casimir constant and $d\tilde\mu_\alpha$ are finite signed Borel measures on $(0,\infty)$ satisfying $|c_0| + \sum_{m_\alpha>0}\|d\tilde\mu_\alpha\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_\alpha \varepsilon_\alpha(t_0) < \infty$. The function $L_{\mathrm{kin}}(z)$ extends to a bounded holomorphic function on the open right half-plane $\mathbb{C}_+ = \{\operatorname{Re} z > 0\}$ with $\lim_{x\to+\infty} L_{\mathrm{kin}}(x) = c_0$.
3. *(Necessary trace uniqueness.)* If $D \ne 0$, then Einstein's tracefree shear equation on $I$ forces
   $$s_r = s_*(D) := -\frac{2\operatorname{tr}(D^3)}{\operatorname{tr}(D^2)},$$
   contradicting $s_1 \ne s_2$. Thus no two distinct non-degenerate ($D\ne 0$) Class-A histories with nonconstant $A$ can share (O1) or (O2) within this material class.
4. *(Speed-shell Casimir vanishing at $s = s_*(D)$.)* For any single shear-free ($\sigma \equiv 0$) Class-A history with $N = (D + s_*(D) I)/A$ ($D\ne 0$, $A$ nonconstant on $I$) in this material class, necessarily $c_0 = 0$ and the combined dimensionless speed-shell Casimir measure
   $$d\nu(\lambda) := \sum_{m_\alpha>0} (f_\alpha)_* d\tilde\mu_\alpha(\lambda), \qquad f_\alpha(u) := \frac{u^2}{m_\alpha^2 c^2} \in (0,\infty),$$
   vanishes identically on $(0,\infty)$. In particular, for a single massive species, $d\tilde\mu \equiv 0$ identically on $(0,\infty)$.

### Proof

**Step 1 (Shear-free reduction).** By (O1) or (O2), $(H, \sigma, N_0)$ agree identically on $I$ in the common time-Fermi triad. In Class A ($\vec{a}=0$), the Jacobi/commutator evolution of $N = N_0 + \tau I$ in a time-Fermi frame ($\Omega=0$) is
$$\dot N = -H N + \sigma N + N \sigma = \bigl(-H N_0 + \{\sigma, N_0\}_{\mathrm{STF}} + 2\tau\sigma\bigr) + \left(-H\tau + \frac{2}{3}\operatorname{tr}(\sigma N_0)\right) I.$$
Subtracting the two histories gives $\dot{\delta\tau} = -H\delta\tau$ and $2\delta\tau\,\sigma = 0$ on $I$, where $\delta\tau = \tau_1 - \tau_2$. Since $\delta\tau(t) = \delta\tau(t_*)\, A(t_*)/A(t) \ne 0$ everywhere on connected $I$, we have $\sigma \equiv 0$ on $I$, hence $\dot N_r = -H N_r$, so $N_r(t) = (D + s_r I)/A(t)$ with constant $D \in \mathrm{STF}_2(\mathbb{R}^3)$ and constants $s_1 \ne s_2$.

**Step 2 (Shell-wise Casimir invariance and phase-space volume conservation).** Set comoving momentum $\vec{u} = A(t)\vec{q}$. With $\sigma \equiv 0$, $\vec{a}=0$, and $N_r = (D + s_r I)/A$, substituting $\vec{q} = \vec{u}/A$ and $E(\vec{q}) = \frac{c}{A}\sqrt{m_\alpha^2 c^2 A^2 + |\vec{u}|^2}$ into $\dot{\vec{u}} = A(\dot{\vec{q}} + H\vec{q})$ yields
$$\frac{d\vec{u}}{dt} = -\omega_\alpha(t, |\vec{u}|)\,(\vec{u}\times D\vec{u}), \qquad \omega_\alpha(t, u) := \frac{c}{A(t)\sqrt{m_\alpha^2 c^2 A(t)^2 + u^2}}.$$
Although different radial shells $u = |\vec{u}| > 0$ precess at different angular rates when $m_\alpha > 0$, along every trajectory:
- $\vec{u} = 0$ is a fixed point (contributing zero spatial pressure);
- $\frac{d}{dt}|\vec{u}|^2 = -2\omega_\alpha\,\vec{u}\cdot(\vec{u}\times D\vec{u}) = 0$, so $u = |\vec{u}|$ is invariant;
- $\frac{d}{dt}(\vec{u}^{\mathsf T} D\vec{u}) = -2\omega_\alpha\,(D\vec{u})\cdot(\vec{u}\times D\vec{u}) = 0$, so the quadratic Casimir $\vec{u}^{\mathsf T} D\vec{u}$ is invariant;
- $\nabla_{\vec{u}}\cdot\dot{\vec{u}} = 0$ (since $\nabla_{\vec{u}}\omega_\alpha \parallel \vec{u} \perp (\vec{u}\times D\vec{u})$ and $\nabla_{\vec{u}}\cdot(\vec{u}\times D\vec{u}) = \varepsilon_{ijk} D_{ki} = 0$ by symmetry of $D$).

Thus the flow $\Phi_t^\alpha : \mathbb{R}^3 \to \mathbb{R}^3$ preserves Lebesgue measure in $\vec{u}$ (equivalently physical phase-space volume $A(t)^3 d^3q = d^3u$), $|\Phi_t^\alpha(\vec{u})| = |\vec{u}|$, and $\Phi_t^\alpha(\vec{u})^{\mathsf T} D \Phi_t^\alpha(\vec{u}) = \vec{u}^{\mathsf T} D\vec{u}$. Since $D$ is tracefree, $D:\pi_\alpha(t) = D:P_\alpha(t)$, yielding
$$A(t)^4\, D:\pi_\alpha(t) = \int_{\mathbb{R}^3\setminus\{0\}} \frac{c^2\,\Phi_t^\alpha(\vec{u})^{\mathsf T} D \Phi_t^\alpha(\vec{u})}{\sqrt{m_\alpha^2 c^4 A(t)^2 + c^2|\vec{u}|^2}}\, d\nu_{0,\alpha}(\vec{u}) = \int_{\mathbb{R}^3\setminus\{0\}} \frac{|\vec{u}|}{\sqrt{m_\alpha^2 c^2 A(t)^2 + |\vec{u}|^2}}\,\frac{c\,(\vec{u}^{\mathsf T} D\vec{u})}{|\vec{u}|}\, d\nu_{0,\alpha}(\vec{u}).$$
For massless species ($m_\alpha = 0$), the factor $|\vec{u}|/\sqrt{|\vec{u}|^2} = 1$, contributing the constant $c_0 = \sum_{m_\alpha=0}\int_{\mathbb{R}^3\setminus\{0\}} c\,(\vec{u}^{\mathsf T} D\vec{u})/|\vec{u}|\, d\nu_{0,\alpha}(\vec{u})$. For each massive species ($m_\alpha > 0$), push the signed measure $\frac{c(\vec{u}^{\mathsf T} D\vec{u})}{|\vec{u}|} d\nu_{0,\alpha}|_{\mathbb{R}^3\setminus\{0\}}$ forward along $\vec{u} \mapsto u = |\vec{u}| \in (0,\infty)$ to define $d\tilde\mu_\alpha(u)$. Because
$$\left|\frac{c\,(\vec{u}^{\mathsf T} D\vec{u})}{|\vec{u}|}\right| \le \|D\|_{\mathrm{op}}\, c|\vec{u}| \le \|D\|_{\mathrm{op}} \sqrt{m_\alpha^2 c^4 + c^2|\vec{u}|^2} = \|D\|_{\mathrm{op}}\, E_\alpha(\vec{u}),$$
we obtain the uniform total-variation bound
$$|c_0| + \sum_{m_\alpha>0} \|d\tilde\mu_\alpha\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_\alpha \varepsilon_\alpha(t_0) < \infty.$$

**Step 3 (Bounded holomorphicity on $\mathbb{C}_+$ and Identity Theorem).** For any $z \in \mathbb{C}_+ = \{\operatorname{Re} z > 0\}$ and any $m_\alpha > 0, u > 0$, we have $\operatorname{Re}(m_\alpha^2 c^2 z + u^2) = m_\alpha^2 c^2 \operatorname{Re} z + u^2 > u^2 > 0$, so the principal square root $\sqrt{m_\alpha^2 c^2 z + u^2}$ is holomorphic on $\mathbb{C}_+$ and obeys
$$\left|\frac{u}{\sqrt{m_\alpha^2 c^2 z + u^2}}\right| < 1 \qquad \forall z \in \mathbb{C}_+,\ u > 0.$$
Because the constant dominating function $1$ is integrable with respect to the finite total-variation measure on the disjoint union $\bigsqcup_{m_\alpha>0}(0,\infty)$ (equivalently the single pushed-forward measure $d\hat\mu(\gamma)$ in Step 4), Dominated Convergence establishes continuity of $L_{\mathrm{kin}}(z)$ on $\mathbb{C}_+$, and Fubini's theorem around every closed triangle $\Delta \subset \mathbb{C}_+$ together with Morera's theorem establish that $L_{\mathrm{kin}}(z)$ is holomorphic on $\mathbb{C}_+$ and uniformly bounded by $|L_{\mathrm{kin}}(z)| \le |c_0| + \sum_{m_\alpha>0}\|d\tilde\mu_\alpha\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_\alpha \varepsilon_\alpha(t_0)$. Likewise, along the positive real axis $x \in (0,\infty)$, $\frac{u}{\sqrt{m_\alpha^2 c^2 x + u^2}} \to 0$ pointwise for every fixed $(\alpha, u)$ with $m_\alpha>0$ as $x\to+\infty$ while bounded by $1$, so Dominated Convergence yields $\lim_{x\to+\infty} L_{\mathrm{kin}}(x) = c_0$ (a purely analytic property of the Stieltjes function $L_{\mathrm{kin}}$, requiring no global-in-time existence of the spacetime).

Now invoke Einstein's tracefree shear equation with $\sigma \equiv 0$: $\kappa \pi_{\mathrm{total}} = \mathrm{Ric}_{\mathrm{STF}}(N_r)$. Using $\mathrm{Ric}_{\mathrm{STF}}(N_r) = \bigl(2(D^2)_{\mathrm{STF}} + s_r D\bigr)/A^2$ and $D:\pi_{\mathrm{other}} = 0$, contracting with $A^4 D$ gives
$$L_{\mathrm{kin}}\bigl(A(t)^2\bigr) = C_r\, A(t)^2 \qquad \forall t \in I, \qquad C_r := \frac{2\operatorname{tr}(D^3) + s_r\operatorname{tr}(D^2)}{\kappa}.$$
Because $A$ is continuous and nonconstant on connected $I$, the holomorphic function $L_{\mathrm{kin}}(z) - C_r z$ vanishes on a nonempty open interval $(x_-, x_+) \subset \mathbb{C}_+$. By the Identity Theorem on connected $\mathbb{C}_+$, $L_{\mathrm{kin}}(z) = C_r z$ for all $z \in \mathbb{C}_+$. Dividing by $x > 0$ and letting $x\to+\infty$ gives
$$C_r = \lim_{x\to+\infty} \frac{L_{\mathrm{kin}}(x)}{x} = 0.$$
When $D \ne 0$, $\operatorname{tr}(D^2) > 0$, so $s_r = s_*(D) = -2\operatorname{tr}(D^3)/\operatorname{tr}(D^2)$, excluding $s_1 \ne s_2$.

**Step 4 (Double Laplace--Stieltjes injectivity at $s = s_*(D)$).** When $C_r = 0$, we have $L_{\mathrm{kin}}(x) = 0$ for all $x > 0$, hence $c_0 = \lim_{x\to+\infty} L_{\mathrm{kin}}(x) = 0$. Push $d\tilde\mu_\alpha$ forward along $g_\alpha(u) = m_\alpha^2 c^2 / u^2 \in (0,\infty)$ and sum over $m_\alpha > 0$ to obtain the finite signed Borel measure $d\hat\mu(\gamma)$ on $(0,\infty)$ ($\|d\hat\mu\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_{m_\alpha>0}\varepsilon_\alpha(t_0) < \infty$), so that
$$0 = \int_{(0,\infty)} \frac{1}{\sqrt{1 + \gamma x}}\, d\hat\mu(\gamma) \qquad \forall x > 0.$$
Using the Gamma-function identity $(1+\gamma x)^{-1/2} = \pi^{-1/2}\int_0^\infty t^{-1/2} e^{-tx}\,\gamma^{-1/2} e^{-t/\gamma}\,dt$ ($x,\gamma > 0$), Tonelli's theorem gives
$$\int_{(0,\infty)} \int_0^\infty \frac{1}{\sqrt{\pi}}\, t^{-1/2} e^{-tx} \gamma^{-1/2} e^{-t/\gamma}\, dt\, d|\hat\mu|(\gamma) = \int_{(0,\infty)} \frac{1}{\sqrt{1+\gamma x}}\, d|\hat\mu|(\gamma) \le \|d\hat\mu\|_{\mathrm{TV}} < \infty$$
for every $x > 0$. By Fubini's theorem,
$$0 = \frac{1}{\sqrt{\pi}} \int_0^\infty e^{-tx}\, t^{-1/2} h(t)\, dt \qquad \forall x > 0, \qquad h(t) := \int_{(0,\infty)} \gamma^{-1/2} e^{-t/\gamma}\, d\hat\mu(\gamma).$$
Evaluating the Tonelli bound at $x = 1$ gives $\int_0^\infty t^{-1/2} e^{-t} |h(t)|\, dt \le \sqrt{\pi}\|d\hat\mu\|_{\mathrm{TV}} < \infty$, so $t^{-1/2} e^{-t} h(t) \in L^1(0,\infty)$ (controlling both $t \to 0^+$ and $t \to \infty$). Independently, for any $t_0 > 0$ and $t \ge t_0/2$, $\sup_{\gamma>0} \gamma^{-1/2} e^{-t/\gamma} \le (e t_0)^{-1/2}$, so Dominated Convergence establishes continuity of $h$ on $(0,\infty)$. Uniqueness of the Laplace transform of $t^{-1/2} e^{-t} h(t) \in L^1(0,\infty)$ in $x > 1$ therefore gives $h(t) = 0$ for all $t > 0$. Changing variable to $\lambda = 1/\gamma = u^2/(m_\alpha^2 c^2) \in (0,\infty)$ with $d\nu = (\mathrm{inv})_* d\hat\mu$ ($\|d\nu\|_{\mathrm{TV}} = \|d\hat\mu\|_{\mathrm{TV}} < \infty$), fix any $t_1 > 0$. Since $\lambda \mapsto \lambda^{1/2} e^{-t_1\lambda}$ is bounded and strictly positive on $(0,\infty)$, the finite signed Borel measure $d\rho_{t_1}(\lambda) := \lambda^{1/2} e^{-t_1\lambda}\, d\nu(\lambda)$ satisfies $\int_{(0,\infty)} e^{-s\lambda}\, d\rho_{t_1}(\lambda) = h(t_1+s) = 0$ for all $s > 0$. Uniqueness of the Laplace--Stieltjes transform of finite signed Borel measures on $(0,\infty)$ implies $d\rho_{t_1} \equiv 0$, hence $d\nu \equiv 0$ identically on $(0,\infty)$. $\square$

---

## 4. Constructive Sharpness, Multi-Point Collocation Counterexample, and Open Boundaries

1. **Why fitting at finitely many scale factors is not a proof (constructive positive $N$-shell collocation).** For $D = \operatorname{diag}(-3,1,2)/\ell_0$ and *excluded* traces $s_\pm \ell_0 = \pm 5/2$ ($C_+ = -1$, $C_- = -71$ in $\kappa=\ell_0=c=1$, matching `R177/FULL_HISTORY_RESULTS.json`), on any finite grid of $N$ distinct scale factors (e.g. $A \in \{1,2,3\}$) the $N\times N$ Cauchy-like kernel matrix $M_{jk} = u_k/\sqrt{m^2 c^2 A_j^2 + u_k^2}$ is invertible. Solving $M\tilde\mu = C_\pm A^2$ and lifting positive (negative) $\tilde\mu_k$ to symmetric antipodal beams along the maximum (minimum) eigenvector of $D$ (which are exact fixed points of the Euler flow $\vec{u}\times D\vec{u}=0$) produces a **strictly positive, zero-flux** finite-energy massive Vlasov distribution matching $A_j^4 D:\pi = C_\pm A_j^2$ to machine precision ($\le 5\times 10^{-13}$) at $A \in \{1,2,3\}$, while failing visibly at every off-grid scale factor ($A = 1.5, 2.5, 4.0, 5.0$).
2. **Sharpness (exact LRS positive massive Einstein--Vlasov realization).** When $D \ne 0$ has two equal eigenvalues ($D = \operatorname{diag}(-2,1,1)/\ell_0$), $s_*(D)\ell_0 = 2$ gives $N = \operatorname{diag}(0,3,3)/(\ell_0 A)$ (LRS Bianchi $\mathrm{VII}_0$ presentation of flat space, ${}^{(3)}\mathrm{Ric} = 0$, $B_\perp(D) := 2(D^2)_{\mathrm{STF}} + s_*(D)D = 0$). A strictly positive multi-shell massive Vlasov distribution on the 8 cube corners $(\pm 1,\pm 1,\pm 1)/\sqrt{3}$ undergoes nontrivial differential shell precession while maintaining $j \equiv 0$, $\pi \equiv 0$, and solving the coupled Einstein--Vlasov system exactly on $[t_0, 3t_0]$.
3. **Open triaxial boundary.** When $D$ has three distinct eigenvalues ($d_1 < d_2 < d_3$), $B_\perp(D) \ne 0$ (specifically $B_\perp(D) = \operatorname{diag}(20/21, -100/21, 80/21)/\ell_0^2$ for $D=\operatorname{diag}(-3,1,2)/\ell_0$). Although late-time $A\to\infty$ survival is excluded ($|\pi_{\mathrm{kin}}| \le \varepsilon_{\mathrm{kin}} = O(A^{-3})$ versus $A^{-2}$), $A^4 B_\perp(D):\pi_{\mathrm{kin}}(t)$ is not conserved along Euler orbits, leaving existence of a triaxial positive Einstein--Vlasov solution at $s = s_*(D)$ on a short bounded interval explicitly open.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-proof", type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_proof.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    args.output_proof.write_text(PROOF_MARKDOWN)
    print(args.output_json)
    print(args.output_proof)


if __name__ == "__main__":
    main()
