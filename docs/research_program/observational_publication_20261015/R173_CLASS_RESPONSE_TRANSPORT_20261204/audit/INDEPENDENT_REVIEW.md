# R173 independent initial-candidate review

Reviewer: `/root/r173_independent_audit`. Subject owner: OBSSTAT; audit owner: COMMON. Read-only source checkout: `/home/cosmosapjw/Dropbox/bianchi/htt_base`, HEAD `46307e7646fd5831d56495dc144c0928432068b9`. Scope is the initial seven-model native-resolution experiment; later root repairs are outside this review. No observational download, production edit, external transmission of unpublished numbers, or production-helper import occurred. OMP and BLAS were restricted to one thread. Exact inputs and source/output hashes are in `direct_raw_qr_evidence.json` and `evidence.json`.

## Judgment

The initial implementation correctly computes the declared affine crossvalidated map predictors and distinguishes the two target-noise risk estimands. Independent raw-map QR calculations reproduce the native `s3d3_RA4` results and complete perturbation refits to numerical precision. I found no implementation defect in that bounded check.

The scientific result is narrower than recovery of new foreground morphology: the CMB-unit-sum multi-template predictor improves upon the fixed rQ template but performs worse than zero prediction under the chosen native-pixel loss. Unconstrained regressions perform better than zero, with coefficient sums far from unity. This supports a conditional prediction/shrinkage diagnostic, while physical spectral interpretation and paper-level novelty remain unresolved. Zero prediction is outside the CMB-preserving family: its success supplies essential context, but does not invalidate the improvement within that restricted family.

## Independent derivation

Let the fixed observed templates be U, the baseline map be q=Ua, the design be X=UM, and y=s+n. Training and heldout rows contain both Q and U with the same coefficients and equal per-Stokes weights. For each heldout block h, the fitted predictor is q_h+H_ht(y_t−q_t), where H_ht=X_h(X_tᵀX_t)⁻¹X_tᵀ. Assembling all folds gives H with zero same-fold blocks and L=I−H.

For fixed templates, supports and model choices, assume E[n|U]=0 and Cov(n|U)=N. With W=I/m, where m is the total number of heldout Stokes-pixels,

- observed expected loss is zᵀLᵀWLz+tr(WLNLᵀ), with z=s−q;
- risk of the algorithm trained on noisy data relative to the latent target is zᵀLᵀWLz+tr(WHNHᵀ);
- their difference is tr(WN)−2tr(WHN);
- the error of noiseless training is zᵀLᵀWLz, requiring subtraction of the entire tr(WLNLᵀ).

Thus the primary correction must retain training-estimation variance; the auxiliary correction removes it. For a complete noise realization, p=Hn gives primary bias nᵀWn−2nᵀWp and auxiliary bias (n−p)ᵀW(n−p). Both match `transport.py`. Reusing the same realization across all folds preserves the train/test cross-covariance; independently permuting its training/test pieces would not.

The perturbation check is also exact for these affine estimators: if e=y−f(y), then loss(y+n)−loss(y)=2eᵀW(n−Hn)+(n−Hn)ᵀW(n−Hn). The production scalar formula equals this expression. Its observed-sky perturbation distribution remains a plug-in sensitivity; neither its spread nor the Monte Carlo error on the mean correction is the full multi-instrument scientific uncertainty.

For the scaled SVD, X=ZD with D equal to column norms and Z=AΣVᵀ. Therefore (XᵀX)⁻¹=D⁻¹VΣ⁻²VᵀD⁻¹, yielding exactly the implemented coefficient operator. The independently observed maximum unscaled QR condition number is 12.20. This is not a near-rank-deficient numerical problem in the checked configuration.

## Direct execution evidence

The independent script reads named FITS Q/U columns with Astropy, validates native K/THERMO/C/COSMO/RING/Nside128, converts K to microK once, constructs the released masks from their binary fields, and forms RA quadrants. It imports no R173 code, map helper, production model object or sufficient-statistic fitter. It uses an unscaled QR factorization and actual heldout residual vectors.

The primary support contains 121827 pixels; heldout quadrants contain 34650, 31223, 24957 and 30997. The independent support hash matches production. All seven models and four folds were recomputed. Complete noise IDs 000, 001 and 002 were read from the existing archive, and each was propagated through independent QR fits plus direct fits to y+n. All explicit assertions completed, and RDC reported the process finished. A subsequent process-output receipt explicitly confirms exit code0 and runtime2.10s; see direct_initial_exit_receipt.txt.

| Quantity compared | Maximum absolute discrepancy |
|---|---:|
| External weights / fitted coefficients | 4.94e−15 |
| Observed per-Stokes MSE | 5.68e−14 |
| Pooled normalized noise terms | 2.49e−14 |
| Per-fold normalized noise terms | 8.88e−14 |
| Noise coefficient perturbations | 1.02e−16 |
| Direct perturbed-fit loss versus quadratic increment | 9.39e−14 |

This checks one complete configuration and three realizations, not an independent rerun of all 200 realizations or all five support choices. That bounded scope is sufficient for the identified coefficient/noise-formula risk and does not duplicate the author's test suite.

Reproduction command, with the saved script supplied to stdin on the authorized workstation:

```sh
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B - < direct_raw_qr.py
```

The script is at `/workspace/scratch/471d2068fd01/r173_audit/direct_raw_qr.py` in the shared review workspace. It writes no remote files. The raw execution output and structured evidence accompany it.

## Findings and minimum corrections

### F1: The weak rQ baseline and unconstrained attenuation limit morphology claims

