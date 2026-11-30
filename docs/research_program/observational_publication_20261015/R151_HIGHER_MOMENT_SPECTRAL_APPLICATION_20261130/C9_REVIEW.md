# R151 independent scientific and code review

## Scope and present disposition

This is one independent, risk-targeted review of the R151 cold elastic Thomson extension, conducted in a fresh reviewer context. The reviewer did not edit production code, run a native campaign, repeat the test suite, push a commit, change producer sources, or delegate another review. Only this report and its JSON companion are reviewer-owned outputs.

**Final disposition: the one bounded review and its actual-result addendum are complete; no confirmed blocking implementation or claim defect was found in the inspected snapshot.** The completed numerical study contains real stored-moment realizability failures, described below. This disposition does not certify a positive Planck mixture, an absolute spectral error, full source-response angular convergence, or an observational likelihood. Historical or original 60-node acceptance states are outside the reviewer's mutation authority; their preservation is the canonical writer's independently recorded obligation.

The main snapshot was read at repository HEAD `9f4764e6468d2df978ca90544afc2745cddb6aa2`. The code SHA-256 values, rather than that moving stage HEAD, define the exact reviewed surfaces in `REVIEW.json`. The eleven primary local copies were individually matched to the corresponding remote canonical files. The delivery helpers were initially inspected statically. The final addendum also inspected the two new result-analysis helpers and their directly invoked aggregate routines, matched their canonical hashes, and read the actual portable-reanalysis receipt. Archive/restore/cleanup execution is not claimed by this review.

## Findings

There are no confirmed blocking implementation or claim findings within the explicitly declared conditional-analysis scope, and no proposed change to the production binary. No counterexample to the stated exact translation law, lower-triangular cold collision hierarchy, centered reconstruction coefficients, or conditional support-free order-two inequality was found. The actual numerical inconsistency witnesses are scientific restrictions on further claims, not hidden implementation successes; the addendum records them separately.

The following are claim boundaries and observations, not fabricated defects or reasons to restart the campaign.

### O1. Lower subsystem independence does not imply universal bitwise equality of two discretizations

In `native/lie_hierarchy.rs::stream_log_moments`, the source is `A0 M_k + k R M_(k-1)` and the RHS never reads a higher moment. The substep estimate, however, changes from `lmax+6` for three moments to `lmax+10` for seven moments. If the two estimates cross a `ceil(bound/0.5)` boundary, the old and new RK4 step counts differ. Thus the structural triangularity is exact, but universal byte equality of old and new time discretizations is not a theorem.

The existing code and documentation already distinguish this point. The nine-carrier test checks a particular finite witness; campaign `lower_comparison` retains C1's `rtol=2e-12`, `atol=3e-15` and records per-column absolute errors and exact equality separately. `campaign.run_one` treats a failed C1 comparator as a failure after preserving the computed artifacts. This observation requires no tolerance change and no additional native run. Actual matched-job parity belongs to the result addendum.

### O2. Native positive-measure remainder certification remains conditional

`support_free_second_order_bound` implements the explicitly stated theorem for an actual positive semidefinite coherency-valued measure with finite M6 and B3. Its bound follows from the global Planck-derivative envelope, Cauchy–Schwarz, and the positive-measure Hölder inequality. The implementation rejects negative centered C6 and retains signed moments elsewhere. A nonnegative finite Hankel spectrum alone would not establish joint consistency with the independent B3/B4 inputs; the documentation does not claim otherwise.

The current native application records full signed 8-by-8 screen Hankel eigenvalues in raw, centered, and positive-congruence-scaled forms, along with C2/C4/C6 signs. Its numerical spectra are finite Taylor reconstructions. It does not automatically apply the positive-measure theorem to the native moment arrays. The final aggregate resolves R8's phrase “Store conditional bound plus necessary PSD diagnostics” explicitly: `conditional_bound_application.status=not_applied`, with the unestablished positive-matrix-measure premise given as the reason. This closes the report-contract clarification sent to the parent; it is not a physical formula defect.

The first VIh endpoint was initially available only through a parent-supplied summary. The final addendum directly inspected the actual aggregate and exact-witness report: 29 of 33 stored tuples have a selected exact negative witness. A small centered order-six minus order-four difference or a small B3/B4 closure residual cannot replace the missing positive-measure premise or certify the angular/time error.

### O3. FIRAS is a nominal-frequency descriptive curve

