# R172 independent scientific and implementation review

Reviewer: independent read-only subagent (`research`, `conversationId: 383c9f85-5bd2-4e0a-ab83-3f4345706519`); did not author or modify any repository file.
Review date: 2026-12-04 UTC (2026-12-04 KST).
Repository inspected: `/home/cosmosapjw/Dropbox/bianchi/htt_base`, active branch `research/r162-frg-observable-closure-20261202`, parent commit `ea22c92e68d28aabc6652c277420492f2c78c178` (tree `2108f82f90119fe73d1bbdbdceca95779c4cc942`).
Observation downloads: `0`. Pre-existing 15 dirty tracked files, `R165`–`R171`, `R78/INTEGRATED_DAG.json`, and `docs/codex_handoff/pr_backlog.yaml` (291 PRs) preserved untouched.

## Verdict

**FINAL VERDICT: PASS (after targeted repairs closed all 4 MAJOR, 3 MINOR, and 1 residual doc-only MINOR finding).**

- **Scoped numerical & statistical implementation:** Verified against independent read-only recomputations. Core Woodbury conditional predictive densities, Empirical Bayes shrinkage, CF4 velocity-to-magnitude conversion, unaltered `Pantheon+ STAT+SYS` covariance, strict zero-target-leakage separation, PGC/CID fold disjointness, endogeneity counterexample & exogenous nuisance guard, and R171 parity (`6.68e-11`) all pass.
- **Scientific disposition:** Confirmed consistent with evidence — **decisive standalone scientific novelty/significance is `not_established`** (`+free_bulk` leaves zero transportable 5D STF quadrupole on both 239-row and 170-row frozen targets, and 3 `BLOCKED_INPUT` items remain explicitly documented), while R172 delivers **three concrete, zero-target-leakage improvements over R171's predictive transport judgment** and is appropriately bounded as a **reproducible methodological validation note / appendix**.

## Independent Verification Summary

1. **Zero target leakage & strict PGC/CID disjointness:**
   - Source inspection + token scan confirmed `raw_indicator_audit.py`, `source_reproducibility.py`, and `failure_mechanisms.py` never load Pantheon+ brightness (`y`, `m_b_corr`) or target scores; only R171's unique-CID sky/z cell support (`prim_cells`, `target_mass`) enters balanced weights.
   - `s["no"] == (Nsn == 0) & ~(DM_SNIa > 0)` identically (`g.pgc.is_unique == True`, `38,057` groups); `0` PGC overlap across `FP_all (26,799)`, `TF_all (7,679)`, `Bridge_all (571)`, all `make_source_folds` splits (`pgc5`, `sky5`, `RAquad`, `N_to_S`, `S_to_N`), and all 7 cross-sub-indicator transfers.
   - `0` CID overlap across all folds (`cid5`, `sky5`, `inner/outer`, `RAquadrant`, `north/south`) on both frozen targets (`239 rows / 196 CIDs`, `170 rows / 140 CIDs`).
   - `build_source_nuisance` emits zero endogenous columns (`lgWmxi`, `logMb`, `sig`, `rad`, `rmag`, `inc`, `diag_endog_*`) across `N0..N4`.
2. **Mathematical & algorithmic checks:**
   - `woodbury_log_marginal` / `woodbury_conditional_scores` vs dense Cholesky (`conditional_scores` / `multivariate_normal.logpdf`): max abs error `1.54e-11` (diagonal with zeros + strict subset folds), `4.01e-11` marginal / `1.33e-11` conditional (full non-diagonal SPD), `9.64e-11` (rank-3 PSD), exact `log det` preserved.
   - `_eb_shrink(0.0)` vs exact 3D constrained GLS: `mu` err `1.78e-15`, `G` err `3.89e-16`, STF block identically `0.0`; `_eb_shrink(0.005 / 0.03 / 0.10)` vs `(V^-1 + P^-1)^-1 V^-1 beta`: `mu` err `<= 4.22e-15`, `G` err `<= 1.38e-14`.
   - `k_cf4_mag_per_kms(z)`: matches numerical finite difference `d(5 log10 fV)/du` to rel err `4.50e-7`, matches `response(z, e_x, "cf4")[:, 0] / 300` to `1.23e-16`.
   - `Pantheon+ STAT+SYS`: `d["cov"]` equals raw `Pantheon+SH0ES_STAT+SYS.cov` block identically (`max_abs_diff == 0.0`, `min_eig = 5.7787e-3` on 239 rows, `5.8104e-3` on 170 rows); exact broadening decomposition `int_tot - int_z0 == int_mean`; `|plugin - fixed_score| <= 2.58e-14`; R171 parity max err `6.68e-11`.
   - `mock_injection_validation.py`: exact `scipy.stats.chi2.ppf([0.68, 0.95], df=8) = [9.270418200246363, 15.50731305586545]`.
   - `6dF rej==1` sensitivity: `209/693` rows overlapping `FP_prim` `1PGC` cleanly excluded (`484` disjoint rows / `464` unique groups, offset `+0.1371 mag`, `max |Δβ| = 1.0737`).
