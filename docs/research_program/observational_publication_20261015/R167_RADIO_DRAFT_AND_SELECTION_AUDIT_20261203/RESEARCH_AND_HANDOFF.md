# R167 research checkpoint and continuation

## Scope and source

Parent: 1599eb2c5035757a0ef673d62f957df453fda355 (R166); branch research/r162-frg-observable-closure-20261202. R165/R166 data and verified results are reused. No new observational acquisition, BASS or theoretical-manuscript mutation. BASELINE.json captures prior dirty identities. New paper is a relative radio photometry and catalogue selection methods paper, not a cosmological discovery claim.

## Research loop

| Stage | Actual work and result |
|---|---|
| R1 | Fix matched-source relative photometry, gain/selection transport and survey-boundary alternatives as estimands. |
| R2 | Read R165/R166 and source code, RACS release and NVSS systematics literature; new MeerKLASS DR1 is contextual, not newly acquired data. |
| R3 | Audit mid-selected conditioning, polynomial spectral curvature, peak/integrated differences, shared calibration and missing association confounding. |
| R4 | Define outer low/high reference parent, high-anchor reciprocal matching, fixed -10 deg step and association categories. |
| R5 | Derive quadratic annihilator, gain/spectral gauge non-identifiability, exact mark and total/peak decompositions, fixed-association gain response. |
| R6 | Wolfram and Python moment checks, algebraic limits and invariance; no native independent agent available. |
| R7 | Execute actual catalogue analyses at 5 and 10 arcsec; retain both original and alternative sample results. |
| R8 | Compare smooth/step/combined regressions on held-out sky blocks; pair the threshold contributions and retain adverse outcomes. |
| R9 | Interpret as conditional catalogue response, not instrument attribution or cosmic dipole. |
| R10 | Integrate into manuscript, tables, figures and machine-readable result; identify remaining obligations below. |
| C1-C2 | Inspect baseline and establish source/mask hashes; isolate new paths. |
| C3-C5 | Implement new selection, spectral contrasts, association response, CR1/paired bootstrap and block predictions. |
| C6-C8 | Execute both radii; verify coefficient decomposition, polynomial moments, normal-equation/SVD agreement, finite gain response and regression stability. |
| C9 | Scoped tests, same-context adversarial review and independent numerical/CAS method checks; independent reviewer NOT_RUN (native delegation unavailable). |
| C10 | Compile manuscript, retain reproducible source/results, validate and package scoped changes. |

## Principal scientific outcome

At 10 arcsec: clean outer-parent 25,697, full outer parent 25,860. Integrated linear z=0.01896235 (paired 4000-resample SD 0.00338643; CR1 SD 0.00331448); peak 0.01273948; quadratic total 0.02035907. With the fixed configuration step, z=0.00275378 (CR1 SD 0.00580080), step=-0.01380426 (CR1 SD 0.00430834); residualised design correlation -0.802572. Both-match 100/200 mJy z contributions +0.01109562/+0.00096684 become +0.00269400/-0.00168526 for the full parent after asymmetric associations are retained. This is a selected-parent association contrast, not complete source counts. Calibration causality and population transport remain unresolved. Original R165/R166 results are reused, not rerun.

## Continuation contract for local agent

1. Read AGENTS.md, BASELINE.json, SELECTION_AUDIT.json, manuscript.tex and parent R165/R166 manifests. Check actual branch and HEAD, preserve original dirty files, no new DAG nodes or main/force push. Keep all observational acquisition disabled. Do not mutate BASS or other theory manuscripts.
2. Close the association provenance question using available local snapshots/metadata only. Classify asymmetric associations into auditable mutually exclusive failure categories (target flag/cut, no candidate, distance or reciprocity, multiple/ambiguous, non-finite/morphology; unknown if unobservable). Preserve the outer parent, document target filtering order, report signed count and z contributions for each category at existing 5/10 arcsec and 100/200 mJy. Reconcile exact sums. Do not treat a missing catalogue entry as physical non-detection.
3. Test the configuration-aligned step explanation against *existing* observation-level metadata if present: epoch/tile/beam, quality flags, overlap repeats or independent external flux standard. Keep -10 deg boundary fixed, test mid and NVSS residuals separately, retain smooth/step/combined designs and blocked held-out losses with dependence-aware uncertainty. Do not assign the step to NVSS solely because its declination boundary matches. If metadata are absent, report explicit data blocker and do not download.
4. Quantify inferential uncertainty for prediction differences by predeclared grouped spatial splits/refitted resampling where justified; do not count overlapping training folds as independent. Check block sensitivity and a null with known common signal plus selection mechanism. Separate conditional diagnostics from a calibrated population null. No threshold search, unrestricted model selection or synthetic replacement of missing observational evidence.
5. Update draft with only evidence-supported changes, exact source and result references; verify literature metadata and authorship/affiliations with owner. Independent adversarial reviewer required before promoting publication claim; if unavailable label it NOT_RUN. Preserve negative results, no claim of absolute gain, population correction, cosmic anisotropy or Bianchi attribution. Keep CF4/Pantheon/Planck in their own follow-up paper units.
6. Report actual calculations, failures, exact scope and reproducibility. Run tests, compile/inspect PDF, scope commit to new validated paths on active research branch, verify remote SHA and prior dirty files. Stop when no new data-supported discriminating test remains. Return next minimal action rather than repeating audits.

## Reproduction

From repo root:
```sh
P=docs/research_program/observational_publication_20261015/R167_RADIO_DRAFT_AND_SELECTION_AUDIT_20261203
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m scripts.r167.selection_audit --output "$P/SELECTION_AUDIT.json"
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/r167 tests/r166
cd "$P"
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=/tmp/htt_r167_build manuscript.tex
```

Academic Writing Toolkit: British-English check reported 0 issues; paragraph logic checker reported two short boundary paragraphs in raw LaTeX, not substantive proof or logic certification. My-writing-style PUBLICATION conventions used. A native independent reviewer was not available, and full authorship approval and journal-specific formatting are pending.
