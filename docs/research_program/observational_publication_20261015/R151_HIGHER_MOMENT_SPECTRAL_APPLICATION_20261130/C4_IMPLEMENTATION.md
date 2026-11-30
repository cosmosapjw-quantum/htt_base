# R151 native consumer implementation

Canonical integration files are `build.py`, `native_patch.py`,
`native/higher_moments.patch`, and `native/PATCH_IDENTITIES.json`.
`generate_patch.py`, source snapshots, and the standalone test-source template
are development aids; the checked unified patch contains the complete runnable
source delta and its nine Rust tests.

The build driver exports the pinned BASS/REC/REI crates using the preserved R148
producer lock, verifies extra Type-II source trees and twelve REI includes,
reuses the exact R120 Cargo dependency overlay, and applies a four-file consumer
patch. It never runs checkout/pull/reset in a producer repository and never
modifies its working files. A complete source inventory is checked after the
build and tests. Output is restricted to the authorized R151 native_build root.

## Carrier and output contract

`CARRIERS = [B3, B4, M0, M1, M2, M3, M4, M5, M6]`.
M0..M6 are raw moments of `log(T/T_emit)+eta`; initial M1..M6 vanish.
Full normal/observer fields retain `e_x,e_y,e_z,weight` and all existing scalar
diagnostics. They append the six symmetric components `M3_xx`, `M3_yy`,
`M3_zz`, `M3_xy`, `M3_xz`, `M3_yz`, and the corresponding M4/M5/M6 columns.
`spectral_modes.tsv` likewise contains all nine carrier names.
`run.txt` adds `log_moment_order=6` and `spectral_consumer=htt_r151_m6` when
spectral replay is selected. Existing route, grid, frame and endpoint metadata
are unchanged.

`spectral_normal.tsv`, `spectral_observer.tsv`, `spectral_history.tsv` and
`spectral_modes.tsv` keep their original names. Scalar `mean_log_t`, `variance`,
`y_m`, primary minima, and the degree-one 4-by-4 log Gram diagnostic keep their
old definitions. The high-order block-Hankel diagnostic is performed by the
separate Python analysis; the native scalar check is not relabelled as a
sixth-order positivity certificate.

## Numerical choices

- The original degree-zero/one/two shift arithmetic is retained. Inverse-frame
  M1/M2 preserve the exact original subtractive expression.
- Degrees3..6 use the finite binomial recurrence, accumulating the original
  highest degree followed by successive shift powers. This produces actual
  transported higher moments, not a closure reconstructed from low moments.
- Each rest-frame implicit collision uses the original six-by-six matrix and
  nine independent RHS. Existing SDIRK2 increments and normalization are kept.
- Streaming generalizes the existing triangular RK4 method. Original triplet
  wrappers remain available. For N moments the substep scale is
  `lmax + max(N+3,6)`; N=3 is unchanged. The N=7 scale accounts for larger
  triangular coefficients. This is a computational step-selection control,
  not a claimed rigorous continuum error bound.
- No higher-moment feedback enters the background, recoil, chemistry, primary
  photons, neutrinos or observer choice. Native production/CLI source changes
  outside the independent spectral replay and its output metadata are absent.

## Targeted tests

Nine Rust tests cover exact shifted atoms, direct finite-mixture comparison,
finite boost/inverse for all carriers, zero-depth collision identity,
isotropic atom equilibrium under rest Thomson collision, independence of lower
collision moments from changed higher inputs, triplet/seven-moment streaming
parity, FLRW zero distortion in both harmonic and ray routes, and retention of
signed odd moments. The build receipt, rather than this document, records
whether those tests actually executed and their exit status.

## Execution

Fresh build:

```bash
python3 -m scripts.r151.build
```

The configured compiler commands use `cargo build/test --offline --locked
--release`, two Cargo jobs, two Rayon threads, and single-thread BLAS. Build and
test stdout/stderr are preserved separately per attempt. `--resume` verifies
the complete prepared source inventory before rerunning. A diagnosed patch
repair additionally requires `--replace-patch`; the preceding preparation
receipt and failed command logs are retained. This flag applies only to the
new owned extraction and does not authorize arbitrary source edits.

Native binary:
`/home/cosmosapjw/htt-r151-analysis/native_build/binaries/homogeneous_sky_m6`.
The unchanged reference executable remains in the R148 scratch location.
Scientific jobs and R150 same-input parity belong to the parent's bounded
campaign. No native campaign has been launched by this implementation task.
