# R150 C9 campaign addendum: finite closeout

## Verdict and evidence boundary

The specified 37 native attempts completed, and the actual C8 comparisons support stable finite-resolution bolometric observer features and paired REC/REI harmonic responses. No new implementation blocker was found in this closeout. The remaining limits are substantive numerical/physical scope limits: the temperature-mixture grid is not sufficiently converged to promote its frequency outputs to a converged prediction; second-order native-moment bandpass output has an unquantified higher-moment remainder; the VIIh REC/REI y_log responses remain unresolved at floating-point cancellation scale.

This is the remaining numerical-interpretation portion of the original C9 review. It does not reopen the producer, change any scientific gate, or require another native run. Remote access was read only. The reviewer independently inspected the named C8 JSON records and the final bandpass integration source, and ran one small local quadrature check. The 37 native solver executions and their suite tests were run by the main task, not by this reviewer.

Sources: `C8_COMPARISONS/AGGREGATE.json`, `C8_PAIRED/PAIRED_RESPONSE_CONVERGENCE.json`, `C8_BENCHMARK/PROJECTION_BENCHMARK.json`, and `OBSERVATIONAL_INPUTS/HFI_RIMO_RECEIPT.json`. Exact source hashes are preserved in the accompanying JSON and `CAMPAIGN_EVIDENCE.json`.

## 1. Native completion and refinement

The aggregate records 37 planned, 37 completed and zero uncompleted jobs, all selected from preserved attempt_0000 directories. Successful execution is separated from numerical convergence. The measured Gauss-defect decrease is consistent with second-order time convergence:

| Geometry | max Gauss, 2048/l12 | 4096/l12 | 8192/l16 | Fixed-l order 2048→4096 | Fixed-l order 4096→8192 |
|---|---:|---:|---:|---:|---:|
| VIh | 1.921293864e-04 | 4.806163061e-05 | 1.201956613e-05 | 1.999121 | 1.999501 |
| VIIh | 1.966537558e-04 | 4.919308293e-05 | 1.230250841e-05 | 1.999130 | 1.999503 |

The observed order in the last column uses the actual 4096/l16 value, not the displayed 4096/l12 value: 4.806163061e-5 for VIh and 4.919308472e-5 for VIIh. The VIh values coincide, and the VIIh values differ by only 1.79e-12. The reduction factors are 3.9976 and 3.9986. This is an observed convergence pattern for this diagnostic, not a proof of an error bound for every observable.

The final 4096→8192 matrix-field differences are approximately (T,E,B)=(1.1381e-6,4.3932e-9,1.1059e-9) for VIh and (8.8999e-10,4.7400e-11,3.7310e-11) for VIIh. The 4096/l12→l16 differences are much smaller; the 256→512 late-source table differences are smaller again. No Richardson-extrapolated continuum value is asserted.

The nonlinear matrix-minus-native representation correction remains stable:

| Geometry | E relative correction, 2048/l12 | E, 8192/l16 | B, 2048/l12 | B, 8192/l16 |
|---|---:|---:|---:|---:|
| VIh | 0.1440165158 | 0.1439992656 | 0.08926925298 | 0.08926041042 |
| VIIh | 0.0001598322687 | 0.0001598265461 | 0.0001426667733 | 0.0001426657981 |

For VIh these correspond to roughly 14.40% in E and 8.926% in B. Those are changes in the defined bolometric representation on the same source field; they do not measure extra scattering physics or observational detection. FLRW controls now use absolute quantities, correctly avoiding ratios with a numerical-zero denominator. Its largest matrix harmonic RMS is 4.25e-15 at z4 and 8.53e-16 at z0, with |y_log| at about 3e-16.

## 2. Paired source responses

Let delta_a_h=a_h(intervention)-a_h(baseline). The meaningful resolution comparison of a source response is delta_a_high-delta_a_low. Comparing the small response with the much larger resolution change in either entire field would discard common-mode cancellation and does not by itself invalidate the response. The actual paired comparison is present:

| Geometry/source | High-resolution response RMS | RMS of high-minus-low response | Relative response change |
|---|---:|---:|---:|
| VIh REC | 3.711421766e-10 | 1.782781761e-14 | 4.8035009e-05 |
| VIh REI | 9.130057913e-10 | 3.816626368e-14 | 4.1802871e-05 |
| VIIh REC | 7.701263948e-11 | 2.347053939e-15 | 3.0476217e-05 |
| VIIh REI | 8.259657954e-12 | 5.138461763e-16 | 6.2211556e-05 |

The low/high runs jointly change 2048/l12 to 4096/l16. These results establish stability between the two declared numerical settings; they do not separately determine temporal and angular orders for the tiny source response and do not provide a continuum error certificate. The direct REC/REI interventions are still conditional electron-history modifications, not a new jointly solved chemistry model.

**The harmonic and scalar conclusions differ.** For VIIh, REC changes the angular mean y_log from +5.9582e-16 at the low setting to -9.1966e-17 at the high setting; REI changes it from +2.1758e-16 to -5.6861e-16. Their changes in sign and O(1e-16) scale leave these y_log responses unresolved. A stable harmonic response does not validate the sign or relative percentage of those scalar differences. The variance responses are reported separately and are much more stable numerically.

## 3. Conditional late-tail sensitivity

The actual hold/he25/he35 changes are valid finite-resolution comparisons. E/B sensitivities are substantially larger than the measured baseline E/B time-resolution differences. A stronger blanket claim about every channel is not supported: in VIh, the he25 and he35 T differences are 3.726e-6 and 3.403e-6, comparable to the coarse 2048→4096 T difference of 4.549e-6. No dedicated paired refinement of those tail scenarios is in the bounded campaign. Report their measured values and this limitation; another run is not required merely to close the present finite scope.

## 4. Mixture numerical spread remains unresolved

Positive node screens, extremely small escape diagnostics, agreement of node B3/B4 with the independent ray reference near 1e-13, and a satisfied second-order Taylor bound do not remove temperature-cell spread in M0, mean-log-temperature or variance. The reported residuals are:

| Geometry | M0 relative gap, 64 | M0 relative gap, 128 | Variance absolute gap, 64 | Variance absolute gap, 128 |
|---|---:|---:|---:|---:|
| VIh | 1.11923260e-04 | 5.25981484e-05 | 1.88318006e-05 | 8.76709712e-06 |
| VIIh | 1.00110838e-04 | 4.97032693e-05 | 1.67808943e-05 | 8.30460884e-06 |

The errors decrease by approximately two, but two resolutions with substantial residuals do not establish a physical frequency prediction. At 128 cells the variance gap is still about 8e-6. For scale only, the separate harmonic-moment VIIh mean variance is about 1.4e-9; these are different angular constructions, so this comparison is not a per-ray relative error estimate. It nevertheless shows why exact B3/B4 agreement cannot validate a small spectral-distortion prediction.

The actual 128-minus-64 intensity RMS differences in calibrated microkelvin at (30,70,100,143,217,353) GHz are:

- VIh: (43.300, 14.927, 2.555, 8.335, 12.098, 2.930) microkelvin.
- VIIh: (36.452, 12.380, 1.461, 7.131, 10.126, 1.808) microkelvin.

These are numerical-resolution differences of the finite mixture model. They are not observational uncertainties, and subtracting them from the spectrum would not define a validated correction. A mathematical expansion remainder bound controls truncation of a given positive mixture; it does not bound the difference between that discretized mixture and the continuum transport solution.

## 5. Projection benchmark interpretation

The actual benchmark uses 450 sky samples and eight existing fields. The median cached calculation is 0.00201360 s versus 0.10316016 s with repeated basis construction, giving 51.232 times for the measured repeated operation. The separate projector setup takes 0.01273178 s. Including one setup with one eight-field batch gives about 6.996 times from the recorded timings. The measured maximum absolute difference was zero for every compared field; the benchmark does not separately establish array byte identity. This does not measure native solver, I/O or whole-campaign speedup; three timing repeats do not warrant a broad performance claim.

