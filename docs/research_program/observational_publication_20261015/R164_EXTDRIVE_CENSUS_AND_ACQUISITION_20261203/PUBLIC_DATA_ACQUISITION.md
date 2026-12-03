# R164 External Public Astronomy Data Acquisition (`/mnt/extdrive/htt_downloads/htt_r164/`)

All newly downloaded public datasets are stored under `/mnt/extdrive/htt_downloads/htt_r164/` with atomic staging, byte/schema/CRC checks, and append-only SHA-256 receipts in `RECEIPTS.jsonl`.

## 1. Acquired Public Catalogs & 3D Field Products

| Lane | Dataset | Source | Rows / Shape | Size (MB) | SHA-256 (prefix) |
|---|---|---|---:|---:|---|
| `radio` | RACS-high DR1 (`1655.5 MHz`, `>= 15 mJy`) | CASDA TAP `AS110.racs_high_sources_v01` | `264,080` rows | 27.47 | `ec11479fa40a9f79` |
| `frame` | `cf4_w1tf_table1` (`J/ApJ/902/145/table1`) | CfA VizieR `asu-tsv` | `10,737` rows | 0.84 | `0dc481ba8f69d42c` (sorted) |
| `frame` | `cf4_w1tf_table4` (`J/ApJ/902/145/table4`) | CfA VizieR `asu-tsv` | `9,792` rows | 1.15 | `1a28c0bc20784c73` (sorted) |
| `frame` | `twomrs_table3` (`J/ApJS/199/26/table3`) | CfA VizieR `asu-tsv` | `44,599` rows | 3.00 | `125c34705d14a5a8` (sorted) |
| `cosmicflows_ip2i` | `CF4gp_new_64-z008_velocity.fits` | IP2I CosmicFlows | `[3, 64, 64, 64]` | 3.15 | `f51e2687fb4cb25e` |
| `cosmicflows_ip2i` | `CF4gp_new_64-z008_delta.fits` | IP2I CosmicFlows | `[64, 64, 64]` | 1.05 | `fe954d85dd21a4f9` |
| `cosmicflows_ip2i` | `CF4gp_new_64-z008_velocity_cube_error.fits` | IP2I CosmicFlows | `[64, 64, 64]` | 2.10 | `7a5594d6abf3ae6b` |
| `cosmicflows_ip2i` | `CF4_new_64-z008_velocity.fits` | IP2I CosmicFlows | `[3, 64, 64, 64]` | 3.15 | `3c536f327dc844d9` |
| `cosmicflows_ip2i` | `CF4_new_64-z008_delta.fits` | IP2I CosmicFlows | `[64, 64, 64]` | 1.05 | `f6fe90b44f653da4` |
| `cosmicflows_ip2i` | `CF4_new_64-z008_velocity_cube_error.fits` | IP2I CosmicFlows | `[64, 64, 64]` | 2.10 | `5f7082e028a23444` |
| `cosmicflows_ip2i` | `CF4_new_128-z008_watersheds-fits.zip` | IP2I CosmicFlows | `4 ZIP members` | 67.13 | `9056733ac715cb59` |
| `desi_fp_dr1` | Zenodo `17784593` (`README.md`) | Zenodo API (`10.5281/zenodo.17784593`) | `1` file in record | 0.0001 | `fd3c7436f39d5557` |

## 2. Live Upstream Route Probes (Non-Acquired / External Blockers)

- **DESI DR1 VAC directory (`data.desi.lbl.gov/public/dr1/vac/dr1/`)**: HTTP `200`, `32` VAC subdirectories listed; object-level FP/PV VAC present: `False`. Zenodo `17784593` currently contains only `1` file (`README.md`: `"Data to reproduce plots will be made available upon acceptance of the paper."`).
- **Manticore-Local N256 S3 (`data-2-osu.iap.fr`)**: reachable = `False` (`TimeoutError: The read operation timed out`).
- **2M++ IAP portal (`cosmicflows.iap.fr`)**: reachable = `False` (`TimeoutError: The read operation timed out`).
- **EDD Hawaii portal (`edd.ifa.hawaii.edu`)**: `SKIPPED_CAPTCHA_POLICY` (excluded without network contact; owner EDD `edd_20261201` tables remain local on `/mnt/extdrive/htt_downloads/htt_r158/cf4_edd/`).
