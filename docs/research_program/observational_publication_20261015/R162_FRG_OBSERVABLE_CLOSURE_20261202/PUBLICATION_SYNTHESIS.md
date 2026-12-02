# What the six HTT studies can identify

This discussion uses the 60-node R78 programme as carried through R161 at `506529bbb1a16db683daf72b5833268189534bed`. It addresses all eight writing decisions, eleven acceptance reviews and thirteen data-analysis items in R155. P1–P6 refer to the six prospective papers. The source-qualified numerical statements below retain the release and population on which each was measured. R162 adds the four-window EDD selection refits, the inverse CF4 covariance sensitivity and the comparison of the observables measured in five public analyses. The tables state which results a manuscript can use now and the specific outstanding condition for each broader claim. [R78 programme][r78] · [R155 decisions][r155] · [R161 reconciliation][r161]

## P1. An external shear bound and the law of an apparent distance pattern

In the regular homogeneous model the fixed-observed-redshift distance perturbation is proportional to a single traceless tensor, δ ln D_L = K_L(z) Σ₀:nn, to the order verified in the regular optical transfer. If the independent CMB analysis assigns radius L to the same tensor, its pointwise directional envelope is |K_L| L by Cauchy–Schwarz for the Frobenius norm and unit n. The bound has the probability and prior convention of its CMB source. The registered four-window distance coefficients are evaluated jointly on each of 2,048 equally weighted draws, so the four exceedances on a single draw constitute a single event. On the historical selection all draws cleared the original regular-mode envelope in all four windows. The smallest ratio was 459 for the specified 95% flat-tensor-prior radius. The local test reproduced the registered draws and recorded 20 window, method and patch variants. These results quantify incompatibility between the *size* of the apparent pattern and this restricted regular mechanism. Drawing a hypothesis about the residual requires the joint distribution of calibration, local velocities, tilt and other degrees of freedom. A probability for that hypothesis does not follow from the independent radius or the count of joint exceedances. [R155 §§1.4–1.5][r155report] · [R156 J4][r156]

The new EDD analysis repeated 20 fits of the registered H03 distance–velocity design. For each of the four Gaussian redshift windows we fitted cz against nine distance-weighted angular coefficients, then propagated a common source error vector through the stacked four-window influence matrices. The working group velocity variance combines 250 km/s in quadrature with the distance-modulus error propagated at a reference 70 km/s/Mpc. The 36-dimensional joint covariance enters the same scrambled, antithetic Sobol rule with seed 160916. The EDD baseline matched R158's archived velocity-space coefficients, covariance and all four unanchored joint strict tails. The external regular-mode radius and the optical kernels at the four registered window centres were held fixed across variants.

| Source and selection | Groups | Least apparent/anchor score across draws and windows, 95% flat tensor prior |
|---|---:|---:|
| Historical VizieR baseline | 35,970 | 459.0 |
| EDD baseline | 35,932 | 657.0 |
| VizieR, FP excluded | 9,054 | 277.3 |
| EDD, FP excluded | 8,883 | 191.8 |

The releases share 35,921 baseline group IDs, with 703 changes of method-family label among these IDs. The minimum over all 20 EDD variants is 191.83 at z = 0.06, with FP excluded. It is 164.32 for the 99% flat tensor prior. For all four anchor definitions and every selection, all 2,048 draws simultaneously exceed ten in all four windows. The registered depth operator applies one common first-window anchor at floors 0.1, 0.25, 0.5, 0.75, 1.0 and 1.5. At all 20 fits its output equals the simple amplitude ratio to within 4.45 × 10⁻¹⁶. Selection does matter for depth shape. The median amplitude in the last window divided samplewise by its counterpart in the first is 1.019 on the baseline and spans 0.868–1.376 across variants. The four-centre normalization used for the exceedance gives a slightly different depth statistic, recorded separately. At an illustrative floor of 500, 7/2,048 draws in the FP-excluded fit clip in at least one window. Under the working covariance this isolates a sample-dependent depth contrast even though the anchored exceedance saturates. The depth contrast measures the apparent score. Physical occupancy additionally requires an identified physical sector and its measure. [EDD selection results](EDD_P1_SELECTION.json) · [R158 baseline][r158p1]

**Writing decision S05/S06.** Use the EDD selection sensitivity and its finite joint law for the methods section. Report the historical cohort only for source comparison. The external bound describes the regular homogeneous sector with the fixed centre-kernel approximation. The current selected-source physical covariance, complete-sector anchor, and optical response integrated over each altered window remain outstanding. The broad physical claim remains on HOLD. [CF4 source directive][policy] · [R160 audit][r160]

