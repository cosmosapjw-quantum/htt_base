# A measured flow-correction direction and a coherent-gradient degeneracy on the Pantheon+ sky

**Experiment.** We use the R161 release, sample, redshift convention, reference cosmology and Frobenius-orthonormal equatorial STF design. The retained 411 light curves belong to 349 candidates in 15 surveys. The selected full statistical-plus-systematic covariance includes cross-survey and repeated-light-curve correlations. The fixed design H has survey intercepts, z_HD and the three residual dipole responses n/z_HD. The response y uses corrected apparent magnitudes, z_HEL in the luminosity-distance prefactor and z_HD inside the radial integral. All numerical results use the selected principal covariance, a single Cholesky whitening per fit, and joint nuisance projection. Frozen sample/index and both input SHA256s are in PANTHEON_FLOW.json.

## One actual flow-correction direction

With χ(z)=(c/H₀)∫₀ᶻdu/E(u), set gᵢ=5 log₁₀[χ(z_CMB,i)/χ(z_HD,i)] mag. These are measured release columns with the same z_HEL prefactor. In y=Hη+Dq+βg+ε, β=0 reproduces the published-distance prescription and β=1 replaces its reference radial distances by the z_CMB values at unchanged selection, covariance and H. Interior β interpolates **magnitudes**. It is a calibration coefficient for this specified response, with no velocity-field realization or growth-rate interpretation. Redshift-dependent selection, recalculation of the dipole design and likelihood-level recalibration of the published systematic covariance are outside these fixed-endpoint comparisons.

Let (A,b) be (D,g) after whitening and residualization against H. Profiling β yields J*=AᵀA−AᵀbbᵀA/(bᵀb), compared to J=AᵀA. The generalized eigenvalues of (J*,J) are (1−ρ²,1,1,1,1), with ρ²=‖P_A b‖²/‖b‖². Independently fitting the full linear model gives β̂=b⊥ᵀy⊥/‖b⊥‖² and standard error 1/‖b⊥‖, where the perpendicular removes both the intercept/dipole design and the STF response in whitened coordinates. The fixed-endpoint shift in the five tensor coefficients is q̂(1)−q̂(0)=−A⁺b.

The template spans −0.13667 to +0.08632 mag across selected rows. We obtain ρ²=0.101965 and β̂=0.39319±0.31806. Both nominal endpoints fall within the two-sided 95% interval of the fixed-covariance Gaussian model. The profiled STF fit gives Δχ²=4.48523 (5 df, conditional tail 0.48186). Changing β from zero to one shifts the fitted components by (+0.01037,−0.01406,+0.00342,−0.00293,+0.01719) mag. Profiling changes the five-dimensional test's power at ‖q‖=0.05 mag and size .05 from 0.1464–0.5807 to 0.1454–0.5762. Fifteen delete-one-survey sensitivity fits use new principal covariance blocks and refit H. Across these, β̂ ranges from 0.2521 to 0.5091 and profiled Δχ² from 3.183 to 6.977. These fits overlap.

## What a single flow direction leaves undetermined

An explicit irrotational velocity-gradient model exhibits another response at the same low-redshift order. Let x be comoving displacement measured today, r=‖x‖, K a free symmetric trace-free dimensionless gradient, and v=∇[(H₀/2)(xᵀKx) exp(−r²/2R²)]. Then v⋅n=H₀r (nᵀKn) w_R(r) with w_R=(1−r²/2R²) exp(−r²/2R²). To leading order in z and v/(H₀r) at fixed observed redshift, δm=−(5/ln10) v⋅n/(H₀r). The nuisance has design diag(w_R)D with five unrestricted amplitudes absorbing the conversion and sign. We evaluate r=(c/100 km s⁻¹ Mpc⁻¹)∫du/E in h⁻¹ Mpc. Finite-z optics, amplitude priors, pressure and the evolving velocity field are absent from this conditional low-z response. The frequency and orientation of such flows are unspecified. This model is an analytic alternative and has not been reconstructed from measured velocities.

Let W denote the combined whitening and residualization against H and g. Put A=WD, B_R=W diag(w_R)D. The surviving information on a constant distance STF is J_R=Aᵀ(I−P_{B_R})A. At R=∞ the two column spaces coincide for any angular mask, giving rank zero. For finite datasets with fixed full-rank A, w_R=1−r²/R²+O(R⁻⁴). Hence A−B_R=R⁻²W diag(r²)D+O(R⁻⁴), and P_{B_R}=P_A+O(R⁻²) by full-rank projector continuity and differentiability. Since (I−P_{B_R})A=(I−P_{B_R})(A−B_R),

    J_R = R⁻⁴ MᵀM + O(R⁻⁶),    M = (I−P_A) W diag(r²)D .

The leading coefficient can vanish along particular survey directions; here all five empirical generalized eigenvalues of (MᵀM,AᵀA) are positive. The data verify the expansion: the maximum relative difference between the spectra of R⁴J_R and MᵀM relative to AᵀA is 2.029%, 0.506% and 0.126% at 800, 1600 and 3200 h⁻¹ Mpc. This is a property of the specified template and frozen sample.

| R in h⁻¹ Mpc | relative information, min–max | power at 0.05 mag, min–max |
|---:|---:|---:|
| 50 | 0.2882–0.7000 | 0.0828–0.2275 |
| 100 | 0.4535–0.8841 | 0.1074–0.3790 |
| 200 | 0.0719–0.2482 | 0.0597–0.0971 |
| 400 | 0.00562–0.01978 | 0.0507–0.0533 |
| ∞ | 0 across five components | no identifiable free-STF test |

The generalized eigenvalues use the information after profiling the measured release template. Power uses Euclidean STF norm in mag. Each row is one conditional design. No radius was selected from the data. The radial velocity response changes sign at √2 R, so the modest nonmonotonicity of the first two rows is allowed. Known survey offsets, the dipole and one released correction retain nearly all information; the longer, unmeasured gradients considered here have a different effect. Consequently the robustness to the released correction alone does not identify a homogeneous-expansion mechanism. A qualified external bound on the velocity-gradient field would constrain its amplitude and radial coherence directly.

## Replay and scope

From the repository root run the following. The optional data directory is the one with the two original pinned files. The R161 loader checks their byte identities before analysis.

```bash
OPENBLAS_NUM_THREADS=1 python -m scripts.r162.pantheon_flow --data "$PANTHEON_DIR" --output PANTHEON_FLOW.json
PYTHONPATH=. python tests/r162/test_pantheon_flow.py
```

The independent synthetic regressions compare projected estimates with a full GLS solve under correlated noise, verify the signed endpoint shift, finite-difference the potential and check the exact infinite-radius rank. In the real-data run the nominal Δχ² reproduces 5.18035103 to the implementation threshold and the rank-one information identity holds for the primary and all survey-deleted fits. The incoming FRG/HTT calculation provides a materialized common-law separation criterion and observed baseline (§§IV–VI). This calculation supplies the measured flow direction and a physical family of alternative responses on those same rows. It qualifies neither CF4 zero-point/selection covariance nor a Bianchi shear identification, and supplies no observer-matched joint null.

Sources: [pinned Pantheon+ table, covariance and dictionary](https://github.com/PantheonPlusSH0ES/DataRelease/tree/c447f0fea703fcd0fff57de5000947b5ca81286b/Pantheon%2B_Data/4_DISTANCES_AND_COVAR/), [Carr et al., redshift and flow corrections](https://arxiv.org/abs/2112.01471), [Brout et al., released covariance and likelihood](https://arxiv.org/abs/2202.04077). The windowed-gradient family, asymptotic calculation and empirical numerical values above are derived here.
