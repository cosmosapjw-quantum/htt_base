# R173 theory contract: conditional multi-frequency morphology transport

Author task: /root/r173_theory. Remote repository inspected read-only at baseline `46307e7646fd5831d56495dc144c0928432068b9`. No observational files were downloaded. Numerical checks in this directory are synthetic and independent of the production implementation.

## Result and scope

The available CLASS 40 GHz and reobserved WMAP K/Ka/Q and Planck 353 GHz maps support a mathematically explicit **conditional prediction test in the released CLASS map space**. They do not by themselves identify a synchrotron spectral-curvature likelihood. A useful primary question is whether globally constant, CMB-preserving combinations of the external maps predict heldout CLASS morphology beyond the near-frequency rQ baseline, after accounting for the complete CLASS training/test noise correlation. External maps remain fixed observed predictors.

There are two distinct target-noise corrections. Subtracting all residual noise estimates the error of an estimator trained on a noiseless CLASS sky. Subtracting target noise and its correlation with fitted prediction estimates the expected latent-sky error of the algorithm trained on noisy CLASS data. The latter is the primary prediction-risk estimand. Neither correction removes WMAP or Planck measurement error.

## 1. Verified source and response contracts

Local path: `/mnt/extdrive/workdir/raw/class_dr1/`.

Directly inspected FITS headers give NSIDE=128, RING, COORDSYS=C (celestial/equatorial), TEMPTYPE=THERMO, POLCCONV=COSMO, Q/U in kelvin. CLASS columns QQ/QU/UU are in seconds and describe hits, not a supplied pixel-noise covariance. A reobserved input has header FREQ='40 GHz' because it went through the CLASS pipeline; its physical source frequency comes from MAP_IN and product identity, e.g. WMAP K or HFI 353.

The official reobservation procedure applies common-beam smoothing, CLASS pointing, time-domain selection/filtering and mapping to the external input. Consequently a globally constant linear combination of correctly calibrated maps commutes with the common map response. The actual agreement of coadd and split response, beam and pixel conventions must still be checked by production code and source documentation.

The local HDF5 dataset F has shape (1152,1152). It is the operator on VV/EE/BB power spectra with 9 blocks of size 384×384, not the phase-sensitive map operator. The release states corrected pseudo-spectra are unbiased for ell>4. It cannot supply a map-level QUIJOTE reobservation. The combined-product CSV contains diagonal harmonic inverse approximations, not the missing full response.

Official sources checked:

- https://lambda.gsfc.nasa.gov/product/class/class_dr1_reobs_maps_info.html
- https://lambda.gsfc.nasa.gov/product/class/class_dr1_map_xfer_func_info.html
- https://lambda.gsfc.nasa.gov/product/class/class_dr1_sims_info.html
- https://lambda.gsfc.nasa.gov/product/class/class_dr1_pol_maps_info.html
- https://lambda.gsfc.nasa.gov/product/class/class_dr1_bandpass_info.html
- https://lambda.gsfc.nasa.gov/product/class/class_dr1_synch_beta_maps_info.html
- Li et al. 2023, https://doi.org/10.3847/1538-4357/acf293, especially section4.7.
- CLASS DR1 product DOI https://doi.org/10.71662/80wa-m931.

The pre-existing CLASS synchrotron-index product already uses CLASS40–rK Q/U correlations on 7degree scales after dust removal. A repetition of this measurement is not a new result. Root's primary-paper check additionally established that CLASS amplitude calibration used rKa/rQ. Therefore an rQ amplitude match must not be called an independent calibration validation; out-of-calibration-region morphological transfer is the distinguishable question.

## 2. Physical model and limits

With the COSMO spin-2 convention, P_nu=Q_nu+iU_nu. In the small-signal thermodynamic convention,

d_i = R_i[P_cmb + a_i(beta_s,c_s) P_s + b_i(beta_d,T_d) P_d + ...] + n_i.

