# R151 R3/R4: native higher-log-moment application feasibility

## Scope and actual inspections

This is a read-only source/format/build feasibility result for applying BASS, REC,
and REI to `htt_base`. No producer working files, canonical `htt_base` files, run
roots, Git refs or science acceptances were changed. No native solve or build was
executed by this task.

Skill context actually loaded: PhysMath Research Loop 1.3.0 `SKILL.md`,
`references/THEORY_LOOP.md` (selected R3/R4), and
`references/POLICY_INTEGRATION.md` from
`skill://plugins_6acdfbba921881919e0c17843706aef4/physmath-research-loop`.
The concrete task boundary is source-grounded construction alternatives and a
minimal implementation map. It does not admit new scientific or no-go claims.

Read pinned BASS commit `75655a24540323b3668d3c2998d3de440ea37118` with
`git show`, and read existing `htt_base` R145 build and R146/R150 invocation/import
code. Parent is responsible for checking the current producer branch heads and
their crate-tree identities.

| Pinned source | SHA256 |
|---|---|
| `_rustcore/src/homogeneous_sky/spectral.rs` | `c22191bd87842331cd8dd6c479b70d480d343d99a2f112c72fcbefec7f13c0d3` |
| `_rustcore/src/homogeneous_sky/field.rs` | `5fce8d5e70f28868b8e01c6e6c40f1c655ead482ccd566f7075e0ae6970d7a82` |
| `_rustcore/src/kinetic/lie_hierarchy.rs` | `2fb8fdd9023def93b62f6db4e66f2097a31765be1b57413903c00bfe82d9bd50` |
| `_rustcore/src/homogeneous_sky/replay.rs` | `4621eaf82887103950374b98cfd71097568f5328edfc37ddc350984ce1efd034` |
| `_rustcore/src/homogeneous_sky/frequency_dual.rs` | `d6502290af58119d7baba434cf74bf15655658a98b91d6c6848851f47806236d` |
| `_rustcore/src/kinetic/lie_history.rs` | `8e2ed2c78ebbca79f7923a552ee4317380f967c331f78980468b10fd27f018fd` |

The three corresponding spectral/replay/frequency-dual files in the local R150
source cache have exactly the same bytes. Existing native binary is
`/home/cosmosapjw/htt-r148-consumer.9b1p9gs0/binaries/homogeneous_sky`,
SHA256 `ddc43f13b1576a5939e72ffcc26533d761fa9523948322c33524404305e90667`.

## Recommended construction

Extend the **independent cold-Thomson spectral replay** to
`[B3, B4, M0, M1, ..., M6]` on the same accepted geometry and collision schedule.
Implement it in an `htt_base`-owned module or patch applied to a verified private
source extraction. This is a consumer extension: the producer repositories and
the geometry/recoil/REC/REI solver remain unchanged. Preserve the original
five-carrier module as the independent low-order comparator if practical.

The existing module already contains the needed closed equations. For
`u = log(T/T_emit) + eta`, normalized dimensionless coherency measure `q`,
`M_k = integral u^k q`, and `B_p = integral exp(p u) q`:

1. A Doppler or geometric temperature shift `s` transforms
   `M'_k = J [sum_{j=0}^k binom(k,j) s^(k-j) M_j] J^T`.
   Doppler `s=log D`; geometric `s=log_energy + delta_eta` and `J` is the
   recorded screen rotation. `B'_p = exp(p s) J B_p J^T`.
2. In the electron rest frame, each moment obeys the **same** Thomson matrix
   collision operator. The implicit solve is currently one 6-by-6 matrix with
   five right-hand sides; nine right-hand sides supply all moments through six.
3. On the harmonic grid, streaming is exactly triangular:
   `dM_k/deta = A_0 M_k + k R_tilde M_(k-1)` where
   `R_tilde = -Sigma_ab e^a e^b`. No `M_(k+1)` enters.

Consequently, carrying moments through six does not require a temperature grid,
temperature redistribution, a fitted closure, or inference of unobserved high
moments from the old five fields. The lower moments should be preserved to the
existing floating-point accuracy. This exact finite-order closure concerns the
cold elastic model; reconstruction of a full frequency spectrum from a finite
Taylor series still has a remainder and cannot become an exact spectrum merely
by labelling order six.

## Exact source-to-implementation map

| Surface | Existing implementation | Minimal consumer extension |
|---|---|---|
| `spectral.rs::Bundle` | five 3-by-3 screens, emission `[P/2,P/2,P/2,0,0]` | nine screens, seven log moments; initialize all higher moments zero |
| `Bundle::boost` | explicit degree-two binomial | generic checked finite binomial shift; retain B3/B4 powers and solid-angle `D^-2` |
| `Bundle::geometric` | `advance_ray`; degree-two shift | same characteristic/rotation, binomial moments through six |
| `implicit_increment` | `SMatrix<6,6>` plus `SMatrix<6,5>` | same lhs; nine RHS, same SDIRK2 increment structure |
| `collide` | boost-to-rest, solve, boost-back of increments | extend both shifts; never reuse the B4 source for higher moments |
| `Sample::from_bundle` | `screens[5]`, existing B3/B4, variance/y, primary/Gram minima | preserve old definitions and add `screens[9]`; diagnostics can add even-moment and degree-three block-Hankel minima |
| `HarmonicMoments` | B3/B4 plus `[HarmonicSky;3]` | B3/B4 plus `[HarmonicSky;7]` |
| `field.rs::HarmonicSky::stream_log_triplet` | fixed array three, delegates to LieHierarchy | new const-generic method or separate seven-moment method; old method remains usable |
| `lie_hierarchy.rs::stream_log_triplet` | RK4 of exact triangular generator, fixed array three | generalize dimension; preserve actual stability/step-size scope and inspect high-order transient accuracy |
| example `homogeneous_sky.rs` | invokes solve then spectral replay, writes 5-carrier samples/modes | add opt-in higher-moment consumer replay/output after the same solution; separate filenames and clear order metadata |

