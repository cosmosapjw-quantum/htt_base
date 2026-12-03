# R165 independent core review — C9 evidence

Review date: 2026-12-03 UTC  
Reviewer scope: read-only, independent science/statistics/code review of the four original R165 cores.  
Repository: `/home/cosmosapjw/Dropbox/bianchi/htt_base` on device `cosmosapjw` (`edd1b263-56a0-4391-8a2a-677dd00eabf5`).  
Baseline supplied for the session: `2da8f5a1879fa1eda58fc5e281150c936abd879f`; branch `research/r162-frg-observable-closure-20261202`.

## Verdict

**Caution: the four core implementations support their explicitly conditional claims. No outstanding substantive mathematical or implementation defect was found in the reviewed core estimands.** This is not an independent physical validation of the Pantheon velocity reconstructions, a physical significance assignment for the radio anisotropy, or admission of the Planck simulation bank as a complete cosmological null.

There is one remaining artifact consistency action at the time of this snapshot: `pantheon_cross.py` already names and explains the hypothetical subtraction of the published error column correctly, while the existing `PANTHEON.json` retains its earlier, less precise VPEC wording and labels. Refresh that artifact before finalization. This is completion of the previously identified covariance-semantics correction, not a new scientific correction. No fresh data acquisition or reconstruction run is needed to fix the wording. The production code's existing computations can regenerate the artifact if the parent elects to do so.

The added SDSS parent-sample study, CAMB component, RKTE material, final report synthesis, final Git diff, and eventual commit are **outside this review**. This review cannot be used as their C9 approval.

## What was inspected

The complete new `calibrated_stats.py`, `run_calibration_mc.py`, `pantheon_cross.py`, `radio_cross.py`, and `planck_cross.py` were read. The theory/estimand contract, actual PANTHEON/RADIO/PLANCK JSON results, the 23-test suite, and relevant upstream implementations were also examined. Relevant upstream reads included:

- `scripts/r161/cross_covariance.py`: bounded cross-correlation covariance envelope and its optimization.
- The R163 Pantheon loader and conditional predictive likelihood, the R162 distance function, and the R164 trilinear interpolator.
- `scripts/cf4_release.py`: manifest-checked CF4 EDD catalogue loader.
- `scripts/r156/component_reduction.py`: beam/pixel response, component basis, common mask, signal/noise pairing, and bundle construction.
- R156 J1 `COMMANDER_FILES.json.gz` and `SMICA_FILES.json.gz`: the raw-map source manifest records, without rerunning the large raw-map reductions.

Independent read-only calculations used one numerical thread and disabled bytecode and pytest cache writes. No remote repository, source catalogue, external-drive input, or existing dirty file was modified by this reviewer. Scratch audit notes and reproducibility evidence were saved separately.

## Mathematical calibration

### Known covariance and bounded cross-correlation

The R161 covariance-envelope sign and scaling are correct. For the reported statistic, the computational variational expression is an optimizer-safe lower bound: for any trial vector $w$, $2d^{\mathsf T}w-w^{\mathsf T}Hw\leq d^{\mathsf T}H^{-1}d$ when $H$ is positive definite. The revised production test uses this lower-bound structure; it does not turn an incompletely optimized primal objective into an unjustified rejection statistic.

The reduction to one scalar stationary condition has a uniqueness justification for $0\leq\rho\leq1$. In particular,
$a+b+2\rho\sqrt{ab}=(1-\rho)(a+b)+\rho(\sqrt a+\sqrt b)^2$,
with positive-definite marginal matrices, supplies the relevant convexity. The mapping between the scalar scale and the code's exponential parameter is consistent.

At `rho=1`, the true summed covariance can be singular. The conservative full-dimension chi-square upper-tail calibration can still be justified by domination and the lower rank of the true Gaussian quadratic form; an unrestricted ordinary inverse of a singular true covariance would not be justified. The implementation does not require that inverse.

The fixed-direction variance envelope is $a+b+2\rho\sqrt{ab}$. The code and contract correctly restrict exact use to an independently fixed direction. A direction selected from the tested residual cannot inherit that one-dimensional calibration.

