# R175 evidence-driven revisions and metacognitive audit

## Revision accounting

Three concrete revision rounds were completed, within the owner's maximum of five. Each made a mathematical, numerical, empirical or source-specific change. No further audit was scheduled merely to increase the count.

### Round 1 — turn a projection identity into an identification question

Initial complete-tensor PSD/rank closure was mathematically sound but tautological as evidence about a sky. Derived the attained hidden-scatter interval available from each product's contraction and norm alone, using polygon reachability in the four-dimensional common kernel. Added the one-cross-scalar closure result and implemented summary_bounds.py. The five-product dataset has a very wide summary-only attainable set, narrowed by actual cross information. Added Planck-only, equal mission weights and within/between mission decomposition, because five-product equal weighting assigns 80% to four representations of one mission. Restored the originally specified N128/L12 analysis that the first run's list had omitted. Evidence: REDUCED_SUMMARY_BOUNDS.md, JOINT_REFINEMENT.json, N128_L12_RESULT.json.

### Round 2 — strong prior-art comparison and estimator attribution

Independent review identified missing BipoSH/CG comparison. Added the exact product-dipole normalization 6/35, the pointwise-versus-bilocal distinction, the xyz null witness for L1+L3, and L5 injectivity as a stronger conventional baseline. Added numerical channel ranks and full-information reconstruction; no new information claim survives this comparison. Replaced a vague robustness description with the crossed Q-reference/O-carrier matrix and a fixed-footprint N128 control. The apparent N64/N128 L12 discrepancy mainly follows changing support on the stated path, not pixel spacing alone. Preserved the severe L dependence and the original primary; did not pick the more stable full-sky result as a new primary. Evidence: BIPOSH_AND_OPERATOR_ADDENDUM.md, literature/BIPOSH_DIFFERENTIATION_ADDENDUM_KO.md, OPERATOR_DIAGNOSIS.json and COMPLEMENT_CARRIERS.npz.

### Round 3 — hostile numerical and input-semantic repair

Independent reviewer supplied two failing cases. A global feasibility tolerance allowed a zero-norm tensor with nonzero contraction when another row had norm 10^6. It was replaced by row-specific tolerances. A second-moment subtraction returned zero visible scatter for v=(10^8,0,0),(10^8+1,0,0) although the exact value is 15/64. Centering before applying the metric repairs it. Radius variance now computes the lower bound without subtracting large nearly equal second moments; an additional 10^8 versus 10^8+1 radius test returns 1/4. All counterexamples are retained as regression tests.

The official NASA mask description specifies N_OBS. Exact local member inspection found TEMPERATURE and N_OBS byte-identical across 3,145,728 pixels, with zero differing values. Updated future raw loader to N_OBS and retained equivalence evidence for the existing cache. No large observational maps were reread. Final 19 tests passed after this one-field update. Evidence: test_summary_bounds.py, C6_FINAL_TESTS.txt and WMAP_MASK_FIELD_EQUIVALENCE.json.

## Independent adversarial outcome

The reviewer read theory, sources, data operator, implementation and saved results; independently reconstructed the actual tensors by Cartesian collocation, reproduced the 300 same-ID noise comparisons, and inspected source hashes. Actual five-map hidden-fraction differences were at most 2.95e-15 and paired comparisons at most 1.66e-14. The final verdict is PASS / Looks good for exact geometry plus conditional descriptive methods. It is not acceptance of a cosmology discovery or external mathematical priority.

## Metacognitive findings and corrections

| Risk | What the evidence showed | Final decision |
|---|---|---|
| Repeating the recent catalogue-analysis drift | R32 contains a concrete original mathematical object and reusable signed carriers. | Use original R32 geometry as the core; exclude R165–R174 code from central contribution. |
| Mistaking an exact identity for a scientific finding | Full-tensor Gram compatibility must hold by construction. | State it as implementation/realization theorem; use reduced-summary identified sets as the substantive information question. |
| Renaming a known harmonic coupling | O:Q is the conventional L1 CG channel. | Explicitly acknowledge BipoSH and test stronger L5 baseline. |
| Treating several map products as independent skies | Four Planck reconstructions and WMAP share one sky; 83.81% of primary scatter is between mission centroids. | Descriptive weights, mission decomposition, no independent likelihood multiplication. |
| Picking a stable estimator after seeing instability | Masked L5/L8/L12 results differ strongly; full-sky behaves differently. | Retain primary and all failures; explain processing dependence without replacing the target. |
| Confounding resolution with footprint | Strict coarsening changes admitted sky from 55.17% to 62.61%. | Matched-footprint control isolates the specified grid/support path. |
| Giving a geometric benchmark a cosmological p-value | Haar orientation has a valid mean 4/7 but no calibrated data-generation null here. | No sigma or cosmological significance claim. |
| Treating method novelty as established by a negative search | Literature coverage includes recent work but cannot establish absence of every predecessor. | External priority unresolved; decisive standalone novelty/significance not_established. |
| Continuing audits indefinitely | Specific reported defects are repaired; remaining physical assumptions are structural. | Stop after three rounds; advance a bounded R32 methods synthesis rather than launch more catalogue fits or mock-count inflation. |

## Publication conclusion

R175 adds a substantive, reproducible candidate extension to R32: exact common-fibre information loss, identifiable intervals, stable reference changes and an actual processing-control application. The combined R32–R175 methods manuscript is defensible as a drafting target. A new observational anomaly paper is not supported. Missing joint end-to-end map/systematics covariance blocks a physical likelihood; it does not block the exact mathematical statement or conditional descriptive demonstration.
