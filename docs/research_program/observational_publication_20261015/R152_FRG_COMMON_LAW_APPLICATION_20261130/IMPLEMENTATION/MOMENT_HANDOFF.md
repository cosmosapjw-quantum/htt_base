# R152 moment implementation handoff

The three owned code files are frozen for parent integration. No canonical repository file, remote output file, native job, or Git ref was changed by this contributor.

## Implemented surfaces

`htt/obsstat/moment_realization.py` implements exact real rational and explicit float16/32/64 binary conversion, exact PSD decisions with negative vectors, support-free shifted-kernel realization, singular compact-interval Schur extension, and rational G,T,V operator certificates. Polynomial certificates preserve `full_carrier_status=not_established` and `native_positive_law_status=not_inferred`.

It also implements exact symbolic verification of one shared atom/weight list against M0…M6,B3,B4; numeric candidate diagnostics with separate statuses; conditional matrix occupation envelopes; exact screen contraction; and affine coordinate/screen transport. General alpha with B3/B4 is rejected because the carrier is closed under a pure shift only. The exact same-carrier ambiguity fixture verifies both positive laws and their distinct H1.

Input validation rejects bools, undeclared floats in the rational path, complex values, nonfinite values, float128/longdouble in the binary path, and exact asymmetry. No clipping, symmetrization, gray renormalization, or approximate rank threshold occurs. Rational strings accept integer ratios only and are never evaluated as code.

`ExactLimits` bounds degree, matrix/Hankel size, atom count, rational bit size, and a cooperative wall budget. A single SymPy solve is not hard-preempted; the limit is checked before/after it and between bounded steps. Core certificate routines return `unresolved_resource_limit`; invalid inputs raise `MomentInputError`. Transformation utilities may raise `ResourceLimitError` directly. Default p≤3 and Hankel dimension≤12 cover the R151 consumers. SymPy is a lazy dependency and was observed installed on the actual device.

`scripts/r152/native_moment_application.py` validates the R152 source lock, exact pinned C8 report SHA, selected input identity, and every current FIELDS file. It recomputes one previous negative polynomial for each of the 29 prior jobs using direct Fraction arithmetic and applies the exact production classifiers to the 14 selected rays of the four remaining jobs. Selected coverage must equal the prior unresolved selected-ray sets; empty or partial selected input cannot produce a completed result. Output preserves the full3D/reduced distinction, exact coefficients/operators, independent Fraction checks, and the absence of native support/full joint witness/continuum inference.

## Executed verification

Final code test command:

```bash
PYTHONPATH=/workspace/scratch/02aa08850d00/r152_code python3 -m pytest -q \
  /workspace/scratch/02aa08850d00/r152_code/tests/r152/test_moment_realization.py \
  --junitxml=/workspace/scratch/02aa08850d00/r152_moment_math/CODING_TEST_RESULTS.xml
```

Result: **exit 0, 35 passed in 1.15 seconds**. The one warning comes from the environment's AnyIO pytest plugin using a deprecated pytest alias. All three Python files were also parsed by `ast.parse` successfully. Tests cover mathematical discriminators, singular and zero cases, exact input identity, invalid types, resource results, same-witness ambiguity, numerical-only status, conditional envelope premises, and adapter source-tamper/coverage rejection.

Production local selected-ray execution: 14/14 raw full3D negative witnesses, 14/14 reduced rank-8 exact operator certificates, and all 14 negative signs independently reproduced by Fraction. Wall time was 4.49 seconds. Full evidence: `CODING_SELECTED_RESULTS.json`.

The actual device executed the production module and adapter read-only from in-memory source using `.venv/bin/python -B`. It read the canonical R152 SOURCE_LOCK and THEORY/SELECTED_NATIVE_INPUTS, verified all **33 FIELDS** identities, recomputed the **29 prior scalar negative polynomials**, and obtained **4 further jobs with selected full3D negatives** plus **14 reduced rank-8 witnesses**. Wall time was 4.96 seconds. Runtime: Python 3.12.3, NumPy 2.5.4, SymPy 1.14.0. Receipt: `CODING_DEVICE_NATIVE_RECEIPT.json`. No remote files were written by this execution.

The device smoke used module SHA `50da38d30834c70350e5adb6cbc2719e2cf67925c7010027b402923484841d39`. Afterward, two targeted changes added a matrix-dimension check before exact conversion and an exact zero-mass shortcut for floating envelopes that would otherwise overflow. The final 35-test run covers those changes. All native matrix dimensions satisfy the new guard; the envelope path is not called by the native adapter. The final source hashes are recorded in `CODING_HANDOFF.json`; the device receipt's original identity is preserved.

## Canonical output generation after integration

From the canonical repository, the parent can generate the complete persistent native report using:

```bash
.venv/bin/python -B -m scripts.r152.native_moment_application \
  --repo-root /home/cosmosapjw/Dropbox/bianchi/htt_base \
  --source-lock docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/SOURCE_LOCK.json \
  --selected-inputs docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/THEORY/SELECTED_NATIVE_INPUTS.json \
  --output-dir docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_NATIVE_MOMENTS
```

The output directory must be new or empty. It receives `NATIVE_MOMENT_APPLICATION.json` with all exact witnesses/operators and `REPORT.md`. Source files remain read-only. This is report generation from preserved arrays, not a native campaign.

## Scientific scope retained

There is a selected stored-full3D negative witness for every one of the 33 jobs after combining validated old and new witnesses. This is not an all-ray classification. Reduced positive results concern only the named 14 rays and their declared exact contractions. No supported native temperature interval, B3/B4 joint measure, continuum positivity, error cause, or change of science acceptance is inferred.

The new normalized negative magnitudes span 1.0590e−77…1.5191e−15 in the raw-u coefficient norm. Eleven of fourteen are at or below unit-scale binary64 epsilon; the maximum is approximately 6.84 epsilon. The result records this as context rather than a forward-error bound or attribution to roundoff.

No additional review tree was opened. The current PhysMath 1.3 coding scope and integrated policies were used. Parent owns canonical integration, stage pushes, and the programme-wide acceptance decision.
