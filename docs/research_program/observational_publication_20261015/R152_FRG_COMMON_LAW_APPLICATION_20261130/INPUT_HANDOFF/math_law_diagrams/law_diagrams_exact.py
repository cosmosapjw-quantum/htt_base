#!/usr/bin/env python3
"""Exact finite discriminators for probability diagrams and HTT connections.

The inputs are the rational/symbolic examples printed in the accompanying note.
No empirical law, posterior, fitted transition, or floating-point tolerance is used.
"""
from itertools import product
from pathlib import Path
import hashlib
import json
import platform
import sympy as s

HERE = Path(__file__).resolve().parent
R = s.Rational
checks = []


def simp(x):
    return s.simplify(s.expand_log(x, force=True))


def zero(x):
    if isinstance(x, s.MatrixBase):
        return all(simp(y) == 0 for y in x)
    return simp(x) == 0


def check(name, assertion, condition, values=None):
    status = bool(condition)
    checks.append({"name": name, "assertion_tested": assertion,
                   "passed": status, "values": values or {}})
    if not status:
        raise AssertionError(name)


def marginal(p, positions):
    out = {}
    for key, value in p.items():
        target = tuple(key[j] for j in positions)
        out[target] = out.get(target, s.S.Zero) + value
    return {k: simp(v) for k, v in out.items()}


def entropy(p):
    return simp(-sum(v*s.log(v) for v in p.values() if v != 0))


def kl(p, q):
    return simp(sum(v*s.log(v/q[k]) for k, v in p.items() if v != 0))


def tv(p, q):
    keys = set(p) | set(q)
    return simp(sum(abs(p.get(k, 0)-q.get(k, 0)) for k in keys)/2)


def cmi(p, a, b, cond):
    return simp(entropy(marginal(p, a+cond)) + entropy(marginal(p, b+cond))
                - entropy(marginal(p, cond)) - entropy(marginal(p, a+b+cond)))


J01 = s.Matrix([[R(1, 6), R(1, 3)], [R(1, 3), R(1, 6)]])
J12 = s.Matrix([[R(3, 8), R(1, 8)], [R(1, 8), R(3, 8)]])
P1 = [R(1, 2), R(1, 2)]
Q = {(a, b, c): J01[a, b]*J12[b, c]/P1[b] for a, b, c in product(range(2), repeat=3)}
j01 = {(a, b): J01[a, b] for a, b in product(range(2), repeat=2)}
j12 = {(b, c): J12[b, c] for b, c in product(range(2), repeat=2)}
check("tree_gluing_probability", "The rational conditional product is nonnegative and normalized", sum(Q.values()) == 1 and min(Q.values()) > 0)
check("tree_gluing_edges", "Its two edge marginals equal the input pair laws exactly", marginal(Q, [0, 1]) == j01 and marginal(Q, [1, 2]) == j12)
check("tree_conditional_independence", "The constructed section has zero conditional mutual information", cmi(Q, [0], [2], [1]) == 0)

P = {key: value + R(1, 48)*(-1)**sum(key) for key, value in Q.items()}
check("nonmarkov_same_edges", "A positive parity perturbation preserves both adjacent pair marginals", min(P.values()) > 0 and marginal(P, [0, 1]) == j01 and marginal(P, [1, 2]) == j12 and P != Q)
D = kl(P, Q)
CMI = cmi(P, [0], [2], [1])
check("conditional_information_identity", "D(P||Markov section) equals I(X0;X2|X1) for the nontrivial rational example", zero(D-CMI), {"divergence_nats": str(D), "conditional_mutual_information_nats": str(CMI)})
check("finite_entropy_section_identity", "For the fixed edge marginals D(P||Q)=H(Q)-H(P)", zero(D-entropy(Q)+entropy(P)))

# Zero separator mass is handled by a kernel-supported branch, never 0/0.
Z01 = s.Matrix([[R(1, 3), 0], [R(2, 3), 0]])
Z12 = s.Matrix([[R(1, 4), R(3, 4)], [0, 0]])
Z1 = [s.S.One, s.S.Zero]
Z = {(a, b, c): Z01[a, b]*Z12[b, c]/Z1[b] if Z1[b] else s.S.Zero
     for a, b, c in product(range(2), repeat=3)}
