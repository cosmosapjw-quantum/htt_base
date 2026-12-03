# Final bounded C9 review — radio count prediction, truncation and integration

Date: 2026-12-03 UTC.  
Repository: /home/cosmosapjw/Dropbox/bianchi/htt_base.  
Final execution receipt examined: 2026-12-03T12:20:03.330061+00:00 through 2026-12-03T12:21:37.374405+00:00.

## Verdict

**No unresolved substantive mathematical, implementation or input-identity defect was found in the final reviewed scope.** The count predictions and integrated covariance ratios are implementation-verified under their declared conditional estimands. The physical interpretation remains **Caution**: neither a complete survey population model nor a cosmological sampling law has been established.

One substantive input-provenance finding was raised and closed: the integrator originally loaded the binary CAMB component without verifying or recording its identity. The final integrator verifies it against the component JSON before synthesis, records the NPZ hash, rejects a one-byte-corrupted scratch copy, and completed successfully on the unchanged production input. Interim runner gaps concerning integration execution and preservation of pre-existing dirty files were also closed before the verified final run.

The final manifest records 11 jobs, all exit 0, source hashes unchanged during execution, and all 15 tracked pre-existing dirty-file identities preserved. Its test log, verified against the recorded stdout hash, reports **34 passed in 2.48s**. The six source/test identities relevant to this final review agree with the final manifest.

This review adds no further model family, cut, threshold or optional broad audit. The preceding core and SDSS/CAMB reviews remain separate; they were not rerun here. No scientific-model change was requested in this final review.

## Exact scope and boundaries

Reviewed in full:

- scripts/r165/radio_count_scatter.py
- scripts/r165/radio_count_truncated.py
- scripts/r165/integrate_results.py
- scripts/r165/run_all.py
- tests/r165/test_radio_count_scatter.py
- tests/r165/test_radio_count_truncated.py

Read actual count-scatter and truncated outputs, the integrated output, the CAMB NPZ/JSON pair, and the final execution receipt. The high-stakes numerical and interpretation sentences in the parent's draft R165_RESULTS_KO.md were checked against already reviewed evidence. In particular, the draft distinguishes conditional reference scores from physical p-values, field amplitudes from growth-rate measurements, and CF4-conditioned comparisons from independent external validation.

The reviewer made no production or repository writes. One temporary fixture directory outside the repository was explicitly used for the requested corrupt-NPZ test and then removed. All persistent review notes and scripts were written only in the separate shared scratch directory.

## 1. Empirical residual survival and spatial holdout

The empirical-survival model uses the same fixed, compact, isolated 50–1000 mJy parent at both 100 and 200 mJy thresholds. Three fixed feature sets have dimensions 6, 14 and 17. The 17-dimensional model adds only the declared angular-by-outer-brightness interaction.

The outer brightness uses a fixed 100 mJy pivot. No held-out feature mean is used to centre the training design. The outcome-band fluxes do not enter those controls; the relevant invariance test changes both response-band flux and morphology columns and confirms that the design remains unchanged. The sample itself remains target-selected, which is explicitly part of the conditioning.

Each prediction excludes its entire NSIDE4 RING ICRS block. The code forms the training Gram and right-hand side by subtracting that block's contributions, fits the coefficients, and builds the residual bank exclusively from training rows. The held-out response is used only for evaluation. The fitted mean includes the intercept and all fitted terms.

For a residual threshold c, searchsorted with side='left' counts training residuals strictly below c, so the survival includes residuals exactly equal to c. That matches the observed count convention S_mid >= threshold. Probability clipping is exactly 1/(N_train+2), with no hidden use of test outcomes.

### Actual-data independent reproduction

At both radii, the reviewer independently fitted block 40 with least squares and computed survival probabilities by direct boolean counts of training residual >= each held-out cutoff, without calling the production sorted-survival helper.

| Matching radius | Training rows | Held-out rows | Maximum absolute metric difference |
|---|---:|---:|---:|
| 5 arcsec | 25,874 | 88 | 1.78e-15 |
| 10 arcsec | 25,959 | 88 | 7.11e-15 |

