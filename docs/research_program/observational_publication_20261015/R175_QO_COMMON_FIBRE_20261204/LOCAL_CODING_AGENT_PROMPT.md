# Local coding agent handoff — R175 common-fibre geometry and joint CMB controls

You are the local coding agent for `/home/cosmosapjw/Dropbox/bianchi/htt_base`.

## 1. Inspect the actual delivery before editing

The owner requested a return to the project's original mathematical/statistical lineage. R175 completed theory R1–R10, coding C1–C10, actual cross-product analysis, independent adversarial review and three concrete revision rounds. Do not restart these loops or inflate mock counts.

Expected branch: `research/r162-frg-observable-closure-20261202`.
R175 development baseline: commit `9f01a658bf869e456e04703a9259c81db024a424`, tree `ed90c115111f8232bcb6eb795e4e9370cd16fec6`.
The R175 delivery commit is newer than this baseline. Read actual HEAD, tree, recent log, `git status --porcelain=v1 -uno`, and the package MANIFEST. Do not assume the baseline is still HEAD.

Package:
`docs/research_program/observational_publication_20261015/R175_QO_COMMON_FIBRE_20261204/`
New source: `scripts/r175/`; tests: `tests/r175/`.
First read `DECISION_REPORT_KO.md`, `THEORY_STAGE_RECORD.md`, `CODING_STAGE_RECORD.md`, `REVISION_AND_AUDIT.md`, `review/C9_INDEPENDENT_REVIEW.md`, `BASELINE.json`, and `MANIFEST.json`.

Preserve the 15 pre-existing tracked changes and 323 pre-existing untracked entries, frozen R165–R174, original R32 manuscript, other theoretical manuscripts, BASS/native solver, both 291-entry PR backlogs, and R78 DAG. The baseline records exact paths/hashes. Work only in an explicitly new task-owned synthesis directory and necessary new presentation code. Do not rewrite old packages to make a history cleaner.

Use the existing primary checkout; one production writer; no fresh clone/worktree. Resource cap: `taskset -c 0-7`; `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`; `.venv/bin/python -B`; pytest `-p no:cacheprovider`; `git -c pack.threads=8 push`. Follow actual AGENTS and owner authorization; no force push, main merge, observational downloads or new dependency installation is needed.

## 2. Scientific decision already made

Decisive standalone cosmology/chirality/anisotropy novelty/significance remains `not_established`. A substantive **R32–R175 combined methods manuscript** is the recommended output. External priority for the STF-specific extension is `unresolved`; do not infer firstness from an unsuccessful search. The common-fibre and summary-only results are `derived / numerically checked / implementation-verified`, and actual data results are conditional descriptions of the stated estimator.

Central candidate: "Sharp contraction geometry and information loss in joint low-multipole CMB summaries."
Do not turn the 27% fraction into a physical sky constant or a significance claim. Do not sum statistics across unrelated CF4, CLASS, Gaia and radio analyses. R165–R174 code is not the central method.

## 3. Exact theory to integrate with R32

Use ordered Frobenius inner products, real STF2 Q and STF3 O, common nonzero Q within each comparison. Q/O units μK, v=O:Q units μK². Retain Q=0 and zero-scatter exclusions.

- `M_Q=||Q||² I/3+(2/5)Q²`, `P_Q=L_Q M_Q^{-1} C_Q`, `N_Q=I-P_Q`. The visible rank is 3, common kernel rank is 4.
- Given contractions v_a and full candidate Gram S, realizability iff `E_ab=S_ab-v_a^T M_Q^{-1}v_b` is PSD with rank ≤4. Pairwise checks are insufficient. Checking this on known full O is an algebraic identity, not observational evidence.
- Given only contractions and norms, `r_a²=||O_a||²-v_a^T M_Q^{-1}v_a`. For fixed normalized nonnegative w, `mu=sum(w*r²)`, `smax=sum(w*r)`, `smin=max(2 max(w*r)-smax,0)`. Exact attained hidden-scatter interval is `[mu-smax², mu-smin²]`. This applies classical polygon reachability; do not claim its general mathematical mechanism is new.
- One additional cross scalar `g=||sum(w O)||²` fixes hidden aggregate as `mu-g+vbar^T M_Q^{-1}vbar`.
- `C_P L_Q=(P:Q)I/3+(2/3)QP-(4/15)PQ`; do not swap matrix order. `kappa_2(M_Q)<=5/3` is sharp at eigenvalue ratio `(1,-1/5,-4/5)`. Reference variation obeys `|f_H(P)-f_H(Q)|<=||P_P-P_Q||_2`.
- `O:Q` is the conventional `(2,3;L1)` CG/BipoSH channel. In this convention `P1[(Q:nn)(O:nnn)]=(6/35)(O:Q)·n`. Cite Planck2013XXIII §5.7 Eq34, and distinguish single-realization product, ensemble covariance and modulation estimator.
- Pointwise L1+L3 misses `xyz` in Q's eigenframe. L5 alone is injective in O for Q≠0. This is the strong established algebraic baseline, not added observational information. `theory/BIPOSH_AND_OPERATOR_ADDENDUM.md` and literature addendum give the proof and distinction from bilocal BipoSH.

## 4. Actual results to retain without rerunning large FITS

