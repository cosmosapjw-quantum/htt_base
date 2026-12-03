# R166 — Post-R165 Narrow Radio Publication Unit & Local Provenance Closure

- **Parent sealed commit (R165):** `8860fab06b761037af2a870631ff37d0aa5165d3` (R165 start HEAD: `2da8f5a1879fa1eda58fc5e281150c936abd879f`)
- **Branch:** `research/r162-frg-observable-closure-20261202`
- **Claim tier:** `C0` (narrow observational/methodological result unit; zero cosmic-dipole amplitude claim, zero joint cross-probe p-value, zero BASS/native solver work, zero new downloads).
- **Non-mutation guarantee:** `scripts/r165/*`, `tests/r165/*`, `R165_JOINT_OBSERVATIONAL_CLOSURE_20261203/*`, `R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json`, and all 15 pre-existing dirty files in `/home/cosmosapjw/htt_r165_session_20261203/STATE.json` remain byte-unchanged.

## Package Contents

- `RADIO_PUBLICATION_PACKAGE.md` — Complete narrow English observational/methodology result unit (Tables 1–6, Figures 1–3, literature differentiation, sentence-level referee matrix, secondary-branch stops).
- `RESULTS_SUMMARY_KO.md` — Korean closeout summary of P0, P1, and P2 outcomes.
- `LOCAL_PROVENANCE_LEDGER.json` — P1 local-only verification of R165 byte seals, four-catalogue radio genealogy/CASDA/VOTable metadata, and CF4–Pantheon+ local schema boundaries.
- `PUBLICATION_TABLES_AND_PROVENANCE.json` — Machine-readable Tables 1–6 plus RFC 6901 JSON-pointer `headline_traceability` for every headline number.
- `FIGURE_MANIFEST.json` — `htt-plot-provenance` manifest (owner, claim tier, allowed/forbidden uses, source hashes, output hashes) for Figures 1–3.
- `tables/T1_data_and_provenance.csv` .. `tables/T6_referee_response_matrix.csv` — Direct CSV table exports.
- `figures/fig1_radio_contrast_and_variants.{pdf,png}`, `figures/fig2_heldout_scores_and_transport_failures.{pdf,png}`, `figures/fig3_dependence_and_secondary_diagnostics.{pdf,png}` — Deterministic plots.

## Reproduction Commands (<= 8 cores, single-thread BLAS/OMP)

```bash
taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m scripts.r166.local_provenance_audit
taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m scripts.r166.build_radio_publication_unit
taskset -c 0-7 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -q tests/r165 tests/r166
```

## Table CSV Checksums

- `docs/research_program/observational_publication_20261015/R166_RADIO_PUBLICATION_UNIT_20261203/tables/T1_data_and_provenance.csv` (`5` rows, `2908` B, SHA-256 `ec2bf04f3d8db8b7...`)
- `docs/research_program/observational_publication_20261015/R166_RADIO_PUBLICATION_UNIT_20261203/tables/T2_spectral_contrast_and_sensitivity.csv` (`18` rows, `6450` B, SHA-256 `87acc88f33b25cab...`)
- `docs/research_program/observational_publication_20261015/R166_RADIO_PUBLICATION_UNIT_20261203/tables/T3_heldout_flux_and_proper_scores.csv` (`20` rows, `4994` B, SHA-256 `7696d8f1a018549e...`)
- `docs/research_program/observational_publication_20261015/R166_RADIO_PUBLICATION_UNIT_20261203/tables/T4_residual_family_and_deterministic_failures.csv` (`8` rows, `2634` B, SHA-256 `271ac1997fcabbcb...`)
- `docs/research_program/observational_publication_20261015/R166_RADIO_PUBLICATION_UNIT_20261203/tables/T5_literature_differentiation.csv` (`8` rows, `4710` B, SHA-256 `e0aae624b90c0797...`)
- `docs/research_program/observational_publication_20261015/R166_RADIO_PUBLICATION_UNIT_20261203/tables/T6_referee_response_matrix.csv` (`7` rows, `7732` B, SHA-256 `b7d25d776e8c2535...`)
