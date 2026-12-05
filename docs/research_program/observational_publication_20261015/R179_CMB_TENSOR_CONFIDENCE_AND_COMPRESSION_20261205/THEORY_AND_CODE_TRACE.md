# R179 — theory, observation and code closure

The selected work is the full R1–R10 theory track followed by C1–C10 scientific
coding, within one observational study. The earlier all-Bianchi R177/R178 results
are prerequisites and are not rerun or silently broadened. This file records
actual mathematical and empirical work, not ten labels standing in for it.

## Physical and statistical objects

The source carrier is a signed real thermodynamic-temperature vector in the
frozen order m0, sqrt(2) Re Y_lm, sqrt(2) Im Y_lm. A positive sine column has
complex alm -i/sqrt(2). Keep separate observation, signal, noise and paired arms
for each Commander/SMICA ID. The full low-order carrier is 12D (ell2+3); its
quadrupole is a 5D STF image. The two product arms form a single 24D paired
observation, not two draws from a cosmological population.

R69's physical map and R177/R178 transport fix the sign and frame. Normal-frame
photon energy obeys d log E/dt = -H - sigma_ab k^a k^b. A given homogeneous
history, emission surface and frame determine the temperature response. General
Bianchi types require their actual k(t,n); physical matter tilt and an endpoint
observer boost are separate. In fixed-axis Bianchi I only, isotropic emission
gives T(n)/Tbar = [n^T exp(2B)n]^(-1/2), B = integral sigma dt and
Tbar = Te ae/ao, not the nonlinear sky average. To first order,
u(n) = -T_microK n^T B n. Thus ||u||² = (8pi/15)T_microK² tr B². The measured
body is in coefficient units. Any physical interpretation remains conditional
on this particular forward model and the additive residual law. We do not fit
Lie-algebra parameters, full time generators or matter distributions to a
single temperature sky.

For y=A theta+Z, fit a mean mu and covariance S only on the 150 even IDs.
The odd 150 calibrate T(z)=(z-mu)^T S^-1(z-mu); use its 144th ascending score t.
Accept theta iff T(y-A theta)<=t. Fixed-training exchangeability gives at least
144/151 coverage over calibration AND a new target, not conditional on realized
calibrators or the observed foreground. Archive-driven question selection has
no newly established post-selection guarantee. An inclusive p and the strict
empirical exceedance Pi are different typed outputs.

The main derivations, including nontrivial steps, are in THEORY_CLOSURE.md.
Whitened SVD supplies m = ||(I-DD+)L^-1(y-mu)||². The available residual budget
is t-m. A negative budget means an empty set, not a zero upper limit. In
common/contrast coordinates, Schur elimination gives

    T_theta = d^T E^-1 d + (z-G theta)^T V^-1 (z-G theta),
    V=J-K E^-1 K^T, z=j-K E^-1 d.

For a free common carrier, m=d^T E^-1d. For a pure quadrupole in the full
ell2+3 readout, the unexplained common octupole adds another nonnegative term.
The nearest contrast point within e^T E^-1e<=t gives the exact minimum
deterministic differential correction r*. This is not a foreground estimate or
a license to fit extra covariance. Unrestricted common bias remains confounded:
(theta,b_common) -> (theta+h,b_common-h) leaves both products unchanged.

The hot-area acceptance rule uses only the single residual value F(x-theta)
for each candidate, but computing those values still retains the signed x.
Its unbounded acceptance inverse does not imply that the entire translated
F-family has no information. The continuum constructive proof retains any
fixed octupole O: rotation continuously joins lambda(x²-y²)+O to its opposite
quadrupole, and antipodal parity makes the two occupancies sum to one. An
intermediate rotation has F=1/2 for every lambda. The calibrated interval
contains that value. A separate finite-grid dominance certificate verifies
the same accepted ray for the actual numerical operator, avoiding a conflation
of empirical quadrature with a proved continuum integration error.

## Theory track: completed bounded obligations

| Stage | Actual work and evidence |
|---|---|
| R1 — location/contract | Read actual HEAD/tree, R178 decision and protected baseline; selected the observational inverse problem in EXPERIMENT_CONTRACT.md. The latest request supersedes the stale R178 pointer toward another purely theoretical extension. |
| R2 — evidence/reuse | DATA_INVENTORY.md binds R156 native scores and matched IDs. LITERATURE.md and LITERATURE_SEARCH.json compare original equations, not only titles. Reuse R68/R69 signed geometry, R156 estimator and R177 frame/sky operators. |
| R3 — claim/premise alignment | Distinguish delivered coefficient shift, leading-order integrated B, residual law, source response and global Bianchi history. Existing covariance/template methods and R165 contrast result are credited. |
| R4 — candidate construction | Compare productwise, arithmetic-common, joint 10D, joint 24D, pure-quadrupole response, candidatewise F acceptance, and registered VII_h projection. Choose L6 primary rather than selecting the smallest tail. |
| R5 — constructive derivation | Derive finite-rank inversion, SVD/Schur profile, trust-region dual including hard case, minimum discrepancy budget, and fixed-octupole occupancy witness. THEORY_CLOSURE.md contains explicit formulas and proof. |
| R6 — independent checks | Separate contributor derives the block formulas and verifies dense 24D algebra. Root checks signed STF synthesis; independent C9 reviewer re-derives the occupancy argument and data inversion. |
| R7 — discriminating calculation | Actual R156 response identity, preliminary source-bound fit and independent symbolic fourth-moment/sign/Schur checks; no heavy solver run. Symbolic tool warnings are preserved in SYMBOLIC_CHECK.json; no new four-axis CAS gate is claimed. |
| R8 — decision | A finite common-only region and empty paired region have distinct interpretations. The constructive occupancy limitation is restricted to its acceptance rule. No physical shear/family result or decisive priority is admitted. |
| R9 — reusable result/code | THEORY_CLOSURE.md, EXPERIMENT_CONTRACT.md and the function map below bind formulas to implementation and validation. |
| R10 — compact handoff | Frozen R178 evidence, new observational question and exact obligations are preserved here and in CONTINUATION_PROMPT.md, followed by the authorized coding track. |

