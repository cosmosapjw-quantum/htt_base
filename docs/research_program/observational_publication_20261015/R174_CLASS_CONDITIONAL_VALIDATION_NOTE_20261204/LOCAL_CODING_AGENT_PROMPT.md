# Local coding agent handoff prompt — After R174 CLASS validation note & Gaia supplement

You are the local coding agent for `/home/cosmosapjw/Dropbox/bianchi/htt_base`.

## 1. Current verified baseline
- Branch: `research/r162-frg-observable-closure-20261202`
- Latest package: `docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204/`
- Base R173 commit / tree: `063ec7b9a72bb9f4577affb8059bdb3f35c06d63` / `07fec30980b4df4ef4e86b74d573d9c572478097`
- Check actual `git rev-parse HEAD`, `git rev-parse HEAD^{tree}`, `git status --porcelain=v1 -uno`, and `R174/MANIFEST.json` before making any edits.
- Preserve all 15 pre-existing dirty tracked files (`R174/BASELINE.json`), frozen `R165`–`R174` packages, `R78/INTEGRATED_DAG.json` (`90aba8c1...`), both `pr_backlog.yaml` copies (291 PRs), BASS/native solver, and theoretical manuscripts.
- Resource cap: `taskset -c 0-7`, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`, `.venv/bin/python -B`, `-p no:cacheprovider`, `git -c pack.threads=8 push`.

## 2. Settled deliverables in R174 (do NOT re-run frozen R172/R173 pipelines)
- **Scientific novelty/significance:** `not_established` for standalone cosmology, spectral-curvature, or astrometric-frame discovery papers across R171–R174.
- **Delivered R174 technical appendix/note artifacts (programmatically extracted from frozen R173 JSONs, compiled with `latexmk -pdf`, zero new downloads):**
  1. `class_validation_note.tex` / `class_validation_note.pdf` with 5 programmatic tables (`tables/tab_class_*.tex`): data/calibration genealogy, 14-model native primary comparison (preserving CMB-unit-sum vs zero/published-SED/shrinkage objectives and exact `R_pred` vs `R_noiseless` corrections), 4-setting extra-channel ablation (`-0.075265`, `-0.057450`, `-0.013247`, `-0.004241`), unresolved EIV and multi-template noise-averaging rivals, Li/Eimer/Shi & 2026 QUIJOTE (Adak/Vansyngel/Almeida) + Stein (1981)/Rabinowicz & Rosset (2022) positioning, and immutable 200-map production vs 3-map (`000-002`) direct-QR audit provenance.
  2. `gaia_portfolio_supplement.tex` / `gaia_portfolio_supplement.pdf` (strictly separate) with 2 programmatic tables (`tables/tab_gaia_*.tex`): reciprocal `<= 5"`, `>= 20 mJy` (`11,456` raw; `11,053` radio / `510,786` comparison; `158` nonsparse cells; `32` `optimizer_success=False` flags preserved; `ESS = 250,288.49`) and full 16D VSH vectors for both measurement GLS (`dipole6 Q = 6.9521`, `all16 Q = 22.9642`) and scalar `w_i I_2` projection (`dipole6 Q = 3.2856`, `all16 Q = 24.0460`). Never sum `Q` across CF4, CLASS, and Gaia.
  3. `DECISION_AND_BLOCKERS.json` & `DECISION_REPORT.md`: Section 8 local `/mnt/extdrive` inventory check confirming all 5 physical obligations remain `BLOCKED_INPUT` for their respective physical claims (`eligible_new_scientific_question_identified = false`, without claiming impossibility of all local research).

## 3. Narrow verification command (if any R174 file changes)
```sh
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
.venv/bin/python -B -m pytest -q -p no:cacheprovider \
tests/r174/test_r174_validation_note.py tests/r173/test_transport.py
```

## 4. Next owner-selectable tasks (choose only upon explicit owner direction)
1. **Publication-ready radio paper finalization:** Complete author list, affiliations, journal formatting, and final submission packaging for `R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204/manuscript.tex`.
2. **R171–R172 CF4–SN LaTeX appendix:** Extract frozen `R171`/`R172` JSONs programmatically into a concise LaTeX methodological validation appendix (zero new CF4 fits or mock inflation).
3. **New physical science analysis ONLY if an authorized missing external input is acquired** (CLASS-reobserved external noise/cross-calibration or map-level QUIJOTE response; ACT DR6 400 lensing sims; Gaia AGIS/AGN-centroid physical covariance; DESI DR1 PV / WALLABY TF or disentangled Pantheon+ PV-free + CF4–SN cross-calibration covariance). Do NOT launch repeated mask/fold/seed significance searches on frozen local inputs.
