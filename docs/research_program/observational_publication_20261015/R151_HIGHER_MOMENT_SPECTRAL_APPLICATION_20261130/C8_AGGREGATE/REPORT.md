# R151 native higher-moment application results

Verified completed jobs: **33/33**. Status: **complete**.

Every reported value comes from the selected completed attempt after verification of all recorded artifact hashes, unchanged execution inputs, and the declared prior-comparison scope. Missing jobs remain missing. All temperature quantities below are **µK**; native moment and Hankel quantities are dimensionless.

## Native moments and independent Mellin closure

Signed Hankel minima are recorded without clipping. The centered scaled matrix is a positive diagonal congruence used to inspect conditioning. Finite sampled PSD remains a necessary condition, not a measure-existence proof. B3/B4 closure compares with separately evolved native carriers; it is not a full Planck-spectrum error bound. Relative joint Mellin RMS can be dominated by intensity, so the machine-readable report also retains absolute signed I/Q/U residual means and separate component RMS.

| Geometry / arm / tail | Steps; background/spectral l | Route | Mean C2,I | Min raw H | Min centered H | Min scaled H | Centered6 B3/B4 relative RMS |
|---|---:|---|---:|---:|---:|---:|---:|
| VIh / actual / he30 | 2048; 12/12 | harmonic | 2.89963e-05 | -4.47888e-08 | -5.30618e-08 | -11.3035 | 1.55889e-09 / 1.12456e-08 |
| VIh / raw / he30 | 2048; 12/12 | harmonic | 2.89963e-05 | -4.47889e-08 | -5.30618e-08 | -11.3035 | 1.55889e-09 / 1.12456e-08 |
| VIh / actual_rei / he30 | 2048; 12/12 | harmonic | 2.89963e-05 | -4.47889e-08 | -5.30618e-08 | -11.3035 | 1.55889e-09 / 1.12456e-08 |
| VIIh / actual / he30 | 2048; 12/12 | harmonic | 1.40724e-09 | -4.87158e-18 | -4.8716e-18 | -11.2003 | 4.22915e-15 / 5.26344e-15 |
| VIIh / raw / he30 | 2048; 12/12 | harmonic | 1.40724e-09 | -4.87162e-18 | -4.87164e-18 | -11.2038 | 3.21675e-15 / 4.13354e-15 |
| VIIh / actual_rei / he30 | 2048; 12/12 | harmonic | 1.40724e-09 | -4.87159e-18 | -4.87169e-18 | -11.2014 | 2.56111e-15 / 5.54128e-15 |
| FLRW / actual / he30 | 2048; 12/12 | harmonic | 4.98053e-32 | -1.11022e-16 | -1.38778e-16 | 0.000409103 | 5.01885e-16 / 2.55305e-16 |
| VIh / actual / he30 | 4096; 12/12 | harmonic | 2.89917e-05 | -4.47636e-08 | -5.30273e-08 | -11.3017 | 1.55787e-09 / 1.12384e-08 |
| VIh / actual / he30 | 4096; 16/16 | harmonic | 2.89917e-05 | -3.69819e-10 | -3.72604e-10 | -14.5726 | 1.33828e-10 / 1.03231e-09 |
| VIh / actual / he30 | 8192; 16/16 | harmonic | 2.89905e-05 | -3.69748e-10 | -3.72533e-10 | -14.5713 | 1.33807e-10 / 1.03213e-09 |
| VIh / raw / he30 | 4096; 16/16 | harmonic | 2.89917e-05 | -3.69819e-10 | -3.72604e-10 | -14.5726 | 1.33828e-10 / 1.03231e-09 |
| VIh / actual_rei / he30 | 4096; 16/16 | harmonic | 2.89917e-05 | -3.69819e-10 | -3.72604e-10 | -14.5726 | 1.33828e-10 / 1.03231e-09 |
| VIh / actual / he25 | 4096; 16/16 | harmonic | 2.88601e-05 | -3.69951e-10 | -3.72733e-10 | -14.609 | 1.33865e-10 / 1.0326e-09 |
| VIh / actual / he35 | 4096; 16/16 | harmonic | 2.90977e-05 | -3.69693e-10 | -3.72483e-10 | -14.5507 | 1.33781e-10 / 1.03194e-09 |
| VIh / raw / he30 | 8192; 16/16 | harmonic | 2.89905e-05 | -3.69748e-10 | -3.72533e-10 | -14.5713 | 1.33808e-10 / 1.03214e-09 |
| VIh / actual_rei / he30 | 8192; 16/16 | harmonic | 2.89905e-05 | -3.69748e-10 | -3.72533e-10 | -14.5713 | 1.33806e-10 / 1.03213e-09 |
| VIh / actual / he25 | 8192; 16/16 | harmonic | 2.88589e-05 | -3.6988e-10 | -3.72661e-10 | -14.6076 | 1.33843e-10 / 1.03242e-09 |
| VIh / actual / he35 | 8192; 16/16 | harmonic | 2.90965e-05 | -3.69623e-10 | -3.72411e-10 | -14.5494 | 1.3376e-10 / 1.03176e-09 |
| VIh / actual / he30 | 4096; 16/20 | harmonic | 2.89917e-05 | -1.60468e-12 | -1.58724e-12 | -0.0003286 | 1.275e-10 / 9.88324e-10 |
| VIh / actual / he30 | 2048; 12/12 | rays | 2.88646e-05 | 1.11097e-11 | 1.10886e-11 | 0.000389968 | 9.86644e-11 / 7.63543e-10 |
| VIIh / actual / he30 | 4096; 12/12 | harmonic | 1.40503e-09 | -4.87693e-18 | -4.87692e-18 | -11.2546 | 2.50311e-15 / 6.74642e-15 |
| VIIh / actual / he30 | 4096; 16/16 | harmonic | 1.40503e-09 | -1.54569e-25 | -1.54569e-25 | -1.24805 | 2.9829e-15 / 5.84196e-15 |
| VIIh / actual / he30 | 8192; 16/16 | harmonic | 1.40449e-09 | -1.54586e-25 | -1.54586e-25 | -1.24935 | 5.01003e-15 / 7.45135e-15 |
| VIIh / raw / he30 | 4096; 16/16 | harmonic | 1.40503e-09 | -1.5457e-25 | -1.5457e-25 | -1.24808 | 2.64997e-15 / 1.35413e-14 |
| VIIh / actual_rei / he30 | 4096; 16/16 | harmonic | 1.40503e-09 | -1.54569e-25 | -1.54569e-25 | -1.24806 | 3.27856e-15 / 6.49879e-15 |
| VIIh / actual / he25 | 4096; 16/16 | harmonic | 1.4034e-09 | -1.54843e-25 | -1.54843e-25 | -1.25813 | 4.04409e-15 / 5.41553e-15 |
| VIIh / actual / he35 | 4096; 16/16 | harmonic | 1.40674e-09 | -1.54284e-25 | -1.54284e-25 | -1.23771 | 4.556e-15 / 5.56963e-15 |
| VIIh / raw / he30 | 8192; 16/16 | harmonic | 1.40449e-09 | -1.54587e-25 | -4.97706e-18 | -1.24938 | 3.31746e-15 / 7.01794e-15 |
| VIIh / actual_rei / he30 | 8192; 16/16 | harmonic | 1.40449e-09 | -1.54586e-25 | -1.54586e-25 | -1.24936 | 7.68691e-15 / 3.21587e-15 |
| VIIh / actual / he25 | 8192; 16/16 | harmonic | 1.40286e-09 | -1.5486e-25 | -1.5486e-25 | -1.25943 | 6.8636e-15 / 7.7877e-15 |
| VIIh / actual / he35 | 8192; 16/16 | harmonic | 1.40619e-09 | -1.54301e-25 | -1.54301e-25 | -1.239 | 5.71591e-15 / 5.73679e-15 |
| VIIh / actual / he30 | 4096; 16/20 | harmonic | 1.40503e-09 | 5.38788e-27 | -8.90573e-25 | 0.00330472 | 3.6823e-15 / 7.46629e-15 |
| VIIh / actual / he30 | 2048; 12/12 | rays | 1.40496e-09 | 1.26363e-26 | 1.26363e-26 | 0.00794589 | 6.92084e-15 / 7.52705e-15 |

