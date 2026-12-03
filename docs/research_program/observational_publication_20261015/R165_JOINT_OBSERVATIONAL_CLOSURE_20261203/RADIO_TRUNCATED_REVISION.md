> Production adoption note: the authoritative runnable implementation is scripts.r165.radio_count_truncated, invoked with --output PATH, and the complete production result is RADIO_COUNT_TRUNCATED.json in this package. The scratch filenames and source hashes below preserve the original independent experiment; production adaptation changed only imports/JSON assembly, not the frozen mathematical model.

# Final radio correction: normalized truncation likelihood

## Conclusion

The final two-model family is complete. All 500 train-only fits converged within the frozen numerical criteria, with no failed folds and no sigma-bound hits. Explicitly normalizing the known `50 <= S_mid <= 1000 mJy` truncation substantially improves total-count calibration at 100 mJy, but worsens it at 200 mJy. It does not restore universal count calibration.

The angular model retains a small source-weighted predictive advantage over its truncated outer-only baseline: at 10 arcsec, relative Brier improvements are 0.2199% at 100 mJy and 0.2812% at 200 mJy. The 100 mJy advantage again reverses under equal weighting of sky blocks. Both truncated Gaussian models have worse absolute heldout Brier and log scores than their corresponding prior empirical-residual-CDF models at both radii and thresholds. The corrected selection normalization is mathematically necessary for this Gaussian likelihood; it does not make the constant Gaussian residual law empirically adequate.

This is the final model family. There were no retries, optimizer extensions, extra distribution families, or post-result selection of a favourable threshold. The earlier deterministic 200 mJy failure and empirical-CDF 100 mJy equal-block failure remain recorded.

## Artifacts and exact identity

All files are in `/workspace/scratch/471d2068fd01`.

| Artifact | Purpose | SHA256 |
|---|---|---|
| `radio_truncated_gaussian_followup.py` | Complete read-only implementation | `dc7a5ed69c4bd1c7c71d27daa60f1ff47efc87f6b9963386363064e87d4fb96b` |
| `test_radio_truncated_gaussian_followup.py` | Runnable independent-quadrature, gradient, and survival validation wrapper | `7829030d31ce0dc22a9dbbd41d6678f91ce83fdf5433ce53afbe3d14fa40be7a` |
| `radio_truncated_gaussian_checks.json` | Numerical validation values | `63b9ec036b428d9b9aebe7d499f1e01cb521bf7b9b7c92b5acbfa783e96a65a7` |
| `radio_truncated_gaussian_test_run.txt` | Actual successful unittest output | — |
| `radio_truncated_gaussian_followup_results.json` | All 250 folds, 500 convergence records, both summaries, full input provenance | `005dd9908742614841a0a7c7958de81714f33878df81bdc93ab24d2d8a937f7d` |
| `radio_truncated_gaussian_comparison.json` | Exact comparison with the preceding empirical-CDF predictions | `b47a75787a22cc4bd2e5d4c2d895f3620cfafd5b53f4c16a38bbd9d3c40c4105` |

The implementation imports the unchanged `radio_cross_exploratory.py` preparation module, SHA256 `f6241b9fa6cddd07a05ecbc7d8e0a427adbf644d9e513162c21a1294ed74fa97`. Run the files together using the existing `htt_base` Python environment and repository import path. The test wrapper is executable through `python -m unittest test_radio_truncated_gaussian_followup` with their directory on `PYTHONPATH`.

The calculation used in-memory source execution on the authorized workstation, with OMP/OpenBLAS/MKL limited to one thread and Python bytecode writing disabled. No remote files or repository contents were changed. The process exited normally after 46.22 s; `main()` took 44.41 s. The declared fit budget was 480 s. The independent numerical checks and their unittest wrapper both ran successfully.

## Fixed sample, features, and models

Both thresholds use the same compact, isolated, mutually matched four-catalogue parent with mid-band total flux between 50 and 1000 mJy. The source counts are 25,962 at 5 arcsec and 26,047 at 10 arcsec. The selected-anchor index hashes exactly match the preceding empirical-CDF calculation. All four original catalogue SHA values and the 21,935-pixel common-mask SHA were recomputed and verified. The metadata records their complete paths and identity.

There are exactly two mean models:

1. **Outer only, six columns:** an intercept; outer log-brightness `L`; `L²`; low/high spectral slope; low-band log total-to-peak ratio; high-band log total-to-peak ratio.
2. **Outer plus angular, fourteen columns:** the same six features plus the three ICRS dipoles and five STF quadrupoles.

Here `L = ln(sqrt(S_low*S_high)/(100 mJy))`. There is no brightness interaction in this final family. Feature means and standard deviations are calculated only from each training set; the intercept remains unchanged. This is an invertible change of coordinates, and every fold stores the fitted coefficients in the original basis.