## P2. An ordinary temperature quadrupole and a treatment-sensitive polarization comparison

The same sky enters every temperature and polarization summary. On the archived Commander FFP10 ensemble the temperature five-component upper counts for the three bank-mean treatments are 287, 292 and 291 out of 301 at L = 2. The seven-view scan yields 3, 49 and 38 out of 301 on those same treatments. The shift is concentrated in polarization, where the five-component simulated B mean has a quadratic discrepancy of about 2,277 on five components. The temperature comparison gives a stable negative result for this specified test. The polarization ranks depend strongly on the mean of the simulation bank. Converting them into a cosmological tail probability would require a matched model for common foreground and instrument residuals. Reporting the temperature result and the sensitivity of the joint scan avoids arbitrary selection among treatments on the same observed sky. [R155 §1.3][r155report] · [R156 J3][r156]

The R162 PR3 four-bandlimit test gives a pooled upper rank of 265/301 for the signed 15-component temperature change. On a separate PR4 Commander polarization experiment, a linear prediction of masked B2 from E2 trained on 50 simulations raises the out-of-sample squared prediction error from 0.01908 to 0.01998 μK². Its observed residual ranks 46/51 in the held-out comparison. Both comparisons keep their own release and observing operator. [PR3 changes](COMMANDER_DRIFT.md) · [PR4 polarization](COMMANDER_PR4_B2.md)

**Writing decision L05/L06.** Use this as a simulation-treatment result. The evidence supports a conditional negative for this temperature statistic and a diagnosis of the polarization calibration. A broader joint morphology claim remains on HOLD. These counts are from the recorded PR3/FFP10 experiment. A PR4/NPIPE Commander experiment needs its own release-specific treatment and counts. [R156 J1, J3][r156]

## P3. How much dependence can account for a CF4 discrepancy?

On the EDD sample of 21,185 groups relevant to the R160 comparison, let d contain the five residual traceless coefficients in each of four survey windows. Let A denote their measurement covariance and B the sample-matched proxy covariance taken from 256 CORAS realizations. Both are positive definite on the twenty recorded channels. Write the cross covariance of measurement and map error as X = A½ K B½. Joint positivity gives ‖K‖₂ ≤ 1. For the difference of the two inputs the covariance is V = A + B − X − Xᵀ. For a bound ρ on ‖K‖₂, R161 calculated the attainable minimum m(ρ) of dᵀV⁻¹d, with the endpoint understood on the supported covariance. The admissible sets are nested. Consequently m decreases weakly with ρ and one can invert it to obtain the **smallest standardized cross-correlation norm capable of reaching a chosen discrepancy**. This is a statement about existence of a compatible joint covariance, conditional on the supplied A and B. [R161 calculation][r161cross]

| Reference for 20 Gaussian channels | Quadratic cut | Smallest attainable ρ |
|---|---:|---:|
| Median | 19.33743 | 0.972782 |
| 90th percentile | 28.41198 | 0.296713 |
| 95th percentile | 31.41043 | 0.161818 |
| 99th percentile | 37.56623 | 0 |

For a positive target t the inverse threshold also has a two-sided numerical certificate. For any signed direction w, set a = wᵀAw and b = wᵀBw. Cauchy–Schwarz gives (wᵀd)² ≤ (dᵀV⁻¹d) wᵀVw, and the standardized cross-norm bound gives wᵀVw ≤ a+b+2ρ√(ab). Every cross block reaching t therefore requires ρ ≥ [(wᵀd)²/t−a−b]/[2√(ab)]. The R161 optimal direction supplies this lower bound; its constructed cross block attains the corresponding upper witness. Both values are recorded for the positive thresholds.

The zero-cross result is 36.01492. The minimum reaches the 95th-percentile reference at ρ = 0.161818. Every permitted cross block below that critical norm leaves the quadratic above the cut. At or above it at least one cross block brings the quadratic to or below the cut. This statement does not locate the actual cross covariance. The finite-mock proxy, source selection and calibration uncertainties preclude treating these reference cuts as a fitted-data significance. The numerical witness norms agree with the quoted critical values to rounding and the maximum relative equation residual is below 2 × 10⁻¹⁵. A separate method-zero-point sensitivity already shifts the same quadratic to 32.224 and 28.168 under assumed 0.02 and 0.05 mag widths. These two sensitivity experiments constrain different unknowns. [R160 fit][r160verify] · [R162 calculation](CF4_CORRELATION_THRESHOLDS.json)