Each radius has 125 unique blocks. The selected-anchor identity matches the saved hash, and fold sizes sum to the full selected sample. All source-weighted Brier/log-score summaries, equal-block summaries, observed counts and predicted counts were independently recombined from the 250 saved folds and agree with the reported summaries.

The pooled training residual law is an empirical predictor within the selected parent. It is not a certified conditional density for every row-specific truncation interval, nor a complete survey-completeness or cosmological probability law.

## 2. Source and block estimands must remain separate

The source-weighted score is the held-out loss averaged over sources. The equal-block score averages the per-block means, assigning equal importance to each observed spatial block. They are different estimands, and the implementation and integration keep them separate.

For the 10 arcsec angular model versus outer-only:

| Score difference, positive favours angular | 100 mJy | 200 mJy |
|---|---:|---:|
| Source-weighted Brier improvement | +0.00008716467 | +0.00013242789 |
| Source-weighted log-score improvement | +0.00018094711 | +0.00029123576 |
| Equal-block Brier improvement | -0.00024802981 | +0.00041002134 |
| Equal-block log-score improvement | -0.00067396788 | +0.00108447214 |

The 100 mJy sign reversal is not an implementation inconsistency. It shows that the measured source-average improvement does not imply improvement for an equally weighted spatial block. The same sign pattern occurs at 5 arcsec.

The counts also remain imperfect: the 10 arcsec empirical angular model predicts about 129.75 too many 100 mJy objects and 92.09 too many 200 mJy objects within the fixed parent.

Training sets overlap heavily across folds. A count of improved blocks or a small positive average loss difference is not an independently replicated significance calculation. The final integration assigns no independent-fold significance.

## 3. Truncated Gaussian likelihood and probabilities

### Algebra and numerical form

For a row with lower and upper limits l,u, define

  r = (y-mu)/sigma,
  a = (l-mu)/sigma,
  b = (u-mu)/sigma,
  Z = Phi(b)-Phi(a).

The code minimizes the mean negative log likelihood

  L = mean[ r^2/2 + log(sigma) + log(2 pi)/2 + log Z ].

With R_a=phi(a)/Z and R_b=phi(b)/Z, its analytic derivatives are

  dL/dbeta = mean-design contraction of (-r+R_a-R_b)/sigma,
  dL/dlog(sigma) = mean[1-r^2+a R_a-b R_b].

The signs and normalization agree with direct differentiation. The prediction divides Phi(b)-Phi(z_threshold) by the same Z. It predicts survival conditional on the source-specific parent interval; it does not use an untruncated latent survival.

For positive-tail intervals, log_cdf_difference subtracts survival probabilities instead of nearly-one CDFs. In both tails it uses log_ndtr and log(-expm1(delta)); unresolved or non-finite intervals fail explicitly. It does not silently replace failed probabilities.

The feature location, feature scale, OLS initial coefficients and initial residual scale use training rows only. The transformation back to the original coefficient basis, including the intercept shift, is correct.

### Bounded numerical validation actually executed

The two new test modules were run independently by the reviewer:

  4 passed in 3.15s.

The underlying nine log-CDF checks include both 39–40 sigma tails and narrow intervals. The largest discrepancy against independently scaled quadrature was 7.7961e-11 in log probability, below the declared 5e-9 criterion.

The analytic gradient was checked at sigma=0.08,0.25,0.7 by central finite differences. The maximum scaled discrepancy was 5.0975e-11, below the declared 2e-6 criterion. Survival symmetry and monotonicity passed.

Additional bounded fixtures checked the numerical acceptance rule itself:

- A lower-sigma-bound optimum at sigma=0.01 had raw gradient norm 1 and projected gradient 0, and was correctly accepted.
- An upper-sigma-bound optimum at sigma=1 had raw gradient norm about 3.0000149 and projected gradient 0, and was correctly accepted.
- An already expired deadline was rejected with not_run_budget_limit and no fitted model.

These tests confirm that the acceptance gate uses the appropriate bound-constrained gradient, not the unconstrained gradient norm. The tolerance concerns the standardized-coordinate mean likelihood gradient; it is not an uncertainty or goodness-of-fit criterion.

### Actual production fit receipts

The actual output contains exactly 500 fits: two radii, 125 blocks and two models. All 500 have optimizer success and accepted numerical status. There are no sigma-bound hits. The largest projected gradient is 2.2081483e-5, below the fixed 5e-5 acceptance threshold. Both primary comparisons are complete.

