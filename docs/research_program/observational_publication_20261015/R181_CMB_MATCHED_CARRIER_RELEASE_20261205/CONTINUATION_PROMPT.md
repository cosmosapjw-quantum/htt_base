# Local coding agent after R181

Repo /home/cosmosapjw/Dropbox/bianchi/htt_base; branch research/r162-frg-observable-closure-20261202.
Baseline R180 a679ba4c6454d04934c027dc73779c230a1510bb.
Read actual HEAD/tree/status and R181/MANIFEST.json; do not assume a stale head.
R181 package: docs/research_program/observational_publication_20261015/R181_CMB_MATCHED_CARRIER_RELEASE_20261205/.
Read RESEARCH_AND_REVIEW.md, RESULTS.json, R178_RECOVERY.json, PRESERVATION.json, publication/DECISION.json and publication/MANIFEST.json.

Preserve R165-R180 and sealed R181. Do not rerun old R180 in-place editor; it does not reseal its manifest. New author-supplied metadata only; build R181 release in a fresh destination. No main merge, force push, automatic paper submission, raw-data acquisition, new generic audit loop or changes to R78 DAG/backlogs.

Use taskset -c 0-7, OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:htt/src:htt .venv/bin/python -B.
Relevant regression: -m pytest -q -p no:cacheprovider tests/r181 tests/r179/test_inference.py.
Reproduce with -m scripts.r181.release --output-package /tmp/htt_r181_owner_release_new --metadata /path/to/owner_metadata.json (destination must not exist); verify with --verify-only and same output-package. Omit metadata only for placeholder proof. Do not modify sealed parent or its manifest. Source root may be relocated, inputs use relative paths and pinned hashes. If changing editorial content, use a new scoped revision, not mutate frozen package.

Established: common 12D cutoff 23.823892969856747; fixed zero additive octupole minimum 4.85031114200118; radius 192.47456704117707 microK; free12 projection radius 213.06244921189835; separate 5D marginal radius 155.11853138589686. F accepts all eight sampled shifts, 12D signed rejects five from 200 to 10000. Keep different score cutoffs and slice/projection definitions. The 12D slice does not guarantee coverage conditional on observed octupole. Bianchi I physical direction changes; fixed-axis endpoint exact, forward remainder <= exp(b)b^2, b=||B||op<=sqrt(2/3)||B||F. At linear 5D and fixed-O radii the uniform sky temperature bounds are 0.003512828 and 0.005408539 microK; not nonlinear inverse or masked-estimator guarantees. No physical detections, family selection or measured G_F.

R178: 31 committed source blobs match manifest. Seven verified recovery copies at /home/cosmosapjw/htt_r181_r178_recovery_20261205 (see R178_RECOVERY.json). Existing 7 zero-byte dirty paths deliberately preserved. If owner expressly approves restoring them in primary checkout, first check they are still exactly zero and recover bytes against pinned R178 commit, never overwrite nonzero/new changes; record a new preservation baseline, not a retroactive rewrite of R179/R180 snapshots. Seven original science tests passed using pinned blobs. To run safe recovery check, -m scripts.r181.recover_r178 --output /tmp/r178_recovery_check.json. Do not invoke historical R178 paper builder as an automatic repair. Extdrive probe stalled; internal copy verified; external destination not certified.

Final scoped pytest 21 passed; R178 recovery 7 passed; R181 publication 19 sealed entries, 7 pages. Native fresh-context review unavailable, do not relabel computational cross-check as an expert review. Next: one bounded fresh reviewer if available, owner metadata and journal decision. Scientific new work only with actual upstream common-bias model/qualified response; no repeated unchanged fits. Return exact new revision/tree, preserved changes, tests and a directly copyable handoff.