Here R_i includes beam, filtering, coordinate rotation and mapmaking. P_i has units K_CMB; no conversion of QQ/UU hit counts to K² is allowed. The metric convention is (-,+,+,+); no gravitational field equation is inferred by this foreground experiment.

For a monochromatic brightness spectrum, define

eta(x)=x² exp(x)/(exp(x)-1)², x=h nu/(k_B T_CMB),

so delta T_RJ = eta(x) delta T_CMB. Thus a synchrotron Rayleigh–Jeans power law normalized at nu0 has thermodynamic ratio

a(nu)=(nu/nu0)^beta_s eta(x0)/eta(x).

The corresponding modified-blackbody dust ratio is

b(nu)=(nu/nu0)^(beta_d+1) [exp(h nu0/(k_B T_d))-1]/[exp(h nu/(k_B T_d))-1] eta(x0)/eta(x).

Actual band coefficients require source-specific bandpass integrals. For an intensity-response convention R_i(nu), the relevant numerator integrates the source intensity SED and the denominator integrates dB_nu/dT at T_CMB. A nominal frequency must not be silently substituted when claiming a physical beta or curvature constraint. The CLASS response is an aggregate over instrument configurations; its public bandpass description refers color corrections to Eimer et al.

Global constants commute with a common linear R:

R[sum_i w_i P_i]=sum_i w_i R[P_i].

For a spatially varying spectral multiplier f(p), however, R[fP] generally differs from f R[P]. Hence post-filter patch coefficients or spatial modulation are predictive models in output space, not an exact physical beta map. A two-pixel synthetic witness below gives a commutator (1,-0.3).

A thermodynamic CMB-preserving predictor has sum_i w_i=1. This preserves the common CMB realization if responses and calibration match. It does not make template instrument noise disappear. Calibration error and bandpass mismatch can still produce a frequency-dependent effective CMB term.

## 3. Frozen competing predictors

Use the same sky support, weights and heldout regions for all candidates. Stack Q and U; use one coefficient per external difference shared by both Stokes components.

- M0: fixed near-frequency predictor f0=rQ.
- M1: f1=rQ + beta_K (rK-rQ) + beta_D (r353-rQ).
- M2: f2=rQ + beta_K (rK-rQ) + beta_Ka (rKa-rQ) + beta_D (r353-rQ).

These models preserve thermodynamic CMB by construction. They compare morphological information in more than one data set. They do not assume that noisy rK/rKa/r353 are true foreground components. Adding a free coefficient of rQ is a declared calibration-sensitivity model and relaxes exact CMB preservation. It should not be chosen after seeing the most favorable heldout result.

The strongest eligible result is a reproducible out-of-region prediction improvement, stable to masks, disjoint sky partitions and reasonable calibration sensitivity. A fitted coefficient is not automatically a spectral index, and a failed transfer is not proof that a physical component does not exist.

## 4. Exact estimator and two noise estimands

Let y be the CLASS Q/U vector, q=rQ, and X the fixed observed external difference features. For heldout set H and training set T, with fixed positive weights W_T,

beta_hat_T = (X_T^T W_T X_T)^(-1) X_T^T W_T (y_T-q_T).

Use a rank-revealing QR/SVD in implementation; do not numerically form an unstable inverse. Ridge is allowed only with a fixed, documented rule; a target-selected hyperparameter makes the estimator nonlinear and requires repeating its selection in every noise realization.

Define the crossvalidated global prediction matrix H with zero within-test-block entries. On each heldout block its nonzero entries equal

H_HT = X_H (X_T^T W_T X_T)^(-1) X_T^T W_T.

Then f=q+H(y-q), L=I-H and e=y-f=L(y-q). The reuse of H as a matrix rather than the heldout-index symbol is explicit here. Let y=s+n, E[n]=0, E[n n^T]=N, and z=s-q. External predictors and sky support are conditioned on.

