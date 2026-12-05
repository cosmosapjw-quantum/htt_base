# Continuation Prompt — After R180 PRD Editorial Package

Canonical checkout: `/home/cosmosapjw/Dropbox/bianchi/htt_base`
Active branch: `research/r162-frg-observable-closure-20261202`
R180 baseline parent commit (frozen R179 closure): `517793ce093deb61f2628963b6aa1018bd6b1b5a`
R180 package: `docs/research_program/observational_publication_20261015/R180_CMB_CONFIDENCE_EDITORIAL_PRD_20261205`

## Before editing

Inspect actual `git rev-parse HEAD`, `git rev-parse HEAD^{tree}`, and `git status --porcelain=v1 -uno`.
Read `R180/DECISION.json`, `R180/FROZEN_SOURCE_BINDING.json`, `R180/PAPER_BUILD.json`, `R180/INDEPENDENT_EDITORIAL_REVIEW.md`, and `R180/MANIFEST.json`.

Preserve all 22 baseline dirty tracked files (including the 7 zero-byte R178 worktree files), all 1,129 baseline untracked paths, all 67 frozen R179 files, R78 `INTEGRATED_DAG.json`, both 291-entry PR ledgers, `.agent-harness/scripts/cas_gate.py`, BASS/native solver, and all theoretical manuscripts.

## Authorized next paths

- **Path A (Owner editorial finalization):** Populate `editorial_metadata.json` with owner-supplied author/affiliation/email/ORCID fields (or pass a partial JSON via `--metadata`), rerun `scripts/r180/build_editorial_paper.py`, and run `tests/r180/test_editorial_package.py`.
- **Path B (New physical-input model stage):** Only if a new upstream calibrated component-separation residual model, common-bias bound, anisotropic forward response, or multi-epoch transport observable is supplied. Do not rerun frozen R179 FFP fits to seek novelty claims.