## Finite moment-order sensitivity

The table uses the highest completed actual/he30 time resolution for each geometry and the declared common HFI217 response. Values are ell2–8 RMS of the signed contrast in T/E/B, in µK. The full frequency/order population is retained in the JSON and CSV outputs.

| Geometry / selected job | Contrast | T RMS [µK] | E RMS [µK] | B RMS [µK] |
|---|---|---:|---:|---:|
| VIh, s8192, l16/s16 | raw_order4_minus_order2 | 895.522 | 1.8324 | 0.986782 |
| VIh, s8192, l16/s16 | raw_order6_minus_order4 | 0.965732 | 0.001281 | 0.000979227 |
| VIh, s8192, l16/s16 | centered_order4_minus_order2 | 5.13938 | 1.70186 | 0.84997 |
| VIh, s8192, l16/s16 | centered_order6_minus_order4 | 0.00534665 | 0.0022456 | 0.00160217 |
| VIh, s8192, l16/s16 | centered_minus_raw_order2 | 899.5 | 0.651924 | 0.371228 |
| VIh, s8192, l16/s16 | centered_minus_raw_order4 | 0.967227 | 0.0013307 | 0.000845067 |
| VIh, s8192, l16/s16 | centered_minus_raw_order6 | 0.00340489 | 1.24864e-05 | 9.17342e-06 |
| VIIh, s8192, l16/s16 | raw_order4_minus_order2 | 1.5295e-06 | 1.63538e-07 | 1.54896e-07 |
| VIIh, s8192, l16/s16 | raw_order6_minus_order4 | 1.73027e-15 | 3.86341e-16 | 3.80598e-16 |
| VIIh, s8192, l16/s16 | centered_order4_minus_order2 | 2.43603e-07 | 1.0775e-07 | 8.26289e-08 |
| VIIh, s8192, l16/s16 | centered_order6_minus_order4 | 5.1317e-17 | 3.70836e-16 | 4.14329e-16 |
| VIIh, s8192, l16/s16 | centered_minus_raw_order2 | 1.74055e-06 | 7.53392e-08 | 8.64601e-08 |
| VIIh, s8192, l16/s16 | centered_minus_raw_order4 | 9.1579e-15 | 6.32034e-16 | 5.15979e-16 |
| VIIh, s8192, l16/s16 | centered_minus_raw_order6 | 8.54268e-15 | 6.36331e-16 | 4.64766e-16 |

