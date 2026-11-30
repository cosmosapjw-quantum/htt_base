"""Finite common-law completion for HTT, preserving source mass and domains.

R152 THEORY equations (2)--(7), (15), (18), (20) are the mathematical contract.
This module evaluates declared finite models.  Numeric feasibility and a supplied
law label do not establish a physical posterior, anchor or domain admission.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from types import MappingProxyType
from typing import Mapping, Sequence
import math

import numpy as np
from scipy import sparse as sp
from scipy.optimize import linprog


_KINDS = frozenset({"working_source", "matched_null", "posterior", "synthetic_fixture",
                    "diagnostic", "compatibility"})
_MISSING = frozenset({"unmeasured_defined", "domain_uncertified"})
_MAX_MATRIX_ENTRIES = 10_000_000


class ResourceLimitError(ValueError):
    """The explicitly bounded finite representation would be too large."""


def _name(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a nonempty string")
    return value


def _number(value, label: str) -> float:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise TypeError(f"{label} must be a finite real number, not a Boolean/string")
    out = float(value)
    if not math.isfinite(out):
        raise ValueError(f"{label} must be finite")
    return out


def _array(value, label: str, ndim: int | None = None) -> np.ndarray:
    if isinstance(value, (list, tuple)) and any(isinstance(x, (bool, np.bool_))
            for x in _flatten_numeric_input(value)):
        raise TypeError(f"{label} must contain real numbers, not Boolean values")
    raw = np.asarray(value)
    if raw.dtype.kind not in "iuf" or raw.dtype.kind == "b":
        raise TypeError(f"{label} must contain real numbers, not Boolean, complex or string values")
    out = np.array(raw, dtype=float, copy=True)
    if ndim is not None and out.ndim != ndim:
        raise ValueError(f"{label} must have {ndim} dimensions")
    if not np.all(np.isfinite(out)):
        raise ValueError(f"{label} must be finite")
    out.setflags(write=False)
    return out


def _flatten_numeric_input(values):
    for value in values:
        if isinstance(value, (list, tuple)):
            yield from _flatten_numeric_input(value)
        else:
            yield value


def _tol(value) -> float:
    result = _number(value, "tolerance")
    if result <= 0 or result >= 1:
        raise ValueError("tolerance must lie in (0,1)")
    return result


def _probabilities(value, label: str, *, tolerance: float = 1e-12) -> np.ndarray:
    out = _array(value, label, 1)
    if out.size == 0 or np.any(out < 0):
        raise ValueError(f"{label} must be nonempty and nonnegative")
    if abs(math.fsum(out)-1.0) > tolerance:
        raise ValueError(f"{label} must sum to one; input is not renormalized")
    return out


def _size(rows: int, columns: int) -> None:
    if rows*columns > _MAX_MATRIX_ENTRIES:
        raise ResourceLimitError("dense constraint matrix exceeds the declared 10,000,000-entry limit")


def _matrix(value, label: str):
    """Copy a real finite matrix to CSR without dense support expansion."""
    if sp.issparse(value):
        if value.dtype.kind not in "iuf":
            raise TypeError(f"{label} must contain real numeric entries")
        out = sp.csr_matrix(value, dtype=float, copy=True)
        out.sum_duplicates(); out.eliminate_zeros(); out.sort_indices()
        if not np.all(np.isfinite(out.data)):
            raise ValueError(f"{label} must be finite")
        if out.nnz > _MAX_MATRIX_ENTRIES:
            raise ResourceLimitError("sparse matrix exceeds the declared 10,000,000-entry limit")
    else:
        raw = _array(value, label, 2)
        _size(*raw.shape)
        out = sp.csr_matrix(raw)
    for buffer in (out.data, out.indices, out.indptr):
        buffer.setflags(write=False)
    return out


def _pad_columns(matrix, added):
    return sp.hstack((matrix, sp.csr_matrix((matrix.shape[0], added))), format="csr")


def _context_rows(kernel, start, n, *, radius_coefficient=None):
    k, candidates = kernel.shape[1], kernel.shape[0]
    middle = sp.csr_matrix((k, start-candidates))
    end = sp.csr_matrix((k, n-start-k))
    identity = -sp.eye(k, format="csr")
    positive = sp.hstack((kernel.T, middle, identity, end), format="csr")
    negative = sp.hstack((-kernel.T, middle, identity, end), format="csr")
    columns = list(range(start, start+k))
    data = [1.0]*k
    if radius_coefficient is not None:
        columns.append(n-1); data.append(radius_coefficient)
    total = sp.csr_matrix((data, ([0]*len(columns), columns)), shape=(1, n))
    return positive, negative, total


def _constraint_pair(matrix, rhs, n: int, label: str):
    if matrix is None and rhs is None:
        return sp.csr_matrix((0, n)), np.empty(0)
    if matrix is None or rhs is None:
        raise ValueError(f"{label} matrix and right-hand side must both be supplied")
    a, b = _matrix(matrix, label), _array(rhs, f"{label} rhs", 1)
    if a.shape != (b.size, n):
        raise ValueError(f"{label} has inconsistent dimensions")
    return a, b


@dataclass(frozen=True)
class LawContext:
    law_id: str
    source_id: str
    law_kind: str = "working_source"
    frame_id: str | None = None
    selection_id: str | None = None
    calibration_id: str | None = None
    carrier_id: str | None = None
    domain_id: str | None = None
    units: str | None = None
    finite_support: str = "exact_finite"

    def __post_init__(self):
        for key in ("law_id", "source_id"):
            _name(getattr(self, key), key)
        if self.law_kind not in _KINDS:
            raise ValueError("unregistered law kind")
        if self.finite_support not in {"exact_finite", "outer_approximation", "inner_grid"}:
            raise ValueError("finite_support must identify exact, outer or inner support")
        for key in ("frame_id", "selection_id", "calibration_id", "carrier_id", "domain_id", "units"):
            if getattr(self, key) is not None:
                _name(getattr(self, key), key)

    def as_dict(self) -> dict:
        return asdict(self)


def _compatible_contexts(left: LawContext, right: LawContext) -> None:
    for key in ("source_id", "law_kind", "frame_id", "selection_id", "calibration_id", "domain_id", "units", "finite_support"):
        if getattr(left, key) != getattr(right, key):
            raise ValueError(f"common-law operation cannot mix {key}")


@dataclass(frozen=True)
class JointWitness:
    witness_id: str
    values: Mapping[str, float | None]
    missing_reasons: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self):
        _name(self.witness_id, "witness_id")
        if not isinstance(self.values, Mapping) or not self.values:
            raise ValueError("witness values must be a nonempty mapping")
        values, reasons = {}, dict(self.missing_reasons)
        if set(reasons)-set(self.values):
            raise ValueError("missing reason without a corresponding field")
        for key, value in self.values.items():
            _name(key, "witness field")
            if value is None:
                if reasons.get(key) not in _MISSING:
                    raise ValueError("every undefined witness value needs a typed missing reason")
                values[key] = None
            else:
                values[key] = _number(value, key)
                if key in reasons:
                    raise ValueError("a measured value cannot also carry a missing reason")
        object.__setattr__(self, "values", MappingProxyType(values))
        object.__setattr__(self, "missing_reasons", MappingProxyType(reasons))


@dataclass(frozen=True)
class CompletionCell:
    cell_id: str
    weight: float
    witnesses: tuple[JointWitness, ...]

    def __post_init__(self):
        _name(self.cell_id, "cell_id")
        weight = _number(self.weight, "cell weight")
        witnesses = tuple(self.witnesses)
        if weight < 0 or not witnesses or any(not isinstance(x, JointWitness) for x in witnesses):
            raise ValueError("a cell needs nonnegative mass and at least one JointWitness")
        if len({x.witness_id for x in witnesses}) != len(witnesses):
            raise ValueError("witness IDs must be unique within a cell")
        object.__setattr__(self, "weight", weight)
        object.__setattr__(self, "witnesses", witnesses)


@dataclass(frozen=True)
class FiniteLawRegion:
    """A bounded nonnegative LP with probability columns and separate auxiliaries.

    Use ``from_constraints`` or ``from_cells``.  The first equality rows retain
    cell mass.  TV slack variables are never exposed as probability candidates.
    Returned bounds are residual-corrected floating weak-dual bounds, with raw
    witnesses and gaps; they are not interval-arithmetic certificates.
    """
    candidate_ids: tuple[str, ...]
    context: LawContext
    A_eq: object
    b_eq: np.ndarray
    A_ub: object
    b_ub: np.ndarray
    cell_names: tuple[str, ...]
    cell_masses: np.ndarray
    cell_of_column: tuple[int, ...]
    auxiliary_upper_bounds: tuple[float, ...] = ()
    witnesses: tuple[JointWitness, ...] = ()
    original_missing_mass: Mapping[str, Mapping[str, float]] = field(default_factory=dict)
    observation_metadata: tuple[dict, ...] = ()
    tolerance: float = 1e-9

    def __post_init__(self):
        ids = tuple(self.candidate_ids)
        if not ids or len(set(ids)) != len(ids):
            raise ValueError("candidate IDs must be nonempty and unique")
        for value in ids:
            _name(value, "candidate ID")
        if not isinstance(self.context, LawContext):
            raise TypeError("a LawContext is required")
        tol = _tol(self.tolerance)
        cells = tuple(self.cell_names)
        masses = _array(self.cell_masses, "cell masses", 1)
        membership = tuple(self.cell_of_column)
        if len(cells) != masses.size or len(set(cells)) != len(cells) or not cells:
            raise ValueError("invalid cell identifiers")
        if np.any(masses < 0) or math.fsum(masses) > 1.0+1e-12:
            raise ValueError("cell masses must be nonnegative with total at most one")
        if len(membership) != len(ids) or any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v < len(cells) for v in membership):
            raise ValueError("each candidate must belong to one declared cell")
        if set(membership) != set(range(len(cells))):
            raise ValueError("each declared cell needs a candidate")
        aux = tuple(_number(v, "auxiliary bound") for v in self.auxiliary_upper_bounds)
        if any(v < 0 for v in aux):
            raise ValueError("auxiliary upper bounds must be nonnegative")
        n = len(ids)+len(aux)
        ae, be = _constraint_pair(self.A_eq, self.b_eq, n, "A_eq")
        au, bu = _constraint_pair(self.A_ub, self.b_ub, n, "A_ub")
        if ae.shape[0] < len(cells):
            raise ValueError("cell mass rows are required")
        expected = sp.csr_matrix((np.ones(len(ids)), (membership, np.arange(len(ids)))), shape=(len(cells), n))
        if (ae[:len(cells)]-expected).nnz or not np.array_equal(be[:len(cells)], masses):
            raise ValueError("first equality rows must preserve the original cell masses")
        if self.witnesses and len(self.witnesses) != len(ids):
            raise ValueError("witness count differs from candidate count")
        for key, value in (("candidate_ids", ids), ("A_eq", ae),
                           ("b_eq", _array(be, "b_eq", 1)), ("A_ub", au),
                           ("b_ub", _array(bu, "b_ub", 1)), ("cell_names", cells),
                           ("cell_masses", masses), ("cell_of_column", membership),
                           ("auxiliary_upper_bounds", aux), ("tolerance", tol)):
            object.__setattr__(self, key, value)
        object.__setattr__(self, "witnesses", tuple(self.witnesses))
        object.__setattr__(self, "original_missing_mass", MappingProxyType({
            key: MappingProxyType(dict(value)) for key, value in self.original_missing_mass.items()}))

    @property
    def n_candidates(self):
        return len(self.candidate_ids)

    @property
    def total_mass(self):
        return math.fsum(self.cell_masses)

    @classmethod
    def from_constraints(cls, candidate_ids, *, context, A_eq=None, b_eq=None,
                         A_ub=None, b_ub=None, total_mass=1.0, tolerance=1e-9):
        ids = tuple(candidate_ids)
        n = len(ids)
        mass = _number(total_mass, "total_mass")
        ae, be = _constraint_pair(A_eq, b_eq, n, "A_eq")
        au, bu = _constraint_pair(A_ub, b_ub, n, "A_ub")
        return cls(ids, context, sp.vstack((sp.csr_matrix(np.ones((1, n))), ae), format="csr"), np.r_[mass, be],
                   au, bu, ("all_mass",), np.array([mass]), (0,)*n, tolerance=tolerance)

    @classmethod
    def from_cells(cls, cells: Sequence[CompletionCell], *, context, A_eq=None,
                   b_eq=None, A_ub=None, b_ub=None, tolerance=1e-9):
        cells = tuple(cells)
        if not cells or any(not isinstance(c, CompletionCell) for c in cells):
            raise TypeError("cells must contain CompletionCell instances")
        if len({c.cell_id for c in cells}) != len(cells):
            raise ValueError("cell IDs must be unique")
        witnesses = tuple(w for c in cells for w in c.witnesses)
        ids = tuple(f"{i}:{c.cell_id}:{w.witness_id}" for i, c in enumerate(cells) for w in c.witnesses)
        membership = tuple(i for i, c in enumerate(cells) for _ in c.witnesses)
        n = len(ids)
        ae, be = _constraint_pair(A_eq, b_eq, n, "A_eq")
        au, bu = _constraint_pair(A_ub, b_ub, n, "A_ub")
        mass_rows = sp.csr_matrix((np.ones(n), (membership, np.arange(n))), shape=(len(cells), n))
        masses = np.array([c.weight for c in cells])
        return cls(ids, context, sp.vstack((mass_rows, ae), format="csr"), np.r_[masses, be], au, bu,
                   tuple(c.cell_id for c in cells), masses, membership,
                   witnesses=witnesses, tolerance=tolerance)

    def with_constraints(self, *, A_eq=None, b_eq=None, A_ub=None, b_ub=None):
        ae, be = _constraint_pair(A_eq, b_eq, self.n_candidates, "new A_eq")
        au, bu = _constraint_pair(A_ub, b_ub, self.n_candidates, "new A_ub")
        padding = len(self.auxiliary_upper_bounds)
        ae = _pad_columns(ae, padding)
        au = _pad_columns(au, padding)
        return replace(self, A_eq=sp.vstack((self.A_eq, ae), format="csr"), b_eq=np.r_[self.b_eq, be],
                       A_ub=sp.vstack((self.A_ub, au), format="csr"), b_ub=np.r_[self.b_ub, bu])

    def _linprog(self, objective):
        return linprog(objective, A_ub=self.A_ub if self.b_ub.size else None,
                       b_ub=self.b_ub if self.b_ub.size else None, A_eq=self.A_eq,
                       b_eq=self.b_eq, bounds=[(0, None)]*self.n_candidates
                       +[(0, v) for v in self.auxiliary_upper_bounds], method="highs")

    def _residual_correction(self, deficit):
        cell_errors = np.zeros(len(self.cell_names))
        for j, i in enumerate(self.cell_of_column):
            cell_errors[i] = max(cell_errors[i], float(deficit[j]), 0.0)
        cell_term = float(np.dot(self.cell_masses, cell_errors))
        aux_errors = np.maximum(deficit[self.n_candidates:], 0.0)
        aux_term = float(np.dot(self.auxiliary_upper_bounds, aux_errors))
        return cell_term+aux_term, cell_errors.tolist(), aux_errors.tolist()

    def _primal_residual(self, x):
        return {"equality": float(np.max(np.abs(self.A_eq@x-self.b_eq), initial=0)),
                "inequality": float(np.max(self.A_ub@x-self.b_ub, initial=0)),
                "nonnegativity": float(max(0, -np.min(x, initial=0))),
                "auxiliary_upper_bound": float(np.max(x[self.n_candidates:]-self.auxiliary_upper_bounds, initial=0))}

    def _farkas(self):
        """Find a bounded numerical separating multiplier, then account for its residual."""
        me, mu = len(self.b_eq), len(self.b_ub)
        objective = np.r_[self.b_eq, -self.b_eq, self.b_ub]
        columns = sp.hstack((-self.A_eq.T, self.A_eq.T, -self.A_ub.T), format="csr")
        matrix = _matrix(sp.vstack((columns, sp.csr_matrix(np.ones((1, 2*me+mu)))), format="csr"), "Farkas matrix")
        result = linprog(objective, A_ub=matrix,
                         b_ub=np.r_[np.zeros(columns.shape[0]), 1.0],
                         bounds=(0, None), method="highs")
        if not result.success:
            return {"status": "not_obtained", "solver_status": int(result.status)}
        y = result.x[:me]-result.x[me:2*me]
        z = np.maximum(result.x[2*me:], 0.0)
        coefficient = self.A_eq.T@y+self.A_ub.T@z
        correction, cells, auxiliaries = self._residual_correction(-coefficient)
        raw = float(self.b_eq@y+self.b_ub@z)
        corrected = raw+correction
        return {"status": "numerically_checked" if corrected < -self.tolerance else "not_separating",
                "equality_dual": y.tolist(), "inequality_dual": z.tolist(),
                "raw_rhs": raw, "residual_correction": correction,
                "bound_on_zero": corrected, "cell_residuals": cells,
                "auxiliary_residuals": auxiliaries,
                "minimum_column_coefficient": float(np.min(coefficient)),
                "roundoff_scope": "floating_residual_check_not_interval_arithmetic"}

    def _maximize(self, coefficients, offset):
        g = np.r_[coefficients, np.zeros(len(self.auxiliary_upper_bounds))]
        result = self._linprog(-g)
        if result.status == 2:
            certificate = self._farkas()
            return {"status": "infeasible" if certificate["status"] == "numerically_checked" else "solver_infeasible_unverified",
                    "farkas_certificate": certificate, "solver_message": result.message}
        if not result.success:
            return {"status": "solver_failure", "solver_status": int(result.status), "solver_message": result.message}
        x = np.asarray(result.x)
        y = -np.asarray(result.eqlin.marginals)
        raw_z = -np.asarray(result.ineqlin.marginals)
        z = np.maximum(raw_z, 0.0)  # choose a nonnegative dual, not altered input data
        coefficient = self.A_eq.T@y+self.A_ub.T@z
        correction, cells, auxiliaries = self._residual_correction(g-coefficient)
        primal = float(offset+g@x)
        raw_dual = float(offset+self.b_eq@y+self.b_ub@z)
        upper = raw_dual+correction
        residual = self._primal_residual(x)
        scale = max(1.0, float(np.max(np.abs(self.b_eq), initial=0)), float(np.max(np.abs(self.b_ub), initial=0)))
        valid = all(v <= self.tolerance*scale for v in residual.values()) and np.all(x >= 0)
        gap = upper-primal
        if gap < -self.tolerance*max(1.0, abs(primal), abs(upper)):
            valid = False
        return {"status": "optimal" if valid else "numerical_failure",
                "upper_bound": upper, "primal_value": primal,
                "witness": x[:self.n_candidates].tolist(),
                "auxiliary_witness": x[self.n_candidates:].tolist(),
                "equality_dual": y.tolist(), "inequality_dual": z.tolist(),
                "raw_inequality_dual": raw_z.tolist(), "raw_dual_value": raw_dual,
                "residual_correction": correction, "cell_dual_residuals": cells,
                "auxiliary_dual_residuals": auxiliaries, "duality_gap": gap,
                "primal_residual": residual, "solver_status": int(result.status),
                "evidence_status": "numerically_checked",
                "roundoff_scope": "floating_residual_check_not_interval_arithmetic"}

    def linear_bounds(self, coefficients, *, offset=0.0):
        coefficients = _array(coefficients, "linear objective", 1)
        if coefficients.size != self.n_candidates:
            raise ValueError("objective must have one coefficient per probability candidate")
        offset = _number(offset, "objective offset")
        upper = self._maximize(coefficients, offset)
        base = {"context": self.context.as_dict(), "candidate_ids": list(self.candidate_ids),
                "total_mass": self.total_mass, "physical_completion_admitted": False,
                "support_scope": self.context.finite_support, "solver": "scipy.optimize.linprog/highs"}
        if upper["status"] != "optimal":
            return {**base, **upper, "lower": None, "upper": None}
        negative = self._maximize(-coefficients, -offset)
        if negative["status"] != "optimal":
            return {**base, "status": negative["status"], "lower": None, "upper": None,
                    "lower_solve": negative, "upper_certificate": upper}
        return {**base, "status": "optimal", "lower": -negative["upper_bound"], "upper": upper["upper_bound"],
                "lower_optimum": -negative["primal_value"], "upper_optimum": upper["primal_value"],
                "lower_witness": negative["witness"], "upper_witness": upper["witness"],
                "lower_certificate": negative, "upper_certificate": upper,
                "lower_certificate_convention": "upper certificate for negative objective; negate bound",
                "evidence_status": "numerically_checked"}

    def feasibility(self):
        result = self._maximize(np.zeros(self.n_candidates), 0.0)
        if result["status"] == "optimal":
            result = {**result, "status": "feasible"}
        return result

    def event_vector_feasibility(self, H, target, *, offset=None):
        h = _matrix(H, "event matrix")
        target = _array(target, "target event vector", 1)
        if h.shape != (target.size, self.n_candidates):
            raise ValueError("event matrix/target shape mismatch")
        fixed = np.zeros(target.size) if offset is None else _array(offset, "event offset", 1)
        if fixed.shape != target.shape:
            raise ValueError("event offset shape mismatch")
        return self.with_constraints(A_eq=h, b_eq=target-fixed).feasibility()

    def events(self, specifications: Sequence["EventSpec"]):
        if not self.witnesses:
            raise ValueError("this region has no attached JointWitness values")
        return EventFamily.from_witnesses(self.witnesses, specifications, candidate_ids=self.candidate_ids)

    def with_contexts(self, observations: Sequence["ContextObservation"]):
        observations = tuple(observations)
        if not observations:
            return self
        if abs(self.total_mass-1) > 1e-12:
            raise ValueError("measurement-kernel contexts require a normalized full law")
        for obs in observations:
            if not isinstance(obs, ContextObservation) or obs.kernel.shape[0] != self.n_candidates:
                raise ValueError("context kernel rows must match probability candidates")
            if obs.source_id != self.context.source_id:
                raise ValueError("context source identity mismatch")
        n0 = self.A_eq.shape[1]
        added = sum(o.observed.size for o in observations)
        n = n0+added
        ae = _pad_columns(self.A_eq, added)
        rows = [_pad_columns(self.A_ub, added)]
        rhs = [self.b_ub]
        aux_bounds = list(self.auxiliary_upper_bounds)
        start = n0
        for obs in observations:
            k = obs.observed.size
            positive, negative, total = _context_rows(obs.kernel, start, n)
            rows.extend((positive, negative, total))
            rhs.extend((obs.observed, -obs.observed, np.array([2*obs.radius])))
            aux_bounds.extend([2*obs.radius]*k)
            start += k
        return replace(self, A_eq=ae, A_ub=sp.vstack(rows, format="csr"), b_ub=np.concatenate(rhs),
                       auxiliary_upper_bounds=tuple(aux_bounds),
                       observation_metadata=self.observation_metadata+tuple(o.as_dict() for o in observations))


@dataclass(frozen=True)
class EventSpec:
    name: str
    field: str
    threshold: float
    namespace: str

    def __post_init__(self):
        for key in ("name", "field", "namespace"):
            _name(getattr(self, key), key)
        object.__setattr__(self, "threshold", _number(self.threshold, "strict threshold"))


class EventFamily:
    """Same-witness strict events, with three-valued truth for typed missingness."""
    def __init__(self, candidate_ids, names, truth, unmeasured, uncertified, metadata):
        self.candidate_ids, self.names = tuple(candidate_ids), tuple(names)
        if len(set(self.names)) != len(self.names) or not self.names:
            raise ValueError("event names must be nonempty and unique")
        shape = (len(self.names), len(self.candidate_ids))
        self.truth = np.array(truth, dtype=np.int8, copy=True)
        self.unmeasured = np.array(unmeasured, dtype=bool, copy=True)
        self.uncertified = np.array(uncertified, dtype=bool, copy=True)
        if any(a.shape != shape for a in (self.truth, self.unmeasured, self.uncertified)) or not np.all(np.isin(self.truth, [-1, 0, 1])):
            raise ValueError("invalid event table")
        for array in (self.truth, self.unmeasured, self.uncertified):
            array.setflags(write=False)
        self.metadata = tuple(dict(m) for m in metadata)

    @classmethod
    def from_witnesses(cls, witnesses, specifications, *, candidate_ids=None):
        witnesses, specs = tuple(witnesses), tuple(specifications)
        if not witnesses or not specs or any(not isinstance(s, EventSpec) for s in specs):
            raise ValueError("typed witnesses and event specifications are required")
        ids = tuple(w.witness_id for w in witnesses) if candidate_ids is None else tuple(candidate_ids)
        if len(ids) != len(witnesses) or len(set(ids)) != len(ids):
            raise ValueError("candidate IDs do not identify the witness columns uniquely")
        truth = np.empty((len(specs), len(witnesses)), dtype=np.int8)
        unmeasured, uncertified = np.zeros_like(truth, dtype=bool), np.zeros_like(truth, dtype=bool)
        for j, spec in enumerate(specs):
            for i, witness in enumerate(witnesses):
                if spec.field not in witness.values:
                    raise ValueError(f"witness lacks event field {spec.field}")
                value = witness.values[spec.field]
                truth[j, i] = -1 if value is None else int(value > spec.threshold)
                reason = witness.missing_reasons.get(spec.field)
                unmeasured[j, i] = reason == "unmeasured_defined"
                uncertified[j, i] = reason == "domain_uncertified"
        return cls(ids, [s.name for s in specs], truth, unmeasured, uncertified,
                   [{**asdict(s), "threshold_rule": "strict_greater_than"} for s in specs])

    def combine(self, name: str, names: Sequence[str], *, operation: str):
        _name(name, "combined event name")
        if name in self.names or operation not in {"and", "or"} or not names:
            raise ValueError("combine needs a new name, operands, and operation and/or")
        indices = [self.names.index(n) for n in names]
        selected = self.truth[indices]
        if operation == "and":
            row = np.where(np.any(selected == 0, axis=0), 0, np.where(np.all(selected == 1, axis=0), 1, -1))
        else:
            row = np.where(np.any(selected == 1, axis=0), 1, np.where(np.all(selected == 0, axis=0), 0, -1))
        return EventFamily(self.candidate_ids, self.names+(name,), np.vstack((self.truth, row)),
                           np.vstack((self.unmeasured, np.any(self.unmeasured[indices], axis=0))),
                           np.vstack((self.uncertified, np.any(self.uncertified[indices], axis=0))),
                           self.metadata+({"name": name, "operation": operation, "operands": list(names)},))

    def bounds(self, region: FiniteLawRegion, name: str):
        if tuple(region.candidate_ids) != self.candidate_ids:
            raise ValueError("event and law-region candidate identities differ")
        j = self.names.index(name)
        row = self.truth[j]
        if np.all(row >= 0):
            result = region.linear_bounds(row.astype(float))
        else:
            lower = region.linear_bounds((row == 1).astype(float))
            upper = region.linear_bounds((row != 0).astype(float))
            if lower["status"] != "optimal" or upper["status"] != "optimal":
                return {"status": "unresolved", "lower_solve": lower, "upper_solve": upper}
            result = {**lower, "upper": upper["upper"], "upper_optimum": upper["upper_optimum"],
                      "upper_witness": upper["upper_witness"], "upper_certificate": upper["upper_certificate"]}
        mass_bounds = {}
        for label, mask in (("unmeasured_defined", self.unmeasured[j] & ~self.uncertified[j]),
                            ("domain_uncertified", self.uncertified[j]),
                            ("unknown", self.unmeasured[j] | self.uncertified[j]),
                            ("undetermined_truth", row < 0)):
            solved = region.linear_bounds(mask.astype(float))
            mass_bounds[label] = {"lower": solved.get("lower"), "upper": solved.get("upper"), "status": solved["status"]}
        return {**result, "event": dict(self.metadata[j]), "missing_mass": mass_bounds,
                "original_missing_mass": {k: dict(v) for k, v in region.original_missing_mass.items()},
                "joint_event_matrix_complete": bool(np.all(self.truth >= 0)),
                "interpretation": "finite_joint_witness_law" if np.all(row >= 0) else "unrestricted_mathematical_completion_of_missing_truth",
                "physical_completion_admitted": False}

    def matrix(self):
        if np.any(self.truth < 0):
            raise ValueError("unresolved event truth does not define an exact joint event matrix")
        return self.truth.astype(float)


def joint_query(region: FiniteLawRegion, events: EventFamily, names=None):
    selected = events.names if names is None else tuple(names)
    return {"context": region.context.as_dict(), "events": {n: events.bounds(region, n) for n in selected},
            "joint_event_matrix_complete": bool(np.all(events.truth >= 0)),
            "physical_completion_admitted": False}


def partial_measure_region(measure, *, completions=None, context=None, tolerance=1e-9):
    """Read a frozen P1 PartialMeasure; never fill a domain-uncertified value."""
    from .publication_functionals import PartialMeasure
    if not isinstance(measure, PartialMeasure):
        raise TypeError("a typed HTT PartialMeasure is required")
    source = measure.draws[0].input_sha256
    if context is None:
        context = LawContext("partial:"+source, source, "diagnostic", frame_id=measure.draws[0].congruence_id)
    if context.law_kind != "diagnostic" or context.source_id != source:
        raise ValueError("P1 PartialMeasure retains its diagnostic source identity")
    if context.frame_id != measure.draws[0].congruence_id:
        raise ValueError("P1 congruence identity must be retained")
    completions = {} if completions is None else dict(completions)
    if set(completions)-{d.sample_id for d in measure.draws}:
        raise ValueError("completion refers to an unknown sample ID")
    cells, original = [], {name: {r: 0.0 for r in _MISSING} for name in ("Q", "F", "G_F")}
    for draw in measure.draws:
        values = {"Q": draw.q, "F": draw.f, "G_F": draw.g_f}
        supplied = tuple(completions.get(draw.sample_id, (JointWitness("original", values, draw.missing_reasons),)))
        for witness in supplied:
            if not isinstance(witness, JointWitness) or set(witness.values) != set(values):
                raise ValueError("partial completions must preserve the Q/F/G_F field schema")
            for name, value in values.items():
                new = witness.values[name]
                reason = draw.missing_reasons.get(name)
                if value is not None and new != value:
                    raise ValueError("a completion cannot change an already measured value")
                if reason == "domain_uncertified" and (new is not None or witness.missing_reasons.get(name) != reason):
                    raise ValueError("domain-uncertified values cannot be admitted by numeric completion")
                if new is None and witness.missing_reasons.get(name) != reason:
                    raise ValueError("original missing reason must be retained")
                if new is not None and ((name == "F" and not 0 <= new <= 1) or (name == "G_F" and new <= 0)):
                    raise ValueError("completion violates the existing P1 value domain")
        cells.append(CompletionCell(draw.sample_id, draw.weight, supplied))
        for name, reason in draw.missing_reasons.items():
            original[name][reason] += draw.weight
    region = FiniteLawRegion.from_cells(cells, context=context, tolerance=tolerance)
    return replace(region, original_missing_mass=original)


class FixedNuisanceFamily:
    """A union of fixed-nuisance branches, never their implicit convex hull."""
    def __init__(self, branches: Mapping[str, FiniteLawRegion]):
        if not branches:
            raise ValueError("at least one fixed-nuisance branch is required")
        self.branches = MappingProxyType(dict(branches))
        first = next(iter(self.branches.values()))
        for name, region in self.branches.items():
            _name(name, "nuisance branch")
            if not isinstance(region, FiniteLawRegion):
                raise TypeError("branches must be finite law regions")
            _compatible_contexts(first.context, region.context)

    def linear_bounds(self, coefficients, *, offset=0.0):
        out = {}
        for key, region in self.branches.items():
            c = coefficients[key] if isinstance(coefficients, Mapping) else coefficients
            o = offset[key] if isinstance(offset, Mapping) else offset
            out[key] = region.linear_bounds(c, offset=o)
        live = {k: v for k, v in out.items() if v["status"] == "optimal"}
        unresolved = any(v["status"] not in {"optimal", "infeasible"} for v in out.values())
        if unresolved or not live:
            return {"status": "unresolved" if unresolved else "infeasible", "branches": out,
                    "lower": None, "upper": None, "nuisance_semantics": "fixed_global_union"}
        lo = min(live, key=lambda k: live[k]["lower"])
        hi = max(live, key=lambda k: live[k]["upper"])
        return {"status": "optimal", "lower": live[lo]["lower"], "upper": live[hi]["upper"],
                "lower_branch": lo, "upper_branch": hi, "branches": out,
                "nuisance_semantics": "fixed_global_union", "joint_convexification": False}

    def event_vector_feasibility(self, matrices: Mapping[str, object], target, *, offsets=None):
        out = {key: region.event_vector_feasibility(matrices[key], target,
               offset=None if offsets is None else offsets[key]) for key, region in self.branches.items()}
        live = [k for k, r in out.items() if r["status"] == "feasible"]
        status = "feasible" if live else ("infeasible" if all(r["status"] == "infeasible" for r in out.values()) else "unresolved")
        return {"status": status, "feasible_branches": live, "branches": out,
                "nuisance_semantics": "fixed_global_union", "joint_convexification": False}


def tv_confidence_radius(alphabet_size: int, sample_size: int, alpha: float, *, iid_statement: str, method="hoeffding"):
    """Per-context alpha allocation; cross-context independence is unnecessary."""
    _name(iid_statement, "explicit iid statement")
    for value, name in ((alphabet_size, "alphabet_size"), (sample_size, "sample_size")):
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
    alpha = _number(alpha, "alpha")
    if not 0 < alpha < 1 or method not in {"hoeffding", "weissman"}:
        raise ValueError("invalid alpha or radius method")
    if alphabet_size == 1:
        return 0.0
    log_factor = alphabet_size*math.log(2.0)
    if method == "weissman":
        log_factor += math.log1p(-math.exp((1-alphabet_size)*math.log(2.0)))
    return min(1.0, math.sqrt((log_factor-math.log(alpha))/(2*sample_size)))


@dataclass(frozen=True)
class ContextObservation:
    name: str
    kernel: object
    observed: np.ndarray
    radius: float
    source_id: str
    meaning: str = "compatibility"
    iid_statement: str | None = None
    sample_size: int | None = None
    alpha: float | None = None
    radius_method: str | None = None

    def __post_init__(self):
        _name(self.name, "context name"); _name(self.source_id, "context source")
        kernel = _matrix(self.kernel, "measurement kernel")
        observed = _probabilities(self.observed, "empirical categorical law")
        if kernel.shape[0] == 0 or kernel.shape[1] != observed.size or np.any(kernel.data < 0):
            raise ValueError("invalid measurement kernel shape or sign")
        if np.any(np.abs(np.asarray(kernel.sum(axis=1)).ravel()-1) > 1e-12):
            raise ValueError("measurement kernel must be row stochastic; missing selection mass needs a category")
        radius = _number(self.radius, "TV radius")
        if not 0 <= radius <= 1 or self.meaning not in {"compatibility", "iid_confidence"}:
            raise ValueError("invalid radius or context meaning")
        if self.meaning == "iid_confidence":
            expected = tv_confidence_radius(observed.size, self.sample_size, self.alpha,
                                            iid_statement=self.iid_statement, method=self.radius_method)
            if radius != expected:
                raise ValueError("iid confidence radius conflicts with its declared calculation")
        elif any(x is not None for x in (self.iid_statement, self.sample_size, self.alpha, self.radius_method)):
            raise ValueError("compatibility radii do not acquire an iid confidence interpretation")
        object.__setattr__(self, "kernel", kernel); object.__setattr__(self, "observed", observed)
        object.__setattr__(self, "radius", radius)

    @classmethod
    def from_iid_counts(cls, name, kernel, counts, *, source_id, alpha, iid_statement, method="hoeffding", kernel_fixed: bool):
        if kernel_fixed is not True:
            raise ValueError("the iid confidence theorem requires a fixed measurement kernel")
        raw = np.asarray(counts)
        if raw.ndim != 1 or raw.dtype.kind not in "iu" or raw.size == 0 or np.any(raw < 0):
            raise ValueError("iid outcome counts must be nonnegative integers")
        n = sum(int(x) for x in raw)
        if n <= 0:
            raise ValueError("iid counts need a positive sample size")
        radius = tv_confidence_radius(raw.size, n, alpha, iid_statement=iid_statement, method=method)
        return cls(name, kernel, raw.astype(float)/n, radius, source_id, "iid_confidence",
                   iid_statement, n, alpha, method)

    def as_dict(self):
        return {"name": self.name, "source_id": self.source_id, "meaning": self.meaning,
                "observed": self.observed.tolist(), "radius": self.radius,
                "sample_size": self.sample_size, "alpha": self.alpha,
                "iid_statement": self.iid_statement, "radius_method": self.radius_method}


def context_region(base: FiniteLawRegion, observations: Sequence[ContextObservation]):
    observations = tuple(observations)
    if observations and all(o.meaning == "iid_confidence" for o in observations):
        if sum(o.alpha for o in observations) >= 1:
            raise ValueError("sum of per-context alpha allocations must be less than one")
    return base.with_contexts(observations)


def compatibility_radius(base: FiniteLawRegion, observations: Sequence[ContextObservation]):
    """Minimum max TV/radius; zero-radius contexts remain exact constraints."""
    observations = tuple(observations)
    if not observations or abs(base.total_mass-1) > 1e-12:
        raise ValueError("compatibility needs contexts and a normalized base law")
    for o in observations:
        if o.kernel.shape[0] != base.n_candidates or o.source_id != base.context.source_id:
            raise ValueError("context support/source mismatch")
    n0 = base.A_eq.shape[1]
    slack_count = sum(o.observed.size for o in observations)
    n = n0+slack_count+1
    rcol = n-1
    ae = _pad_columns(base.A_eq, slack_count+1)
    rows = [_pad_columns(base.A_ub, slack_count+1)]; rhs = [base.b_ub]
    start = n0
    for o in observations:
        k = o.observed.size
        pos, neg, total = _context_rows(o.kernel, start, n, radius_coefficient=-2*o.radius)
        rows.extend((pos, neg, total)); rhs.extend((o.observed, -o.observed, [0.0])); start += k
    objective = np.zeros(n); objective[rcol] = 1
    au, bu = _matrix(sp.vstack(rows, format="csr"), "compatibility constraints"), np.concatenate(rhs)
    bounds = ([(0, None)]*base.n_candidates
              +[(0, upper) for upper in base.auxiliary_upper_bounds]
              +[(0, None)]*(slack_count+1))
    solved = linprog(objective, A_ub=au, b_ub=bu, A_eq=ae, b_eq=base.b_eq,
                     bounds=bounds, method="highs")
    if solved.status == 2:
        # Positive-radius contexts always admit some finite repair for normalized laws.
        exact = [o for o in observations if o.radius == 0]
        evidence = base.with_contexts(exact).feasibility()
        return {"status": "infeasible" if evidence["status"] == "infeasible" else "solver_infeasible_unverified",
                "minimum_relative_radius": None, "exact_context_evidence": evidence}
    if not solved.success:
        return {"status": "solver_failure", "solver_status": int(solved.status), "minimum_relative_radius": None}
    p = solved.x[:base.n_candidates]
    tvs = [float(np.sum(np.abs(o.kernel.T@p-o.observed))/2) for o in observations]
    base_residual = base._primal_residual(solved.x[:n0])
    residual = max(float(np.max(np.abs(ae@solved.x-base.b_eq), initial=0)),
                   float(np.max(au@solved.x-bu, initial=0)),
                   float(max(0, -np.min(solved.x, initial=0))), *base_residual.values())
    positive_ratios = [v/o.radius for o, v in zip(observations, tvs) if o.radius > 0]
    result_radius = float(solved.x[rcol])
    return {"status": "optimal" if residual <= base.tolerance else "numerical_failure",
            "minimum_relative_radius": result_radius, "witness": p.tolist(),
            "base_auxiliary_witness": solved.x[base.n_candidates:n0].tolist(),
            "base_primal_residual": base_residual,
            "context_TV": dict(zip((o.name for o in observations), tvs)),
            "witness_max_relative_radius": max(positive_ratios, default=0.0),
            "exact_context_max_TV": max([v for o, v in zip(observations, tvs) if o.radius == 0], default=0.0),
            "primal_residual": residual, "evidence_status": "numerically_checked",
            "context": base.context.as_dict(), "physical_completion_admitted": False}
