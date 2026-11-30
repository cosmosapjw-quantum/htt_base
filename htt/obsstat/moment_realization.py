"""Exact finite real matrix moment certificates and conditional observations.

One ray has moments of shape (2*d+1,p,p).  ``exact_rational`` preserves declared
rationals; ``exact_binary`` interprets each supplied float16/32/64 bit pattern as
a rational.  No clipping, symmetry averaging, or floating rank threshold occurs.
Certificates concern the supplied tuple, separately from a native continuum law.

The derivation is R152 THEORY/MOMENT_THEORY.md (R152-M3--M16): an even Hamburger
sequence is realizable iff its Hankel matrix is PSD and its lower polynomial
kernel is preserved by the shift.  The compact interval extension additionally
requires both exact Schur range conditions and a nonempty Loewner interval.

SymPy is imported only by an exact operation.  Returned exact matrices are SymPy
matrices; ``to_jsonable`` converts them to reviewable rational/expression strings.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import combinations
from math import comb
from numbers import Integral
import re
import time
from typing import Mapping

import numpy as np

__all__ = [
    "ExactLimits", "MomentInputError", "ResourceLimitError", "as_exact_moments",
    "psd_certificate", "hamburger_realization", "hausdorff_realization",
    "verify_joint_atomic_witness", "conditional_spectrum_envelope",
    "affine_screen_transform", "project_screen_exact", "to_jsonable",
]


class MomentInputError(ValueError):
    """Input representation/domain does not satisfy the declared contract."""


class ResourceLimitError(RuntimeError):
    """A configured computation bound was reached; no scientific verdict follows."""


@dataclass(frozen=True)
class ExactLimits:
    """Small-matrix bounds; wall checking is cooperative, not hard preemption.

    A single SymPy solve cannot be interrupted by this checker.  Dimensions and
    input sizes are checked before that solve; the elapsed budget is checked
    before/after it and between elimination and moment-verification steps.
    """
    max_degree: int = 8
    max_matrix_dim: int = 3
    max_hankel_dim: int = 12
    max_atoms: int = 64
    max_input_bits: int = 4096
    max_work_bits: int = 65536
    max_seconds: float = 30.0

    def __post_init__(self):
        for name in ("max_degree", "max_matrix_dim", "max_hankel_dim", "max_atoms",
                     "max_input_bits", "max_work_bits"):
            value = getattr(self, name)
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or value < 1:
                raise MomentInputError(f"{name} must be a positive integer")
        if (isinstance(self.max_seconds, (bool, np.bool_))
                or not np.isfinite(self.max_seconds) or self.max_seconds <= 0):
            raise MomentInputError("max_seconds must be positive and finite")


def _sympy():
    try:
        import sympy
    except ImportError as exc:
        raise ImportError("exact moment certificates require SymPy") from exc
    return sympy


class _Budget:
    def __init__(self, limits):
        self.limits = limits if limits is not None else ExactLimits()
        if not isinstance(self.limits, ExactLimits):
            raise MomentInputError("limits must be ExactLimits")
        self.started = time.monotonic()

    def check(self, matrix=None):
        if time.monotonic() - self.started > self.limits.max_seconds:
            raise ResourceLimitError("cooperative wall-time budget exceeded")
        if matrix is not None:
            for x in matrix:
                if getattr(x, "is_Rational", False):
                    bits = max(abs(int(x.p)).bit_length(), int(x.q).bit_length())
                    if bits > self.limits.max_work_bits:
                        raise ResourceLimitError("intermediate rational bit budget exceeded")


_RATIONAL = re.compile(r"[+-]?\d+(?:/[+-]?\d+)?\Z")


def _rational(value, budget):
    sp = _sympy()
    if isinstance(value, (bool, np.bool_)):
        raise MomentInputError("Boolean values are not moment coefficients")
    if isinstance(value, (float, np.floating, complex, np.complexfloating, sp.Float)):
        raise MomentInputError("exact_rational rejects floating and complex values")
    if isinstance(value, Fraction):
        q = sp.Rational(value.numerator, value.denominator)
    elif isinstance(value, Integral) or isinstance(value, sp.Rational):
        q = sp.Rational(value)
    elif isinstance(value, str) and _RATIONAL.fullmatch(value.strip()):
        try:
            pieces = value.strip().split("/")
            q = sp.Rational(int(pieces[0]), int(pieces[1]) if len(pieces) == 2 else 1)
        except (ValueError, ZeroDivisionError) as exc:
            raise MomentInputError("invalid rational coefficient") from exc
    else:
        raise MomentInputError("exact_rational requires int, Fraction, Rational, or integer-ratio string")
    if q.is_Rational is not True or q.is_finite is not True:
        raise MomentInputError("finite rational coefficient required")
    if max(abs(int(q.p)).bit_length(), int(q.q).bit_length()) > budget.limits.max_input_bits:
        raise ResourceLimitError("input rational bit budget exceeded")
    return q


def _array(value, arithmetic, budget, name):
    sp = _sympy()
    if arithmetic == "exact_binary":
        if not isinstance(value, np.ndarray) or value.dtype.kind != "f" or value.dtype.itemsize > 8:
            raise MomentInputError(f"{name}: exact_binary requires a float16/32/64 ndarray")
        if not np.isfinite(value).all():
            raise MomentInputError(f"{name} must be finite")
        # float16/32 -> float64 is exact. Wider floats are rejected above.
        out = np.empty(value.shape, dtype=object)
        for index in np.ndindex(value.shape):
            num, den = float(value[index]).as_integer_ratio()
            out[index] = _rational(Fraction(num, den), budget)
    elif arithmetic == "exact_rational":
        if isinstance(value, sp.MatrixBase):
            value = value.tolist()
        try:
            raw = np.asarray(value, dtype=object)
        except (TypeError, ValueError) as exc:
            raise MomentInputError(f"{name} must be rectangular") from exc
        out = np.empty(raw.shape, dtype=object)
        for index in np.ndindex(raw.shape):
            out[index] = _rational(raw[index], budget)
    else:
        raise MomentInputError("arithmetic must be exact_rational or exact_binary")
    budget.check()
    return out


def _sequence(value, arithmetic, budget, even=True):
    sp = _sympy()
    # Bound shape before coefficient conversion; inputs larger than the core
    # contract must not create an unbounded exact symbolic matrix first.
    try:
        shape = np.shape(value)
    except (TypeError, ValueError) as exc:
        raise MomentInputError("moments must be a rectangular matrix sequence") from exc
    if (len(shape) != 3 or shape[0] < 1 or shape[1] < 1 or shape[1] != shape[2]
            or (even and shape[0] % 2 != 1)):
        raise MomentInputError("moments must have shape (2*d+1,p,p), p>0" if even
                               else "moments must have shape (K+1,p,p), p>0")
    degree, p = shape[0] - 1, shape[1]
    if degree > budget.limits.max_degree or p > budget.limits.max_matrix_dim:
        raise ResourceLimitError("moment degree or matrix dimension exceeds configured limit")
    if even and p*(degree//2 + 1) > budget.limits.max_hankel_dim:
        raise ResourceLimitError("Hankel dimension exceeds configured limit")
    arr = _array(value, arithmetic, budget, "moments")
    m = tuple(sp.ImmutableMatrix(arr[k].tolist()) for k in range(shape[0]))
    if any(x != x.T for x in m):
        raise MomentInputError("moment matrices must be exactly symmetric")
    return m, p, degree//2


def as_exact_moments(moments, *, arithmetic="exact_rational", limits=None):
    """Convert an even-degree one-ray sequence without altering any value."""
    return _sequence(moments, arithmetic, _Budget(limits))[0]


def _matrix(value, arithmetic, budget, name, square=True):
    sp = _sympy()
    try:
        shape = np.shape(value)
    except (ValueError,TypeError) as exc:
        raise MomentInputError(f"{name} must be rectangular") from exc
    if len(shape) != 2 or min(shape) < 1 or (square and shape[0] != shape[1]):
        raise MomentInputError(f"{name} must be a nonempty {'square ' if square else ''}matrix")
    if max(shape) > budget.limits.max_hankel_dim:
        raise ResourceLimitError(f"{name} dimension exceeds configured limit before conversion")
    arr = _array(value, arithmetic, budget, name)
    if arr.ndim != 2 or min(arr.shape) < 1 or (square and arr.shape[0] != arr.shape[1]):
        raise MomentInputError(f"{name} must be a nonempty {'square ' if square else ''}matrix")
    out = sp.ImmutableMatrix(arr.tolist())
    if square and out != out.T:
        raise MomentInputError(f"{name} must be exactly symmetric")
    return out


def _hankel(m, d, shift=0):
    sp = _sympy()
    return sp.BlockMatrix([[m[i+j+shift] for j in range(d+1)]
                           for i in range(d+1)]).as_explicit()


def _psd(a, budget):
    """Rational Schur elimination; each rejection carries a negative vector."""
    sp = _sympy()
    budget.check(a)
    n = a.rows
    if not n:
        return {"psd": True, "rank": 0, "basis_indices": []}
    for i in range(n):
        if a[i, i] < 0:
            return {"psd": False, "vector": sp.eye(n)[:, i], "quadratic": a[i, i]}
        if a[i, i] == 0:
            for j in range(n):
                if a[i, j] != 0:
                    v = sp.zeros(n, 1)
                    v[i], v[j] = 1, -a[i,j]/(1+abs(a[j,j]))
                    q = (v.T*a*v)[0]
                    if q >= 0:
                        raise ArithmeticError("negative zero-pivot certificate identity failed")
                    return {"psd": False, "vector": v, "quadratic": q}
    choices = [i for i in range(n) if a[i,i] > 0]
    if not choices:
        if a != sp.zeros(n):
            raise ArithmeticError("zero residual identity failed")
        return {"psd": True, "rank": 0, "basis_indices": []}
    i = choices[0]
    rest = [j for j in range(n) if j != i]
    b, pivot = a.extract(rest, [i]), a[i,i]
    sub = _psd(a.extract(rest, rest)-b*b.T/pivot, budget)
    if sub["psd"]:
        return {"psd": True, "rank": 1+sub["rank"],
                "basis_indices": [i]+[rest[j] for j in sub["basis_indices"]]}
    v = sp.zeros(n, 1)
    v[i] = -(b.T*sub["vector"])[0]/pivot
    for k, j in enumerate(rest):
        v[j] = sub["vector"][k]
    q = (v.T*a*v)[0]
    if q != sub["quadratic"] or q >= 0:
        raise ArithmeticError("lifted negative certificate identity failed")
    budget.check(v)
    return {"psd": False, "vector": v, "quadratic": q}


def psd_certificate(matrix, *, arithmetic="exact_rational", limits=None):
    """Exact PSD decision; invalid inputs raise, resource limits stay unresolved."""
    budget = _Budget(limits)
    try:
        a = _matrix(matrix, arithmetic, budget, "matrix")
        if a.rows > budget.limits.max_hankel_dim:
            raise ResourceLimitError("PSD matrix dimension exceeds configured limit")
        out = _psd(a, budget)
        out["status"] = "psd_exact" if out["psd"] else "not_psd_exact"
        return out
    except ResourceLimitError as exc:
        return {"status": "unresolved_resource_limit", "reason": str(exc)}


def _range_solve(a, b, budget):
    sp = _sympy()
    budget.check()
    try:
        x, parameters = a.gauss_jordan_solve(b)
    except ValueError:
        for v in a.nullspace():
            budget.check()
            image = v.T*b
            if image != sp.zeros(1, b.cols):
                return {"soluble": False, "kernel_vector": v, "range_obstruction": image}
        raise ArithmeticError("range inconsistency had no exact null witness")
    x = x.xreplace({v: sp.Integer(0) for v in parameters})
    if a*x != b:
        raise ArithmeticError("range solve failed exact substitution")
    budget.check(x)
    return {"soluble": True, "solution": x}


def _operator(m, x, hcheck, budget):
    sp = _sympy()
    p, d = m[0].rows, (len(m)-1)//2
    h, j = _hankel(m, d), _hankel(m+(x,), d, 1)
    indices = hcheck["basis_indices"]
    r = len(indices)
    if not r:
        if h != sp.zeros(h.rows) or j != sp.zeros(j.rows):
            raise ArithmeticError("zero-rank operator received nonzero data")
        return {"rank": 0, "G": sp.zeros(0), "T": sp.zeros(0), "V": sp.zeros(0,p),
                "basis_indices": [], "all_moment_identities_exact": True,
                "atom_location_count_bound": 0}
    budget.check()
    g = h.extract(indices, indices)
    inverse = g.inv()
    c, t = inverse*h.extract(indices, range(h.cols)), inverse*j.extract(indices, indices)
    v = c[:, :p]
    if h != c.T*g*c or j != c.T*g*t*c or g*t != t.T*g:
        raise ArithmeticError("quotient factorization identity failed")
    power = sp.eye(r)
    for expected in m+(x,):
        budget.check(power)
        if v.T*g*power*v != expected:
            raise ArithmeticError("operator moment identity failed")
        power = power*t
    budget.check()
    return {"rank": r, "G": g, "T": t, "V": v, "basis_indices": indices,
            "all_moment_identities_exact": True, "self_adjoint_metric": "G",
            "atom_location_count_bound": r, "units": "dimensionless log-temperature"}


def _base(arithmetic, metadata, budget):
    if metadata is not None and not isinstance(metadata, Mapping):
        raise MomentInputError("metadata must be a mapping")
    return {"arithmetic": arithmetic, "input_metadata": dict(metadata or {}),
            "full_carrier_status": "not_established", "native_positive_law_status": "not_inferred",
            "resource_limits": asdict(budget.limits)}


def hamburger_realization(moments, *, arithmetic="exact_rational", metadata=None, limits=None):
    """Decide polynomial moment existence on R and construct a rational operator.

    Status is feasible_exact, infeasible_exact, or unresolved_resource_limit.
    A positive result matches only the supplied polynomial tuple. B3/B4 and
    native continuum positivity have separate result fields.
    """
    sp = _sympy()
    budget = _Budget(limits)
    result = _base(arithmetic, metadata, budget)
    try:
        m, p, d = _sequence(moments, arithmetic, budget)
        h = _hankel(m, d)
        hc = _psd(h, budget)
        result.update({"matrix_dimension": p, "moment_degree": 2*d, "support": "real_line"})
        if not hc["psd"]:
            return {**result, "status": "infeasible_exact", "failure": "Hankel_not_PSD",
                    "negative_witness": hc}
        if d:
            low, shifted = _hankel(m, d-1), _hankel(m, d-1, 2)
            for v in low.nullspace():
                budget.check()
                image = shifted*v
                if image != sp.zeros(shifted.rows, 1):
                    return {**result, "status": "infeasible_exact", "failure": "shift_kernel_incompatible",
                            "kernel_vector": v, "shifted_kernel_image": image}
        pairs = [(i,j) for i in range(p) for j in range(i,p)]
        unknowns = sp.symbols(f"r152_x0:{len(pairs)}")
        x = sp.zeros(p)
        for (i,j), variable in zip(pairs, unknowns):
            x[i,j] = x[j,i] = variable
        jmat = _hankel(m+(x,), d, 1)
        equations = [entry for v in h.nullspace() for entry in jmat*v]
        if equations:
            aa, bb = sp.linear_eq_to_matrix(equations, unknowns)
            solutions = sp.linsolve((aa,bb), unknowns)
            if solutions == sp.EmptySet:
                raise ArithmeticError("kernel criterion and extension equations disagree")
            solution = next(iter(solutions))
        else:
            solution = unknowns
        free = set().union(*(v.free_symbols for v in solution))
        replacement = {u: value.xreplace({v: sp.Integer(0) for v in free})
                       for u,value in zip(unknowns,solution)}
        x = x.xreplace(replacement)
        budget.check(x)
        return {**result, "status": "feasible_exact", "next_moment": x,
                "free_extension_choice": "zero free parameters in exact linear system",
                "operator": _operator(m,x,hc,budget)}
    except ResourceLimitError as exc:
        return {**result, "status": "unresolved_resource_limit", "reason": str(exc)}


def _authority(value, name):
    if isinstance(value, str) and value.strip():
        return value
    if isinstance(value, Mapping) and any(isinstance(value.get(k), str) and value[k].strip()
                                          for k in ("source_id", "source", "description")):
        return dict(value)
    raise MomentInputError(f"explicit nonempty {name} required")


def _interval(value, budget):
    if isinstance(value, (str, bytes)):
        raise MomentInputError("interval must contain two explicit rational endpoints")
    try:
        if len(value) != 2:
            raise MomentInputError("interval must contain two endpoints")
        a,b = (_rational(x,budget) for x in value)
    except TypeError as exc:
        raise MomentInputError("interval must contain two endpoints") from exc
    if a > b:
        raise MomentInputError("interval endpoints must satisfy a <= b")
    return a,b


def hausdorff_realization(moments, interval, *, support_authority, arithmetic="exact_rational",
                         metadata=None, limits=None):
    """Exact compact-interval extension, including singular range conditions."""
    sp = _sympy()
    budget = _Budget(limits)
    result = _base(arithmetic, metadata, budget)
    result["support_authority"] = _authority(support_authority,"support_authority")
    try:
        a,b = _interval(interval,budget)
        m,p,d = _sequence(moments,arithmetic,budget)
        result.update({"support_interval": (a,b), "matrix_dimension":p,"moment_degree":2*d})
        h = _hankel(m,d)
        hc = _psd(h,budget)
        if not hc["psd"]:
            return {**result,"status":"infeasible_exact","failure":"Hankel_not_PSD","negative_witness":hc}
        if a == b:
            mismatches = [k for k,mk in enumerate(m) if mk != a**k*m[0]]
            if mismatches:
                return {**result,"status":"infeasible_exact","failure":"collapsed_interval_mismatch",
                        "mismatched_degrees":mismatches}
            lower = upper = a**(2*d+1)*m[0]
        elif not d:
            lower,upper = a*m[0],b*m[0]
        else:
            amin = sp.BlockMatrix([[m[i+j+1]-a*m[i+j] for j in range(d)] for i in range(d)]).as_explicit()
            aplus = sp.BlockMatrix([[b*m[i+j]-m[i+j+1] for j in range(d)] for i in range(d)]).as_explicit()
            bmin = sp.Matrix.vstack(*[m[i+d+1]-a*m[i+d] for i in range(d)])
            bplus = sp.Matrix.vstack(*[b*m[i+d]-m[i+d+1] for i in range(d)])
            solved = []
            for name, aa, bb in (("lower",amin,bmin),("upper",aplus,bplus)):
                check = _psd(aa,budget)
                if not check["psd"]:
                    return {**result,"status":"infeasible_exact","failure":name+"_leading_not_PSD",
                            "negative_witness":check}
                solve = _range_solve(aa,bb,budget)
                if not solve["soluble"]:
                    return {**result,"status":"infeasible_exact","failure":name+"_range_failure",
                            "range_witness":solve}
                solved.append(solve["solution"])
            lower = a*m[2*d]+bmin.T*solved[0]
            upper = b*m[2*d]-bplus.T*solved[1]
        ordered = _psd(upper-lower,budget)
        if not ordered["psd"]:
            return {**result,"status":"infeasible_exact","failure":"empty_next_moment_interval",
                    "lower":lower,"upper":upper,"negative_witness":ordered}
        x = (lower+upper)/2
        jmat = _hankel(m+(x,),d,1)
        if not _psd(jmat-a*h,budget)["psd"] or not _psd(b*h-jmat,budget)["psd"]:
            raise ArithmeticError("Schur interval failed direct localizer substitution")
        return {**result,"status":"feasible_exact","lower":lower,"upper":upper,"next_moment":x,
                "next_moment_order":"Loewner matrix order","exact_range_conditions":True,
                "operator":_operator(m,x,hc,budget)}
    except ResourceLimitError as exc:
        return {**result,"status":"unresolved_resource_limit","reason":str(exc)}


def project_screen_exact(moments, basis, *, arithmetic="exact_rational",
                         basis_arithmetic="exact_rational", limits=None):
    """Return E.T M_k E exactly; E need not be exactly orthonormal.

    This is a forward positivity implication. Positive contracted data do not
    establish positive realizability of the original higher-dimensional tuple.
    """
    budget = _Budget(limits)
    m,p,_ = _sequence(moments,arithmetic,budget)
    e = _matrix(basis,basis_arithmetic,budget,"basis",square=False)
    if e.rows != p or e.cols > budget.limits.max_matrix_dim:
        raise MomentInputError("basis must have p rows and an allowed number of columns")
    return tuple(e.T*mk*e for mk in m)


def affine_screen_transform(moments, *, alpha=1, delta=0, screen=None,
                            arithmetic="exact_rational", map_arithmetic="exact_rational",
                            interval=None, B3=None, B4=None, limits=None):
    """Exact u' = alpha*u + delta and W' = A W A.T for polynomial data.

    The screen matrix has shape (p_out,p_in). B3/B4 form a closed carrier under
    alpha=1 only: B_s' = exp(s*delta)*A B_s A.T. Other alpha with B3/B4 is rejected.
    Supplied interval endpoints are transported; no physical support is inferred.
    """
    sp = _sympy()
    budget = _Budget(limits)
    m,p,_ = _sequence(moments,arithmetic,budget,even=False)
    alpha,delta = _rational(alpha,budget),_rational(delta,budget)
    if alpha == 0:
        raise MomentInputError("alpha must be nonzero")
    a = sp.eye(p) if screen is None else _matrix(screen,map_arithmetic,budget,"screen",square=False)
    if a.cols != p or a.rows > budget.limits.max_matrix_dim:
        raise MomentInputError("screen must have p input columns and allowed output rows")
    out = []
    for k in range(len(m)):
        budget.check()
        value = sum((comb(k,j)*alpha**j*delta**(k-j)*m[j] for j in range(k+1)),sp.zeros(p))
        out.append(a*value*a.T)
    result = {"moments":tuple(out),"alpha":alpha,"delta":delta,"screen":a,
              "positivity_implication":"forward; equivalence requires invertible screen"}
    if interval is not None:
        ends = [alpha*x+delta for x in _interval(interval,budget)]
        result["support_interval"] = tuple(sorted(ends))
    if B3 is not None or B4 is not None:
        if alpha != 1:
            raise MomentInputError("B3/B4 alone are not closed under alpha != 1")
        for label,value,sval in (("B3",B3,3),("B4",B4,4)):
            if value is not None:
                bb = _matrix(value,arithmetic,budget,label)
                if bb.shape != (p,p):
                    raise MomentInputError(f"{label} has wrong shape")
                result[label] = sp.exp(sval*delta)*a*bb*a.T
    return result


def _closed_expression(value,budget):
    """Closed exact real expressions only; strings are parsed as rationals only."""
    sp = _sympy()
    if isinstance(value,sp.Expr) and not isinstance(value,sp.Float):
        if value.has(sp.Float) or value.free_symbols or value.is_real is not True or value.is_finite is not True:
            raise MomentInputError("a closed exact finite real expression is required")
        if value.is_Rational:
            return _rational(value,budget)
        if sp.count_ops(value) > 256:
            raise ResourceLimitError("symbolic expression size exceeds the exact witness budget")
        return value
    return _rational(value,budget)


def _symbolic_array(value,budget,name):
    sp = _sympy()
    if isinstance(value,sp.MatrixBase):
        value = value.tolist()
    try:
        arr = np.asarray(value,dtype=object)
    except (ValueError,TypeError) as exc:
        raise MomentInputError(f"{name} must be rectangular") from exc
    if arr.size > budget.limits.max_atoms*budget.limits.max_matrix_dim**2*9:
        raise ResourceLimitError("symbolic array size exceeds configured limit")
    result = np.empty(arr.shape,dtype=object)
    for index in np.ndindex(arr.shape):
        result[index] = _closed_expression(arr[index],budget)
    budget.check()
    return result


def _zero_state(expression,budget):
    sp = _sympy()
    budget.check()
    value = sp.simplify(expression)
    budget.check()
    return value, value.is_zero


def _symbolic_psd(a,budget):
    sp = _sympy()
    if all(x.is_Rational for x in a):
        return _psd(a,budget)["psd"]
    unresolved = False
    for count in range(1,a.rows+1):
        for indices in combinations(range(a.rows),count):
            budget.check()
            value = sp.simplify(a.extract(indices,indices).det())
            if value.is_nonnegative is False:
                return False
            unresolved |= value.is_nonnegative is not True
    return None if unresolved else True


def _float_array(value,name):
    raw = np.asarray(value)
    if raw.dtype.kind not in "fiu" or raw.dtype.kind == "b" or (raw.dtype.kind == "f" and raw.dtype.itemsize > 8):
        raise MomentInputError(f"{name} requires finite real float64-compatible numeric values")
    try:
        arr = raw.astype(np.float64)
    except (TypeError,ValueError,OverflowError) as exc:
        raise MomentInputError(f"{name} requires real finite values") from exc
    if not np.isfinite(arr).all():
        raise MomentInputError(f"{name} must be finite")
    return arr


def _joint_shapes(m,b3,b4,nodes,weights,budget):
    if (m.ndim != 3 or m.shape[0] != 7 or m.shape[1] < 1 or m.shape[1] != m.shape[2]
            or nodes.ndim != 1 or len(nodes) < 1):
        raise MomentInputError("joint carrier requires moments (7,p,p) and nonempty 1D nodes")
    p,n = m.shape[1],len(nodes)
    if p > budget.limits.max_matrix_dim or n > budget.limits.max_atoms:
        raise ResourceLimitError("joint witness matrix/atom count exceeds configured limit")
    if b3.shape != (p,p) or b4.shape != (p,p) or weights.shape != (n,p,p):
        raise MomentInputError("B3/B4 must be (p,p), weights must be (natoms,p,p)")
    return p,n


def verify_joint_atomic_witness(moments,B3,B4,nodes,weights,*,mode="exact",
                                interval=None,support_authority=None,
                                atol=1e-12,rtol=1e-12,limits=None):
    """Check all M0..M6,B3,B4 using one and the same candidate atom list.

    Exact mode accepts closed exact real SymPy expressions (including log(2))
    and declared rationals, never binary floats. Unknown symbolic predicates
    return unresolved_symbolic. A rejected candidate does not prove that the
    full completion set is empty. Numeric mode reports tolerance diagnostics
    only, even when every constraint matches to the stated tolerance.
    """
    budget = _Budget(limits)
    authority = None if interval is None else _authority(support_authority,"support_authority")
    if mode not in ("exact","numeric"):
        raise MomentInputError("mode must be exact or numeric")
    base = {"mode":mode,"full_carrier_status":"not_established",
            "native_positive_law_status":"not_inferred","same_atoms_and_weights":True,
            "support_authority":authority,"resource_limits":asdict(budget.limits)}
    try:
        if mode == "numeric":
            for name,value in (("atol",atol),("rtol",rtol)):
                if isinstance(value,(bool,np.bool_)) or not np.isfinite(value) or value < 0:
                    raise MomentInputError(f"{name} must be finite and nonnegative")
            m,b3,b4,nn,ww = (_float_array(v,name) for v,name in
                             ((moments,"moments"),(B3,"B3"),(B4,"B4"),(nodes,"nodes"),(weights,"weights")))
            p,n = _joint_shapes(m,b3,b4,nn,ww,budget)
            if (not np.array_equal(m,m.transpose(0,2,1)) or not np.array_equal(b3,b3.T)
                    or not np.array_equal(b4,b4.T) or not np.array_equal(ww,ww.transpose(0,2,1))):
                raise MomentInputError("joint matrices must be exactly symmetric as supplied")
            eigenvalues = np.linalg.eigvalsh(ww)
            scales = np.max(np.abs(ww),axis=(1,2))
            psd_ok = bool(np.all(eigenvalues[:,0] >= -atol-rtol*scales))
            support_ok = True
            if interval is not None:
                ends = _float_array(interval,"interval")
                if ends.shape != (2,) or ends[0] > ends[1]:
                    raise MomentInputError("numeric interval requires two ordered endpoints")
                support_ok = bool(np.all((nn>=ends[0]) & (nn<=ends[1])))
            try:
                with np.errstate(over="raise",invalid="raise",divide="raise"):
                    actual = [np.einsum("n,nij->ij",nn**k,ww) for k in range(7)]
                    actual += [np.einsum("n,nij->ij",np.exp(sval*nn),ww) for sval in (3,4)]
                    expected = list(m)+[b3,b4]
                    residuals = [a-e for a,e in zip(actual,expected)]
                    matches = [bool(np.all(np.abs(r)<=atol+rtol*np.abs(e)))
                               for r,e in zip(residuals,expected)]
            except FloatingPointError:
                return {**base,"status":"unresolved_numerical_overflow"}
            budget.check()
            return {**base,"status":"candidate_matches_numerically" if psd_ok and support_ok and all(matches)
                    else "candidate_failed_numerically","constraint_matches":matches,
                    "maximum_absolute_residuals":[float(np.max(np.abs(r))) for r in residuals],
                    "weight_min_eigenvalues":eigenvalues[:,0],"weight_psd_tolerance_satisfied":psd_ok,
                    "support_satisfied":support_ok,"atol":float(atol),"rtol":float(rtol),
                    "exact_existence_certified":False}
        sp = _sympy()
        m,b3,b4,nn,ww = (_symbolic_array(v,budget,name) for v,name in
                         ((moments,"moments"),(B3,"B3"),(B4,"B4"),(nodes,"nodes"),(weights,"weights")))
        p,n = _joint_shapes(m,b3,b4,nn,ww,budget)
        target = [sp.Matrix(m[k].tolist()) for k in range(7)]
        target += [sp.Matrix(b3.tolist()),sp.Matrix(b4.tolist())]
        wmat = [sp.Matrix(ww[j].tolist()) for j in range(n)]
        unresolved = []
        for index,a in enumerate(target+wmat):
            for value in a-a.T:
                _,zero = _zero_state(value,budget)
                if zero is False:
                    raise MomentInputError("joint matrices must be exactly symmetric")
                if zero is not True:
                    unresolved.append(f"symmetry_{index}")
        for index,w in enumerate(wmat):
            positive = _symbolic_psd(w,budget)
            if positive is False:
                return {**base,"status":"candidate_failed","failure":"nonpositive_atom_weight",
                        "atom_index":index}
            if positive is not True:
                unresolved.append(f"weight_psd_{index}")
        if interval is not None:
            ends = _symbolic_array(interval,budget,"interval")
            if ends.shape != (2,):
                raise MomentInputError("interval requires two endpoints")
            order = sp.simplify(ends[1]-ends[0]).is_nonnegative
            if order is False:
                raise MomentInputError("interval endpoints are reversed")
            if order is not True:
                unresolved.append("interval_order")
            for index,u in enumerate(nn):
                for distance in (u-ends[0],ends[1]-u):
                    sign = sp.simplify(distance).is_nonnegative
                    if sign is False:
                        return {**base,"status":"candidate_failed","failure":"atom_outside_interval",
                                "atom_index":index}
                    if sign is not True:
                        unresolved.append(f"support_{index}")
        actual = [sum((nn[j]**k*wmat[j] for j in range(n)),sp.zeros(p)) for k in range(7)]
        actual += [sum((sp.exp(sval*nn[j])*wmat[j] for j in range(n)),sp.zeros(p)) for sval in (3,4)]
        residuals, failed = [],[]
        for index,(a,e) in enumerate(zip(actual,target)):
            residual = sp.zeros(p)
            for i in range(p):
                for j in range(p):
                    value,zero = _zero_state(a[i,j]-e[i,j],budget)
                    residual[i,j] = value
                    if zero is False:
                        failed.append(index)
                    elif zero is not True:
                        unresolved.append(f"constraint_{index}_{i}_{j}")
            residuals.append(residual)
        if failed:
            return {**base,"status":"candidate_failed","failure":"same_witness_constraint_mismatch",
                    "failed_constraint_indices":sorted(set(failed)),"residuals":residuals}
        if unresolved:
            return {**base,"status":"unresolved_symbolic","unresolved_predicates":sorted(set(unresolved)),
                    "residuals":residuals}
        return {**base,"status":"verified_exact_joint_witness","full_carrier_status":"feasible_exact_same_witness",
                "atom_count":n,"residuals":residuals,"exact_existence_certified":True}
    except ResourceLimitError as exc:
        return {**base,"status":"unresolved_resource_limit","reason":str(exc)}


def conditional_spectrum_envelope(M0,xi,interval,*,support_authority,positive_law_authority,
                                   arithmetic="exact_rational",evaluation="symbolic",limits=None):
    """Conditional supported occupation envelope f(a)M0 <= N(xi) <= f(b)M0.

    f(u)=1/(exp(xi*exp(-u))-1) is increasing for xi>0. Both authorities are
    explicit premises. Bounds are in Loewner order, not entrywise Q/U bounds.
    Float evaluation is not outward-rounded interval arithmetic.
    """
    sp = _sympy()
    budget = _Budget(limits)
    base = {"support_authority":_authority(support_authority,"support_authority"),
            "positive_law_authority":_authority(positive_law_authority,"positive_law_authority"),
            "units":"occupation","matrix_order":"Loewner","native_positive_law_status":"conditional_premise",
            "numeric_outward_rounded":False}
    if evaluation not in ("symbolic","float"):
        raise MomentInputError("evaluation must be symbolic or float")
    try:
        a,b = _interval(interval,budget)
        m0 = _matrix(M0,arithmetic,budget,"M0")
        if m0.rows > budget.limits.max_matrix_dim:
            raise ResourceLimitError("matrix dimension exceeds configured limit")
        check = _psd(m0,budget)
        if not check["psd"]:
            return {**base,"status":"incompatible_mass_matrix","negative_witness":check}
        if evaluation == "symbolic":
            xx = _symbolic_array(xi,budget,"xi")
            if xx.ndim == 0:
                xx = xx.reshape(1)
            if xx.ndim != 1 or len(xx) == 0 or any(x.is_positive is not True for x in xx):
                raise MomentInputError("positive scalar or 1D exact frequencies required")
            low = tuple(m0/(sp.exp(x*sp.exp(-a))-1) for x in xx)
            high = tuple(m0/(sp.exp(x*sp.exp(-b))-1) for x in xx)
            budget.check()
            return {**base,"status":"conditional_analytic_envelope","lower":low,"upper":high,
                    "xi":tuple(xx),"support_interval":(a,b)}
        xx = _float_array(xi,"xi")
        if xx.ndim == 0:
            xx = xx.reshape(1)
        if xx.ndim != 1 or len(xx) == 0 or np.any(xx<=0):
            raise MomentInputError("positive scalar or 1D frequencies required")
        if m0 == sp.zeros(m0.rows):
            zero = np.zeros((len(xx),m0.rows,m0.cols))
            return {**base,"status":"analytic_bound_evaluated_float","lower":zero,"upper":zero.copy(),
                    "xi":xx,"support_interval":(a,b),"coefficient_underflow":False,
                    "zero_measure_identity_used":True}
        try:
            endpoints = np.array([float(a),float(b)])
            mass = np.array(m0,dtype=np.float64)
            with np.errstate(over="raise",invalid="raise",divide="raise",under="ignore"):
                z = np.exp(np.log(xx)[:,None]-endpoints[None,:])
                if np.any(z==0):
                    raise FloatingPointError("centered frequency underflow")
                q = np.exp(-z)
                occupation = q/(-np.expm1(-z))
                low = occupation[:,0,None,None]*mass
                high = occupation[:,1,None,None]*mass
            if not np.isfinite(low).all() or not np.isfinite(high).all():
                raise FloatingPointError("nonfinite bound")
        except (OverflowError,FloatingPointError):
            return {**base,"status":"unresolved_numerical_range"}
        budget.check()
        return {**base,"status":"analytic_bound_evaluated_float","lower":low,"upper":high,
                "xi":xx,"support_interval":(a,b),"coefficient_underflow":bool(np.any(occupation==0))}
    except ResourceLimitError as exc:
        return {**base,"status":"unresolved_resource_limit","reason":str(exc)}


def to_jsonable(value):
    """Serialize exact evidence without evaluating or reparsing expressions."""
    if isinstance(value,Mapping):
        return {str(k):to_jsonable(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [to_jsonable(v) for v in value]
    if isinstance(value,np.ndarray):
        return to_jsonable(value.tolist())
    if isinstance(value,np.generic):
        return to_jsonable(value.item())
    if value is None or isinstance(value,(str,bool,int)):
        return value
    if isinstance(value,float):
        if not np.isfinite(value):
            raise ValueError("cannot serialize nonfinite floating evidence")
        return value
    if isinstance(value,Fraction):
        return str(value)
    sp = _sympy()
    if isinstance(value,sp.MatrixBase):
        return [[str(value[i,j]) for j in range(value.cols)] for i in range(value.rows)]
    if isinstance(value,sp.Basic):
        return str(value)
    raise TypeError(f"unsupported evidence value {type(value).__name__}")
