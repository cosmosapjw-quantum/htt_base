# Read-only cross-data investigation: executable handoff

Initial observed repository HEAD: `2da8f5a1879fa1eda58fc5e281150c936abd879f` on the existing owner checkout `/home/cosmosapjw/Dropbox/bianchi/htt_base`. All remote computations below were read-only, with OMP/OpenBLAS/MKL threads limited to one. No observational downloads, native BASS work, commits, or remote production writes were performed by this worker. Source-bounded exploratory computations are complete; root owns production integration, tests, independent review, and publication.

## Findings that can be carried into production

1. **Radio: a source-conditioned relative-flux effect with heldout prediction.** The cleanest matched sample has 26,047 compact, isolated sources at a 10 arcsec matching radius. A low/high-only spectral and morphology model leaves a declination coefficient of about 0.0183 in the mid/NVSS log-flux residual. Adding sky terms reduces spatially heldout mean squared error by 0.4005%. The effect survives the 5 arcsec sensitivity. Its transfer to thresholded counts fails at the higher threshold, so a universal count correction is not established.
2. **Planck: a component-consistency discrepancy under a restricted reference.** Commander and SMICA must use their same-realization cross-covariance. Shared sky variance largely cancels in their difference. The observed contrast lies beyond every heldout reference row, but the CMB-plus-noise banks omit a foreground-residual law. This is not a calibrated cosmological significance.
3. **SDSS: correct parent grouping, without a new large dependence failure.** There are 256 parent boxes and eight observer views per box. Parent-disjoint calibration is appropriate. The measured mean-variance effect is consistent with weak view dependence, and controlled repeated splits do not confirm a systematic large calibration penalty. Actual SDSS coefficients remain unremarkable under the specified mock reference.

All three calculations are complete in scratch. The exact scripts and JSON results listed below are ready for the root's production integration. DESI and Gaia overlap checks are inventory results only.

## Final source code and results in shared scratch

- `radio_cross_exploratory.py`, SHA256 `f6241b9fa6cddd07a05ecbc7d8e0a427adbf644d9e513162c21a1294ed74fa97`. Final script includes all seven variants, both matching radii, three block sizes, paired bootstrap, full dipole covariance, parent/source selections, outer-only covariates, spatial holdout, and threshold200 for the >=100mJy sample. The final numerical components were executed in two bounded passes, not one replay of the combined final main.
- `radio_cross_exploratory_results.json`: first five variants, 30 configurations and ten spatial holdouts. Preserve its original invalid >=100mJy sample / 100mJy-mark diagnostic as failed exploratory evidence.
- `radio_count_threshold_correction.json`: fixes that structural count-threshold error to200mJy. The corrected result still fails universal count transport; it is not a favourable replacement.
- `radio_outer_controls_results.json`: two outer-only-control variants, 12 configurations and four spatial holdouts. These are the cleanest predictive-control results.
- `planck_paired_cross_exploratory.py`, SHA256 `012337276cf66da697325c1bb77071601b2423c32fc76ae2f3dcf569a3c0b5d2`. Numerical calculations executed; final input shape/finiteness/ID and zero-mean-direction guards added afterward for production use. Parent root should run its own normal guard tests.
- `planck_paired_cross_exploratory_results.json`: complete initial real-data paired calculation.
- `sdss_parent_cross_exploratory.py`, SHA256 `a310feaca6e285168ef3dc06a62c8e8c30bed6212eef6b81cf2ead471c06032b`. Complete final code executed, including three-way controls.
- `sdss_parent_cross_exploratory_results.json`: initial parent-aware result.
- `sdss_parent_cross_exploratory_with_controls.json`: authoritative complete result, adding controls that reject interpretation of one bad split as a general dependence failure.

## 1. Strongest new bounded result: matched radio spectral closure

### Exact source identities

| Source | Path | Rows used before matching | SHA256 |
|---|---|---:|---|
| RACS-low | `/mnt/extdrive/htt_downloads/htt_r108/radio/derived/racs_dr1_galcut_v01_columns.npz` | 2,123,638 | `80aa50ecbf0172ba7571b95a5c99df29eabb8359cd91ee298d1d7280881db4e7` |
| RACS-mid | `/mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv` | 232,472 after flag2 exclusion | `f9697561baed9b059960b97ddd8fcf0946d0340f97a8d08393c952a4ae3cff91` |
| RACS-high | `/mnt/extdrive/htt_downloads/htt_r164/radio/racs_high_v01_15mjy.csv` | 261,361 after flag2 exclusion | `ec11479fa40a9f7949746bdca1eb3377acc2d563242054ede6063a6c998355e8` |
| NVSS | `/mnt/extdrive/workdir/raw/new_acquisitions/radio_hi/RACS_SBI_20261117/Full_NVSS_combined_named.dat` | 1,773,488 | `52eb576c1e3e71837f2fca26121789ccc0b316152cca3f25ea2f37ea8ef5a38e` |