### Covariance estimation

The independent Gaussian/Wishart result uses the correct factor $(\nu-p+1)/(\nu p)$. The independent sample-mean variant correctly includes the $1+1/n$ covariance inflation. These statements do not automatically extend to sums of separately estimated matrices, non-Gaussian blocks, or arbitrary observational bootstrap covariance estimates.

The paired block covariance uses `C1 + C2 - C12 - C12.T`, which is the correct covariance of a difference when the cross covariance is retained. The implementation does not claim exact heterogeneous-block coverage.

The Monte Carlo suite exercises proportional exact cases, noncommuting cases, independent Wishart cases, and finite-alpha rejection frequencies. These are meaningful computational checks, not a proof of universal empirical calibration.

**Finding:** no substantive defect in the reviewed calibration mathematics or its declared statistical assumptions.

## Pantheon: exact covariance boundary

The source audit is preserved in `independent_review_notes.md`, `independent_pantheon_audit.py`, and `independent_pantheon_audit_results.json`. These contain all source SHA256 values and the detailed CF4 candidate-overlap ledger.

The frozen selection has 411 light-curve rows and 349 unique CIDs:
`zHD > 0.023`, `zHD <= 0.10`, `IS_CALIBRATOR == 0`.
The matrices are subselected in the same release row order and are in magnitude squared.

| Construction | Minimum eigenvalue | Negative eigenvalues | Cholesky |
|---|---:|---:|---|
| Full STAT+SYS $C$ | 0.005251557587681267 | 0 | succeeds |
| STATONLY $S$ | 0.005100168156295269 | 0 | succeeds |
| VPEC grouping $V$ | 0.006292447205026108 | 0 | succeeds |
| $C-S$ | -0.0001313082045612578 | 43 | fails |
| $V-S$ | -0.04271644920892204 | 88 | fails |
| Naive $C-V+S$ | -0.01374578915289544 | 13 | fails |
| Hypothetical $C-\operatorname{diag}(e_i^2)$ | 0.0024626765962005017 | 0 | succeeds |
| Hypothetical $C-[1_{\mathrm{CID}_i=\mathrm{CID}_j}e_i e_j]$ | -0.08176458183717798 | 2 | fails |

Here $e_i$ denotes the published `m_b_corr_err_VPEC` column, not a newly reconstructed physical peculiar-velocity variance. All failed constructions were preserved. No jitter, eigenvalue clipping, or positive-semidefinite projection was used.

The public systematic grouping is not additively interchangeable with the complete STATONLY matrix. In the release's duplicate light-curve rows, the STATONLY matrix contains same-SN covariance terms that need not appear in the grouping file. For example, the CID1999gp STATONLY off-diagonal is 0.00442895, whereas the corresponding VPEC off-diagonal is zero. The published covariance construction explicitly has same-SN contributions from intrinsic scatter, lensing, redshift, and peculiar velocity.

The quoted error column has a further semantic caveat. For CID2005eu, both observations have `zHD=0.03516`, `zHDERR=0.00507`, `VPECERR=250 km/s`, and `m_b_corr_err_VPEC=0.3185 mag`. The last value is much larger than the approximately 0.052 mag expected from 250 km/s alone and is compatible with propagation of the much larger quoted redshift error. Treating it as pure peculiar-velocity uncertainty would silently remove another uncertainty contribution.

Stiskalek, Desmond and Lavaux's reduced covariance was privately supplied by Anthony Carr; their paper does not establish that it equals a subtraction of these public files or this quoted column. Therefore positive definiteness of the diagonal-column subtraction only establishes that it is a numerically usable **hypothetical covariance sensitivity**. It does not identify the physical reduced covariance.

Production `pantheon_cross.py` now reflects this distinction:

- `subtract_published_error_column_diagonal`
- `subtract_published_error_column_shared_CID`
- The caveat explicitly mentions redshift measurement error and the privately provided reduced covariance.

