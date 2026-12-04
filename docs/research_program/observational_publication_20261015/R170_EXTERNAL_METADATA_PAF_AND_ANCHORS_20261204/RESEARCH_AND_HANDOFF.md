# R170 closeout: public RACS observation metadata, 36-antenna PAF telemetry, unscaled vs curated pipeline decomposition, external L-band anchors, and manuscript convergence

- **Parent commit:** `087e5b56d874129bcd70936e351e8d3e584daad4` (R169; parent tree `b59e6088f93dd1dac2327cdb22e176d13ad7f5ed`)
- **Active branch:** `research/r162-frg-observable-closure-20261202`
- **External data root (strictly outside Git repository):** `/mnt/extdrive/htt_downloads/htt_r170/`
- **Immutable preservation:** R78 `INTEGRATED_DAG.json` (`90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`), `docs/codex_handoff/pr_backlog.yaml` (291 PRs), historical packages `R165`–`R169`, BASS/native solver, theory manuscripts, and all 15 pre-existing dirty tracked files listed in `BASELINE.json` remain untouched.

## 1. Public external acquisition (`/mnt/extdrive/htt_downloads/htt_r170/`)

Executed via `scripts/r170/acquire_external_radio.py` (total elapsed `258.79 s`, full SHA-256 and byte manifest in `ACQUISITION_MANIFEST.json`):

1. **15 SHA-256/byte-verified direct downloads:**
   - **CSIRO DAP 78906** (Oayda et al. 2026): `dap_78906_support_readme.txt`, `RACS-mid1_PAF_temperature_series.tar` (all 36 `ak01..ak36` CSVs + weather CSV verified against `cracking-into-racs-i/required-data.yaml`), `RACS-mid1.iqr.hpx`, `RACS-mid1_noscale_srl.fits` (`1,540,319,040 B`, SHA-256 `a3eeba1fb5df...`, preserved untouched in `Jy`, converted to `mJy` strictly in memory), `RACS-low3_PAF_temperature_series.tar` (36 antenna CSVs extracted), `RACS-low3.iqr.hpx`, `RACS-low3_sources.fits`.
   - **CSIRO DAP 60982** (Duchesne et al. 2024): `RACS-mid_time_domain_sources.fits` (`1,475,582,400 B`, `4,087,417` rows in `mJy`).
   - **SARAO MeerKLASS L-band DR1** (Mangla et al. 2027, 1284 MHz): `MeerKLASS_Lband_DR1_SRL.fits` (`34,874` rows in `Jy`), `MeerKLASS_Lband_DR1_GAUL.fits`, and `MeerKLASS_Lband_DR1_images_index.html` (`25` `*-res.fits` residual maps, `0` RMS maps).
   - **VLA FIRST `14dec17`** (Helfand et al. 2015, 1400 MHz, 5 arcsec): `first_14dec17.fits.gz` (`946,432` rows) and `coverage-north-3arcmin-14dec17.fits`.
   - **Official CSIRO RACS DR1 raw observation tables:** `racs_mid1_raw_data.html` -> `racs_mid1_obs_table.csv` (`1,581` SBIDs; `87/1,493` re-observed multi-SBID fields) and `racs_high1_raw_data.html` -> `racs_high1_obs_table.csv` (`1,584` SBIDs; `91/1,493` re-observed multi-SBID fields).
2. **CASDA TAP per-source metadata & `ivoa.obscore`:**
   - `AS110.racs_mid_25arcsec_sources_v01` (`300,293` TAP rows): exact primary-key `id` match for **`232,720 / 232,720`** (100%) local RACS-mid rows (`0.0 mJy` max flux diff, `0` flag mismatches).
   - `AS110.racs_high_sources_v01` (`379,668` TAP rows): exact primary-key `id` match for **`264,080 / 264,080`** (100%) local RACS-high rows (`0.0 mJy` max flux diff, `0` flag mismatches).
   - `ivoa.obscore` for RACS-high1 (`7,920` rows, `1,584` unique `obs_id`s); unauthenticated DataLink image staging probe (`cube-300455`) confirmed **`HTTP 401`** (OPAL/CSIRO login required).
3. **Public repositories cloned read-only under `/mnt/extdrive/htt_downloads/htt_r170/code_repos/`:**
   - `racssf` (`9dc7b2c57e6205a524ac24f2697068ac142b947c`), `racsmos` (`561a8507c80ef867ca98215759cade449f403c39`), `cracking-into-racs-i` (`229888fe9f2b42361fdd44c973385c7f5991753e`), `TRECS` (`9db85cd553e175f83041658ad0399ac4bf577250`).
