> Production adoption note: the authoritative runnable implementation is scripts.r165.radio_count_scatter, invoked with --output PATH, and the complete production result is RADIO_COUNT_SCATTER.json in this package. The scratch filenames and source hashes below preserve the original independent experiment; production adaptation changed only imports/JSON assembly, not the frozen mathematical model.

# Bounded radio revision: heldout count probabilities and brightness interaction

## Result

The fixed angular model improves source-weighted, spatially heldout probability scores at both 100 and 200 mJy. At the 10 arcsec matching radius, its Brier improvements over the outer-only baseline are 0.3104% and 1.0605%, respectively. The added dipole × outer-brightness interaction is slightly worse than the angular model on both primary scores at both matching radii. It therefore does not explain the earlier count-transport failure within this bounded model family.

These results do **not** repair universal count calibration. Equal-block-weighted scores worsen at 100 mJy, predicted total counts remain too high, and the deterministic angular correction still overcorrects the 200 mJy marked-count contrast on the same 50–1000 mJy parent. The original failure on the separate ≥100 mJy parent remains preserved and was not replaced. Scatter-aware probability prediction supplies a limited, positive conditional prediction result; it does not identify the earlier failure as exclusively a scatter effect.

The three models, two matching radii, and two thresholds were fixed before this execution, after the original failure was observed. This is a declared post-discovery revision, not an independent preregistered confirmation. There was no additional model search.

## Reproducible artifacts and execution

- Code: `/workspace/scratch/471d2068fd01/radio_count_scatter_followup.py`.
- Code SHA256: `4ee473721d68b15f3459b76ad02d36002b13ffe6999c5397742bb859eef7b200`.
- Dependency: `/workspace/scratch/471d2068fd01/radio_cross_exploratory.py`, unchanged SHA256 `f6241b9fa6cddd07a05ecbc7d8e0a427adbf644d9e513162c21a1294ed74fa97`.
- Complete results: `/workspace/scratch/471d2068fd01/radio_count_scatter_followup_results.json`.
- Results SHA256: `08e996d6c207baafb90cc80b4fbb49161a6cd3d19145f20ce95e400cc702d815`.

The source texts were executed in memory on the authorized workstation from the existing repository's Python environment, with OMP/OpenBLAS/MKL restricted to one thread and Python bytecode writing disabled. There were no remote file writes, repository mutations, downloads, or new input files. The process returned exit code 0; reported wall time was 18.66 s, with 16.65 s inside `main()`.

The JSON contains the metadata, both radius summaries, all 250 unique heldout-fold records, and completion/verification records. All fold source counts and weighted score aggregations were checked against the summaries. Each radius has 125 nonempty NSIDE4 blocks. Every selected source receives exactly one prediction from a fit that excludes its entire block.

The same four input catalogue SHA values and common-mask SHA as the preceding radio analysis were recomputed and checked. They are stored in the result metadata. The mask remains the 21,935-pixel NSIDE64 RING ICRS mask, SHA256 `1c4b81c16f5620c59ded044a53f6bb7b560dd3285c5ee4bf83b6f31d41bd1f19`.

## Sample and the three fixed models

Both thresholds use the **same** compact, isolated, four-catalogue matched parent with `50 <= S_mid <= 1000 mJy`. Matching is reciprocal nearest-neighbour from the RACS-mid anchor to each other catalogue, at either 5 or 10 arcsec. The parent sizes are 25,962 and 26,047. This avoids conflating threshold transport with the previous change of parent from ≥50 to ≥100 mJy.

Let the source direction be `n`, let `Q(n)` contain the five STF quadrupoles, and define

\[
\beta_{LH}=\frac{\ln S_H-\ln S_L}{\ln(\nu_H/\nu_L)},\qquad
S_N^*=S_N\left(\frac{\nu_M}{\nu_N}\right)^{\beta_{LH}},\qquad
y=\ln(S_M/S_N^*).
\]

Use the fixed brightness coordinate

\[
L=\ln\!\left(\frac{\sqrt{S_LS_H}}{100\,\mathrm{mJy}}\right).
\]

