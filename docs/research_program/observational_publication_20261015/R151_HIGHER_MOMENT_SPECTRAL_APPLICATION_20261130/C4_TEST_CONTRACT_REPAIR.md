# Observed native test result and one bounded test-contract repair

The first native consumer compilation succeeded. Nine targeted tests executed;
eight passed, and the finite-boost/inverse comparison failed at M4 under a
uniform `4e-15` relative criterion. The initial patch, failed stdout and command
receipt are preserved in `development_attempt_0000/`, `receipts/`, and the
remote `native_build/failed_test_contract_0000/` directory.

This was a conditioning defect in the new test contract. The tested emission
atom has log temperature `u=-0.16` and is boosted by beta=(0.23,-0.11,0.08),
then by the inverse boost. The inverse raw-moment translation combines signed
terms. Its floating error is governed by the sum of their magnitudes, not by
the smaller final moment alone. A fixed relative threshold, independent of
degree and cancellation, was not justified for all moments through degree six.

The repaired test independently evaluates the exact atomic-node formula
`(u+log D)^k J q J^T`, and its two-boost counterpart, bypassing the binomial
implementation. It records the forward and inverse errors and the sum of
absolute inverse-binomial terms for every degree. The roundoff comparison uses
`gamma_n = n*epsilon/(1-n*epsilon)` with a conservative operation count
`n=64+8k` for the scalar recurrence, products/sums and two 3-by-3 congruences.
The scale includes the observed sum of term norms and the propagated first
translation envelope. This finite double-precision check is not an interval
arithmetic certification of transcendental-library errors. Frame closure of
the congruence, Doppler product and log-Doppler sum is checked separately.

**Neither the production formulas nor the original lower-five-carrier
criterion changed.** The production release binary is byte-identical before
and after this test-only repair. The parent's C1 scientific native-parity
tolerances remain unchanged.

The second actual test command exited zero with **9 passed, 0 failed, 189
filtered out**. The tests not selected by the filter have not been claimed to
pass. The largest observed roundtrip relative error is `8.597865322109465e-15`
at M6. Its absolute error is `1.0199891125770776e-19`; the independent atomic
node-reference error is `2.5784119783823367e-20`, compared with an operation-scaled
bound `3.6231733240829323e-17`. M4's observed relative error is
`5.2505611098366e-15`, explaining the original failure.

The other targeted tests independently check shifted finite mixtures,
isotropic equilibrium, both FLRW replay routes, no-collision identity, signed
odd moments, exact lower-moment collision independence, and matching triplet
versus seven-moment streaming. The same-job R150 physical/parity comparisons
are additional campaign work owned by the parent, not evidence claimed here.

Exact final binary and command metadata are in `receipts/BUILD_RECEIPT.json`;
machine-readable finite results are in `receipts/NATIVE_TEST_SUMMARY.json`.
