#!/usr/bin/env python3
"""Bounded R152 R2--R5 constructive checks; rational/symbolic fixtures only.

This is an executable theory prototype, not an htt_base production consumer.
It writes only beside this file. No data, native solver or remote repository is used.
"""
from __future__ import annotations

from itertools import combinations, product
from pathlib import Path
import hashlib
import json
import platform

import sympy as s

R = s.Rational
HERE = Path(__file__).resolve().parent
records: list[dict[str, object]] = []


def exact_json(value):
    if isinstance(value, dict):
        return {str(k): exact_json(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [exact_json(v) for v in value]
    if isinstance(value, (str, bool, int)) or value is None:
        return value
    return str(value)


def record(name, assertion, condition, actual=None):
    ok = bool(condition)
    records.append(dict(name=name, assertion=assertion, passed=ok,
                        actual=exact_json(actual)))
    if not ok:
        raise AssertionError(name)


def simp(x):
    return s.simplify(s.expand_log(x, force=True))


def exact_vertices(a, b):
    """Enumerate basic feasible points of a small bounded {x>=0: Ax=b}.

    The caller supplies mass rows making the feasible set bounded. Enumeration is
    intentionally limited to the tiny examples in this file, not a scalable LP.
    """
    a, b = s.Matrix(a), s.Matrix(b)
    rank = a.rank()
    if rank == 0:
        raise ValueError("this bounded prototype requires a nonzero mass row")
    if a.row_join(b).rank() != rank:
        return ()
    pivot_rows = tuple(a.T.rref()[1])
    ar, br = a[list(pivot_rows), :], b[list(pivot_rows), :]
    out = set()
    for cols in combinations(range(a.cols), rank):
        basis = ar[:, list(cols)]
        if basis.det() == 0:
            continue
        solved = basis.inv() * br
        if any(v < 0 for v in solved):
            continue
        x = s.zeros(a.cols, 1)
        for j, v in zip(cols, solved):
            x[j] = v
        if a * x == b:
            out.add(tuple(x))
    return tuple(sorted(out))


def linear_bounds(vertices, objective):
    if not vertices:
        raise ValueError("infeasible region has no probability interval")
    values = [sum(c*x for c, x in zip(objective, p)) for p in vertices]
    return min(values), max(values)


def marginal(law, positions):
    out = {}
    for state, mass in law.items():
        key = tuple(state[j] for j in positions)
        out[key] = out.get(key, s.S.Zero) + mass
    return {k: simp(v) for k, v in out.items() if v != 0}


def tv(p, q):
    return simp(sum(abs(p.get(x, 0)-q.get(x, 0)) for x in set(p) | set(q))/2)


def entropy(p):
    return simp(-sum(v*s.log(v) for v in p.values() if v))


def kl(p, q):
    if any(v and q.get(x, 0) == 0 for x, v in p.items()):
        return s.oo
    return simp(sum(v*s.log(v/q[x]) for x, v in p.items() if v))


def clique_join(left_vars, left, right_vars, right):
    """Conditional-independent join of two supplied finite clique laws."""
    separator = tuple(v for v in left_vars if v in right_vars)
    lp = tuple(left_vars.index(v) for v in separator)
    rp = tuple(right_vars.index(v) for v in separator)
    sl, sr = marginal(left, lp), marginal(right, rp)
    if sl != sr:
        raise ValueError("separator marginals disagree")
    new = tuple(v for v in right_vars if v not in left_vars)
    positions = tuple(right_vars.index(v) for v in new)
    out = {}
    for a, pa in left.items():
        for b, pb in right.items():
            sa, sb = tuple(a[j] for j in lp), tuple(b[j] for j in rp)
            if sa != sb:
                continue
            denominator = sl.get(sa, s.S.Zero)
            if denominator == 0:
                if pa != 0 or pb != 0:
                    raise AssertionError("positive mass at a zero separator")
                continue
            key = a + tuple(b[j] for j in positions)
            out[key] = simp(pa*pb/denominator)
    return left_vars + new, {k: v for k, v in out.items() if v}


def partial_conditional(joint, source_states, target_states):
    p = {x: sum(joint.get((x, y), 0) for y in target_states)
         for x in source_states}
    kernel = {
        x: None if p[x] == 0 else {y: joint.get((x, y), 0)/p[x]
                                   for y in target_states}
        for x in source_states
    }
    return p, kernel


def apply_supported(p, kernel, target_states):
    out = {y: s.S.Zero for y in target_states}
    for x, mass in p.items():
        if mass and kernel[x] is None:
            raise ValueError("new source mass lies outside conditional support")
        if mass:
            for y in target_states:
                out[y] += mass*kernel[x][y]
    return out


def running_intersection(cliques, tree_edges):
    vertices = set().union(*(set(c) for c in cliques))
    for v in vertices:
        owners = {i for i, c in enumerate(cliques) if v in c}
        reached = {next(iter(owners))}
        while True:
            enlarged = reached | {
                j for i, j in tree_edges for i, j in ((i, j), (j, i))
                if i in reached and j in owners
            }
            if enlarged == reached:
                break
            reached = enlarged
        if reached != owners:
            return False
    return True


def main():
    # One partial cell with two joint witnesses and mass 3/4.
    a = s.Matrix([[1, 1]])
    b = s.Matrix([R(3, 4)])
    vertices = exact_vertices(a, b)
    h = s.Matrix([[0, 1], [1, 0], [1, 0]])
    record("joint_completion_extrema", "Each tail ranges over [0,3/4].",
           all(linear_bounds(vertices, tuple(h[j, :])) == (0, R(3, 4))
               for j in range(3)), vertices)
    event_vectors = [tuple(h*s.Matrix(v)) for v in vertices]
    record("one_law_exclusive_union", "All completions have E_ref+E_cmp=3/4, G-tail=cmp-tail and empty intersection.",
           all(v[0]+v[1] == R(3, 4) and v[1] == v[2] for v in event_vectors)
           and tuple(h[0, :].multiply_elementwise(h[1, :])) == (0, 0), event_vectors)
    ac = s.Matrix([[1, 1], [R(1, 4), R(3, 4)]])
    bc = s.Matrix([R(3, 4), R(3, 8)])
    vc = exact_vertices(ac, bc)
    y = s.Matrix([R(3, 2), -2])
    record("calibrated_primal_dual", "The supplied mean fixes weights and all strict tails to 3/8.",
           vc == ((R(3, 8), R(3, 8)),)
           and ac.T*y == s.Matrix([1, 0]) and (bc.T*y)[0] == R(3, 8),
           {"vertices": vc, "dual": tuple(y), "value": (bc.T*y)[0]})
    y_bad = s.Matrix([R(149, 100), -2])
    positive_residual = max(0, *(s.Matrix([1, 0])-ac.T*y_bad))
    corrected = (bc.T*y_bad)[0] + R(3, 4)*positive_residual
    record("residual_corrected_weak_dual", "Mass times the positive dual residual restores a valid weak-dual upper bound.",
           corrected == R(3, 8),
           {"raw_dual_value": (bc.T*y_bad)[0], "positive_residual": positive_residual,
            "corrected_value": corrected})
    record("strict_tie_preservation", "Known tie mass1/4 is excluded by > and included by >=.",
           R(3, 8)+R(1, 4) == R(5, 8) and not(R(1, 2)>R(1, 2)),
           {"strict_tail": R(3, 8), "nonstrict_tail": R(5, 8), "tie_mass": R(1, 4)})

    # Fixed, shared nuisance: exact union versus its randomized convex hull.
    fixed_region = {(s.S.Zero, R(1, 2)), (R(1, 2), s.S.Zero)}
    midpoint = (R(1, 4), R(1, 4))
    independent_cell_corner = (R(1, 2), R(1, 2))
    directions = [(1, 0), (0, 1), (1, -1), (2, 3), (-2, -1)]
    mixed_grid = [(t/2, (1-t)/2) for t in [R(0), R(1, 4), R(1, 2), R(3, 4), R(1)]]
    record("fixed_nuisance_nonconvex_region", "One fixed nuisance admits two event vectors; the mixture midpoint is not among them.",
           midpoint not in fixed_region and midpoint in mixed_grid, sorted(fixed_region))
    record("nuisance_scalar_support_preserved", "The sampled mixture segment and fixed endpoints have the same directional extrema.",
           all(linear_bounds(fixed_region, c) == linear_bounds(mixed_grid, c) for c in directions), directions)
    record("nuisance_compatibility_not_preserved", "Calibration E1=E2=1/4 is incompatible with the fixed model and compatible with a random nuisance.",
           not any(v == midpoint for v in fixed_region) and sum(midpoint) == R(1, 2), midpoint)
    record("cellwise_nuisance_invents_corner", "Independent cell choices can exceed even the global-mixture attainable sum.",
           sum(independent_cell_corner) == 1
           and all(sum(v) == R(1, 2) for v in fixed_region | {midpoint}), independent_cell_corner)

    # Tree and junction-tree construction, with a truly zero separator branch.
    left = {(0, 0): R(1, 3), (1, 0): R(2, 3), (0, 1): 0, (1, 1): 0}
    right = {(0, 0): R(1, 4), (0, 1): R(3, 4), (1, 0): 0, (1, 1): 0}
    variables, joined = clique_join((0, 1), left, (1, 2), right)
    record("tree_zero_separator_join", "The conditional product preserves supplied edges without division by zero.",
           variables == (0, 1, 2) and sum(joined.values()) == 1
           and marginal(joined, (0, 1)) == {k: v for k, v in left.items() if v}
           and marginal(joined, (1, 2)) == {k: v for k, v in right.items() if v}, joined)
    record("running_intersection_required", "A tree of pair cliques can violate running intersection and must be rejected.",
           not running_intersection([(0, 1), (1, 2), (0, 2)], [(0, 1), (1, 2)])
           and running_intersection([(0, 1, 2), (1, 2, 3)], [(0, 1)]))
    source, kernel = partial_conditional({(0, 0): s.S.One}, [0, 1], [0, 1])
    support_guard = False
    try:
        apply_supported({0: R(1, 2), 1: R(1, 2)}, kernel, [0, 1])
    except ValueError:
        support_guard = True
    record("conditional_null_support_guard", "An a.s. conditional may be reused on its supported source, not on newly occupied null rows.",
           apply_supported(source, kernel, [0, 1]) == {0: 1, 1: 0} and support_guard,
           {"source": source, "null_source_rows": [x for x, row in kernel.items() if row is None]})

    # Triangle infeasibility and exact quantitative repair; larger odd cycles.
    triples = list(product(range(2), repeat=3))
    edges = [(0, 1), (1, 2), (2, 0)]
    cycle_a = s.Matrix([[1]*8] + [[int(x[i] != x[j]) for x in triples] for i, j in edges])
    cycle_b = s.ones(4, 1)
    farkas = s.Matrix([2, -1, -1, -1])
    record("cycle_exact_farkas", "All three pair anticorrelations have an exact common-law infeasibility certificate.",
           min(cycle_a.T*farkas) >= 0 and (cycle_b.T*farkas)[0] == -1
           and exact_vertices(cycle_a, cycle_b) == (),
           {"dual": tuple(farkas), "column_values": tuple(cycle_a.T*farkas), "rhs_value": -1})
    anti = {(0, 1): R(1, 2), (1, 0): R(1, 2)}
    for n in [3, 5, 7]:
        states = list(product(range(2), repeat=n))
        edge_list = [(j, (j+1) % n) for j in range(n)]
        disagreements = {x: sum(int(x[i] != x[j]) for i, j in edge_list) for x in states}
        repair = {x: R(1, 2*n) for x in states if disagreements[x] == n-1}
        errors = [tv(marginal(repair, (i, j)), anti) for i, j in edge_list]
        record(f"odd_cycle_sharp_repair_{n}", "Uniform single-defect alternating states attain max edge TV=1/n and sum TV=1.",
               max(disagreements.values()) == n-1 and len(repair) == 2*n
               and sum(repair.values()) == 1 and errors == [R(1, n)]*n,
               {"states": len(repair), "edge_tv": errors, "max": max(errors)})
    even_law = {(0, 1, 0, 1): R(1, 2), (1, 0, 1, 0): R(1, 2)}
    record("even_cycle_anticorrelations_feasible", "The four-cycle has a common alternating law, discriminating parity from generic cycle rejection.",
           all(marginal(even_law, (j, (j+1) % 4)) == anti for j in range(4)), even_law)

    # Same one-depth and adjacent laws do not determine the full path law.
    true_path = {x: R(1, 4) for x in triples if x[2] == x[0]}
    markov_path = {x: R(1, 8) for x in triples}
    tail = lambda p: sum(v for x, v in p.items() if x[2] > x[0])
    cmi = (entropy(marginal(true_path, (0, 1))) + entropy(marginal(true_path, (1, 2)))
           - entropy(marginal(true_path, (1,))) - entropy(true_path))
    record("hidden_depth_memory", "Adjacent laws agree while endpoint G_F tails are0 and1/4; KL=CMI=log2.",
           all(marginal(true_path, ij) == marginal(markov_path, ij) for ij in [(0, 1), (1, 2)])
           and tail(true_path) == 0 and tail(markov_path) == R(1, 4)
           and simp(cmi-s.log(2)) == 0 and simp(kl(true_path, markov_path)-cmi) == 0,
           {"true_tail": tail(true_path), "markov_tail": tail(markov_path), "CMI_nats": cmi,
            "path_TV": tv(true_path, markov_path)})
    t = s.symbols("t", real=True)
    jt = s.Matrix([[t, R(1, 2)-t], [R(1, 2)-t, t]])
    f = [R(1, 4), R(3, 4)]
    lg = {(i, j): s.log(max(f[j], R(1, 8))/max(f[i], R(1, 8)))
          for i, j in product(range(2), repeat=2)}
    mean = simp(sum(jt[i, j]*lg[i, j] for i, j in lg))
    second = simp(sum(jt[i, j]*lg[i, j]**2 for i, j in lg))
    record("depth_joint_family", "Fixed-floor same-marginal family has strict tail1/2-t and log variance(1-2t)log(3)^2.",
           jt[0, 1] == R(1, 2)-t and mean == 0
           and simp(second-(1-2*t)*s.log(3)**2) == 0,
           {"tail": jt[0, 1], "mean_log": mean, "variance_log": second, "tie_mass": 2*t})

    # Half-open strict-tail band, including its nonspurious zero-radius limit.
    band = lambda value, threshold, radius: threshold-radius < value <= threshold+radius
    radius = R(1, 16)
    old = [-R(1, 4), 0, R(1, 4), R(1, 2)]
    moved = [v+radius for v in old]
    pold = sum(R(1, 4) for v in old if v > 0)
    pmoved = sum(R(1, 4) for v in moved if v > 0)
    bandmass = sum(R(1, 4) for v in moved if band(v, 0, radius))
    record("strict_halfopen_boundary_band", "The closed-band bound can be tightened to(t-tau,t+tau], retaining the sharp tie-movement example.",
           bandmass == abs(pold-pmoved) == R(1, 4)
           and not band(-radius, 0, radius) and band(radius, 0, radius),
           {"tail_before": pold, "tail_after": pmoved, "band_mass": bandmass})
    record("strict_zero_radius_band", "Zero view perturbation has zero boundary band even at a threshold atom.",
           not band(0, 0, 0) and not(0 > 0))

    # Exact Gaussian likelihood and forward-KL orientation.
    covariance = s.Matrix([[2, 1], [1, 3]])
    residual = s.Matrix([1, -3])
    shift = s.Matrix([R(1, 5), -R(1, 10)])
    precision = covariance.inv()
    direct = (-((residual-shift).T*precision*(residual-shift))[0]
              +(residual.T*precision*residual)[0])/2
    mean_kl = (shift.T*precision*shift)[0]/2
    record("gaussian_same_covariance", "Correlated-covariance likelihood shift is181/500 and forward KL is9/500.",
           direct == R(181, 500) and mean_kl == R(9, 500),
           {"delta_log_likelihood": direct, "forward_KL": mean_kl})
    relative_cov = s.diag(R(5, 4), R(4, 5))
    v = shift
    forward = simp((s.trace(relative_cov.inv())-2+s.log(relative_cov.det())
                    +(v.T*relative_cov.inv()*v)[0])/2)
    reverse = simp((s.trace(relative_cov)-2-s.log(relative_cov.det())+(v.T*v)[0])/2)
    record("gaussian_kl_direction", "Forward and reverse Gaussian KL differ for shifted unequal covariances.",
           forward == R(189, 4000) and reverse == R(1, 20) and forward != reverse,
           {"D_original_to_approximate": forward, "D_approximate_to_original": reverse})
    rho = s.symbols("rho", positive=True)
    scalar = lambda z: 1/(1+z)-1+s.log(1+z)
    difference = scalar(-rho)-scalar(rho)
    record("sharp_spectral_envelope_derivative", "Negative covariance deformation controls the spectral-norm KL maximum.",
           simp(s.diff(difference, rho)-4*rho**2/(1-rho**2)**2) == 0,
           {"f_minus_minus_f_plus_derivative": s.factor(s.diff(difference, rho))})
    r = R(1, 4)
    eps2 = (v.T*v)[0]
    sharp_bound = simp(scalar(-r)+eps2/(2*(1-r)))
    extremal_cov = s.eye(2)*(1-r)
    extremal_kl = simp((s.trace(extremal_cov.inv())-2+s.log(extremal_cov.det())
                       +(v.T*extremal_cov.inv()*v)[0])/2)
    old_bound = 2*r*r/(4*(1-r)**2)+eps2/(2*(1-r))
    record("sharp_gaussian_envelope_attained", "A=(1-rho)I attains the stronger envelope while the original C9 remains a valid weaker bound.",
           simp(sharp_bound-extremal_kl) == 0
           and simp(sharp_bound-R(11, 30)-s.log(R(3, 4))) == 0 and old_bound == R(4, 45),
           {"sharp_KL_envelope": sharp_bound, "attaining_KL": extremal_kl,
            "original_C9_envelope": old_bound})
    p = [R(3, 4), R(1, 4)]
    weights = [1, 9]
    evidence = sum(pi*wi for pi, wi in zip(p, weights))
    posterior = [pi*wi/evidence for pi, wi in zip(p, weights)]
    posterior_tv = sum(abs(a-b) for a, b in zip(p, posterior))/2
    record("posterior_uniform_envelope_attained", "Uniform log-likelihood range[0,log9] attains posterior TV=tanh(log9/4)=1/2.",
           evidence == 3 and posterior_tv == R(1, 2)
           and (s.sqrt(9)-1)/(s.sqrt(9)+1) == posterior_tv,
           {"posterior": posterior, "TV": posterior_tv, "evidence_ratio": evidence})

    result = {
        "scope": "R152 R2--R5 constructive finite prototype",
        "status": "exact_finite_assertions_verified",
        "all_passed": all(x["passed"] for x in records),
        "record_count": len(records),
        "software": {"python": platform.python_version(), "sympy": s.__version__},
        "arithmetic": "exact rationals and symbolic natural logarithms",
        "production_implementation": "not_run_in_this_stage_packet",
        "physical_source_application": "no physical law/covariance/anchor supplied",
        "checks": records,
    }
    out = HERE / "EXACT_RESULTS.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"all_passed": result["all_passed"], "record_count": len(records),
                      "output": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}, indent=2))


if __name__ == "__main__":
    main()