These four SHA values were recomputed from current files. Bytes: 152904706, 24180000, 27474674, 140767191 respectively.

Low NPZ contains id, ra, dec, total_flux_source, peak_flux, their errors, gal_lat, s_code. Mid/high CSV contain id, ra, dec, dec_corr, total_flux, peak_flux, flag. Use corrected declination for mid/high. NVSS whitespace table contains source_name, ra, dec, integrated_flux, integrated_flux_unc, peak_flux, peak_flux_unc. Fluxes follow the existing provider's mJy / mJy-beam convention; its objects are Gaussian catalogue components, not necessarily complete physical galaxies.

The exact R164 21935-pixel mask is reconstructed through `scripts.r108.radio_racs_dipole` helpers at NSIDE64 RING, ICRS coordinates. Low all-flux coverage, |b|>10deg and low declination coverage intersect the R65 NVSS carrier's pixel set and declination>=-37deg. Result uint8-mask SHA256 is `1c4b81c16f5620c59ded044a53f6bb7b560dd3285c5ee4bf83b6f31d41bd1f19`. R65 carrier SHA is `a51da9a98c3d0563446eb61f21aceff69fbfeed5446ec74471177170b8664e89` and its path is in `base.CARRIER`.

### Matching and model

Mid is the anchor. Match unit vectors with scipy cKDTree; require nearest neighbours reciprocal between mid and each of low/high/NVSS. Distances are exact chord-to-angle conversions. This is anchored matching, not an all-six-pair distance constraint. Radius10arcsec gives154079 common positive finite-flux rows on the mask. A 5arcsec sensitivity is reported independently. Isolated means second-nearest object in each catalogue is>30arcsec from the anchor, including the mid catalogue itself. Compact means total/peak in[0.8,1.3] in all four catalogues and low s_code S.

Order of frequencies is low887.5, mid1367.5, high1655.5, NVSS1400MHz. Define

`b_LH = [ln S_H - ln S_L] / ln(nu_H/nu_L)`

`y = ln(S_M/S_N) - b_LH ln(nu_M/nu_N)`.

This cancels each object's pure power-law spectral slope, rather than assuming a common alpha or comparing separately selected populations. It does not remove spectral curvature, source variability between observing epochs, calibration common modes, truncation, or all resolution effects. The outer-baseline outcomes also compare M and N separately to interpolation between L and H; their difference is exactly y, so they are not three independent observables.

Fit ordinary least squares on monopole + ICRS dipole + five STF quadrupoles. Primary clean controls use ONLY outer-band variables: mean(log S_L,log S_H), its square, b_LH, log(total/peak)_L and log(total/peak)_H, all centered. Four-band controls are retained as descriptive sensitivity because they use measured target fluxes. All samples have upper mid flux1000mJy and either lower50 or100mJy.

### Key numerical result

For the compact, isolated, outer-controlled sample50<=S_M<=1000mJy:

| Radius | N | z coefficient | NSIDE4 paired-bootstrap SD | Holdout MSE reduction |
|---|---:|---:|---:|---:|
| 5arcsec | 25962 | .0182709023 | .0035364360 | .3929816% |
| 10arcsec | 26047 | .0182976600 | .0034934725 | .4004833% |

Radius10 full dipole is(-.0000173597,.0044558981,.0182976600), SD(.0014773407,.0017012697,.0034934725). z bootstrap95% interval is[.0115124512,.0254411865]. It is a dimensionless log-flux ratio coefficient per unit sin(declination), not a cosmological number-count dipole or absolute instrument gain. The NSIDE2/8 CR1 z-SDs are .0029729464/.0030962421; all block sizes are retained, not selected for the best significance.

At >=100mJy with radius10, n11099, z=.0158485269±.0047697217 and spatial holdout MSE reduction=.3047209%. The coefficient sign remains, but omnibus-family reference significance does not survive the conservative correction for that smaller sample.

