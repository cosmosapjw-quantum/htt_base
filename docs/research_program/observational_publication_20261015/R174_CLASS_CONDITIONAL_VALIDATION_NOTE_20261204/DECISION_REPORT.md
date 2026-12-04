# R174 Decision Report, Claim Separation, and Remaining Blockers

- **Date:** 2026-12-04
- **Repository:** `/home/cosmosapjw/Dropbox/bianchi/htt_base`
- **Branch:** `research/r162-frg-observable-closure-20261202`
- **Base R173 commit / tree:** `063ec7b9a72bb9f4577affb8059bdb3f35c06d63` / `07fec30980b4df4ef4e86b74d573d9c572478097`
- **Base R172 commit:** `46307e7646fd5831d56495dc144c0928432068b9`
- **New observational downloads:** `0`
- **Frozen R173 runners re-executed:** `false` (all tables extracted programmatically from frozen R173 JSONs)

## 1. Disposition Verdict

- **Decisive standalone scientific novelty / significance:** **`not_established`** (preserved unchanged from R173 and R172).
- **Deliverable status:** Concise CLASS conditional-prediction validation note (`class_validation_note.tex` / `class_validation_note.pdf`) and strictly separated Gaia–NVSS portfolio-closeout technical supplement (`gaia_portfolio_supplement.tex` / `gaia_portfolio_supplement.pdf`), with all 7 numerical tables programmatically extracted from frozen R173 JSON artifacts (`EXTRACTED_TABLES.json`, `tables/*.tex`).
- **New scientific analysis opened under Section 8:** **`false`** — direct read-only inspection of `/mnt/extdrive/workdir/raw/` confirmed that none of the five physical input obligations is closed by unanalyzed local archives, so no significance search or repeated assurance loop was launched.
- **Impossibility claim:** **Not made.** Marking `BLOCKED_INPUT` applies strictly to the specific physical claims requiring the missing inputs, not as an assertion that all research on the local archive is impossible.

## 2. Explicit Separation of Evidence Classes

### 2.1 Derived Identities (Algebraic / Synthetic Verified)
- Constant linear mixing commutes with a common linear CLASS map response (`R[sum_i w_i P_i] = sum_i w_i R[P_i]`), whereas spatially varying spectral multipliers do not commute (`[R, f(p)] != 0`, synthetic 2-pixel witness `(1.0, -0.3)`).
- For affine cross-validated predictor `f = q + H(y - q)`, `L = I - H`, `W = I/m`, conditioned on fixed templates and `E[n]=0`, `Cov(n)=N`:
  - Primary expected noisy-training latent-sky prediction risk `R_pred = ||L(s-q)||_W^2 + tr(WHNH^T)` is unbiasedly estimated by subtracting `tr(WN) - 2 tr(WHN)` from observed heldout loss.
  - Auxiliary noiseless-training mismatch `R_noiseless = ||L(s-q)||_W^2` subtracts `tr[W(I-H)N(I-H)^T]`.
- Gaussian observed-sky perturbation plug-in variance exceeds signal-centered variance by exactly `4 tr(ANAN)` (verified symbolically by Wolfram and to `0.43` MC SE in 60,000 synthetic draws).
- External noisy predictors attenuate OLS slopes (`sigma_s^2 / (sigma_s^2 + sigma_eps^2)`; synthetic true `2.0` -> population `1.6`, empirical `1.602461`) and unit-sum combinations reduce template noise variance (`w^T N_ext w`) even with identical latent foregrounds.
- Cell-local Gaia entropy calibration within `(NSIDE=2 patch, z-shell)` yields exact equivalence between fixed weights and per-replicate re-optimization under whole-patch deletion.

