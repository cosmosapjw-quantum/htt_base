# R165 — Joint observational analysis and publication assessment

Date:2026-12-03(Asia/Seoul). Baseline:`2da8f5a1879fa1eda58fc5e281150c936abd879f`. Branch:`research/r162-frg-observable-closure-20261202`.

**Conclusion:** actual cross-data analysis supports a bounded same-source radio empirical contribution. Decisive new cosmological novelty is not established. The canonical-correlation envelope's general theorem priority is superseded by established prior work. No theory manuscript, BASS solver or new observational download is included.

## Start here

- [Korean results and publication assessment](RESULTS_KO.md)
- [Executed R1–R10/C1–C10 ledger](LOOP_LEDGER.md)
- [Two post-loop scientific revisions and stopping decision](REVISION_LOG.md)
- [Claim provenance](CLAIMS.json)
- [Local coding-agent prompt](LOCAL_CODING_AGENT_PROMPT.md)
- [Adversarial novelty review](ADVERSARIAL_NOVELTY_REVIEW.md)

## Reproduction and validation

Implementation: `scripts/r165/`. Scoped suite:`tests/r165/`.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m scripts.r165.run_all \
  --output-dir /home/cosmosapjw/htt_r165_replay
```

Use the existing canonical checkout. The runner uses its current interpreter for core analyses and installed `/usr/bin/python3` for CAMB. There is no installation or observational acquisition step. Original evidence is retained when replaying to a new directory. Optional `--initial-state /home/cosmosapjw/htt_r165_session_20261203/STATE.json` checks preservation of this session's pre-existing dirty files.

`RUN_MANIFEST.json` records11actual jobs, source hashes, exact commands, output and log hashes, exit codes,34test results, and original dirty-state preservation. `RUN_MANIFEST_PASS1.json` preserves the first complete core run; `RUN_MANIFEST_BEFORE_NPZ_GUARD.json` preserves the pre-final-provenance run. These are execution receipts, not scientific truth certificates.

Independent review records: `INDEPENDENT_CORE_REVIEW.md`, `INDEPENDENT_ADDED_REVIEW.md`, `INDEPENDENT_FINAL_REVIEW.md`. Literature and derivations: `LITERATURE_REVIEW.md`, `LITERATURE_SOURCES.json`, `STATISTICAL_DERIVATION.md`, `THEORY_AND_CONTRACT.md`, `EXTERNAL_CODE_PROVENANCE.md`.

## Key numerical artifacts

| Artifact | Content |
|---|---|
| `CALIBRATION.json` | fixed-Gaussian/Wishart synthetic calibration and invalid-reference counterexamples |
| `RADIO.json` | same-source spectral contrast,42configurations,20,000paired block draws,flux holdout |
| `RADIO_COUNT_SCATTER.json` | three frozen empirical-CDF models,250folds,100/200mJy scores |
| `RADIO_COUNT_TRUNCATED.json` | two frozen properly truncated Gaussian models,500accepted fits,all folds and failures policy |
| `PANTHEON.json` | four endpoints,full covariance,CID/sky/radial prediction,nuisance/prior sensitivity |
| `PANTHEON_SOURCE_AUDIT.json` | covariance-semantics checks and host-candidate/reconstruction lineage ledger |
| `CAMB_LINEAR_PV_COMPONENT.json/.npz` | fixed-reference linear velocity component and numerical/units checks |
| `SDSS_PARENT.json` |256L-PICOLA parents×8views,parent-heldout ranks and matched leakage controls |
| `PLANCK.json` | aligned same-ID component differences and conditional heldout ranks |
| `INTEGRATED_RESULTS.json` | estimand-specific covariance effects and both count-model comparisons;no joint p-value |

All results retain their sampling-law qualifications. Negative results remain part of the main evidence. Two substantive revisions are complete; no further automatic model search is authorized by this handoff.