4. **Optional unreachable endpoints (logged as `REMOTE_UNAVAILABLE_AT_RUN`, zero substitution):**
   - `mals.iucaa.in` MALS DR2v1 (`HTTP 502 Bad Gateway`, 2 CSVs); VizieR probes for MALS DR1 (`J/A+A/690/A163`), Apertif DR1 (`J/A+A/667/A39`), and T-RECS (`VII/282`) (`HTTP 404 Not Found`).

## 2. Main empirical results (`R170_RESULTS.json`, elapsed `77.84 s`)

1. **TAP timestamp & PAF timezone verification:**
   - Despite the TAP/FITS header typo `unit='yr'` on `scan_start_mjd`, cross-matching all `1,006` snapshot SBIDs against the official RACS-mid1 UTC `date_utc` table agrees to `5.00e-4 s` (`< 0.00051 s`), proving exact UTC MJD.
   - `ak01..ak36` PAF CSV timestamps are AWST (`UTC+8 h`), whereas site ambient weather (`Temperature & Humidity`) and scan starts are UTC. Subtracting 8 hours produces an empirical hourly diurnal cross-correlation peak at lag **`+1 h` (`r = 0.7197`; zero-lag `r = 0.7169`)** vs zero-lag `r = 0.3656` if AWST is left unshifted and `r = 0.3926` if the wrong sign (`+8 h`) is applied. All `25,697` clean RACS-mid1 rows (`858` SBIDs) and all `1,584` RACS-high1 SBIDs have `35–36` active antennas.
   - Because `AS110.racs_high_sources_v01` supplies `field_id` without `sbid`, the clean 10-arcsec sample is partitioned explicitly into **`23,310` unambiguous 1-to-1 `field_id -> SBID`** rows and **`2,387` re-observed multi-SBID** rows (`91/1,493` multi-SBID fields globally). Raw per-SBID PSF/rms and mosaic PSF/local `noise` are kept strictly separate.
2. **Origin of the R168 `-10°` step and PAF thermal compensation:**
   - All `25,697` clean sources match unscaled `RACS-mid1_noscale_srl.fits` (`cDEC`, Jy->mJy in memory). Unscaled `r_M` rises smoothly northward (`M1` $z = +0.03898 \pm 0.00426$) with **no `-10°` step** (`M3` step $+0.00235 \pm 0.00479$ in $r_M$, $+0.00187 \pm 0.00544$ in $y_{1,\mathrm{int}}$) and strong PAF thermal suppression (`-0.01040 +/- 0.00066 deg C^-1` within 10° dec bins; `-0.00538 +/- 0.00067 deg C^-1` under `M1`; NVSS negative control `-0.00024 +/- 0.00081 deg C^-1`).
   - Exact 3-catalogue same-SBID pipeline decomposition (`n = 19,392` triplets across `noscale`, tile-scaled `time_domain`, and curated `25"`; maximum algebraic residual `3.16e-16`) proves that **per-tile brightness scaling (Duchesne et al. 2023 §2.6) accounts for `88.7%` of the curated `-10°` step** (`-0.01420 +/- 0.00482` out of `-0.01602 +/- 0.00501`), **`88.7%` of the smooth `z` shift** (`-0.03332 +/- 0.00436` of `-0.03756 +/- 0.00469`), and **`95.0–98.7%` of the PAF thermal compensation** (`+0.00870 +/- 0.00059` dec FE; `+0.00686 +/- 0.00065 deg C^-1` under `M1`), whereas `25"` beam convolution contributes only `-0.00182 +/- 0.00107` to the step and `+0.00009 +/- 0.00024 deg C^-1` thermally.
   - Independent same-source distinct-SBID differencing in tile-scaled `RACS-mid_time_domain_sources.fits` (`pair_swap_invariance_err = 0.0`) yields `+0.00206 +/- 0.00139 deg C^-1` sky-block (`0.00120` SBID-pair; `+0.00260 +/- 0.00140` sky / `0.00117` SBID controlled) across `3,467` bright (`>= 50 mJy`) pairs in `1,854` SBID pairs, and `+0.00121 +/- 0.00089 deg C^-1` (`0.00068` SBID; `+0.00205 +/- 0.00095` sky / `0.00068` SBID controlled) across `18,755` `>= 20 mJy` pairs, confirming elimination (slight over-compensation) of the negative thermal slope without NVSS or spectral interpolation. On the `23,310` 1-to-1 RACS-high1 rows, `T_PAF^(high)` cancels cleanly in $y_{1,\mathrm{int}}$ (`+0.00051 +/- 0.00060 deg C^-1`).