**A comparison at equal units still needs equal windows.** At fixed observed redshift, write e = δ ln D_L. Differential distance moduli scale as (5/ln 10)e. A low-redshift log-distance radial velocity at fixed redshift distance changes to first order by approximately −cz e, in km/s when c is in km/s. For row vector e, write the two observation operators as W₁ e and W₂ D e with D diagonal in row and redshift. A deterministic conversion between the compressed summaries for every possible e exists precisely when ker W₁ is contained in ker(W₂ D). Necessity follows by applying both expressions to any element in ker W₁. For sufficiency assign the image of W₁ e to W₂ D e, which is well defined by the inclusion. Different bins, redshift weights, sky masks or nuisance projections can break that condition. If the row-samples overlap, covariance of the difference also requires W₁ Cov(e₁,e₂) Dᵀ W₂ᵀ. An apparently similar dipole direction or a rescaling from magnitudes to velocity is insufficient for a joint detection. This is the finite linear-observation version of the source-diagram identifiability condition.

| Original analysis and estimand | What determines comparison with HTT |
|---|---|
| Boubel et al. fit angular variation of the Tully–Fisher zero point, including a model with five additional free quadrupole components. The quadrupole is 0.09 ± 0.08 mag, about 1.1σ. | A flow has a distinct radial signature. Their TF luminosity–line-width fit and a grouped 20-channel distance statistic have different nuisance parameters and windows. [§§4.1–4.3][boubel] |
| Stiskalek et al. fit residual dipoles after velocity-field corrections. CF4 W1 favours a dipole within their fixed comparison, while an added radially varying flow rises to about 50 h⁻¹ Mpc and fades farther out. | A large conditional evidence ratio for one fit and an interpretation in terms of residual flow are compatible. Preserve the alternative radial response and the differences between catalogues. [§§4.1, 5][stiskalek] |
| Kalbouneh et al. fit shell multipoles of the logarithmic expansion fluctuation and interpret them through covariant cosmography. Their CF4 fit assumes no cross-measurement covariance, while Pantheon+ contributes its matrix. | The relative role of nuisance modes and off-diagonal noise changes between probes. The window-dependent compression and ρ experiment here give an independent way to characterize that dependence. [§§2–4 and App. A][kalbouneh] |
| Salzano et al. map angular variation of H₀ across distance-modulus shells, chosen with widths tied to distance scatter, and test sample cuts. | Distance-modulus shells select on the noisy distance itself. Their sky map would require a new matched selection and projection before a componentwise comparison with redshift windows. [§IV][salzano] |
| Nusser & Tully fit radial velocity monopoles and dipoles in redshift-space bins with positions, weights and linear velocity covariance. Their 120–160 h⁻¹ Mpc dipole gives 3.40σ locally. Across six bins the dipole statistic is 2.29σ. Adding five quadrupole components in the outer SDSS bins gives p = 0.489, 0.595 and 0.420 for the three ranges tested. | A local dipole, a multibin test and an outer-SDSS quadrupole improvement have different null hypotheses. Component removal also changes the window and covariance. The full-text comparison resolves the ambiguity in the earlier one-line HTT summary. [§§4, 6–7, Table 7][nusser] |

Profiling the actual Pantheon+ flow correction gives Δχ²=4.485 for five common STF coefficients (conditional p=0.482). Under a separate 400 h⁻¹ Mpc windowed, irrotational velocity-gradient alternative only 0.56–1.98% of the directional information survives for a constant tensor. On a separate population of 14 named Manticore clusters the measured shared-draw directional variances are 0.599–1.640 times their independent-marginal equivalents. [Pantheon+ reconstruction](PANTHEON_FLOW.md) · [Cluster posterior](CLUSTER_VELOCITY.md)

**Writing decision H05/H06.** H05 now has a primary-methods comparison for all five analyses and a quantified example of covariance sensitivity on the current EDD subset. A methodological manuscript section can report the inverse covariance result and source-matched window comparison. A cosmological origin for the residual remains on HOLD. A source-independent group holdout, actual map-error law and selection/calibration covariances are the inputs that would change this decision. [R160 §4][r160] · [R161 acquisition record][acq]

## P4. What the radio dipole tests

For the integrated-flux RACS sample the local fit gave a count-dipole amplitude of 0.0198, 4.4 times the catalogue-specific kinematic expectation with a 33° angular offset. In the RACS–NVSS overlap the NVSS amplitude was 0.0134, 3.0 times its kinematic expectation at an 18° offset. The regular quadrupole changes the boost-coupling expression by a fractional scale of order 10⁻⁵ in the recorded calculation. This mechanism cannot explain an order-unity amplitude ratio in that regular regime. However, a clustered population and spatially varying completeness generate dipoles in the observed count field on the same mask. The reported Poisson statistic therefore cannot calibrate the physical significance of the excess. [R156 J6][r156]