Spatial validation leaves each NSIDE4 block out of training, fits both a baseline with the same source covariates and a model adding dipole+STF terms, then predicts that block. There are125 blocks;76 improve for the primary outer-controlled sample. MSE is .01416875656 -> .01411201306. This is a small but out-of-block predictive improvement; shared training folds mean block counts are not independent trials and no formal CV p-value is assigned.

### Failed transport must remain visible

Train-only angular correction on the fixed selected parent sample changes a marked100mJy mid-minus-spectrum-adjusted-NVSS count coefficient z from .0099974613 to -.0000075351. Radius5 goes .0100411200 -> .0001226419. This is threshold-specific closure on a fixed selected matched parent, not correction of survey completeness.

For the >=100mJy parent, a100mJy marker was structurally invalid because it equalled the selection floor. Changing the marker to200mJy gives a genuine negative result: outer-control radius10 z .0025727115 -> -.0093978193, and radius5 .0023565692 -> -.0094639738. Thus a universal gain correction of count anisotropy is not established, despite the predictive flux-ratio result.

### Sampling reference and multiplicity caveat

The final displayed exploratory family has42 configurations x3 dependent outcomes x2 tests=252. Bonferroni reference quantities are conservative over this finite reported family, conditional on their approximate t/chi-square reference. Radius10 primary full-vector W3=32.419248; nominal chi-square reference4.27e-7, corrected252-reference.00010760. z t-reference corrected.00017012. Do NOT call this a calibrated5sigma result. The1000-draw bootstrap has no centered exceedances, hence empirical tail resolution1/1001; after252 correction that floor is.2517. The smaller numbers require asymptotic extrapolation, not empirical tail calibration. Use effect/CI, all selection sensitivities, and spatial prediction as the strongest supported result.

**Later production update supplied by the root, 2026-12-03:** all 42 configurations were rerun with 20,000 bootstrap draws. The primary outer-control z standard deviation is 0.003510367. Both the centred z and full-vector Wald reference tails have zero exceedances, giving a plus-one empirical reference of `1/20001` and a 252-test Bonferroni value of approximately 0.0126. Updated asymptotic corrected references are approximately 0.00019 and 0.000203. These replace the 1,000-draw tail-resolution limitation for the production run, not the archived exploratory results. This worker has not independently replayed that production run. These remain conditional block-bootstrap references, not a physical five-sigma claim.

The z component is the declination diagnostic specified in the investigation request before the matched-source regression. It is not a preregistered cosmological direction test. The full three-dimensional Wald statistic and every displayed selection variant are retained to avoid claiming an arbitrary best-looking direction or cut.

## 2. New Planck shared-sky component difference diagnostic

### Source chain actually checked

The eight runtime bundles under `/home/cosmosapjw/htt-r156-run-20261201/j1` are byte-identical to repository `docs/research_program/observational_publication_20261015/R156_LOCAL_R155_EXECUTION_20261201/J1/`. Use the repository copies for production. Every bundle has observed[15], signal/noise/paired[300,15], indices[300] exactly00000..00299. CMB fields are five real l=2 coefficients each, T then E then B, in R105 conventions.

L2/L3/L4/L6 mean maximum jointly fitted nuisance multipole. Every output is still l=2; T fits l=0..L and E/B l=2..L, then returns quadrupoles. These are correlated estimator variants using identical raw maps and realization IDs.

Source raw directories:

- Commander cmb AND noise: `/mnt/extdrive/htt_downloads/htt_r105_commander/raw_pairs`.
- SMICA cmb: `/mnt/extdrive/workdir/raw/planck_ffp10/smica/cmb_mc`.
- SMICA noise: `/mnt/extdrive/workdir/raw/planck_ffp10/smica/noise_mc`.
- Observed maps and masks: `/mnt/extdrive/workdir/raw/planck_data`.

### Exact files, cached operators, and provenance boundary

Let `R` denote the repository root `/home/cosmosapjw/Dropbox/bianchi/htt_base`; `W` the historical runtime root `/home/cosmosapjw/htt-r156-run-20261201`; and `J` the repository directory `R/docs/research_program/observational_publication_20261015/R156_LOCAL_R155_EXECUTION_20261201/J1`.

