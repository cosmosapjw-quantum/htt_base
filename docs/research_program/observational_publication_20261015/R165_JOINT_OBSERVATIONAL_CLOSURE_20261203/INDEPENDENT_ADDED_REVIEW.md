# R165 independent C9 addendum: SDSS parents and the CAMB linear PV component

Date: 2026-12-03 UTC.  
Repository: /home/cosmosapjw/Dropbox/bianchi/htt_base.  
Scope: scripts/r165/sdss_parent_cross.py, scripts/r165/linear_pv_component.py, their new tests, and actual SDSS_PARENT.json and CAMB_LINEAR_PV_COMPONENT.{json,npz}. The preceding four-core review remains in independent_core_review.md.

## Verdict and resolved finding

**Caution, with no new substantive mathematical or implementation blocker for the declared conditional diagnostics.** The actual calculations were independently reproduced below. The outputs cannot establish parent independence, complete observational exchangeability, a nonlinear/relativistic velocity law, or a residual covariance conditional on the reconstructed CF4 fields.

The prior Pantheon artifact-semantics finding is **resolved**. PANTHEON.json now has SHA256 58cc58c809c02e100e9b9d63d2a4c4eb722ae57f90a84769919c47452540af0c, uses the subtract_published_error_column_* names, and explicitly states that the quoted column can include redshift measurement error. It no longer presents the hypothetical column subtraction as the privately supplied reduced covariance.

This addendum does not review the final integration runner, final synthesis, final commit, or arbitrary later file changes. No repository file, source catalogue, or external-drive artifact was modified by the reviewer; only separate scratch audit artifacts were written. No new observational data were acquired, no package was installed, and the independent calculation did not rerun CAMB or any reconstruction.

## SDSS: parent structure and rank semantics

### Source and estimator

The hash-pinned reduced NPZ contains 2,048 unique IDs with the exact grid:
parents 19000 through 19255, each with suffix 0 through 7. All pairs are present exactly once. The code reorders by this pair rather than assuming that the saved row order has the intended grouping.

The source paper describes 256 approximate N-body L-PICOLA boxes, with eight observers per box separated by at least 600 h^-1 Mpc to reduce within-box correlation. That documentation supports the grouping. It does not prove iid parent boxes in an unconditional physical sense: the mocks share the specified cosmology and simulation/galaxy-selection model. All parent-level inference must remain conditional on an iid parent-box sampling reference.

Primary-source locator: Lai et al. (2023), MNRAS 518, 1840, section 2.2, https://academic.oup.com/mnras/article/518/2/1840/6824442 , DOI https://doi.org/10.1093/mnras/stac3252 . The corresponding generation description is Howlett et al. (2022), section 3.2.1, DOI https://doi.org/10.1093/mnras/stac1681 . The Lai paper was independently retrieved during this review; DOI redirects themselves failed in the browsing tool.

The upstream R157 reduction was read. It fits four redshift-window monopole/dipole/STF regressions to natural-log distance ratios, shifts mock ratios to halo-centre redshifts, and retains the declared weight convention. The new module removes the four monopoles by selecting columns whose original index modulo 9 is nonzero. The 32 retained coordinates divide correctly into 12 dipole and 20 STF coordinates.

The current observed data vectors have 33,940 all-row objects and 33,002 in-mask objects. Their ranks are references to the specified mock estimator and selection, not automatically exact physical p-values for both masks. The all-row versus in-mask distinction must stay visible.

### Frozen metric, one-view calibration and descriptive rows

Even parents train the metric; odd parents calibrate it. With fixed suffix 0, this gives 128 training objects and 128 held-out parent objects. The test datum and every calibration object are evaluated against the same frozen metric. The code's plus-one upper-tail rank uses >= and handles ties conservatively.

Using all eight views from the training parents can change the metric without invalidating the separation between training and held-out parent sets. It does not create 1,024 independent training parents. Likewise, the pooled held-out all8 row rank is explicitly descriptive, not a rank based on 1,024 independent draws.

Independent QR whitening reproduced every saved per-suffix parent rank for all three coordinate groups and both actual data vectors. The largest score difference was 3.4248e-12.