Independently computed zero-predictor observed MSE is 21.5807711975 microK_CMB² per Stokes-pixel. Subtracting the already released target-only mean noise power gives 1.60565935258. The initial production values, independently reproduced through raw vectors, are:

| Predictor | Observed MSE | Target-noise corrected latent-risk estimate | Corrected difference from zero |
|---|---:|---:|---:|
| zero | 21.5807711975 | 1.6056593526 | 0 |
| fixed rQ | 31.6659128441 | 11.6908009992 | +10.0851416466 |
| unit-sum K/Ka/Q/D | 25.2627263310 | 5.2875107046 | +3.6818513520 |
| unconstrained Q | 21.4039124063 | 1.4287388437 | −0.1769205089 |
| unconstrained all | 20.0176679851 | 0.0424364362 | −1.5632229164 |

The unit-sum model's −6.4032902946 corrected difference from rQ and 20.22% observed loss reduction are valid source-conditioned comparisons. They do not show that the chosen predictor reconstructs the weak latent target better than zero under this loss. The unconstrained Q multiplier ranges from 0.1045 to 0.1520; unrestricted four-template coefficient sums range from 0.2163 to 0.2406. These are regression attenuation/shrinkage parameters, not measurements of the CLASS absolute gain.

A direct rival mechanism exists even with no spectral differences. If every external map contains the same signal s with independent template noise ε_i, a unit-sum combination preserves s exactly and has error variance wᵀN_ext w. Its optimum is N_ext⁻¹1/(1ᵀN_ext⁻¹1); equal independent noise gives a variance reduction by the number of maps. Hence unit-sum prediction gain alone cannot isolate new spectral morphology. For a single noisy predictor, ordinary regression also attenuates its population coefficient by Var(s)/(Var(s)+Var(ε)). The present data do not identify how much of the observed gain comes from these mechanisms because the external conditional noise law is missing.

Minimum correction: retain the original result; add zero prediction and clearly labeled shrinkage controls; compare fixed physically motivated spectral references and predetermined near-unit normalization/scale sensitivities. These additional controls may strengthen the conditional result, but must be evaluated before assigning its physical cause. The root has reported a bounded followup implementing such comparisons; that candidate has not yet been reviewed here.

### F2: Native calibration geometry is a proxy for the historical fit footprint

The code defines cal=valid & ~s1 & d1 at Nside128, obtaining 2867 pixels. The raw audit confirms s3 is a subset of s1 and d3 a subset of d1, so the primary mask already has zero proxy overlap before explicit exclusion.

Eimer et al. §VI.3 describes calibration after bright-source masking, smoothing to 2 degrees and downgrade to Nside32, with a coarse-pixel retention threshold, followed by the s1−d1 regional selection. The initial code does not independently reconstruct that full historical preprocessing footprint. Its Nside128 region is a useful geometric proxy. Rename/qualify the footprint field accordingly; interpret the buffer as a distance-from-proxy sensitivity. A global inherited gain and nonlocal response remain shared even if pixel centers are geometrically disjoint. The same paper §VII.3 explicitly studies ±5% normalization sensitivity, supporting such a fixed sensitivity range rather than a calibrated posterior. [Primary paper](https://arxiv.org/html/2309.00675v2)

### F3: Conditional law and selection remain material assumptions

The target-noise risk identities require an affine estimator and the declared conditional zero-mean noise law. A target-selected gain constrained by clipping would be nonlinear and cannot inherit the same trace formulas. Fixed gains keep the map affine. All target/template/noise maps must receive any additional fixed linear spin filter identically, and any resulting holdout is in filtered output space. Smoothing-scale selection and model inspection must remain explicit in interpretation.

These are accepted residual assumptions, not a newly discovered implementation defect. Initial code already labels plug-in quantiles as sensitivity, notes absent external covariance and calibration law, and does not clip negative corrected risk estimates. Negative finite-sample estimates are compatible with a nonnegative population risk and should remain visible.

## Source and spin conditions

The independent FITS headers establish the actual data units, coordinate frame and polarization convention; Q/U are read by name because the first map column is V. Equal Q/U loss and shared scalar coefficients make the fit invariant under a common local polarization-basis rotation. Unit-sum weights preserve a common thermodynamic CMB map only when response/calibration matches; this is an explicit physical condition, not proved by matching headers alone.

The official reobservation description establishes beam adjustment and passage through pointing, selection, filtering and mapmaking. The official simulation page supplies 200 realizations for each delivered target map set, not a joint external-template uncertainty model. The official masks page establishes zero/one semantics and Planck-component genealogy. These facts were independently opened, without transmitting unpublished numbers.

- [CLASS reobserved maps](https://lambda.gsfc.nasa.gov/product/class/class_dr1_reobs_maps_info.html)
- [CLASS noise simulations](https://lambda.gsfc.nasa.gov/product/class/class_dr1_sims_info.html)
- [CLASS mask definitions](https://lambda.gsfc.nasa.gov/product/class/class_dr1_masks_info.html)

## Claim ceiling and next review

Admit the initial code as a bounded implementation of conditional affine map prediction with correctly separated target-noise estimands. Report its observed improvement relative to rQ together with zero/shrinkage context and the calibration-proxy qualification. Do not promote it to a physical spectral-index/curvature measurement, joint multi-instrument detection significance, cosmology, or decisive publication novelty. No no-go claim follows from its failure against zero at native resolution.

The next justified review is a single focused check of the actual followup changes: fixed-gain affine formulas, identical linear spin filtering of target/templates/noise, support/guard identity, and direct comparison with the new zero and physical reference controls. Repeating old CF4, solver, immutable DAG or unrelated-file tests is unnecessary.
