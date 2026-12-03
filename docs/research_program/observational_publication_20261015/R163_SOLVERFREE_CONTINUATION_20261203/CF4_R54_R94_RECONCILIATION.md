# R54–R94 Historical CF4 VizieR → EDD Reconciliation & Manuscript Quarantine Audit

Historical R54–R94 directories remain unmodified on disk as provenance archives. Every CF4 distance/redshift quantity computed on VizieR `J/ApJ/944/94` (`35,970` groups, inverted SDSS Fundamental Plane sign and `z/4`-low group redshifts) is mapped below to its canonical post-EDD (`edd_20261201`, `35,932` groups) replacement artifact.

## Summary Counts

- Audited historical R54–R94 directories: `39` (`30` direct VizieR-superseded, `4` genealogy/metadata-diagnostic only, `5` unaffected non-CF4).
- Active manuscript TeX files (`docs/manuscript/*.tex`): `13` files; `HTTCF4PZeroLegacyReproduction` guard intact in `main.tex`: `True`; unquarantined VizieR `35,970` violations: `0`.

## Canonical VizieR → EDD Replacement Table (`P1`, `P3`, `P6`)

| ID | Quantity | Legacy VizieR (`35,970`) | Canonical Post-EDD (`35,932`) | Authoritative Artifact |
|---|---|---|---|---|
| `CF4-REP-01` | Selected CF4 group cohort (0.01 <= z_CMB <= 0.10) | 35,970 groups (SDSS FP sign inverted; 56% redshifts low by ~z/4) | 35932 groups (release edd_20261201, scripts/cf4_release.py) | `R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json` |
| `CF4-REP-02` | P1 unanchored log-STF > 0.05 exceedance mass (any window, DirectCal nominal) | 0.313 (q_app > 0.05 working mass: 0.603) | 0.028809 (q_app > 0.05 working mass: 0.018066) | `R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json` |
| `CF4-REP-03` | P1 CMB-anchored minimum apparent/regular-envelope score (95% flat tensor prior) | 459.0 (baseline) / 277.3 (FP excluded) | 656.98 (baseline, worst-case integrated K_L: 656.86) / 191.83 (FP excluded) | `R162_FRG_OBSERVABLE_CLOSURE_20261202/EDD_P1_SELECTION.json; R163/PANTHEON_WINDOW_OPTICS.json` |
| `CF4-REP-04` | H03 36D inner-to-outer predictive chi^2 (dof 18): measurement-only vs R5 correlated | 154.4 (measurement-only) / 12.0 (R5 correlated) | 60.58 (measurement-only) / 13.62 (R5 correlated) | `R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json` |
| `CF4-REP-05` | 2MPP_redshift-subtracted STF20 / dipole12 chi^2 (matched subsample CORAS covariance) | 51.6 / 32.3 (full-sample CORAS cov, VizieR) | 36.01 / 20.40 (all 21,185 groups); TF dipole12 = 34.32; |b|>30 STF20 = 43.29 | `R160_AUDIT_REVIEW_20261201/VERIFY.json` |
| `CF4-REP-06` | Minimum standardized measurement-map cross-correlation norm rho reaching 95% chi^2_20 cut | Not computed on VizieR | rho = 0.161818 (conditional on A + B - X - X^T) | `R162_FRG_OBSERVABLE_CLOSURE_20261202/CF4_CORRELATION_THRESHOLDS.json` |
| `CF4-REP-07` | 12D bulk + directional-H dipole joint fit chi^2 (calibrated) | 25.4 (both, dof 6) / 62.8 (bulk only, dof 9) | 4.55 (both, dof 6) / 38.48 (bulk only, dof 9) | `R158_CF4_EDD_RELEASE_20261201/JOINT/CF4_BULK_HDIPOLE_JOINT.json` |
| `CF4-REP-08` | PHY-07 varying-radius design rank & calibrated bulk-H axis correlation diagonal | 12 (calibrated bulk-H ICRS diag corr: [-0.9115, -0.9123, -0.9057]) | 12 (calibrated bulk-H ICRS diag corr: [-0.9105, -0.9137, -0.9020]; structural geometry preserved) | `R158_CF4_EDD_RELEASE_20261201/ROUTES/PHY01_PHY07.json; R158_CF4_EDD_RELEASE_20261201/JOINT/CF4_BULK_HDIPOLE_JOINT.json` |