## Paired source, tail and numerical contrasts

These are centered order6 HFI217 ell2–8 RMS contrasts, in µK. Each direction is first minus second. REC changes the declared history from raw to actual; REI adds the declared source increment; late-tail rows change the named conditional electron history. Different harmonic grids are compared through their common signed coefficients, never by pointwise ray subtraction.

| Geometry | Contrast | Steps first/second | T RMS [µK] | E RMS [µK] | B RMS [µK] |
|---|---|---:|---:|---:|---:|
| VIh | REC_source | 2048/2048 | 0.00100597 | 0.000161975 | 0.000109003 |
| VIh | REI_source | 2048/2048 | 0.00250153 | 0.000566916 | 0.00019393 |
| VIIh | REC_source | 2048/2048 | 0.000207483 | 2.32894e-05 | 2.15766e-05 |
| VIIh | REI_source | 2048/2048 | 2.18034e-05 | 4.99254e-06 | 2.54664e-06 |
| VIh | time_2048_4096 | 4096/2048 | 12.9152 | 0.0415803 | 0.01314 |
| VIh | REC_source | 4096/4096 | 0.00100594 | 0.000161976 | 0.000109 |
| VIh | background_and_spectral_angle_12_16 | 4096/4096 | 0.0173659 | 0.000204321 | 3.94434e-05 |
| VIh | REC_source | 8192/8192 | 0.00100601 | 0.000161976 | 0.000108999 |
| VIh | time_4096_8192 | 8192/4096 | 3.23111 | 0.0104031 | 0.00328795 |
| VIh | REI_source | 4096/4096 | 0.00250143 | 0.000566902 | 0.000193916 |
| VIh | late_tail_he25 | 4096/4096 | 10.5395 | 2.5553 | 0.560757 |
| VIh | late_tail_he35 | 4096/4096 | 9.62882 | 2.31228 | 0.550565 |
| VIh | time_4096_8192 | 8192/4096 | 3.23111 | 0.0104031 | 0.00328795 |
| VIh | REI_source | 8192/8192 | 0.00250141 | 0.000566898 | 0.000193912 |
| VIh | time_4096_8192 | 8192/4096 | 3.23111 | 0.0104031 | 0.00328795 |
| VIh | late_tail_he25 | 8192/8192 | 10.5393 | 2.55525 | 0.560737 |
| VIh | time_4096_8192 | 8192/4096 | 3.23135 | 0.0103511 | 0.00326862 |
| VIh | late_tail_he35 | 8192/8192 | 9.62862 | 2.31224 | 0.550548 |
| VIh | time_4096_8192 | 8192/4096 | 3.23092 | 0.0104448 | 0.00330547 |
| VIh | spectral_angle_16_20 | 4096/4096 | 7.24701e-06 | 1.38088e-07 | 2.05028e-08 |
| VIIh | time_2048_4096 | 4096/2048 | 0.00967152 | 0.000516355 | 0.00040428 |
| VIIh | REC_source | 4096/4096 | 0.000207484 | 2.32898e-05 | 2.15759e-05 |
| VIIh | background_and_spectral_angle_12_16 | 4096/4096 | 7.39398e-08 | 2.63275e-09 | 6.06524e-10 |
| VIIh | REC_source | 8192/8192 | 0.000207481 | 2.32897e-05 | 2.15757e-05 |
| VIIh | time_4096_8192 | 8192/4096 | 0.00242565 | 0.000129173 | 0.000101675 |
| VIIh | REI_source | 4096/4096 | 2.1803e-05 | 4.99249e-06 | 2.54643e-06 |
| VIIh | late_tail_he25 | 4096/4096 | 0.0313931 | 0.00737699 | 0.00135512 |
| VIIh | late_tail_he35 | 4096/4096 | 0.0325248 | 0.00768158 | 0.0017407 |
| VIIh | time_4096_8192 | 8192/4096 | 0.00242564 | 0.000129173 | 0.000101675 |
| VIIh | REI_source | 8192/8192 | 2.18028e-05 | 4.99246e-06 | 2.54639e-06 |
| VIIh | time_4096_8192 | 8192/4096 | 0.00242565 | 0.000129173 | 0.000101675 |
| VIIh | late_tail_he25 | 8192/8192 | 0.0313927 | 0.0073769 | 0.00135507 |
| VIIh | time_4096_8192 | 8192/4096 | 0.00242572 | 0.000129192 | 0.000101645 |
| VIIh | late_tail_he35 | 8192/8192 | 0.0325245 | 0.0076815 | 0.00174064 |
| VIIh | time_4096_8192 | 8192/4096 | 0.00242558 | 0.00012916 | 0.000101714 |
| VIIh | spectral_angle_16_20 | 4096/4096 | 1.72979e-10 | 1.36915e-10 | 2.00623e-10 |