### 4.1 Noiseless-training closure (auxiliary)

E[e^T W e] = z^T L^T W L z + tr(W L N L^T).

Subtract the full residual-noise trace to estimate the error of the hypothetical estimator fitted to s without CLASS noise. This removes parameter-estimation noise too.

### 4.2 Expected latent-sky prediction risk (primary)

The algorithm actually trains on noisy data. Its prediction error relative to the latent target sky is

s-f = Lz-Hn,

and its expected risk is

R_pred = z^T L^T W L z + tr(W H N H^T).

Therefore the observed heldout loss is unbiased for R_pred after subtracting

B_pred = tr(WN)-2tr(W HN).

The cross term includes train/test noise correlations. Spatial partitioning does not justify setting it to zero. For comparison with the fixed q baseline, its target-noise trace cancels:

Delta_R_pred_hat = D_observed + 2tr(W HN),

where D_observed=e_model^T W e_model - (y-q)^T W(y-q). In the special case of zero train/test noise covariance this raw loss difference is already unbiased for the expected latent prediction-risk difference, because it appropriately retains training-estimation variance.

### 4.3 Computation from complete noise maps

Run each complete noise realization through the same training operator:

p_j=H n_j, r_j=n_j-p_j.

Estimate full residual bias by mean(r_j^T W r_j). Estimate primary prediction-risk bias by mean(n_j^T W n_j-2 n_j^T W p_j). Do not break a realization into independently permuted training/test noise. The finite bank has200 realizations per CLASS map product; report sampling uncertainty, do not invent extra independent simulations by repeated resampling.

The total covariance may be singular as a pixel matrix; this operator evaluation needs no inversion of the empirical full pixel covariance. Uniform or predetermined sky weights are legitimate. Calling hit weights exact inverse-noise weights is not.

## 5. Uncertainty and errors-in-variables

For any two fixed linear estimators, D(y)=y^T A y+2c^T y+d. Under a Gaussian target-noise law,

E[D(y)]=D(s)+tr(AN),

Var[D(y)]=2tr(ANAN)+4(As+c)^T N(As+c).

The constant noise-bias corrections do not change this sampling variance. The current source noise law need not be Gaussian for an empirical noise-bank calculation, but the Gaussian formula then serves only as a diagnostic approximation.

A y+n_j perturbation bank is an observed-sky plug-in sensitivity: it centers the synthetic experiment on noisy y, not unknown s. Its expected Gaussian variance is inflated by 4tr(ANAN) relative to the true signal-centered variance. It is not an exact cosmological p-value. A noise-bootstrap model-selection exercise must refit exactly the same selection procedure or remain conditional on frozen choices.

For general noisy external data d_i, a residual r=d0-sum_i a_i d_i has

N_r=N_00 + sum_ij a_i a_j N_ij - sum_i a_i(N_0i+N_i0).

Shared CMB contributes (1-sum_i a_i)^2 S_CMB when responses match and thermodynamic units apply. CLASS-only noise simulations do not provide the WMAP/Planck blocks. These missing blocks prevent promoting conditional predictive coefficients to an errors-in-variables physical SED likelihood. In a synthetic example with true slope2, latent predictor variance4 and external measurement variance1, ordinary regression converges to1.6 even if target noise is perfectly characterized.

Crossing CLASS m1 and m2 residuals built with the **same** external template does not remove template noise: their cross product retains the shared template-noise power. The CLASS split-independence law itself must be documented, not inferred from matching realization numbers.

## 6. Independent execution and checks