| Group | All-row score | All-row suffix-0 rank | In-mask score | In-mask suffix-0 rank |
|---|---:|---:|---:|---:|
| Both 32 | 43.91892435746 | 56/129 | 32.37288132560 | 101/129 |
| Dipole 12 | 8.536133336741 | 97/129 | 5.628960390800 | 119/129 |
| STF 20 | 16.25050434953 | 102/129 | 13.38649745418 | 118/129 |

These ranks do not indicate an extreme discrepancy against this particular mock reference. They do not validate a CF4, Pantheon or DESI likelihood.

### Mean design effect is not a covariance degree of freedom

Let X_pv be the D-dimensional vector for parent p and view v, with P=256 and V=8. The module centres each view by its own mean and whitens with the mean marginal covariance C_m. If C_bar is the covariance across parent-level view means, the reported trace effect is

  d_trace = V tr(C_m^-1 C_bar) / D.

The associated mean-effective count P V / d_trace only expresses the trace variance of the grand mean relative to an independent-view benchmark. It is not the effective number of covariance degrees of freedom, independent tail draws, physical modes, or simulations.

The code implements that quantity correctly. An independent calculation without constructing the production four-index covariance tensor gives:

| Field | Trace design effect | Difference from output |
|---|---:|---:|
| Observed | 0.9834901534436219 | 9.25e-14 |
| Truth | 1.0031468022343852 | 8.88e-16 |
| Difference/noise | 0.9832166589740416 | 4.91e-14 |

A trace effect below one and a mean-effective count above 2,048 are possible with anticorrelation. They are not a certificate that the 2,048 rows are iid. The parent bootstrap keeps the whitening fixed and resamples whole parents; its scope is a conditional diagnostic of this mean-variance quantity.

### Same-parent probe and three-way control

The original two-way probe compares unused views of training parents with views of wholly unseen parents. Its finite gap alone cannot distinguish parent reuse, threshold estimation noise, or a particular numeric split.

The added three-way control correctly keeps a third parent set untouched. For the fixed split, training uses 128 parents times four views, shared-parent calibration uses their remaining four views, independent calibration uses 64 other parents times eight views, and testing uses the final 64 parents times eight views. Both calibration sets therefore have 512 rows, and both thresholds are evaluated on the same 512 test rows.

The independent QR calculation reproduces the 32D fixed-split results:

- Shared-parent 95% threshold: 50.0102044273573.
- Independent-parent 95% threshold: 55.4653419549681.
- Test coverage: 0.9296875 versus 0.970703125.
- Paired difference: -0.041015625.

The 64 repeated parent/view splits reuse the finite bank and must remain descriptive sensitivity, not repeated independent experiments. For the 32D case, their mean paired coverage difference is +0.00076294, median 0, with descriptive 5th–95th percentiles [-0.017578125,+0.017578125]. Thus the fixed-split deficit does not establish a persistent leakage bias. The current output preserves this unfavorable-to-the-hypothesis result and states the interpretation correctly.

## CAMB: kernel, units, growth and finite domain

### Model derivation

For a fixed, scale-independent growing mode referenced to the present-day matter spectrum,

  v(k,z) = i a H f D delta_0(k) k / k^2,

up to the matched Fourier phase convention. The velocity covariance is independent of the common Fourier sign. For radial velocities, angular integration gives

  C_ij = q_i q_j / (2 pi^2) [
           (I_0(r_ij)+I_2(r_ij)) (n_i dot n_j)/3
           - I_2(r_ij) (n_i dot rhat_ij)(n_j dot rhat_ij)
         ],

where I_l(r) = integral P_0(k) j_l(kr) dk and q = a H f D / h when k, P and positions use h/Mpc, (Mpc/h)^3 and Mpc/h. The minus sign multiplying I_2 is correct. At zero separation, j_0=1 and j_2=0, giving C_ii = q_i^2 integral P_0 dk/(6 pi^2).