check("zero_separator_supported_gluing", "A zero-probability separator branch gives a normalized law with the supplied edges", sum(Z.values()) == 1 and marginal(Z, [0, 1]) == {(a, b): Z01[a, b] for a, b in product(range(2), repeat=2)} and marginal(Z, [1, 2]) == {(b, c): Z12[b, c] for b, c in product(range(2), repeat=2)})

# Junction tree C0={0,1,2}, C1={1,2,3}, separator={1,2}.
cond_d = {(b, c, d): R(3, 4) if d == (b ^ c) else R(1, 4)
          for b, c, d in product(range(2), repeat=3)}
J123 = {(b, c, d): j12[(b, c)]*cond_d[(b, c, d)]
        for b, c, d in product(range(2), repeat=3)}
J4 = {(a, b, c, d): Q[(a, b, c)]*J123[(b, c, d)]/j12[(b, c)]
      for a, b, c, d in product(range(2), repeat=4)}
check("junction_tree_gluing", "The overlapping-clique product preserves both 3-variable laws and normalization", sum(J4.values()) == 1 and marginal(J4, [0, 1, 2]) == Q and marginal(J4, [1, 2, 3]) == J123)
check("junction_tree_separator_independence", "The attached blocks are conditionally independent given the 2-variable separator", cmi(J4, [0], [3], [1, 2]) == 0)

# Three pairwise anticorrelations and its exact classical compatibility witness.
triples = list(product(range(2), repeat=3))
W = {bits: sum(int(bits[i] != bits[j]) for i, j in [(0, 1), (1, 2), (2, 0)]) for bits in triples}
check("cycle_pointwise_witness", "Every one of the eight binary assignments has at most two unequal edges", max(W.values()) == 2 and sorted(W.values()) == [0, 0, 2, 2, 2, 2, 2, 2], {"maximum": max(W.values()), "proposed_pair_expectation": 3})
anti = {(0, 0): R(0), (0, 1): R(1, 2), (1, 0): R(1, 2), (1, 1): R(0)}
check("cycle_pair_separator_agreement", "Each proposed perfectly anticorrelated pair has the same uniform one-variable marginals", marginal(anti, [0]) == marginal(anti, [1]) == {(0,): R(1, 2), (1,): R(1, 2)})
repair = {bits: R(1, 6) if len(set(bits)) > 1 else R(0) for bits in triples}
repair_edges = [marginal(repair, ij) for ij in ([0, 1], [1, 2], [2, 0])]
errors = [tv(p, anti) for p in repair_edges]
check("sharp_cycle_repair", "Uniform mass on six nonconstant triples attains edge-TV error 1/3 and total error one", sum(repair.values()) == 1 and errors == [R(1, 3)]*3 and sum(errors) == 1,
      {"edge_tv_errors": [str(x) for x in errors], "sum": str(sum(errors)), "symmetric_pair": {str(k): str(v) for k, v in repair_edges[0].items()}})

