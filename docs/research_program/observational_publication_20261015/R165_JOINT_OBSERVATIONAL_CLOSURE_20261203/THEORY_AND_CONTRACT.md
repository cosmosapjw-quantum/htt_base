# R165: joint observational closure — theory loop and coding contract

Date: 2026-12-03 (Asia/Seoul). Baseline: 2da8f5a1879fa1eda58fc5e281150c936abd879f, branch research/r162-frg-observable-closure-20261202.

Owner request: complete R1–R10 and then C1–C10 for observational data/statistical methodology, with cross-data inference and a literature audit; no theory-manuscript or BASS work, no new observational downloads, at most five substantive post-loop revision rounds. Existing external-drive data and their already-local documented reductions only. This document is a computational contract, not a manuscript.

## R1 — Question, scope and success criteria

Can already-local data distinguish an apparent large-scale anomaly from shared response, calibration, selection, or covariance assumptions, and what survives a genuinely paired or held-out comparison?

Four bounded products:
1. Calibrated use of unknown-cross-covariance discrepancy bounds, with explicit fixed-marginal and estimated-covariance distinctions.
2. Pantheon+ residual prediction by three existing CF4 reconstruction products and the released redshift correction, on identical rows and covariance.
3. Reciprocal same-object RACS-low/mid/high–NVSS spectral/flux-transfer diagnostics, spatial block covariance and held-out transfer to threshold marks.
4. Commander–SMICA differences using aligned FFP realization identifiers, instead of independent-map covariance.

Success is reproducible outputs, documented assumptions, scientific falsifiers and bounded claims. A positive cosmological discovery or a new statistical theorem is not an acceptance criterion. All executable tasks close; absent physical covariance remains specifically unresolved. Original science DAG remains 60 nodes / 129 edges, next SQ-CF4.

## R2 — Evidence reuse and literature comparison

Use current EDD release through scripts/cf4_release.py whenever raw CF4 catalogue rows are needed. Do not silently reuse the superseded VizieR release. Use original Pantheon+ external files and full STAT+SYS covariance, exact source hashes. Use fixed R164 common radio mask, exact catalogues and four-band source identities. Use existing Planck reduction bundles only after their raw-input provenance is checked.

Critical primary-source correction:
Hanebeck & Horn (2003), "Data validation in the presence of imprecisely known correlations", DOI 10.23919/ECC.2003.7086438, https://isas.iar.kit.edu/pdf/ECC03_Hanebeck.pdf.
Its equation (2) is the same canonical-correlation cap as R161, and section 4 optimizes the same covariance-envelope discrepancy. R161's scalar representation is a notation translation, not a defensible new-theorem priority claim. Koch (2025), PRD 111 033002, https://arxiv.org/abs/2410.22333, supplies related modern robust hypothesis tests.

The separate literature record compares current radio count analyses, source selection/flux calibration, peculiar-velocity corrections, and the latest Gaia work. Absence of an identical paper in this search is not proof of novelty.

## R3 — Assumptions and evidence classes

Established: Gaussian conditioning; linear projection of nuisance designs; Wishart/Hotelling calibration when its sampling assumptions hold; shared-signal cancellation in same-realization differences.
Literature-supported: bounded-correlation covariance envelopes and robust hypothesis tests.
Derived here: contract-level algebra connecting those results to the exact estimands below.
Numerically checked: finite seeded experiments, regression invariants, matching and ID alignment.
Implementation-verified: only after actual C6/C7 test/run evidence.
Conditional: working Pantheon covariance, fixed field regressors, spatial-cluster radio reference, FFP simulation adequacy.
Unresolved: physical cross-probe covariance/selection/calibration, map foreground/systematic completeness, absolute attribution of a radio relative-flux pattern.
No Bayesian evidence, cosmological sigma, Bianchi inference, independent replication, or global family identification is implied by the conditional diagnostics.

## R4 — Estimands and common coordinates

### Bounded covariance