## Time refinement of the paired responses

The numerical change is the 8192-step source/tail response minus its 4096-step counterpart at fixed background/spectral l16. The denominator is the higher-step paired response. This is a measured stability ratio and carries no observational-significance interpretation.

| Geometry | Response | High E/B RMS [µK] | Change E/B RMS [µK] | Relative change E/B |
|---|---|---:|---:|---:|
| VIh | REC_source | 0.000161976 / 0.000108999 | 1.51132e-09 / 9.28809e-10 | 9.33048e-06 / 8.52126e-06 |
| VIh | REI_source | 0.000566898 / 0.000193912 | 4.84877e-09 / 3.51186e-09 | 8.55315e-06 / 1.81105e-05 |
| VIh | late_tail_he25 | 2.55525 / 0.560737 | 5.21996e-05 / 1.93498e-05 | 2.04284e-05 / 3.45077e-05 |
| VIh | late_tail_he35 | 2.31224 / 0.550548 | 4.19774e-05 / 1.75264e-05 | 1.81544e-05 / 3.18344e-05 |
| VIIh | REC_source | 2.32897e-05 / 2.15757e-05 | 3.34321e-10 / 2.40162e-10 | 1.43548e-05 / 1.11311e-05 |
| VIIh | REI_source | 4.99246e-06 / 2.54639e-06 | 7.03735e-11 / 6.08526e-11 | 1.4096e-05 / 2.38976e-05 |
| VIIh | late_tail_he25 | 0.0073769 / 0.00135507 | 9.04129e-08 / 5.24651e-08 | 1.22562e-05 / 3.87177e-05 |
| VIIh | late_tail_he35 | 0.0076815 / 0.00174064 | 8.70195e-08 / 6.17472e-08 | 1.13284e-05 / 3.54738e-05 |

## Coarse rays and absolute isotropic control

The 4x8 ray-model runs have their own weighted scalar statistics. Differences below are differences of scalar statistics, not field-difference norms or all-m observables.

| Geometry | Coarse mean I [µK] | Harmonic mean I [µK] | Coarse RMS P [µK] | Harmonic RMS P [µK] |
|---|---:|---:|---:|---:|
| VIh | 787.905 | 290.192 | 519.154 | 520.5 |
| VIIh | -15.0223 | -15.2858 | 16.7954 | 16.7982 |

FLRW HFI217 centered6 absolute T/E/B ell2–8 RMS [µK]: 1.9501e-09, 2.3507e-09, 3.61106e-11. No relative-zero normalization is applied.

## Interpretation and provenance

The native higher moments provide a frequency-dependent reconstruction on the supplied Bianchi trajectory and named source history. Representation, time, source and angular comparisons are kept distinct. A lower order difference or a smaller Mellin residual supports that measured approximation comparison; it does not by itself establish continuum accuracy or a unique physical temperature measure. The conditional second-order remainder bound is implemented and checked on positive fixtures in R6_CHECKS.json, but is not applied to these native runs because its positive-matrix-measure premise is unestablished; C6>=0 or sampled Hankel PSD cannot activate it. These computations do not supply thermal Comptonization, foreground/noise covariance, a polarization likelihood, or an observational detection claim.

`AGGREGATE.json` preserves every selected attempt, receipt SHA256, artifact identity, input/code identity and missing-attempt state. `SPECTRAL_SUMMARY.csv`, `WITHIN_JOB_COMPARISONS.csv`, `COMPARISONS.csv`, `RESPONSE_CONVERGENCE.csv` and `MELLIN_CLOSURE.csv` contain the numerical population behind the tables and plots.
