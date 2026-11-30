# R152 C9 — one independent mathematical/numerical/code review

## Decision and scope

**Two reproducible implementation defects require bounded correction before declaring the reusable C9 API accepted.** Both are in generic law-diagram/completion helpers. Neither invalidates the four existing R152 scientific application results under their current call paths. No new mathematical research loop or native campaign is needed. This is one scoped review, not a global proof of the library, the physical model, every stored ray, or the original 60-node programme.

The parent identifies the reviewed production baseline as `f393fc2eb4896e687fc4236c5f3886c6fc87f83d` on `research/r69-observable-physics-bridges-20261118`. I reviewed its supplied local production copies and recorded their exact SHA-256 identities in `SOURCE_HASHES.json`. I did not independently query remote git, alter production files, run a native solver, push, or create subordinate reviewers. Root remains responsible for correction, regression verification and publication.

Read scope: the five new `htt/obsstat` module implementations; the three local mathematical handoffs; R9/R10; P1 and observation application code; targeted source/provenance/scope paths in the FIRAS/native/programme/replay/figure adapters; and representative actual three-template FIRAS and observation reports. Existing inherited `publication_functionals.py` and `spectral_moments.py` were treated as contracts rather than re-audited implementations. The entire canonical 33-template/every-application replay is not claimed as independently rerun here.

## F1 — suffix contraction can use an incomplete comparison state space

**Severity: medium, correctness blocker for the generic error-bound API.** Location: `htt/obsstat/law_diagram.py::connection_error` and its use of `dobrushin_coefficient`.

The routine checks the comparison kernel only at states carrying positive mass under each **reference** prefix. It then contracts earlier discrepancies using a Dobrushin coefficient computed over the comparison kernel's listed source rows. A state reached only by the comparison chain can be absent from its next kernel. Such an absent row is not represented in `defined_rows`, so the routine can report `unassigned_suffix_rows=False` and an unjustifiably zero terminal error bound.

Minimal reproduction: initial mass is at X=0. K1 maps it to Y=0; L1 maps it half to Y=0 and half to Y=1. K2 and L2 list only source Y=0 and map it to Z=0. All listed rows are normalized and marked defined. The routine returns averaged errors `[0.5, 0.0]`, comparison Dobrushin coefficients `[0.0, 0.0]`, and `terminal_probability_bound=0.0`. Direct composition `L2.push(L1.push(initial))` correctly rejects the missing positive source state. Completing L2 at Y=1 by mapping it to Z=1 gives terminal TV exactly 0.5, so the returned zero is not a completion-independent bound.

**Necessary correction:** validate comparison suffixes on the support needed by every hybrid K-prefix/L-suffix appearing in the telescoping argument. Reject a required missing/undefined row with a precise input error, or explicitly model it as unassigned and use a worst-case contraction bound. Checking the original L-chain alone is not sufficient in general: an intermediate K-prefix may feed an L-suffix with states the all-L prefix does not visit. A conservative structural support check is acceptable; no optimization or physical input is required.

**Minimal regression:** the reproduction must reject or return an explicitly unresolved/conservative bound; it must never certify zero. With the explicit complete L2 identity kernel, the terminal bound must be at least 0.5 and the measured terminal TV is 0.5. Retain a complete-kernel contraction example to show that valid contraction remains available.

**Invalidation scope:** calls to `connection_error` with missing comparison suffix states. P1 uses `path_information`, and the other three applications do not use this bound. Their stored estimates, exact moment witnesses and KL calculations are not changed by F1.

## F2 — compatibility-radius optimization drops existing auxiliary upper bounds

**Severity: medium, correctness blocker for the generic compatibility API.** Location: `htt/obsstat/law_completion.py::compatibility_radius`.

`FiniteLawRegion` explicitly permits bounded nonnegative auxiliary variables, and its ordinary optimizer preserves these bounds. `compatibility_radius` pads the matrices but calls `linprog(..., bounds=(0, None))`, removing all preexisting auxiliary upper bounds. Its reported residual also omits those bounds. It may thus certify a radius and candidate law that do not belong to the supplied base region.