3. **Independent test & DAG verification (`taskset -c 0-7`, `-B`, single-thread BLAS):**
   - Author synchronized pipeline run (`RUN_LOG.txt`): `scripts.r172.run_r172` `exit 0` in `26.42 s`, unified timestamps `19:13:42`–`19:14:08`, zero `__pycache__`/`.pyc`.
   - Author test log (`TEST_LOG.txt`): `23 passed in 26.98s`; `OK: 291 PRs, DAG valid`.
   - Independent reviewer read-only re-run: `pytest -p no:cacheprovider -q tests/r172 tests/r171 tests/r170` -> **`23 passed in 27.71s`**; `validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml` -> **`OK: 291 PRs, DAG valid`**.
   - `git status --porcelain=v1`: tracked dirty set matches R171's 15 pre-existing dirty files identically (`extra=set(), missing=set()`).

## Findings and Closed Dispositions

1. **`[MAJOR 1 — CLOSED]` Six wrong numerical cells in Table 4.1 (`RESEARCH_REPORT_KO.md` lines 93–94):** Fixed `TF_N4_CORAS` (`-7.585 / -7.017 / -3.257`) and `TF_N2_EB_single_mle` (`-4.089 / -4.543 / -1.949`); independent check across all 11 rows × 10 columns confirmed `0` mismatches.
2. **`[MAJOR 2 — CLOSED]` M3 `chi2` conflation (`failure_mechanisms.py`, `RESEARCH_REPORT_KO.md` line 74):** Added `chi2_5_stf_meas_grp_plus_coras` (`FP N0`: `1.7823`) and `chi2_8/chi2_5_stf_shared_coras_plus_250kms_floor` (`FP - TF`: `14.2836 (N0) / 14.2797 (N2)`) in `failure_mechanisms.py`; reconciled line 74 to `26.83 -> 19.55 (meas+CORAS, STF chi2_5 = 2.06) / 17.35 (meas*f_grp+CORAS, STF chi2_5 = 1.78)` and `chi2_5(FP - TF) = 14.57 (N2) / 14.59 (N0)` (`14.28 / 14.28` with `250 km/s` floor).
3. **`[MAJOR 3 — CLOSED]` Hardcoded legacy-TF count (`1,618` vs `1,621`):** Replaced hardcoded string in `raw_indicator_audit.py` with dynamic `cohort_comp["TF_all_noSN"]["tf_composition"]["n_any_legacy_tf"]` (`1,621/7,679`, `pure_legacy = 1,488`, `469/2,222` primary, `286/571 = 50.1%` bridge) and reconciled `RESEARCH_REPORT_KO.md` line 51.
4. **`[MAJOR 4 — CLOSED]` Physical scope caveats on 2MRS-constrained CORAS residuals & within-model mock coverage:** Added explicit `coras_scope_caveat` (`R172_FAILURE_MECHANISMS.json`) and `coverage_scope` (`R172_TRANSPORT_AND_MOCKS.json`), plus matching caveats in `RESEARCH_REPORT_KO.md` (lines 22, 74, 103) and `LOCAL_CODING_AGENT_PROMPT.md` (line 17).
5. **`[MINOR 5 — CLOSED]` `+free_bulk` `int_mean` range bounds:** Reconciled 239-row primary 9 FP (`+0.044`~`+0.386`, `FP_pure_SDSS_N0 = -0.242`), 170-row primary 9 FP (`-0.091`~`+0.040`, all 10 up to `+0.068`), and handoff bound (`<= +0.29` for `N1..N4`, `<= +0.39` all 9 primary FP).
6. **`[MINOR 6 & Residual Doc Typo — CLOSED]` Exact prose, sign, rounding, and level labels:** Fixed `26.6–36.2%`, `corr(y_CF4, elgWi) = +0.2220`, `In == 1` `max |Δβ| = 0.871 (<0.5σ, n_dropped = 54)`, matched `N0`/`N2` `q_4` & CORAS `chi2_5`, `N0 -> N1` vs `N2` labels, unbalanced `N1` baseline (`q_4 = 6.29 ± 1.60, chi2_5 = 28.20`) for `exclude_Spring`, `y_CF4 = 5 log10 fV - DM` sign convention, and `N0..N3` range for `TF -> FP` 47-cell cross-transfer (`RESEARCH_REPORT_KO.md:20`, `LOCAL_CODING_AGENT_PROMPT.md:16`).
7. **`[MINOR 7 — CLOSED]` Code & run provenance hygiene:** Excluded `209` `FP_prim`-overlapping rows from `6dF rej==1` augmentation (`484` disjoint rows / `464` unique groups), switched to exact `chi2.ppf([0.68, 0.95], df=8)`, and re-ran the full pipeline + tests + DAG validation in one synchronized pass.

