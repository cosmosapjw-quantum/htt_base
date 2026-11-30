# htt_base source map for the FRG–DAD theory handoff

Date: 2026-11-30. Scope: R2–R3 source/semantic mapping, read-only repository inspection. This source task did not execute any native solver, observational fit, project test suite, or remote mutation.

## Current source identity

The known active research branch `research/r69-observable-physics-bridges-20261118` was resolved through the GitHub commit endpoint to **88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d**, subject `R151 C10: deliver 60-node analysis handoff and verified archive cleanup`, commit timestamp **2026-11-30T04:49:29Z** (13:49:29 KST). Subsequent scientific/code reads in this packet are pinned to that commit. This identifies the observed branch tip; no claim is made that every other remote branch was exhaustively compared.

The formerly cited R118-C2K identity resolves to `e30e25b46a25d89774db63b2ac6a27b71c00bf84`, dated 2026-11-25, and is historical. Main remains the publication branch. Main code search returned index references at `f1007dd3e41c07eccd64024dd6b44fb5a40a3612`; those search snippets were used only to find paths. Current decisions use pinned file reads.

## Authority and policy resolution

Pinned current `AGENTS.md`, Git blob `8ae202accdaa6feb041c1ab6cdaf5a11f732bd88`, was read in full and saved as `r151_AGENTS.md`.

- The current R101 owner section supersedes older solver-free operational restrictions for that authorized native-development campaign. It does not expand the present user's **one htt_base theory-loop and handoff** request into another coding campaign or remote write.
- The 2026-10-08 native-execution section says **new mathematical tasks** use strength-based proof obligations, kernel validation and separate independent review. Historical CUH-G/four-axis frozen contracts remain historical and unchanged. A new theory task is therefore not blocked by the main branch's older blanket four-axis wording. It also cannot claim to have passed a historical four-axis validator.
- R78 scientific authority is `docs/research_program/observational_publication_20261015/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json`: 60 nodes, 129 edges, comprising original42 science +11 source qualifiers +7 PHY routes. This differs from the software PR DAG. R151 reports zero changes to canonical scientific acceptances.
- Current interpretation requires a signed physical tensor/field carrier and actual GR/kinetic/optical forward map; no missing body, measure, source law or transport is manufactured.

## Meaning of the five views

Two levels coexist and must be explicitly tagged.

**General tensor interpretation.** R69 physical expansion and R9 revision2 define `x` as signed tensor/multipoles/functional arrays with frame, epoch, congruence, units, parity and source operator. `Q` is a declared physical/statistical body gauge or margin; `Pi` is a specified-law exceedance; `F` needs its actual measure/event (older directional-support outputs must retain their own names); `G_F` needs transported instances of the same physical occupancy with selection and joint law. A raw tensor difference or harmonic slope belongs to an auxiliary `G_x`, not automatically `G_F`.

**P1 implemented scalar views.** `htt/obsstat/publication_functionals.py` (blob `ba20b4d9707de94011fc9e3f8e3d18f93905e5d7`) contains:
- `GaussProjection.x_c`: signed same-congruence projection `(sig-vort)/(6 H^2)+omega_tilt+delta_omega_k`; it is not a measurement constructor.
- `shear_anchored_q`: `Q=x_C/U_sigma`, `U_sigma=3 B_sigma^2/2`; zero/absent anchor is undefined, and a shear anchor is not a total-x ceiling.
- `certified_sector_f`: sign-clean sector amplitude/typed ceiling, 0≤amplitude≤ceiling; no clipping. This scalar sector utilization must not be called volume/material occupancy without the actual measure.
- `depth_contrast_g_f`: `log G_F=log max(F_cmp,delta)-log max(F_ref,delta)` with predeclared positive floor and common congruence/normalization/sky/selection/covariance.
- `PartialDraw/PartialMeasure`: shared IDs, one frame/source, nonnegative weights summing to1 over ALL draws; no renormalization of the defined subset.
- `exceedance`: strict `>` thresholds; lower known tail mass, upper lower+unknown mass; unknown split into `unmeasured_defined` and `domain_uncertified`. Bounds are labeled sharp only for unrestricted mathematical completions. A joint threshold curve still requires one monotone coupling of the same draws.

There is a genuine notation discrepancy: R69's broad paragraph writes a conventional ≥ null-tail event, while current P1 code and S01 acceptance specify strict >. The handoff should define its event explicitly and use the P1 strict convention for P1 calculations, not assert that every project occurrence has the same tie policy.

The small main-branch `htt-xqpi-fg-formalism` skill still uses scalar shorthand including 'F certified occupancy'. It must be interpreted through the newer physical/tensor source and per-functional domains; it is not evidence for a universal occupancy identification.

## Existing depth and statistical code

- `htt/src/common/depth_path.py`, blob `78c7da8134def872c26b14d3e9b26a0bd0be0d50`: existing `DepthRepresentation` forms H with adjacent `Y_(j+1)-K_j Y_j`, T stacks the initial block with H, and `restore` reconstructs recursively. Fixed-before-observation versus fitted-requires-joint-law is explicit. `full_covariance_blocks` returns None for missing cross blocks; zero blocks cannot be silently assumed. A new proof of this invertibility alone would largely repeat existing R9 D1/D3.
- `htt/htt/htt/departure/posterior_pushforward.py`, blob `d51422f5a5a02402ddde92138b0ce72aef84b34f`: HTT posterior consumer and MIO provenance boundary. Only lines1–180 were read, so no full implementation audit is claimed.
- `htt/src/common/tensor_functionals.py`, blob `42d6113e1912dace9c6f7c34ee7a83740cee70d5`: current file is a short numerical fixed-contraction fibre support routine, not the historical large general tensor-functional donor.
- Historical suggested files `htt/src/common/tensor_departure_statistics.py` and `htt/src/common/conditional_exceedance.py` returned **404 at the pinned R151 commit**. They must not be listed as presently existing insertion targets. Reuse the actual publication_functionals/depth_path interfaces or propose a clearly new adjacent module.