Executed locally:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python r173_theory/independent_checks.py --output r173_theory/INDEPENDENT_CHECKS.json
```

Seed173041;60000 synthetic64-dimensional correlated-noise draws. Results:

- Matrix residual operator versus direct weighted refits: maximum absolute difference1.6653e-16.
- Noiseless-training loss difference: -0.11013554; corrected MC mean -0.11030200, deviation -0.507 MC standard errors.
- Training-estimation variance0.03969202.
- Expected noisy-training latent prediction-risk difference -0.07044352; corrected MC mean -0.07060998; direct latent-loss MC mean -0.07055617.
- Full residual-noise difference bias0.00651867; replacing full N by its diagonal gives0.00886885.
- Analytic variance0.00646733 versus empirical0.00642653.
- Constant-multiplier commutator exactly0; spatial-multiplier witness(1,-0.3).
- Errors-in-variables slope1.602461 versus population1.6 and physical2.
- Thermodynamic CMB-preserving weighted combination error exactly0.

Wolfram independently returned zero for the general two-variable quadratic mean-bias identity, Gaussian variance identity and expected-latent-risk correction identity. Raw receipts are in WOLFRAM_CHECK_RECEIPTS.json. The initial semantic-context lookup returned no useful results; no scientific claim relies on that search.

The raw Wolfram output key `PluginVarianceExcess` computed only the unscaled quadratic term, E[(Ay+c)^T N(Ay+c)]-(As+c)^T N(As+c)=tr(ANAN). The full Gaussian variance multiplies that term by4, so its full plug-in excess is4tr(ANAN). The receipt preserves the original output, adds this precise interpretation, and records all three exact tool inputs with timeConstraint=60seconds. A targeted check using the same60000draws gives full expected plug-in variance excess0.00300693565 and measured excess0.00301359165, a0.430Monte-Carlo-standard-error difference. No new observed-sky inference is implied.

These are algebra and finite numerical checks, not evidence that the observed sky satisfies a physical foreground model.

## 7. Identification and blocking conditions

**Derived/implementation-checkable:** common-response constant mixing; CMB-preserving contrast algebra; full correlated-noise propagation through fixed linear CV; exact distinction between noiseless closure and noisy-training prediction risk.

**Literature-supported:** CLASS reobservation procedure, map units/conventions, power-only transfer matrix, noise-bank size, existing CLASS40–rK beta result.

**Unresolved in the present inputs:** exact external-template measurement covariance after reobservation; frequency-dependent response mismatch; out-of-model calibration/foreground systematics; exact map-level QUIJOTE response through CLASS. A missing source does not block conditional output-space prediction; it blocks the broader physical SED likelihood.

**Not established by this derivation:** astrophysical spectral curvature, new cosmology, Bianchi/shear parameters, calibrated population-level significance, or decisive novelty. Publication depends on actual predictive effects and comparison to the closest existing CLASS component analyses.

## 8. R1–R10 completion mapping

| Stage | Concrete output |
|---|---|
|R1|Conditional morphology transport target and explicit scope|
|R2|Direct FITS/HDF inspection plus official source contracts|
|R3|Latent sky, noisy external predictors, response and noise assumptions separated|
|R4|Three frozen CMB-preserving predictor models and gain sensitivity|
|R5|Estimator matrix, full noise propagation, two distinct risk derivations|
|R6|Wolfram independent symbolic identities and direct refit comparison|
|R7|60000 correlated-noise draws, EIV and noncommutation counterexamples|
|R8|Prediction test supported; physical SED inference remains input-dependent|
|R9|Explicit implementation equations and finite acceptance checks|
|R10|Saved artifacts and exact remaining source obligations|

## 9. Minimal production acceptance

Record exact mask and external calibration-region relationship; use identical evaluation support across predictors; preserve Q/U coordinate and polarization conventions; check source units before any scaling; verify design rank; verify linearity and noise-bias identities on a small direct-refit subset; propagate complete CLASS noise maps through the frozen operators; retain both risk estimands with distinct names; report all predeclared masks/folds/models; do not use the power matrix as a map operator; state conditional-template and absolute-calibration dependencies in the result.

No new CAS axes, formal gate expansion or full physical likelihood are required for the bounded linear identities proved here. Production data execution and independent audit remain the root's responsibilities.