## Directory-Level Disposition (`R54`–`R94`)

| Directory | Classification | Citation Policy |
|---|---|---|
| `R54_TENSOR_FRAME_TOMOGRAPHY_20261116` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R58_MIXED_TENSOR_CONVERGENCE_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R60_COVARIANCE_CALIBRATION_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R61_KINEMATIC_MEASUREMENT_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R62_ANISOTROPY_CLASSIFICATION_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R63_LOCAL_BOOST_GLOBAL_TILT_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R64_DIRECTIONAL_HUBBLE_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R65_DIPOLE_ANOMALY_20261117` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R66_LOWELL_PHYSICAL_OBSERVABLES_20261117` | `unaffected_non_cf4` | `UNAFFECTED_BY_VIZIER_CF4_BUG` |
| `R67_SEVEN_AXIS_FUSION_20261118` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R68_FIVEVIEW_GEOMETRIC_RECONSTRUCTION_20261118` | `unaffected_non_cf4` | `UNAFFECTED_BY_VIZIER_CF4_BUG` |
| `R69_P1_FIVEVIEW_PHYSICS_LOOP2_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R69_P1_GR_PHYSICAL_TENSOR_LOOP_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R69_PHYSICAL_OBSERVABLE_BRIDGES_20261118` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R70_P2_KINETIC_LIE_LOWELL_20261119` | `unaffected_non_cf4` | `UNAFFECTED_BY_VIZIER_CF4_BUG` |
| `R71_P3_FINITEZ_PHYSICAL_HUBBLE_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R72_P4_LORENTZ_COUNT_TILT_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R73_P1_P4_TYPED_PHYSICAL_FIVEVIEW_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R74_P4_SOURCE_SCORE_FIVEVIEW_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R75_P5_LIE_TILT_FIVEVIEW_20261119` | `unaffected_non_cf4` | `UNAFFECTED_BY_VIZIER_CF4_BUG` |
| `R76_P6_COVARIANT_DRIFT_FIVEVIEW_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R77_SEVEN_PHY_CROSSVIEW_20261119` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R78_UNIFIED_SCIENCE_DAG_20261119` | `method_genealogy_diagnostic_only` | `AUDIT_METADATA_POINTER_ONLY_USE_EDD_FOR_NUMBERS` |
| `R79_PRE_DAG_CODING_20261119` | `method_genealogy_diagnostic_only` | `AUDIT_METADATA_POINTER_ONLY_USE_EDD_FOR_NUMBERS` |
| `R80_SQ_CF4_SOURCE_BINDING_20261120` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R81_PRE_DAG_NODES11_20_20261120` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R82_PRE_DAG_NODES21_30_20261120` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R83_PRE_DAG_NODES31_40_20261120` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R84_PRE_DAG_NODES41_50_20261120` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R85_PRE_DAG_NODES51_60_20261120` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R86_PRE_EXEC_READINESS_20261120` | `method_genealogy_diagnostic_only` | `AUDIT_METADATA_POINTER_ONLY_USE_EDD_FOR_NUMBERS` |
| `R87_SQ_CF4_P0B_METHOD_COV_HELDOUT_20261120` | `method_genealogy_diagnostic_only` | `RETAIN_ARCHIVAL_GENEALOGY_DIAGNOSTIC_ONLY_DO_NOT_CITE_VIZIER_FIT` |
| `R88_SQ_CF4_P0C_FAILCLOSED_ADAPTER_20261121` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R89_EIGHT_ANALYSIS_HANDOFF_20261121` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R90_SOLVERFREE_BIANCHI_ATTRIBUTION_20261121` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R91_SOLVERFREE_SECOND_CYCLE_20261121` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R92_BASS_HIGH_ELL_THIRD_PREP_20261121` | `unaffected_non_cf4` | `UNAFFECTED_BY_VIZIER_CF4_BUG` |
| `R93_THIRD_SCIENCE_LOOP_20261121` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
| `R94_SIX_PAPER_ACCEL_HANDOFF_20261122` | `direct_vizier_35970_superseded` | `SUPERSEDED_BY_EDD_DO_NOT_CITE_VIZIER_NUMBERS` |
