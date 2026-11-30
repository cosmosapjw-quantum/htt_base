# R152 finite common-law and law-diagram coding handoff

Date: 2026-11-30. Owner: `/root/r152_law_math`. Parent-reported theory gate: R10 `df800eddd7aaa454cd974e629b660b261541244b`. This packet contains the bounded implementation of the R2–R5 mathematics after the parent opened the coding track. The parent owns canonical publication, the FRG observation module, actual P1 application, and the remaining coding-stage decisions.

## Implemented files and validation

The production sources are `r152_code/htt/obsstat/law_completion.py` and `r152_code/htt/obsstat/law_diagram.py`. Their tests are `r152_code/tests/r152/test_law_completion.py` and `r152_code/tests/r152/test_law_diagram.py`. These are the only files changed in the shared coding checkout by this owner. Existing `publication_functionals.py` is imported without modification. No native solver or remote mutation was performed by this owner.

Executed from `/workspace/scratch/02aa08850d00/r152_code`:

```bash
python -m pytest -q tests/r152/test_law_completion.py tests/r152/test_law_diagram.py
```

Actual result: **37 passed in 1.26 s, exit 0**. One warning comes from the preinstalled `anyio` pytest plugin's deprecated pytest internal import; it is not an application warning. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, pytest 9.2.0 were used. `CODING_VALIDATION.json` records the source/test byte identities and the exact result. The original exact theory prototype independently checked 26 rational/symbolic assertions before coding; its receipts remain in `EXACT_RESULTS.json` and `SOURCE_PROVENANCE.json`.

The meaningful discriminators include an actually perturbed dual requiring its residual correction; an unattainable joint event-vector corner; fixed nuisance versus random mixture; odd-cycle repair versus even-cycle exact feasibility; an unassigned null conditional row; a tree with an invalid running-intersection property; a four-window history invisible to adjacent marginals; an endpoint contraction that does not contract a history event; and original unknown mass that cannot be normalized away. A sparse test uses all **14,641 states of an 11⁴ Cartesian alphabet**, with all **1,331 triple outcomes**, including zero-mass states, and solves an exact triple-constrained LP with a remaining coordinate's event interval `[0,1]`.

## Scientific status and input contract

All computations are over explicitly supplied finite real inputs. Probability masses, event indicators, relative entropies in nats, total variation, and the ratio `G_F` are dimensionless; no spacetime metric, unit conversion, or natural-unit assumption enters these modules. `LawContext` carries source identity, law kind, optional frame/selection/calibration/carrier/domain/units labels, and whether the support is exact finite, an outer approximation, or an inner grid. A numerical result does not establish a physical source, posterior, covariance, anchor, or admitted F domain. Result dictionaries retain `physical_completion_admitted=False`.

Accepted normalized inputs are checked against an explicit tolerance and copied without normalization. Negative, nonfinite, complex, Boolean probability/objective values are rejected. Missing quantities remain `unmeasured_defined` or `domain_uncertified`; a missing field never becomes zero. Mathematical completion of an unmeasured quantity does not erase its original missing-mass receipt. The P1 adapter forbids filling a domain-uncertified quantity and preserves diagnostic law kind and source/frame provenance. Original F namespaces are supplied explicitly, never collapsed into a new F definition.

Floating LP certificates are labelled `numerically_checked`, with scope `floating_residual_check_not_interval_arithmetic`. They are not exact rational or directed-rounding certificates. An unsuccessful optimizer result is distinguished from a numerically checked infeasibility certificate. Finite infeasibility of an inner grid does not prove infeasibility of the original continuous model. A working joint law and a reconstructed Markov section remain different source objects.

## Stable public signatures

### Common-law completion