The outer-only controls are `L`, `L²`, `beta_LH`, `ln(S_L/peak_L)`, and `ln(S_H/peak_H)`. No target-band flux enters these controls. Compactness and parent selection still condition on all four measured catalogues, so this is not an unconditional flux or completeness model.

| Name in JSON | Mean model | Columns |
|---|---|---:|
| `outer_only` | Intercept plus the five outer controls | 6 |
| `outer_angular` | Outer-only plus three dipoles and five STF terms | 14 |
| `outer_angular_brightness_interaction` | Angular plus `L*n_x`, `L*n_y`, `L*n_z` | 17 |

The fixed pivot avoids centering on heldout data. For the first two models it spans exactly the same function space as the previous centred controls. The angular-model heldout flux MSE reproduces the previous result to numerical precision.

## Training-only probability construction

For heldout block `g`, ordinary least squares uses only sources outside `g`. For each model, form the training residuals

\[
e_{j,-g}=y_j-\hat f_{-g}(x_j),\qquad j\notin g.
\]

The heldout count probability at threshold `t` is

\[
\widehat p_i(t)=\operatorname{clip}_{[\epsilon_g,1-\epsilon_g]}
\left[
\frac{1}{N_{-g}}\sum_{j\notin g}
\mathbf 1\!\left\{
e_{j,-g}\ge \ln(t/S_{N,i}^*)-\hat f_{-g}(x_i)
\right\}
\right],\qquad
\epsilon_g=\frac{1}{N_{-g}+2}.
\]

The predicted mean includes the intercept and **all** fitted terms. This is not thresholding a corrected mean flux. Exact-threshold ties use the `>=` convention, implemented with `searchsorted(..., side="left")`; a small executed check verifies this convention, tail direction, and clipping.

The residual bank is pooled over the training sample. Conditional exchangeability and homogeneous residual shape across brightness and sky are approximations. The target-selected parent also induces truncation. Consequently these probabilities are a testable conditional prediction rule, not a calibrated cosmological or survey-completeness law.

For binary observed threshold outcome `a`, the Brier score is the mean of `(a-p)^2`; the log score is the mean of `a ln(p) + (1-a) ln(1-p)`. Lower Brier and higher log score are better. No physical p-value is assigned to the differences or the overlapping training folds.

## All primary score results

These scores average over sources. A positive Brier improvement or log-score change indicates improvement over the outer-only baseline. Log scores are natural-log units per source.

| Radius (arcsec) | Threshold (mJy) | Model | Brier | Relative Brier improvement | Mean log score | Log-score change |
|---:|---:|---|---:|---:|---:|---:|
| 5 | 100 | Outer only | 0.028102331 | 0 | −0.107547798 | 0 |
| 5 | 200 | Outer only | 0.012473447 | 0 | −0.048067979 | 0 |
| 5 | 100 | Angular | 0.028015805 | +0.3079% | −0.107370743 | +0.000177055 |
| 5 | 200 | Angular | 0.012345824 | +1.0232% | −0.047789141 | +0.000278838 |
| 5 | 100 | Interaction | 0.028017071 | +0.3034% | −0.107375763 | +0.000172035 |
| 5 | 200 | Interaction | 0.012350282 | +0.9874% | −0.047802612 | +0.000265367 |
| 10 | 100 | Outer only | 0.028080813 | 0 | −0.107455478 | 0 |
| 10 | 200 | Outer only | 0.012486879 | 0 | −0.048079461 | 0 |
| 10 | 100 | Angular | 0.027993648 | +0.3104% | −0.107274531 | +0.000180947 |
| 10 | 200 | Angular | 0.012354451 | +1.0605% | −0.047788226 | +0.000291236 |
| 10 | 100 | Interaction | 0.027994459 | +0.3075% | −0.107280632 | +0.000174846 |
| 10 | 200 | Interaction | 0.012359407 | +1.0208% | −0.047803725 | +0.000275736 |

The angular model improves Brier in 72/125 blocks at 100 mJy for either radius; at 200 mJy the counts are 68/125 and 67/125. Its log-score improvement counts are 65/125 and 70/125 at the two thresholds for either radius. These are descriptive fold counts, not independent binomial trials.