## R151 physical matrix-moment branch

Exact current source directory:
`docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/`.

Load-bearing reads:
1. `R5_DERIVATION.md`, blob `e75ac9ee67bf08b1ad898b13523988a10776d872`.
2. `LOCAL_ANALYSIS_HANDOFF.md`, blob `02fe6dcc427f1853a3f91d45288cbb5b4899d768`.
3. `htt/obsstat/spectral_moments.py`, blob `4f8a22e9ef6e8dafa538d96ec71257047914786e`, lines1–210 read, covering conventions, derivatives and start of exact translation.
4. `FINAL_REPORT.json`, blob `25d1a990b886a59b5942b80e0008b683bb1f42ad`, read as the project's reported execution, not rerun here.

R151 defines, for each ray, an actual **PSD coherency-valued measure** Q(du), u=ln(T/T_ref):
`H(s)=integral exp(su)Q(du)`, `M_k=integral u^k Q(du)`, `B3=H(3)`, `B4=H(4)`.
B3/B4 are independent exponential moments and are not fixed by a finite M0…M6 list. The exact spectral object is `N(x)=integral n_P(x exp(-u))Q(du)`, `x=h nu/(k_B T_ref)`, `h=2 pi hbar`. All M and occupation variables are dimensionless.

For log-temperature increment delta and frequency-independent screen map A:
`M'_k=A [sum_(j=0)^k binomial(k,j) delta^(k-j) M_j] A^T`.
It is an exact finite polynomial transport, with exact shift composition. Differential form is `L M_k = k r M_(k-1) + Omega M_k + M_k Omega^T + C_k`. Cold, elastic, frequency-independent Thomson collision makes the finite lower-order subsystem closed; the spectrum reconstructed to order K is still Taylor-approximate.

Native 3×3 coherency is transverse with trace I; on a real screen dyad `I=S11+S22,Q=S11-S22,U=2 S12`, unpolarized unit screen=P/2. **Signed Stokes Q/U are not positive measures.** Matrix positivity concerns the coherency measure. Intensity centralization kills C1_I but generally leaves C1_Q/U.

R151's actual SDIRK2/angular projection may produce moment lists without a positive-measure realization. Reported final record includes29 exact-negative-witness jobs. Do not clip signed C2/C4/C6 or Gram eigenvalues, or import a temperature-grid mixture as if it realized native moments. Finitely many PSD tests are not by themselves a complete positive-measure certificate. Finite M0…M6 do not uniquely identify the full spectrum. These are the key open mathematical interfaces for a constructive FRG extension.

The conditional spectral bounds in R5 require an actual positive measure (and declared support for support-dependent bounds). A support-free second-order estimate instead assumes finite M6 and B3 and positivity. No arbitrary signed carrier can be inserted into such a bound. Actual matrix-moment/cone results may therefore materially strengthen the handoff, provided their realization hypotheses and source binding are explicit.

## Current application targets without changing acceptance

The selected-node extract is saved in `r151_selected_nodes.json`.

| Target | Observed canonical state | Useful theory handoff |
|---|---|---|
| S01 | completed_scoped | Extend typed functional contract without relabeling existing proof |
| S02 | blocked_input | Coupled partial pushforward and unknown/domain-missing mass |
| S03 | pending | Anchor/floor/selection sensitivity on SAME draw IDs and weights |
| S04 | pending | An identifiable physical functional's outer interval under bounded nuisance |
| V04 | pending | Nuisance-profiled local/global response rank and stable information |
| K05 | pending | Common-frame joint covariance with unknown off-diagonal blocks preserved |
| SQ-P1-ANCHOR | blocked_physical_anchor | Selected physical source anchor, covariance and actual null |
| SQ-CROSS-COV | pending_dependency | Source-matched cross-probe law or justified bounds |
| PHY-06 | theory_verified_physical_data_pending | Eigenframe/history, full signed photon moments, positive realization and spectral remainder |

P1's retained2048 joint working-Gaussian source-summary draws are not2048 physical posterior draws; physical x/Q/F/G unknown mass1 remains in the cited state. R151 supplies newer spectral/frame physical inputs, not the missing same-congruence optical-to-kinematic mapping and selected covariance. Main README's blanket 'future native solver unavailable' is historical; newer R151 has actual source-conditional native computations, but not admitted Bianchi family identification.

## Skill context and evidence limits

Actually read PhysMath1.3.0 SKILL, POLICY_INTEGRATION, SUBAGENT_MODE, THEORY_LOOP and Mathbox research-program instructions. Per packet: one source pass, no recursive agents/review, no source mutation. Read current AGENTS and relevant main xqpi skill. The resulting local files preserve bounded source text/excerpts and source identities. A provider-returned Git blob is file identity, not a test receipt. Library snapshots H1–H3 remain parent's independent source lane and are not used to claim current HEAD.

No new global no-go, novelty, observational confidence, project implementation completion or release readiness is asserted here.

