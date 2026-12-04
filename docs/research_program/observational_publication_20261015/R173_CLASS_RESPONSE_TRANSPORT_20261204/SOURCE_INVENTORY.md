# R173 source inventory, read-only

Observed source checkout: `/home/cosmosapjw/Dropbox/bianchi/htt_base`, HEAD `46307e7646fd5831d56495dc144c0928432068b9`, device `cosmosapjw`. No remote writes or observational downloads were performed by this worker. All numerical inspection used the canonical `.venv`, single-thread BLAS, affinity cores0–7.

## Route comparison

| Route | Existing inputs | New executable step | Prior overlap / limitation |
|---|---|---|---|
| CLASS40 × reobserved WMAP K/Ka/Q × Planck353 | All maps, mask families and200 coadd-noise simulations under `/mnt/extdrive/workdir/raw/class_dr1` | Spatially heldout, common-response Q/U template prediction; same statistic through coadd-noise bank; splits as stability checks | Old `run_reboot_class_noise_transfer.py` only transfer geometry and split-noise diagnostics, not external-template heldout prediction. Published CLASS work already measures K–40 synchrotron beta. Need distinct predictive claim, conditional template uncertainty, honest novelty review. |
| Gaia/Quaia × actual NVSS radio associations | R106634233 qualifiedsource join; full NVSS catalog; R165 found11456 reciprocal5arcsec matches | Source-property matched radio-selected vs radio-unmatched vector-field prediction using sparse-support-aware estimator | R164 did AGN catalogue-membership splits, not actual radio-flux joins. Missing spatial AGIS/AGN-centroid joint covariance prevents physical vorticity/acceleration inference. |
| ACT DR6 lensing × DESI LRG/QSO/BGS or Quaia density |13 ACT mapvariants/masks; full DESI catalogs/randoms and Quaia selectionfunction | Foreground-hardened and null-map LSS cross-correlation | ACT raw85-file package has no reconstruction/input simulation pairs. Historical `/mnt/sn850x2t/htt_base_e2e/act_dr6_lensing_sims` absent. README requires exact input/reconstruction simulation transfer for cosmological cross inference; exploratory pseudo-correlation possible only. |

The first route has the strongest ready-to-run common-response input contract. No assertion of decisive novelty follows from local non-use.

## CLASS authoritative file semantics

Directory `/mnt/extdrive/workdir/raw/class_dr1`.

All inspected observed/reobserved Q/U maps: HEALPix RING, NSIDE128, equatorial `COORDSYS=C`, `TEMPTYPE=THERMO`, `POLCCONV=COSMO`, Q/U unitsK. Convert to microK with1e6. Use named columns `Q_POLARISATION`, `U_POLARISATION`, not column0 (which is V). QQ/QU/UU columns of actual maps are hits in seconds, **not** noise covariance. Valid map support exactly144748 pixels, identical across all7 maps below.

| File | SHA256 |
|---|---|
| `class_dr1_40GHz_skymap_n128.fits` | `ba4afc73ed83551927a6d237fc21c7e63e554d87022db059414567101a01ccb3` |
| `class_dr1_40GHz_skymap_m1_n128.fits` | `953e379fd2d7e0fe7abc2f1c640464860d4204cce439cfe27d8f859381b410b6` |
| `class_dr1_40GHz_skymap_m2_n128.fits` | `face4fe290d978fa26dc5617cc305384b60637338e6b3e90ec7658f87c263463` |
| `class_dr1_40GHz_reobs_WMAP-K_n128.fits` | `ea1ce295d6444e36ec2a2fa538d838f8797d7f7eff01cf2f9a5b3df2b26ce278` |
| `class_dr1_40GHz_reobs_WMAP-Ka_n128.fits` | `cba7383ac4c24e5f041da91250112967ad58178ec47d66189cf499c46e4b4b11` |
| `class_dr1_40GHz_reobs_WMAP-Q_n128.fits` | `d215269654dcc300d9d4286424bd8fa62aad67a47394c7660bb37796251b8a8b` |
| `class_dr1_40GHz_reobs_HFI-353_n128.fits` | `9df1121ddef4adf53fbfb16e5975d3d40090a5274795210c1f43eafd2fb52561` |

`FREQ=40GHz` in external reobserved headers labels the CLASS pipeline, not original frequency. `MAP_IN` gives `wmap_band_iqumap_r9_9yr_{K,Ka,Q}_v5.fits` or `HFI_SkyMap_353-BPassCorrected_2048_R4.00_full.fits`.

Primary release documentation confirms external maps are beam-matched, projected through CLASS pointing into synthetic TOD, then passed through full selection/filtering/mapmaking. Thus rK/rKa/rQ/r353 share the appropriate CLASS map response. Source: https://lambda.gsfc.nasa.gov/product/class/class_dr1_reobs_maps_info.html . It does not establish identical source-noise laws or arbitrary new map response operators.

Masks `class_dr1_40GHz_dX_mask_n128.fits` and `...sX...` have binary named columnsd0..d9/s0..s9. Unmasked counts on valid support: d=[133617,132154,130258,128181,125785,122738,119792,115510,110637,103866]; s=[135891,134543,132269,128379,123200,117752,113039,107794,101967,95754]. They derive from PlanckPR3 component brightness and include source mask and CLASS declination boundary. Source: https://lambda.gsfc.nasa.gov/product/class/class_dr1_masks_info.html . These are observationally pre-existing cuts, but the family remains correlated and target-independent choice should precede comparisons.

