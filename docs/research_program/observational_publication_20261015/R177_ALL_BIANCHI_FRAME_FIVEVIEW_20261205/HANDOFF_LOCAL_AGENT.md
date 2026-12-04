# Local coding agent handoff — after R177 all-Bianchi inverse and five-view research

You are the local coding agent for
`/home/cosmosapjw/Dropbox/bianchi/htt_base`.

## Checkpoint and preservation

Work in the existing branch `research/r162-frg-observable-closure-20261202`.
The independently verified pre-R177 HEAD was
`bd6c8128ec99418c9cbec91bbe76088a695a3f4b`, tree
`738e48b2e0df68dea52c6e4404006052314731f9` (R176).
The R177 commit/tree are supplied with the delivery; resolve the commit containing
this package rather than assuming HEAD has remained unchanged.

Package:
`docs/research_program/observational_publication_20261015/R177_ALL_BIANCHI_FRAME_FIVEVIEW_20261205/`.

Read actual HEAD/tree, status, root AGENTS, this package's BASELINE, PRESERVATION,
MANIFEST, DECISION, THEORY, PAPER_BLUEPRINT and independent review before edits.
Preserve all 15 pre-existing dirty tracked files and 1,129 baseline untracked
files. The older number 323 was a compressed status-entry count, not file count.
Preserve R165--R177, the original R32 and R176 manuscripts, theoretical manuscripts,
BASS/native solver, R78 INTEGRATED_DAG and both 291-entry PR backlogs. Use one
production writer, the existing checkout, and no unsolicited main merge.

Resource envelope: `taskset -c 0-7`, `OPENBLAS_NUM_THREADS=1`,
`OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`,
`PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=.:htt/src:htt`, `.venv/bin/python -B`,
pytest `-p no:cacheprovider`, and `git -c pack.threads=8 push` on the authorized
research branch. No publication submission or third-party messaging is authorized.

## Settled R177 results: use them, do not rediscover them

1. All Bianchi Lie types and 16 metric strata have verified Ricci, Gauss/Codazzi,
   dust initial-data construction and scalar characteristic/inverse APIs.
   Physical material tilt and passive observer boost are separate parameters.
   This is not an all-type Einstein--Boltzmann evolution solver.
2. In an identified normal Fermi frame the full instantaneous scalar generator
   determines H, sigma, a, N0 but not tau=tr(N)/3. Class B Jacobi fixes tau;
   class A plus scalar curvature leaves the allowed Gauss roots. A full generator
   time jet fixes tau if sigma!=0. A single CMB sky is not this input.
3. For already constraint-qualified N=N0+/-t I and fixed epsilon,j, put
   d=epsilon-|j|²/epsilon, Delta=2tN0/kappa. Some common positive-kinetic shear
   derivative exists iff ||Delta||*/2<=d. At equality only a singular contact
   occurs. This is an application of a known PSD base-norm fact, not a new
   matrix theorem; passing it does not accept every supplied derivative.
4. The explicit VIII/IX coasting pair in THEORY §6.1 is valid over t>=t0:
   strict DEC, conserved phenomenological sources, distinct 4D invariant ratios
   54451/156025 vs 77491/156025, identical *homogeneous scalar* photon propagators
   for matched initial data. It is not an Einstein--Vlasov pair or a common
   microscopic-action example. Spatial and polarized propagation differ in
   principle and were not equated.
5. For a nonstationary class-A ambiguous history N=(D+sI)/A, D!=0, if all D:pi
   is supplied by separately collisionless homogeneous massless radiation,
   conservation of A^4 D:pi forces s=-2tr(D³)/tr(D²). Normal-isotropic other
   matter is allowed. This is necessary, not sufficient. D=0, constant A,
   interacting radiation and arbitrary massive/anisotropic sources are outside
   the proof. Both explicit DEC branches fail this restricted source condition.