For block 40 at both radii, probabilities were independently evaluated using scipy.stats.truncnorm.sf from the saved original-basis coefficients. Brier score, log score and predicted counts matched the production fold records exactly to the returned precision.

The source and equal-block aggregate scores also reproduce from the actual saved folds. Missing accepted predictions would suppress the primary comparison, and the command-line entry point returns a nonzero status if either primary comparison is incomplete.

## 4. Numerical success does not rescue the Gaussian residual family

Both truncated models have worse absolute Brier and log scores than the empirical residual-CDF versions for every reviewed radius, threshold and corresponding model. This is a predictive model-law failure in the selected population, not an optimizer failure.

For the 10 arcsec angular model:

| Result | Empirical residual CDF | Truncated Gaussian |
|---|---:|---:|
| 100 mJy Brier | 0.0279936480 | 0.0292132497 |
| 100 mJy mean log score | -0.1072745312 | -0.1172490398 |
| 200 mJy Brier | 0.0123544512 | 0.0138215880 |
| 200 mJy mean log score | -0.0477882255 | -0.0551989413 |

At 100 mJy, predicted-minus-observed count improves from about +129.75 to +18.74. At 200 mJy it worsens from about +92.09 to +206.81. Exact truncation normalization therefore does not produce a universal count-transfer correction, and improved aggregate count calibration at one threshold does not imply a better proper score.

No further residual family, threshold, radius or tuning search was requested or performed by this reviewer.

## 5. Integrated covariance ratios

The radio calculation reconstructs the same-source coefficient cross covariance as

  cross = (Var_1 + Var_2 - Var_difference)/2,

which is valid for the paired outcomes and common estimator used here. It compares the sum of marginal variances with the paired-difference variance; it does not conflate an SD ratio with a variance ratio.

The actual integrated values reproduce directly:

- Independent-to-paired radio z variance ratio: 1.880168181110903.
- Same-source radio z coefficient correlation: 0.46850278685727886.

For the CAMB sensitivity, the diagonal comparison uses diag(diag(C_component)). It preserves the component's actual marginal variances; it is not the distinct fixed 250 km/s benchmark.

The covariance is pushed through the same frozen GLS coefficient estimator in both cases. Independent whitened QR on the actual design reproduces all integrated full/diagonal variance ratios to a maximum relative discrepancy of 1.7594e-15.

For kmax=0.2 h/Mpc:

| Coefficient group | Full/diagonal variance ratios | Full/diagonal SD ratios |
|---|---|---|
| Four joint field amplitudes | [1.9164, 4.1067, 6.7356, 3.0460] | [1.3843, 2.0265, 2.5953, 1.7453] |
| Five STF coefficients | [6.5229, 4.8001, 6.5047, 9.3121, 6.6201] | [2.5540, 2.1909, 2.5504, 3.0516, 2.5729] |

These are component-projection sensitivities. They are not multiplicative corrections to an observed posterior error, because a joint law relating that component to the release covariance and reconstructed fields has not been supplied.

The integrator retains each branch's conditional interpretation. It does not multiply p-values, add model evidences, or construct a common cosmological likelihood from the branches.

## 6. Resolved input-identity finding

### Original problem

The initially reviewed integrator read CAMB_LINEAR_PV_COMPONENT.npz while input_sha256 listed only JSON inputs. A mismatched binary component could therefore feed the integrated ratios without being checked against the component JSON or being explicitly identified in that integrated artifact.

### Final correction and negative fixture

The final code computes the NPZ SHA256 before synthesis, compares it with component_npz.sha256 in the component JSON, raises ValueError on mismatch, and records the NPZ in input_sha256.

A temporary copy of the production NPZ was changed by one byte. The fixture expected:

- Production component SHA256: 5068d3c84e513c6b2a994c94545643c4a43bf00e8eb2b0c75f0c0f80a78f9a30.
- Corrupted scratch SHA256: 5639cc63ba06fcce73f771767a087dde94dbe3c5c1d8aab547466e84acabb681.

The integrator rejected the fixture with:

  ValueError: CAMB component NPZ does not match its source JSON identity