3. **Schedule–geometry confounding:**
   - `T_PAF^(mid)` is nearly orthogonal to `n_z` (`r = -0.049`) and `-10°` step (`r = +0.045`). Adding 12 non-collinear pure observing covariates across RACS-mid1, RACS-high1, and NVSS preserves tight precision and the step split (`M1` $z(y_1) = +0.02738 \pm 0.00416$, `M3` step $r_M = -0.01284 \pm 0.00397$ vs $r_N = -0.00250 \pm 0.00438$).
   - By contrast, ASKAP meridian-transit `ALT` (`r = -0.973` with `n_z`, `VIF = 33.5`) and raw PSF area (`r = +0.870`, `VIF = 9.7`) are geometrically collinear with declination, inflating `z` SEs to `0.0128–0.0235`.
4. **VLA FIRST `5"` resolution audit of RACS-mid `flag = 2` (and RACS-high `flag = 2` TAP signature):**
   - All `41` excluded northern RACS-mid `flag = 2` candidates have `n_gaussians = 1` (`38 S`, `3 M`), SNR `173.5–1072.6` (median `320.6`), and `S_int/S_peak` median `0.99103`.
   - **`20 / 20` (`100%`) inside FIRST northern coverage (`coverage-north-3arcmin-14dec17.fits`) are isolated single compact `5"` point sources within `0.83"`** (median `0.57"`, deconvolved `MAJOR` `1.12"`, `FINT/FPEAK` `1.032`, all `SIDEPROB = 0.014`, zero doubles within `30"`), empirically demonstrating that bright compact northern point sources tripped the Duchesne et al. (2024 §4.4) high-SNR lower-envelope `S_int/S_peak < 1` cut.
   - All `2,719` RACS-high `flag = 2` TAP entries exhibit the same empirical flux-ratio/SNR signature (`2,719/2,719` ratio `< 1`, median `0.9811`; `2,718/2,719` `n_gaussians = 1`; median SNR `119.6`), while the discrepancy with Duchesne et al. (2025 §4.4) prose remains documented as unresolved at release level.
5. **External L-band consistency checks & selection-function readiness:**
   - **MeerKLASS L-band DR1** (`1284 MHz`, `268 deg^2` in `Dec in [-36°, -26°]`, `n = 315` isolated / `207` compact): $r_{\mathrm{MK}} = +0.0036 \pm 0.0055$ (`+0.0025 +/- 0.0076` compact), curated RACS-mid `+0.0189 +/- 0.0047`, unscaled mid `-0.0102 +/- 0.0075`, NVSS `+0.0256 +/- 0.0082` above MeerKLASS. Narrow southern footprint (no north–south lever arm); southern calibrators; public image index exposes `25` `*-res.fits` residual maps rather than RMS maps.
   - **VLA FIRST compact point sources** (selection rule: reciprocal `<= 5"`, second `> 30"`, `SIDEPROB < 0.015`, `MAJOR < 2.0"`, `0.85 <= FINT/FPEAK <= 1.15`, `FINT >= 20 mJy`): inside `coverage-north` (`n = 3,487`), $\ln(S_{\mathrm{FIRST}}/S_N) = +0.0147 \pm 0.0016$, slope-adjusted $\ln(S_{M,\mathrm{cur}}/S_{\mathrm{FIRST}}) = -0.0258 \pm 0.0027$ without a monotonic northward rise across `[-10°,0°)`, `[0°,10°)`, `[10°,20°)`, `[20°,30°]` (`-0.0281, -0.0244, -0.0341, -0.0156`, dipping in `[+10°, +20°)`), while unscaled $\ln(S_{M,\mathrm{unsc}}/S_{\mathrm{FIRST}})$ on the same `coverage-north` sample rises monotonically (`+0.0021, +0.0075, +0.0221, +0.0450`). Across the full FIRST footprint including the SGC equatorial strip (`n = 5,011`), overall $\ln(S_{\mathrm{FIRST}}/S_N) = +0.0102 \pm 0.0021$ and slope-adjusted $\ln(S_{M,\mathrm{cur}}/S_{\mathrm{FIRST}}) = -0.0199 \pm 0.0028$ (with `n = 49` SGC sources in `[-12°, -10°)` at curated `-0.0560 +/- 0.0198`, unscaled `-0.0518 +/- 0.0204`). Shares VLA 1.4-GHz heritage and 5" extended-flux loss, with poorly conditioned northern-only `M1` $z$ fits (`SD = 0.043–0.076`).
   - **Selection-function readiness (`racssf` / `racsmos` / `TRECS`):** Public single-tile injection code exists, but CASDA DataLink image staging returns `HTTP 401` without OPAL login, `PyBDSF`/`skymodel` are absent from `.venv`, and coupled four-band outer-anchor selection requires a custom multi-band simulation driver beyond single-tile `RACSsf`.

## 3. Claim boundaries & remaining external requirements