Each of the 125 occupied NSIDE4 RING ICRS blocks is left out in turn. Neither its target fluxes nor its probability residuals enter its fit. Training and heldout count thresholds are not different samples: 100 and 200 mJy are both evaluated on the same fixed parent.

## Likelihood and conditional prediction

The low/high source slope and NVSS-equivalent reference flux are

\[
\beta_{LH}=\frac{\ln S_H-\ln S_L}{\ln(\nu_H/\nu_L)},\qquad
S_{\rm ref}=S_N\left(\frac{\nu_M}{\nu_N}\right)^{\beta_{LH}}.
\]

For source `i`, use the dimensionless response and source-specific limits

\[
y_i=\ln(S_{M,i}/S_{{\rm ref},i}),\qquad
\ell_i=\ln(50\,{\rm mJy}/S_{{\rm ref},i}),\qquad
u_i=\ln(1000\,{\rm mJy}/S_{{\rm ref},i}).
\]

Let `mu_i = X_i beta` and let sigma be constant within a fitted model. Define

\[
r_i=\frac{y_i-\mu_i}{\sigma},\qquad
a_i=\frac{\ell_i-\mu_i}{\sigma},\qquad
b_i=\frac{u_i-\mu_i}{\sigma},\qquad
Z_i=\Phi(b_i)-\Phi(a_i).
\]

The fitted log density is the properly normalized conditional density

\[
\log f_i=-\frac{r_i^2}{2}-\log\sigma-\frac12\log(2\pi)-\log Z_i.
\]

Its analytic scores are

\[
\frac{\partial\log f_i}{\partial\mu_i}
=\frac{1}{\sigma}\left[r_i-\frac{\phi(a_i)-\phi(b_i)}{Z_i}\right],
\]

\[
\frac{\partial\log f_i}{\partial\log\sigma}
=r_i^2-1-\frac{a_i\phi(a_i)-b_i\phi(b_i)}{Z_i}.
\]

The code minimizes the mean negative log likelihood and uses these analytic derivatives. It evaluates the normalizing interval in the appropriate tail: for positive `a`, it subtracts survival probabilities using `log Phi(-a)` and `log Phi(-b)`; otherwise it uses `log Phi(b)` and `log Phi(a)`. The final subtraction uses `log(-expm1(log_lo-log_hi))`, avoiding subtraction of nearly equal probabilities.

For threshold `t` inside the parent interval, the heldout predicted probability is

\[
\widehat p_i(t)=
\frac{\Phi(b_i)-\Phi\!\left([\ln(t/S_{{\rm ref},i})-\mu_i]/\sigma\right)}
{\Phi(b_i)-\Phi(a_i)}.
\]

The mean includes every fitted term, including the intercept. Probabilities receive the same symmetric numerical clip `1/(N_train+2)` used in the preceding experiment, for comparable Brier and log scores. No catalogue flux is deterministically corrected in this calculation.

## Frozen numerical criteria and actual verification

Before fitting data, the following choices were fixed:

- L-BFGS-B; `maxiter=150`, `maxfun=250`, `maxls=30`, `ftol=1e-11`, `gtol=1e-7`.
- Unbounded mean coefficients; `0.01 <= sigma <= 1` in dimensionless log-flux units.
- Independent train-only ordinary least-squares initialization and training residual RMS for sigma.
- Acceptance requires optimizer success and projected mean-NLL gradient infinity norm no greater than `5e-5`.
- A 480-second overall fit budget, no retries and no primary aggregate score if either model lacks a valid prediction for any source.

The stable log-CDF differences were compared with independent, scaled numerical quadrature on nine intervals, including both ±40-sigma tails and narrow central/tail intervals. The maximum absolute error in log probability was `7.7961e-11`. Central finite differences at three sigma values agreed with the full analytic parameter gradient to maximum absolute error `1.5857e-10`, maximum scaled error `5.0975e-11`. Conditional-survival symmetry and monotonicity also passed.

All 500 fits passed. Maximum iterations were 19 and maximum likelihood/gradient evaluations were 22; maximum projected gradient infinity norm was `2.20815e-5`. All stopped through the predeclared relative-objective convergence criterion and satisfied the separately declared gradient acceptance bound. No sigma bound was hit. Median fitted sigma was approximately 0.1161–0.1162 for outer-only and 0.1158–0.1159 for angular; complete fold values are retained.

The exported result contains all 250 unique fold records. Their heldout source counts sum exactly to their respective parent sizes, and their source-weighted Brier and log scores reproduce the aggregate summaries to numerical precision. Parent identity was also checked before comparing this run with the prior empirical-CDF result.

## All source-weighted results

