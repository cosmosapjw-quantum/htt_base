# R174 Independent Scientific, Numerical, and Build Review

- **Reviewer:** Independent read-only subagent (`research`, `conversationId: 5c5bfb05-a2cb-4952-9926-46819b8a1480`); authored and modified zero repository files.
- **Review date:** 2026-12-04 UTC (2026-12-04 KST).
- **Repository / baseline:** `/home/cosmosapjw/Dropbox/bianchi/htt_base`, branch `research/r162-frg-observable-closure-20261202`, parent R173 commit `063ec7b9a72bb9f4577affb8059bdb3f35c06d63` (tree `07fec30980b4df4ef4e86b74d573d9c572478097`).
- **New observational downloads:** `0`. Frozen R173 runners re-executed: `false`. Pre-existing 15 dirty tracked files, `R165`–`R173`, `R78/INTEGRATED_DAG.json`, and both `pr_backlog.yaml` copies (291 PRs) preserved byte-identical.

## Verdict

**FINAL VERDICT: PASS (0 MAJOR findings, 0 MINOR findings remaining after targeted closure of 2 initial MAJOR and 2 initial MINOR findings).**

- All 7 programmatically extracted LaTeX tables (`tables/*.tex`) and `EXTRACTED_TABLES.json` match the 9 frozen R173 JSON artifacts cell-for-cell (`0` mismatches).
- All 10 citations in `class_validation_note.tex` resolve cleanly and match `R173/LITERATURE_REVIEW.md` and `R173/LITERATURE_EVIDENCE.json` (including exact `Stein 1981` excerpt scope and `Rabinowicz & Rosset 2022` non-equivalence note).
- Both compiled PDFs (`class_validation_note.pdf`: 9 pages; `gaia_portfolio_supplement.pdf`: 3 pages) pass `%PDF-1.5` validation, `0` undefined citations/references, `0` missing files, and `0.0 pt` overfull hboxes.
- Gaia–NVSS remains strictly separated from CLASS and CF4 with zero cross-probe `Q` summation, all `32` `optimizer_success=False` flags preserved, precision-weighted colour SMD `+0.16289` retained, exact scalar-replay GLS parity (`0.0 uas/yr`), and all 16 VSH coefficients retained.
- Independent read-only test execution (`taskset -c 0-7`, single-thread BLAS/OMP/MKL/NUMEXPR, `-B`, `-p no:cacheprovider`): `pytest -q -p no:cacheprovider tests/r174/test_r174_validation_note.py tests/r173/test_transport.py` -> **`17 passed in 0.16s`**; `scripts/codex_harness/validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml` -> **`OK: 291 PRs, DAG valid`**.

## Closed Findings

1. **`[MAJOR-1 — CLOSED]` Local ACT archive description (`scripts/r174/build_validation_note.py`, `DECISION_AND_BLOCKERS.json`, `DECISION_REPORT.md`):**
   - Initial text stated `"act_data/act_dr6_02_archives is empty"`, whereas direct read-only inspection showed `dr6_data/v1.0/dr6_data.fits` (`896,860,800` B) and `dr6_data_cmbonly/v1.0/dr6_data_cmbonly.fits` (`9,581,760` B) — ACT DR6.02 primary-CMB power-spectrum SACC files, not the 400 ACT DR6 lensing input/reconstruction simulations excluded by `act_dr6_lensing/dr6_lensing_release/README`.
   - **Resolution verified:** `build_validation_note.py` now inspects `act_dr6_02_archives` programmatically via `rglob("*.fits")`, accurately describes both SACC FITS files across JSON and Markdown, simplifies `act_readme_no_sims`, and leaves zero `"is empty"` strings in R174.
2. **`[MAJOR-2 — CLOSED]` Paired contrast bias correction MC SE vs single-model `B_pred` MC SE (`class_validation_note.tex:102` + `class_validation_note.pdf`):**
   - Initial text attributed `~10^{-5} uK^2` to single-model $\widehat{B}_{\mathrm{pred}}$, whose actual MC SE on `native_primary` is `~4.6e-3 uK^2`; `~10^{-5} uK^2` is specifically the MC SE of the paired contrast bias correction $\Delta\widehat{B}_{\mathrm{pred}} = -2\operatorname{tr}[W(H_1-H_2)N]$ where $\operatorname{tr}(WN)$ cancels identically.
   - **Resolution verified:** Both quantities are now explicitly distinguished in `class_validation_note.tex:102` and confirmed rendered in `class_validation_note.pdf`.