| Role | Exact file or filename rule |
|---|---|
| Reduction implementation | `R/scripts/r156/component_reduction.py` |
| Archived fit operator and observed scores | `J/GRAM.npz` |
| Archived raw-score arrays | `J/COMMANDER_SCORES.npz`, `J/SMICA_SCORES.npz` |
| Archived source manifests | `J/COMMANDER_FILES.json.gz`, `J/SMICA_FILES.json.gz` |
| Analysis inputs | `J/{COMMANDER,SMICA}_L{2,3,4,6}.npz` |
| Original cached score rows | `W/j1/scores/{commander,smica}_{cmb,noise}_{00000..00299}.json` |
| Historical run commands | `W/j1_run.sh`, `W/j1_cmd.sh` |
| Commander raw CMB and noise | `/mnt/extdrive/htt_downloads/htt_r105_commander/raw_pairs/dx12_v3_commander_{cmb,noise}_mc_{00000..00299}_raw.fits` |
| SMICA raw CMB | `/mnt/extdrive/workdir/raw/planck_ffp10/smica/cmb_mc/dx12_v3_smica_cmb_mc_{00000..00299}_raw.fits` |
| SMICA raw noise | `/mnt/extdrive/workdir/raw/planck_ffp10/smica/noise_mc/dx12_v3_smica_noise_mc_{00000..00299}_raw.fits` |
| Original observed maps | `/mnt/extdrive/workdir/raw/planck_data/COM_CMB_IQU-{commander,smica}_2048_R3.00_full.fits` |
| Observed maps actually supplied by the historical run | `W/data/COM_CMB_IQU-{commander,smica}_2048_R3.00_full.fits` |
| Intensity mask actually supplied | `/mnt/extdrive/workdir/raw/planck_data/COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits` |
| Polarization mask actually supplied | `/mnt/extdrive/workdir/raw/planck_data/COM_Mask_CMB-common-Mask-Pol_2048_R3.00.fits` |

The runtime observed maps are ordinary copies, not symlinks. Their corresponding external-drive originals exist and have the same sizes: Commander 1,610,660,160 bytes and SMICA 2,013,312,960 bytes. Both external-drive masks have 201,335,040 bytes. `GRAM.npz` records map and mask SHA256 values listed below. The present investigation did **not** freshly hash each multi-gigabyte observed original/copy pair. Its strongest byte-identity result is the equality of archived and runtime reduced bundles; its raw-input result is cached provenance agreement, file existence, expected filename ranges, matching sizes, and sampled FITS headers. These evidence classes should remain distinct in the production report.

The reduction divides by the released component beam and pixel response, fits the common-mask normal equations, and returns the same real quadrupole coordinates for every nuisance-fit level. The replay starts from archived scores and `GRAM.npz`, not from a fresh all-pixel map reduction. Consequently, it verifies the cached reduction and statistical calculation exactly while preserving the qualification on raw-map replay.

Own-component reduction commands are explicitly in runtime `j1_cmd.sh` and `j1_run.sh`; code is `scripts/r156/component_reduction.py`. Every one of1200 manifest file targets exists with the recorded byte count and the correct component/kind/00000..00299 filename. First/last headers in each component/kind have NSIDE2048,RING, columns INTENSITY/Q-POLARISATION/U-POLARISATION, 1024E vectors, thermodynamicK_CMB. Raw headers lack an explicit shared seed/REALIZAT/COORDSYS/POLCCONV field. Labels and near-identical signal coefficients substantiate pairing, but should not be misreported as explicit FITS-seed verification.

The archived COMMANDER/SMICA_SCORES.npz are exactly identical numerically to all1200 cached scoreJSON rows. Every filename, recorded raw SHA, and byte count agrees with component manifests. Re-fitting all signal/noise coefficients and observed scores at all four L values reproduces each bundle with max abs difference0.0uK. This is a source-chain and arithmetic replay from cached scores, not a fresh full re-read of724GB of raw maps.

R156/J1/GRAM metadata:

- intensity mask SHA23f49a3479073408b83a7f1bb2cca490d9be7f934b2e0e891524b6a1d06a5fc4;
- polarization mask SHAc967e45449596c561c940d7ca0d494f1a26d947e6b5a9ef44185fdbf93b036d4;
- Commander observed-map SHAfe0332e61087ab445656ef272b31578ca4b1edcc7c3784a7662577684e2685a4;
- SMICA observed-map SHA60952c645eb33d151905ddf5837477e15ca02a3261feca4ceca3c3feece4f9ac.

