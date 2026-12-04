# R177 all-Bianchi frame and five-view research

Read `DECISION_REPORT_KO.md` for the research decision and `THEORY.md` for the consolidated definitions, derivations, proof and counterexamples. `LOOP_LEDGER.json` records R1–R10 and C1–C10 actual outputs, five bounded repair passes and the final meta audit. `DECISION.json` is the machine-readable claim ceiling. `HANDOFF_LOCAL_AGENT.md` is directly copyable.

## Results and provenance

- `GEOMETRY_RESULTS.json`: 16 Bianchi metric strata, admissible dust constructions, scalar inversion and positive/excluded/boundary/overlapping shear-jet examples.
- `FULL_HISTORY_RESULTS.json`: exact nonisometric DEC pair, bounded characteristics and necessary massless-source trace condition; see independent proof/oracle in `review/full_history/`.
- `FIVE_VIEW_RESULTS.json`: frozen 5-product joint occupancy, historical FFP split scores, explicit boost-completion scope, finite Kasner G_F and local rates.
- `EXTERNAL_CONTROLS.json`: two small versioned model inputs, common operator and shared-template perturbation.
- `ACQUISITION.json`, `ACQUISITION_REPLAY.json`: initial 410127-byte download, pinned-byte cache replay, HTTP and source identities. Raw inputs remain outside Git in `/mnt/extdrive/htt_r177_minimal_public`.
- `EXECUTION_RECEIPTS.json`, `EXECUTION_FINAL.json`, `validation_*.stdout/.stderr`: actual commands, exits and local wall times; no general speedup claim.
- `review/`: independent oracles, initial failed candidate for reproducibility, review and targeted repair closeout. The archived initial candidate is not production code.
- `cas/`: same-contract independent four-axis algebra, scripts and raw transcripts. `ADJUDICATION.json` controls canonical eligibility; standalone axis receipts do not override it. Canonical status is CAS_BLOCKED because the ordinary Sage preflight triggers a stalled editable rebuild.
- `SOURCE_REUSE.json`, `construction/`, `literature/`: verified RKTE/HTT lineage, stage-specific constructor notes, primary comparisons and sources. Earlier constructor notes use rate terminology that is superseded by the consolidated finite G_F definition in `THEORY.md`.
- `R177_SUMMARY_FIGURE.png/.pdf`: physical threshold, finite transport and shared-sky perturbation panels. The controls do not constitute Bianchi inference.
- `BASELINE.json`, `MANIFEST.json`, `PRESERVATION.json`: start identity, delivered file identities and unchanged prior work.

## Reproduction

From the existing htt_base checkout, set `PYTHONPATH=.:htt/src:htt`, `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, and prefix commands with `taskset -c 0-7`. Use `.venv/bin/python -B`.

```sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/r177
.venv/bin/python -B -m scripts.r177.run_geometry --output /tmp/r177_geometry.json
.venv/bin/python -B -m scripts.r177.coasting_history --output /tmp/r177_history.json
.venv/bin/python -B -m scripts.r177.run_five_views --repo . --output /tmp/r177_views.json
.venv/bin/python -B -m scripts.r177.acquire_minimal --cache /mnt/extdrive/htt_r177_minimal_public --receipt /tmp/r177_acquisition.json
.venv/bin/python -B -m scripts.r177.run_external_controls --repo . --cache /mnt/extdrive/htt_r177_minimal_public --output /tmp/r177_external.json
```

The external-control command additionally needs the already reduced R175 cache `/tmp/htt_r175_reduced`, verified by the frozen common-mask SHA. It fails explicitly if that cache is absent; it does not silently read or download new full-resolution maps. The source-backed five-view runner uses exact baseline Git blobs and legacy API hashes.

No publication-branch merge, paper submission, changes to R165–R176 evidence, R78 scientific acceptances, PR backlogs or BASS/native solvers are included.
