# Targeted independent-review closeout

The independent reviewer used a fresh context and separately reconstructed
the native data with singular-value least squares, paired covariance and
constrained primal optimization. Requested model: gpt-6.2-astra/high;
observed model identity: unavailable. Its original report is preserved as
INDEPENDENT_REVIEW.md, not edited to retroactively claim a different review.

1. The dimensional tolerance counterexample is fixed, rerun locally and on the
   owner's device, and independently checked by the reviewer.
2. Coefficient norm versus sky RMS, unrestricted common bias and empty joint
   versus nonempty marginal regions are explicit in the manuscript.
3. The closest physical and methodological priors are cited; general template
   fitting, rank inversion and Minkowski area are not claimed as new.
4. Coverage is conditional on a fixed training/response residual experiment,
   averaged over calibration and new target, with archive selection declared.
5. The candidatewise occupancy statement, background reference temperature and
   unit-bearing physical map were corrected in the final manuscript source.

The reviewer supplied a Solar-axis sensitivity as a supplemental calculation.
Root subsequently implemented and reproduced it in the production runner and
added it to the manuscript explicitly as an exploratory diagnostic. This
postdates the report's note that the calculation was outside the article.
No new independence claim or second broad review is inferred from that change.

The final build and mathematics evidence are in PAPER_BUILD.json,
COMPUTATION_MANIFEST.json, MANIFEST_VALIDATION.log and EXECUTION_RECEIPTS.json.
The build check verifies a PDF and references; the manifest check verifies
identity and finite execution, neither worldwide novelty nor physical truth.