`firas.py::diagnose_monopole` evaluates the model at the 43 nominal frequencies and compares the supplied intensity residual column. It retains the release reference at 2.725 K and separately adds the exact blackbody difference from the model's declared reference. The units and the sign of that reference conversion are consistent. The full FIRAS spectral response and covariance are not supplied by this file. This is not a response-convolved prediction or a likelihood, and the routine does not produce a significance, p-value, or detection claim. The parent was advised to retain “nominal frequency” in final scope wording.

### O4. Scale-normalized Hankel eigenvalues need their unscaled context

`analyze.screen_hankel_diagnostics` applies a positive diagonal congruence and preserves signs. Its eigenvalue magnitudes depend on the chosen width scale. Near FLRW, that scale can be set by tiny roundoff moments; a dimensionless scaled eigenvalue alone is therefore not a physical defect amplitude. Raw/centered spectra, the actual scale, signed central moments, and resolution changes are retained, so the output supports a properly conditioned interpretation. No clipping, PSD repair, or extra acceptance criterion is recommended.

## Mathematical and implementation checks performed by inspection

- The definition is a transverse real symmetric coherency measure with trace I and an unpolarized unit screen P/2; native propagation direction and outward observer direction have opposite signs. The application uses the established outward meridian Stokes convention consistently.
- The finite map `M'_k = J sum_j binom(k,j) delta^(k-j) M_j J^T` is implemented for all seven logarithmic moments. B3/B4 remain independent exponential carriers, with D^3/D^4 boost factors. Inverse collision-frame M1/M2 explicitly retain their former subtractive operation order. No higher carrier is replaced by a low-order closure.
- Rest-frame collision uses the same 6-by-6 matrix with nine independent RHS columns. The existing collision scheme, gain-map construction, and recorded background/source schedule are retained. This is the stated cold, frequency-independent model; it adds neither thermal Compton redistribution nor a new coupled REI history.
- Harmonic streaming generalizes the former triplet loop with coefficient k multiplying the preceding moment. The existing finite-band projection and time integrator remain numerical approximations, and neither is silently called realizability preserving.
- Exact recentering uses one scalar intensity center shared by I, Q, and U. `spectral_residual_orders` includes C1_Q/U and gray M0; it does not force all first central moments to zero or normalize M0 to one.
- The Eulerian/Stirling derivative coefficients and the Bernoulli branch implement `D=-x d/dx`. The stable background subtraction has the correct sign for both positive and negative log-temperature shifts. Shared derivative-prefix evaluation changes reuse, not the finite-series coefficients.
- The conditional remainder derivation is valid under its stated positivity/integrability assumptions. The finite-support result requires support independently of finite moments. Neither finite-order differences nor B3/B4 residuals are treated as a rigorous Planck-spectrum error bound.
- HFI integration uses the complete signed response, the frequency-cubed occupation prefactor, and the same linear thermodynamic calibration on I/Q/U. Its zero-frequency complete-integrand limit is handled before occupation evaluation. The reference temperature is checked against `T_emit exp(-eta_end)`.
- The harmonic path retains signed all-m coefficients through ell=8; the coarse ray path does not infer these coefficients. Ray statistics normalize weights by their sum, while harmonic projection retains native solid angles, as declared.
- The source/plan/native identities are checked before and after attempts. Prior comparators require matched discrete/physical parameters, and changed spectral grids receive geometry-only parity. Failed attempts and their outputs are retained. Current result reuse requires byte identities of the portable artifacts and code.
- `reanalyse.py` uses stored native moments and does not run a native executable; its receipt records exact array comparisons instead of assuming identical bytes across regenerated NPZ containers. `closeout.py` restricts cleanup to the owned R151 run tree, rejects symlinks and unknown root entries, holds the campaign lock, verifies archive member bytes by readback, and rechecks the run inventory before deletion. These two helpers received static inspection only; successful replay/archive/restore/cleanup must be established by their later execution receipts.

## Existing evidence inspected, without rerunning it

The build receipt identifies the original BASS commit `75655a24540323b3668d3c2998d3de440ea37118`, its crate tree `ff9d52b6bd872780506cc3271b415e563e8bfa62`, the complete four-file patch, the locked release compiler commands, and a nine-test exit-zero result. The preserved failed boost-test contract and its operation-scaled repair were read. The repair changes a test comparison for higher-order cancellation and retains the old low-carrier criterion; the production executable SHA-256 is unchanged across the two build attempts: `dffa910a99a79ea0dd2d584b8fa95ea27b11969c00e3a9fdd658c084e9701751`.

The mathematical derivation, kernel implementation, application tests, native patch/tests, plan/runner/importer, and R3/R8/R9/R10/C1 contracts were read. The reviewer did not rerun Python or Rust suites or regenerate native science output. Existing numerical receipts are evidence of their recorded runs, not new reviewer executions.