Angular-model heldout flux MSE reductions remain 0.39298% and 0.40048% at 5 and 10 arcsec. The interaction gives 0.36821% and 0.37550%, respectively. Thus it also slightly worsens the original flux prediction relative to the angular model.

## Weighting sensitivity: equal weight per block

The following scores first average within each block, then give each of the 125 blocks equal weight. Positive values again indicate improvement over the baseline. This changes the estimand from an average selected source to an average occupied sky block.

| Radius (arcsec) | Threshold (mJy) | Model | Brier decrease | Log-score increase |
|---:|---:|---|---:|---:|
| 5 | 100 | Angular | −0.000239491 | −0.000652738 |
| 5 | 200 | Angular | +0.000407730 | +0.001076406 |
| 5 | 100 | Interaction | −0.000240084 | −0.000640860 |
| 5 | 200 | Interaction | +0.000406548 | +0.001080399 |
| 10 | 100 | Angular | −0.000248030 | −0.000673968 |
| 10 | 200 | Angular | +0.000410021 | +0.001084472 |
| 10 | 100 | Interaction | −0.000249202 | −0.000664944 |
| 10 | 200 | Interaction | +0.000408106 | +0.001088191 |

The 100 mJy gain is therefore sensitive to how unevenly populated blocks are weighted. The 200 mJy score gain has the same sign under both weighting conventions. The interaction remains unnecessary for the primary source-weighted comparison; its tiny equal-block log-score difference does not justify choosing it after observing the results.

## Deterministic transport and probability calibration are distinct

The deterministic correction removes only the train-fitted angular log-gain from each heldout mid flux. The marked contrast is the corrected-mid threshold indicator minus the threshold indicator of `S_N*`, on the fixed parent. As before, it is not a completeness-corrected survey count dipole.

For the angular model:

| Radius (arcsec) | Threshold (mJy) | Raw marked-count z | After deterministic angular correction | Baseline probability-residual z | Angular probability-residual z |
|---:|---:|---:|---:|---:|---:|
| 5 | 100 | +0.01004112 | +0.00012264 | +0.00779353 | −0.00237291 |
| 5 | 200 | +0.00155724 | −0.00303941 | +0.00328798 | −0.00113132 |
| 10 | 100 | +0.00999746 | −0.00000754 | +0.00808921 | −0.00210319 |
| 10 | 200 | +0.00163811 | −0.00299196 | +0.00356904 | −0.00086910 |

Here probability-residual z is the dipole coefficient of the heldout residual `observed_indicator - predicted_probability`, fitted together with a monopole and STF terms. It is a descriptive calibration diagnostic, without a significance claim. The interaction does not repair the deterministic 200 mJy result: its corrected z is −0.00328640 at 5 arcsec and −0.00324892 at 10 arcsec.

Total count calibration also remains imperfect. At 10 arcsec, actual selected-parent counts are 11,099 and 3,995 at the two thresholds. The angular model predicts 11,228.75 and 4,087.09, overestimating by 129.75 and 92.09. Its outer-only baseline predicts 11,230.21 and 4,084.84. Thus adding sky structure improves proper prediction scores without fixing the aggregate bias; it slightly reduces that bias at 100 mJy and slightly increases it at 200 mJy.

The old separate ≥100 mJy parent / 200 mJy diagnostic remains a negative result in `radio_count_threshold_correction.json`. It was not rerun, discarded, or relabelled as a success.

## Scientific conclusion and stopping point

Within this three-model family, the added linear brightness dependence does not explain the transport failure. Incorporating training residual scatter produces modest, heldout conditional count-probability gains at both thresholds, particularly 200 mJy, while deterministic count closure and aggregate count calibration remain incomplete. Because probability scoring and removal of a mean angular gain are different operations and estimands, this does not prove that scatter alone caused the original failure.

The defensible statement is that relative spectral flux transfer has some out-of-block predictive content for selected-source threshold outcomes. Its gain is small and depends on weighting at 100 mJy. There is no universal count correction, absolute calibration measurement, or cosmological anomaly claim. The remaining conditional residual-law and selection limitations are recorded; this revision stops here without expanding the model family.
