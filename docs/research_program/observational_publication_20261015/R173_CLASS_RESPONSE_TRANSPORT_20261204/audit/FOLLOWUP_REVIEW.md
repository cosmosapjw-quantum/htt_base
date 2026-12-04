# R173 bounded followup: independent closeout

The initial findings in `INDEPENDENT_REVIEW.md` are preserved. The final followup concretely addresses the weak-baseline and calibration-proxy issues. Its affine estimators and masked spin transform are independently reproduced. No remaining implementation defect was found in the reviewed scope. The final evidence supports conditional prediction comparisons and a small added-channel effect; physical spectral interpretation and decisive publication novelty remain unresolved.

## Candidate and independent execution

Final `followup.py` SHA256 is `4b3c0fa12c17e6d2c35cdc0168fec79dc4c71ec919fa14665567af8b7c29f884`. The final result JSON SHA256 is `e4ee497727e38b3b18461e88df94468795d7bb746e6bbe8cba02b27fae8ccf84`; the final noise archive SHA256 is `abc143b4dbc0d046d5ce21e49042e44dca2e695c1deecac78b47b916da83f1cd`. The initial and intermediate candidate hashes remain in their original independent receipts.

For the thirteen-model followup, I reconstructed the raw FITS maps and masks, used the polarized T/Q/U `map2alm(iter=0)` / `alm2map` interface rather than the production `map2alm_spin` / `alm2map_spin` path, and performed direct QR fits and actual heldout vector losses. All thirteen models and four folds were checked on the 5-degree additional-filter setting, with 67388 retained pixels and fold sizes23823,14810,10152,18603. Noise IDs000–002 were each filtered and directly refitted. The process completed with observed exit0.

Maximum discrepancies were5.66e−15 in coefficients,1.23e−14 in MSE and8.60e−16 in normalized noise terms. A direct filter-linearity witness differed by1.95e−14 microK. Fixed-sum0.95/1.05 weights satisfied their constraints to2.22e−16. These checks validate the declared digital operator and estimator; they do not qualify missing external noise covariance.

The later `fit_K_D` addition received a targeted check only: four direct QR fits and three complete noise refits at5degrees. Observed exit0; discrepancies were9.99e−16 in weights,7.69e−15 in MSE and4.72e−16 in normalized noise terms. The already checked filter and other models were reused. This closes the extra-band versus K/D-renormalization ambiguity in the model comparison without repeating the entire review.

Commands use the same canonical interpreter and single-thread environment as the initial receipt, supplying `direct_followup_qr.py` and `direct_fit_kd_qr.py` respectively through stdin. Both scripts and full execution receipts are saved with this report; no remote files were written by the reviewer.

## Source formula and spin/filter semantics

Shi et al. Table1 supplies color-corrected thermodynamic-to-antenna factors t_i, synchrotron scaling s_i to40GHz, and thermal-dust template coefficients d_i. The implemented reference is

    a_i = (t_i s_i)/(t_CLASS s_CLASS)
    predictor_i = a_i r_i + (d_CLASS − a_i d_i) r353.

