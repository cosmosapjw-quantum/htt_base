# R168 Research Summary and Handoff — Association Provenance, Channel Step Response, Dependent Spatial CV, and Manuscript Convergence

- **Date:** 2026-12-04
- **Branch:** `research/r162-frg-observable-closure-20261202`
- **Parent Verified Commit (R167):** `a8894e5db8bb3067d276d3c05479adc02d9fc7e9` (preceded by R166 `1599eb2c5035757a0ef673d62f957df453fda355` and R165 `8860fab06b761037af2a870631ff37d0aa5165d3`)
- **Paper Title:** *Relative radio photometry and threshold selection on a common sky: a matched-source comparison of RACS and NVSS*
- **Data Acquisition:** Zero external downloads; strictly read-only over pre-existing `/mnt/extdrive` archives and local code.
- **CPU Cap:** `<= 8` cores (`taskset -c 0-7`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`).

---

## 1. Scientific Scope & Non-Mutation Seals

- **Preserved immutable artifacts:** `R165`, `R166`, `R167` (`BASELINE.json`, `SELECTION_AUDIT.json`, `RESEARCH_AND_HANDOFF.md`, `manuscript.tex`, `manuscript.pdf`), `R78/INTEGRATED_DAG.json` (`90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`), `docs/codex_handoff/pr_backlog.yaml` (`291 PRs, DAG valid`), BASS/native solver, unrelated theory manuscripts, and all 15 pre-existing dirty files recorded in `R167/BASELINE.json` (verified byte-for-byte in `BASELINE.json` and `tests/r168/test_r168_association_response_and_cv.py`).
- **Claim boundary:** Relative radio photometry, catalogue association provenance, and threshold-selection diagnostics on existing local snapshots. No absolute flux-scale calibration, no cosmic dipole or intrinsic cosmological anisotropy attribution, no astrophysical non-detection claim for missing associations, and no substitution of synthetic semantic controls for an observational calibration law.

---

## 2. Summary of Verified Empirical Findings (Axes A, B, C)

### Axis A — Association Provenance & Exact Threshold-Event Reconciliation
On the frozen R167 outer-band parents (`n = 25,860`, SHA `74742899...` at `10"`; `n = 25,854`, SHA `644bd57a...` at `5"`):
1. **Mutually exclusive, exhaustive partition** of unassociated target rows resolves every missing target entry without asserting astrophysical non-detection:
   - **RACS-mid unassociated (`127` at `10"` = `126` NVSS-only + `1` neither; `176` at `5"`):**
     - **`41` rows (at both `5"` and `10"`)** have bright, finite, positive-flux matches within `0.23"–2.05"` (median `0.79"`, flux `49.7–508.4 mJy`, median `101.4 mJy`) in raw `racs_mid_25arcsec_v01_20mjy.csv` removed **solely by `flag != 2`**. They concentrate at the northern beam-convolution boundary (**mean $\delta = +24.52^\circ$**, range `-4.06` to `+28.22 deg`).
     - All remaining **`86`** unassociated RACS-mid rows at `10"` (`52` single in `10"–30"`, of which `51` are active NVSS-only at mean $\delta=-3.42^\circ$ and `1` is the `neither` row at $+17.72^\circ$; plus `34` in `30"–104.0"`, mean $\delta=-6.03^\circ$) have nearest RACS-mid entries carrying **`flag == 1`** (multi-Gaussian merged sources). Zero rows have non-finite flux, zero fail reciprocity within `r`, and zero lack a RACS-mid entry within `105"`.
   - **NVSS unassociated (`5` at `10"` = `4` mid-only + `1` neither; `18` at `5"`):** `3` single NVSS candidates in `11.37"–14.83"` (`2` active mid-only at mean $\delta=-9.95^\circ$ plus the single `neither` row at `14.83"` in `Full_NVSS`, which has a `3.35 mJy/beam` AIPS VL entry at `2.91"` in `CATALOG.FIT`), and `2` southern mid-only rows (`-35.16 deg`, `-28.68 deg`, mean $\delta=-31.92^\circ$) absent within `120"` in both NVSS tables (`absent_within_120_unknown`).
2. **Exact OLS & CR1 reconciliation** against `R167/SELECTION_AUDIT.json` (at `10"`: `1.08e-17` OLS, `2.37e-20` CR1 variance, `1.21e-17` R167 reconciliation; at `5"`: `3.97e-17` OLS, `2.37e-20` CR1 variance, `< 1e-17` R167 reconciliation):
   - **`100 mJy`**: Full-parent `z = +0.002694 ± 0.005257` = Clean both (`+0.011189`) + Morph/crowd both (`-0.000093`) + Mid-only `10"–30"` (`-0.000126`, 2 active rows, $\bar\delta=-9.95^\circ$) + **`-NVSS-only flag==2` (`-0.006854 ± 0.001768`, 82.8% of `-0.008275`, 41 rows, $\bar\delta=+24.52^\circ$)** + `-NVSS-only 10"–30"` (`-0.000749`, 51 active rows, $\bar\delta=-3.42^\circ$) + `-NVSS-only 30"–120"` (`-0.000672`, 34 active rows, $\bar\delta=-6.03^\circ$).
   - **`200 mJy`**: Full-parent `z = -0.001685 ± 0.002823` = Clean both (`+0.000967`) + **`-NVSS-only flag==2` (`-0.002310 ± 0.000952`, 87.1% of `-0.002652`)** + `-NVSS-only 10"–30"` (`-0.000186`) + `-NVSS-only 30"–120"` (`-0.000156`).
   - **Counterfactual sensitivity retaining the `41` `flag == 2` rows:** `100 mJy` full-parent `z` rises from `+0.002694` to `+0.008933 ± 0.004779`, and `200 mJy` reverses sign back from `-0.001685` to `+0.000625 ± 0.002691` (same pattern at `5"`).

### Axis B — Channel-Separated `-10 deg` Step vs Smooth Mode & Local Metadata Audits
On the clean `10"` outer-band parent (`n = 25,697`, `5"` `n = 25,633`):
1. **Exact FWL shift identity** (`6.59e-17` max abs error at `10"`, `1.14e-16` at `5"` across 7 outcomes; $\rho_{z,h\mid X_{-z}} = -0.80257$, VIF $= 2.81$) and exact four-model MSE reproduction against R167 (`8.67e-18`).
2. **Channel attribution geometry:** In `M3 (outer + angular + step)`, the NVSS residual `r_N` retains its smooth declination trend (`z = -0.01660 ± 0.00607`) with near-zero `-10 deg` step (`+0.00048 ± 0.00417`), whereas the RACS-mid residual `r_M` carries the entire step (`-0.01333 ± 0.00393`, `z = -0.01385 ± 0.00543`). Outer-control-residualised 10-deg and 5-deg declination profiles show `r_N` declining monotonically from `+0.01183` (`-33.3 deg`) to `-0.00814` (`+24.2 deg`) while `r_M` is arch-shaped (rising from `-0.01247` in `[-20,-15)` across `[-15,-10)` to `+0.00697` in `[-10,0)` and falling towards `-0.00163` in `[+20,+30)`).
3. **Local robustness & auxiliary archives:**
   - **Single-Gaussian `flag == 0` subset (`n = 13,091`):** identical `M3` step (`r_M = -0.01397`, `r_N = +0.00000`).
   - **`NVSS CATALOG.FIT` (`1,810,672` rows, `25,697/25,697` matched `<= 8.05"`):** Adding pure observing covariates (`log_i_rms`, `jd_processed`, `mosaic_centre_dist_pix`, excluding target-band fitted source profile `MAJOR AX` and `RES PEAK` to prevent collider bias; persisted non-primary diagnostic shows adding `log_major_ax` shifts `M3` `r_N` step by `-0.00510`) leaves the `M3` step intact (`r_M = -0.01277`, `r_N = +0.00003`, `y1 = -0.01280`). Bright duplicates (`>= 50 mJy/beam`) are already deduplicated (`1` distinct-field pair, `0` cross-`-10 deg` pairs).
   - **`RACS-low` CASDA VOTables (`7` slices, `25,697/25,697` matched, `240` SBIDs):** Adding tile separation, `log(noise)`, and `log(maj_axis)` shifts integrated-flux `M1`/`M3` coefficients (`r_M, r_N, y_{1,int}`) by `< 0.0004` (`< 0.0006` including `y_{1,peak}`).
   - **`SPICE-RACS DR2 / RACS-low3` (`943.5 MHz`, `25,674/25,697` matched without `SCode=S` over-filter which rejects `21,168/25,674 = 82.4%` labelled `M`, `858` SBIDs):** Replacing RACS-low DR1 reproduces `M1 z(y1) = +0.02095 ± 0.00334` and `M3` step `r_M = -0.01426 ± 0.00372`, `r_N = +0.00003 ± 0.00411`; adding RACS-low3 observing metadata leaves the `M3` step split intact (`r_M = -0.01446 ± 0.00363`, `r_N = +0.00077 ± 0.00408`, `y1 = -0.01523 ± 0.00437`, while `M1 z(y1)` shifts modestly to `+0.01743`). Direct slope-adjusted `log(S_low3 / S_low1)` has `M1 z = +0.00204 ± 0.00462` and `M3 step = -0.00022 ± 0.00486`.
   - **`SUMSS V2.1` (`843 MHz`, MOST telescope, `2,337` matches in `-37.1 <= dec <= -30.0`):** Confirms a southern NVSS excess (`log(NVSS/SUMSS) = +0.0498 ± 0.0029` vs `RACS-mid +0.0230 ± 0.0030`; `y1 | (SUMSS, RACS-high) = -0.0263 ± 0.0026`).
4. **Confirmed Missing-Input Blocker (`BLOCKED_MISSING_LOCAL_METADATA`):** Local `racs_mid_25arcsec_v01_20mjy.csv` and `racs_high_v01_15mjy.csv` hold only 7 columns (`id, ra, dec, dec_corr, total_flux, peak_flux, flag`), and `RACS_SBI_20261117/inference_products.zip` marks the 36 per-antenna RACS-mid1 PAF temperature CSVs (`mid1/ak*.csv`) and noise maps as `source: Internal file` in `provenance/dataset-registry.yaml`. Causal attribution between ASKAP PAF-temperature/tile-elevation gain drift and NVSS configuration/clean-bias drift is therefore formally unidentifiable locally.

### Axis C — Dependence-Aware Spatial CV Uncertainty & Synthetic Semantic Controls
1. **Outer-parent `y_{1,int}` MSE (`n = 25,697`, `125` `NSIDE=4` blocks, `99.19%` fold overlap):**
   - Nested refitted delete-one-R.A.-octant jackknife (`C = 8`, each octant spanning both sides of `-10 deg`) generally inflates SE relative to naive i.i.d.-block and fixed-prediction super-block SEs (`M1 vs M0`: SRC `+5.40 ± 2.96 × 10^-5` vs naive `2.03`; `M2 vs M0`: SRC `+6.72 ± 2.47 × 10^-5`, OOB `P(>0) = 0.943`; `M2 vs M1`: SRC `+1.32 ± 1.40 × 10^-5` vs naive `1.33`, BLK `-0.99 ± 4.33 × 10^-5`; `M3 vs M2`: SRC `-0.30 ± 1.33 × 10^-5`, OOB `P(>0) = 0.115`).
   - **Zero-overlap two-half splits:** Under alternating `45 deg` R.A. octants (`{0,2,4,6}` vs `{1,3,5,7}`, full longitudinal support), `M2 vs M0` gives `+6.00 × 10^-5`, `M1 vs M0` gives `+4.66 × 10^-5`, and `M3 vs M2` gives `-0.46 × 10^-5`. Under contiguous R.A. hemispheres (`[0,180)` vs `[180,360)`), `M2` generalises in both halves (`+8.48` & `+5.50`, combined `+7.00 × 10^-5`) while 8-DOF `M1` fails longitudinal extrapolation (`-141.62 × 10^-5`; `M3 vs M2` `-147.56 × 10^-5`).
2. **R165 empirical-CDF proper scores (`n = 26,047`, `outer_angular` vs `outer_only`):**
   - `100 mJy` Brier: SRC `+0.87 ± 1.23 × 10^-4` (OOB `P(>0) = 0.490`, alt-oct `+1.09`), BLK `-2.48 ± 3.78 × 10^-4` (OOB `P(>0) = 0.237`, alt-oct `-2.77`) — both within `0.75 sigma` of zero while confirming the weighting sign inversion even at zero overlap (log scores `+1.81 ± 2.44 × 10^-4` SRC, `-6.74 ± 10.58 × 10^-4` BLK).
   - `200 mJy` Brier: SRC `+1.32 ± 0.98 × 10^-4` (OOB `0.697`), BLK `+4.10 ± 2.56 × 10^-4` (OOB `0.887`).
3. **Synthetic semantic controls (`200` realisations, seed `168041`, `semantic_validation_only: true`, `not_observational_calibration: true`):**
   - Under `step_signal_correlated_noise`, naive SE (`0.88x` MC SD, `92.5%` cov.) and fixed-prediction super-block SE (`0.84x` MC SD) under-estimate true sampling variability, while nested refitted `C=8` jackknife achieves `1.10x–1.35x` MC SD and `96.0%–98.5%` `t_7` coverage for source-weighted (`97.5%–99.0%` equal-block) across all three regimes.

---

## 3. Artifact Inventory & Exact SHA-256 Provenance

| File | SHA-256 |
|---|---|
| `scripts/r168/__init__.py` | `ee3fec0ae833093b924acc8f7282ce0a9f62744bad0a2a2c9c6e6d74f48040b5` |
| `scripts/r168/association_and_response_audit.py` | `0ad97da2388560b5bceeb0d88f413f708e174b3df0ad093ed92b180a2974c1e4` |
| `scripts/r168/dependent_cv_and_controls.py` | `0435f36c1337700b8a24cb83019160a235d1205928679fcee0df01dbfda4db06` |
| `scripts/r168/run_r168.py` | `d25857e8477e00042b3093766d8fefcda836057a1d41ef12edb26370f5b3af6f` |
| `tests/r168/test_r168_association_response_and_cv.py` | `fef5c8f1d810849f01e381b67b69a3e3b1f9a7940ec0b5700f6f44ff53571aa6` |
| `R168/.../THEORY_R1_R10.md` | `52d8831f5eed8f8e584607bc5dc6fbea7599e4046503e6c3f3490b00bdb6bd39` |
| `R168/.../BASELINE.json` | `448b9efc35f0eb0f764a670a1183a8aa4aa544c27b1f8fe42e32212ff7728d68` |
| `R168/.../R168_RESULTS.json` | `f9afcdf460d3ee368b32f4a4f24da23865b950dd465610081b369c6961950727` |
| `R168/.../manuscript.tex` | `0f0b31ac637b4af5196d281aa3079693be304c8c89b5c64f37d42408a9810f0b` |
| `R168/.../manuscript.pdf` | `ed05040fa26f0eacde4de4fe43266fc1162eca4049d7846cac01538235dae304` |

---

## 4. Exact Reproduction Commands

```bash
# 1. Execute Axes A, B, and C (~90 s on <= 8 cores)
taskset -c 0-7 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  .venv/bin/python -B scripts/r168/run_r168.py

# 2. Run R168 + regression tests (R165-R167) and PR DAG validator
taskset -c 0-7 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  .venv/bin/python -B -m pytest -p no:cacheprovider -q \
  tests/r168 tests/r167 tests/r166 tests/r165
taskset -c 0-7 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -B scripts/codex_harness/validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml

# 3. Compile manuscript.pdf (zero warnings/errors across 13 pages)
taskset -c 0-7 latexmk -pdf -interaction=nonstopmode -halt-on-error \
  -outdir=/tmp/htt_r168_build \
  docs/research_program/observational_publication_20261015/R168_ASSOCIATION_RESPONSE_AND_MANUSCRIPT_20261204/manuscript.tex
```

---

## 5. Independent Review Status (C9)

- **Round 1 (`6208c3dc-cdc5-4b02-8771-b57f7e77ccef`, read-only `research` subagent):** `FAIL` — core math, zero-leakage CV, citations/DOIs, claim boundaries, and non-mutation seals passed; flagged 4 major + 2 minor transcription/persistence/rounding issues (Table 3 `low3 + obs. meta` SDs; Table 4 & Fig. 2 active-channel counts/$\bar\delta$ excluding `neither`; 4 rounding digits in Table 5/prose; persisting NVSS `MAJOR AX` collider diagnostic & exact matched `RACS-low3` `SCode` fraction `82.4%` + scoping RACS-low VOTable shift to integrated `< 0.0004`; tightening `0.75 sigma` / `generally enlarges` / `96.0–98.5%` / Appendix bounds; British `towards`).
- **Round 2 Closeout (`6208c3dc-cdc5-4b02-8771-b57f7e77ccef`):** **`PASS`** — all 6 findings verified resolved against live scripts, `R168_RESULTS.json`, `BASELINE.json`, `manuscript.tex`, compiled 13-page `manuscript.pdf`, and all 10 SHA-256 artifact seals; `pytest` `51 passed`, `validate_pr_dag.py` `OK: 291 PRs, DAG valid`, zero mutation of R165–R167, `R78/INTEGRATED_DAG.json`, or the 15 pre-existing dirty files. Cleared for scoped commit and push.
