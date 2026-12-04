# Local coding agent handoff — after R173 conditional transport and portfolio closeout

You are the local coding agent for `/home/cosmosapjw/Dropbox/bianchi/htt_base`.
Read the current repository instructions and the artifacts below before changing anything.

## 1. Identity and scope

- Branch: `research/r162-frg-observable-closure-20261202`.
- R173 was built from R172 commit `46307e7646fd5831d56495dc144c0928432068b9`, tree `d0b61d18833b3a7b6b00b85690cc2a85b1b7dcd3`.
- R173 package: `docs/research_program/observational_publication_20261015/R173_CLASS_RESPONSE_TRANSPORT_20261204/`.
- Resolve current HEAD/tree, read `MANIFEST.json`, `BASELINE.json`, `DISPOSITION.json`, `RESEARCH_REPORT_KO.md`, `audit/FOLLOWUP_REVIEW.md`, and `LOOP_RECORD.json`. Use the delivered commit in the chat as the R173 checkpoint; do not assume the older R172 SHA is current HEAD.
- Preserve all15 pre-existing dirty tracked files recorded in `BASELINE.json`, every R165–R173 frozen package, R78/INTEGRATED_DAG.json, both PR-backlog copies (291PRs), BASS/native solver and the theoretical manuscripts. Do not reset/clean/add-all or rewrite historical results. Put genuinely new work in a new scoped package.
- CPU≤8: `taskset -c 0-7`; `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`. Use canonical `.venv`; push with `git -c pack.threads=8 push` only to the existing research branch when allowed by repository instructions.
- No new observational downloads, no external uploads of unpublished results, no automatic new dependency/data acquisition, no main merge or force push.

## 2. Decisions already settled

1. R171–R172 CF4–SN remains a frozen validation note/appendix. Do not rerun CF4-only fits, inflate mock counts, reopen the forbidden endogenous-width regression, or tune on Pantheon+.
2. R173 decisive scientific novelty/significance is `not_established`. Its verified result is conditional map prediction with fixed observed external templates. Do not describe it as a new curvature/anisotropy/cosmology detection.
3. CLASS primary121827pixels: unit-CMB-sum K/Ka/Q/353 has observedMSE25.262726 and correctedrisk5.287511, versus rQ31.665913/11.690801. The20.22% raw improvement is real within that constraint family but does not establish a new physical component. Zero is21.580771/1.605659; published K/353 SED20.236381/0.261269; fitted K/35320.092833/0.117701; unrestricted all20.017668/0.042436.
4. The final extra-Ka/Q ablation gives risk(all)−risk(fittedK/D) = −0.075265(nativeprimary), −0.057450(nativecore), −0.013247(additional3°), −0.004241(additional5°). At5° the rawMSE improvement is2.152%. Spectral structure versus averaging multiple noisy observations remains unidentified. `gain_*` names in historical JSON mean regression shrinkage, not physical instrument gain.
5. All CLASS comparisons condition on observed reobserved templates. Coefficients use CLASS training regions. This is spatial output holdout, not independent instrument/source-only validation. Native calibration mask is a proxy; the original calibration used source masking,2°smoothing,Nside32. The6°guard is in RA, not geodesic distance. The3°/5°filters are additional fixed filters, not final-beam deconvolution. lmax256/383 checks harmonic truncation only.
6. The primary estimand is the latent-sky risk of an estimator trained on noisy CLASS data. For affine f=q+H(y−q), subtract tr(WN)−2tr(WHN) from heldoutloss. The noiseless-training mismatch subtracts tr(W(I−H)N(I−H)^T) and is different. Do not remove training variance from the primary estimand. Full200noise maps preserve train/test correlation. Observed-sky perturbation SD/quantiles are sensitivity, not calibrated p-values/CI; MonteCarloSE of the mean correction is not the effect uncertainty.
7. Gaia–NVSS: actual reciprocal5arcsec,flux≥20mJy associations11456. Coarse-cell conditioning left continuous imbalance. Fixed entropy balancing then matched first/second moments of z,G,BP−RP,logerror within NSIDE2patch×4shell:11053radio/510786comparison,158cells,42patches,comparisonESS250288.49. OriginalGLS dipoleQ6.952/all16Q22.964; same weights with scalarI2 projection dipoleQ3.286/all16Q24.046. Spin-z changes from−3.572±1.592 to−1.078±4.311microas/yr. These are descriptive spatial sensitivities under different projection metrics, not causal effects or physical significance. All16coefficients are retained; never select spin-z retrospectively as a discovery endpoint.
8. No qualifying NVSS counterpart does not mean intrinsically radio quiet. Entropy moment balance is not whole-distribution or all-GLS-design balance.32 optimizer termination flags were false while independent moment residuals passed fixed tolerance; retain both facts.