## Coding track: completed bounded obligations

| Stage | Actual work and evidence |
|---|---|
| C1 — baseline/acceptance | BASELINE.json captures exact HEAD/tree, 22 dirty tracked files, 1129 pre-existing untracked paths and protected hashes before R179 writes. Only new R179 paths are changed. |
| C2 — equation/data/code | inputs.load/extract bind SHA, IDs, native normal equations, beam/pixel factors, basis and original-fit parity. SOURCE_REUSE.json records imported module identities. |
| C3 — numerical design | Cholesky whitening and SVD avoid a large inverse; dimensionless secular equations give unit-covariant radius and nearest-ellipsoid solutions. Angular grid scope and template projection are explicit. |
| C4 — DAG/resources | Cached scores -> carrier -> fixed train/calibration -> inference/angular results -> tables/figures/PDF. Three small external files -> separate control. Capped 8 cores, one BLAS thread; no reprocessing of 724.8 GB raw simulations. |
| C5 — implementation | Complete executable paths in inputs.py, inference.py, run_analysis.py, acquire.py, external_control.py, template_control.py and build_paper.py. |
| C6 — implementation tests | Actual pytest commands and exit codes are in execution logs/receipts. Rank/tie, singular response, hard case, KKT, temperature-unit, original signed-synthesis, parity and pinned-download failures are exercised. |
| C7 — scientific correspondence | Input response agrees with synthesized columns; endpoint isometry matches the original signed design. Common/contrast scope is not borrowed across estimators. Solar-axis differential and VII_h projected controls have specific physical limits. |
| C8 — stability/reproduction | L3/L4 sensitivities, doubled angular grids, primal/dual radius, independent direct/SVD fit, independent Schur profile, kelvin/microkelvin regression and native ELC response residuals. |
| C9 — independent review | One fresh-context reviewer independently rebuilds the main results from J1, identifies a dimensional tolerance bug, checks the fix and reviews manuscript claims. Findings and targeted closeout are in INDEPENDENT_REVIEW.md. |
| C10 — decision/handoff | DECISION.json, REVISION_LOG.md, executed manuscript build, preservation record, input/output manifest and CONTINUATION_PROMPT.md. The branch receipt is a separate Git publication identity, not scientific evidence. |

## Function-level trace

| Mathematical object | Implementation | Validation |
|---|---|---|
| Native masked response H_p,L | inputs.extract | R156 fit parity, injected-column identity, independent least-squares replay |
| S and held-out order statistic | inference.Metric / threshold / rank_p | finite rank enumeration, ties, paired ID binding |
| General A preimage | inference.region | independent dense covariance + Schur, singular response test |
| Largest accepted norm | inference.maximum_norm | hard case, dense circle, dual/primal, change of units, independent SLSQP |
| Minimum correction r* | inference.distance_to_ellipsoid | KKT and dimensional covariance, independent eigenbasis solve |
| Signed B ↔ u | inference.coefficient_to_stf | original R177 design and Frobenius identity |
| F and paired sky signs | run_analysis.occupancy/angular | symmetric grid parity, two resolutions, explicit accepted ray |
| Public file identity | acquire.validate/acquire | pinned byte length/Git blob, subsequent SHA256, fail-closed test |
| Separate ELC operator | external_control.reduce_maps | unit-input native columns and normal-equation residual |
| Truncated physical template | template_control.run | pinned existing fixture, native response, explicit omitted power |
| Manuscript claims/numbers | build_paper.build | JSON-generated tables/macros/figures, compiled PDF and log audit |

## Publication decision

This stage completes a bounded observational-methods manuscript. The
data-specific minimum discrepancy and the occupancy acceptance construction
are concrete research outputs. Their worldwide priority and decisive
cosmological significance are not established. The coherent interpretation is
a scoped methods paper or research note, with author/editor assessment still
required. No additional local mock-count inflation or repetition of the frozen
fits resolves the absolute common-bias or upstream residual-law obligations.
