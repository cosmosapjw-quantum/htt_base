# Final Gaia–NVSS population-projection discriminator

## Outcome and stop decision

With exactly the reconstructed entropy weights and support, replacing the per-source2×2 astrometric precision metric by scalar entropy weight×I2 reduces the descriptive dipole quadratic form from6.952(GLS) to3.286(population WLS). Spin-z changes from-3.572±1.592 to-1.078±4.311 microarcsec/year. There is no stronger result that changes the portfolio ranking. Stop this route here; no new balancing constraints, favorable-direction selection, or further null expansion was performed.

This is a different projection estimand and efficiency, not a causal isolation of the effect of precision-weighted colour. Heteroscedastic measurement errors still exist in the observations; they simply do not determine the fitting metric.

## Execution and identity

Read-only inline execution in the canonical repo `.venv`, BLAS/OMP/MKL1, CPU affinity0–7. Exit0,22.49s process runtime. Deterministic entropy reconstruction took20.30s; scalar fit and42 paired delete-one fits took0.137s. No new observational download or remote production write.

The original read-only run did not persist per-source weights remotely. The same unchanged entropy script and source bytes were therefore replayed, and original GLS delta reproduced exactly(max difference0.0 microarcsec/year). Counts, successful cells and patch list were checked against the previous saved result before scalar fitting. The reconstructed weights were then held fixed.

- ScriptSHA256: `fe23b8ffc3ba5c5d33e94e91506db958f0ba9df502118abd5b6ab69bec6dbd5a`.
- ResultSHA256: `20f064061cc37e5482f04702c63cb3a343498a4c9a310072256b28ef7c59762f`.
- Entropy weights float64 little-endian SHA256: `9dd472cdaeea882daa40fbf0b69518981d92e5aff7e11d993f16387b2b934458`.
- Support boolean SHA256: `c42a34a9de388951d4ad7e0967d2004b857a4ec7e09ae99f1fe47bf22027dd39`.
- Ordered source IDs on support SHA256: `e95dd81e91a248ec4e6fca35f86c69352873756cd15ac164bb8d7e773c9d8adc`.

Exact same158 cells and42 patches,11053 radio and510786 comparison rows. ESS11053 and250288.49. First/second covariate moment balance from the entropy analysis is unchanged, with maximum absolute mean SMD1.13e-10.

## Estimand

For each group independently, minimize `sum_i w_i ||mu_i-B_i beta||^2`, with original full16D VSH design and scalar entropy weightw_i. Both tangent components use the identity metric. This is a weighted source-population least-squares projection. In contrast, the original GLS minimizes `sum_i w_i (mu_i-B_i beta)^T C_i^{-1}(mu_i-B_i beta)`.

The same complete NSIDE2 patch is removed from both groups in each of42 replicates. Cell-local entropy objectives outside the removed patch are unchanged, so the prior exact balancing-refit equivalence applies. Normal matrices are actually refit after each deletion. Their full-sample condition numbers are15.189(radio),15.263(comparison).

## Full coefficient difference

Radio minus comparison, microarcsec/year. SD is paired spatial jackknife sensitivity, not calibrated physical covariance.

| Index | Sector | Delta | SD |
|---|---|---:|---:|
|0|E1 x|+7.112140|5.042780|
|1|E1 y|-1.301096|5.958764|
|2|E1 z|+0.429631|3.696411|
|3|B1 x|-3.404101|5.778910|
|4|B1 y|-2.650748|3.914278|
|5|B1 z|-1.077772|4.311488|
|6|E2 basis0|-3.616011|8.042746|
|7|E2 basis1|-0.295935|6.044635|
|8|E2 basis2|-7.422846|8.208776|
|9|E2 basis3|-6.516801|9.593964|
|10|E2 basis4|+6.045711|10.589825|
|11|B2 basis0|-7.695226|6.670111|
|12|B2 basis1|-4.458960|8.328615|
|13|B2 basis2|+2.302578|7.953863|
|14|B2 basis3|-1.860309|10.201064|
|15|B2 basis4|-14.231314|7.604517|

Descriptive Q: E1(3D)2.323098; B1(3D)1.047315; dipole(6D)3.285629; all16D24.046031. All16 coefficients and full16×16 covariance are preserved, as are the original GLS coefficients/statistics. No p-value or physical/causal/frame/GW claim is assigned.

## Reproduction after root integration

The scalar script reuses the exact entropy script through `runpy` and checks the saved previous result:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 .venv/bin/python r173_gaia_scalar_projection_probe.py --entropy-script r173_gaia_entropy_probe.py --previous-result r173_gaia_entropy_probe_results.json
```

Run from the repository root so existing `scripts.*` inputs resolve. The command shown assumes the three supplied files have been placed at the displayed paths by the root writer. The actual agent execution supplied the same source code inline and wrote no remote files.