Five products: Planck PR3 SMICA/Commander/NILC/SEVEM + WMAP9 ILC, all Galactic NESTED, converted to μK. Same simultaneous real-harmonic fit; no pre-mask bandlimit in this lane. Primary N64/L5 uses strict Planck-common ∩ KQ75 and common valid pixels, fsky=.5516967773.

Primary SMICA common-Q equal-product5:
`S_total=4.3070777485`, `S_visible=3.1433800315`, `S_hidden=1.1636977170` μK²; `f_hidden=.2701826586`.
All common-Q product anchors: `.247927–.297036`.
Summary-only hidden interval: `[.1066560470,273.2907182108]` μK²; fraction interval `[.032817,.988629]`; this is an attained deterministic set, not a CI.
83.8106% of total product scatter is the between-mission centroid term. Planck4-only f=.3614396243; equal-mission weights f=.2603646113. One observed sky, not five independent cosmological samples.

Masked N64 L5/L8/L12 fractions: `.27018266,.6427077947,.0517450` (take precise values from JSON).
Cross Q-reference/O-ensemble matrix:
`[[.270183,.168814,.279738],[.519099,.642708,.484461],[.204152,.163587,.051745]]`.
Q-projector distances L5/L8=.996986, L5/L12=.871884.

Matched-footprint control at N128 retaining the N64 admitted sky:
L5 `.2730395466`, L8 `.6376525079`, L12 `.0508845858`.
Native N128 L12 `.3638315175`, fsky=.6261291504.
Thus L12 grid change at fixed footprint is about −.000860; changing support at fixed N128 is +.312947. This is path-specific operator attribution, not foreground/noise source separation. Keep the large L dependence.
Fullsky N128 L5/L8 `.4248187240/.4248183067` is a complement, not a post-hoc replacement primary or foreground-free result.

Historical FFP same-ID 300 pairs: mean ||deltaO||=.75905916 μK; fixed observed / realization clean / realization noisy Q mean hidden fractions `.60658163/.57103584/.57076352`. Noisy-minus-clean Q effect central finite-pool95% range `[-.0089923,.0105205]`. This lane bandlimits fullsky before masked fitting, unlike the new lane. Never calibrate the new five-product statistic or a cross-mission likelihood with it.
2048 Haar rotations are a fixed-scatter relative-orientation benchmark with exact mean4/7, not a cosmological p-value or universal Beta law.

All original and six complement signed rows are saved in CARRIERS.npz and COMPLEMENT_CARRIERS.npz. Result JSONs are authoritative for decimals. Use them for tables, not hand-transcribed numbers.

## 5. Numerical repairs and verification

Independent review found and fixed two summary API bugs: global feasibility scale hid an impossible zero-norm row; subtracting large second moments erased small dispersion. Per-row tolerance and centered contraction/radius computations are mandatory. Retain the regression witnesses `v=[0,(1,0,0)], norms=[1e6,0]` (reject), and `v=[(1e8,0,0),(1e8+1,0,0)], norms=[3e8,3e8]` (visible15/64). Zero contractions with radii `[1e8,1e8+1]` have lower hidden bound1/4.

NASA's authoritative WMAP mask field is N_OBS. The initial cache used TEMPERATURE, proven byte-identical over all3,145,728 pixels; receipt in WMAP_MASK_FIELD_EQUIVALENCE.json. Final loader reads N_OBS. Do not repeat the five-map I/O to solve a closed equivalence issue.

Narrow test command, only for relevant code changes:
```
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/r175
```
Final source:19 tests passed. Independent collocation reproduced five-product fractions within2.95e-15 and paired fractions within1.66e-14. Do not upgrade these finite checks into interval-certified arithmetic or a physical posterior.

## 6. Next concrete task: synthesize the methods manuscript

1. Locate the original R32 manuscript through the recorded original path and hash. Read it. Create a new synthesis working copy; preserve the original and R175 package.
2. Produce a full LaTeX methods draft with the original R32 result and precisely separated R175 extensions. Include proofs/counterexamples, exact conventions, sharpness/equality conditions, conventional BipoSH/L5 comparison, and the reduced-summary identification question. Explicitly mark retained R32 versus new R175 results.
3. Build tables and figures programmatically from retained R175 JSON/NPZ. Include both crossed Q/O and matched-footprint controls; do not suppress failed robustness. Reuse `scripts/r175/render_report.py` for current figures.
4. Use the literature source index plus BipoSH addendum. Verify exact bibliographic metadata. Never claim global priority or generic novelty for projections/Gram/polygon/CG. Write an explicit nearest-method comparison.
5. Keep the physical claim ceiling. No new observational fits, downloads, unrelated statistics or mock-count expansion unless a specific manuscript claim cannot be checked from current evidence. If a physical significance claim would require matched joint end-to-end covariance, record BLOCKED_INPUT and omit that claim.
6. Compile and inspect the new manuscript; validate every numerical table against source JSON and every theorem against derivation. Run the narrow suite only if relevant scientific code changes. Supply final diff, source-linked claim table, compile log and unresolved scientific limitations. Stage only the new bounded synthesis paths; commit/push only under standing project authorization. No main merge or force push.

Acceptance: complete readable methods manuscript; traceable R32/R175 novelty boundary; all stated numerical examples generated from frozen results; no physical detection claim; exact preservation check; no new data download. Stop when these concrete deliverables are complete, rather than opening another meta-audit loop.
