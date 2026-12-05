# Continuation Prompt — After R182 Fresh-Context Review Closeout and Repaired Release

Repository: `/home/cosmosapjw/Dropbox/bianchi/htt_base`
Branch: `research/r162-frg-observable-closure-20261202`
Parent R181 commit: `ca4edfdfc15bb16b59e256463f5c250a6f78c05d` (tree `24ff819bcf430ac7d0c77af489e4aabd642151db`)
R182 package: `docs/research_program/observational_publication_20261015/R182_R181_FRESH_REVIEW_CLOSEOUT_20261205/`

## Before any mutation

Inspect live `git rev-parse HEAD`, `git rev-parse HEAD^{tree}`, `git status --porcelain=v1 -uno`, and read:
- `R182/INDEPENDENT_REVIEW.md`
- `R182/DECISION.json`
- `R182/PRESERVATION.json`
- `R182/MANIFEST.json`
- `R182/publication/DECISION.json`
- `R182/publication/PAPER_BUILD.json`
- `R182/publication/MANIFEST.json`

Preserve all frozen `R165`–`R182` packages, all 22 baseline dirty tracked files (including the 7 zero-byte R178 working-tree paths unless expressly authorized later by the owner), all 1,129 baseline untracked paths, `R78/INTEGRATED_DAG.json`, both 291-entry `pr_backlog.yaml` mirrors, `.agent-harness/scripts/cas_gate.py`, BASS/native solver, and theoretical manuscripts.

## Canonical Editorial Release Procedure (Supersedes R180 & R181 builders for new owner releases)

Generate a fresh sealed release with owner-supplied metadata (destination must not exist; do not edit frozen `R182/publication/`):

```bash
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=.:htt/src:htt \
.venv/bin/python -B -m scripts.r182.release \
  --output-package /tmp/htt_r182_owner_release_new \
  --metadata /path/to/owner_metadata.json
```

Verify the sealed release with:

```bash
taskset -c 0-7 env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:htt/src:htt \
.venv/bin/python -B -m scripts.r182.release \
  --output-package /tmp/htt_r182_owner_release_new \
  --verify-only
```

## Regression Check

```bash
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=.:htt/src:htt \
.venv/bin/python -B -m pytest -q -p no:cacheprovider \
  tests/r182 tests/r181 tests/r180 tests/r179/test_inference.py
```

## Next Priorities & Stop Conditions

- The bounded observational-methods CMB manuscript (`R179`–`R182`) is now reviewed by a fresh-context agent and sealed in `R182/publication/`. Do not reopen unchanged FFP fits to seek novelty claims; decisive cosmological novelty, worldwide priority, physical shear detection, all-Bianchi family inference, and measured `G_F` remain not established / not supported.
- Remaining R182 editorial gate: owner supplies personal author/affiliation/ORCID metadata and decides submission.
- Independent publication priorities once freezing R182:
  1. `R178` Bianchi photon–matter inverse problem (`R178_BIANCHI_PHOTON_MATTER_PAPER_20261205/`);
  2. `R176` sharp STF contraction geometry (`R176_R32_R175_METHODS_SYNTHESIS_20261205/`);
  3. `R170` RACS relative photometry (`R170_EXTERNAL_METADATA_PAF_AND_ANCHORS_20261204/`).