On 21,935 common pixels the integrated bright-fraction log-odds dipole along equatorial z changes from +0.05461 (RACS-low minus NVSS) to −0.00031 (RACS-mid minus NVSS). A free declination-ring response makes this component unidentifiable. The source population, frequency and flux estimator vary between the two comparisons. [Common-mask analysis](RADIO_FLUX_COMPOSITION.md)

**Writing decision V06.** Include the exclusion of this small regular-quadrupole correction as a quantitative example. Inference of global tilt from the radio fit remains on HOLD. A matched flux-dependent selection response, clustering covariance and a genuinely predictive shared-frame injection would permit the separate test called for by V05. [R161 overlay][overlay]

## P5. Why a quadrupole limit does not separate all Bianchi families

For an admissible homogeneous regular history in the tested curvature expansion, the leading-order temperature field depends on the contraction g_T Σ₀:nn. Two Bianchi parameter histories mapping to the same Σ₀ and g_T produce the same leading temperature quadrupole. This gives an observable equivalence class even when the histories have different Lie-algebra parameters. On the archived transfer the Commander temperature posterior gave ‖Σ₀‖_F < 1.827 × 10⁻⁵ at 95% with a prior flat in tensor components. A prior flat in its norm gave 1.086 × 10⁻⁵. The distinction between tensor norm, scalar shear and mode-specific amplitude must be carried into a comparison with the 1.0 × 10⁻⁶ regular-tensor bound of Saadeh et al. The scientific contribution available here is the transfer of the *same regular-mode constraint* across observables and its source and prior dependence. [R155 §§1.1–1.4][r155report] · [Saadeh et al.][saadeh]

R162 evaluated four previously missing regular twisted-template rows on the actual PR3 Commander temperature map, with two masks, h=0.25 and n=0.05,0.10. Their 95% shear limits span 1.305–1.343 × 10⁻⁵ in the R155 normalization. Injection coverage ranges from 0.970 to 0.995. This supplements the partial historical progress rows while leaving the strongest-twist comparison open. [Map likelihood and replay](TWISTED_HANDOFF.md)

**Writing decision B05.** A bounded discussion of the leading regular class can be drafted using historical transfer pins. Family discrimination and full-atlas limits remain on HOLD. R156 retained 60 partial progress rows from ten settings. R162 supplies four complete Commander rows; 69 of the 73 specified Commander rows still require complete receipts. The unresolved orientation grid at the strongest twist, Monte Carlo ranks and changed native producer all affect the scientific interpretation of a family-specific limit. [R156 J2, J8][r156]

## P6. Can the observed proper motions test the regular mode?

In the registered regular optical model, the angular proper-motion field scales as H₀ K_D(z) PΣ₀n, where P projects normal to the line of sight. Its units are angular displacement per proper observer time. The historic CMB-to-drift calculation gives a shear-conditioned ceiling below 1.86 × 10⁻⁴ μas/yr in the tested range. The four Gaia shell E2 tensor norms are 6.26, 7.48, 7.16 and 8.22 μas/yr. Their component RMS errors span 2.06–2.75 μas/yr. Conditional on that transfer, the predicted signal is far below the errors. A nonzero fitted E2 on this frame is compatible with a wide range of astrometric patterns. Attributing it to physical vorticity, acceleration or shear needs the source-specific vector response and covariance. [R155 §1.4][r155report] · [R156 J7, J8][r156]

Selecting a proper-motion curvature direction on training simulations and evaluating it on held-out simulations reveals a variance ratio of 21.23 for the assumed G-magnitude-coupled six-hour Gaia scan model. The observed component in that direction is +1.09 catalogue standard deviations, or +0.24 under the scan model. This quantifies what a particular covariance assumption can change on the same physical observable. [Gaia readout](GAIA_SCAN_MODES.md)

**Writing decision K06.** Report the sensitivity mismatch. Put joint physical kinematics on HOLD pending source-qualified redshift and scanning-law calibration, a physically matched observer/emitter frame, and independent common-congruence information. These requirements remain even for disjoint object IDs if the calibrations use the same sky. [R161 overlay][overlay]

## Acceptance and remaining data analysis

Each row names the smallest observation or decision that changes the scope above. Several calculations were already performed locally. Recomputing them with the same bytes adds no independent evidence.