Minimal reproduction: the base region has p0+p1=1, p1=a, and 0≤a≤1/5. It is nonempty and its ordinary `linear_bounds([0,1])` returns p1≤0.2. Add the identity measurement kernel with observed law q=(0,1) and radius 1/10. Since TV(p,q)=1−p1≥4/5, the exact minimum relative radius is **8**. The current routine instead returns status `optimal`, radius 0, witness `(0,1)`, and residual 0. Its hidden auxiliary witness is a=1, violating the original a≤0.2 restriction.

**Necessary correction:** preserve `(0, upper)` for every preexisting base auxiliary when constructing the expanded solver bounds. Give the new context slacks and radius their intended nonnegative bounds. Include existing auxiliary upper-bound violations in result residual verification, preferably by reusing the base region's residual checker on the original variable prefix.

**Minimal regression:** this exact fixture must give radius 8, p1=0.2 and a base-feasible full solver witness. Also preserve the existing no-auxiliary and zero-radius incompatible-context tests. The source region's constraints must remain effective under every compatibility-radius query.

**Invalidation scope:** base regions with nonredundant preexisting auxiliary upper bounds. For ordinary `with_contexts` TV auxiliaries, their individual caps may already be implied by the nonnegative total-slack constraint; that does not justify dropping arbitrary valid base-region bounds. The actual P1 completion regions come from `from_constraints` without preexisting auxiliaries and are unaffected.

## Executed evidence

1. `PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider tests/r152` in the supplied `r152_code` tree: **128 passed**, one third-party pytest deprecation warning, 3.71 seconds. This is the actual number available/executed in this review copy; it is not a claim to have rerun the parent's larger canonical validation set. The two reproducers expose missing cases despite the existing passing suite.
2. Inline `python -B` reproduction against the pre-fix code: both defects reproduced. The equivalent saved rerun command is `PYTHONPATH=. python -B ../r152_review/reproduce_findings.py`; this deliberately asserts the pre-fix defects and is not the post-fix acceptance test. `REPRO_RESULTS.json` preserves the observed scientific output and exact mathematical expected radius/TV. Root's concurrent correction and regression verification are outside this review.
3. Additional small mathematical discriminators, preserved in `DISCRIMINATORS.json`: a singular covariance with an exact channel plus nuisance gives z=y0−y1=−6 and variance 1; forward Gaussian KL agrees with a separate direct solve/log-determinant formula within 1.12×10^-16; the PSD-Gram-but-nonshiftable scalar sequence (1,0,0,0,1) is rejected; an exact singular two-component atomic measure on [0,1] gives feasible Hamburger/Hausdorff operators of rank 2; and the strict-event band excludes its lower and includes its upper endpoint.

## Mathematical and reporting conclusions retained

The Gaussian implementation has the correct reference-to-alternate KL direction, uses the alternate covariance in the mean penalty, and separates pointwise log-likelihood comparison from a conditional uniform envelope. The posterior bound requires a uniform log-ratio range and common proper prior/evidence premises; the actual observation adapter does not promote its fixed-nuisance point comparisons to such a posterior statement.

The identifiability implementation preserves declared covariance-null observations through exact affine constraints before nuisance profiling. It records numerical rank tolerance and original response scale, keeps aliases unresolved when appropriate, and does not automatically qualify working covariance as physical parameter covariance. The representative actual FIRAS report explicitly names the approximate published frequency correlation and nominal-frequency/fixed-template scope.

The exact moment core verifies the quotient operator identities after construction. Its support-free criterion includes the lower-kernel shift condition; the interval case checks exact range conditions and the Loewner interval. A positive polynomial witness and a B3/B4 common witness remain different statuses. The returned operator represents the exact supplied rational/dyadic tuple, with continuum positivity and wider ray coverage left unclaimed. The singular atomic and nonshiftable examples discriminate these conditions.

The common-law implementation keeps one candidate vector for joint events and a union of fixed-nuisance branches; it does not silently replace that union by a random nuisance mixture. Missing/domain-uncertified mass is retained. P1 explicitly uses 2,048 coupled working draws without an iid claim and preserves physical unknown mass 1. Event strictness and threshold-bin order are consistent with the declared definitions.

## Remaining limits, not new defects

Physical support authority, same-witness B3/B4 positivity, calibrated physical response/covariance/selection, anchor/null input, continuum error and physical history interpretation remain separate obligations. The absence of those inputs is not a code-test failure. This review does not replace the original programme acceptance conditions or certify novel physical detection. The only required next work from this review is the two bounded implementation repairs and their discriminating regressions, handled by root within C9.
