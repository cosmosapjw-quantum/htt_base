# S03 Window-Integrated Regular Optics, Pantheon+ CID-Disjoint Holdouts & 3D Field Scale Separation

## 1. S03 Window-Integrated Regular Optical Kernel `K_L(z)`

Across `z ∈ [0.01, 0.10]`, the R155 regular homogeneous distance kernel `|K_L(z)|` lies strictly within `[1.000718, 1.002413]` (minimum at `z = 0.010`, maximum at `z = 0.063`). Under **any** nonnegative redshift weighting over `[0.01, 0.10]`, window integration shifts `|K_L|` from its window-centre evaluation by at most `0.1687%` (and across the three tested densities and bandwidths `0.008, 0.012, 0.016`, by at most `0.0445%`).

- Worst-case EDD P1 baseline minimum score (95% flat tensor prior): `656.98` → `656.86`.
- Worst-case EDD P1 FP-excluded minimum score: `191.83` → `191.83`.

## 2. Pantheon+ CID-Disjoint Held-Out Model Competition (`H04/H05`, `PHY-07`)

Exact Schur-complement Gaussian conditional log predictive density on Pantheon+ (`411` rows, `349` distinct CIDs, full `STAT+SYS` covariance). Shared cross-shell CIDs (`[]`) are removed from the shell split so every train/test pair is 100% CID-disjoint. The dimensionless released-flow amplitude in `M2_released_flow` and `M5_flow_plus_const_stf2` uses prior width `max(1.0, σ_phys)` (`O(1)` around unit flow calibration), so `M2_released_flow` is identical across the `0.10` and `0.50 mag` sweeps.

### Prior Width `σ_phys = 0.10 mag` (`Δ log p_pred` vs `M0_isotropy_survey_zp`)

| Model | Params | Inner→Outer `Δ log p` | North→South `Δ log p` | South→North `Δ log p` | 5-Fold CID CV `Δ log p` | CV5 Mean `χ²/dof` |
|---|---:|---:|---:|---:|---:|---:|
| `M0_isotropy_survey_zp` | 16 | +0.000 | +0.000 | +0.000 | +0.000 | 0.9226 |
| `M1_kinematic_dipole` | 19 | +0.762 | +1.174 | -0.490 | +1.908 | 0.9046 |
| `M2_released_flow` | 17 | -0.023 | -0.245 | -0.552 | -0.630 | 0.9230 |
| `M3_const_stf2` | 21 | -0.927 | -2.435 | -3.500 | -2.199 | 0.9194 |
| `M4_radial_stf2_phy07` | 26 | -4.621 | -4.173 | -7.285 | -5.901 | 0.9248 |
| `M5_flow_plus_const_stf2` | 22 | -0.864 | -2.709 | -4.019 | -2.863 | 0.9199 |
| `M6_vgrad_400mpch` | 21 | -0.651 | -2.151 | -3.144 | -2.070 | 0.9189 |

### Prior Width `σ_phys = 0.50 mag` (`Δ log p_pred` vs `M0_isotropy_survey_zp`)

| Model | Params | Inner→Outer `Δ log p` | North→South `Δ log p` | South→North `Δ log p` | 5-Fold CID CV `Δ log p` | CV5 Mean `χ²/dof` |
|---|---:|---:|---:|---:|---:|---:|
| `M0_isotropy_survey_zp` | 16 | +0.000 | +0.000 | +0.000 | +0.000 | 0.9226 |
| `M1_kinematic_dipole` | 19 | +0.770 | +1.169 | -0.805 | +1.852 | 0.9048 |
| `M2_released_flow` | 17 | -0.023 | -0.245 | -0.552 | -0.630 | 0.9230 |
| `M3_const_stf2` | 21 | -1.020 | -2.601 | -4.959 | -2.532 | 0.9201 |
| `M4_radial_stf2_phy07` | 26 | -6.737 | -4.633 | -9.915 | -6.884 | 0.9267 |
| `M5_flow_plus_const_stf2` | 22 | -0.951 | -2.878 | -5.499 | -3.213 | 0.9207 |
| `M6_vgrad_400mpch` | 21 | -0.730 | -2.333 | -4.836 | -2.461 | 0.9197 |

## 3. 3D Velocity Reconstruction Shell Scale Separation (`CF4++`, `2MPP`, `2MRS`)

| Shell `r` (`h⁻¹ Mpc`) | `CF4++` `l=1,2` Var Frac | `2MPP` `l=1,2` Var Frac | `2MRS` `l=1,2` Var Frac | `Corr(CF4++, 2MPP)` `l=1,2` / `l=3..16` | `RMS Ratio(CF4++/2MPP)` `l=1,2` / `l=3..16` |
|---:|---:|---:|---:|---:|---:|
| 30 | 0.894 | 0.817 | 0.891 | +0.834 / -0.140 | 1.148 / 0.832 |
| 60 | 0.612 | 0.655 | 0.818 | +0.830 / +0.641 | 1.461 / 1.611 |
| 100 | 0.541 | 0.560 | 0.707 | +0.773 / +0.467 | 2.276 / 2.427 |
| 140 | 0.643 | 0.603 | 0.657 | +0.006 / +0.537 | 3.027 / 2.935 |
| 180 | 0.805 | 0.263 | 0.376 | -0.429 / +0.597 | 10.581 / 3.364 |

## Physical Scope

- Window integration of `K_L(z)` changes the regular-mode anchor envelope by `< 0.17%`, leaving the P1 regular-sector exceedance unchanged.
- Out-of-sample CID-disjoint Pantheon+ predictive likelihoods provide no positive evidence for constant or radially varying (`PHY-07`) distance quadrupoles over the isotropic survey-offset baseline.
- Across 3D velocity reconstructions, large-angle (`l = 1, 2`) coherence and amplitude ratios diverge systematically from small-scale (`l >= 3`) modes with radius, consistent with scale-dependent smoothing/Wiener suppression rather than a single global multiplicative scale factor.