```python
LawContext(law_id, source_id, law_kind="working_source", frame_id=None,
           selection_id=None, calibration_id=None, carrier_id=None,
           domain_id=None, units=None, finite_support="exact_finite")

JointWitness(witness_id, values, missing_reasons={})
CompletionCell(cell_id, weight, witnesses)

FiniteLawRegion.from_constraints(candidate_ids, *, context,
    A_eq=None, b_eq=None, A_ub=None, b_ub=None,
    total_mass=1.0, tolerance=1e-9)
FiniteLawRegion.from_cells(cells, *, context,
    A_eq=None, b_eq=None, A_ub=None, b_ub=None, tolerance=1e-9)
region.with_constraints(*, A_eq=None, b_eq=None, A_ub=None, b_ub=None)
region.linear_bounds(coefficients, *, offset=0.0)
region.feasibility()
region.event_vector_feasibility(H, target, *, offset=None)

EventSpec(name, field, threshold, namespace)
region.events(specifications)
EventFamily.from_witnesses(witnesses, specifications, *, candidate_ids=None)
events.combine(name, names, *, operation="and")  # or operation="or"
events.bounds(region, name)
events.matrix()
joint_query(region, events, names=None)

partial_measure_region(measure, *, completions=None, context=None, tolerance=1e-9)
FixedNuisanceFamily(branches)
family.linear_bounds(coefficients, *, offset=0.0)
family.event_vector_feasibility(matrices, target, *, offsets=None)
```

The code signatures use `None` or dataclass default factories instead of shared mutable defaults. In the display above, `{}` denotes an optional mapping.

`from_constraints` adds a preserved total-mass row. `from_cells` adds one row per original source cell; a cell may have several complete joint candidates. All five views must be computed from the same candidate values before querying the resulting region. Individual optimum witnesses generally differ; their event extrema must not be assembled into a purported attainable vector. Use `event_vector_feasibility` for the latter question.

Constraints accept dense NumPy-compatible real inputs or SciPy sparse matrices. Internally the region and context kernels are CSR. Dense matrices are limited to 10,000,000 entries; sparse matrices are limited to 10,000,000 stored entries. The objective and right-hand sides are dense vectors. Auxiliary TV variables are separated from the probability candidate count and are never reported as source masses.

For an upper objective `g·p+offset`, returned fields include `upper`, `upper_optimum`, `upper_witness`, and `upper_certificate`; lower fields have analogous names. The lower certificate is an upper certificate for the negative objective. Certificates contain dual multipliers, the uncorrected dual objective, residual correction, primal residuals, and a duality gap. For cell masses `m_i`, residual `r=g−A_eqᵀy−A_ubᵀz`, and declared nonnegative auxiliary bounds `u_a`, the correction is

\[
\sum_i m_i\max\{0,\max_{j\in i}r_j\}
+\sum_a u_a\max(0,r_a).
\]

This makes the displayed weak-dual bound valid for the finite feasible set up to the stated floating-arithmetic scope, even when raw dual coefficients are not exactly feasible. A negative residual-corrected bound on zero supplies the separately labelled Farkas contradiction. Source mass stays fixed throughout.

`FixedNuisanceFamily` enumerates a finite union of complete branch regions. Its support extrema match those of the union's convex hull, but `event_vector_feasibility` never uses that convex hull. Every branch's result and unresolved status are retained. A family with attainable vectors `(0,1/2)` and `(1/2,0)` rejects `(1/4,1/4)` while a random mixture accepts it.

### Measurement contexts and TV compatibility

```python
ContextObservation(name, kernel, observed, radius, source_id,
    meaning="compatibility", iid_statement=None, sample_size=None,
    alpha=None, radius_method=None)
ContextObservation.from_iid_counts(name, kernel, counts, *, source_id,
    alpha, iid_statement, method="hoeffding", kernel_fixed=True)
tv_confidence_radius(alphabet_size, sample_size, alpha, *,
    iid_statement, method="hoeffding")
context_region(base, observations)
compatibility_radius(base, observations)
```

A measurement kernel has one row per latent candidate and one column per observed outcome. Every row must be stochastic. Selection losses need their own outcome category; they are not normalized away. `context_region` imposes `TV(Kᵀp, observed)≤radius` using L1 slack variables. `compatibility_radius` minimizes the largest ratio `TV/radius`; a radius of zero remains an exact constraint. The returned `minimum_relative_radius`, `context_TV`, candidate witness, and primal residual expose the actual repair calculation.

