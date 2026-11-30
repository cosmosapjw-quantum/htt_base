# R152 physical identifiability — coding handoff

Author scope: `htt/obsstat/physical_identifiability.py`, `scripts/r152/firas_identifiability.py`, `tests/r152/test_identifiability.py`.
Canonical writer: parent only. No canonical/remote mutation, Git push, native solver, or fresh reviewer was started by this subtask.
Theory authority: R152 R1–R10 published by the parent, R10 commit `df800eddd7aaa454cd974e629b660b261541244b`.
Historical source baseline: `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`.

## Completed implementation

The production module implements reusable SPD Cholesky whitening and SVD nuisance elimination; PSD exact/noisy decomposition with an explicit noise-free authority; data feasibility of `Fz=g`; source-typed estimable targets and conditional covariance; analytic residual-budget intervals with attaining state witnesses; and rectangular/rank-deficient ellipsoid fiber support with primal and, when finite, dual witnesses.

Numerical aliases return no target estimate/covariance. Input columns and supplied covariance are preserved. Numerical rank, exact physical rank, source qualification, and covariance interpretation remain distinct. `working_metric` produces `working_conditional_covariance`; it does not return a physical Pi or automatically qualify cosmological parameter uncertainty.

The adapter consumes the parent's `APPLICATION_SOURCE_LOCK.json` directly. It runs the inherited diagonal working metric and each explicitly locked published lag-correlation approximation as separate contexts. The new published correlation is constructed as `Q[abs(i-j)] * outer(sigma,sigma)` in the original 43-bin order. The printed rounded frequencies are preserved and are never used to interpolate lag correlations.

## Fixed API

```python
import numpy as np
from htt.obsstat.physical_identifiability import (
    RankPolicy, prepare_nuisance, ellipsoid_fiber_support,
)

plan = prepare_nuisance(
    B=np.array([[1.0], [1.0]]),
    C=np.array([[4.0, 1.0], [1.0, 1.0]]),
    covariance_semantics="qualified_covariance",
    source_metadata={
        "source_id": "declared_shared_nuisance_fixture",
        "frame_id": "same_frame",
        "observation_units": ["y", "y"],
        "nuisance_units": ["y"],
    },
    rank_policy=RankPolicy(),
)
answer = plan.solve(
    A=np.array([[1.0], [0.0]]), y=np.array([8.0, 5.0]),
    L=np.array([[1.0]]), state_units=["y"], target_units=["y"],
)
# answer['estimate'] == [3] to numerical precision;
# answer['covariance'] == [[3]] to numerical precision.

reduced = plan.reduce([[1.0], [0.0]], [8.0, 5.0], state_units=["y"])
same_target = reduced.target([[1.0]], target_units=["y"])
interval = reduced.interval([1.0], rho=1.0, target_unit="y")
```

Reuse a `plan` only when its B/C/source/unit/rank-policy context is identical. The adapter groups by hashes of B/C, reference temperatures, exact frequency array, fixed offset, center/order, frame label present in the FIRAS metadata, source table identity, and rank policy. All cached identities are recorded.

`FIRAS.json` does not encode a complete physical observer-frame identity. The adapter retains the explicit label `observer_frame_not_encoded_in_FIRAS_record` when absent. That does not obstruct reuse of identical numerical B/C, and does not qualify a common physical frame. Per-case `.npz`/`.json` hashes and original context remain attached.

### Semidefinite covariance

```python
exact_plan = prepare_nuisance(
    [[1.0], [1.0]], np.ones((2, 2)),
    covariance_semantics="qualified_covariance",
    source_metadata={
        "source_id": "same_error_in_both_observations",
        "frame_id": "same_frame",
        "observation_units": "y", "nuisance_units": ["y"],
    },
    noise_free_authority="model states epsilon1 equals epsilon2 exactly",
)
exact = exact_plan.solve([[1.0], [0.0]], [8.0, 5.0], [[1.0]],
                        state_units=["y"], target_units=["y"])
# z=y1-y2 and target covariance is exactly zero in this declared model.
```

The algorithm first retains the null-C equations, eliminates nuisance in those equations, and then profiles the remaining noisy nuisance. It returns `incompatible_exact_constraint` if `g` is outside `im(F)` at the declared numerical rank. If the rejected rank directions are themselves numerically nonzero, that ambiguity is reported instead. A singular sample covariance without authority raises; it is not promoted to an exact physical relation.

When explicit noise-free authority is supplied, the stated numerical covariance rank policy determines the assumed null stratum. The supplied eigenvalues, including small signed roundoff, and the norm of the covariance-model difference are recorded. Material negative eigenvalues raise. No source matrix is overwritten. A tiny positive-definite covariance without that authority stays positive definite if Cholesky succeeds.

### Fiber and anchor support

```python
support = ellipsoid_fiber_support(
    operator=[[1.0, 0.0]], rhs=[0.6], direction=[0.0, 1.0],
    center=[0.0, 0.0], shape=np.eye(2),
    source_metadata={
        "source_id": "declared_mathematical_disk_fixture",
        "anchor_id": "unit_disk", "anchor_authority": "supplied_example",
    },
    state_units=["dimensionless", "dimensionless"],
    target_unit="dimensionless",
)
# interval [-0.8, 0.8], upper witness [0.6, 0.8], dual parameter [-0.75].
```