The retained JSON snapshot still has the prior wording. That artifact needs the same correction before it is presented as the current production result.

### Field endpoints, prediction, and dependence

The code correctly evaluates the Doppler endpoint
$z_{\rm cos}=(1+z)/(1+v/c)-1$
and the corresponding distance-modulus shift with the fixed heliocentric factor cancelled. The velocity sign is consistent: positive radial peculiar velocity lowers the inferred cosmological redshift. The interpolation positions and Mpc/h scale agree with the source conventions checked in the existing code.

The amplitude prior is implemented as $N(1,0.5^2)$ around the field template, with the linear prior propagated into the conditional Gaussian prediction. Fitted unrestricted amplitudes are conditional template scales, not independent measurements of a growth rate. `CF4gp` here denotes the **grouped CF4 HMC** field, not a Gaussian-process reconstruction.

The Schur conditional likelihood retains train–test covariance and prior-induced covariance. Actual CID5 and sky5 folds include every row once, and no CID appears in both train and test for the same fold. Their test-row counts are respectively [85,86,84,78,78] and [69,101,102,79,60]. Independent evaluation of a correlated four-dimensional toy conditional density as joint log density minus train log density agrees with the production function to $4.44\times10^{-16}$.

Actual CID5 delta log predictive densities versus the code's baseline include:

| Endpoint | Fixed amplitude | Scaled amplitude |
|---|---:|---:|
| Released velocity correction | +8.663982 | — |
| CF4 128 | -5.863319 | +10.848690 |
| Grouped CF4 | +11.915302 | +12.718370 |
| CF4pp | -19.330354 | +9.660517 |

These comparisons are conditional on the frozen input reconstructions, fixed observational covariance, design, and priors. For the grouped field, adding the bulk nuisance reduces the fixed-amplitude gain to about +1.04949; the radial split gives -1.071785 at fixed amplitude and -0.20517 when scaled. The result does not support a robust independent validation of the underlying field.

### CF4 source overlap

The current hash-checked EDD tables have 55,874 galaxies, including 1,004 with `DMsnIa > 0`. Of 35,932 selected groups in the relevant redshift interval, 854 have a supernova indicator and 35,078 have neither `Nsn > 0` nor `DM_SNIa > 0`. A direct non-SN catalogue subset can therefore be defined from existing tables.

That cut cannot remove supernova information already embedded in a frozen reconstructed field, nor does it remove common distance calibration. It is a possible direct-catalogue sensitivity, not a retroactive certificate that a field is independent.

The local EDD files have PGC/group identifiers but no CID join key. The selected Pantheon host RA/Dec pairs are all invalid. Matching actual SN coordinates to EDD SN-host coordinates supplies strong candidate dependence evidence: at 30 arcsec, 302 of 349 CIDs match with |Delta cz| <=500 km/s, or 313 with <=1500 km/s. There are exact-coordinate examples. This is explicitly a geometric candidate ledger, not a certified host identity join. The second-neighbour separation and velocity difference are retained. The missing authoritative CID–host–PGC crosswalk remains unresolved.

## Radio: independent implementation checks and claim limits

The four catalogue source hashes and the R164 footprint mask are fixed. Reciprocal nearest-neighbour matching to the mid-band anchor eliminates many-to-one catalogue-row reuse. Compactness, isolation, flux, and finite-value selections are applied to the declared common parent.

The logarithmic spectral contrast exactly cancels a shared power law, including its normalization; the separate outcome construction is not a tautological contrast of identical quantities. The primary outer-band controls omit the two response-band fluxes. The all-four-band controls do use response information and are correctly separated as descriptive conditional fits. Selection still conditions on the matched, mid-band-thresholded parent.

Actual independent checks used the 10 arcsec primary selection:

| Variant | Rows | All four catalogue row-index sets unique | Independent QR vs saved xyz maximum error | Held block 40 QR vs subtracted-Gram prediction maximum error |
|---|---:|---|---:|---:|
| Bright, compact, isolated, outer-controlled | 26,047 | yes | $1.77\times10^{-16}$ | $2.29\times10^{-16}$ |
| Very bright, compact, isolated, outer-controlled | 11,099 | yes | $9.89\times10^{-17}$ | $1.18\times10^{-16}$ |