For d = X - Y in a fixed p-dimensional coordinate system, let A,B be SPD marginal covariances and
Cov(X,Y) = A^(1/2) K B^(1/2), ||K||_2 <= rho, 0 <= rho < 1.
Then S(K) = A+B-C-C^T, and q_min(d) = inf_K d^T S(K)^(-1)d.

### Same-object radio transfer

Let ell_j=ln S_j and x_j=ln nu_j, using MHz consistently (only ratios matter).
The outcome is
y = ell_M - ell_N - r(ell_H-ell_L),
r = (x_M-x_N)/(x_H-x_L),
with nu=(887.5,1367.5,1655.5,1400.0) MHz for L,M,H,N.
Low/high determine the spectral slope; mid/NVSS supply the near-frequency transfer. This is not the identically zero sum of three log ratios.

Fit intercept, ICRS dipole, five STF quadrupole components, and declared brightness/spectral/morphology controls. Match distinct same objects with reciprocal nearest neighbours; exclude ambiguous/extended sources in the compact variant. Covariance is paired across outcomes and spatial clusters. All tested radius/cut/control/block variants are reported.

### Pantheon and velocity fields

Use 411 frozen non-calibrator rows, zHD in (0.023,0.10], 349 unique CID, full released STAT+SYS covariance. For flat Omega_m=0.3 define dimensionless chi(z)=integral_0^z dz/E(z); keep c=299792.458 km/s explicit.
At fixed zHEL:
y_CMB = m_b,corr - 5 log10[(1+zHEL)chi(zCMB)] - 25.
The fixed numerical centering 25 mag is not fitted to the data.
For a radial velocity endpoint v,
z_cos = (1+zCMB)/(1+v/c)-1,
g_v = 5 log10[chi(z_cos)/chi(zCMB)].
Then y_CMB = nuisance + g_v + residual. Positive recession velocity lowers g_v. Released zHD is a fourth endpoint. Positions are initially x_SG=(c/100)chi(zCMB)n_SG in Mpc/h. Real-space iteration is a sensitivity, not an unannounced change of model.

### Paired component difference

For observed vectors a_C,a_S and matching simulation indices i,
d_obs = a_C-a_S, D_i=A_C,i-A_S,i.
Cov(D)=Cov(C)+Cov(S)-Cov(C,S)-Cov(S,C).
The covariance of independently combined maps is not the covariance of their difference.

## R5 — Substantive derivations

### Envelope calibration and numerical safety

For any t>0 and admissible K, weighted Cauchy–Schwarz gives
S(K) <= H(t)=(1+rho*t)A+(1+rho/t)B.
Thus q_lower(t)=d^T H(t)^(-1)d <= d^T S(K)^(-1)d.
The sharp envelope is q_min=max_t q_lower(t). At its stationary point,
w=H(t)^(-1)d, t=sqrt[(w^T B w)/(w^T A w)].
The attainable cross block is
C*=-rho (A w)(B w)^T / sqrt[(w^T A w)(w^T B w)].
Checking S(C*)w=d and the whitened norm verifies attainment numerically; it does not estimate the true physical cross covariance.

If d~N_p(0,S0), A,B are fixed known matrices, the true cross block is in the declared set, and p was not selected from d,
p_env=Pr(chi2_p >= q_min)
is uniformly conservative: q_min<=d^T S0^(-1)d and the latter has the chi2_p law. Any lower envelope q_lower(t) is also conservative, so optimizer underconvergence need not invalidate size; a feasible primal upper bound must not be substituted.
For a fixed prechosen vector w the sharp directional variance bound is a+b+2rho sqrt(ab), with a=w^TAw,b=w^TBw. Data-selected directions cannot use a one-degree-of-freedom cutoff.

Estimated marginal covariances and surrogate physical laws do not satisfy that theorem automatically. If nu*C_hat~Wishart(S0,nu), independent of d, then ((nu-p+1)/(nu*p)) d^T C_hat^(-1)d has F(p,nu-p+1). A sum of separately estimated covariances is generally not one Wishart matrix. Estimated means also add predictive covariance; bootstrap samples do not become independent Gaussian mocks.