For exact affine constraints in a PSD model, stack the prepared `F` and `M`, and stack `g` and `b`, when constructing a rho=0 ellipsoid fiber. For rho>0 the `ReducedModel.interval` routine supplies the anchor-free analytic residual interval. The ellipsoid routine is deliberately scoped to exact supplied constraints, rather than replacing the convex dual theorem with an uncertified optimizer.

Near the residual or anchor boundary the default output is `boundary_numerically_unresolved`. A named `boundary_authority` can explicitly select a known boundary stratum for an exact fixture or independently certified source. The returned residuals and assumption remain visible. This preserves the existing fixed-contraction consumer's conservative treatment of numerical boundary equality.

## Run the complete source-locked 33-case application

After canonical integration, the parent can run from the repository root:

```bash
PYTHONPATH=. python3 -m scripts.r152.firas_identifiability \
  --repo-root /home/cosmosapjw/Dropbox/bianchi/htt_base \
  --source-lock docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/APPLICATION_SOURCE_LOCK.json \
  --output-dir docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C8_FIRAS_IDENTIFIABILITY
```

The output directory must be fresh. Omitting `--case-id` requires the locked FIRAS case set to match every job in the locked R151 PLAN exactly. `--case-id` is available for a declared subset and the result reports both selected and total counts. Two covariance contexts and 33 selected templates yield 66 per-template records. They remain separate source-conditional fits; the adapter does not fit a mixture of family templates.

Outputs are `FIRAS_IDENTIFIABILITY.json` and `FIRAS_IDENTIFIABILITY_MATRICES.npz`. All returned numerical arrays are plain JSON lists in the report, with finite-number serialization enforced. The `.npz` preserves source A/y and B/C group matrices. The adapter refuses an existing output directory.

Source verification checks the byte SHA and available size of each consumed historical file, exact released frequency/residual/sigma/Galaxy arrays, the stored additive model identities, the reference-temperature offset, the current executing spectral implementation hash, and the covariance source's table binding. It selectively verifies dependencies actually used by this adapter, rather than reading unrelated large FIELDS or P1 arrays from the shared lock.

## Verification actually completed

Command:

```bash
PYTHONPATH=/workspace/scratch/02aa08850d00/r152_code python3 -m pytest -q \
  /workspace/scratch/02aa08850d00/r152_code/tests/r152/test_identifiability.py
```

Result: **34 passed**, exit 0, with one existing anyio/pytest deprecation warning. Tests include shared nuisance covariance 3 versus diagonal replacement 5; dependent versus independent nuisance; coordinate invariance; singular zero-variance contrasts; exact/noisy nuisance calibration; inconsistent zero-noise data; zero covariance; rotated PSD constraints; near aliases; tiny nonzero targets; zero dimensions; affine interval witnesses; rank-deficient and boundary anchor fibers; dual witnesses; typed source/units; serialization; two-metric adapter reuse; source corruption; relocked but semantically altered sigma; missing PLAN cases; and ordinal lag construction.

The initial execution found six serialization failures after 20 passes because NumPy Boolean boundary flags were not JSON serializable. Central numeric conversion fixed that implementation defect. A separate numerical inspection found that testing a nearly zero `H=LZ` against its own norm could spuriously lose an exactly observed target. The guard now scales by the original L-row norm, while retaining relative scaling for genuinely tiny targets. A direct discriminator confirms this correction. No physical or historical acceptance threshold was changed.

The finalized production adapter was also executed on three original R151 cases with the exact parent's source lock SHA `fe471ec8ccd3646bff1a91759bda7ed1d8668a8f9e7b118a2103459ea9c30b73` and published correlation source SHA `b667e30f27bc380ee6112b85a2ce884f81713c04a8d9ff065fc83ad14c914580`. It produced 6 records using 2 whitening preparations, reused 4 times. Both FLRW results remained numerical aliases with no amplitude returned. The four VIh/VIIh working targets were numerically estimable at the declared rank.

The maximum fixed-template nuisance-projection norm disagreement was `1.4210854715202004e-13`. Diagonal parity uses the exact historical scaled least-squares expression. Correlated parity uses independent Cholesky plus QR elimination. The prescribed comparison was rtol `2e-11`, atol `1e-11`. This verifies these numerical projections; it is not a calibrated observational likelihood test.

Final local source result:
`/workspace/scratch/02aa08850d00/r152_identifiability/production_replay_3_final/FIRAS_IDENTIFIABILITY.json`, SHA256 `3edd4535cb00bc8aa180f23c6eb387c2298504a4bd04e3d531f2fc61a80d24e9`.

The complete 33×2 canonical execution is handed to the parent. It was not run by this subagent. Historical inputs, native solver outputs, original scientific acceptance states, and unrelated working-tree rows remain unchanged by this work.

## File identities

The machine-readable receipt is `identifiability_handoff/CODING_RECEIPT.json`.

| File | SHA256 |
|---|---|
| `htt/obsstat/physical_identifiability.py` | `631d88bc95683b249663434eb0b886501cbe68b59db0effbd63450567820206d` |
| `scripts/r152/firas_identifiability.py` | `dc011313566029d60a79e99d759a7a884067817216166dfd39ca596e712773a1` |
| `tests/r152/test_identifiability.py` | `b2376576f9a74ad28b65e3781121d3598ae24a5dec0a8cbb7af15a97fcac9714` |
