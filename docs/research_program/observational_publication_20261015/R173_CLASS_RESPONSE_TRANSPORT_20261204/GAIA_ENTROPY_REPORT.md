# R173 bounded Gaia–NVSS composition discriminator

## Decision

The documented continuous mean/variance imbalance was closed by a covariate-only bounded entropy rule. The resulting dipole contrast remains modest and does not justify a physical or causal claim. Its descriptive paired-spatial-jackknife quadratic form is6.952 on6 coefficients, compared with10.990 for the earlier coarse-cell error-balanced fit. The support also changes, so this difference is not a pure causal decomposition of the earlier statistic.

No new observational download or remote production write occurred. The canonical `.venv` executed the script inline from `/home/cosmosapjw/Dropbox/bianchi/htt_base` with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7`. Exit0,20.80s process runtime,18.44s measured analysis time. Script SHA256 `b03885d5c99ed25843892f56bc54b38fbbab5111e3a62c06b764dd9e945a245e`; result SHA256 `6973f09055be5236395b6398be32dba33eef0d6a0668fdecfa0af2d74d25ea69`.

## Frozen rule, specified before inspecting the new proper-motion effect

- Retain the existing R106 qualified634233 Quaia sources and verified NVSS source identity.
- Radio association means reciprocal nearest neighbours within5arcsec and NVSS integrated flux>=20mJy. Nonradio means no qualifying association, not radio quiet.
- Common footprint: declination>=-37deg, finite covariates.
- Cells: NSIDE2 RING sky patch×existing four Quaia redshift shells.
- Require at least10 radio and50 comparison rows per cell. Sparse cells are excluded without using proper motions.
- Balance normalization and first/second moments of `(z,G,BP-RP,log(sqrt(e1*e2)))` within every retained cell.
- Cap the comparison density ratio at20 relative to the uniform comparison distribution in its cell. No cap, constraint, support, or solver-tolerance tuning was performed after seeing proper motions.
- Same original16D VSH basis: glide/E1 indices0:3, spin/B1 indices3:6, E2 indices6:11, B2 indices11:16. Full per-source2×2 published measurement precision enters each GLS fit.

The bounded logistic entropy dual uses `q_i=20*sigmoid(-log(19)+F_i lambda)` and minimizes `20 mean(log(1+exp(-log(19)+F lambda))) - target.lambda`. Its gradient is `mean(F*q)-target`. Here F contains1, four standardized covariates, and their four centered squares. This is a bounded generalized-entropy calibration, rather than an unconstrained exponential tilt followed by clipping. Accepted maximum gradient/constraint residual is1e-7;100 trust-exact iterations were allowed.

All158 nonsparse cells met the fixed constraint tolerance.18 sparse cells were excluded; no cell was excluded for moment infeasibility. The largest standardized constraint residual was2.00574e-8.32 cells had an optimizer termination flag reporting failure to predict additional improvement, despite meeting the independently checked moment-residual contract. These flags and all residuals remain in the result, rather than claiming every optimizer returned success.

Two independent known-weight checks ran before the observational calculation: uniform target recovered unit weights to2.22e-16; a two-group target requiring ratios0.5 and1.5 was recovered to3.84e-9. These check the calibration arithmetic, not astrophysical validity.

## Support and weights

Original reciprocal5arcsec radio sample11456. Within common footprint:11155 radio and515196 comparison rows. Entropy analysis retained11053 radio and510786 comparison rows, losing102 and4410 respectively to the sparse-cell requirement.42 NSIDE2 patches remain.

- Radio weight mass and ESS:11053.
- Comparison weight mass:11053.00000353.
- Comparison ESS:250288.4884.
- Density-ratio minimum8.2797e-12; maximum19.9470, below fixed cap20.
-22 comparison rows(0.004307%) have ratio>=19.

## Balance

| Covariate | Radio mean | Weighted comparison mean | Weighted SMD |
|---|---:|---:|---:|
| z |1.437259190758|1.437259190720|5.34e-11|
| G |18.899889687569|18.899889687636|-7.97e-11|
| BP-RP |0.681485491619|0.681485491612|3.81e-11|
| log sqrt(e1e2) |-1.500464569955|-1.500464569889|-1.13e-10|

Second moments and standard deviations are also balanced to numerical tolerance; the complete values are in JSON. This closes the earlier approximately0.113mag G-mean discrepancy on the newly retained support.

The precision-weighted mean SMDs are `[-0.01355,-0.08125,+0.16289,-0.07379]`. Thus balancing the source-distribution first/second moments does not make all GLS design moments or entire covariate distributions identical. In particular, precision-weighted colour remains imperfectly balanced. These residuals are reported without launching another adaptive balancing family.

## Full observed coefficient difference

All entries are radio-minus-comparison in microarcsec/year, same16D basis as `scripts/r69/gaia_e2_b2.py`. Uncertainties are paired spatial delete-one SDs, not calibrated cosmological errors.

| Index | Sector | Difference | Spatial JK SD |
|---|---|---:|---:|
|0|E1 x|-1.227314|3.483579|
|1|E1 y|+0.185237|3.201268|
|2|E1 z|-0.740952|2.786524|
|3|B1 x|-2.260892|3.475716|
|4|B1 y|-0.017609|3.780492|
|5|B1 z|-3.571854|1.592286|
|6|E2 basis0|-7.413659|4.163539|
|7|E2 basis1|+0.271685|5.353022|
|8|E2 basis2|-1.914332|3.812882|
|9|E2 basis3|-2.555343|4.788672|
|10|E2 basis4|+1.444320|5.182447|
|11|B2 basis0|+2.104672|4.264254|
|12|B2 basis1|+4.058451|3.394681|
|13|B2 basis2|+2.397669|5.166518|
|14|B2 basis3|+3.355754|6.367927|
|15|B2 basis4|-5.685536|5.571041|

The normal-matrix condition numbers are22.03(radio) and21.31(comparison). Descriptive quadratic forms: E1(3D)0.230575; B1(3D)6.155484; dipole(6D)6.952140; all16D22.964163. No p-value is assigned.

## Weight refitting under spatial deletion

Balancing is independent in every `(NSIDE2 patch,redshift shell)` cell. Each delete-one replicate removes an entire NSIDE2 patch and therefore whole cells. All target moments, covariate standardizations, objectives and source membership for remaining cells are unchanged. Consequently their balancing weights are exactly the weights a full refit would return on that replicate. The GLS fits are then actually recomputed after subtracting the removed patch's normal matrix and score. This is an exact cell-local refit equivalence, not a generic claim that frozen estimated weights are sufficient in arbitrary resampling schemes.

## Scope and stopping decision

This finite discriminator closes one composition problem: first/second source-distribution moments on common supported cells. It does not identify the true Gaia scan/AGN-centroid covariance, infer a physical reference-frame difference, or establish an effect of radio emission on astrometry. The same sky and Gaia calibration underlie both samples; the spatial jackknife is a sensitivity estimator. Missing counterparts do not define an intrinsically radio-quiet population. Higher moments, fine sky structure and precision-weighted colour differences remain possible confounders.

The result supports keeping Gaia–NVSS as an optional source-systematics route, not promoting it over the CLASS cross-frequency study or claiming a new cosmological discovery. No further matching/null-count expansion is justified by this bounded portfolio result alone.
