# R171 independent scientific and implementation review

Reviewer: independent read-only agent; did not author or modify the repository. Review date: 2026-12-04 UTC. Repository inspected on the authorized owner device at `/home/cosmosapjw/Dropbox/bianchi/htt_base`, baseline HEAD `9874d2b15f82ab663936173b66c8c92710de3ac9`. Existing unrelated dirty files were preserved. No observation downloads were performed.

## Verdict

**Scoped numerical implementation: accepted after targeted repairs. Scientific result: a reproducible, released-source-conditional failure of plug-in unit-amplitude TF-pattern transport on the tested common support; conclusions after integrating a source coefficient law depend materially on covariance assumptions, prior shrinkage, and target bulk freedom. Decisive new physics or independent-likelihood publication: not established.**

The core least-squares fits, diagonal-noise sandwich covariance, fixed-template Gaussian conditional scores, unique-CID balancing, and LP witness agree with independent recalculations. Actual followup results resolve the initial concerns about changing target cohorts and non-contiguous sky folds, and bound the finite-endpoint approximation on the current data. The angular bridge correction fails its intended validation and should remain a rejected diagnostic. The unknown released calibration and cross-catalogue covariance remain an input limitation for stronger inference, not a demonstrated implementation defect.

This review did not rerun the author's entire test suite or claim a repository-wide PASS. It independently recomputed the decisive data operations and inspected the actual original, followup, and uncertainty results. The final `TEST_LOG.txt` reports 12 passed in 2.02 seconds; this is inspected author-run evidence, separate from the reviewer's independent calculations.

## Inspected evidence

- `scripts/r171/transport.py`: initially inspected SHA-256 `3a94fa3ab84d99986f76a78c8991af515dc017b623dae0ef13b9a8abcb35abea`.
- `scripts/r171/run_joint.py`: initially inspected SHA-256 `86ab90a4bd5418228f07bfa123fc9b36f1d079dcc31b76a279ab29217b991ea8`.
- `tests/r171/test_transport.py`: initially inspected SHA-256 `c947fdb1b9be7308dc485ce3820e003064bbc35f0d0ef769e5e31f2e91d85799`.
- Final `scripts/r171/followup.py` SHA-256 `8658c10d51de24a7a42fac83d77c76467d2eeb6abeb3601fd4038cf1895f2d9e`; `scripts/r171/uncertainty.py` SHA-256 `f3380e1ec10249178385f5f9956c906f9e8fa327dcc1d438004782e43a0a6673`.
- `tests/r171/independent_theory_checks.py`, the R165 target loader, R163 covariance selection, and `scripts/cf4_release.py`.
- `docs/research_program/observational_publication_20261015/R171_CF4_SN_METHOD_TRANSPORT_20261204/`: `THEORY_CONTRACT.md`, `BASELINE.json`, `LITERATURE_REVIEW.md`, `R171_RESULTS.json`, `R171_FOLLOWUP_RESULTS.json`, `R171_UNCERTAINTY_RESULTS.json`, `INDEPENDENT_THEORY_CHECKS.json`, `WOLFRAM_CHECK_RECEIPT.json`, and `TEST_LOG.txt`.

## Findings and disposition

### A1. Theory-to-code STF convention mismatch — moderate initial finding, repaired

`THEORY_CONTRACT.md`, R5, defines the Cartesian-coordinate basis `(nx²−nz², ny²−nz², 2nxny, 2nxnz, 2nynz)` and says the coefficient Euclidean norm is not invariant. `transport.py::stf`, the tests, and all data results use the Frobenius-orthonormal basis `((nx²−ny²)/sqrt(2), (2nz²−nx²−ny²)/sqrt(6), sqrt(2)nxny, sqrt(2)nxnz, sqrt(2)nynz)`. Both bases are valid, but their coefficient vectors and norms cannot be identified. The numerical code is internally consistent. Minimal repair: make the operational theory equations use the orthonormal basis, provide the tensor reconstruction map, and mark the original Cartesian basis as an equivalent independent identity check only.

Final inspection confirms that the contract now does exactly this, including all six tensor reconstruction entries and `||e||_2=||S||_F`. Finding closed without changing primary numerical results.

### A2. Original sky5 folds are interleaved pixel groups — moderate if called spatial extrapolation; repaired by followup computations