| Review IDs | Evidence already available | Remaining requirement under the original acceptance |
|---|---|---|
| S02, S04, SQ-P1-ANCHOR | Registered four-window pushforward, current EDD refits, independent regular-sector radius | A physical source-specific covariance and qualification of the regular-sector bound for publication. Preserve unconstrained sectors. |
| L03, SQ-CMB-NULL | CMB+noise Commander tests and measured dependence on bank-mean treatment | Release-matched foreground residual law for the scan and a polarization common-systematics model before a joint T/E/B tail. |
| L04 | Original seven-view scan replicated for the available temperature/noise ensemble | Restricted negative temperature interpretation can be recorded. Full joint rarity requires the L03 law under the same selection. |
| B02, SQ-NATIVE | Independent finite numerical agreement for the archived regular transfer and specified modes | Qualify current producer provenance and mode coverage; decaying and vorticity modes need their own physical controls. |
| B03, B04 | Regular quadrupole fit and injection coverage, partial observed twisted grid | Complete actual twisted configurations and orientation/mode resolution, then family confusion with an appropriate observed-sky comparison. |
| SQ-OPTICAL | Local small-shear ray comparison for the regular history | Independent finite-redshift prediction/remainder for cases outside this history and the held-out physical transfer. |

| Data-analysis IDs | Material advance or exact open input |
|---|---|
| S03 | Executed all 20 EDD variants with joint draws and compared with the recorded historical fits. The apparent-selection sensitivity is available. A selected-source physical anchor and full angular/radial response for altered windows remain open. |
| SQ-CF4, H02 | Record new EDD identities and the current restricted cohort. Obtain same-group calibration genealogy and actual coherent velocity/measurement cross covariance. The correlation threshold above gives a quantitative target for the latter. |
| H04, H05 | Five competing estimands are compared above. To discriminate physical explanations fit shared calibration and flow on held-out groups with the survey likelihood. |
| SQ-RADIO, V05, PHY-03 | Fit and inject on the same source-parent catalogue with sky completeness, correlated clustering and held-out predictions in a matched observer frame. Archived dipoles already characterize the Poisson-only sensitivity. |
| SQ-FRAME | Existing registry and regular transform replayed. Supply the actual common source/observer congruence and selection operators for new joint interpretation. |
| SQ-GAIA, K03, K05 | Four public shell fits and local frame fits exist. A distinct non-CRF3 comparison, source-specific scan/AGN covariance and cross-sector error budget are still required. |
| PHY-07 | Varying radius raised the historic design rank from nine to twelve. Evaluate discriminatory power after profiling the EDD sample's angular and radial nuisance responses, with held-out objects. |

R78 still lists 60 nodes and 129 edges. This report executes the writing decisions conditional on their upstream data and adds a comparison and inverse calculation. Source-owner acceptance and measurement of missing covariances remain separate steps.

[r78]: ../R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json
[r155]: ../R155_CLOUD_CONVERGENT_CLOSURE_20261201/NODE_CLOSURE.json
[r155report]: ../R155_CLOUD_CONVERGENT_CLOSURE_20261201/RESULTS_KO.md
[r156]: ../R156_LOCAL_R155_EXECUTION_20261201/RESULTS_KO.md
[r158p1]: ../R158_CF4_EDD_RELEASE_20261201/CORE/CF4_P1_RESULTS.json
[r160]: ../R160_AUDIT_REVIEW_20261201/RESULTS_KO.md
[r160verify]: ../R160_AUDIT_REVIEW_20261201/VERIFY.json
[r161]: ../R161_FRG_FIELD_INFERENCE_20261202/C10_CLOSURE.json
[r161cross]: ../R161_FRG_FIELD_INFERENCE_20261202/CROSS_COVARIANCE_THEORY.md
[overlay]: ../R161_FRG_FIELD_INFERENCE_20261202/NODE_OVERLAY.json
[acq]: ../R161_FRG_FIELD_INFERENCE_20261202/ACQUISITION.json
[policy]: https://github.com/cosmosapjw-quantum/htt_base/blob/506529bbb1a16db683daf72b5833268189534bed/AGENTS.md
[boubel]: https://arxiv.org/html/2412.14607v2
[stiskalek]: https://arxiv.org/html/2509.14997v2
[kalbouneh]: https://arxiv.org/html/2510.02510v2
[salzano]: https://arxiv.org/html/2512.02526v1
[nusser]: https://arxiv.org/pdf/2608.14265v1
[saadeh]: https://doi.org/10.1103/PhysRevLett.117.131302