## 6. HFI bandpass units and limited operator check

The received PR3 HFI RIMO is 1,005,120 bytes with SHA256 `deb55a5c6f76a8578e86c122f56c3f61998b803818b09c4f3e709897881fe222`. Its WAVENUMBER column is in inverse centimetres. The receipt records FITS structure verification. The reviewed loader checks the source hash, accepts duplicate F100 tables only when arrays and data bytes agree, preserves all flags and signed transmission samples, and handles nu=0 through the zero limit of the complete nu^3 integrand.

With wavenumber s in cm^-1, nu=100*c*s. If R is the declared relative channel response and N_I,Q,U are occupation Stokes, the implemented calibrated quantities are

    K_I = T_ref * integral R(nu) nu^3 [N_I(nu)-n_ref(nu)] dnu
                  / integral R(nu) nu^3 G(nu) dnu,
    K_Q,U = T_ref * integral R(nu) nu^3 N_Q,U(nu) dnu
                    / integral R(nu) nu^3 G(nu) dnu.

Here G=T_ref*d n_ref/dT. The common factor 2h/c^2 from spectral intensity cancels. The artificial frequency scale 1e11 Hz appears cubed in both numerator and denominator and also cancels. The ratio is dimensionless, multiplication by T_ref produces kelvin, and 1e6 produces microkelvin. Integrating in wavenumber would give the same ratio after the constant Jacobian; the code integrates in frequency.

The stable I numerator uses a per-node difference plus (M0_I-1)*n_ref. Algebraically this is exactly integral N_I - integral n_ref, so the gray amplitude is retained. Q/U have no unpolarized background subtraction. The common response on all I/Q/U is an explicitly declared approximation; it does not supply detector-specific polarization mismatch, leakage, beam, component separation or noise.

For the independent native moments, the code applies

    K = k0*(M0-[1,0,0]) + T_ref*M1 + k2*M2,
    k0 = T_ref*<n_ref>/<G>,  k2 = T_ref*<D^2 n_ref>/(2<G>),

where <f>=integral R nu^3 f dnu. All k coefficients have units of kelvin. The harmonic projector leaves these units unchanged. The script correctly records this as a second-order log-temperature approximation with no supplied third-order remainder; finite M0/M1/M2 alone cannot furnish that missing bound. Applying an authentic bandpass does not cure a moment truncation or mixture-grid error.

A separate local test used a two-temperature polarized mixture with M0_I not equal to one and a signed response, integrating the reference with adaptive quadrature in GHz and the implementation with its cm^-1 input/Hz trapezoidal rule. The largest I/Q/U discrepancy was 1.71e-16 K and the largest relative discrepancy 8.44e-14. The local reviewed kernel was shown byte-identical to the final remote kernel after the exact two-import replacement. This verifies the implemented unit conversion and algebra for that finite test, not the convergence of the production mixture.

Final source identities:

- `scripts/r150/bandpass.py`: `aa8d860d48a714ee893926d73197a286bba7393de5f2ddbcc1952e7c5db53397`.
- `scripts/r150/apply_bandpasses.py`: `6aa026c877839267cebd2f281abaf1592bedd9a2fd8928ed744720be47a41c36`.
- `C8_BANDPASS_TEST.txt`: actual 6 passed in 0.76 s, read by this reviewer; the entire authored suite was not rerun by the reviewer.

The actual full bandpass application was still running when this source/unit review was closed. This addendum therefore does not claim all 30 moment jobs and five mixture jobs had completed. Its defining formulas, output units and approximation labels were inspected directly.

## Closeout decision

Proceed with the authorized report and preservation of the bounded results. Keep the measured time/angular/table differences, explicit unresolved VIIh y_log source responses, mixture grid spread, and unquantified native-moment expansion remainder alongside the numbers. No new producer change, extra native campaign or new review loop is requested by this addendum.
