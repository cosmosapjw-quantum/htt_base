# Independent review of the single HTT theory loop

Date: 2026-11-30. Reviewer: `/root/htt_fresh_review`.

## Normalized claim and primary verdict

**Primary verdict: proved as written, for the repaired statements and the declared conditional theory scope.**

The reviewed claim is that the supplied finite-dimensional observation model,
compact-support positive matrix-moment model, finite law-completion model, fixed
Gaussian observation model, and explicitly typed probability diagrams support
the displayed identification, realization, compatibility and error bounds. The
five-view methodology evaluates typed tensor/path readouts and law functionals
from one joint law or one compatible law region. Its conditional theorems do not
claim to have supplied missing physical inputs or run a physical inference.

One material statement defect was found in the original tree-uniqueness
formulation. The parent repaired it by stating the required local Markov
condition explicitly. That change, its junction-tree counterpart, and the local
semantic clarifications below were inspected in the final candidate. **No
unresolved material mathematical defect remains within this review's scope.**

This verdict does not certify a native R151 positive measure, an actual HTT
posterior, observational confidence numbers, a native solver, repository
implementation, source acquisition beyond the preserved packet, or Bianchi
family attribution. None is required by the selected theory-and-handoff scope.

## Claim cards and dependency graph

| Claim family | Quantified objects and conclusion | Essential hypotheses and boundary |
|---|---|---|
| Observation quotient | Finite real spaces, `y=Az+B eta+epsilon`, `C>0`; `N=ker(P C^(-1/2) A)` is the nuisance-equivalence space, and `Lz` descends iff `N subset ker L` | Unrestricted linear nuisance; a nonlinear forward model needs its separately stated remainder/domain control |
| Compatible target support | Compact convex `K`, a nonempty residual fiber, and a linear target have the support dual (I9) and interval (I10) | Equality is an infimum statement; boundary dual attainment is not presumed; outer convexification is sharp only for the supplied outer set |
| Matrix moment realization | Hermitian `M0,...,M_(2d+1)`, `a<b`, finite matrix size: a positive matrix measure on `[a,b]` exists iff both interval localizers are PSD | Includes singular `H_d` and singular `M0`; the polynomial witness need not match B3/B4 |
| Full radiative completion | M0 through M6 and B3/B4 share one positive measure; feasible full carriers have a finite rank-one atomic representative and attained continuous-observation extrema | Compact physical support is an input; existence does not identify a separate native solution or a unique exact spectrum |
| Common law and likelihood | Finite conditional-completion kernels yield a compact event-probability polytope; fixed Gaussian mean/covariance perturbations give KL and likelihood bounds; uniform likelihood oscillation gives posterior TV control | Indivisible stored draws require discrete constraints; a proper common prior and positive finite evidence are required for the posterior statement |
| Probability diagrams | Standard Borel carriers and supplied couplings yield conditional kernels; finite tree/junction-tree products realize consistent marginals and are unique in the explicitly defined Markov class | Marginals alone do not identify a coupling; null-set versions, histories, missing domains and conditional independence retain their stated roles |
| Statistical confidence | Fixed finite latent alphabet, known stochastic responses, and within-context iid observations give a simultaneous law region and simultaneous view/function bounds | Cross-context independence is unnecessary; weighted/MCMC/source-summary draws do not inherit this sampling theorem |

The dependency structure is:

1. Actual source conventions and physical-domain inputs determine the admissible
   carrier and observation maps. This is a **source/convention/input** leaf.
2. Linear nuisance elimination and convex support calculus give identifiable
   targets and compatible fibers. These are **internal finite-dimensional
   proofs**, using standard finite convex duality.
3. Interval localizers give a quotient Hilbert space, a bounded self-adjoint
   multiplication operator and its spectral measure. This is an **internal
   constructive proof**, with independently checked literature overlap.
4. Common witnesses and positive mass give the finite completion polytope;
   finite LP duality gives sharp bounds. These are **internal finite-law
   arguments plus standard LP duality**.
5. Supplied edge/clique laws and disintegration give tree Markov sections;
   relative-entropy factorization quantifies discarded history. These are
   **internal proofs plus the standard Borel disintegration/entropy identities**.
