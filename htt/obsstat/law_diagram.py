"""Finite HTT law diagrams and explicitly chosen conditional completions.

The source law, full history and a Markov section are distinct objects.  All
probability input is retained, with no silent normalization or support clipping.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from collections import defaultdict, deque
from itertools import combinations
from typing import Mapping, Sequence
import math

import numpy as np
from scipy import sparse as sp

from .law_completion import (LawContext, ResourceLimitError, _array, _compatible_contexts,
                             _name, _number, _probabilities, _tol)


def _variables(values):
    out = tuple(values)
    if len(set(out)) != len(out):
        raise ValueError("variable names must be unique")
    for value in out:
        _name(value, "variable")
    return out


def _label(value):
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("state labels cannot be nonfinite")
    if not (value is None or isinstance(value, (str, int, float, bool))):
        raise TypeError("finite state labels must be real scalars, strings, Boolean labels or explicit None")
    return value


def _states(values, dimension):
    out = tuple(tuple(_label(v) for v in state) for state in values)
    if not out or any(len(state) != dimension for state in out) or len(set(out)) != len(out):
        raise ValueError("states must be nonempty, unique and match the variable schema")
    return out


def _limit(value):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value <= 0:
        raise ValueError("max_states must be a positive integer")
    return int(value)


@dataclass(frozen=True)
class FiniteLaw:
    variables: tuple[str, ...]
    states: tuple[tuple, ...]
    probabilities: np.ndarray
    context: LawContext
    sample_ids: tuple[str, ...] = ()
    sample_weights: tuple[float, ...] = ()
    sample_state_indices: tuple[int, ...] = ()
    model_assumptions: tuple[str, ...] = ()
    tolerance: float = 1e-12

    def __post_init__(self):
        variables = _variables(self.variables)
        states = _states(self.states, len(variables))
        tolerance = _tol(self.tolerance)
        p = _probabilities(self.probabilities, "law mass", tolerance=tolerance)
        if len(states) != p.size or not isinstance(self.context, LawContext):
            raise ValueError("state mass and LawContext are required")
        ids, weights, indices = tuple(self.sample_ids), tuple(self.sample_weights), tuple(self.sample_state_indices)
        if ids or weights or indices:
            if len(ids) != len(weights) or len(ids) != len(indices) or len(set(ids)) != len(ids):
                raise ValueError("sample identity/weight/state-index receipt is inconsistent")
            for value in ids:
                _name(value, "sample ID")
            w = _probabilities(weights, "original sample weights", tolerance=tolerance)
            if any(isinstance(i, bool) or not isinstance(i, (int, np.integer)) or not 0 <= i < len(states) for i in indices):
                raise ValueError("sample support index is invalid")
            grouped = np.array([math.fsum(w[j] for j, i in enumerate(indices) if i == k) for k in range(len(states))])
            if np.max(np.abs(grouped-p), initial=0) > tolerance:
                raise ValueError("aggregated masses must match the unchanged original sample weights")
        for key, value in (("variables", variables), ("states", states), ("probabilities", p),
                           ("sample_ids", ids), ("sample_weights", weights), ("sample_state_indices", indices),
                           ("model_assumptions", tuple(self.model_assumptions)), ("tolerance", tolerance)):
            object.__setattr__(self, key, value)

    @classmethod
    def from_samples(cls, variables, samples, *, context, weights=None, sample_ids=None,
                     max_states=100000, tolerance=1e-12):
        variables = _variables(variables)
        samples = tuple(tuple(_label(v) for v in row) for row in samples)
        if not samples or any(len(row) != len(variables) for row in samples):
            raise ValueError("samples must be nonempty and match the variable schema")
        max_states = _limit(max_states)
        n = len(samples)
        w = np.full(n, 1.0/n) if weights is None else _probabilities(weights, "sample weights", tolerance=tolerance)
        if len(w) != n:
            raise ValueError("one weight is required per sample")
        ids = tuple(f"row:{j}" for j in range(n)) if sample_ids is None else tuple(sample_ids)
        if len(ids) != n:
            raise ValueError("one sample ID is required per sample")
        index, values, groups, assignments = {}, [], [], []
        for row, mass in zip(samples, w):
            if row not in index:
                if len(values) >= max_states:
                    raise ResourceLimitError("empirical support exceeds max_states")
                index[row] = len(values); values.append(row); groups.append([])
            k = index[row]
            assignments.append(k); groups[k].append(float(mass))
        masses = np.array([math.fsum(g) for g in groups])
        assumptions = ("sample IDs are explicit source IDs",) if sample_ids is not None else ("sample IDs denote input row positions",)
        return cls(variables, tuple(values), masses, context, ids, tuple(float(x) for x in w),
                   tuple(assignments), assumptions, tolerance)

    def as_dict(self, *, include_samples=False):
        out = {"variables": list(self.variables), "states": [list(x) for x in self.states],
               "probabilities": self.probabilities.tolist(), "context": self.context.as_dict(),
               "normalization_residual": math.fsum(self.probabilities)-1.0,
               "model_assumptions": list(self.model_assumptions),
               "original_sample_count": len(self.sample_ids), "physical_completion_admitted": False}
        if include_samples:
            out["sample_ids"] = list(self.sample_ids); out["sample_weights"] = list(self.sample_weights)
            out["sample_state_indices"] = list(self.sample_state_indices)
        return out

    def marginal(self, variables):
        variables = _variables(variables)
        if not set(variables).issubset(self.variables):
            raise ValueError("marginal refers to an absent variable")
        positions = [self.variables.index(v) for v in variables]
        keys, index, groups, state_map = [], {}, [], []
        for state, mass in zip(self.states, self.probabilities):
            key = tuple(state[j] for j in positions)
            if key not in index:
                index[key] = len(keys); keys.append(key); groups.append([])
            k = index[key]; groups[k].append(float(mass)); state_map.append(k)
        p = np.array([math.fsum(g) for g in groups])
        context = replace(self.context, law_id=self.context.law_id+"/marginal["+",".join(variables)+"]")
        receipt = tuple(state_map[i] for i in self.sample_state_indices)
        return FiniteLaw(variables, tuple(keys), p, context, self.sample_ids, self.sample_weights,
                         receipt, self.model_assumptions, self.tolerance)

    def response_matrix(self, variables, *, sparse=False):
        """Deterministic row response and its ordered alphabet, including zero mass.

        ``sparse=True`` returns CSR, avoiding Cartesian dense expansion.  Both
        representations are limited to 10,000,000 stored entries.
        """
        if not isinstance(sparse, bool):
            raise TypeError("sparse must be Boolean")
        target = self.marginal(variables)
        index = {s: i for i, s in enumerate(target.states)}
        positions = [self.variables.index(v) for v in target.variables]
        if len(self.states)*(1 if sparse else len(target.states)) > 10_000_000:
            raise ResourceLimitError("dense response matrix exceeds 10,000,000 entries")
        columns = [index[tuple(state[j] for j in positions)] for state in self.states]
        if sparse:
            return sp.csr_matrix((np.ones(len(columns)), (np.arange(len(columns)), columns)),
                                 shape=(len(self.states), len(target.states))), target.states
        matrix = np.zeros((len(self.states), len(target.states)))
        matrix[np.arange(len(self.states)), columns] = 1.0
        return matrix, target.states


def _law_dict(law: FiniteLaw):
    return dict(zip(law.states, law.probabilities))


def _same_coordinates(p: FiniteLaw, q: FiniteLaw):
    if not isinstance(p, FiniteLaw) or not isinstance(q, FiniteLaw):
        raise TypeError("two FiniteLaw objects are required")
    _compatible_contexts(p.context, q.context)
    if set(p.variables) != set(q.variables):
        raise ValueError("laws must have the same variable schema")
    return q if q.variables == p.variables else q.marginal(p.variables)


def total_variation(p: FiniteLaw, q: FiniteLaw):
    q = _same_coordinates(p, q)
    pd, qd = _law_dict(p), _law_dict(q)
    return math.fsum(abs(float(pd.get(s, 0))-float(qd.get(s, 0))) for s in pd.keys() | qd.keys())/2


def _nonnegative_information(terms):
    value = math.fsum(terms)
    error = 64*np.finfo(float).eps*(1+math.fsum(abs(x) for x in terms))
    if value < -error:
        raise FloatingPointError("negative information exceeds floating roundoff; inspect normalization and inputs")
    # This rounds an analytically nonnegative derived scalar, never raw masses.
    return max(0.0, value)


def relative_entropy(p: FiniteLaw, q: FiniteLaw):
    q = _same_coordinates(p, q)
    qd = _law_dict(q)
    terms = []
    for state, mass in zip(p.states, p.probabilities):
        if mass == 0:
            continue
        other = float(qd.get(state, 0))
        if other == 0:
            return math.inf
        logratio = math.log1p((float(mass)-other)/other) if abs(mass-other) < other/2 else math.log(mass)-math.log(other)
        terms.append(float(mass)*logratio)
    return _nonnegative_information(terms)


def entropy(law: FiniteLaw):
    return -math.fsum(float(p)*math.log(p) for p in law.probabilities if p > 0)


def conditional_mutual_information(law: FiniteLaw, x_variables, y_variables, given=()):
    x, y, z = _variables(x_variables), _variables(y_variables), _variables(given)
    if set(x) & set(y) or set(x) & set(z) or set(y) & set(z):
        raise ValueError("CMI variable blocks must be disjoint")
    if not set(x+y+z).issubset(law.variables):
        raise ValueError("CMI variable is absent")
    if not x or not y:
        return 0.0
    joint = law.marginal(x+y+z)
    pxz, pyz, pz = _law_dict(law.marginal(x+z)), _law_dict(law.marginal(y+z)), _law_dict(law.marginal(z))
    nx, ny = len(x), len(y)
    terms = []
    for state, p in zip(joint.states, joint.probabilities):
        if p == 0:
            continue
        xs, ys, zs = state[:nx], state[nx:nx+ny], state[nx+ny:]
        logratio = math.log(p)+math.log(pz[zs])-math.log(pxz[xs+zs])-math.log(pyz[ys+zs])
        terms.append(float(p)*logratio)
    return _nonnegative_information(terms)


@dataclass(frozen=True)
class ConditionalKernel:
    """Source-a.s. conditional.  Undefined rows are zero plus an explicit mask."""
    source_variables: tuple[str, ...]
    target_variables: tuple[str, ...]
    source_states: tuple[tuple, ...]
    target_states: tuple[tuple, ...]
    matrix: np.ndarray
    defined_rows: np.ndarray
    context: LawContext
    source_probabilities: np.ndarray | None = None
    model_assumptions: tuple[str, ...] = ()
    tolerance: float = 1e-12

    def __post_init__(self):
        source, target = _variables(self.source_variables), _variables(self.target_variables)
        ss, ts = _states(self.source_states, len(source)), _states(self.target_states, len(target))
        matrix = _array(self.matrix, "conditional matrix", 2)
        if matrix.size > 10_000_000:
            raise ResourceLimitError("conditional matrix exceeds 10,000,000 entries")
        defined = np.asarray(self.defined_rows)
        if defined.dtype.kind != "b" or defined.shape != (len(ss),):
            raise ValueError("defined_rows must be an explicit Boolean support mask")
        defined = np.array(defined, copy=True); defined.setflags(write=False)
        if matrix.shape != (len(ss), len(ts)) or np.any(matrix < 0):
            raise ValueError("conditional matrix shape/sign is invalid")
        tolerance = _tol(self.tolerance)
        if np.any(np.abs(matrix[defined].sum(axis=1)-1) > tolerance):
            raise ValueError("supported conditional rows must sum to one")
        if np.any(matrix[~defined] != 0):
            raise ValueError("unassigned null rows must be represented by exact zeros and their support mask")
        original = None
        if self.source_probabilities is not None:
            original = _probabilities(self.source_probabilities, "conditional source law", tolerance=tolerance)
            if original.size != len(ss) or np.any((original > 0) & ~defined):
                raise ValueError("positive source mass requires an assigned conditional row")
        if not isinstance(self.context, LawContext):
            raise TypeError("kernel requires a LawContext")
        for key, val in (("source_variables", source), ("target_variables", target), ("source_states", ss),
                         ("target_states", ts), ("matrix", matrix), ("defined_rows", defined),
                         ("source_probabilities", original), ("model_assumptions", tuple(self.model_assumptions)),
                         ("tolerance", tolerance)):
            object.__setattr__(self, key, val)

    def source_vector(self, source: FiniteLaw):
        _compatible_contexts(source.context, self.context)
        if source.variables != self.source_variables:
            raise ValueError("source variable order differs from kernel source schema")
        positions = {state: j for j, state in enumerate(self.source_states)}
        out = np.zeros(len(self.source_states))
        for state, mass in zip(source.states, source.probabilities):
            if state not in positions:
                if mass > 0:
                    raise ValueError("positive new source state lies outside conditional support")
                continue
            out[positions[state]] = mass
        if np.any((out > 0) & ~self.defined_rows):
            raise ValueError("positive new source mass occupies an unassigned conditional row")
        return out

    def push(self, source: FiniteLaw):
        p = self.source_vector(source)
        result = self.matrix.T@p
        context = replace(self.context, law_id=source.context.law_id+"/kernel_push")
        return FiniteLaw(self.target_variables, self.target_states, result, context,
                         model_assumptions=source.model_assumptions+self.model_assumptions,
                         tolerance=max(source.tolerance, self.tolerance))

    def compose(self, other: "ConditionalKernel"):
        _compatible_contexts(self.context, other.context)
        if self.target_variables != other.source_variables:
            raise ValueError("kernel composition variable schemas do not meet")
        index = {s: i for i, s in enumerate(other.source_states)}
        if len(self.source_states)*len(other.target_states) > 10_000_000:
            raise ResourceLimitError("composed conditional exceeds 10,000,000 entries")
        result = np.zeros((len(self.source_states), len(other.target_states)))
        defined = self.defined_rows.copy()
        for i, row in enumerate(self.matrix):
            if not defined[i]:
                continue
            for state, mass in zip(self.target_states, row):
                if mass == 0:
                    continue
                j = index.get(state)
                if j is None or not other.defined_rows[j]:
                    defined[i] = False; result[i] = 0; break
                result[i] += mass*other.matrix[j]
        original = self.source_probabilities
        if original is not None and np.any((original > 0) & ~defined):
            original = None  # composition exposes the missing rows; push must resolve them
        return ConditionalKernel(self.source_variables, other.target_variables,
                                 self.source_states, other.target_states, result, defined,
                                 self.context, original, self.model_assumptions+other.model_assumptions,
                                 max(self.tolerance, other.tolerance))

    def as_dict(self):
        return {"source_variables": list(self.source_variables), "target_variables": list(self.target_variables),
                "source_states": [list(s) for s in self.source_states], "target_states": [list(s) for s in self.target_states],
                "matrix": self.matrix.tolist(), "defined_rows": self.defined_rows.tolist(),
                "source_probabilities": None if self.source_probabilities is None else self.source_probabilities.tolist(),
                "context": self.context.as_dict(), "model_assumptions": list(self.model_assumptions)}


def disintegrate(joint: FiniteLaw, given, target=None):
    given = _variables(given)
    target = tuple(v for v in joint.variables if v not in given) if target is None else _variables(target)
    if set(given) & set(target) or not set(given+target).issubset(joint.variables):
        raise ValueError("conditional source/target must be disjoint blocks of the joint law")
    source, dest = joint.marginal(given), joint.marginal(target)
    si, ti = {s: i for i, s in enumerate(source.states)}, {s: i for i, s in enumerate(dest.states)}
    sp, tp = [joint.variables.index(v) for v in given], [joint.variables.index(v) for v in target]
    if len(source.states)*len(dest.states) > 10_000_000:
        raise ResourceLimitError("disintegrated conditional exceeds 10,000,000 entries")
    matrix = np.zeros((len(source.states), len(dest.states)))
    for state, mass in zip(joint.states, joint.probabilities):
        i, j = si[tuple(state[k] for k in sp)], ti[tuple(state[k] for k in tp)]
        matrix[i, j] += mass
    defined = source.probabilities > 0
    matrix[defined] /= source.probabilities[defined, None]
    return ConditionalKernel(given, target, source.states, dest.states, matrix, defined,
                             joint.context, source.probabilities,
                             joint.model_assumptions+("conditional obtained from the supplied joint law",), joint.tolerance)


def push(source: FiniteLaw, kernel: ConditionalKernel):
    return kernel.push(source)


def compose(first: ConditionalKernel, second: ConditionalKernel):
    return first.compose(second)


def _tree_order(nodes, edges, root):
    nodes = tuple(nodes)
    if not nodes or len(set(nodes)) != len(nodes):
        raise ValueError("tree nodes must be nonempty and unique")
    edges = tuple(tuple(e) for e in edges)
    if any(len(e) != 2 or e[0] == e[1] or e[0] not in nodes or e[1] not in nodes for e in edges):
        raise ValueError("invalid tree edge")
    if len({frozenset(e) for e in edges}) != len(edges) or len(edges) != len(nodes)-1:
        raise ValueError("edges must form a simple tree")
    root = nodes[0] if root is None else root
    if root not in nodes:
        raise ValueError("tree root is absent")
    adjacent = {n: [] for n in nodes}
    for a, b in edges:
        adjacent[a].append(b); adjacent[b].append(a)
    visited, queue, order = {root}, deque([root]), []
    while queue:
        node = queue.popleft()
        for child in adjacent[node]:
            if child not in visited:
                visited.add(child); queue.append(child); order.append((node, child))
    if len(visited) != len(nodes):
        raise ValueError("tree is disconnected")
    return root, order, adjacent


def _separator_agreement(left: FiniteLaw, right: FiniteLaw, tolerance):
    right = _same_coordinates(left, right)
    ld, rd = _law_dict(left), _law_dict(right)
    for state in ld.keys() | rd.keys():
        a, b = ld.get(state, 0), rd.get(state, 0)
        if (a == 0) != (b == 0):
            raise ValueError("separator support mismatch; positive mass cannot be dropped by tolerance")
        if abs(a-b) > tolerance:
            raise ValueError("separator marginals disagree")


def _join_two(left: FiniteLaw, right: FiniteLaw, *, assumption: str, max_states: int):
    _compatible_contexts(left.context, right.context)
    separator = tuple(v for v in left.variables if v in right.variables)
    sl, sr = left.marginal(separator), right.marginal(separator)
    tolerance = max(left.tolerance, right.tolerance)
    _separator_agreement(sl, sr, tolerance)
    lpos, rpos = [left.variables.index(v) for v in separator], [right.variables.index(v) for v in separator]
    new = tuple(v for v in right.variables if v not in left.variables)
    newpos = [right.variables.index(v) for v in new]
    groups = defaultdict(list)
    for state, mass in zip(right.states, right.probabilities):
        if mass > 0:
            groups[tuple(state[j] for j in rpos)].append((state, float(mass)))
    denominator = _law_dict(sl)
    states, masses = [], []
    for state, mass in zip(left.states, left.probabilities):
        if mass == 0:
            continue
        key = tuple(state[j] for j in lpos)
        candidates = groups[key]
        if len(states)+len(candidates) > max_states:
            raise ResourceLimitError("conditional joint support exceeds max_states")
        for other, othermass in candidates:
            probability = float(mass)*(othermass/denominator[key])
            if probability == 0:
                raise FloatingPointError("positive joint branch underflowed; no support clipping is performed")
            states.append(state+tuple(other[j] for j in newpos)); masses.append(probability)
    assumptions = tuple(dict.fromkeys(left.model_assumptions+right.model_assumptions+(assumption,)))
    context = replace(left.context, law_id=left.context.law_id+"/join["+",".join(new)+"]")
    # Synthesized completion states are not observations with the original draw IDs.
    return FiniteLaw(left.variables+new, tuple(states), np.array(masses), context,
                     model_assumptions=assumptions, tolerance=tolerance)


def join_junction_tree(cliques: Mapping[str, FiniteLaw], edges, *, ci_assumption: str,
                       root=None, max_states=100000):
    _name(ci_assumption, "explicit conditional-independence assumption")
    max_states = _limit(max_states)
    cliques = dict(cliques)
    if not cliques or any(not isinstance(v, FiniteLaw) for v in cliques.values()):
        raise TypeError("cliques must contain finite laws")
    root, order, adjacent = _tree_order(cliques, edges, root)
    variables = set().union(*(set(law.variables) for law in cliques.values()))
    for variable in variables:
        owners = {name for name, law in cliques.items() if variable in law.variables}
        reached, queue = {next(iter(owners))}, deque([next(iter(owners))])
        while queue:
            current = queue.popleft()
            for neighbor in adjacent[current]:
                if neighbor in owners and neighbor not in reached:
                    reached.add(neighbor); queue.append(neighbor)
        if reached != owners:
            raise ValueError(f"running-intersection property fails for variable {variable}")
    result = cliques[root]
    if len(result.states) > max_states:
        raise ResourceLimitError("root clique support exceeds max_states")
    for _, child in order:
        result = _join_two(result, cliques[child], assumption=ci_assumption, max_states=max_states)
    return replace(result, model_assumptions=tuple(dict.fromkeys(result.model_assumptions+(ci_assumption,))))


def join_tree(edge_laws: Mapping[tuple[str, str], FiniteLaw], *, node_laws=None,
              root=None, ci_assumption: str, max_states=100000):
    _name(ci_assumption, "explicit local-Markov assumption")
    max_states = _limit(max_states)
    edge_laws = dict(edge_laws)
    nodes = {} if node_laws is None else dict(node_laws)
    for edge, law in edge_laws.items():
        if len(edge) != 2 or edge[0] == edge[1] or set(law.variables) != set(edge):
            raise ValueError("edge keys must name the two variables of the edge joint law")
        for node in edge:
            marginal = law.marginal((node,))
            if node in nodes:
                _separator_agreement(nodes[node], marginal, max(nodes[node].tolerance, marginal.tolerance))
            else:
                nodes[node] = marginal
    if any(law.variables != (name,) for name, law in nodes.items()):
        raise ValueError("node law must contain exactly its named variable")
    root, order, _ = _tree_order(nodes, edge_laws, root)
    result = nodes[root]
    if len(result.states) > max_states:
        raise ResourceLimitError("root node support exceeds max_states")
    for parent, child in order:
        law = edge_laws.get((parent, child), edge_laws.get((child, parent)))
        result = _join_two(result, law, assumption=ci_assumption, max_states=max_states)
    return replace(result, model_assumptions=tuple(dict.fromkeys(result.model_assumptions+(ci_assumption,))))


def markov_section(law: FiniteLaw, *, order=1, max_states=100000):
    """Return the order-h section from actual h+1 block marginals of a full law."""
    if isinstance(order, (bool, np.bool_)) or not isinstance(order, (int, np.integer)) or order < 0:
        raise ValueError("Markov order must be a nonnegative integer")
    max_states = _limit(max_states)
    n = len(law.variables)
    if n == 0 or order >= n-1:
        if len(law.states) > max_states:
            raise ResourceLimitError("law support exceeds max_states")
        return replace(law, context=replace(law.context, law_id=law.context.law_id+f"/Markov{order}"),
                       model_assumptions=law.model_assumptions+(f"order-{order} section retains the full law",))
    width = int(order)+1
    cliques = {f"block:{i}": law.marginal(law.variables[i:i+width]) for i in range(n-width+1)}
    edges = [(f"block:{i}", f"block:{i+1}") for i in range(len(cliques)-1)]
    result = join_junction_tree(cliques, edges, ci_assumption=f"working order-{order} Markov completion", max_states=max_states)
    return replace(result, context=replace(law.context, law_id=law.context.law_id+f"/Markov{order}"))


def path_information(law: FiniteLaw, *, order=1, max_states=100000):
    section = markov_section(law, order=order, max_states=max_states)
    divergence = relative_entropy(law, section)
    terms = []
    for j in range(max(1, int(order)), len(law.variables)):
        older = law.variables[:max(0, j-int(order))]
        given = law.variables[max(0, j-int(order)):j]
        if older:
            value = conditional_mutual_information(law, (law.variables[j],), older, given)
            terms.append({"variable": law.variables[j], "discarded_history": list(older),
                          "conditioned_on": list(given), "CMI_nats": value})
    total = math.fsum(term["CMI_nats"] for term in terms)
    return {"law_id": law.context.law_id, "section_law_id": section.context.law_id,
            "order": int(order), "KL_nats": divergence, "conditional_information_terms": terms,
            "sum_CMI_nats": total, "KL_identity_residual": divergence-total,
            "path_total_variation": total_variation(law, section),
            "pinsker_bound": min(1.0, math.sqrt(divergence/2)),
            "law_kind": law.context.law_kind, "source_id": law.context.source_id,
            "original_support_size": len(law.states), "section_support_size": len(section.states),
            "evidence_status": "numerically_checked", "physical_completion_admitted": False,
            "information_roundoff_policy": "derived negative scalar within64eps error is rounded to zero; raw masses unchanged"}


def _kernel_row_tv(first: ConditionalKernel, second: ConditionalKernel, source_state):
    i = first.source_states.index(source_state)
    if source_state not in second.source_states:
        raise ValueError("comparison conditional lacks a positive-prefix source state")
    j = second.source_states.index(source_state)
    if not first.defined_rows[i] or not second.defined_rows[j]:
        raise ValueError("kernel error is unresolved on a positive-prefix source state")
    a, b = dict(zip(first.target_states, first.matrix[i])), dict(zip(second.target_states, second.matrix[j]))
    return math.fsum(abs(float(a.get(s, 0))-float(b.get(s, 0))) for s in a.keys() | b.keys())/2


def dobrushin_coefficient(kernel: ConditionalKernel):
    if not np.all(kernel.defined_rows):
        return 1.0  # worst case over unassigned stochastic rows
    return max((float(np.sum(np.abs(a-b))/2) for a, b in combinations(kernel.matrix, 2)), default=0.0)


def connection_error(initial: FiniteLaw, reference_kernels: Sequence[ConditionalKernel],
                     comparison_kernels: Sequence[ConditionalKernel], *, observable=None, history=False):
    """Ordered telescoping bound on fully specified reachable hybrid paths.

    Every K-prefix/L-suffix path must have assigned comparison rows.  If such a
    row is absent or undefined, the returned status is unresolved and numerical
    bounds are None.  No arbitrary stochastic completion is inferred.  With
    history=True the resolved calculation uses the uncontracted path bound.
    """
    ks, ls = tuple(reference_kernels), tuple(comparison_kernels)
    if not ks or len(ks) != len(ls):
        raise ValueError("two nonempty kernel chains of equal length are required")
    prefix, errors, taus = initial, [], []
    # Union of supports of all single-switch K-prefix/L-suffix hybrids.  This
    # includes the pure comparison chain and can contain states in neither
    # pure chain.  Track support directly so tiny positive paths are not lost
    # through multiplication underflow.
    hybrid_sources = {state for state, mass in zip(initial.states, initial.probabilities) if mass > 0}
    for step, (k, l) in enumerate(zip(ks, ls)):
        _compatible_contexts(k.context, l.context)
        if k.source_variables != l.source_variables or k.target_variables != l.target_variables:
            raise ValueError("compared kernels have different schemas")
        k.source_vector(prefix)
        index = {state: j for j, state in enumerate(l.source_states)}
        unresolved = []
        for state in hybrid_sources:
            row = index.get(state)
            if row is None or not l.defined_rows[row]:
                unresolved.append({"state": list(state), "reason":
                    "undeclared_source_state" if row is None else "undefined_conditional_row"})
        if unresolved:
            return {"status": "unresolved", "unresolved_reason": "reachable_comparison_suffix_row_unassigned",
                    "unresolved_step": step, "unresolved_states": sorted(unresolved, key=lambda item: repr(item["state"])),
                    "averaged_kernel_TV": errors, "comparison_Dobrushin": taus,
                    "terminal_probability_bound": None, "path_probability_bound": None,
                    "observable_error_bound": None, "observable_scope": "history" if history else "terminal",
                    "oscillation": None, "source_id": initial.context.source_id,
                    "unassigned_suffix_rows": True, "evidence_status": "unresolved"}
        error = math.fsum(float(m)*_kernel_row_tv(k, l, state)
                          for state, m in zip(prefix.states, prefix.probabilities) if m > 0)
        errors.append(error); taus.append(dobrushin_coefficient(l)); prefix = k.push(prefix)
        propagated = {state for source in hybrid_sources
                      for state, mass in zip(l.target_states, l.matrix[index[source]]) if mass > 0}
        hybrid_sources = propagated | {state for state, mass in zip(prefix.states, prefix.probabilities) if mass > 0}
    if observable is None:
        oscillation = 1.0
    else:
        values = _array(observable, "terminal observable values", 1)
        if history:
            # For a supplied finite history test class only its actual range is used.
            if values.size == 0:
                raise ValueError("observable values must be nonempty")
        elif values.size != len(ks[-1].target_states):
            raise ValueError("terminal observable must match the terminal state alphabet")
        elif set(ks[-1].target_states) != set(ls[-1].target_states):
            raise ValueError("terminal observable requires a common terminal state alphabet; values on comparison-only states are absent")
        oscillation = float(np.max(values)-np.min(values))
    weighted = math.fsum(errors[j]*math.prod(taus[j+1:]) for j in range(len(errors)))
    result = {"status": "resolved", "averaged_kernel_TV": errors, "comparison_Dobrushin": taus,
              "terminal_probability_bound": min(1.0, weighted),
              "path_probability_bound": min(1.0, math.fsum(errors)),
              "observable_error_bound": oscillation*(math.fsum(errors) if history else weighted),
              "observable_scope": "history" if history else "terminal",
              "oscillation": oscillation, "source_id": initial.context.source_id,
              "unassigned_suffix_rows": any(not np.all(k.defined_rows) for k in ls),
              "evidence_status": "numerically_checked"}
    return result


def paired_depth_readout(law: FiniteLaw, reference_variable: str, comparison_variable: str,
                        reference_contract, comparison_contract, *, floor: float,
                        floor_predeclared: bool, f_namespace: str,
                        thresholds=(1.0,), missing_reasons=None):
    """Use the frozen P1 depth function on each pair without losing unknown mass.

    A None value requires a reason keyed by (state_index, variable), unless its
    state label itself is one of the two registered missing-reason strings.
    """
    from .publication_functionals import depth_contrast_g_f
    _name(f_namespace, "F namespace")
    if reference_variable == comparison_variable:
        raise ValueError("two distinct depth variables are required")
    if reference_variable not in law.variables or comparison_variable not in law.variables:
        raise ValueError("depth variable is absent from the joint law")
    # Validate contracts and floor even when every value is missing.
    depth_contrast_g_f(None, None, reference_contract, comparison_contract,
                       floor=floor, floor_predeclared=floor_predeclared)
    ts = tuple(_number(t, "G_F threshold") for t in thresholds)
    if not ts or any(b <= a for a, b in zip(ts, ts[1:])):
        raise ValueError("thresholds must be finite, nonempty and strictly increasing")
    rp, cp = law.variables.index(reference_variable), law.variables.index(comparison_variable)
    missing_reasons = {} if missing_reasons is None else dict(missing_reasons)
    outcomes, known, unmeasured, domain = [], [], [], []
    registered = {"unmeasured_defined", "domain_uncertified"}
    for i, (state, mass) in enumerate(zip(law.states, law.probabilities)):
        vals, reasons = [], []
        for variable, value in ((reference_variable, state[rp]), (comparison_variable, state[cp])):
            if value is None or (isinstance(value, str) and value in registered):
                reason = value if isinstance(value, str) else missing_reasons.get((i, variable))
                if reason not in registered:
                    raise ValueError("missing depth value requires its original typed reason")
                vals.append(None); reasons.append(reason)
            else:
                number = _number(value, "F depth value")
                if not 0 <= number <= 1:
                    raise ValueError("known F depth values must lie in [0,1]")
                if (i, variable) in missing_reasons:
                    raise ValueError("known depth value cannot carry a missing reason")
                vals.append(number)
        value = depth_contrast_g_f(vals[0], vals[1], reference_contract, comparison_contract,
                                   floor=floor, floor_predeclared=floor_predeclared)
        if value is None:
            reason = "domain_uncertified" if "domain_uncertified" in reasons else "unmeasured_defined"
            (domain if reason == "domain_uncertified" else unmeasured).append(float(mass))
            outcomes.append({"state_index": i, "weight": float(mass), "log_G_F": None, "G_F": None, "missing_reason": reason})
        else:
            lg, gf = value; known.append((float(mass), lg, gf))
            outcomes.append({"state_index": i, "weight": float(mass), "log_G_F": lg, "G_F": gf, "missing_reason": None})
    um, dm = math.fsum(unmeasured), math.fsum(domain)
    unknown = um+dm
    tails = [{"threshold": t, "lower": math.fsum(p for p, _, g in known if g > t),
              "upper": min(1.0, math.fsum(p for p, _, g in known if g > t)+unknown),
              "tie_mass": math.fsum(p for p, _, g in known if g == t)} for t in ts]
    complete = unknown == 0
    meanlog = math.fsum(p*lg for p, lg, _ in known) if complete else None
    variance = math.fsum(p*(lg-meanlog)**2 for p, lg, _ in known) if complete else None
    return {"context": law.context.as_dict(), "f_namespace": f_namespace,
            "reference_variable": reference_variable, "comparison_variable": comparison_variable,
            "floor": float(floor), "threshold_rule": "strict_greater_than", "outcomes": outcomes,
            "tails": tails, "known_mass": math.fsum(p for p, _, _ in known),
            "unknown_mass": unknown, "unmeasured_defined_mass": um, "domain_uncertified_mass": dm,
            "mean_log_G_F": meanlog, "variance_log_G_F": variance,
            "physical_completion_admitted": False,
            "moment_scope": "complete joint law" if complete else "unresolved; defined subset is not renormalized"}
