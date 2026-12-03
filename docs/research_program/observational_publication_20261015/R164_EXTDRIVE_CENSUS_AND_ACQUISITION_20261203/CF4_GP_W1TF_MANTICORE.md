# Grouped (`CF4gp_64`) vs Ungrouped (`CF4_64/128`) HMC Velocity Cubes, CF4 W1-TF/2MRS Frame & Dipole Fit, and 48-Cluster Manticore Posterior Covariance

## 1. Grouped CF4 HMC (`CF4gp_64`) vs Ungrouped CF4 HMC (`CF4_64`, `CF4_128`), `CF4++`, and `2MPP` Shells

Continuity check (`-div v_fits / delta` slope at `1 FITS unit = 52 km/s`): `CF4gp_64` corr = `-0.9975` (slope `0.892`), `CF4_64` corr = `-0.9973` (slope `0.880`).

| Shell `r` (`h⁻¹ Mpc`) | `CF4gp_64` `l=1,2` Frac | `CF4_64` `l=1,2` Frac | `Corr(CF4gp_64, CF4_64)` `l=1,2` / `l=3..16` | `Corr(CF4gp_64, 2MPP)` `l=1,2` / `l=3..16` | `RMS(CF4gp_64/2MPP)` `l=1,2` / `l=3..16` |
|---:|---:|---:|---:|---:|---:|
| 30 | 0.915 | 0.855 | +0.954 / +0.877 | +0.937 / -0.355 | 0.811 / 0.520 |
| 60 | 0.759 | 0.556 | +0.928 / +0.928 | +0.558 / +0.582 | 1.031 / 0.805 |
| 100 | 0.718 | 0.517 | +0.921 / +0.871 | +0.819 / +0.368 | 1.794 / 1.302 |
| 140 | 0.572 | 0.673 | +0.923 / +0.767 | +0.065 / +0.622 | 1.334 / 1.501 |
| 180 | 0.837 | 0.837 | +0.988 / +0.778 | -0.516 / +0.495 | 5.960 / 1.701 |

### Owner EDD `35,932`-Group Projection & Marginal `velocity_cube_error.fits` Propagation

| Cube | Inside Box | `v_los` RMS (km/s) | Marginal `e_v` RMS (km/s) | Window STF Norms (`z = 0.025, 0.04, 0.06, 0.08`) |
|---|---:|---:|---:|---|
| `CF4gp_64` | 35,932 / 35,932 | 696.9 | 86.9 | `[0.01345, 0.01069, 0.01860, 0.02351]` |
| `CF4_64` | 35,932 / 35,932 | 765.9 | 105.4 | `[0.02151, 0.01065, 0.02570, 0.03642]` |

## 2. CF4 W1 Tully–Fisher (`J/ApJ/902/145`) & 2MRS (`J/ApJS/199/26`) Frame & Joint Dipole Closure

- **Joined W1-TF cohort**: `9,790` PGC matches (`3,538` selected under `3000 < Vcmb < 0.1c` with finite `DM-W1`).
- **Frame recovery vs R108 registry**: `helio_to_cmb` diff norm = `0.009 km/s` (`RMS = 0.290 km/s`); `helio_to_localsheet` diff norm = `0.010 km/s` (`RMS = 0.288 km/s`).
- **2MRS (`J/ApJS/199/26/table3`)**: `44,599` rows (matches `/mnt/extdrive` `cds_2mrs_table3.dat.gz`: `True`), median `cz = 8401.0 km/s` (heliocentric).

| Model (Working Cov) | `χ² / dof` | Bulk `B` (km/s, `l, b`) | Expansion Dipole `h` (`l, b`) |
|---|---:|---|---|
| `M0_none` | `256.87 / 12` | — | — |
| `MB_bulk` | `30.05 / 9` | `304.2 ± 22.6` (`297.6°, -7.8°`) | — |
| `MH_expansion_dipole` | `27.25 / 9` | — | `0.0619 ± 0.0045` (`296.6°, -8.5°`) |
| `MBH_bulk_plus_expansion_dipole` | `24.00 / 6` | `121.3 ± 76.1` (`323.1°, +16.6°`) | `0.0437 ± 0.0189` (`284.8°, -18.9°`) |

- `MBH` calibrated bulk–`h` ICRS correlation diagonal: `[-0.9693, -0.9599, -0.9699]`.

## 3. Manticore-Local `48`-Complete-Draw Cluster Posterior Covariance (`80` Aligned Realizations)

| Subset | Clusters | Dist Range (Mpc) | Paired / Independent 5D STF Variance Ratios `[min .. max]` |
|---|---:|---:|---|
| `all_48_complete` | 48 | `19.3–255.5` | `[0.634, 0.827, 1.045, 1.231, 1.770]` (`0.634..1.770`) |
| `fiducial_21_complete` | 21 | `19.3–244.5` | `[0.609, 0.697, 0.853, 1.434, 2.107]` (`0.609..2.107`) |
| `inner_24_complete` | 24 | `19.3–138.3` | `[0.423, 0.601, 0.779, 1.071, 1.636]` (`0.423..1.636`) |
| `outer_24_complete` | 24 | `139.7–255.5` | `[0.625, 0.820, 1.023, 1.372, 1.626]` (`0.625..1.626`) |

- **R162 14-named-cluster reference**: `[0.599, 0.851, 0.941, 1.014, 1.640]`.
- **Full 3D velocity gradient (`48` complete clusters, `SO_200_crit` 3D velocities)**: bulk 3D paired/indep ratios `[1.014..1.531]`, shear STF 5D ratios `[0.640..2.152]`, vorticity 3D ratios `[0.783..1.471]`.