NILC_COND/SEVEM_COND products explicitly borrow Commander/SMICA banks (`cond.py`); do not add them as independent paired realizations.

### Result and claim boundary

For Commander−SMICA L2 T5, observed norm2.165707943uK. Difference covariance trace.0346948016uK² decomposes into signal.0003048592, noise.0342152527, cross.0001746897. The false independent sum of component covariances has trace10743.02909uK², a309643.8-fold overestimate for this difference experiment. Same-ID marginal correlations are .999995–.999998.

Observed difference mean is not simulated zero: bank mean(.2927395,.1408062,.1976337,.0963824,-.0975188)uK, almost entirely noise-derived. Training on even IDs, calibration on odd IDs, yields centered score1129.7856 and rank1/151; symmetric pooled rank1/301. A mean direction trained only on even IDs has projected train mean6.2567 and heldout mean6.2894 versus observed29.728. The16-view maximum of Q/dimension across all four L and T/E/B/TEB also has heldout rank1/151, preserving cross-view row alignment.

These are conditional reference ranks. R156 RESULTS_KO.md J3 explicitly records that these banks contain CMB+noise without a foreground-residual law. The observed foreground/component residual difference need not be exchangeable with that bank. The result is an unresolved component-map consistency discrepancy under the specified reference, not a cosmological anomaly or detection. Absolute single-map temperature limits can remain similar while their paired difference is discrepant: common cosmic variance cancels in the latter.

## 3. Parent-aware SDSS simulation calibration: a useful negative result

Reduced file `/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz`, bytes22783962, recomputed SHA631449f91fb82e99eb62bbe0cb5408a604b08d14f552df78e919555097f5e381. Schema name[2048],n[2048],obs/true[2048,36],cov[2048,36,36], slopes/errors/correlations[2048]. Names form the exact grid R19000..R19255 x suffix0..7.

Primary-source confirmation supplied by stats_derivation: Howlett2022 DOI10.1093/mnras/stac1681 §3.2.1 describes eight observers in each of256 simulations; Lai+2023 DOI10.1093/mnras/stac3252 §2.2 states >=600h^-1Mpc separations are chosen to minimize correlation. Do not claim mathematically independent observers, and do not automatically replace effectiveN by256 either. Root should open the supplied primary refs before citing publicly.

Existing reducer is scripts/r157/sdss_mocks.py. Four Gaussian group-redshift windows have centers(.025,.04,.06,.08), width.012. Each window fits monopole+dipole+STF. The actual reduction is

`obs=A[ln10 logdist + ln(D(z_cen)/D(z_obs))]`,

`true=A[ln10 logdist_true + same redshift shift]`, `noise=obs-true`.

Its working weights use catalogue log-distance error plus250km/s term; they are not a full cosmological covariance model. The new code retains32 dipole/STF coordinates and removes four monopoles, while preserving exact existing operator outputs.

For each field and view, center over parents. With view-cross covariance C_vw and Cbar=V^-2 sum_vw C_vw, the variance of the grand mean is Cbar/P for independent parent boxes. Compare with marginal covariance/(PV), and report whitened mean-variance design effects. This concerns the sample mean, not the covariance estimator's degrees of freedom or calibrated tail resolution.

Observed32D trace effect=.98349015, parent-bootstrap95%[.957009,1.010442]; estimated mean-effectiveN2082.38, interval[2026.84,2140.00]. True effect1.0031468; noise.9832167. Whitened mean view trace correlations are small, max absolute~.0314 in observed field. Negative finite-sample cross-correlations allow estimatedN_eff>2048; do not cap or interpret it as proven extra independent simulations. The selected mean statistic is consistent with weak view dependence.

Even128 parents train; odd128 calibrate. Primary uses fixed suffix0 so each heldout reference comes from a distinct parent. Actual released-sign data has both32 rank56/129(all) and101/129(in_mask); dipole97/129 and119/129; STF102/129 and118/129. All8 training with suffix0 calibration remains unremarkable. All8 calibration ranks are explicitly descriptive, not exact2048-independent empirical ranks.

One fixed parity4-view training/4-view same-parent calibration split undercovered unseen parents (32D91.70%, STF91.02% at its learned95% cutoff). A matched-size three-way control and64 parent+view repartitions show this does not persist:

| Statistic | Mean untouched-test coverage, shared-parent calibration | Independent-parent calibration | Difference |
|---|---:|---:|---:|
| both32 |94.7906%|94.7144%|+.0763pp|
| dipole12 |94.7418%|94.9524%|-.2106pp|
| STF20 |94.6045%|94.8303%|-.2258pp|