3. **`[MINOR-1 — CLOSED]` Strict-inequality rounding precision (3 locations):**
   - `class_validation_note.tex:115`: scoped to `"Across all 14 models on the native primary mask"` with `"maximum 7.07e-4 uK^2, i.e. <= 7.08e-4 uK^2"` (exact `7.0743e-4`).
   - `gaia_portfolio_supplement.tex:29`: `"global weighted mean SMDs within 1.14e-10, maximum absolute value 1.13e-10"` (exact `1.1303e-10`).
   - `DECISION_REPORT.md:52`: `"max MSE discrepancy 5.68e-14, i.e., <= 5.69e-14"` (exact `5.6843e-14`).
4. **`[MINOR-2 — CLOSED]` Prospective placeholder wording (`DECISION_REPORT.md:62-63`):**
   - Replaced `"expected: none"` with actual observed `none` citing `BUILD_AUDIT.json`, `LATEX_BUILD_LOG.txt`, `RUN_LOG.txt`, and `TEST_LOG.txt`.

## Verified SHA-256 Digest of All 24 Audited R174 Files (At `PASS` Sign-Off)

```text
9036e11a50f1cf4db361434c2029d411b03866e8fd381e2d300f596cb36ddc6e      3498  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/BASELINE.json
11dcbcc10dd99be09a146d047f7153831efff92be10a27a0a9595067e6dbf742      1338  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/BUILD_AUDIT.json
5fb64915704e8cdff993ec1523728610bb1f979b16c1ce71c0dc480c825c2fa5      5574  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/DECISION_AND_BLOCKERS.json
81f9ee1b1a15b137289135c7ed5184e0226ae305123b2364f00eeb03e718de46     10508  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/DECISION_REPORT.md
ef3be79011b7117fef02fc89e24869ce642847995d02387a0786c7b337cb97f3     30430  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/EXTRACTED_TABLES.json
1d72e52e3608beee631bfa0b6b70359eef589c4dc2ff513ba1407fc84264f5e8       569  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/LATEX_BUILD_LOG.txt
48352e8b9aded033e41cfd61db80ff3d1abd2c484df31fc8d2153b3c3d455280      4233  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/LOCAL_CODING_AGENT_PROMPT.md
d2a0512b04a53f32e8e267a16e51ed9a45b30503f4232497e670accc4abdff6d       786  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/RUN_LOG.txt
ddefcbc04a9fbc1cc4345317e2b656fc7e4382ec41ea8d51f81b95b773bec2ca      3505  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/TEST_LOG.txt
5ab2b3fbb8de2513bb32c1945e1e5a7e8cfe6868f3cfcec17bc7870ff9e0c2e7    479597  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/class_validation_note.pdf
27f73c6db48156873db0cde66a6886cbc340f043385e7e53eb36b14b58f5bbef     35244  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/class_validation_note.tex
6c4ab156b7b37ca9228605914b05f35c7b727f4a83756286a6e34924b9c9bb0f    318750  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/gaia_portfolio_supplement.pdf
d8aa46aab7cde4d673a2c100a8f85931a54ce482d29949464ff828bd1c1fbef9      9984  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/gaia_portfolio_supplement.tex
6ff34587e6e698748d8057decd369ebe8a86959cd304880066a9b617c24386e9      1335  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_class_data_genealogy.tex
ac8d2ba5926af906ad2acc412a51a1e15c2f5d911445bebad0c3098a77fc3a27       729  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_class_kd_ablation.tex
d8af8deeb91cf7267f46605f5065c336b674b0bea61766e33d87747cb60f6569      1706  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_class_primary_models.tex
b69c16f15c78634cf88da9a6a20a7e43571215fa2f669b39f64810899105319c      1463  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_class_support_and_scale.tex
cf745570a0c4f3d0df6e6d45b9016a1796b467d6b930df0d7e260366787934bf      1195  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_class_verification_audit.tex
607ee36f2dd367b885e127709e1e53ac4a21b2036262f75bd8004158594efab0      1626  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_gaia_16d_vectors.tex
f1d48db4eac424630f7b492f629d0af8958b4d071af2cecd29310a9c603ba42f       728  docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/tables/tab_gaia_summary.tex
e04ae1f7dbe04219ac05db095fc1519bcf50036731ded2a62a0d4c349bb6e643       100  scripts/r174/__init__.py
ee4eac5cebfd0cdd93f4faafbcd4c40e334c293c71ef9cb7355d788d5af66678     42906  scripts/r174/build_validation_note.py
29003d774134b5b4e4a820d4bb7b97246d21541c54a571c13461b908c654ba3b        98  tests/r174/__init__.py
0792090d3d55c47cae8ba0939ec0b9a4387fde74bfd17d61cc84ae597a752c95     11938  tests/r174/test_r174_validation_note.py
```