The recomputed contrast formula agrees exactly. The independent primary z coefficients are 0.018297659989026265 and 0.01584852694303645.

The paired bootstrap retains outcome cross covariance. The paired difference outcome is computed directly. The block-sandwich variants are reference diagnostics rather than exact physical sampling laws. The 42 analysis configurations and six reported outcome/test choices give a declared 252-reference correction; no claim is made that this corrects unknown selection from all possible analyses.

For the primary bright sample, the reference Bonferroni-corrected z and vector p-values are about 0.0001701 and 0.0001076. In the very-bright sample they are approximately 0.2953 and 0.5922. The independent predictive contrast MSE reduction is small: about 0.4005% and 0.3047%, respectively.

The count-mark consequence is conditional on the fixed matched parent, not a recalculation of a complete survey selection function. The unfavorable 200 mJy result remains visible: z changes from approximately +0.0025727 before the mark to -0.0093978 after it. The 100 mJy marked value is approximately -0.00000754 from a pre-mark +0.0099975. Reporting only the latter would overstate the correction's robustness; the current output preserves both.

**Finding:** no substantive matching, contrast, design, paired-covariance, or held-out prediction defect was found. A physical gain calibration, causal explanation, or cosmological anisotropy significance remains unsupported by these conditional fits alone.

## Planck: paired consistency diagnostic

All eight R156 J1 NPZ inputs are hash-pinned, use 300 unique and aligned IDs `00000..00299`, and contain observed[15] plus signal/noise/paired[300,15]. The current validator checks paired = signal + noise and rejects ID mismatch, duplicate IDs, wrong shapes, or non-finite data.

The 15 outputs always represent the same l=2 T5/E5/B5 real coefficients. L=2,3,4,6 is the maximum jointly fitted multipole in the input reduction; it does not change the output multipole. The larger-L fits alter nuisance separation and use correlated versions of the same observations and realizations.

The even/odd 150/150 split estimates the score center and covariance only on the training bank. Each held-out realization is passed through the same frozen score as the observation. The maximum across 16 correlated views is formed within each held-out simulation ID before computing the global rank. This preserves the necessary cross-view dependence.

An independent Cholesky recomputation of the actual L4 temperature comparison gives:
$Q_{\rm obs}=1481.2725340934328$,
$Q/5=296.25450681868654$,
and rank $1/151$, exactly reproducing the saved score. The held-out maximum reference is approximately 4.28561 in the global normalized score.

The shared simulated temperature signal is extremely correlated between the two component-separation products. Its cancellation is therefore expected and is represented correctly by paired differences. It also explains why an independence approximation substantially overestimates the comparison variance.

The FFP10 bank does not establish a complete law for component-dependent foreground residuals and other real-sky mismatch. The output explicitly keeps the physical null unresolved. Thus $1/151$ is the attained conditional rank resolution, not a physical tail probability or a cosmological sigma. No Bianchi transfer or theory conclusion follows.

**Finding:** no substantive defect in the reviewed pairing, train/held scoring, global-rank construction, or stated coefficient semantics. The full foreground-residual distribution is the limiting physical input.

## Test evidence

The complete reviewed core test suite was actually executed remotely:

```
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  -m pytest -q -p no:cacheprovider tests/r165

23 passed in 1.70s
```

The tests cover meaningful failure modes: analytic covariance cases, R161 integration, Wishart calibration factors, power-law cancellation, non-tautological curvature, RA-wrap and many-to-one matching, absence of target-band dependence in outer controls, Doppler sign/derivative, invalid velocity, trilinear interpolation axes and outside points, correlated Gaussian conditioning, CID/sky fold partition, realization IDs, signal/noise linearity, common-signal cancellation, and train-only scoring.