6. Reuse the original R68 STF basis, R69 flux-stress gauge, R70 streaming,
   R7 harmonics/observer transform and verified RKTE mass-shell/Kasner sources
   listed in SOURCE_REUSE. The five views are dependent outputs of signed x.
   Keep physical moment Q, difference-body Q, and statistical Q typed separately.
   Original G_F is finite F(end)-F(start), not the derivative. Its strict-event
   Kasner emission jump is already proved and implemented.
7. Five same-sky product disagreement is about 6.60%, 3.36%, 1.80% at fit
   ceilings 5,8,12. The historical 150/150 FFP split gives Q²=7.6589433 and
   strict Pi=132/150; tangent quotient gives 7.4509952 and 111/150. Its large
   unconstrained beta values prohibit interpreting that quotient as finite
   physical deboost. These are validation controls, not Bianchi inference.

## First concrete deliverable

Draft a new conditional inverse/kinetic manuscript following PAPER_BLUEPRINT,
without rewriting R176. Generate tables from frozen JSON; include full proofs,
frame/unit/domain definitions, the actual scientific counterexamples and closest
primary antecedents. Keep same-sky diagnostics in a methods section/appendix.
Do not claim that general Bianchi equations, shear-free backgrounds, Euler trace
invariance, moment existence or PSD base norms are new. Decisive external
novelty/significance remains `not_established`; the narrow inverse/kinetic
application is a candidate that must survive this explicit literature comparison.

## One next bounded theory/coding question

Investigate the **massive collisionless extension** of the finite-history
constraint using RKTE's existing massive mass-shell transport and the R177
Lie/constraint code. Specify a fixed source law, finite-energy/moment assumptions,
normal frame, and expanding or merely nonconstant interval before computing.
Analyze the redshifting radial moment integral and conserved angular quadratic
form. Establish a theorem with its regularity conditions or construct an actual
positive-distribution counterexample. Do not declare sufficiency from the trace
condition, a few time samples, or an inverse-defined stress tensor. Do not
re-solve the already closed massless or phenomenological DEC cases.

Implement only what this question requires in a new isolated package within the
same checkout, reusing R177 as immutable input. Validate against analytic limits,
the actual RKTE source identity and an independent derivation. If this cannot
produce a new result within its explicit bounded attempt, record the exact
obstruction and finish the scoped paper/note instead of starting mock inflation
or another broad audit ladder. R177 has already used five bounded repair passes.

## Existing public-input automation

Use `scripts/r177/acquire_minimal.py` and cache
`/mnt/extdrive/htt_r177_minimal_public`. The two whitelisted, size/hash/schema-pinned
URLs fetch 410,127 bytes total: official Planck PR3 fiducial spectrum (205,647 B)
and fixed-commit McEwen VII_h model fixture (204,480 B). Cache replay downloads
zero new bytes. They add no observational realizations or joint likelihood.
No further dataset is required for the selected theoretical question. Do not
silently download survey maps or simulation banks.

## Validation and exact blocker

Final scoped suite: 37 tests + 28 subtests passed; command receipts and independent
oracles are in the package. Re-run the affected subset after code changes:

```sh
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=.:htt/src:htt .venv/bin/python -B -m pytest -q \
-p no:cacheprovider tests/r177
```

The four standalone A1--A4 algebra axes actually passed. The unchanged canonical
CAS aggregate is **CAS_BLOCKED**, because ordinary `sage -c` enters a stalled
editable Meson/ninja rebuild during preflight. Restore the genuine pinned Sage
entrypoint, then rerun the unchanged run-adjudicate contract. Do not alter the
validator, add a fake shim or register a retrospective exception. A1--A4 covers
bounded component algebra, not all new abstract/history proofs. Keep environment
failure, numerical failure, physical exclusion and priority uncertainty separate.

Stop when the manuscript and the one selected material-law question have concrete
outputs, validation and a publication disposition. Do not restart frozen
CF4/CLASS/radio fits or combine unrelated significances.