### 2.2 Executed Numbers (Programmatically Extracted from Frozen R173 JSONs)
- **CLASS native primary (`s3 & d3`, 121,827 pixels, 4 RA quadrants, `microK_CMB^2` per Stokes-pixel):**
  - `fixed_Q`: Observed MSE `31.665913`, corrected prediction risk `11.690801`.
  - `cmb_K_Ka_D` (CMB-unit-sum): Observed MSE `25.262726` (`20.22%` raw-MSE reduction vs `fixed_Q` within unit-sum constraint family), corrected prediction risk `5.287511`.
  - `zero`: Observed MSE `21.580771`, corrected prediction risk `1.605659`.
  - `published_SED_K` (Shi et al. 2024 Table 1 rounded weights `0.2065984338` on `rK`, `0.0033694425` on `r353`): Observed MSE `20.236381`, corrected prediction risk `0.261269`.
  - `fit_K_D`: Observed MSE `20.092833`, corrected prediction risk `0.117701`.
  - `gain_all` (unrestricted regression shrinkage): Observed MSE `20.017668`, corrected prediction risk `0.042436`.
- **CLASS extra-channel ablation (`Risk(gain_all) - Risk(fit_K_D)`):**
  - Native primary (`121,827` px): `-0.075265` (`0.374%` raw-MSE reduction; plug-in SD `0.005937`, corr. MC SE `0.000036`).
  - Native matched core (`67,388` px): `-0.057450` (`0.295%`; plug-in SD `0.006817`, corr. MC SE `0.000066`).
  - Additional `3 deg` filter (same core): `-0.013247` (`2.841%`; plug-in SD `0.002857`, corr. MC SE `0.000040`).
  - Additional `5 deg` filter (same core): `-0.004241` (`2.152%`; plug-in SD `0.001999`, corr. MC SE `0.000040`).
- **Gaia–NVSS (strictly separate supplement; never summed with CLASS or CF4):**
  - Reciprocal `<= 5 arcsec`, `>= 20 mJy`: `11,456` associations (`10,175` at `3"`, `12,679` at `10"`).
  - Bounded entropy support: `11,053` radio / `510,786` comparison, `158` nonsparse cells (`18` sparse excluded), `42` patches, `ESS = 250,288.49`, max moment residual `2.01e-8`, `32` `optimizer_success=False` flags preserved, precision-weighted colour SMD `+0.16289`.
  - Measurement `2x2` GLS: `dipole6 Q = 6.9521`, `all16 Q = 22.9642`, `spin-z = -3.5719 +/- 1.5923 uas/yr`.
  - Same entropy weights + scalar `w_i I_2` WLS (exact GLS replay diff `0.0 uas/yr`): `dipole6 Q = 3.2856`, `all16 Q = 24.0460`, `spin-z = -1.0778 +/- 4.3115 uas/yr`.

### 2.3 Conditional Assumptions
- CLASS prediction risks condition on fixed observed reobserved external templates (`rK, rKa, rQ, r353`), the chosen masks/folds, and the released 200-map CLASS coadd noise model (`E[n]=0`, `Cov(n)=N`).
- All CLASS model coefficients are trained on CLASS data in complementary spatial quadrants (spatial output holdout), and followup controls (`zero`, `published_SED_*`, `fit_K_D`, `3/5 deg` filters) were selected post-inspection to address review objections.
- Native `valid & ~s1 & d1` (`2,867` px) is a geometric proxy for historical $2^\circ$, `NSIDE=32` calibration; $6^\circ$ RA guard is a coordinate interval (minimum meridian geodesic separation `2.5199 deg`); $\ell_{\max}=256$ vs `383` checks harmonic truncation only; historical `gain_*` names denote regression shrinkage controls.
- Production CLASS runs processed all `200` noise maps, whereas independent raw-FITS/direct-QR reviewer reproductions checked noise IDs `000–002` across 3 scopes (max MSE discrepancy $5.68\times 10^{-14}$, i.e., $\le 5.69\times 10^{-14}$).
- Gaia spatial jackknife SDs and `Q` values are descriptive sensitivities on a shared sky/AGIS frame, and "no qualifying counterpart" does not mean intrinsically radio quiet.

### 2.4 Unqualified Physical Claims (Explicitly Not Established / Blocked)
- No physical synchrotron spectral curvature, running, or new astrophysical foreground component is identified (spectral morphology vs noisy-template averaging remains unresolved).
- No independent-instrument validation or source-only prediction of CLASS is achieved.
- No cosmological anisotropy, Bianchi/shear detection, or calibrated population-level $p$-value is claimed.
- No causal radio-emission effect on Gaia astrometry or physical reference-frame spin is claimed.
- No cross-probe joint detection combining CF4, CLASS, and Gaia `Q` statistics is formed.