Noise archive `class_dr1_40GHz_skymap_noise_sim_coadd.tar.gz` (322385324B) contains200 members `class_dr1_40GHz_skymap_noise_sim_{000..199}_coadd_n128.fits`, each2367360B. First member header directly verified: same K/THERMO/C/COSMO/RING128 convention, V/Q/U only. The official coadd bank is preferable to an invented pairing of m1/m2 banks for conditional coadd-noise propagation. No assertion is made that noise captures foreground/calibration errors or source-template covariance. Source: https://lambda.gsfc.nasa.gov/product/class/class_dr1_sims_info.html .

The combinedCLASS–WMAP Q map (`class_dr1_combined_map_QU_40GHz_n256.fits`) and200 combinednoise sims already mix CLASS target and WMAP; do not use as independent prediction target. Official: https://lambda.gsfc.nasa.gov/product/class/class_dr1_combined_products_info.html .

## Reusable loaders

- `scripts.reboot_spectra_polarization.read_qu(path,expected_nside=128,expected_coords='C')` validates named fields, RING/COSMO/units and returnsQ,U,valid,meta in microK.
- `scripts.reboot_spectra_polarization.read_binary_mask(path,column,128)`.
- `scripts.run_reboot_class_noise_transfer.checked_qu(source,reader)` additionally validates THERMO and supportsBytesIO noise members.
- Stream tar with `tarfile.open(path,mode='r|gz')`; read one bounded member throughBytesIO, do not extract uncontrolled paths.
- Existing `transfer_geometry()` explicitly models `Cout=F Cin`. F is1152×1152, V/E/B contiguousell0..383. **It is a spectrum response, not a Q/U or alm phase operator.** It cannot generate CLASS-reobserved QUIJOTE or justify arbitrary spatially varying spectral coefficients after filtering.

Available libraries: numpy/scipy/healpy/h5py/astropy. pymaster absent. MemAvailable~10.4GB atinspection, overall32GB. Complete CLASS maps+templates fit in tensofMB; streaming noise summaries should fit<1GB. All commands≤8cores. No need installnewlibraries for native-pixel map fit.

## QUIJOTE integration boundary

Local `/mnt/extdrive/workdir/raw/quijote_mfi_dr1` includes11/13/17/19GHz full and half maps, nativeand1degree versions, two masks, beam/bandpass products, and component/spectral maps.

- RawnamedQ/U=`Q_STOKES`,`U_STOKES`, unitsmK_CMB; GalacticRINGNSIDE512. Convert tomicroK by1000 and spin-rotate to equatorial. Inspected FITS dataextension lacksPOLCCONV, but local `QUIJOTE_MFI_DR1_Explanatory_Supplement_v1.2.pdf` §3p7 explicitly establishesCOSMO.
- Nativefiles includeWEI_Q/WEI_U andCOV_QU; smoothed1degreefiles have onlyI/Q/U/hits. One-pointweights are not full correlatedpixelnoise.
- Same-horn11/13noise is correlated, likewise17/19; supplement§3.
- **FDEC filtering**: per-declination median removed after equatorialQ/Urotation, excludingGalacticplane|b|<10deg and brightest10%. Supplement§3.1 requires sameFDEC on external maps for directcomparison. FDEC isdata-dependent; generic harmonicbeam smoothing doesnot reproduceit.
- Primarymaskexcludesdelta>70deg anddelta<6deg; CLASSoverlapthen6<delta<30deg. Othermaskallowsdeclination<-12deg butisnot thedefaultscience mask.
- `betas_quijote_mfi_cs_pol_64_dr1.fits` isjointQUIJOTE+WMAPK/Ka+NPIPEpower-lawfit (explicitFITS COMMENT), **not independentlow-frequency-onlybeta**. Do not useas independentexternalconfirmation.
- No localCLASS map-level forwardfilter or CLASS-reobservedQUIJOTE map found. RetainQUIJOTE asseparatefiltered ancillaryroute pendingexplicitoperatorbridge, or do a survey-specificnative-response analysiswithtransferqualification.

## Minimal executable contract

Use the fixedobservedtemplates rK,rKa,rQ,r353 to predict CLASSQ/U in theirsameforwardresponse, withpredeclaredspatialtraining/holdoutand sharedQ/Ucoefficientstructure. A constantlinearcombination commuteswiththelinearresponse; spatiallyvaryingcoefficients generallydo not. Reportout-of-regionpredictiveerror, masksensitivity, splitstabilityandconditionalcoadd-noisepropagation. Noiseperturbationsmustrefittheentireestimator, notjustaddfinalcoefficientnoise. TreattemplateerrorsandcommonCMB/calibrationasuntesteduncertaintyunlessactuallymodeled. A physicalspectralindexrequiresbandpass/colourcorrection andsource-erroranalysis;thermodynamicmapcoefficientisnotbyitselfbeta_s.

Nearestpublished workalready includesK–40betaanddustremovalusingr353 (Eimer2023) andcombinedCLASS–WMAPmapbeta(Shi2024). Newclaimmustthereforebeontransferabilityofmulti-frequencyforegroundprediction oridentifiedfailuremechanism, notfirstcrossinstrumentcorrelationorfirstspectralindexmap.
