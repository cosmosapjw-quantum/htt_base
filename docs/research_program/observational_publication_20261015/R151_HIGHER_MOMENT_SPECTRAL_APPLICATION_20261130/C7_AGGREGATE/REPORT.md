# R151 native higher-moment application results

Verified completed jobs: **7/33**. Status: **incomplete**.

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

## Finite moment-order sensitivity

The table uses the highest completed actual/he30 time resolution for each geometry and the declared common HFI217 response. Values are ell2–8 RMS of the signed contrast in T/E/B, in µK. The full frequency/order population is retained in the JSON and CSV outputs.

| Geometry / selected job | Contrast | T RMS [µK] | E RMS [µK] | B RMS [µK] |
|---|---|---:|---:|---:|
| VIh, s2048, l12/s12 | raw_order4_minus_order2 | 895.813 | 1.83304 | 0.987135 |
| VIh, s2048, l12/s12 | raw_order6_minus_order4 | 0.966253 | 0.00128175 | 0.000979797 |
| VIh, s2048, l12/s12 | centered_order4_minus_order2 | 5.14092 | 1.70239 | 0.850222 |
| VIh, s2048, l12/s12 | centered_order6_minus_order4 | 0.00535228 | 0.00224685 | 0.00160303 |
| VIh, s2048, l12/s12 | centered_minus_raw_order2 | 899.792 | 0.652155 | 0.371372 |
| VIh, s2048, l12/s12 | centered_minus_raw_order4 | 0.967754 | 0.00133142 | 0.000845488 |
| VIh, s2048, l12/s12 | centered_minus_raw_order6 | 0.00340367 | 1.25058e-05 | 9.18069e-06 |
| VIIh, s2048, l12/s12 | raw_order4_minus_order2 | 1.53056e-06 | 1.6362e-07 | 1.54958e-07 |
| VIIh, s2048, l12/s12 | raw_order6_minus_order4 | 2.85586e-17 | 3.59816e-16 | 3.31666e-16 |
| VIIh, s2048, l12/s12 | centered_order4_minus_order2 | 2.43621e-07 | 1.07851e-07 | 8.27026e-08 |
| VIIh, s2048, l12/s12 | centered_order6_minus_order4 | 5.26347e-17 | 3.44571e-16 | 4.04702e-16 |
| VIIh, s2048, l12/s12 | centered_minus_raw_order2 | 1.74164e-06 | 7.53318e-08 | 8.64539e-08 |
| VIIh, s2048, l12/s12 | centered_minus_raw_order4 | 1.04297e-14 | 8.64358e-16 | 6.85809e-16 |
| VIIh, s2048, l12/s12 | centered_minus_raw_order6 | 1.0431e-14 | 7.94573e-16 | 6.95779e-16 |

## Paired source, tail and numerical contrasts

These are centered order6 HFI217 ell2–8 RMS contrasts, in µK. Each direction is first minus second. REC changes the declared history from raw to actual; REI adds the declared source increment; late-tail rows change the named conditional electron history. Different harmonic grids are compared through their common signed coefficients, never by pointwise ray subtraction.

| Geometry | Contrast | Steps first/second | T RMS [µK] | E RMS [µK] | B RMS [µK] |
|---|---|---:|---:|---:|---:|
| VIh | REC_source | 2048/2048 | 0.00100597 | 0.000161975 | 0.000109003 |
| VIh | REI_source | 2048/2048 | 0.00250153 | 0.000566916 | 0.00019393 |
| VIIh | REC_source | 2048/2048 | 0.000207483 | 2.32894e-05 | 2.15766e-05 |
| VIIh | REI_source | 2048/2048 | 2.18034e-05 | 4.99254e-06 | 2.54664e-06 |

## Time refinement of the paired responses

The numerical change is the 8192-step source/tail response minus its 4096-step counterpart at fixed background/spectral l16. The denominator is the higher-step paired response. This is a measured stability ratio and carries no observational-significance interpretation.

| Geometry | Response | High E/B RMS [µK] | Change E/B RMS [µK] | Relative change E/B |
|---|---|---:|---:|---:|

## Coarse rays and absolute isotropic control

The 4x8 ray-model runs have their own weighted scalar statistics. Differences below are differences of scalar statistics, not field-difference norms or all-m observables.

| Geometry | Coarse mean I [µK] | Harmonic mean I [µK] | Coarse RMS P [µK] | Harmonic RMS P [µK] |
|---|---:|---:|---:|---:|

FLRW HFI217 centered6 absolute T/E/B ell2–8 RMS [µK]: 1.9501e-09, 2.3507e-09, 3.61106e-11. No relative-zero normalization is applied.

## Interpretation and provenance

The native higher moments provide a frequency-dependent reconstruction on the supplied Bianchi trajectory and named source history. Representation, time, source and angular comparisons are kept distinct. A lower order difference or a smaller Mellin residual supports that measured approximation comparison; it does not by itself establish continuum accuracy or a unique physical temperature measure. The conditional second-order remainder bound is implemented and checked on positive fixtures in R6_CHECKS.json, but is not applied to these native runs because its positive-matrix-measure premise is unestablished; C6>=0 or sampled Hankel PSD cannot activate it. These computations do not supply thermal Comptonization, foreground/noise covariance, a polarization likelihood, or an observational detection claim.

`AGGREGATE.json` preserves every selected attempt, receipt SHA256, artifact identity, input/code identity and missing-attempt state. `SPECTRAL_SUMMARY.csv`, `WITHIN_JOB_COMPARISONS.csv`, `COMPARISONS.csv`, `RESPONSE_CONVERGENCE.csv` and `MELLIN_CLOSURE.csv` contain the numerical population behind the tables and plots.