The patched observation hook confirmed that make_data was never called, so rejection preceded result synthesis. The fixture directory was removed. The production binary and integrator hashes were unchanged by the test.

### Final positive identity check

After the final full run, all nine integrated input hashes matched the current files, including the NPZ. The NPZ entry agreed with the component JSON. The integrated artifact matched the final run manifest. This closes the concrete provenance finding.

## 7. Runner and final receipts

The final runner executes the two count models and then integration before testing. Thus the integrated result is regenerated from the completed outputs instead of merely hashing a pre-existing result.

It records source hashes before execution and checks them afterwards. It preserves the declared initial dirty-file identities and returns a nonzero status if they change. The earlier snapshot that only recorded failed preservation without changing success status was superseded before the verified final run.

The final receipt examined here records:

- Started: 2026-12-03T12:20:03.330061+00:00.
- Finished: 2026-12-03T12:21:37.374405+00:00.
- Jobs: calibration, pantheon, radio, planck, sdss_parent, source_audit, camb_component, radio_count_scatter, radio_count_truncated, integration, tests.
- Every exit code: 0.
- Status: EXECUTED_AND_TESTED.
- source_unchanged_during_run: true.
- Pre-existing dirty files checked: 15; all preserved.
- Final test stdout: 34 passed in 2.48s.
- Test stdout hash: independently matched to its receipt.

These are scoped execution and identity facts. They are not a PASS for the entire repository or for a physical hypothesis.

## 8. Final reviewed identities

| File | SHA256 |
|---|---|
| scripts/r165/radio_count_scatter.py | c935be8db0ecc4eb4e5461e770583c336272feabe7fab651a479b83f728521b8 |
| scripts/r165/radio_count_truncated.py | a8613e88eff13b7d8c68407040dcd56d6d5dac9e005bb7cd9acc537a393bc428 |
| scripts/r165/integrate_results.py | 6821f37e6678f5b4791ded8242ed91e9b5045bfd0618cb5345f051a91229adb5 |
| scripts/r165/run_all.py | ae1b4a8eae060bc97c46ca4d62431a039a88cf4f407287d7059f5048325b2c45 |
| tests/r165/test_radio_count_scatter.py | 2fdda911cc4e83516fb2a725c76dda56421011e163fb9ad91e52ca7532a6f752 |
| tests/r165/test_radio_count_truncated.py | e83cdbe877e3fcaf4c85015176cfa9272cbc6eca0720ba6b26d447eaaca29e4c |
| Final INTEGRATED_RESULTS.json | 8fd1d1c5db8e11533ccef45c8a5193f52e1d5439c9e85f0942b96e0e2f5918a2 |
| Final RUN_MANIFEST.json at review | 48a6c1bdc4be5b213aaf15586f61188ded22d8511acb3260d8a22dccc1d2bd33 |

All six source/test hashes above match the source hashes in the final execution manifest. Later changes are not silently covered by this review.

## 9. Draft claim check and retained limitations

The draft's strongest interpretation boundaries are correct: no physical joint p-value, no growth-rate interpretation of conditional field scales, no independent CF4 validation from a frozen field sharing source/calibration lineage, and no conversion of conditional predictive improvement into an absolute survey correction.

Two factual precision points from already reviewed evidence were sent to the parent: 35,932 is the selected EDD group count rather than the full 38,057-row group table; the geometric host-candidate criterion uses the absolute velocity difference |Delta cz| <=500 km/s. The draft's separate statement about a bit-exact Planck reduction refit needs its own execution receipt, because that refit was outside this review.

No further scientific defect was found in the bounded draft check. General prior-work novelty claims and other agents' independent work were not re-audited.

Retained artifacts:

- /workspace/scratch/471d2068fd01/final_c9_review.md
- /workspace/scratch/471d2068fd01/final_c9_evidence.json
- /workspace/scratch/471d2068fd01/final_c9_scatter_audit.py
- /workspace/scratch/471d2068fd01/final_c9_integration_audit.py
- /workspace/scratch/471d2068fd01/final_c9_npz_guard_audit.py

The ancillary Keystone gate template remained unavailable as recorded in the preceding reviews. It did not block the explicitly authorized read-only scientific review, and no completion of an unread template is claimed.