`Photon` fields and helper `boost`, `pack`, `recoil::gain_map`,
`HarmonicSky::with_carrier` are not all public. An external consumer crate cannot
simply import all internals. The smallest maintainable integration is an
`htt_base`-owned module installed in the private exported crate by a hash-checked
builder, with only a few precise API-internal edits. This is preferable to
reimplementing the geometry, spin harmonics, normalized collision kernel, and
screen transport solely to avoid private visibility.

## Data availability and replay boundary

R150 `NATIVE.npz` stores arrays `normal`, `observer`, `history`, `diagnostics`,
`alm`, `cl`. These contain final five-carrier fields and scalar/invariant
histories, **not** the accepted `StepRecord` event sequence. Inspected archive
members include diagnostics/species/lie constants, native modes, spectral
history and final fields, stdout/stderr. They likewise do not serialize the
micro-collision events.

`StepRecord` is public and contains `left`, `right` `RayNode`s plus `first` and
`second` vectors of `CollisionEvent`. A `RayNode` contains eta, shear, n, a,
rotation, Hubble ratio, energy fractions and constraint diagnostics. Each
collision event has depth, beta, gain map, scheme and bolometric source tensors.
The new spectral replay recomputes its own gain normalization and sources; the
needed inputs are geometry, depth, beta, and collision scheme, not the saved
bolometric sources.

Therefore an exact higher-order calculation needs a fresh native schedule run,
unless a new exact schedule serialization is introduced. Reconstructing micro
events from a final history is not equivalent. A useful optional application
optimization is to save the exact event/geometry schedule once and then support
replay-only changes of spectral order/angular grid. This is a separate file
contract, with input/source hashes; it is not a reason to delay the minimal run.

## Existing build and CLI path

`scripts/r145/build.py` already provides a working source extraction design:

- export verified BASS `_rustcore`, REC `rust/rec_microphysics`, and REI
  `rust/rei_microphysics` Git trees;
- preserve BASS generated/runtime Type-II trees and the twelve REI include files;
- verify original Cargo files, then apply the R120 exact Cargo overlays;
- add the new `htt_base`-owned module/example into the private extraction;
- `cargo build --offline --locked --release --manifest-path .../Cargo.toml
  --target-dir .../target --example ...`.

Observed environment commands exited zero:
`rustc 1.99.0 (b940084d7 2026-09-28)` and
`cargo 1.99.0 (5f94df478 2026-08-27)`; Cargo registry cache exists. A fresh
consumer build remains **NOT_RUN** in this feasibility task.

Exact R150 physical CLI contract is in each `RESULTS/.../RUN.json` argv. The
representative VIh run uses eta_end `7.3783837129967145`, steps2048,
feedback=recoil, collision=sdirk2, lie-update=congruence, omega-lambda
`3.610288143119805e-10`, dust-fraction `.6813875213068796`, baryon-fraction`.157`,
neutrino-fraction`.4082846699067635`, nH_emit`778539276.2839901` m^-3,
H_emit`9.513811410961976e-14` s^-1, host observer, harmonic lmax12/grid15x30,
table ionization from the preserved geometry-matched REC baseline and declared
REI intervention/tail. The native spectral route is separately
harmonic/lmax12/grid15x30. Use the full saved argv, not this prose, as the source
of values; replace only new executable/output location and new extension flags.

## Minimum meaningful comparisons

1. Same physical job: unchanged accepted geometry and native bolometric/LOS
   fields, B3/B4/M0/M1/M2 against R150 exact inputs. The extension does not feed
   higher moments into the physical solve. Compare semantic/numerical identity,
   not unrelated elapsed-time lines or whole binary identity.
2. Synthetic monochromatic screen: exact finite boost and inverse, pure
   temperature shift moments, zero anisotropy/FLRW, zero collision depth.
3. Native higher moments: finite values; signed diagnostics, even moments and
   block-Hankel constraints without clipping. Harmonic truncation does not
   guarantee positive measures even if the continuum model does.
4. HFI spectral maps: compare truncation orders2/4/6 from the **same** native
   seven-moment fields and geometry/source. This measures omitted-order effects;
   it is distinct from time/angular convergence and from an observational error.
5. Paired REC/REI interventions: use intervention-minus-baseline at matched
   resolution before comparing resolutions. A whole-field error cannot alone
   certify a much smaller difference.

## Alternatives and choice

- **Seven log moments (recommended):** direct extension of exact closed cold
  hierarchy, avoids the observed temperature-grid spread, moderate 9/5 carrier
  cost. High-order spectral Taylor remainder still needs its stated assumptions.
- **Direct frequency union/projected/dual replay:** already available, but
  adds a frequency grid/remapping and independent resolution problem; useful as
  a later discriminating check, not guaranteed to remove the current diffusion.
- **Temperature grid refinement:** preserves positivity and number/energy but
  current nodal spread is large; 64-to128 convergence is slow. It does not
  provide a cheap solution for signals many orders below the diffusion floor.
- **Ray-only higher moments:** simplest extension and useful independent
  check, but angular quadrature/transport differ from the established harmonic
  source run, so their discrepancy must not be assigned solely to spectral order.

Status: implementation feasibility **source-verified**; formulas above are
identified from existing code and matched to the closed moment construction.
Native execution/build, numerical agreement, physical spectral truncation and
novelty assessment remain for the selected downstream stages.