# Same-depth marginals, different admissible couplings and actual G_F convention.
t, u = s.symbols("t u", real=True)
J = s.Matrix([[t, R(1, 2)-t], [R(1, 2)-t, t]])
F = [R(1, 4), R(3, 4)]
G = {(a, b): F[b]/F[a] for a, b in product(range(2), repeat=2)}
logG = {(a, b): s.log(G[(a, b)]) for a, b in product(range(2), repeat=2)}
tail = sum(J[a, b] for a, b in product(range(2), repeat=2) if G[(a, b)] > 1)
meanlog = simp(sum(J[a, b]*logG[(a, b)] for a, b in product(range(2), repeat=2)))
varlog = simp(sum(J[a, b]*logG[(a, b)]**2 for a, b in product(range(2), repeat=2))-meanlog**2)
cov = simp(sum(J[a, b]*F[a]*F[b] for a, b in product(range(2), repeat=2))-R(1, 4))
check("depth_marginal_preservation", "Both F-depth marginals are uniform symbolically for all declared t", zero(J*s.ones(2, 1)-s.ones(2, 1)/2) and zero(s.ones(1, 2)*J-s.ones(1, 2)/2))
check("depth_strict_tail", "Strict G_F>1 excludes the diagonal ties and has mass 1/2-t", zero(tail-(R(1, 2)-t)), {"tail": str(tail), "tie_mass": str(2*t)})
check("depth_log_moments", "Mean log G_F is zero while its variance is (1-2t)(log 3)^2", meanlog == 0 and zero(varlog-(1-2*t)*s.log(3)**2), {"mean_log": str(meanlog), "variance_log": str(varlog)})
check("depth_cross_covariance", "The F cross-depth covariance is t/4-1/16", zero(cov-t/4+R(1, 16)), {"covariance": str(cov)})
K = 2*J
r = 4*t-1
check("kernel_eigenmodes", "Connection eigenmodes are constant with eigenvalue 1 and contrast with eigenvalue 4t-1", K*s.ones(2, 1) == s.ones(2, 1) and zero(K*s.Matrix([1, -1])-r*s.Matrix([1, -1])))
Ku = K.subs(t, u)
teff = (1+(4*t-1)*(4*u-1))/4
check("kernel_composition", "Composing two depth connections multiplies their contrast eigenvalues", zero(K*Ku-K.subs(t, teff)), {"t_effective": str(s.expand(teff))})
power_assertions = []
for n in range(1, 5):
    rn = r**n
    expected = s.Matrix([[(1+rn)/2, (1-rn)/2], [(1-rn)/2, (1+rn)/2]])
    power_assertions.append(zero(K**n-expected))
check("kernel_four_exact_powers", "Explicit powers n=1,2,3,4 have the stated contrast r^n; the note gives the uniform induction", all(power_assertions), {"n_values": [1, 2, 3, 4]})

# Hidden non-Markov memory despite both adjacent pair laws being independent.
Pmem = {bits: R(1, 4) if bits[2] == bits[0] else R(0) for bits in triples}
Qmem = {bits: R(1, 8) for bits in triples}
check("memory_same_adjacent_laws", "A hidden X2=X0 law and an independent Markov law have exactly the same adjacent pairs", marginal(Pmem, [0, 1]) == marginal(Qmem, [0, 1]) and marginal(Pmem, [1, 2]) == marginal(Qmem, [1, 2]))
memtail = lambda law: sum(p for bits, p in law.items() if F[bits[2]]/F[bits[0]] > 1)
check("memory_changes_HTT_endpoint_tail", "The true endpoint tail is zero but its pairwise Markov completion gives 1/4", memtail(Pmem) == 0 and memtail(Qmem) == R(1, 4), {"true_tail": "0", "Markov_section_tail": "1/4"})
check("memory_information_cost", "Both divergence and conditional mutual information are log 2", kl(Pmem, Qmem) == s.log(2) and cmi(Pmem, [0], [2], [1]) == s.log(2), {"divergence_nats": "log(2)", "path_tv": str(tv(Pmem, Qmem))})
P4mem = {bits: R(1, 8) if bits[3] == bits[0] else R(0) for bits in product(range(2), repeat=4)}
Q4mem = {bits: R(1, 16) for bits in product(range(2), repeat=4)}
memory_terms = [cmi(P4mem, [2], [0], [1]), cmi(P4mem, [3], [0, 1], [2])]
check("long_chain_information_decomposition", "The 4-variable divergence equals the sum of the two discarded-history conditional mutual informations", zero(kl(P4mem, Q4mem)-sum(memory_terms)) and memory_terms == [0, s.log(2)], {"terms": [str(x) for x in memory_terms]})

fair = s.ones(2, 2)/2
indicator = s.Matrix([0, 1])
check("stochastic_pullback_not_multiplicative", "A positive-unital fair kernel does not preserve products of observables", fair*s.ones(2, 1) == s.ones(2, 1) and fair*indicator != (fair*indicator).multiply_elementwise(fair*indicator))

# Noncommuting ordered connection defect and its observable-specific bound.
Ks = [s.Matrix([[R(1, 2), R(1, 2)], [R(1, 3), R(2, 3)]]),
      s.Matrix([[R(3, 4), R(1, 4)], [R(1, 4), R(3, 4)]]),
      s.Matrix([[R(2, 3), R(1, 3)], [0, 1]])]
