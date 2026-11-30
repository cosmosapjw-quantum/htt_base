"""Source-typed linear targets and compatible fibers (R152 equations 1--20).

The covariance is supplied in full.  A descriptive working metric stays a
working metric.  A singular covariance requires an explicit authority for its
noise-free subspace; replacing C^{-1} by C^{+} would discard exact observations.
Numerical rank decisions, physical qualification and exact theorems are distinct.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
import hashlib
import json
import math

import numpy as np

__all__ = ["RankPolicy", "NuisanceWhitening", "ReducedModel", "prepare_nuisance",
           "ellipsoid_fiber_support"]


def _array(value, name, ndim=None):
    if np.iscomplexobj(value) or np.asarray(value).dtype.kind == "b":
        raise ValueError(f"{name} must be real numeric, not complex/Boolean")
    try:
        a = np.array(value, dtype=float, copy=True)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite real array") from exc
    if not np.isfinite(a).all() or (ndim is not None and a.ndim != ndim):
        raise ValueError(f"{name} must be finite with ndim={ndim}")
    return a


def _norm(a):
    return float(np.linalg.norm(a)) if a.size else 0.0


def _opnorm(a):
    return float(np.linalg.norm(a, ord=2)) if min(a.shape, default=0) else 0.0


def _readonly(a):
    out = np.array(a, dtype=float, copy=True)
    out.flags.writeable = False
    return out


def _nonempty(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")
    return value.strip()


def _units(value, count, name):
    if isinstance(value, str):
        unit = _nonempty(value, name)
        return tuple(unit for _ in range(count))
    try:
        units = tuple(value)
    except TypeError as exc:
        raise ValueError(f"{name} must explicitly declare {count} units") from exc
    if len(units) != count:
        raise ValueError(f"{name} must contain {count} units")
    return tuple(_nonempty(v, name) for v in units)


def _json_copy(value):
    def numeric(obj):
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, np.generic):
            return obj.item()
        raise TypeError(f"{type(obj).__name__} is not a JSON value")
    return json.loads(json.dumps(value, allow_nan=False, default=numeric))


def _metadata(value, m, q):
    if not isinstance(value, Mapping):
        raise ValueError("source_metadata must be a mapping")
    result = _json_copy(dict(value))
    for k in ("source_id", "frame_id"):
        result[k] = _nonempty(result.get(k), k)
    result["observation_units"] = list(_units(result.get("observation_units"), m, "observation_units"))
    result["nuisance_units"] = list(_units(result.get("nuisance_units"), q, "nuisance_units"))
    return result


def _digest(a):
    a = np.ascontiguousarray(a, dtype="<f8")
    header = json.dumps(list(a.shape), separators=(",", ":")).encode()
    return hashlib.sha256(header+b"\0"+a.tobytes()).hexdigest()


@dataclass(frozen=True)
class RankPolicy:
    """Explicit floating-point guards, not an interval rank certificate.

    The default relative factor is 64*max(shape)*eps.  Projection rank uses
    the unprojected response scale, so a near-nuisance alias is not promoted
    by normalizing its tiny residual column.  atol has the matrix's units.
    """
    rtol: float | None = None
    atol: float = 0.0

    def __post_init__(self):
        for name, v in (("rtol", self.rtol), ("atol", self.atol)):
            if v is not None and (isinstance(v, (bool, np.bool_)) or not math.isfinite(float(v)) or v < 0):
                raise ValueError(f"{name} must be finite and nonnegative")

    def relative(self, shape):
        return float(self.rtol) if self.rtol is not None else 64*max((*shape, 1))*np.finfo(float).eps

    def threshold(self, shape, scale):
        return max(float(self.atol), self.relative(shape)*float(scale))

    def as_dict(self):
        return {"rtol": self.rtol, "atol": float(self.atol),
                "default_rtol": "64*max(shape)*float64_epsilon",
                "status": "declared_numerical_guard_not_exact_rank_certificate"}


def _svd(a, policy, reference_scale=None):
    m, n = a.shape
    if min(m, n):
        u, s, vh = np.linalg.svd(a, full_matrices=True)
    else:
        u, s, vh = np.eye(m), np.empty(0), np.eye(n)
    scale = max(float(s[0]) if len(s) else 0.0, float(reference_scale or 0.0))
    threshold = policy.threshold(a.shape, scale)
    rank = int(np.count_nonzero(s > threshold))
    # np.linalg.svd sorts singular values.  Values below threshold are retained
    # in diagnostics; no input matrix is overwritten or eigenvalue clipped.
    pinv = (vh[:rank].T/s[:rank])@u[:, :rank].T if rank else np.zeros((n, m))
    return {"u": u, "s": s, "vh": vh, "rank": rank, "threshold": threshold,
            "pinv": pinv, "null": vh[rank:].T,
            "discarded_nonzero": bool(np.any(s[rank:] > 0)), "reference_scale": scale}


def _column_complement(a, policy):
    scales = np.linalg.norm(a, axis=0) if a.shape[1] else np.empty(0)
    safe = np.where(scales > 0, scales, 1.0)
    info = _svd(a/safe, policy)
    return info["u"][:, info["rank"]:], info, scales


class NuisanceWhitening:
    """Reusable preparation for one identical B/C/source/unit context.

    Construct using :func:`prepare_nuisance`.  ``solve`` and ``reduce`` do not
    alter their inputs.  The cache identity includes B, C, source metadata,
    covariance semantics, noise-free authority and rank policy.
    """

    def __init__(self, B, C, *, covariance_semantics, source_metadata,
                 rank_policy=None, noise_free_authority=None):
        if covariance_semantics not in ("qualified_covariance", "working_metric"):
            raise ValueError("covariance_semantics must explicitly be qualified_covariance or working_metric")
        if C is None:
            raise ValueError("full covariance/working metric is missing; unknown blocks cannot be zero-filled")
        self.policy = rank_policy if rank_policy is not None else RankPolicy()
        if not isinstance(self.policy, RankPolicy):
            raise TypeError("rank_policy must be RankPolicy")
        B, C = _array(B, "B", 2), _array(C, "C", 2)
        m, q = B.shape
        if C.shape != (m, m):
            raise ValueError("C must be square and match B observation rows")
        self._source_metadata = _metadata(source_metadata, m, q)
        self.covariance_semantics = covariance_semantics
        authority = None if noise_free_authority is None else _nonempty(noise_free_authority, "noise_free_authority")
        cscale = _opnorm(C)
        ctol = self.policy.threshold(C.shape, cscale)
        symmetry_error = _opnorm(C-C.T)
        if symmetry_error > ctol:
            raise ValueError("C is not symmetric at the declared numerical tolerance")
        # Record the supplied matrix and its numerical symmetry error.  The
        # symmetric part is used only after this explicit symmetry admission.
        symmetric = (C+C.T)/2
        eigenvalues, eigenvectors = np.linalg.eigh(symmetric)
        if len(eigenvalues) and eigenvalues[0] < -ctol:
            raise ValueError("C has a negative eigenvalue outside the numerical budget")
        psd = bool(m and eigenvalues[0] <= ctol and authority is not None)
        if m == 0:
            W, Q0 = np.empty((0, 0)), np.empty((0, 0))
            mode = "empty_observation_space"
        elif psd:
            positive = eigenvalues > ctol
            W = eigenvectors[:, positive].T/np.sqrt(eigenvalues[positive])[:, None]
            Q0 = eigenvectors[:, ~positive]
            mode = "semidefinite_with_declared_exact_nullspace"
        else:
            try:
                chol = np.linalg.cholesky(symmetric)
            except np.linalg.LinAlgError as exc:
                raise ValueError("singular covariance requires noise_free_authority; sample-covariance rank is insufficient") from exc
            W, Q0 = np.linalg.solve(chol, np.eye(m)), np.empty((m, 0))
            mode = "positive_definite"

        # Exact equations are E y = E A z.  In the PSD case first solve the
        # nuisance equation B0 eta = y0-A0 z, then profile remaining nuisance.
        B0, Bp = Q0.T@B, W@B
        if Q0.shape[1]:
            # Explicit nuisance-coordinate scaling improves mixed-unit rank.
            scale = np.linalg.norm(B, axis=0) if q else np.empty(0)
            scale = np.where(scale > 0, scale, 1.0)
            B0s, Bps = B0/scale, Bp/scale
            e = _svd(B0s, self.policy)
            E0 = e["u"][:, e["rank"]:]
            Z0 = e["null"]
            correction = Bps@e["pinv"]@Q0.T
            QN, n, nscale = _column_complement(Bps@Z0, self.policy)
            exact = E0.T@Q0.T
        else:
            scale = np.ones(q)
            correction = np.zeros((W.shape[0], m))
            QN, n, nscale = _column_complement(Bp, self.policy)
            exact = np.empty((0, m))
            e = {"rank": 0, "s": np.empty(0), "threshold": 0.0}
        pre = W-correction
        noisy = QN.T@pre
        self.B, self.C = _readonly(B), _readonly(C)
        self.W, self.Q0 = _readonly(W), _readonly(Q0)
        self.exact_operator, self.noisy_operator = _readonly(exact), _readonly(noisy)
        self.noise_correction = _readonly(correction)
        self.m = m
        model_C = (eigenvectors[:, eigenvalues > ctol]*eigenvalues[eigenvalues > ctol])@eigenvectors[:, eigenvalues > ctol].T if psd else symmetric
        noise_cov_error = _opnorm(noisy@model_C@noisy.T-np.eye(noisy.shape[0]))
        self._summary = {
            "schema": "htt.r152.nuisance_whitening.1", "observation_count": m,
            "nuisance_count": q, "covariance_mode": mode,
            "covariance_semantics": covariance_semantics, "noise_free_authority": authority,
            "covariance_eigenvalues": eigenvalues.tolist(), "covariance_rank": int(W.shape[0]),
            "covariance_rank_threshold": ctol, "covariance_symmetry_error": symmetry_error,
            "covariance_null_model_residual": _opnorm(symmetric-model_C),
            "noise_free_channel_count": Q0.shape[1], "exact_constraint_rows": exact.shape[0],
            "noisy_reduced_rows": noisy.shape[0], "exact_nuisance_rank": e["rank"],
            "noisy_nuisance_rank": n["rank"], "nuisance_scaled_singular_values": n["s"].tolist(),
            "nuisance_column_scales": nscale.tolist(), "initial_nuisance_coordinate_scales": scale.tolist(),
            "reduced_noise_covariance_error": noise_cov_error,
            "rank_policy": self.policy.as_dict(), "source_metadata": self.source_metadata,
            "B_sha256": _digest(B), "C_sha256": _digest(C),
            "physical_rank_certificate": False,
        }
        self.cache_key = hashlib.sha256(json.dumps(self._summary, sort_keys=True, allow_nan=False).encode()).hexdigest()
        self._summary["cache_key"] = self.cache_key

    def as_dict(self):
        return _json_copy(self._summary)

    @property
    def source_metadata(self):
        return _json_copy(self._source_metadata)

    def reduce(self, A, y, *, state_units):
        return ReducedModel(self, A, y, state_units=state_units)

    def solve(self, A, y, L, *, state_units, target_units):
        return self.reduce(A, y, state_units=state_units).target(L, target_units=target_units)


def prepare_nuisance(B, C, *, covariance_semantics, source_metadata,
                     rank_policy=None, noise_free_authority=None):
    return NuisanceWhitening(B, C, covariance_semantics=covariance_semantics,
        source_metadata=source_metadata, rank_policy=rank_policy,
        noise_free_authority=noise_free_authority)


class ReducedModel:
    """One response/data pair with Fz=g and identity-covariance b=Mz+e."""

    def __init__(self, plan, A, y, *, state_units):
        A, y = _array(A, "A", 2), _array(y, "y", 1)
        if A.shape[0] != plan.m or y.shape != (plan.m,):
            raise ValueError("A/y observation dimensions do not match the whitening context")
        p = A.shape[1]
        self.plan, self.policy = plan, plan.policy
        self.state_units = _units(state_units, p, "state_units")
        self.A, self.y = _readonly(A), _readonly(y)
        self.F, self.g = plan.exact_operator@A, plan.exact_operator@y
        self.M, self.b = plan.noisy_operator@A, plan.noisy_operator@y
        exact_reference = _opnorm(plan.Q0.T@A)
        fi = _svd(self.F, self.policy, exact_reference)
        self.z0, self.Z = fi["pinv"]@self.g, fi["null"]
        ef = self.g-self.F@self.z0
        etol = self.policy.threshold((plan.m, p), max(_norm(plan.Q0.T@y), _norm(self.g), _opnorm(self.F)*_norm(self.z0)))
        feasible = _norm(ef) <= etol
        self.exact_status = ("compatible_at_declared_tolerance" if feasible else
            ("numerically_unresolved_exact_constraint" if fi["discarded_nonzero"] else "incompatible_exact_constraint"))
        self.exact_feasible = feasible
        self.G, self.d = self.M@self.Z, self.b-self.M@self.z0
        AZ = A@self.Z
        reference = _opnorm(plan.W@AZ)+_opnorm(plan.noise_correction@AZ)
        self.gi = _svd(self.G, self.policy, reference)
        self.beta_hat = self.gi["pinv"]@self.d
        self.center = self.z0+self.Z@self.beta_hat
        self.residual = self.d-self.G@self.beta_hat
        self.nullspace = self.Z@self.gi["null"]
        self._summary = {
            "schema": "htt.r152.reduced_identifiability.1", "whitening_cache_key": plan.cache_key,
            "covariance_semantics": plan.covariance_semantics,
            "state_units": list(self.state_units), "state_dimension": p,
            "F": self.F.tolist(), "g": self.g.tolist(), "M": self.M.tolist(), "b": self.b.tolist(),
            "exact_constraint_status": self.exact_status, "exact_constraint_residual_norm": _norm(ef),
            "exact_constraint_tolerance": etol, "exact_constraint_rank": fi["rank"],
            "noisy_rank_at_tolerance": self.gi["rank"], "singular_values": self.gi["s"].tolist(),
            "rank_threshold": self.gi["threshold"], "unprojected_response_scale": reference,
            "nullspace_basis": self.nullspace.tolist(), "minimum_residual_norm": _norm(self.residual),
            "rank_exact": "not_certified", "source_metadata": plan.source_metadata,
            "rank_policy": self.policy.as_dict(), "A_sha256": _digest(A), "y_sha256": _digest(y),
        }

    def as_dict(self):
        return _json_copy(self._summary)

    def target(self, L, *, target_units):
        L = _array(L, "L", 2)
        if L.shape[1] != self.A.shape[1]:
            raise ValueError("L must match the state dimension")
        units = _units(target_units, L.shape[0], "target_units")
        H = L@self.Z
        defect = H@self.gi["null"]
        # Scale by the original target, not its possibly near-zero restriction
        # to ker F.  Otherwise roundoff in an exactly observed target can be
        # promoted to a spurious hidden component.  Tiny nonzero targets still
        # use their own tiny scale; there is no absolute max(1, ||L||) floor.
        row_norms = np.linalg.norm(L, axis=1)
        tolerances = self.policy.relative(H.shape)*row_norms
        defect_norms = np.linalg.norm(defect, axis=1)
        rows = defect_norms <= tolerances
        descends = bool(np.all(rows))
        estimate = covariance = None
        if not self.exact_feasible:
            status = self.exact_status
        elif not descends:
            status = "numerically_unresolved_target" if self.gi["discarded_nonzero"] else "target_not_estimable"
        else:
            rank = self.gi["rank"]
            coefficients = (H@self.gi["vh"][:rank].T)/self.gi["s"][:rank] if rank else np.zeros((L.shape[0], 0))
            with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
                est = L@self.center
                cov = coefficients@coefficients.T
            if not np.isfinite(est).all() or not np.isfinite(cov).all():
                status = "numerically_unresolved_target_overflow"
            else:
                estimate, covariance = est.tolist(), cov.tolist()
                status = "estimable_at_declared_rank"
        result = {"schema": "htt.r152.linear_target.1", "status": status,
            "target_descends": descends if self.exact_feasible else None,
            "estimable_rows_at_declared_rank": rows.tolist(), "target_units": list(units),
            "target_kernel_residual_norms": defect_norms.tolist(), "target_kernel_tolerances": tolerances.tolist(),
            "estimate": estimate, "covariance": covariance,
            "covariance_semantics": "working_conditional_covariance" if self.plan.covariance_semantics == "working_metric" else "supplied_model_conditional_covariance",
            "physical_parameter_covariance_automatically_qualified": False,
            "physical_Pi": None, "reduction": self.as_dict()}
        return _json_copy(result)

    def interval(self, direction, rho, *, target_unit, boundary_authority=None):
        """Sharp affine residual formula, conditional on the supplied model.

        Near the compatibility boundary the default is unresolved.  A named
        exact-boundary authority may explicitly impose the boundary stratum.
        """
        direction = _array(direction, "direction", 1)
        if direction.shape != (self.A.shape[1],):
            raise ValueError("direction must match state dimension")
        unit = _nonempty(target_unit, "target_unit")
        if isinstance(rho, (bool, np.bool_)) or not math.isfinite(float(rho)) or rho < 0:
            raise ValueError("rho must be finite and nonnegative")
        rho = float(rho)
        result = {"schema": "htt.r152.affine_residual_interval.1", "target_unit": unit,
            "rho": rho, "interval": None, "lower_witness": None, "upper_witness": None,
            "meaning": "deterministic_compatibility", "reduction": self.as_dict(),
            "boundary_authority": boundary_authority}
        if not self.exact_feasible:
            return _json_copy(dict(result, status=self.exact_status))
        minimum = _norm(self.residual)
        tol = self.policy.threshold((len(self.d), self.A.shape[1]), max(rho, minimum, _norm(self.d)))
        if rho < minimum-tol:
            return _json_copy(dict(result, status="empty_fiber", reason="residual_budget_below_minimum"))
        boundary = abs(rho-minimum) <= tol
        if boundary and boundary_authority is None:
            return _json_copy(dict(result, status="boundary_numerically_unresolved", compatibility_tolerance=tol))
        if boundary_authority is not None:
            _nonempty(boundary_authority, "boundary_authority")
        target = self.target(direction[None], target_units=[unit])
        if target["estimate"] is None:
            if target["status"] == "target_not_estimable":
                return _json_copy(dict(result, status="unbounded_target", lower_unbounded=True, upper_unbounded=True))
            return _json_copy(dict(result, status=target["status"]))
        remaining = 0.0 if boundary else math.sqrt((rho-minimum)*(rho+minimum))
        variance = float(target["covariance"][0][0])
        center = float(target["estimate"][0])
        radius = remaining*math.sqrt(variance)
        if variance > 0 and remaining > 0:
            h = direction@self.Z
            coefficients = self.gi["pinv"].T@h
            delta_beta = self.gi["pinv"]@(remaining*coefficients/math.sqrt(variance))
            delta = self.Z@delta_beta
        else:
            delta = np.zeros_like(self.center)
        lo, hi = self.center-delta, self.center+delta
        return _json_copy(dict(result, status="numerically_checked_interval", interval=[center-radius, center+radius],
            lower_witness=lo.tolist(), upper_witness=hi.tolist(),
            lower_residual_norm=_norm(self.M@lo-self.b), upper_residual_norm=_norm(self.M@hi-self.b),
            exact_constraint_witness_residual=_norm(self.F@hi-self.g),
            boundary_stratum_assumed=boundary, covariance_scale=variance))


def ellipsoid_fiber_support(operator, rhs, direction, center, shape, *,
                            source_metadata, state_units, target_unit,
                            rank_policy=None, boundary_authority=None):
    """Support and witnesses of {c+S u: ||u||<=1, operator*z=rhs}.

    Rectangular/singular S and rank-deficient operators are permitted.  The
    source must identify the supplied anchor; no physical unit ball is invented.
    This routine does not assign a probability law or a confidence level.
    """
    policy = RankPolicy() if rank_policy is None else rank_policy
    if not isinstance(policy, RankPolicy):
        raise TypeError("rank_policy must be RankPolicy")
    op, rhs = _array(operator, "operator", 2), _array(rhs, "rhs", 1)
    direction, center, shape = _array(direction, "direction", 1), _array(center, "center", 1), _array(shape, "shape", 2)
    p = len(center)
    if op.shape[1] != p or rhs.shape != (op.shape[0],) or direction.shape != (p,) or shape.shape[0] != p:
        raise ValueError("ellipsoid/operator dimensions disagree")
    units = _units(state_units, p, "state_units")
    _nonempty(target_unit, "target_unit")
    if not isinstance(source_metadata, Mapping):
        raise ValueError("source_metadata must name the supplied anchor")
    meta = _json_copy(dict(source_metadata))
    for key in ("source_id", "anchor_id", "anchor_authority"):
        meta[key] = _nonempty(meta.get(key), key)
    D, t = op@shape, rhs-op@center
    info = _svd(D, policy, _opnorm(op)*_opnorm(shape))
    u0 = info["pinv"]@t
    residual = t-D@u0
    range_tol = policy.threshold(D.shape, max(_norm(rhs), _norm(op@center), _norm(t), _opnorm(D)*_norm(u0)))
    eta = float(u0@u0)
    budget = policy.relative(D.shape)*max(1.0, eta)
    # Conditioning amplifies the error in the minimum-norm center.
    if info["rank"]:
        budget *= max(1.0, info["s"][0]/info["s"][info["rank"]-1])**2
    result = {"schema": "htt.r152.ellipsoid_fiber.1", "source_metadata": meta,
        "state_units": list(units), "target_unit": target_unit, "rank_at_tolerance": info["rank"],
        "singular_values": info["s"].tolist(), "rank_threshold": info["threshold"],
        "range_residual_norm": _norm(residual), "range_tolerance": range_tol,
        "minimum_coordinate_norm_squared": eta, "boundary_budget": budget,
        "support": None, "interval": None, "witness": None, "lower_witness": None,
        "physical_confidence_certificate": False, "boundary_authority": boundary_authority}
    if _norm(residual) > range_tol:
        status = "numerically_unresolved_constraint" if info["discarded_nonzero"] else "empty_fiber"
        return _json_copy(dict(result, status=status, reason="rhs_outside_operator_image_at_declared_rank"))
    if eta > 1+budget:
        return _json_copy(dict(result, status="empty_fiber", reason="anchor_norm_exceeded"))
    boundary = abs(1-eta) <= budget
    if boundary and boundary_authority is None:
        return _json_copy(dict(result, status="boundary_numerically_unresolved"))
    if boundary_authority is not None:
        _nonempty(boundary_authority, "boundary_authority")
    radius = 0.0 if boundary else math.sqrt(1-eta)
    ell = shape.T@direction
    hidden = info["null"]@(info["null"].T@ell)
    hidden_norm = _norm(hidden)
    delta = radius*hidden/hidden_norm if hidden_norm else np.zeros_like(u0)
    upper_u, lower_u = u0+delta, u0-delta
    upper, lower = center+shape@upper_u, center+shape@lower_u
    support, lower_value = float(direction@upper), float(direction@lower)
    # A finite dual witness is available away from a boundary-normal failure.
    dual = None
    if radius > 0 or hidden_norm == 0:
        multiplier = hidden_norm/radius if radius > 0 else 0.0
        v = info["pinv"].T@(ell-multiplier*upper_u)
        dual_value = float(direction@center+v@t)+_norm(ell-D.T@v)
        dual = {"parameter": v.tolist(), "value": dual_value, "gap": dual_value-support}
    return _json_copy(dict(result, status="numerically_checked_fiber", support=support,
        interval=[lower_value, support], witness=upper.tolist(), lower_witness=lower.tolist(),
        upper_coordinate_witness=upper_u.tolist(), lower_coordinate_witness=lower_u.tolist(),
        witness_constraint_residual=_norm(op@upper-rhs), witness_anchor_norm=_norm(upper_u),
        boundary_stratum_assumed=boundary, dual=dual,
        dual_status="finite_numeric_witness" if dual is not None else "finite_attainment_not_asserted"))