`transport.py::cid_folds` distributes sorted HEALPix pixels with `up[k::5]`. The five primary heldout sets contain respectively 4, 4, 3, 3, and 4 disconnected pixel components. These are legitimate CID-safe grouped folds, but not five contiguous spatial blocks. `followup.py::spatial_folds` adds RA-quadrant and north/south holdouts. The actual followup shows all four TF quadrant scores negative; their primary linear total is −31.25717. North-to-south and south-to-north TF scores are −9.60086 and −25.87463. FP quadrant total is −0.67775 and hemisphere gains have mixed signs. Minimal repair: call original sky5 interleaved HEALPix-group CV and use the actual spatial holdouts for regional-transport statements.

An additional independent three-axis hemisphere calculation also found TF scores negative in all six directions (−5.04322 to −25.87463), while FP ranged from −2.27752 to +0.80908. These are dependent sensitivity comparisons, not six independent trials.

### A3. Source-support variants originally changed target cohorts — moderate for cross-variant magnitude comparisons; repaired

Original `joint_variant` changes target rows when sky resolution, minimum counts, or redshift range changes. Therefore raw score sums across variants did not isolate source-model changes. `followup.py::main` now evaluates seven source fits on their exact common intersection: 170 rows / 140 CIDs. The intersection was independently verified. On this fixed target, TF CID-score sums remain negative in every variant (−6.64149 to −16.80379), and TF RA-quadrant totals remain negative (−6.98567 to −19.13230). FP CID gains are small positive values, but spatial and bulk-nuisance tests are not consistently positive. The repair supports a robust negative fixed-amplitude TF result within this conditional design; it does not select the best configuration.

### A4. Nonlinear endpoint sensitivity — moderate approximation concern; numerically bounded

With the original coefficients, independent target evaluation gives maximum `|u/(cz)|` of 0.04535 for FP, 0.09113 for TF, and 0.13119 for the unregularized bridge-adjusted FP. Exact versus linear target endpoint differences reach 0.00220, 0.00850, and 0.02022 mag respectively. These are material enough to check, rather than assume infinitesimal validity.

The followup actually refits the nonlinear source endpoint and evaluates the nonlinear SN endpoint. After the analytic-Jacobian refinement, the CID scores change from FP +0.93071 / TF −28.41259 to FP +0.91872814 / TF −28.23884412. No fit bound is hit. This closes the approximation concern for the reported qualitative result. It remains an operational released-observable endpoint sensitivity, not a complete finite-redshift GR velocity calculation.

An independent analytic-Jacobian Levenberg–Marquardt fit reaches optimality below 1.2e−11. It originally differed from the finite-difference bounded fit by at most 1.76e−4 in FP coefficients and 5.09e−5 in TF coefficients, with cost differences below 3.9e−13. The author implemented the independently derived analytic Jacobian and reran. Final bounded-fit optimality is below 7.7e−11, and its coefficients agree with the independent LM fit within 7.3e−8. A new centered-finite-difference/zero-velocity Jacobian test is included in the 12-test log. Finding closed.

### A5. Same-group angular bridge is not a validated calibration — scientific negative result, correctly rejected

The bridge uses 571 no-SNIa groups carrying both usable methods, disjoint from the exclusive source fits. Its observed angular contribution has negative original sky5 scores for every tested prior width and within-group correlation scenario. The most optimistic source setting does not supply a stable regional transport success.

Applying the unregularized bridge gives the poor primary target CID score −55.45478. The actual shrinkage followup remains negative at all three predeclared widths: −12.73379, −26.05399, and −42.48479. Direct full ridge normal equations reproduce every saved shrunk bridge coefficient to 2.5e−16. This is a real failure of the tested correction, not a reason to tune on the target or to declare that the method offset is universally absent. The bridge population can differ from exclusive FP/TF populations; same-group differencing cancels a common group distance only under the stated group approximation.

### A6. Calibration radius has a precisely bounded, flexible model class — accepted conditional sensitivity, not identified cause

The primary radius is 0.0477575032 mag, equivalent to a maximum per-cell distance factor change of 2.2236775%. It minimizes the maximum absolute offset over **94 independently variable method-by-cell offsets** (47 FP cells plus 47 TF cells), subject to eight source-coefficient constraints. The response has rank 8. Independent witness evaluation gives residual 3.27e−13; actual perturbed-source refitting in the followup gives maximum coefficient difference 2.70e−13.

The radius therefore supplies an explicit existence witness within that chosen piecewise-cell calibration class. It is neither a measurement of a calibration error nor a bound on a realistic global zero-point shift. It does not distinguish calibration, unmodeled velocity structure, or method selection as the cause. A spatially constant method offset is absorbed by the radial intercepts; it is not the 94-dimensional model used here.

