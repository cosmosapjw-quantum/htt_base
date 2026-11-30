# R151 higher-moment spectral application implementation plan

**Goal:** Produce new direct M0..M6 Bianchi/REC/REI observer predictions and actual channel responses, separating source, representation, time and angular effects.
**Architecture:** An htt_base-owned patch is applied only to a byte-pinned private source extraction. Its native executable retains the old geometry/recoil solve and extends the independent spectral replay. Python imports full signed tensor moments and produces stable raw/centered order2/4/6 frequency and HFI fields.
**Tech stack:** existing Rust/nalgebra/native harmonic/SDIRK2 kernel; Python/NumPy/SciPy/astropy; existing compiler and locked Cargo cache.
**Spec:** R3.md and R5_DERIVATION.md; exact source/build surfaces in NATIVE_FEASIBILITY.md.

## Global constraints

Use the existing research checkout and branch, one canonical writer, and exact stage paths. Producer working files and original60science acceptances remain unchanged. Reuse the exact R150 source/geometry/late-tail inputs. Cold spectral replay adds no thermal redistribution or spectral feedback. Initial higher moments vanish; all screen/frame factors and the fixed number/energy carriers remain. Keep signed defects and failed attempts, without clipping or silent fallback. Each stage publishes only its validated changes; all20pushes are verified against GitHub.

## File and interface map

| Path | Responsibility |
|---|---|
| scripts/r151/native/ and native_patch.py | Exact hash-checked consumer source delta and lower-triangular Rust extension |
| scripts/r151/build.py | Reuse pinned crate/include/Cargo extraction; build native binary; record original/patched/binary identities |
| htt/obsstat/spectral_moments.py | Stable Planck derivatives, exact finite recentering, raw/centered multi-order spectra and conditional bounds |
| scripts/r151/native_io.py | Import9carriers, preserve native lower-order definitions and build full moment arrays |
| scripts/r151/plan.py, campaign.py | Immutable source/job plan; bounded two-worker execution, nonoverwriting attempts, input/output checks |
| scripts/r151/analyze.py, bandpasses.py | Moment/PSD diagnostics, frequency IQU and signed harmonics, actual complete HFI response |
| scripts/r151/firas.py | Optional compact official43-row monopole acquisition and honest descriptive diagnostic |
| scripts/r151/aggregate.py, convergence.py, plot_results.py | Paired source, order, resolution and coarse-ray comparisons; portable tables/figures |
| scripts/r151/closeout.py | Verified source/binary/result backup, narrowly owned cleanup and runnable analysis handoff |
| tests/r151/ | Meaningful algebra, parser, numerical, integration and regression checks for new surfaces |

The moment Python interface uses shape(order+1,nray,3) for I/Q/U, with frequency evaluations returning(nfreq,nray,3). Full screen moments have shape(order+1,nray,3,3). The scalar intensity center is M1_I/M0_I; it is common to I/Q/U and leaves polarized C1 intact. A dictionary of orders2,4,6 shares derivative evaluations. Complete signed RIMO transmission and flags are retained; frequency-zero complete integrands use their exact zero limit. Reuse R150 outward meridian dyad and ell<=8 projection.

## Bounded execution and comparisons

Main jobs are VIh and VIIh actual/raw/actual+REI at2048steps,l12 plus oneFLRW control:7. Resolution work compares4096/l12,4096/l16,8192/l16 for eachgeometry, with the actual source baseline reused. Paired raw/REI changes are measured at4096/l16 and8192/l16. The R150 late-tail gap is addressed with he25/he35 at4096/l16 and8192/l16. Spectral-only l20 replay atfixed4096/l16 background distinguishes replay angular error. A4x8 direct-ray replay forVIh/VIIh compares to the existing temperature-mixture reference on its own angular grid. These named additions yield33distinct planned native jobs; reuse identical job inputs rather than repeat.

Use at most2native workers and2Rayon threads perjob, single-thread BLAS. Per-job timeout600seconds, preserve unsuccessful attempt evidence, and never interpret a timeout as a physical counterexample. Source schedules are not inferred from R150 aggregatehistory; native reruns generate the missing exact microevent sequence.

## Ten coding stages and acceptance

1. **C1 baseline:** freeze the actual R150 comparators and input SHA, numerical parity criteria and this feature's physical scope. Test targets are unchanged geometry/LOS arrays and B3/B4/M0..M2 with justified existing-scale floating tolerances; do not use relative error against a zero FLRW field.
2. **C2 formula/input map:** materialize verified input references, private patch/build recipe, response/source manifests and full carrier import contract.
3. **C3 numerical design:** implement stable derivative/recentering functions and explicit kernel tests, high-order streaming/collision design, and bounded raw/central reconstruction.
4. **C4 execution plan:** create and validate the33-job DAG and result contracts; finish actual build and its source identity before execution.
5. **C5 full feature path:** implement native import, observer/HFI analysis and nonoverwriting runner; execute a small integration witness before releasing the production group.
6. **C6 implementation verification:** run selected Rust/Python tests and7main native jobs; verify lower-order parity against matching R150 files and finite new moments.
7. **C7 physics:** analyze new moments, frame congruence, FLRW, source differences and actual channels; compare explicit finite mixtures at their own grid and optionally the compact FIRAS monopole.
8. **C8 convergence:** complete named time/angular/source/tail/order comparisons and a matched output kernel benchmark. Successive-order differences are diagnostics; conditional moment bounds retain their premises.
9. **C9 independent review:** one fresh-context pass on physical conventions, numerical stability and changed code; fix concrete findings and selectively rerun affected checks.
10. **C10 delivery:** consolidate measured results and60nodeanalysis handoff; verify20stagepushes, archive/resumability and preservation; clean only new owned scratch.

## Concrete review targets

Use exact signs for Doppler temperature and inverse boost; preserve polarized first central moments; distinguish a changed arbitrary reference from a new expansion center; include gray M0 and signed detector response; reject stale/malformed input and incompatible frame; retain finite-band Gram negatives. Very small VIIh scalar changes need absolute and paired-resolution evidence. A true positive underlying measure is an assumption for spectral bounds, not a consequence of a finite Gram test.

The user's request already authorizes this complete implementation and publication sequence. Execution follows the project's single-checkout and bounded-review policies; no extra approval or worktree is required.