This correctly predicts the CLASS thermodynamic foreground from a source band after subtracting its dust and adding the CLASS dust. The rounded K reference has weights0.20659843378333625 on rK and0.003369442505946662 on r353. The corresponding CMB multiplier is0.20996787628928293, so the code correctly qualifies this as a foreground-informed reference with residual CMB and source noise. Table1 already includes the stated synchrotron color correction; an additional nominal-frequency conversion would double-count it. [Primary source](https://arxiv.org/html/2404.17567v2)

The fixed-sum0.95/1.05 controls choose their normalization externally and fit only the contrast coefficients. They remain affine in the CLASS map, so the existing noise identities apply. The actual common operator masks the same input support, transforms spin2 Q/U, multiplies both harmonic components by exp[−ell(ell+1)sigma²/2], and reconstructs at Nside128. It is a fixed output-space filter applied to each target, external template and complete noise realization. It is not an inversion of the CLASS response.

The5-degree setting uses the same eroded/guarded evaluation support as the3-degree and native matched-core controls. The6-degree guard is in right ascension: the observed minimum great-circle distance from the nearest quadrant meridian on this core is2.519904degrees. Final metadata now says right ascension explicitly. This establishes the actual geometry and does not claim independent raw sky regions.

The lmax256-versus383 check addresses omitted harmonic tail, not full pixel quadrature convergence. Independent noise000 differences on the core are2.03e−7microK maximum at3degrees and6.66e−16microK at5degrees. Production observed-map maxima are at most2.76e−7microK and5.69e−14microK, respectively. Final metadata makes the truncation-only scope explicit. The nominal filter FWHM is additional to the released response and is labeled accordingly.

## Observed scientific consequence

The following are target-noise-corrected prediction-risk estimates in microK_CMB² per Stokes-pixel. Negative finite estimates remain visible; they are not negative population risks.

| Setting | zero | Fixed published K/dust | Fitted K/D | CMB unit-sum K/Ka/Q/D | Unconstrained all |
|---|---:|---:|---:|---:|---:|
| Native primary,121827pixels |1.605659|0.261269|0.117701|5.287511|0.042436|
| Native matched core,67388pixels |0.673082|0.231279|−0.041119|5.064668|−0.098570|
| Additional3degrees, same core |0.945471|0.144654|0.136367|1.085957|0.123120|
| Additional5degrees, same core |0.756685|0.067989|0.066937|0.438694|0.062697|

Within each setting the comparison is on identical support and loss. Across settings the target itself changes under the fixed filter; the table is a scale-sensitivity diagnostic, not four independent experiments or a physical convergence sequence.

The CMB-unit-sum fit is better than zero at5degrees but remains worse than the published fixed K/dust reference in every tested setting. This resolves the initial rQ-relative improvement: it is real within its constraint family and does not establish superior foreground reconstruction against a simple source-informed competitor. The two competitors have different CMB-preservation properties, which must remain visible when explaining their ranking.

The final ablation separates fitting the K/dust normalization from adding observed Ka/Q columns:

| Setting | Risk(all)−Risk(fit K/D) | Paired plug-in perturbation SD |
|---|---:|---:|
| Native primary |−0.0752650|0.00593685|
| Native matched core |−0.0574503|0.00681710|
| Additional3degrees |−0.0132469|0.00285692|
| Additional5degrees |−0.00424087|0.00199948|

These values support a small pooled conditional prediction increment from the extra observed channels, beyond refitting K/D alone. The coefficients are trained on CLASS data in the other spatial regions: this is CLASS spatial holdout, not independent instrument validation or prediction trained only on the external source channels. The5-degree fixed-reference-to-fitted-K/D change is only−0.00105199, whereas the additional Ka/Q increment is−0.00424087. The remaining improvement therefore cannot be attributed entirely to freely renormalizing the K/dust baseline. It can still reflect averaging several noisy measurements of common sky components. Without the external and cross-instrument noise law, this ablation does not identify additional spectral structure.

The plug-in SDs quantify perturbing the observed sky by the released target-noise bank. They are not calibrated confidence intervals or p-values. In particular, the much smaller Monte Carlo standard error of the mean noise correction is not the sampling error of the observed risk difference. No sigma significance should be formed by dividing the observed difference by that correction error.

## Adversarial closeout and claim ceiling

The strong positive reading is that the implementation now supplies reproducible response-space spatial prediction comparisons, correctly retains training-estimation noise, and measures an additional-channel increment after a meaningful K/D ablation. The strongest rival explanation is template-noise averaging and attenuation, with common calibration and nonlocal response still inherited. Both remain compatible with the result.

Conversely, the initial failure against zero does not exclude polarized foreground signal or make the experiment scientifically meaningless: the published K/dust reference predicts substantially better than zero. Negative corrected estimates do not reproduce a code bug. Passing the code checks does not settle physical covariance, model selection or novelty.

Admit the bounded implementation and the conditional comparisons. State the calibration geometry as a native-resolution proxy, use output-space holdout language, and keep the postinspection nature of the controls. No physical spectral-index/curvature inference, calibrated joint multi-instrument detection, cosmology or decisive independent-paper novelty is established by this run. The concrete findings are addressed; no further optional tests or assurance loop is needed for this C9 closeout.