6. The law-region coverage event implies every compatible law-functional bound
   simultaneously. The **bounded-independent-indicator concentration inequality**
   is now proved internally in S1: the log moment-generating function has second
   derivative equal to the tilted variance, bounded by `1/4`; integrating gives
   `g(h)<=h^2/8`, and exponential Markov at `h=4 eta` gives
   `exp(-2 n eta^2)`. This added paragraph and both union bounds were checked.
   Neither a physical law nor independence of five views is inferred from this
   step.

There is no circular implication from a chosen completion to its physical
admission, or from the finite checks to the universal theorems.

## Obligation matrix

| Obligation | Result | Decisive assessment |
|---|---|---|
| Singular matrix Hausdorff sufficiency | **Passed** | Adding localizers gives `H>=0`; their common kernel forces `J ker H=0`. The factorization `J=S* T S`, injectivity of `S*`, and the Hankel shift identities establish all moments through `2d+1` without an inverse of `H` or `M0`. |
| Spectral witness and atom count | **Passed** | The spectral projections of `T` give PSD weights at at most `rank H` distinct locations. This is a polynomial-moment bound, correctly separated from the full nine-function witness count. |
| Seventh-moment interval | **Passed** | Both Schur-complement range conditions are retained. The lower/upper Loewner interval is necessary and sufficient; the zero-degree empty-block convention is consistent. |
| B3/B4 witness identity | **Passed** | Section 6 requires the same weights and locations for all nine functions. The Caratheodory dimension count is `9 dim_R Herm_p`: 36 complex-screen or 27 real symmetric-screen rank-one atoms. |
| Full-carrier spectral nonuniqueness | **Passed** | The polynomial has a seventh-order zero at 1 and zeros at 8 and 16. Its value at 2 is 84, so the displayed nonzero Rayleigh-Jeans limit is consistent. This is an explicit counterexample, not an unrestricted uniqueness/no-go theorem. |
| Transport and rank-sensitive perturbations | **Passed** | The affine polynomial transform has the correct sign reversal for negative alpha, and noninvertible screen maps yield only a forward implication. Kernel preservation is required at singular PSD boundaries. |
| Signed `Q_sigma` versus gauge | **Passed** | The source's signed ratio is not replaced by a Minkowski gauge. Varying-anchor bounds retain joint dependence and positive denominator hypotheses. |
| Tangent versus finite identification | **Passed** | The zero-vorticity differential is correctly distinguished from the nonzero quadratic finite shift. The local affine tensor example is not extrapolated into a cosmological forward model. |
| Sharp convex support dual | **Passed** | Compactness makes the value function closed; biconjugacy gives equality of values. The statement correctly avoids universal dual attainment. |
| Common completion LP and domain | **Passed after semantic clarification** | Conditional refinement of a partial-data cell is explicit. Deterministic indivisible draws and globally shared nuisance assignments require the stated additional constraints. Cemetery/domain mass is preserved. |
| Gaussian KL, likelihood and posterior TV | **Passed** | Covariance whitening, determinant signs, the `rho<1` condition and all factors of two are correct. The posterior envelope is `tanh((b-a)/4)`, conditional on a uniform log-likelihood range. Observation-law and posterior-law comparisons remain distinct. |
| Tree and junction-tree uniqueness | **Passed after restriction** | The repaired text requires each new variable/block, conditional on all previous variables, to use only its declared parent/separator kernel. This is the factorization needed by the proof. |
| Cycle compatibility and memory cost | **Passed** | Binary disagreement gives the sharp maximum-edge repair TV of `1/3`. The CMI identities are valid in extended nonnegative reals; adjacent marginals do not supply a CMI estimate. |
| Connection-error propagation | **Passed** | The noncommuting telescoping order is correct. Prefix averaging uses the K-path law and contraction uses the L-suffix. Path functionals require augmented history; terminal contraction is not silently transferred to path events. |
| Simultaneous confidence region | **Passed** | The one-sided subset union bound has factor `2^k`; a further context union bound needs no cross-context independence. The cap at radius 1 is valid because its failure event is empty. |
| Entropy representative and strict tails | **Passed** | Strict convexity gives a unique rule-selected representative, not a uniquely identified physical law. Affine-face Pythagorean equality and nested update are correctly restricted. Weak convergence alone does not control strict tails at atoms. |
| Native solver/data inference/repository code | **Out of scope** | No such completion or execution is asserted by this review. |