- No absolute northern L-band flux calibration, no cosmological dipole detection, and no completed four-band injection–recovery selection function are claimed.
- Three concrete external boundaries remain: (1) meridian-transit elevation collinearity (`ALT` $r = -0.973$), (2) absence of an NVSS-independent wide-area northern L-band flux anchor (MALS DR2 `HTTP 502`; Apertif tied to NVSS), and (3) authenticated CASDA tile images + `PyBDSF` + custom four-band outer-anchor injection–recovery driver.
- `R170/manuscript.tex` and `R170/manuscript.pdf` (19 pages, zero LaTeX warnings, `non_ascii_count = 0`, visually inspected across all rendered PNG pages) supersede `R169/manuscript.tex` for forward drafting while leaving `R165`–`R169` snapshots immutable.

## 4. C1–C10 execution & verification log

- **C1–C4:** Checkpointed R169 commit `087e5b56d`, locked immutable seals (`BASELINE.json`), verified external acquisition directory outside Git repo, pinned CPU cap `<= 8` cores (`taskset -c 0-7`) and single-thread BLAS/OMP.
- **C5–C7:** Implemented `scripts/r170/{acquire_external_radio.py, tap_and_paf_response.py, external_anchors_and_selection_readiness.py, run_r170.py}`. Caught and fixed a Pandas 3.1.1 `datetime64[us]` vs `ns` MJD bug immediately via the built-in astropy MJD cross-check (`(ts - epoch) / pd.Timedelta(days=1)`), verifying `5.00e-4 s` UTC agreement across all `1,006` SBIDs.
- **C8:** Executed full acquisition (`258.79 s`) and regenerated analysis (`77.84 s`) after addressing all four C9 independent-audit findings, writing `ACQUISITION_MANIFEST.json`, `BASELINE.json`, and `R170_RESULTS.json`.
- **C9:** Implemented `tests/r170/test_r170_metadata_paf_and_anchors.py`; ran `pytest -p no:cacheprovider -q tests/r170 tests/r169 tests/r168 tests/r167 tests/r166 tests/r165` -> **`60 passed in 12.91s`** (independently reproduced at `60 passed in 16.08s` by the read-only auditor), and `scripts/codex_harness/validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml` -> **`OK: 291 PRs, DAG valid`** (`TEST_LOG.txt`). Independent fresh-context read-only audit (`Independent R170 Scientific Auditor`): initial pass flagged 4 defects; after fixing all 4, regenerating `R170_RESULTS.json`, and recompiling `manuscript.pdf`, re-verification returned explicit **`PASS`** with zero open findings.
- **C10:** Revised and visually verified 19-page `manuscript.pdf` (`656,903 B`, zero LaTeX warnings, `non_ascii_count = 0`), generated `MANIFEST.json` over all R170 repository files, and sealed this package via scoped commit/push to `research/r162-frg-observable-closure-20261202` (final containing commit SHA and remote ref verified in Git history).

## 5. Reproduction commands (`<= 8` cores, single-thread BLAS/OMP)

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
P=docs/research_program/observational_publication_20261015/R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204
taskset -c 0-7 .venv/bin/python -B -m scripts.r170.acquire_external_radio
taskset -c 0-7 .venv/bin/python -B -m scripts.r170.run_r170 --out-dir "$P"
taskset -c 0-7 .venv/bin/python -B -m pytest -p no:cacheprovider -q tests/r170 tests/r169 tests/r168 tests/r167 tests/r166 tests/r165
taskset -c 0-7 .venv/bin/python -B scripts/codex_harness/validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml
taskset -c 0-7 latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=/tmp/htt_r170_build "$P/manuscript.tex"
```

## 6. Independent audit receipt

- **Auditor:** `Independent R170 Scientific Auditor` (fresh-context read-only `research` subagent, conversation `096fe7a8-1509-4fac-b3b5-76b0e3ae2323`, terminated after closeout).
- **Initial pass:** `FAIL` with 4 concrete findings (PAF diurnal lag sign labels, FIRST `flag = 2` unadjusted vs slope-adjusted comparison, FIRST `coverage-north` vs full-footprint declination bin separation & `"flat"` wording, `RESEARCH_AND_HANDOFF.md` C10/path/CLI/filename precision).
- **Closeout re-verification:** **`PASS`** (zero concrete findings; verified all 4 fixes directly on disk, `60 passed` across `tests/r170..r165`, `OK: 291 PRs, DAG valid`, `manuscript.tex` `non_ascii_count = 0`, `manuscript.pdf` 19 pages `656,903 B`, and strict immutability of `R165`–`R169`, `R78/INTEGRATED_DAG.json`, and all 15 pre-existing dirty files).
