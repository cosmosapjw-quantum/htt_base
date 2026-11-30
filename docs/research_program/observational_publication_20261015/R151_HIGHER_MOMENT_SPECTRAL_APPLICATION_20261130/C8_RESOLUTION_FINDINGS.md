# R151 bounded resolution findings

Observed: 2026-11-30T04:26:48.761982+00:00. All 10 resolution jobs and 3 main controls completed with exit 0. Each consumed ANALYSIS.json, PARITY.json and OBSERVABLES.npz checksum matches the corresponding RUN.json receipt. PLAN SHA256: `9fa74606157c74f8e67f1f95cb412297da7957ec7ae451ef528010997099bfbf`.

## Recorded numerical results

C4-/C6- are counts of negative centered intensity moments. H is the full 8×8 block Hankel, not only the scalar intensity Hankel. B4 residual is the stored centered order-six relative joint RMS. All parity checks are exact array equality.

| Geometry | Steps | Background/spectral ℓ | Route | Rays | C4-/C6- | min H centered | min H scaled | Negative H centered/scaled | B4 residual | Parity |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| VIh | 2048 | 12/12 | harmonic | 450 | 18/184 | -5.30618e-8 | -1.13035e+1 | 380/380 | 1.12456e-8 | full (121) |
| VIh | 4096 | 12/12 | harmonic | 450 | 18/184 | -5.30273e-8 | -1.13017e+1 | 380/380 | 1.12384e-8 | full (121) |
| VIh | 4096 | 16/16 | harmonic | 722 | 0/43 | -3.72604e-10 | -1.45726e+1 | 284/284 | 1.03231e-9 | full (121) |
| VIh | 8192 | 16/16 | harmonic | 722 | 0/43 | -3.72533e-10 | -1.45713e+1 | 284/284 | 1.03213e-9 | full (121) |
| VIh | 4096 | 16/20 | harmonic | 1058 | 0/0 | -1.58724e-12 | -3.28600e-4 | 8/8 | 9.88324e-10 | geometry_only (23) |
| VIh | 2048 | 12/4×8 | rays | 32 | 0/0 | 1.10886e-11 | 3.89968e-4 | 0/0 | 7.63543e-10 | geometry_only (23) |
| VIIh | 2048 | 12/12 | harmonic | 450 | 7/66 | -4.87160e-18 | -1.12003e+1 | 219/219 | 5.26344e-15 | full (121) |
| VIIh | 4096 | 12/12 | harmonic | 450 | 7/66 | -4.87692e-18 | -1.12546e+1 | 220/220 | 6.74642e-15 | full (121) |
| VIIh | 4096 | 16/16 | harmonic | 722 | 0/0 | -1.54569e-25 | -1.24805e+0 | 81/81 | 5.84196e-15 | full (121) |
| VIIh | 8192 | 16/16 | harmonic | 722 | 0/0 | -1.54586e-25 | -1.24935e+0 | 81/81 | 7.45135e-15 | full (121) |
| VIIh | 4096 | 16/20 | harmonic | 1058 | 0/0 | -8.90573e-25 | 3.30472e-3 | 1/0 | 7.46629e-15 | geometry_only (23) |
| VIIh | 2048 | 12/4×8 | rays | 32 | 0/0 | 1.26363e-26 | 7.94589e-3 | 0/0 | 7.52705e-15 | geometry_only (23) |
| FLRW | 2048 | 12/12 | harmonic | 450 | 0/0 | -1.38778e-16 | 4.09103e-4 | 450/0 | 2.55305e-16 | full (121) |

## Controlled comparisons

- Time refinement at fixed angular settings preserves the observed negative-moment structure. It does not remove the VIh l12/l16 or VIIh l12 defects.
- Changing 4096/l12/spec12 to 4096/l16/spec16 changes both the background and spectral angular hierarchies. Its improvement cannot be attributed solely to spectral replay.
- At fixed VIh background l16 and 4096 steps, spec16→spec20 removes the 43 negative C6 samples and improves the most negative centered Hankel eigenvalue by about 235×. Eight full block-Hankel minima remain negative. The centered order-six B4 residual changes only from 1.03231e-9 to 9.88324e-10.
- At fixed VIIh background l16 and 4096 steps, spec20 has no negative scalar even moments, positive raw Hankel minimum (+5.38788e-27), and positive scaled minimum (+3.30472e-3). The unscaled centered eigensolve alone gives one negative ray (−8.90573e-25). This sign discrepancy is a specific target for the separate exact input-polynomial witness.
- The 4×8 ray routes have positive reported block-Hankel minima at the 32 sampled directions. Their C2/C4/C6 weighted means differ from the same-step harmonic controls by −0.454%/−1.766%/−6.762% (VIh) and −0.162%/−3.645%/−12.871% (VIIh). These are coarse quadrature statistics; no pointwise field differences or artificial harmonic maps were constructed.

## Interpretation limits

Small total Mellin residuals do not establish accuracy or positivity of every high moment. In particular, the very small VIIh C4/C6 values have their own scales: the main-harmonic negative values exceed a conservative postprocessing recentering roundoff scale by many orders of magnitude. That comparison does not bound native transport error. Conversely, FLRW and VIIh spec20 demonstrate that a negative unscaled Hankel eigensolver output alone can conflict with the scaled calculation.

Positive congruence preserves inertia in exact arithmetic, while eigenvalue magnitudes from different scales are not directly comparable. Exact input-polynomial witnesses should decide robust negative-sign attribution. Finite sampled PSD, nonnegative even moments and successful lower-carrier parity remain distinct checks; none is a certificate of the physical continuum spectrum or a globally positive spectral measure.

The accompanying JSON preserves the exact per-job values, controlled-comparison definitions, parity summaries and consumed artifact identities. This task launched no native jobs and made no remote mutations.