## One bounded actual-result addendum — completed

The final addendum read the actual `C8_AGGREGATE/AGGREGATE.json` and its report, `C8_PAIRED_ORDER/PAIRED_ORDER.json` and its report, `C8_REALIZABILITY/REALIZABILITY_WITNESSES.json` and its report, all 33 selected run-receipt execution/parity summaries, `C9_REANALYSIS.json`, and the actual kernel benchmark. The reviewer computed file hashes and extracted the reported data; no new test suite, native job, exact-witness campaign, or other scientific run was started. The two new helpers were read once within this addendum. There is no further review loop requested.

### Result identities and native completion

| Actual artifact | SHA-256 |
|---|---|
| `C8_AGGREGATE/AGGREGATE.json` | `60072b1046669ca2fd3fd6bd0347d08f8b2e8127c95e28be3c59ff1efde78c4c` |
| `C8_PAIRED_ORDER/PAIRED_ORDER.json` | `7acbede552579e47a6ba9dc3694680d03347379c2c5c5d7d9f75a05d15e2a818` |
| `C8_REALIZABILITY/REALIZABILITY_WITNESSES.json` | `35dc40d18ddac827035bf7eca51ec46322b145e7246fc030cbf56df6aef1f7f8` |
| `C9_REANALYSIS.json` | `1e1f316cf98dedf941a0b261c7e65c245945de3b3f48e06bc5df292692a9968d` |

The aggregate contains 33 planned and 33 completed jobs, zero missing jobs, and the plan SHA `9fa74606157c74f8e67f1f95cb412297da7957ec7ae451ef528010997099bfbf`. Every selected run is `attempt_0000`, status `completed`, exit code zero, with exactly one recorded attempt. Seventeen matched jobs have full 121-column comparisons and four changed-spectral-grid/route jobs have geometry-only 23-column comparisons. All 21 available comparisons are bitwise equal. The other twelve jobs explicitly have no prior comparator; they are not counted as parity successes. Thus O1 is resolved for the actual matched campaign without turning this measured equality into a general discretization theorem.

The FLRW HFI217 centered-order-six ell2–8 RMS is approximately `(1.9501e-9, 2.3507e-9, 3.61106e-11)` microkelvin for T/E/B. The control is reported absolutely, without division by an expected zero signal.

### New helper inspection

`paired_order.py::analyze_paired_orders` forms `s_K = alm(first,K) - alm(second,K)` before calling `compare_response_orders`. The latter forms signed `s6-s4`, `s4-s2`, and centered6-minus-raw6 arrays before taking the ell2–8 component norms. Its denominator is explicitly the same-representation paired s6. The actual result contains 20 verified input jobs and all 16 requested paired responses. The preserved independent complex-phase fixture has ratios `(2, null, 2)`, while subtracting the original RMS magnitudes would have yielded zero. The exact-zero E denominator stays null. No defect was found in the subtraction order, unit conversion, reference choice, or actual pairing population.

`realizability.py::shifted_polynomial`, `polynomial_value`, `even_witness`, and `hankel_witness` implement the necessary quadratic-form condition on the original full Cartesian raw moments. The floating eigensolver selects a candidate only. The basis and eigenvector floats are converted to exact rational coefficients; expanding `((u-a)/width)^i` into raw-u powers and evaluating `sum c_i^T M_(i+j)c_j` uses exact Fraction arithmetic. The proof does not require exact numerical orthogonality of the chosen basis. The four bounded selectors are not an exhaustive positivity search. No defect was found in this construction or its stated conclusion.

The actual positive dyadic fixture has floating candidate eigenvalue `-9.221913883796661e-17` but exact positive quadratic value `4.1671251226763075711741550869797864833758137614259e-32`. Its deliberately damaged fourth moment produces the exact negative value `-2^-100`. These are the canonical preserved self-check values; the reviewer did not rerun that self-check.

### SCI-1. Actual stored-moment inconsistency is established for 29 jobs

This is a **confirmed numerical/scientific restriction**, not a newly discovered code defect. For a PSD matrix measure, every degree-three real vector polynomial must give a nonnegative quadratic functional. The exact report finds a negative selected functional in 29 of 33 stored tuples. Representative witnesses from the actual report are:

| Actual job | Selected ray | Exact unscaled quadratic value | Consequence for this stored tuple |
|---|---:|---:|---|
| VIh actual/he30, 2048, l12/spec12 | 241 | `-5.3061823112706487671e-8` | Incompatible with a matching PSD measure |
| VIh actual/he30, 4096, l16/spec20 | 260 | `-1.5872352287855128365e-12` | Incompatible despite positive sampled even intensity moments |
| VIIh actual/he30, 8192, l16/spec16 | 345 | `-1.5458584895150458091e-25` | A tiny but exact negative functional of the stored inputs |
| FLRW actual/he30, 2048, l12/spec12 | 0 | `+8.1189654917918953100e-32` | Floating negative candidate is not confirmed by this exact witness |
| VIIh actual/he30, 4096, l16/spec20 | 257 | `+3.2610683531110746111e-25` | Floating negative candidate is not confirmed by this exact witness |

The complete rational numerators/denominators, raw-float hex values, polynomial coefficients, selected ray indices, and native input hashes are retained in the actual witness artifact. A negative exact value concerns the finite stored tuple; it does not prove that the continuum physical solution lacks a positive measure, nor supply the continuum numerical error. Conversely, a nonnegative selected value does not establish positive-measure existence. No selected negative witness is found for FLRW, the two coarse ray models, or VIIh spec20. Those four cases remain unqualified, rather than being admitted as PSD solutions.

The unscaled VIh defect changes markedly across angular representations: its selected exact witness is about `-5.30e-8` at l12, `-3.73e-10` at l16, and `-1.59e-12` at spectral l20 with the background held at l16 for the last comparison. These are measured representation changes, not a proved continuum extrapolation. The positive coarse-ray candidates are separate finite-model observations and do not certify harmonic-solver accuracy. All actual conditional spectral bounds remain `not_applied`.

### SCI-2. Paired source sensitivities are resolved as measured finite-model contrasts

The report correctly keeps whole-field time/order changes separate from changes of the paired source response itself. For centered order six, common HFI217, ell2–8, 8192 steps, and background/spectral l16, the actual T-component results are:

| Geometry | Intervention | Paired T RMS [microkelvin] | Relative 8192-minus-4096 paired change | Relative paired centered6-minus4 change |
|---|---|---:|---:|---:|
| VIh | REC actual minus raw | `0.00100600787` | `8.51539e-5` | `2.52538e-7` |
| VIh | REI increment | `0.00250141022` | `1.04004e-5` | `2.13369e-7` |
| VIh | he25 minus he30 | `10.5392793` | `2.33166e-5` | `3.00678e-7` |
| VIh | he35 minus he30 | `9.62862141` | `2.12013e-5` | `1.08831e-7` |
| VIIh | REC actual minus raw | `0.000207481114` | `1.81810e-5` | `4.60656e-12` |
| VIIh | REI increment | `0.0000218027710` | `1.41662e-5` | `4.38373e-11` |
| VIIh | he25 minus he30 | `0.0313926900` | `1.39729e-5` | `3.04458e-14` |
| VIIh | he35 minus he30 | `0.0325244729` | `1.30125e-5` | `2.93863e-14` |

All signed coefficients and the T/E/B component metrics are retained in the machine-readable results. These observations support finite-model time and moment-order sensitivity statements. They do not establish matching digits of physical accuracy; in particular the very small VIIh order ratios cannot be treated as high-precision continuum certificates. The spectral-l20 comparison is an actual/he30 baseline comparison, not the missing complete paired source-response angular study. That remaining scope is correctly left unresolved. The final reports do not turn these deterministic contrasts into a detection, a likelihood, or a newly self-consistent REI history.

### Portable replay and kernel performance

The actual `C9_REANALYSIS.json` records a replay of the VIh 2048/l12 native-moment artifact. Both the observable and FIRAS NPZ products have matching keys and all arrays exactly equal to the published analysis, with zero native runs and no native build required. This confirms the specific portable reanalysis path inspected here, not all future environments or every job.

The actual 450-ray, 64-frequency, order2/4/6 benchmark has all outputs bitwise equal and reports median separate/shared times `0.056580186006613076 / 0.02562401001341641` seconds, ratio `2.2080925654098795`. Its stated exclusions are native physics, I/O, initial warmup, and bandpass integration. The speed claim is confined to this reconstruction-kernel comparison, with no end-to-end performance claim.

### Closure

The new helper code and actual final claims respect the required distinction between established moment structure, verified code behavior, measured finite-model sensitivity, exact inconsistency of stored tuples, and unresolved continuum/observational qualification. O2's unavailable-bound reporting obligation is closed by the actual aggregate. No additional production change, tolerance relaxation, clipping, broad retest, native rerun, or another independent review is requested. The declared conditional-analysis deliverable can proceed to C9 incorporation and C10 delivery while the explicit positive-measure, source-angular, thermal, and observational limitations remain in force.
