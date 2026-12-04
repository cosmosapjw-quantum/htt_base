# Local coding agent handoff prompt — After R172 CF4 raw-indicator calibration/selection closure

You are the local coding agent for `/home/cosmosapjw/Dropbox/bianchi/htt_base`.

## 1. Current verified baseline
- Branch: `research/r162-frg-observable-closure-20261202`
- Latest CF4–Pantheon+ package: `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/`
- Verify current `HEAD`, `git status --porcelain=v1`, and `R172/MANIFEST.json` before starting. Preserve all 15 pre-existing dirty tracked files, R165–R172 immutable packages, `R78/INTEGRATED_DAG.json`, `docs/codex_handoff/pr_backlog.yaml` (291 PRs), and BASS/native solver.
- CPU cap: `<= 8` cores (`taskset -c 0-7`, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`, `git -c pack.threads=8 push`).

## 2. Established R172 decision (do NOT repeat R171–R172 local CF4 fits)
- **Scientific novelty/significance:** `not_established` for a standalone cosmology/anisotropy paper on current local inputs.
- **Publication disposition:** R171+R172 is frozen as a **reproducible methodological validation note / appendix**, not a standalone shear-detection article.
- **What R172 already settled on local EDD `edd_20261201` + CORAS 256 realizations + frozen Pantheon+ (`239`/`170` rows):**
  1. Profiling exogenous FP sub-survey zero points (`y_CF4 = 5 log10 fV - DM` offsets: `6dF +0.0801 mag`, `other_FP +0.0561 mag` vs SDSS, i.e. negative in `DM`) strictly inside CF4 improves frozen Pantheon+ FP transport from `+0.9307` (`RAquad -0.6778`) to **`+5.5415` (`RAquad +6.4091`)** (170-row: `+1.154 -> +5.502`, `RAquad -1.129 -> +5.433`), with ~96% carried by coherent local bulk flow and zero transportable STF (`FP EB MLE = 0.0`, 239-row `+bulk int_mean <= +0.29` for `N1..N4` and `<= +0.39` across all 9 primary FP models; 170-row primary 9 FP `-0.091` to `+0.040`).
  2. TF's R171 `-28.41` plug-in failure decomposes into 26.6–36.2% exogenous sub-survey/velocity/quality systematics (`N1..N4`: `-28.41 -> -20.86 / -18.14`) plus a TF-wide northern/ALFALFA-quadrant `q_4 = sqrt(2) n_x n_z` quadrupole excess (`N0: q_4 = +8.39, CORAS chi2_5 = 26.75; N2: q_4 = +7.61, CORAS chi2_5 = 25.18`) that reproduces across TF sub-indicators (`riz`/`W1`/`legacy`, `stf_cos = 0.66–0.85`) yet fails completely in source-only `TF -> FP` 47-cell cross-transfer (`N2: -47.62, STF|bulk = -43.11; N0..N3: -46.88 to -51.26`). Locking `sigma_STF = 0.005` strictly from `TF <-> FP` recovers Pantheon+ TF transport to `+0.4134` (`239` rows) and `+2.100` (`170` rows, `RAquad +0.708`) with zero target tuning.
  3. Combining 2MRS-constrained (`15 Mpc/h`, `ell <= 8`) CORAS 256-realization conditional velocity residuals + R159 `1.1749x` grouped-FP variance + `N2` yields self-consistent 95% mock coverage restoration from `10.4% (FP) / 41.3% (TF)` to `94.2% / 95.2%` within the simulated `meas*f_grp + CORAS + sub-survey` generative model (zero source–SN PV cross-block; distinct from unconditional LCDM `S_pv`, while `FP - TF` cancels the shared 2MRS mean and stays at `chi2_5 = 14.57 -> 14.28` even with a `250 km/s` small-scale PV floor). Regressing `y_CF4` directly on endogenous `lgWmxi` creates `-1.34` (`~-402 km/s`) systematic `B_z` bias in 100-rep MC and stays forbidden.

## 3. Exact remaining `BLOCKED_INPUT` items (next minimal task)
Do NOT launch another local CF4-only fit or mock-count inflation loop. Reopen CF4–SN transport ONLY when the owner authorizes acquiring at least one of these missing external inputs:
1. **External non-CF4 peculiar-velocity catalog with public forward selection function:** e.g. DESI DR1 PV FP/TF release (when publicly released with parent spectroscopic target selection & mock calibration) or WALLABY HI TF selection catalog, to test the northern ALFALFA-quadrant `q_4` excess independently of CF4 legacy TF (`469/2,222` primary groups absent from `kcf4btfdistances.csv`).
2. **Publicly disentangled Pantheon+ PV-free covariance matrix** (or documented Carr/Brout component breakdown) plus **CF4–SN cross-calibration covariance** so an independent physical joint likelihood can replace the hypothetical zero cross-block scenario.
3. **Alternative immediate zero-download task (if owner wants publication output now):** Integrate the R171+R172 verified tables/findings into a short LaTeX methodological appendix/validation note (no new observational fits) or pivot to the next owner-selected workstream (e.g. finalizing the R170 radio paper author/journal formatting).