### A7. Fixed-template score sensitivity differs from marginalizing source coefficients — interpretation requirement

`conditional_source_uncertainty` draws coefficients from the specified diagonal-working-error Gaussian law and evaluates the **fixed-template** score for each draw. That is a valid conditional sensitivity experiment. Its expected score is not a log predictive likelihood obtained after integrating source coefficients: `E_beta[log p]` and `log E_beta[p]` are different quantities. For FP the fixed score +0.93071 becomes expected fixed-template score −3.34860 under this law, with standard deviation 5.30267; this supports the absence of a stable positive gain, not a new marginalized-likelihood value.

The `plus_free_bulk` / `plus_free_bulk_stf` names denote finite Gaussian priors, not flat unconstrained projection. A fixed low-order template shifts those prior means, so predictive differences can survive even when there is no additional angular mode. Actual flat profiled information for the source templates is effectively zero. Minimal repair: explicitly state the finite prior widths in the report and explain why those residual score differences are not new modes.

### A8. Frozen target parent retains flow-correction-based selection — bounded design dependence

R165 selects the parent using `0.023 < zHD <= 0.10`; R171 then applies its zCMB support cut. Independent local counting shows 314 noncalibrator rows meet the full zCMB primary range, compared with 309 inside the frozen parent. Five rows / four CIDs are removed by the zHD lower cut, and all five would lie in the existing common cells: 2006cp (two rows), AT2017cfb, 2010cr, ASASSN-15il. This does not invalidate the declared frozen-parent analysis, but it prevents describing that parent as selected wholly without a flow correction. Record this conditionality; an add-back comparison may be reported as sensitivity without changing the frozen primary.

The final uncertainty package adds exactly these rows while freezing original source fits and common cells. The target becomes 244 rows / 200 CIDs; fixed-template CID scores are FP +0.92311850 and TF −28.81094594. The boundary sensitivity does not change the qualitative plug-in result. Finding closed for the declared frozen-parent scope.

### A9. Synthetic-check provenance references — minor initial documentation finding, repaired

The original theory contract referred to `independent_checks.py` and `INDEPENDENT_CHECKS.json`, while delivered files are `tests/r171/independent_theory_checks.py` and `INDEPENDENT_THEORY_CHECKS.json`. The contract now uses the delivered names, the script has an explicit required `--output` argument, and the generic toy's Omega_m=0.3121 / H0=70 parameter identity is distinguished from the main Omega_m=0.3 analysis. The Wolfram receipt preserves the actual input and returned symbolic expressions, including warnings and the absence of a tool-exposed timestamp. The receipt's companion-file field retains original transcript-era names, which should be understood as historical names; the contract supplies current locators. No new computation is needed for this historical naming detail.

### A10. Proper integrated source-law prediction — new sensitivity, independently verified, materially limits the headline

`uncertainty.py::integrated_source_scenarios` correctly separates the Gaussian source coefficient law from the expectation-of-score experiment. It uses mean `D mu` and covariance `C + X P X^T + D Gamma D^T`, with the unknown source-target cross block explicitly set to zero only in this hypothetical scenario. The model-dependent determinant is retained.

An independent calculation used `log p(y_all) - log p(y_train)` for each fold instead of the implementation's Schur-complement route. For the unshrunk working law, FP gives +2.811978133274 and TF −2.926499769994, agreeing with stored scores to 8.7e−11. The FP quadratic and determinant contributions are +4.88024784830 and −2.06826971503. The TF contributions are −0.49055035092 and −2.43594941907. Omitting the determinant would therefore materially change the comparison.

These gains include covariance broadening. With exactly the same added `D Gamma D^T` but zero source mean, the gains are already +1.19274181 (FP) and +2.05998918 (TF); the source mean adds +1.61923633 and −4.98648895 respectively. A positive total score alone cannot be described as validated mean-pattern transport.

The integrated scenario is materially prior-sensitive. A 1% STF source prior gives FP +4.16351 and TF +2.19517; with a finite target bulk prior every tested integrated case is negative (FP −0.81470 to −2.30042, TF −2.17925 to −8.29364). These actual results prevent presenting the large negative plug-in TF score as a general source-uncertainty-integrated rejection, and they prevent selecting favorable shrinkage as confirmatory evidence. The implemented scope text appropriately calls this sensitivity only, with no independent-data likelihood or physical-posterior claim.

## Independent decisive recalculations

