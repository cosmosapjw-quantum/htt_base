# What changes when more harmonics are fitted to the same temperature sky?

The HTT inference attachment compared the estimated quadrupole at several maximum fitting multipoles. This calculation asks whether the *signed changes together* are unusually large for a matched Commander sky processed in the same way. For each observed or simulated PR3/FFP10 realization, take the five real temperature quadrupole coefficients from each of the R156 cut-sky fits with upper multipole 2, 3, 4 and 6. Concatenate the three successive differences. A contribution common to the four coefficient vectors cancels exactly. A mask can leak higher harmonics into the fitted quadrupole, so the differences can remain nonzero even for a noiseless sky. The comparison tests the stability of this particular data reduction.

The 300 FFP10 realizations have matched CMB and noise IDs (00000–00299) across all four fits. Each observed vector has one counterpart in each reduction. For the 15-dimensional primary statistic, center and whiten the 301 difference vectors with their common sample mean and covariance and retain their squared norms. The map-to-score operation is permutation-equivariant. If sky and simulated realizations are exchangeable under the specified null, the upper rank of the observed score is an empirical test, conservative with ties. A second calibration fixes the metric using only the 150 even simulation IDs, then ranks the observation among the 150 odd IDs and itself. The two comparisons share input data. All three 5-dimensional comparisons in the JSON are descriptive.

The changes have harmonic-coefficient norms 3.648, 6.916 and 6.511 μK in order of fitting depth. The full covariance has rank 15, with eigenvalues 0.0313–140.70 μK². The observed squared distance is 8.295 and its upper rank is 265/301 (0.880). The fixed-training upper rank is 141/151 (0.934). In both calibrations this is an ordinary change under the paired FFP10 simulations, with larger changes common. The trace of the joint change covariance is 418.335 μK². The signal-only and noise-only traces are 418.315 and 0.00302 μK² with a finite-bank symmetrized cross term of 0.01698 μK². This decomposition concerns variation of the bandlimit differences, rather than absolute quadrupole measurement error.

This result uses R156 PR3 Commander temperature and the actual cut-sky fitting basis. R36's PR4 Commander polarization morphology has a different input and observable; PR4 frequency or polarization maps do not calibrate these PR3 temperature ranks. Foreground residuals omitted by FFP10, the physical quadrupole prior and independently calibrated polarization remain separate inputs to physical inference. Conditional coverage concerns SQ-CMB-NULL and downstream sky-estimator sensitivity in L02, without changing the canonical acceptance.

Replay from the repository root:

```sh
python -m scripts.r162.commander_drift docs/research_program/observational_publication_20261015/R156_LOCAL_R155_EXECUTION_20261201/J1 --output /tmp/commander_drift.json
python -m pytest -q tests/r162/test_commander_drift.py
```
