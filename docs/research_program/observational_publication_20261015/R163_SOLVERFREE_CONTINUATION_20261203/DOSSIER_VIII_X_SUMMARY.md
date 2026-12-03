# Dossier Volumes VIII, IX, and X Standalone Mathematical Verification

Executed all `16` standalone verification scripts across Volumes VIII, IX, and X under `taskset -c 0-7` (`max_workers = 8`, `PYTHONDONTWRITEBYTECODE = 1`): `16/16` passed in `80.11s` wall time.

| Volume | Script | Status | Wall (s) | Final Summary Line |
|---|---|---|---:|---|
| VIII | `volume_VIII_checks/check_boost.py` | **PASS** | 1.31 | `l=5 -> l'=6: ratio (xi.grad Y)/(phi Y) = -5.000000+0.000000j  expected -5` |
| VIII | `volume_VIII_checks/check_tilt.py` | **PASS** | 1.04 | `\|dbeta\|=4.15e-04  max\|exact-pred\| = 5.607e-06   max\|pred\| = 6.390e-03` |
| IX | `volume_IX_checks/check_onf_identities.py` | **PASS** | 12.04 | `photon  V = -sig e+(sig:ee)e - a+(a.e)e - e x n e - ud+(ud.e)e -Omega x e : 3.85e-18` |
| IX | `volume_IX_checks/fit_onf_evolution.py` | **PASS** | 80.11 | `   max residual: 2.77e-27  (lhs scale 0.0209 )` |
| IX | `volume_IX_checks/check_generic_evolution.py` | **PASS** | 1.89 | `     best signs s1, s2 = 1 1  residual: 1.32e-27  (scale 0.0164 )` |
| IX | `volume_IX_checks/check_spatial_jacobi.py` | **PASS** | 4.95 | `screen transport d b = g x b (b^0 removed mod k) : 3.73e-41` |
| IX | `volume_IX_checks/check_screen_rotation.py` | **PASS** | 0.12 | `screen rotation omega_s = -Omega.e + n:ee - tr(n)/2 : 5.02e-42` |
| IX | `volume_IX_checks/check_pstf_hierarchy.py` | **PASS** | 0.71 | `n l-1      max relative mismatch 3.64e-15` |
| IX | `volume_IX_checks/check_factor_sparsity.py` | **PASS** | 3.01 | `central-difference JVP, s =   1e+03: relative error 2.3e-13` |
| X | `volume_X_checks/check_rkte_moment_transport.py` | **PASS** | 0.26 | `C1 PASS` |
| X | `volume_X_checks/check_spin_weighted_recoupling.py` | **PASS** | 7.08 | `C2 PASS` |
| X | `volume_X_checks/check_observer_boost.py` | **PASS** | 0.16 | `C3 PASS` |
| X | `volume_X_checks/check_positive_filters.py` | **PASS** | 0.95 | `C4 PASS` |
| X | `volume_X_checks/check_semidirect_bandwidth.py` | **PASS** | 6.30 | `C5 PASS` |
| X | `volume_X_checks/check_su2_sky_projection.py` | **PASS** | 4.16 | `C6 PASS` |
| X | `volume_X_checks/check_ix_block_spectrum.py` | **PASS** | 1.42 | `C7 PASS` |

## Physical Scope

- Confirms every finite-rank identity, observer-boost rank-mixing law, positivity-preserving SO(3) filter, class-B semidirect bandwidth rate (`π/(2|a|)`) and Schur taper positivity, and Bianchi IX single-rank sky projection / `6j` banded covariance / Berezin–Lieb spectral bracket in Volumes VIII–X.
- These are standalone mathematical and observation-operator verifications; live BASS solver runs and observational Bianchi family identification remain out of scope.