## Verified SHA-256 Digest of Audited Files (At `PASS` Sign-Off)

- `b7f95af837c353c726b5413552714612748291c5e71a2da18810b4b6ac81e5a2`  `scripts/r172/__init__.py`
- `51de122e4660fc8195d164f1baddda2ddbdd5f77b1107950358eb301f65a0d5e`  `scripts/r172/raw_indicator_audit.py`
- `a7cb425309fa7414d2c8b03db44a11cb3fd4dbaa72e9628e4b387c462b56f4a3`  `scripts/r172/source_reproducibility.py`
- `c4ee0bc030a365f3a3c3eba3624cd7fdc638f29d3466a6c4b5a56fae5df3bd75`  `scripts/r172/failure_mechanisms.py`
- `2673e946ed36e927941a66fc9206ce5bb04239ee2c4a8db2aa6fcbe32148206d`  `scripts/r172/frozen_target_transport.py`
- `c2fecf2c44935b4a5a85322b3245a6c16323445c18e8a0e36f1930b52e32e4ef`  `scripts/r172/mock_injection_validation.py`
- `f7dc470fbb320eca022e674cb15873408e39d1f91b354f5a057b4ea8fcfca28f`  `scripts/r172/run_r172.py`
- `c80f75d7d77f6c8422c88b75353dd73c7a3392941f86d0a25cce8c977a1ad456`  `tests/r172/__init__.py`
- `1d21f0d26278247716b65ec126593272499e144ede5f31539c233f7cfb290cb4`  `tests/r172/test_r172_source_transport.py`
- `089ba665b3d27408bf6bfe340694498697747b2c724bf3f83039abe9124f99ab`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/BASELINE.json`
- `a2d8a49e4ba690490b5753690fc7797f0c82d0a462055d26942cdbecb467b3a5`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/R172_RAW_AUDIT.json`
- `e57ba9684209b4fb0f5ce316649638e8666109b4dff6824c01333dfd43f05935`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/R172_SOURCE_REPRODUCIBILITY.json`
- `2cffffe76bd7db8833743317e28c030870152eb711c29112aa2274a038853d7f`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/R172_FAILURE_MECHANISMS.json`
- `bc9ae714bfbb16556691741fa285ccd1f706fefd09afb179983e2f1f738534fd`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/R172_TRANSPORT_AND_MOCKS.json`
- `ea99a771ea55018d46e4ff336401be76796763d92896dbcb2b9d82cc9ad001cd`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/RUN_LOG.txt`
- `d8a1bea587171af6f3be832af5bcdf2e2c1b7aaee97d405e37a7ed7d506fbe3d`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/TEST_LOG.txt`
- `18e06c5d9056835bd84fd6fcbe2ea1ee57fdd2d162bff4ab894070ff712d20e5`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/LOOP_RECORD.json` *(pre-C9 status closeout; final C10 hash recorded in `MANIFEST.json`)*
- `427fb68928db705c2f8b56afa331872b467a54a85f7544619daa8192712eae03`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/RESEARCH_REPORT_KO.md` *(pre-§6 C9/C10 status closeout; all scientific text & tables frozen; final C10 hash recorded in `MANIFEST.json`)*
- `4d694d85997dcb2b149ed4ffdcf82eeabb049a493594ed5490a8c55d9bdb2732`  `docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204/LOCAL_CODING_AGENT_PROMPT.md`