An ordinary tolerance radius has only a compatibility interpretation. The iid constructor requires integer counts, a nonempty explicit iid statement, and `kernel_fixed=True`. It computes a union-over-events Hoeffding radius with `2^k`, or the optional Weissman `2^k−2` factor. The one-outcome alphabet has zero radius. Per-context alpha allocations are explicit, and their sum must be below one for a collection wholly declared iid confidence. Independence between contexts is not needed for this union bound. None of these checks establish the truth of the supplied iid statement or validate a fitted response.

### Law diagrams and paired depth

```python
FiniteLaw(variables, states, probabilities, context, ...)
FiniteLaw.from_samples(variables, samples, *, context, weights=None,
    sample_ids=None, max_states=100000, tolerance=1e-12)
law.marginal(variables)
law.response_matrix(variables, *, sparse=False)  # -> (K, ordered_outcome_states)
law.as_dict(*, include_samples=False)

disintegrate(joint, given, target=None)  # -> ConditionalKernel
push(source, kernel)
compose(first, second)
join_tree(edge_laws, *, node_laws=None, root=None,
    ci_assumption, max_states=100000)
join_junction_tree(cliques, edges, *, ci_assumption, root=None, max_states=100000)
markov_section(law, *, order=1, max_states=100000)
path_information(law, *, order=1, max_states=100000)
relative_entropy(P, Q)
total_variation(P, Q)
conditional_mutual_information(law, x_variables, y_variables, given=())
dobrushin_coefficient(kernel)
connection_error(initial, reference_kernels, comparison_kernels, *,
    observable=None, history=False)

paired_depth_readout(law, reference_variable, comparison_variable,
    reference_contract, comparison_contract, *, floor, floor_predeclared,
    f_namespace, thresholds=(1.0,), missing_reasons=None)
```

`FiniteLaw` permits a full Cartesian candidate support with zero masses. Marginal outcome order is preserved by `response_matrix`; obtain the right-hand side from `law.marginal(variables).probabilities` in that exact order. `sparse=True` returns a one-hot CSR response without expanding the dense Cartesian matrix. `from_samples` aggregates equal states while retaining original sample IDs, weights, and sample-to-state assignments. A marginal carries this receipt forward. A synthesized Markov/junction completion has no fabricated original draw IDs.

A disintegrated kernel has an explicit `defined_rows` Boolean mask. Zero source rows are unassigned zero rows, not arbitrary uniform rows. Reuse under a new positive source mass at one of those rows raises an error. Composition follows the requested order and propagates unassigned rows. A Bayes reverse is computed from the supplied joint law; a forward kernel alone is not a prior-free inverse.

Tree joining requires an explicit conditional-independence assumption, equal separator marginals and support, a valid tree, and the running-intersection property for clique trees. The finite support bound is checked before state expansion; exceeding it raises `ResourceLimitError`, with no truncation or renormalization. The zero-separator branch is skipped because both participating cliques have exact zero mass there. A tiny positive separator mass is not discarded by tolerance.

`markov_section(order=h)` uses actual consecutive `(h+1)`-block marginals from the supplied full law. Its reconstruction is the chosen order-h model. `path_information` separately returns `KL_nats`, `sum_CMI_nats`, `KL_identity_residual`, `conditional_information_terms`, `path_total_variation`, and `pinsker_bound`. The tested four-window law `X3=X0` with otherwise fair bits has independent adjacent marginals but full-path KL and discarded-memory CMI both `log(2)`, and TV `1/2`. The endpoint event `X3>X0` has actual mass zero and Markov-section mass `1/4`.

`connection_error` weights local kernel errors by the correctly ordered comparison suffix contraction for terminal observables. A history event uses the uncontracted sum. The tested refreshing final transition makes the endpoint bound zero while leaving a path event's bound one.