The new tests compare the tensor against independent angular quadrature, check the analytic zero-separation Gaussian-spectrum limit, and test rotation, spectrum/growth scaling and positive semidefiniteness. They probe genuine sign, normalization and coordinate errors.

The installed CAMB 2.0.5 source documentation was inspected with /usr/bin/python3; the repository .venv does not need CAMB for the kernel tests. CAMB's get_fsigma8 returns the velocity-density-correlation definition in general models and its redshift order is decreasing. The module sorts redshifts together with sigma8 and fsigma8, then uses fsigma8(z)/sigma8(0). For this fixed massless-neutrino reference this is the stated scale-independent fD component. It is not a general prescription for arbitrary scale-dependent growth.

The source uses linear P_0 and applies growth only through q_i q_j, so it does not double-count growth by also using P(k,z_i) in the integral.

### Unit and magnitude checks on the saved arrays

The unit conversion was checked independently using the actual NPZ. With k_phys=h k_h, P_phys=P_h/h^3, positions_phys=positions_h/h and q_phys=h q_h, direct pair integrals reproduce the stored velocity covariance to at most 1.72e-12 of the maximum diagonal. This catches an otherwise easily hidden h-factor error.

The magnitude transport is the derivative of the declared fixed-zHEL endpoint,

  d mu / d v = -(5/ln 10) (1+z) / [H_flat(z) chi_flat(z)].

This is the correct negative derivative for the endpoint used in the parent Pantheon calculation. It is not a claim that this derivative exhausts all relativistic luminosity-distance velocity terms. Independent finite differences on actual rows agree to 3.80e-10 relative. The stored magnitude covariance equals the outer product of these derivatives times the stored velocity covariance exactly.

The position convention deliberately uses the existing flat Omega_m=0.3, radiation-free distance, while CAMB supplies its own background H and growth. The recorded maximum distance difference is 8.76e-6 relative. This small hybrid convention is explicit; it is not an unnoticed change of row positions.

### Interpolator support, IR/UV limits and numerical checks

The actual CAMB interpolator support is

  [7.142857066355646e-5, 1.4999998807907104] h/Mpc.

Every stored node lies within it. The lower endpoint is the actual supported minimum, and the upper integration limits are 0.2 and 1.0 h/Mpc. The earlier outside-support case is not the artifact reviewed here.

This is a finite-band linear covariance component. Modes below the supported minimum and above the selected cutoff are omitted. There is no claim of convergence to an integral over all k, no fitted nonlinear velocity dispersion, no nonlinear completion at k=1, no observer-velocity conditioning, and no residual conditioning on a reconstructed field. The k=1 result is a linear cutoff sensitivity inside the interpolator domain, not an out-of-domain numerical extrapolation.

Actual retained numerical diagnostics:

| Check | kmax=0.2 | kmax=1.0 |
|---|---:|---:|
| Median radial-velocity SD, km/s | 280.8003049 | 305.2193065 |
| Correlation trace effective rank | 26.7444521 | 35.9405553 |
| Coarse-to-fine relative Frobenius change | 2.5483e-5 | 5.4397e-5 |
| Radial interpolation probe error / I0(0) | 3.90e-12 | 1.92e-11 |
| Minimum eigenvalue / maximum eigenvalue | -2.90e-17 | -2.89e-17 |

The tiny negative eigenvalues are consistent with roundoff in a matrix containing duplicate sightlines; none were clipped. Positive trapezoid weights and the underlying Fourier tensor make the exact finite-quadrature construction positive semidefinite; interpolation is separately checked. The relative Frobenius difference between the two cutoff components is 0.05594888. That cutoff difference is a physical model-domain sensitivity, not a quadrature error bar.

### Projection is not covariance addition

The released Pantheon covariance is used only to define a frozen GLS estimator. If Z=[N,D] contains nuisance and target columns, and E_D is the target block of

  E = (Z^T C_release^-1 Z)^-1 Z^T C_release^-1,

then the output is E_D C_component E_D^T. It does not claim that C_component is independent of C_release, subtract released VPEC, add the component to the release, or compute the residual covariance after observing a CF4 reconstruction.

Independent whitened QR on the actual 411-row design reproduces all reported component projections:

- Joint four-field amplitude covariance: relative Frobenius error no larger than 2.00e-14.
- Five STF coefficients: error no larger than 6.46e-16.
- Both cutoff spectra and the diagonal 250 km/s benchmark were checked.
- The independent estimator satisfies E Z = I for the relevant target rows to the checked numerical tolerance.

The projected SDs characterize this model component under that fixed estimator. They cannot be interpreted as extra errors to add in quadrature to the quoted release errors without a joint stochastic model.

## Actual validation and provenance

The complete current suite was executed remotely with thread limits, bytecode disabled, and pytest caching disabled:

  .venv/bin/python -m pytest -q -p no:cacheprovider tests/r165
  30 passed in 2.24s

The seven added tests cover parent-dependence extremes, mean-variance semantics, rank ties/extremes, affine invariance of the frozen metric, angular Fourier normalization, analytic zero separation, rotation/scaling/PSD and invalid geometry. The independent actual-artifact audit exited successfully in 1.608 seconds; its eight hashed inputs were unchanged before and after.

No additional source computation was needed for the final audit. The raw 10.64 GB mock archive was not reread, CAMB was not rerun, and the outputs were not rewritten.

| Reviewed object | SHA256 |
|---|---|
| scripts/r165/sdss_parent_cross.py | 9d3f604f8088e1613bf266b3394c0595b4230509ca22e7c50fb13be5a7031e04 |
| scripts/r165/linear_pv_component.py | f03aff3dc10374cbf738088aaa895e78b06a9dc974610f34563a7ab3ddea1ad1 |
| tests/r165/test_sdss_parent_cross.py | d4bd5eedf811f47db6377d52fad1c0a00e2549261965ce616ed4aecebdbcf1b0 |
| tests/r165/test_linear_pv_component.py | d6f6a82f90021d81ae60dd4c106d36a5646db8f384828e7fed5a032991d4233c |
| SDSS_PARENT.json | e70326c0f3e57ff99f4c8cd926fbee9a383d53ef33ad1599450447a370613713 |
| CAMB_LINEAR_PV_COMPONENT.json | b57dd58377cda98fd04c8cf2b9ceccc11c9038f4f03599ed82db484014be0b47 |
| CAMB_LINEAR_PV_COMPONENT.npz | 5068d3c84e513c6b2a994c94545643c4a43bf00e8eb2b0c75f0c0f80a78f9a30 |
| Existing SDSS_MOCK_WINDOWS.npz | 631449f91fb82e99eb62bbe0cb5408a604b08d14f552df78e919555097f5e381 |

Additional current provenance, to retain with the final run manifest:

- /mnt/extdrive/workdir/raw/2M++/SDSS_PV_public.dat: 20,197,580 bytes; SHA256 5a3fe8e62f2e18e7fc16ce0bbc3ab302f7859c69770be02fc8b956e702ed378a.
- scripts/r157/sdss_mocks.py: SHA256 a3006186b32b8433777df8454e03f918ea171288c2ee28a09a8eac4f9e366134.
- scripts/r157/cf4_input.py: SHA256 e1fd086ddd1120458526c0d23bb3ffa63d043826e1c3cec18b664a03b1c131ac.
- CAMB binary /home/cosmosapjw/.local/lib/python3.12/site-packages/camb/camblib.so: SHA256 f6e0cfb59f919ad166e801306096a723d61c6e6b73a3e1135dd2a2096f5bffcf, recorded by the producer.

SDSS_PARENT.json itself pins the reduced mock artifact but not the actual observed raw-data path/hash. The observed raw hash above was therefore read independently and supplied to the parent for the final provenance record. This does not require a numerical rerun.

## Retained audit artifacts

- /workspace/scratch/471d2068fd01/independent_added_audit.py
- /workspace/scratch/471d2068fd01/independent_added_audit_results.json
- /workspace/scratch/471d2068fd01/independent_added_review.md

The unavailable ancillary Keystone review/checkpoint template is recorded in the preceding core review. It did not block this authorized scientific review, and no formal completion of an unread template is claimed.