Ls = [s.Matrix([[R(2, 3), R(1, 3)], [R(1, 4), R(3, 4)]]),
      s.Matrix([[R(1, 2), R(1, 2)], [R(1, 5), R(4, 5)]]),
      s.Matrix([[R(3, 5), R(2, 5)], [R(1, 7), R(6, 7)]])]
mu = s.Matrix([[R(2, 5), R(3, 5)]])
f = s.Matrix([-1, 2])
prodK = Ks[0]*Ks[1]*Ks[2]
prodL = Ls[0]*Ls[1]*Ls[2]
terms = []
prefix = s.eye(2)
errors = []
taus = [abs(L[0, 0]-L[1, 0]) for L in Ls]
for j in range(3):
    suffix = s.eye(2)
    for mat in Ls[j+1:]:
        suffix = suffix*mat
    terms.append(mu*prefix*(Ks[j]-Ls[j])*suffix*f)
    prefix_law = mu*prefix
    errors.append(sum(prefix_law[0, a]*sum(abs(Ks[j][a, b]-Ls[j][a, b]) for b in range(2))/2 for a in range(2)))
    prefix = prefix*Ks[j]
rhs = sum((term[0] for term in terms), s.S.Zero)
lhs = (mu*(prodK-prodL)*f)[0]
check("ordered_telescoping_identity", "The ordered three-step telescoping expression is exact for noncommuting stochastic matrices", lhs == rhs and Ks[0]*Ls[1] != Ls[1]*Ks[0], {"difference": str(lhs), "terms": [str(x[0]) for x in terms]})
bound = 3*sum(errors[j]*s.prod(taus[j+1:]) for j in range(3))
check("terminal_output_defect_bound", "The exact observable error satisfies the oscillation/Dobrushin weighted bound", abs(lhs) <= bound, {"absolute_error": str(abs(lhs)), "bound": str(bound), "averaged_kernel_TV": [str(x) for x in errors], "comparison_contractions": [str(x) for x in taus]})
pathK = {bits: mu[0, bits[0]]*s.prod(Ks[j][bits[j], bits[j+1]] for j in range(3)) for bits in product(range(2), repeat=4)}
pathL = {bits: mu[0, bits[0]]*s.prod(Ls[j][bits[j], bits[j+1]] for j in range(3)) for bits in product(range(2), repeat=4)}
check("path_defect_bound", "The full history-law TV satisfies the uncontracted sum of averaged one-step kernel-TV errors", tv(pathK, pathL) <= sum(errors), {"path_tv": str(tv(pathK, pathL)), "bound": str(sum(errors))})
Ijoint = {(a, b): R(1, 2) if a == b else R(0) for a, b in product(range(2), repeat=2)}
Fjoint = {(a, b): R(1, 2) if a != b else R(0) for a, b in product(range(2), repeat=2)}
check("terminal_marginals_do_not_bound_path_event", "Identical terminal marginals can coexist with path G_F tail probabilities zero and 1/2", marginal(Ijoint, [1]) == marginal(Fjoint, [1]) and sum(p for k, p in Ijoint.items() if G[k] > 1) == 0 and sum(p for k, p in Fjoint.items() if G[k] > 1) == R(1, 2))

result = {
    "claim_id": "HTT-L1-L19-law-diagram-discriminators",
    "status": "implementation and finite assertion verified in the stated exact cases",
    "number_of_checks": len(checks),
    "all_passed": all(c["passed"] for c in checks),
    "coefficient_domain": "Q, real polynomial identities, and exact natural logarithms in SymPy",
    "checks": checks,
    "software": {"python": platform.python_version(), "sympy": s.__version__},
    "randomness_used": False,
    "non_claims": [
        "No empirical source law, physical posterior, fitted connection, or sampling confidence interval was computed.",
        "The Markov extension is a conditional-independent section; its physical validity is an additional modeling input.",
        "The binary cycle is a classical finite marginal incompatibility example, not a quantum-contextuality claim.",
        "The general theorems use the accompanying proofs; finite cases alone do not establish them."
    ],
}
out = HERE/'law_diagrams_exact_results.json'
out.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
print(json.dumps({"number_of_checks": len(checks), "all_passed": result["all_passed"], "result": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}, indent=2))
