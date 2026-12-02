# Independent R161 numerical review

## Matched CF4++ field sampling

The principal comparison uses the same 21,185 CF4 groups, response, four shell offsets and diagonal distance errors for both fields. CF4++ uses the published nearest-cell radial mean, while 2M++ uses trilinear Cartesian velocity interpolation followed by projection onto each group's sight line. I independently repeated the comparison with two additional CF4++ sampling rules on the same cohort. All continuous cell-center coordinates were inside [40.35,88.69] on every axis of the 128-cell grid. Distances use the original redshift-space convention. The grid is in supergalactic Cartesian coordinates with spacing 1000/128 h⁻¹ Mpc.

| CF4++ kernel | Direct scale | Window scale | Complement scale | Retained Fisher fraction | Pearson correlation with 2M++ |
|---|---:|---:|---:|---:|---:|
| Nearest radial | 0.26595 ± 0.02527 | 0.24738 | 0.27645 | 0.36125 | 0.40167 |
| Trilinear radial | 0.27861 ± 0.02608 | 0.24544 | 0.29913 | 0.38210 | 0.40344 |
| Trilinear Cartesian projected on the target LOS | 0.28089 ± 0.02599 | 0.24875 | 0.30046 | 0.37838 | 0.40442 |

The 2M++ direct scale of 0.78914 and retained fraction of 0.26575 remain distinct under all three kernels. Comparing the first and third rows quantifies part of the dependence on the sampling operator. The reconstructions share data and their residual cross-covariance is unknown. The scales have conditional statistical errors.

## CF4 Gaussian reductions

From the stored four-dimensional Gram matrices I independently solved the generalized symmetric eigenproblem via SciPy and obtained retention fractions 0.03917626, 0.18073122, 0.26429251 and 0.38766172. Direct dense prior updates at width 0.5 gave conditional information 3.16888879890321 nats and observed posterior KL 40.38281772958636 nats. This second value measures the realized posterior change within the declared likelihood. It has no supplied null calibration.

For the independent 20-channel covariance calculation I minimized the reciprocal directional statistic subject to the linear normalization tᵀd=1 by SLSQP in measurement-plus-proxy-whitened coordinates. At rho of 0, .25, .50, .75, 1 the resulting minima of the discrepancy agree with the production solver within 6e-12 absolute. This verifies the finite-dimensional worst-case calculation while retaining the CORAS proxy assumption.

## Pantheon+ and the producer applications

In an independent 24-row synthetic correlated-noise experiment with five response components the low-rank log score agreed with the direct multivariate-normal density ratio within 4e-15 nats. In the observed experiment the 95% joint ellipsoid gives a conservative upper bound on the Frobenius norm conditional on the design, nuisance basis and released covariance. A bound above 0.05 mag leaves equivalence at 0.05 mag open.

The ellipsoid routine as initially published in C2 failed on a near-degenerate diagonal covariance with eigenvalues (1−4ε, 1) and offset (ε²,0), radius 1, in float64. The root search introduced an artificial pole by treating distinct near-top eigenvalues as equal only in the bracketing condition. Use exact computed zero gaps consistently, retain the actual nonzero gaps and include a regression with a feasible unit witness. The reproduced observational values use a separated largest eigenvalue.

The BASS spectrum is a synthetic single-k, quadrupole-marginal response. A homogeneous scalar survival factor changes the trace and leaves the trace-normalized covariance spectrum invariant by construction. The positive REC column integrates a matter-weighted hydrogen history over its own narrow interval. The REI calculation integrates a proper-time Thomson rate only over 20 ≥ z ≥ 4, with the stated ionization convention. The power ratio applies to the unscattered component. A physical CMB quadrupole prediction would also need scattered-in radiation, the angular transfer over relevant k and a consistent joint background/history. The three native output hashes and archive-stage identities allow comparison without interpolating through missing epochs.