### Radio spectral cancellation and residual confounding

For a pure same-source power law ell=a+alpha*x, the contrast annihilates both a and alpha exactly.
For ell=a+alpha*x+(kappa/2)x^2+cal(x),
y=(kappa/2)(x_M-x_N)[(x_M+x_N)-(x_H+x_L)]
 + cal_M-cal_N-r(cal_H-cal_L).
Therefore sky-dependent curvature, variability, resolution, matching errors, and selection can imitate relative calibration. Compact selection addresses one class of these effects but does not identify an absolute gain.

For cluster score U_b=X_b^T(y_b-X_b beta_hat), the sandwich is
V=(X^TX)^(-1) [sum_b U_b U_b^T] (X^TX)^(-1)
with the documented CR1 correction. Identical cluster weights are used for all outcomes so their covariance is retained. Spatial clustering is an approximation; neither a chi-square reference nor bootstrap (1+k)/(B+1) is a finite-sample exact cosmological p-value.

### Conditional prediction with correlated test data

With beta~N(beta0,Pi), Y~N(X beta0, Sigma=C+X Pi X^T), the conditional predictive law is
mu_E|T = mu_E + Sigma_ET Sigma_TT^(-1)(y_T-mu_T),
Sigma_E|T = Sigma_EE - Sigma_ET Sigma_TT^(-1)Sigma_TE.
Use Cholesky solves, not independent fold likelihoods. Keep repeated CID together. Summed fold log scores are comparative predictive scores, not a joint marginal likelihood or Bayes factor. Shared calibration/reconstruction training prevents calling Pantheon a fully external validation set.

### Simulation ranks and adaptive directions

Train mean, covariance, whitening/directions on fixed disjoint simulation IDs. Apply the identical frozen score to observation and held-out simulations. A rank is valid only under exchangeability with that simulation law. An absent foreground residual component invalidates promotion to a physical tail probability. Max over declared views must be taken within each aligned held-out realization before ranking.

## R6 — Independent mathematical and semantic checks

The independent statistics reviewer checked Gaussian envelope size, the exact Wishart F restriction, fixed versus selected directions, radio power-law/curvature algebra, and block-score covariance. Independent literature matching found exact equivalence to the 2003 envelope.
Required edge cases: rho=0; equal covariances and K=-rho I; noncommuting SPD pairs; zero residual; singular support rejection; common signal exact cancellation; mismatched/duplicate simulation IDs; no source shared across CID train/test; interpolation coordinate/edge validity; flux-unit and power-law invariance.

## R7 — Executed discriminating calculations before production coding

Bounded read-only experiments on the mounted external drive or documented local reductions:
- Four-band matching produced 154,079 mutual matches at 10 arcsec; compact isolated controlled selection has 26,047 sources. The same-source mid/NVSS spectral contrast has an ICRS-z coefficient about 0.01547 with paired NSIDE4 bootstrap SD about 0.00339. This is a conditional source-selection diagnostic.
- Pantheon cross-prediction ran in seconds. Fixed CF4_128 and CF4pp endpoints worsen CID-fold scores relative to no flow, while freely scaled endpoints improve them. Fixed CF4-GP improves ordinary folds; radial extrapolation does not reproduce that gain. STF augmentation does not consistently improve prediction.
- Same-ID Commander–SMICA T quadrupole covariance is much smaller than an independent-map construction; observation is extreme under the paired signal+noise bank. That bank's physical adequacy is a separate question.

These exploratory results set implementation tests and reporting requirements. They are not preregistered discoveries. Full outputs must preserve unfavorable variants.

## R8 — Claim/novelty decision before coding

No new covariance theorem priority is admitted. No decisive cosmological novelty/significance is yet established.
Candidate publishable contribution: a reproducible source/realization-paired observational assessment connecting measured radio transfer to held-out threshold marks, conditional velocity-field prediction, and explicit failure of independence assumptions.
A candidate becomes a strong empirical result only if the frozen matching/sample contract, spatial holdout, robustness and source-law provenance survive independent code review. This is not a strong no-go theorem about future physical identification.