Each comparison trains128 parents x4 views; shared and independent calibration both have512 rows; untouched test is64 parents x8 views. Repeated splits reuse the same finite bank and are sensitivity, not64 independent experiments. The result corrects calibration bookkeeping while rejecting a strong shared-parent leakage claim for this summary. Do not headline a newly invalidated covariance or variance inflation of8.

## 4. Secondary overlaps and bounded inventory

Gaia exact qualified input is `/mnt/extdrive/workdir/htt_open_data/a22_20261023/quaia_join/quaia_crf3_join.npz`, pinned SHA2fbaa40a8afe58066064efa8a7784ac508c5b2c67b41c779676eab7df8cf9ef4. API scripts.r106.gaia_null_refit.load_quaia() returns634233 sources with positions in RADIANS, source_id, proper-motion2-vector, per-source errors/correlation, z,G,48-patch and four-shell IDs.

Reciprocal NVSS overlap at5arcsec and integrated>=20mJy is11456 (10175 at3arcsec,12679 at10arcsec). Four shell counts2241/4496/2480/2239. Seventeen of192 shell-patch cells are empty; median58, max188. An actual radio-selected Gaia analysis is possible, but direct reuse of the old full48-patch estimator is not validated. Restrict a common footprint, control z/G/colour and recheck rank. R164 agn_cross_id optical/radio catalogue membership is not this actual radio-flux join.

DESI file `/mnt/extdrive/workdir/raw/2M++/DESI_FP_logdists_fiducial.txt`,4191 rows,6253134bytes,SHA94356f3deb166f012e48ade9d0372a7fe7b67550aeff95dfeb2b991de1e0f766. It contains RA/Dec, individual/group zcmb, logdist/error, velocity dispersion, FP r/i/s and errors, photometry, radii, Sn. Existing scripts/r157/external_checks.py::desi already analyzes CF4-independent subsets, so the file is not untouched.

SDSS `/mnt/extdrive/workdir/raw/2M++/SDSS_PV_public.dat`:34059 rows,20197580bytes,SHA5a3fe8e62f2e18e7fc16ce0bbc3ab302f7859c69770be02fc8b956e702ed378a. Alternative `/mnt/extdrive/workdir/raw/sdss_pv_zenodo_6824749/SDSS_PV_public.dat`:20231640bytes,SHAa48cfd9a9a3c27ff908f98972b2e26536e514b6635f9ed14c656dff3e5075485. Different order/headercase/identifier representation; after PGC alignment all scientific numeric columns exactly match. specObjId versus specObjID parsing differs (9369 float-rounded identifiers, maximum~3072 at10^18). Thus they are not two independent observational data sets; use PGC and preserve source-byte identity.

DESI–SDSS reciprocal matching plus |delta cz|<500km/s yields926 overlaps at3/5arcsec,927 at10arcsec, leaving~3265 DESI nonoverlaps. Matched raw logdist correlation.7899, median DESI minus correctedSDSS+.01197dex; group-z discrepancies reach.00926. A common-redshift rebasing of inferred log physical distance is mandatory before interpreting calibration residuals. Nonoverlapping measurement IDs do not imply independent cosmic fields.

The10643218721-byte `/mnt/extdrive/workdir/raw/2M++/mocks.tar.gz` was only opened to its first member/header, not rescanned. Example first real member MOCK_HAMHOD_SDSS_v5_R19051.5_err_corr contains RA/Dec,z_true,z_obs,z_obs_cen, logdist_true/logdist/error, halo mass, central flag, Cartesian positions/velocities, and FP constituents. Existing NPZ is the economical route for present32D parent-aware work; additional object-level metrics would need a bounded selected-member re-reduction and cannot be conjured from the36-coefficient cache.

## Recommended scientific statement

The strongest new finding is source-conditioned directional relative flux transfer between RACS-mid and NVSS after a low/high-derived spectral slope, with strict shared-source matching and spatial heldout prediction. It removes separate-population confounding within the selected matched sample; it does not remove catalogue truncation or establish absolute calibration. Its limited transport into thresholded counts is an actual negative robustness result. The Planck pair adds a distinct common-mode-cancelling component consistency check, with foreground-law qualification. SDSS contributes a fully grouped recalibration that supports stability rather than a new anomaly.