## Findings and inspected resolution

### L-TREE-CI — material uniqueness hypothesis; resolved

**Original defect.** Independence only between different child subtrees is
vacuous on a chain rooted at one endpoint. For example, fair independent
`X0,X1` with `X2=X0` has both adjacent pairs independent, just as the fully
independent law does. Both satisfy the vacuous one-child statement, while their
joint laws differ. Therefore that wording did not imply the claimed unique
extension.

**Smallest correction applied.** L3 now requires
`P(dX_j | all previously introduced variables) = K_(j|parent)(X_parent,.)`
almost surely in a parent-first order, with the equivalent whole-subtree
separation condition. The junction-tree paragraph uses the corresponding
separator-conditioned rule for each new block. The existing factorization
proof now proves the restricted uniqueness claim. Inspection of these exact
paragraphs closes the finding. No new theorem or research cycle was required.

### C1-CELL-KERNEL — source-semantic ambiguity; resolved

The LP permits splitting one cell's mass across witness values. Its exactness
therefore concerns a conditional law-completion model. A set of indivisible
stored draws with one deterministic completion each is generally nonconvex;
calibration constraints do not automatically preserve equivalence to its LP
relaxation. The revised C1 explicitly defines `p_(i alpha)/w_i` as a conditional
kernel, labels the indivisible case as requiring discrete constraints, and
requires globally shared assignments to be represented jointly. This is the
correct source-preserving interpretation.

### L-OPERATOR-LINEARITY — local assumption clarification; resolved

L1a now explicitly requires a positive **linear** unital operator and identifies
linearity as the reason for finite additivity. The finite-state converse is
likewise stated with linearity. This avoids reading a nonlinear positive
functional, such as a supremum, as a probability kernel.

### S-DIAGRAM-LOCATOR — representation issue; resolved

The methodology note now points to the actual
`math_law_diagrams/probability_diagram_connections.md`. This correction has no
effect on mathematical validity.

## Independent calculations and source checks

The reviewer wrote and ran `review/independent_checks.py`, without reading,
importing or rerunning the authors' finite-check scripts. Command:

```bash
python3 review/independent_checks.py
```

Observed result: exit code 0; SymPy 1.14.0; three exact calculation groups in
`review/INDEPENDENT_CHECKS.json`:

1. A separate three-atom, three-channel example has `rank(M0)=2` and
   `rank(H1)=3<6`, with noncommuting matrix weights. The quotient operator is
   exactly `diag(0,1,3)` and reconstructs M0 through M3. Both localizers and
   kernel annihilation are checked without an inverse of `H1` or `M0`.
2. For the unit-disk fiber `z1=1`, the hidden-coordinate support is zero, while
   the dual sequence is `sqrt(1+t^2)-t=1/(sqrt(1+t^2)+t)`. It is positive for every
   finite nonnegative t and tends to zero. This discriminates the asserted
   infimum from an unjustified attainment claim.
3. Two-point laws `(3/4,1/4)` and `(1/4,3/4)` arise from likelihood weights 1 and
   9. Their TV is exactly `1/2=tanh(log(9)/4)`, checking the sharp posterior
   constant independently.

These checks falsify concrete boundary mistakes; they are not exhaustive
verification or substitutes for the displayed proofs. Author-run finite
results remain author evidence, not reviewer reruns or native-solver evidence.

The reviewer directly inspected the preserved P1 functional source excerpts and
R151 derivation. The source's signed scalar ratio, typed sector utilization,
strict tails, full draw mass, same-contract depth ratio, coherency positivity,
and independent B3/B4 are represented faithfully. The remote source identity is
the supplied pinned commit `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`; this review
did not resolve a later branch tip or execute its code.

Primary literature checks made in this review:

- Fritzsche, Kirstein and Maedler, *The Matricial Szego Mapping from the
  Perspective of Schur Analysis*, [DOI 10.1007/s11785-024-01629-8](https://link.springer.com/article/10.1007/s11785-024-01629-8),
  equation (5.1), the following nonnegative interval-sequence definition,
  Theorems 5.3 and 5.11. These match the required complex-Hermitian, possibly
  singular interval moment criterion after notation translation. The new
  packet's self-contained construction is not presented as a novel general
  Hausdorff theorem.
- Fritz, *A synthetic approach to Markov kernels, conditional independence and
  theorems on sufficient statistics*, [arXiv:1908.07021v8](https://arxiv.org/html/1908.07021v8),
  Section 4 and Example 11.3/Proposition 11.17. These support the declared
  standard Borel conditioning scope and the distinction from arbitrary
  measurable spaces.
- Hoeffding's original article identity and bounded independent-summand scope
  were checked against the [publisher record](https://www.tandfonline.com/doi/abs/10.1080/01621459.1963.10500830).
  Direct access to the attempted original-paper scans was unavailable (one
  timeout and one bot-denied repository); no full-paper read is claimed. The
  standard one-sided Bernoulli Hoeffding bound is now also derived directly in
  S1 by the bounded-variable log-mgf argument. That argument, its indicator
  substitution and both union bounds were checked; no new original-paper read
  is claimed by this local mathematical verification.

Other standard finite-dimensional leaves (spectral theorem, Schur complement,
Caratheodory, closed convex duality, finite LP duality, Pinsker and the entropy
chain rule) are used in their stated usual domains. This is not an audit of the
entire historical ancestry of those theorems or the source project.

## Strongest safe handoff and remaining obligation

The packet supplies a coherent conditional method: retain signed tensor/path
carriers; constrain the common physical or working law; distinguish realizable
radiative moment data from actual native-source positivity; evaluate dependent
views through that one law or its feasible region; and quantify information or
connection loss for the selected output. The exact finite constructions and
counterexamples are sufficient for the requested theory handoff.

The remaining work is application-specific input or a separately authorized
implementation: actual physical response and anchors, source-matched covariance
and sampling law, qualified support/positive realization, and paired-depth or
history information. No additional generic review or larger mathematical cycle
is needed to close this selected task.

## Review provenance and audited revisions

This was the one fresh-context independent native review for this bounded
objective. The reviewer did not author the production derivations, created no
child agents, and changed only files under `review/`. The parent made the
production repairs. A targeted inspection of the repaired statements was part
of this same pass. Model/effort telemetry was not independently observed and is
not inferred from an agent label.

Instructions read: PhysMath Research Loop 1.3.0 `SKILL.md` and
`references/POLICY_INTEGRATION.md`; Mathbox 4.0.0 `proof-audit/SKILL.md` and its
relevant obligation checklist; current-source `AGENTS.md` supplied in the packet.

`review/REVIEWED_REVISIONS.json` records SHA-256 identities of the seven final
source/claim documents inspected. These are snapshot byte identities, not a
claim that future edits have automatically been reviewed.

### Final bounded revision note: S1 log-mgf derivation

After the initial record, only `STATISTICAL_METHODS.md` changed. The added text
is the opening proof paragraph of Theorem S1, beginning with
`**증명.** 사용한 bounded-variable bound도 직접 확인할 수 있다.` and ending before
the existing finite-alphabet TV argument. It supplies `g''(h)=Var_h(X)<=1/4`,
`g(h)<=h^2/8`, and the choice `h=4 eta`. These steps are correct: boundedness
justifies differentiation, the tilted law still has support in `[0,1]`, and
`-n h eta+n h^2/8=-2 n eta^2` at that choice. The following indicator sentence
was changed only to refer to this directly derived bound.

The prior document SHA-256 was
`ecf46d3f5f4604a0a54e3265eb65360ee37e959d6ccb8ba5c81d9efa4b9c1ef4`.
The inspected replacement SHA-256 is
`3c4995d52f196ee875d3c03e819696937ba725f463c125cc11de6291b954dec2`.
The inserted proof paragraph itself has SHA-256
`12782c71447b7b71cb985e2a732e953cb8fc593c5a20a14ea46816c09618fcb9`.
Removing that addition and restoring the local bound-reference wording
reproduced the prior document SHA exactly. The theorem's assumptions and
conclusion are unchanged. This was a targeted continuation of the same review;
no other proofs or author computations were rerun or edited, and the primary
verdict is unchanged.