The separate actual-data checks above address properties that unit tests alone do not establish. The covariance/lineage audit ran in about 1.94 seconds with input hashes unchanged; the actual radio QR/matching audit ran in about 5.82 seconds. The raw Planck maps were not regenerated, all bootstrap configurations were not independently rerun, and no universal observational coverage claim was tested or admitted.

## Snapshot identity

SHA256 values below were read remotely after the complete 23-test run. Source files are relative to the repository; output files are under `docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203/`.

| File | SHA256 |
|---|---|
| scripts/r165/calibrated_stats.py | c4e0860768ea9aa74c2362709e8df1fd2b517b53b8fd0e805985533d3033b8f9 |
| scripts/r165/run_calibration_mc.py | a0c04b48a4fe8c881eded5a53a53000590bea3f0f52f9d68d94858cde2c214df |
| scripts/r165/pantheon_cross.py | c72178752d15dec8b3fb51b5083a7c56ae600f5ed8453011a15ae6d09dcdf360 |
| scripts/r165/radio_cross.py | 90d1b2ccd8111cbb0fb0942a2f006c252509e8975d454e56cd0ca94e5db2ebe1 |
| scripts/r165/planck_cross.py | adc650fc323bd87dfc9a898c8a8cfcb77c85baa502a3d593a187631a02db93f2 |
| tests/r165/test_calibrated_stats.py | db55f085619379e3cf8096f76a383eee788bf74c60346a4f1381c1fb6532e73d |
| tests/r165/test_cross_data.py | b06ed908be278eb5a40e3011989cf7fae15642d011e1776d053bac31466223f6 |
| THEORY_AND_CONTRACT.md | 551f8781b252c59c4be796140b5d52c257c62f36e85203209067397d31d1fc51 |
| PANTHEON.json | 1687aae7c8ee94b073ba658cf583d3d44d1cc066c440697ffd38679aacde452d |
| RADIO.json, latest metadata snapshot | 907d44409030e83f3b40c6d9709914cb7625dc6a5e4d4e4f70f0a4a240e46fd5 |
| PLANCK.json | 7ef07c517e77e69a82e429b5b1ccabb995f2b11351b87c27b57fefce9f497566 |

The independent radio numerical comparison originally used RADIO.json SHA256 `655e2418cfb0fc4fe546bdbdd661bcb898eafc9f76a46842639c2786ab9f9de9`; the most recent output hash above is a subsequent parent-produced artifact. No claim is made that arbitrary later modifications inherit this review. The retained evidence JSON includes the exact source/hash/test tool output and the complete independent radio command.

## References and retained evidence

Primary references inspected for the covariance semantics:

1. PantheonPlusSH0ES/DataRelease at exact commit c447f0fea703fcd0fff57de5000947b5ca81286b, `Pantheon+_Data/4_DISTANCES_AND_COVAR/README`: https://github.com/PantheonPlusSH0ES/DataRelease/blob/c447f0fea703fcd0fff57de5000947b5ca81286b/Pantheon%2B_Data/4_DISTANCES_AND_COVAR/README
2. Brout et al. (2022), Pantheon+ cosmological constraints, equations (3),(5) and section 3.1.3: https://pure.port.ac.uk/ws/portalfiles/portal/61191181/Brout_2022_ApJ_938_110.pdf
3. Stiskalek, Desmond and Lavaux, arXiv:2509.14997v2, section 3.2 and acknowledgements: https://arxiv.org/html/2509.14997v2

Local review artifacts:

- `/workspace/scratch/471d2068fd01/independent_review_notes.md`
- `/workspace/scratch/471d2068fd01/independent_pantheon_audit.py`
- `/workspace/scratch/471d2068fd01/independent_pantheon_audit_results.json`
- `/workspace/scratch/471d2068fd01/independent_core_review_evidence.json`
- This report: `/workspace/scratch/471d2068fd01/independent_core_review.md`

The Keystone change-review and mathbox proof/computation review guidance were read. Keystone's separately linked review/checkpoint template resources were unavailable through the supplied cloud locators; no formal claim that those unavailable templates were completed is made. The evidence and substantive review above are supplied to the parent, who owns final project gates, integration and finalization.