Lower Brier and higher mean natural-log score are better. Positive relative Brier improvement and positive log-score change favour angular over its truncated outer-only baseline. Count bias is predicted minus observed count on the fixed selected parent.

| Radius (arcsec) | Threshold (mJy) | Model | Brier | Relative Brier improvement | Mean log score | Log-score change | Count bias |
|---:|---:|---|---:|---:|---:|---:|---:|
| 5 | 100 | Outer only | 0.029305211 | 0 | −0.117581002 | 0 | +18.377 |
| 5 | 200 | Outer only | 0.013868977 | 0 | −0.055383255 | 0 | +208.095 |
| 5 | 100 | Angular | 0.029242918 | +0.2126% | −0.117417117 | +0.000163885 | +17.121 |
| 5 | 200 | Angular | 0.013831973 | +0.2668% | −0.055288048 | +0.000095207 | +208.108 |
| 10 | 100 | Outer only | 0.029277630 | 0 | −0.117418627 | 0 | +19.950 |
| 10 | 200 | Outer only | 0.013860561 | 0 | −0.055299156 | 0 | +206.690 |
| 10 | 100 | Angular | 0.029213250 | +0.2199% | −0.117249040 | +0.000169587 | +18.738 |
| 10 | 200 | Angular | 0.013821588 | +0.2812% | −0.055198941 | +0.000100215 | +206.808 |

## Equal-block weighting and directional probability residuals

Giving each occupied sky block equal weight again changes the 100 mJy conclusion. The following are angular minus baseline improvements, with positive values favourable. The residual z columns are descriptive dipoles of `observed_indicator - predicted_probability`, jointly fitted with a monopole and STF terms. They have no assigned physical significance.

| Radius (arcsec) | Threshold (mJy) | Equal-block Brier decrease | Equal-block log-score increase | Baseline probability-residual z | Angular probability-residual z |
|---:|---:|---:|---:|---:|---:|
| 5 | 100 | −0.000087179 | −0.000526604 | +0.006763354 | −0.002776238 |
| 5 | 200 | +0.000273205 | +0.000661955 | +0.003263542 | −0.001302716 |
| 10 | 100 | −0.000092436 | −0.000549373 | +0.007096609 | −0.002462831 |
| 10 | 200 | +0.000275985 | +0.000670032 | +0.003461284 | −0.001108367 |

No claim is made that the overlapping training folds yield independent trials. The different weighting schemes address different target averages: an average selected source versus an average occupied sky block.

## Comparison with the previous empirical-CDF calculation

The source IDs, parent sizes, folds, outcomes, and score clipping agree exactly. Thus the following changes compare predictions on the same selected objects.

For the angular model:

| Radius (arcsec) | Threshold (mJy) | Prior empirical-CDF Brier | Truncated Gaussian Brier | Prior count bias | Truncated Gaussian count bias |
|---:|---:|---:|---:|---:|---:|
| 5 | 100 | 0.028015805 | 0.029242918 | +128.516 | +17.121 |
| 5 | 200 | 0.012345824 | 0.013831973 | +93.519 | +208.108 |
| 10 | 100 | 0.027993648 | 0.029213250 | +129.748 | +18.738 |
| 10 | 200 | 0.012354451 | 0.013821588 | +92.087 | +206.808 |

Absolute log scores also worsen in every row. At 10 arcsec they change from −0.107274531 to −0.117249040 at 100 mJy, and from −0.047788226 to −0.055198941 at 200 mJy. The outer-only counterparts show the same degradation. The full eight-condition comparison, including both weighting schemes and all three residual-dipole components, is in `radio_truncated_gaussian_comparison.json`.

The improvement in aggregate 100 mJy counts does not imply uniformly improved probabilities. Conversely, worse absolute scores under a correctly normalized Gaussian family do not justify treating the earlier unnormalized residual-CDF rule as a complete physical selection model. The two calculations expose different limitations. A constant Gaussian logratio law, the remaining catalogue selections, or other conditional structure can contribute; this experiment does not identify one exclusive cause.

## Claim boundary and final stopping decision

Only the mid-band 50–1000 mJy selection is explicitly normalized here. Matching, four-band compactness, isolation, external catalogue cuts, angular mask, measurement errors, variability, and shared calibration still condition the selected sample. The model contains no cosmic covariance law and no absolute instrument calibration inference.

The result supports a small conditional predictive contribution from sky terms, while rejecting the stronger conclusion that either a simple brightness interaction, pooled empirical scatter, or this correctly truncated constant-Gaussian family supplies a universal count correction. The 200 mJy deterministic failure remains a negative finding. The 100 mJy equal-block failure also persists after explicit truncation normalization. All computation and validation required for this final family are complete, and model exploration stops here.