## R9 — Formula-to-code contract

| Product | Inputs | Core operation | Falsifier | Output |
|---|---|---|---|---|
| Calibration | fixed SPD A,B,rho; seeded Gaussian/Wishart mocks | q_min / envelope / F | type-I size, known limits, independent solver comparison | CALIBRATION.json |
| Radio | 4 exact local catalogues, fixed mask | reciprocal source matching, multivariate regression, common block bootstrap, heldout transfer | duplicate matches, closure power-law, radius/cut/block sensitivity | RADIO.json |
| Pantheon | exact release DAT/COV; 3 local field grids | endpoint templates, common nuisance, Schur predictions, CID/sky/radial folds | sign/unit/frame, duplicate CID, zero field, iterative position sensitivity | PANTHEON.json |
| Planck | aligned original component-bank IDs | paired differences, train-only score, heldout rank | ID/shape mismatch, common-signal invariance, bank completeness | PLANCK.json |
| Integration | all results and literature | evidence/limitation matrix; no dependent p multiplication | unearned claim promotion | RESULTS_KO.md / CLAIMS.json / INTEGRATED_RESULTS.json |

Use existing interpreter and narrow imports; no solver calls, no acquisition routines. Record source SHA256, baseline commit, exact command, library versions, RNG seed, threads and actual exit status. Dirty pre-existing files are preserved.

## R10 — Theory closeout and coding handoff

The selected theory questions now have explicit estimands, derivations, executable discriminants, and limitations. R1–R10 are complete at the contract/exploration level; implementation and validation follow in C1–C10. The local agent must not reopen the global DAG or interpret inability to identify a physical covariance as a universal impossibility.

## Coding loop acceptance plan

C1 baseline and immutable dirty-state hashes; C2 source/formula trace above; C3 stable SPD/Cholesky operations and honest numerical exceptions; C4 one-thread kernels and bounded jobs; C5 full four-module implementation; C6 meaningful behavioral tests; C7 actual joint-data runs; C8 deterministic semantic replay and sensitivity checks; C9 independent scientific/diff review; C10 scoped commit/push, results, exact blockers and executable local-agent prompt.

After all ten coding stages, perform adversarial/metacognitive review and at most five substantive revision rounds. Stop when fixable findings are addressed and remaining limitations are empirical input/identifiability limits. Do not fabricate extra audit rounds or promote a failed hypothesis to novelty.

## Final closure annex

The above R7 values are the preserved pre-production exploratory snapshot, not the final primary regression specification. The final outer-band-controlled primary radio coefficient is0.018297659989 with bootstrap SD0.003510367263; use RADIO.json for exact configurations and all variants.

The user's later authorization to consider additional already-local data and existing external codes was executed through parent-aware SDSS L-PICOLA/HOD mocks and installed CAMB2.0.5. Their source-bounded derivations, units, finite-k support and independent checks are in EXTERNAL_CODE_PROVENANCE.md and INDEPENDENT_ADDED_REVIEW.md. No N-body simulation or acquisition was started, and no theory manuscript/BASS source was changed.

Two substantive post-loop count-model revisions were executed: train-only empirical residual-CDF prediction and a source-specific, properly normalized truncated-Gaussian likelihood. Both preserve100/200mJy and5/10arcsec results, negative transport cases, and source-vs-block weighting.500Gaussian fits passed frozen numerical criteria; their worse absolute proper scores remain a scientific model-performance result. The comparison changes both residual family and normalization, so it is not a normalization-only causal experiment.

Final package execution comprises11jobs and34scoped tests. Full final receipts, claim corrections and stopping criteria are in RUN_MANIFEST.json, CLAIMS.json, REVISION_LOG.md and LOOP_LEDGER.md. All claims remain C0 diagnostic/conditional; no original scientific-DAG gate is promoted.