## 3. Minimal verification before new work

- Verify every R173 manifest entry and the protected/dirty baseline identities. Check branch and actual HEAD/tree. A changed input or real mismatch must be reported precisely; do not repair it by replacing references with current bytes.
- Read `FINAL_VERIFICATION.json` and the execution receipts. The CLASS independent reviewer recomputed raw FITS with QR and a separate spin-transform interface, on two full configurations plus the final K/D model and noise IDs000–002. Do not claim the reviewer independently replayed all200noise maps.
- A narrow regression check is sufficient if code changes: `taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/r173/test_transport.py`.
- Do not rerun immutable research outputs merely to prove activity. Production scripts write into the frozen package by default; if a changed implementation genuinely needs reproduction, supply a new output directory or a new scoped runner, retaining old bytes.
- Gaia reproduction, only if a relevant dependency changed: run `scripts.r173.gaia_scalar_projection_probe` with `--entropy-script scripts/r173/gaia_entropy_probe.py --previous-result <R173>/GAIA_ENTROPY_RESULTS.json`, capturing stdout in a new location. This reconstructs the exact same entropy weights and checks original GLS parity before the scalar calculation. The recorded weight/support/source-ID hashes must match before claiming same-sample comparison.

## 4. Next concrete task and stopping rule

The completed research does not justify another local significance search. The next bounded deliverable is a short **conditional prediction validation note** using the frozen R173 results, with an explicit negative novelty decision and no new observation fits. Draft it in a new scoped directory, not in R173 or the existing theoretical manuscript. This is a technical appendix/note candidate, not a claim that a new standalone research paper has been secured.

Write a concise LaTeX methods/results note with:

1. the common-response data contract and calibration genealogy;
2. the two risk estimands and their different noise corrections;
3. the fixed-rQ/zero/publishedSED/fittedK-D/all-band table;
4. the additional-channel ablation across fixed supports/scales;
5. external-template EIV and noisy-observation averaging as the unresolved rival explanation;
6. references to Li/Eimer/Shi, relevant2026QUIJOTE work, Stein and correlated-dataCV;
7. a reproducibility paragraph pointing to the immutable results/manifest/audit.

Keep Gaia as a separate portfolio-closeout supplement or technical note. Do not append unrelated Gaia/CF4 statistics to the CLASS likelihood or add their Q values to make a stronger detection. Extract tables from frozen JSON rather than retyping them. Validate table equality, references and LaTeX compilation if the environment supports it; report an unavailable compiler as an environment blocker, not a scientific failure.

If the owner instead chooses an already-supported publication, complete R170 radio journal/author formatting or the R171–R172 methodological appendix within its existing claim ceiling. Do not reopen the frozen science merely because a new paper is desired.

To open a genuinely new analysis workstream, first identify a concrete scientific question, a distinct primary observable, the exact existing local files that identify it, its closest prior paper and one decisive result that would alter the publication decision. Require an actual input/identification improvement; a new mask, fit family, seed count or unqualified synthetic covariance is not one. Check local inventory before saying an input is absent. If no eligible question is identified, report that bounded outcome and stop rather than launching repeated audits.

## 5. Remaining physical input obligations

- CLASS: qualified reobserved external-template noise/cross-calibration law and a source-only/instrument-heldout design to distinguish new spectral morphology from noise averaging; genuine map response if adding QUIJOTE. The1152×1152V/E/B power response is not that map operator.
- ACT: the actual reconstruction/input simulation transfer needed for the chosen physical cross statistic; map variants alone are insufficient.
- Gaia: qualified joint astrometric/scan/AGN-centroid law and selection/association interpretation for physical frame/GW claims. Moment balancing does not create it.
- CF4–SN: only the missing external PV selection or independent covariance inputs listed in the R172 handoff can reopen that physical transport likelihood.

Do not download any of these under this task. Preserve each absence as `BLOCKED_INPUT` for the corresponding physical claim; it does not prohibit the narrower verified diagnostic.

## 6. Acceptance and final response

Return exact new commit/tree and clean scoped validation evidence, while preserving unrelated dirty work. Explicitly separate derived identities, executed numbers, conditional assumptions, unqualified physical claims and runtime failures. Provide the note and tables, a short decision report, remaining specific blockers and a directly copyable next handoff. Do not mark novelty established, publication-ready, cosmological detection or all-data impossibility unless new qualified evidence actually supports it.
