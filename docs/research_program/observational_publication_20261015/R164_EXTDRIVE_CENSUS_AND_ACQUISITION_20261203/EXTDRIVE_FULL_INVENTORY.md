# External Drive (`/mnt/extdrive`) Full Data Census & Post-Remount Replay Verification

Volume `/dev/sda2` mounted at `/mnt/extdrive`: `4.001 TB` total, `2.470 TB` used, `1.530 TB` free.

## 1. Directory Tree Storage Summary

| Subtree | Top Entries | Total Files | Total Size (GB) |
|---|---:|---:|---:|
| `/mnt/extdrive/htt_downloads` | 43 | 17,018 | 388.064 |
| `/mnt/extdrive/workdir/raw` | 53 | 22,553 | 1710.894 |
| `/mnt/extdrive/workdir/derived` | 1 | 1 | 0.002 |
| `/mnt/extdrive/workdir/htt_open_data` | 378 | 49,953 | 244.880 |
| `/mnt/extdrive/workdir/data` | 1 | 2,477 | 73.732 |
| `/mnt/extdrive/research_backups` | 10 | 217 | 12.586 |
| `/mnt/extdrive/root_offload_20261102` | 4 | 27,471 | 6.145 |
| `/mnt/extdrive/root_offload_20261110` | 1 | 1 | 0.000 |
| `/mnt/extdrive/root_offload_20261202` | 9 | 109 | 54.066 |

## 2. Largest Observational Datasets on `/mnt/extdrive`

| Path | Files | Size (GB) | Primary Formats |
|---|---:|---:|---|
| `/mnt/extdrive/workdir/raw/planck_ffp10` | 1,312 | 790.174 | `.fits`:1306, `.partial`:5, `.txt`:1 |
| `/mnt/extdrive/htt_downloads/htt_r105_commander` | 930 | 362.596 | `.fits`:601, `.json`:329 |
| `/mnt/extdrive/workdir/raw/new_acquisitions` | 6,594 | 251.653 | `.json`:3221, `.fits.gz`:2567, `.fits`:378 |
| `/mnt/extdrive/workdir/raw/hsc_y3_mock_1404` | 652 | 190.238 | `.fits.xz`:648, `.json`:3, `(none)`:1 |
| `/mnt/extdrive/workdir/htt_open_data/r36_pr4_actual` | 4,093 | 185.593 | `.json`:1921, `.stderr`:580, `.headers`:461 |
| `/mnt/extdrive/workdir/raw/desi_dr1_mocks` | 10,767 | 130.151 | `.json`:6435, `.fits`:2054, `.npz`:1042 |
| `/mnt/extdrive/workdir/raw/skills_kids_legacy_mock_catalogues` | 9 | 103.146 | `.fits`:8, `.txt`:1 |
| `/mnt/extdrive/workdir/data/external` | 2,477 | 73.732 | `.fits.xz`:2468, `.npz`:2, `.json`:1 |
| `/mnt/extdrive/workdir/raw/cosmos_web_dr1` | 15 | 70.141 | `.complete`:7, `.tar.gz`:4, `.tsv`:1 |
| `/mnt/extdrive/workdir/raw/act_dr6_lensing` | 85 | 25.117 | `.txt`:51, `.fits`:26, `.dat`:3 |
| `/mnt/extdrive/workdir/raw/hsc_kids` | 5 | 25.023 | `.tar.gz`:2, `.sha256sum`:1, `.fits.gz`:1 |
| `/mnt/extdrive/workdir/htt_open_data/planck` | 325 | 23.067 | `.json`:193, `.http`:24, `.stderr`:24 |
| `/mnt/extdrive/htt_downloads/htt_r108` | 5,066 | 22.629 | `.csv.gz`:3944, `.vot`:313, `.log`:187 |
| `/mnt/extdrive/workdir/htt_open_data/sdss_source_null_20261018` | 166 | 22.105 | `.json`:81, `.0_err_corr`:64, `.log`:9 |
| `/mnt/extdrive/workdir/raw/planck_npipe_pr4` | 22 | 19.776 | `.fits`:15, `.log`:2, `.tar.gz`:1 |
| `/mnt/extdrive/workdir/raw/beyondplanck_v2` | 32 | 16.372 | `.complete`:16, `.fits`:12, `.h5`:4 |
| `/mnt/extdrive/workdir/raw/wmap_7yr_e2e_sim` | 6 | 14.496 | `.tar.gz`:3, `.complete`:3 |
| `/mnt/extdrive/workdir/raw/2M++` | 43 | 11.258 | `.csv`:13, `.headers`:9, `.tsv`:4 |
| `/mnt/extdrive/workdir/raw/cosmoglobe_dr1` | 36 | 8.657 | `.fits`:18, `.complete`:18 |
| `/mnt/extdrive/workdir/raw/27936.parquet` | 1 | 6.897 | `.parquet`:1 |
| `/mnt/extdrive/workdir/raw/websky_selected` | 17 | 6.875 | `.fits`:7, `.complete`:7, `.txt`:2 |
| `/mnt/extdrive/workdir/raw/observational_bundles` | 133 | 5.371 | `.h5`:32, `.txt`:28, `.csv`:13 |
| `/mnt/extdrive/workdir/raw/planck_data` | 11 | 4.027 | `.txt`:7, `.fits`:4 |
| `/mnt/extdrive/workdir/htt_open_data/r36_pr4_transfer_repair_preparation` | 4,365 | 3.683 | `.json`:1587, `.txt`:1168, `.bin`:415 |
| `/mnt/extdrive/workdir/htt_open_data/r36_pr4_http10_source_fresh_review` | 2,581 | 3.656 | `.json`:1006, `.txt`:667, `.bin`:221 |

## 3. Verified Scientific Archives Unlocked on Remount

- **PR3 Commander raw pairs (`htt_r105_commander`)**: `300` CMB + `300` noise FITS (`all_600_exact_603987840_bytes = True`), `30` + `297` harmonic reduction JSONs.
- **PR3 Commander HM/OE splits (`htt_r108/commander_splits`)**: `32` FITS files (`33` receipt lines).
- **Gaia DR3 bulk & AIP CRF3 (`htt_r108/gaia`)**: `1971` `agn_cross_id` CSV.gz shards, `1971` `gaia_crf3_xm` CSV.gz shards, `277` AIP TAP VOTable slices.
- **Manticore-Local posterior cluster HDF5 (`2M++/manticore_local_posterior_cluster_catalog.h5`)**: `1210` associations, `48` complete with all `80/80` posterior draws, `401` fiducial, `162` strict.

## 4. Post-Remount R162 Numerical Replay Parity

| Module | Numeric Fields | Max `|Δ|` | Max Rel `|Δ|` | Wall (s) | Status |
|---|---:|---:|---:|---:|---|
| `edd_p1_selection` | 1914 | 0.000e+00 | 0.000e+00 | 1.41 | **PASS** |
| `cf4_cell_bounds` | 156 | 0.000e+00 | 0.000e+00 | 4.78 | **PASS** |
| `cluster_velocity_covariance` | 161 | 4.619e-14 | 6.525e-13 | 0.04 | **PASS** |
| `radio_flux_composition` | 322 | 0.000e+00 | 0.000e+00 | 8.00 | **PASS** |
| `commander_pr4_b2` | 17 | 1.776e-15 | 8.821e-16 | 2.03 | **PASS** |

- Full scoped regression suite `tests/r158..r163`: `97 passed in 8.38s` (`8.94s`, `0` skipped).