`paired_depth_readout` calls the existing P1 `depth_contrast_g_f` for every same-witness pair, with the existing typed `DepthContract`s and an explicitly preregistered positive floor. It reports strict tails, exact floating ties, per-state readouts, each missing-mass category, and complete-law log moments. If any positive unknown mass remains, the complete-law log moments remain unresolved. Known F values are checked even if their partner is missing. No physical F domain is admitted by supplying a finite law or a namespace string.

## Ready-to-run P1 integration pattern

```python
from itertools import product
import numpy as np
from htt.obsstat.law_completion import LawContext, FiniteLawRegion
from htt.obsstat.law_diagram import FiniteLaw, path_information

ctx = LawContext("P1-working-four-window", input_sha256, "working_source",
                 finite_support="exact_finite")
names = ("w0", "w1", "w2", "w3")
observed = FiniteLaw.from_samples(names, binary_rows, context=ctx,
                                 sample_ids=original_sample_ids)
candidate_states = tuple(product((0, 1), repeat=4))
candidate = FiniteLaw(names, candidate_states, np.full(16, 1/16), ctx)
blocks = (names[:2], names[1:3], names[2:])
rows, rhs = [], []
for block in blocks:
    K, outcomes = candidate.response_matrix(block)
    empirical = observed.marginal(block)
    lookup = dict(zip(empirical.states, empirical.probabilities))
    rows.append(K.T)
    rhs.extend(lookup.get(s, 0.0) for s in outcomes)
region = FiniteLawRegion.from_constraints(tuple(map(str, range(16))),
    context=ctx, A_eq=np.vstack(rows), b_eq=rhs)
endpoint_event = [float(s[3] > s[0]) for s in candidate_states]
sharp_finite_range = region.linear_bounds(endpoint_event)
memory_diagnostic = path_information(observed, order=1)
```

The uniform probabilities on `candidate` only give its response alphabet a normalized carrier representation. They are not imposed on the completion region: that region has separate unknown candidate weights constrained by the original marginal data. Candidate response outcomes must be aligned to empirical states as shown; an empirically absent outcome receives exact zero rather than disappearing from the candidate alphabet.

For the full historical-threshold-bin alphabet, `path_information` works directly on the empirical finite law and its complete histories. If a large calibration LP is later required, use `response_matrix(..., sparse=True)` and `scipy.sparse.vstack(rows)`; the sparse triple-constraint test covers this path. This packet does not invent physical q/f support or replace the parent-owned actual-data application.

## Mathematical provenance

Definitions and constructive proofs are in `THEORY.md`; exact prototype results are in `EXACT_RESULTS.json`. Previously read primary sources and access receipts are preserved in `SOURCE_PROVENANCE.json`. The production tests instantiate those finite constructions rather than assuming the source papers prove HTT's physical admission:

- [Bertsimas and Popescu, probability optimization and dual majorants](https://www.mit.edu/~dbertsim/papers/MomentProblems/Optimal-inequalities-in-probability-theory-A-convex-optimization-approach-SIAM15.pdf).
- [Cho and Jacobs, disintegration and source-almost-sure conditionals](https://arxiv.org/pdf/1709.00322v3).
- [Chow and Liu, tree probability approximation](https://cs.nyu.edu/home/people/in_memoriam/roweis/csc2515-2006/readings/chowliu.pdf).
- [Vorobev, consistent marginal families and extensions, primary journal record](https://www.mathnet.ru/php/archive.phtml?jrnid=tvp&option_lang=eng&paperid=4710&wshow=paper).
- [Weissman et al., finite-alphabet empirical L1 concentration](https://shiftleft.com/mirrors/www.hpl.hp.com/techreports/2003/HPL-2003-97R1.pdf).

The common finite-law LP, Farkas/residual examples, nuisance-union counterexample, zero-separator construction, odd-cycle sharp repair, and discarded-history identity were explicitly derived and checked in the theory packet. The final physical usefulness depends on an independently justified common source and measurement law, not on the existence of these finite numerical consumers.
