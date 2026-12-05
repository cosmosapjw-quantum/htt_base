# R179 experiment and claim contract

Owner date: 2026-12-05 (Asia/Seoul). Baseline R178 commit
`1b77bed3d5304fea32dde75158d283db1ac1d36c`, tree
`8b6fa581eb1f4b98179e1f30c15a9b389e177686`.

## Scientific question

Which deterministic, signed temperature quadrupoles are compatible with the
existing Planck native-cut-sky experiment, and what information is lost if its
full signed tensor is replaced by zero-threshold hot-area occupancy? Can one
common signal explain both Commander and SMICA under their paired released
FFP10 CMB+noise law? A separate, small 2026 ELC WMAP/Planck panel checks
processing sensitivity on the same observed celestial sky.

The primary comparison is the **same residual experiment** evaluated by the
full signed tensor body and by its occupancy image. It is not a new general
confidence-set method, a new definition of Minkowski area, or another claim
that low-ell alignment appears in several maps. Existing R165 product mismatch
is prior evidence. Its implication for all common shifts and a minimum
deterministic discrepancy budget are new outputs of this stage.

## Fixed choices

1. R156 J1 GRAM and paired Commander/SMICA scores, all 300 source-bound IDs;
   retain signed real ell=2,3 temperature coefficients in microkelvin.
2. Joint fit of ell=0..6 is primary. Fit cutoffs 3 and 4 are reported as named
   sensitivities and never used to select the most favorable p or amplitude.
3. Even IDs 00000,00002,... train mean and ddof=1 covariance; odd IDs calibrate.
   The two products remain paired; no product is counted as an independent sky.
4. Use 144th of 150 held-out squared Mahalanobis scores, inclusive acceptance,
   giving at least 144/151 conditional-model coverage marginally over
   calibration and a new target, conditional on training. The archival inputs
   have already been inspected: this is not a prospective blind protocol.
5. Separate 5D marginal-product and arithmetic-common experiments from full
   paired 10D and 24D inversions. Full covariance, including cross blocks, is
   estimated from paired training rows. No pseudo-independent product average.
6. Report a free common 5D quadrupole, a free common 12D ell2+3 mean, and a
   pure 5D quadrupole embedded in the 24D readout. Preserve empty confidence
   sets. Profiled goodness-of-fit uses separately profiled calibrator scores.
7. For F, fixed score abs(F-1/2); quadrature grids 96x192 and 192x384.
   Same candidate subtraction and same numerical functional for target and
   calibration. A refinement difference is not a certified integration error.
8. Independent physical interpretation is confined to weak, fixed-axis Bianchi I,
   isotropic blackbody emission and geodesic-normal collisionless propagation:
   delta T/T0=-n^T B n, B=integral sigma dt. All-type R177/R178 transport and
   normal/matter/observer distinctions remain prerequisites for broader claims.
9. Optional fixed VII_h fixture is only an ell<=6 projected, registered-orientation
   control unless native high-ell leakage is propagated. No orientation search,
   no template-family detection, and no borrowed polarization transfer.
10. New external observation downloads are exactly ELC 94/100GHz + 1% mask,
    pinned author commit and Git blobs, total 3,957,120 bytes. Their operator and
    residual law remain separate. No new FFP bank, maps at native N2048, or bulk
    release archive. Existing native maps/simulation files are not re-downloaded.

## Success and stop conditions

An executable analysis, exact input/operator binding, numerical response tests,
source-conditioned confidence regions, explicit occupancy counterexample,
real-data table/figures, and a compiled manuscript constitute completed work.
Decisive scientific novelty or a physical shear detection is a separate claim;
it must not be set to PASS because the work executes. Stop claims at the
observed boundary: an empty joint region rejects this residual translation
experiment, not every Bianchi spacetime. Do not repair it by silently adding
post-hoc foreground scatter, changing fit cutoff, pooling unrelated datasets,
or inflating mock counts. No F amplitude response is observed time G_F.

## Execution and preservation

Root is the only production writer. New scripts/r179, tests/r179 and this
package only. Preserve all 22 baseline dirty files (including 7 emptied R178
paths), all 1129 pre-existing untracked paths, all frozen R165-R178 packages,
R78 DAG, both 291-entry PR ledgers, native solver and theoretical manuscripts.
Read committed R178 source with git show when its worktree file was emptied.
At most 8 pinned cores; single-thread BLAS/OpenMP; no bytecode/test cache.
No merge/main push, submission or person-directed message.

Main commands are Python modules scripts.r179.run_analysis,
scripts.r179.acquire, scripts.r179.external_control and scripts.r179.build_paper;
run with the recorded interpreter, environment and output package.
