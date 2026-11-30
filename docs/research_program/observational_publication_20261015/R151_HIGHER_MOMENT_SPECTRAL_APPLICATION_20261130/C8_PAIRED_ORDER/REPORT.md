# R151 paired-response moment-order sensitivity

Verified jobs: **20/20**. Computed paired responses: **16/16**. Status: **complete**.

For each source or tail intervention the signed response is first formed as s_K=a_K(first)−a_K(second). The reported order changes are s6−s4 and s4−s2; centered6−raw6 compares the two response representations. RMS magnitudes are never subtracted. All quoted RMS values use ell2–8 and are in **µK**.

Each component ratio is ||delta s||/||s6|| for the same representation. Centered6−raw6 uses centered s6. Exactly zero denominators are recorded as null (shown as —). A large ratio can reflect a very small paired response; it is not a detection statistic.

## Highest requested time resolution: HFI217

Entries in each cell are **T / E / B**. The complete12-frequency/common-HFI population and both requested step counts are retained in the JSON and CSV.

| Geometry | Response | Centered s6 RMS [µK] | Centered s6−s4 RMS [µK] | Ratio to centered s6 |
|---|---|---:|---:|---:|
| VIIh | REC_source, 8192 steps | 0.000207481 / 2.32897e-05 / 2.15757e-05 | 9.55774e-16 / 1.72889e-15 / 1.77723e-15 | 4.60656e-12 / 7.42341e-11 / 8.23719e-11 |
| VIIh | REI_source, 8192 steps | 2.18028e-05 / 4.99246e-06 / 2.54639e-06 | 9.55774e-16 / 1.67524e-15 / 1.90762e-15 | 4.38373e-11 / 3.35554e-10 / 7.49146e-10 |
| VIIh | late_tail_he25, 8192 steps | 0.0313927 / 0.0073769 / 0.00135507 | 9.55774e-16 / 1.45649e-15 / 1.96164e-15 | 3.04458e-14 / 1.9744e-13 / 1.44763e-12 |
| VIIh | late_tail_he35, 8192 steps | 0.0325245 / 0.0076815 / 0.00174064 | 9.55774e-16 / 1.93699e-15 / 2.2355e-15 | 2.93863e-14 / 2.52163e-13 / 1.2843e-12 |
| VIh | REC_source, 8192 steps | 0.00100601 / 0.000161976 / 0.000108999 | 2.54055e-10 / 9.77632e-11 / 6.85172e-11 | 2.52538e-07 / 6.03565e-07 / 6.28604e-07 |
| VIh | REI_source, 8192 steps | 0.00250141 / 0.000566898 / 0.000193912 | 5.33723e-10 / 2.11977e-10 / 1.52786e-10 | 2.13369e-07 / 3.73923e-07 / 7.8791e-07 |
| VIh | late_tail_he25, 8192 steps | 10.5393 / 2.55525 / 0.560737 | 3.16893e-06 / 1.66741e-06 / 8.95099e-07 | 3.00678e-07 / 6.52544e-07 / 1.59629e-06 |
| VIh | late_tail_he35, 8192 steps | 9.62862 / 2.31224 / 0.550548 | 1.04789e-06 / 6.55505e-07 / 2.8933e-07 | 1.08831e-07 / 2.83493e-07 / 5.25532e-07 |

## Raw-order and centering comparisons: HFI217

| Geometry | Response | Raw s6−s4 RMS [µK] | Ratio to raw s6 | Centered6−raw6 RMS [µK] |
|---|---|---:|---:|---:|
| VIIh | REC_source | 9.01913e-15 / 1.44871e-15 / 1.7461e-15 | 4.34697e-11 / 6.22036e-11 / 8.0929e-11 | 3.69634e-14 / 2.96914e-15 / 3.14909e-15 |
| VIIh | REI_source | 7.9626e-15 / 1.48879e-15 / 1.60111e-15 | 3.6521e-10 / 2.98208e-10 / 6.28778e-10 | 3.47161e-14 / 2.78194e-15 / 2.57971e-15 |
| VIIh | late_tail_he25 | 6.90047e-15 / 1.61326e-15 / 1.63077e-15 | 2.19811e-13 / 2.1869e-13 / 1.20346e-12 | 3.55589e-14 / 2.81248e-15 / 3.90408e-15 |
| VIIh | late_tail_he35 | 7.95542e-15 / 1.20395e-15 / 1.93357e-15 | 2.44598e-13 / 1.56734e-13 / 1.11083e-12 | 4.29185e-14 / 2.61501e-15 / 3.19894e-15 |
| VIh | REC_source | 2.5956e-08 / 2.16994e-09 / 2.17582e-09 | 2.5801e-05 / 1.33967e-05 / 1.99618e-05 | 2.39206e-10 / 9.98372e-12 / 1.02126e-11 |
| VIh | REI_source | 5.68475e-08 / 2.99465e-09 / 2.77478e-09 | 2.27262e-05 / 5.28252e-06 / 1.43094e-05 | 2.79634e-10 / 1.01999e-11 / 9.93815e-12 |
| VIh | late_tail_he25 | 0.000154441 / 4.34187e-06 / 2.9672e-06 | 1.46538e-05 / 1.6992e-06 / 5.2916e-06 | 5.97292e-07 / 1.06443e-08 / 8.41983e-09 |
| VIh | late_tail_he35 | 0.000151745 / 4.63504e-06 / 3.49517e-06 | 1.57597e-05 / 2.00456e-06 / 6.34853e-06 | 5.96121e-07 / 1.28677e-08 / 1.07325e-08 |

## Interpretation and reproducibility

This calculation measures truncation sensitivity after the physical intervention contrast has been formed. Common contributions can cancel in that contrast, so whole-field order changes and paired-response order changes answer different numerical questions. A small paired order change alone does not establish a continuum error bound; source-response time refinement and the signed moment diagnostics remain separate evidence.

Every input attempt is verified through the shared R151 loader, including unchanged recorded inputs, prior-comparison scope, and all portable artifact hashes. `PAIRED_ORDER.json` retains selected receipt and artifact identities plus incomplete states. `PAIRED_ORDER.csv` contains every coefficient-first contrast metric. When requested, `SIGNED_PAIRED_ORDER.npz` retains the signed responses and contrasts in µK for all ell0–8 coefficients. No native run or observational-significance calculation is performed here.