### 2.5 Runtime / Environment Failures
- **Observed: `none`.** Recorded in `BUILD_AUDIT.json`, `LATEX_BUILD_LOG.txt`, `RUN_LOG.txt`, and `TEST_LOG.txt`: TeX Live 2023 `latexmk`/`pdflatex`/`pdfinfo` compiled both `class_validation_note.pdf` (9 pages) and `gaia_portfolio_supplement.pdf` (3 pages) with `exit_code = 0`, `0` undefined citations/references, `0` missing files, and `0.0 pt` max overfull boxes; `pytest` passed all 17 tests (`tests/r174` + `tests/r173`); and `validate_pr_dag.py` returned `OK: 291 PRs, DAG valid`.

## 3. Remaining Specific `BLOCKED_INPUT` Obligations (Section 8 Local Inventory Verified)

| Claim requiring input | Status | Exact missing input | Local `/mnt/extdrive` verification |
|---|---|---|---|
| CLASS physical SED / curvature or instrument-heldout likelihood | `BLOCKED_INPUT` | Qualified CLASS-reobserved WMAP/Planck external-noise & cross-calibration covariance; source-only or independent-instrument validation | `class_dr1` has 200 CLASS target-only noise sims and `1152x1152` power-spectrum `V/E/B` matrices; no local CLASS time-domain map reobservation operator for `wmap_7yr_e2e_sim` or `planck_ffp10`. |
| CLASS–QUIJOTE joint map-response likelihood | `BLOCKED_INPUT` | Phase-sensitive map-level CLASS forward operator or CLASS-reobserved QUIJOTE maps reconciled with nonlinear `FDEC` median filtering and same-horn noise | `quijote_mfi_dr1` has Galactic `mK_CMB` maps and `FDEC` supplement; `class_dr1` `V/E/B` matrix is power-spectrum only. |
| ACT DR6 lensing × LSS cosmological cross-transfer | `BLOCKED_INPUT` | 400 simulated ACT DR6 input/reconstruction transfer pairs | `act_dr6_lensing/dr6_lensing_release/README` explicitly notes the LAMBDA tarball excludes the 400 simulations; `act_data/act_dr6_02_archives` contains DR6.02 CMB power-spectrum SACC files (`dr6_data.fits`, `dr6_data_cmbonly.fits`), not lensing simulation pairs. |
| Gaia–NVSS physical frame or causal radio-astrometry inference | `BLOCKED_INPUT` | Joint spatial AGIS/scan/AGN-centroid error covariance and physical radio-selection model | `gaia_scanning_law_20261110` provides scan epochs and `Gaia_CRF3_flags` provides cross-match flags, not a calibrated per-source spatial covariance. |
| CF4–SN physical forward selection & joint likelihood | `BLOCKED_INPUT` | Wide-area non-CF4 PV catalog with public forward selection/mocks (e.g., DESI DR1 PV / WALLABY TF) + disentangled Pantheon+ PV-free and CF4–SN cross-calibration covariances | `DESI_PV_Fuji_FP` is the 4,191-row EDR `sv1` file (`94356f3deb...`) already evaluated in `scripts/r157/external_checks.py`; local HI catalogs (`ALFALFA_a100`, `WALLABY_Pilot_DR2`, `FAST_FASHI_DR1`) lack paired TF photometry/selection posteriors; Pantheon+ PV-free and CF4–SN cross-calibration covariances are absent. |

## 4. Next Minimal Owner Options

1. **Adopt R174 technical notes as appendix material** (`class_validation_note.pdf` and separate `gaia_portfolio_supplement.pdf`) within the established conditional claim ceiling.
2. **Finalize an existing publication-ready unit:** complete journal/author formatting for the **R170 radio paper** (`R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204/manuscript.tex`) or compile **R171–R172** into a concise LaTeX methodological validation appendix (zero new observational fits).
3. **Reopen physical inference only upon owner authorization of a specific missing external input** from Section 3 above.