All numerical checks ran on the owner device through read-only stdin scripts with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B`. Raw release loaders were reused; source fitting, response quadrature, normal-equation covariance and conditional-score algebra were independently assembled where stated.

1. **Raw source fits and weights.** Reconstructed source cohorts and support from the EDD tables and target design. Used adaptive quadrature rather than the production Gauss–Legendre quadrature, LAPACK `gelsy` rather than the production pseudoinverse, and independent sandwich evaluation. FP has 4,817 groups; TF has 2,222. Maximum coefficient difference is 3.38e−13 and covariance difference is 8.89e−15. Each method's cell weight sum matches unique-CID target mass to 1.39e−17. Primary target 239 rows / 196 CIDs / 47 cells; total CID mass is 1 to 6e−16. FP/TF PGC intersection is empty.

2. **Direct Gaussian conditional scoring.** Independently formed each Schur complement using dense solves, keeping the full released covariance. Recovered FP +0.930709880769, TF −28.412594500863, bridge −55.454779856162, with maximum discrepancy 4.58e−11 from stored scores. Log determinants cancel because these fixed-template comparisons share covariance; bridge covariance-model comparisons correctly retain them.

3. **Exact score moments under the stated coefficient law.** Derived and evaluated `E Delta = a^T b - (b^T G b + tr(GV))/2` and `Var Delta = (a-Gb)^T V(a-Gb) + tr(GVGV)/2`. FP mean/sd −3.34860233 / 5.30266637; TF −33.84788949 / 11.85870233; bridge −77.55246122 / 34.27436236. These agree with the followup analytic results where provided and explain the original Monte Carlo medians without interpreting them as calibrated posteriors.

4. **Template span.** Adding the source template to survey+radial+bulk+STF controls leaves rank 23 unchanged. Maximum residual of the independent full response projection is 2.08e−17. The source templates add no independent angular mode in this model.

5. **Calibration witness and repair checks.** Verified the original LP witness and the actual followup refit, fixed-target intersection, bridge ridge coefficients, and nonlinear source fit as described above.

6. **Integrated source-law prediction.** Independently recovered both unshrunk FP and TF scores, including their determinant contribution, using a joint-minus-training marginal-density identity. Verified the distinction between variance broadening and mean-pattern gain. Numerical and interpretive details are in A10.

One initial reviewer harness call supplied a pandas Series with retained indices to `cid_folds`, which expects the ndarray inputs used by the production runner, and raised `KeyError`. Converting the reviewer inputs to arrays resolved it. This is classified as a reviewer-harness input mismatch, not a production-path failure.

## Minimal scientifically defensible claim and publication assessment

Under the owner EDD release, frozen R165 target parent, full released target covariance, specified empirical response kernels, and observed common-sampling design, exclusive no-SNIa TF groups yield a plug-in bulk+STF pattern that predicts the selected SN residuals worse than the nuisance-only baseline at unit transported amplitude. FP has a much smaller, configuration-dependent plug-in gain that is not stable under source coefficient perturbations or spatial holdouts. Properly integrating the hypothetical Gaussian source law weakens the TF penalty and permits positive scores with selected shrinkage assumptions; those gains disappear under the tested target bulk freedom. A same-group angular FP−TF bridge does not validate as a portable correction. Small method-specific cell offsets within a stated flexible class can erase the apparent source coefficient contrast.

These results form a useful reproducible conditional validation or methods contribution. They do not identify a spacetime shear, establish independent CF4 and Pantheon likelihoods, measure a calibration cause, or reject all coherent flows. The Gaussian simulation additionally shows that plug-in source estimation can degrade a predictive score even when a small shared signal is present; that result limits overly broad absence claims.

No priority claim follows. Independently opened primary records confirm that Kalbouneh et al. already jointly examine CF4/Pantheon expansion multipoles (arXiv:2510.02510v2, revised 2026-03-09), and Stiskalek, Desmond & Lavaux already test TF and Pantheon anisotropy while allowing radial bulk-flow flexibility (arXiv:2509.14997v2, MNRAS 2026). Their primary URLs are https://arxiv.org/abs/2510.02510 and https://arxiv.org/abs/2509.14997 . The broader literature review in the result package supplies additional direct competitors; this review is not an exhaustive priority search.

**Recommendation:** retain and publish the validated stage as a bounded conditional research result. Basis and operational provenance corrections have been verified. Do not promote it to a decisive new-physics or independent-likelihood paper on the present evidence. A standalone article would need a clearly articulated empirical consequence beyond known overlap, window, bulk-flow and calibration issues; the present conditional transport and sensitivity result is a candidate contribution whose stronger novelty remains unresolved. No further assurance-only reruns are recommended for the already verified identities.
