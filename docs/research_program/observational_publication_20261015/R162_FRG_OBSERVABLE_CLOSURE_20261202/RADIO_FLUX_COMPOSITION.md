# Brightness-dependent selection on the RACS–NVSS common sky

The R156 experiment compares integrated and peak flux counts and source migration between measurement classes. Here one fixed flux definition is used at a time. Among sources with S ≥ S₁, what fraction have S ≥ 2S₁, and does its directional variation agree between surveys? Conditioning on the number selected in each pixel removes a common multiplicative angular exposure from the bright/faint odds. Distinct flux-dependent completeness, source populations, resolution and spectral-index distributions contribute to those odds.

Let independent category intensities be e_p λ_B,p and e_p λ_F,p, where e_p is an arbitrary shared exposure. Then K_p | N_p ~ Binomial(N_p, λ_B,p /(λ_B,p + λ_F,p)) exactly in the independent Poisson model. We fit log(λ_B/λ_F) by a monopole, ICRS dipole and five dimensionless STF quadrupole coordinates using the R108 basis. In the second fit each HEALPix ring gets a free log-odds intercept. Its nuisance columns span the z dipole and the m=0 quadrupole identically. The other four quadrupole coordinates and the two transverse dipole coordinates remain in the fitted design. The ring fit residualizes these six columns against weighted within-ring means at every Newton step. These are surface-composition observations. A flux-independent sky-density dipole would also cancel under the same factorization.

The R65 NVSS carrier and the hash-verified CASDA RACS-low DR1 v01 cache share 21,935 NSIDE=64 pixels. At spectral index α = 0.75, the NVSS thresholds of 20/40 mJy translate to 28.1514/56.3028 mJy at 887.5 MHz using S ∝ ν^(−α). Integrated counts are 90,431 bright out of 175,144 for NVSS and 95,648 out of 184,178 for RACS. The primary signed difference is RACS minus NVSS. All contrasts use the same spatial deletion in both surveys. The 125 NSIDE=4 blocks intersect the mask over 3–256 retained pixels each, so the reported jackknife SDs describe sensitivity to those blocks. Their sampling coverage has not been calibrated.

| Threshold model | RACS − NVSS integrated z | RACS − NVSS peak z |
|---|---:|---:|
| α = 0.50 | +0.07077 | +0.02832 |
| α = 0.75 | +0.05461 | +0.02495 |
| α = 1.00 | +0.04302 | +0.02751 |

At α = 0.75, the integrated model gives (+0.00500, +0.00460, +0.05461) with patch SDs (0.00416, 0.00557, 0.01134). Its dominant coordinate depends on the assumed declination response. Under the 103 free ring intercepts the identifiable integrated pair is (+0.00489, +0.00458) with patch SDs (0.00411, 0.00574). The peak-flux pair is (+0.00334, +0.00014) with SDs (0.00509, 0.00679). Thus a physically arbitrary ring-dependent relative selection absorbs precisely the largest nominal component. These diagnostics supply no calibrated probability for cosmological anisotropy.

From the repo root, run `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.r162.radio_flux_composition`. The observed input and mask SHA-256 are frozen in the JSON. The RACS-low catalogue is described by Hale et al.; an external control with a much smaller frequency extrapolation is RACS-mid 1367.5 MHz, whose 25 arcsec source table the CASDA TAP service identifies as `AS110.racs_mid_25arcsec_sources_v01`. Use `python -m scripts.r162.prepare_racs_mid DIRECTORY` to download and validate the count-limited slice with integrated and peak flux, quality flags, and both reported declinations. Review the mid survey's own coverage and flags before carrying the two-survey estimators to that sample. [RACS-low catalogue](https://arxiv.org/abs/2109.00956) · [RACS-mid catalogue and published field descriptions](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/other/PASA/41.3) · [CASDA TAP](https://casda.csiro.au/casda_vo_tools/tap)

## Near-frequency observed control

We retrieved 232,720 unique CASDA catalogue rows in the declination-buffered selection spanning −42° to +33° with integrated or peak flux ≥20 mJy (or mJy/beam for peak). The ordered CSV occupies 24,180,000 bytes. Its SHA-256 and the exact query appear in RACS_MID_ACQUISITION.json. Duchesne et al. report full 25 arcsec coverage below +30° for RACS-mid. The fixed overlap reaches only +28°. The CASDA field descriptions identify `dec_corr` as the corrected declination and flags 0, 1, 2 as unresolved, resolved and spurious. We used `dec_corr` and flags 0/1, excluding 248 flag-2 entries from the parent slice. With α = 0.75 the nominal 20/40 mJy NVSS thresholds become 20.3554/40.7109 mJy. On the exact overlap pixels, the mid catalogue has 89,457/173,537 bright/selected integrated sources and 69,904/142,383 by peak. [RACS-mid observing footprint and catalogue](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/42CC05A854F5FCD310A87FAEA1E5F578/S1323358023000607a.pdf/rapid_askap_continuum_survey_v_cataloguing_the_sky_at_13675_mhz_and_the_second_data_release_of_racsmid.pdf)

| Signed z composition contrast | Integrated | Paired spatial SD | Peak | Paired spatial SD |
|---|---:|---:|---:|---:|
| RACS-low minus NVSS | +0.05461 | 0.01134 | +0.02495 | 0.01371 |
| RACS-mid minus NVSS | −0.00031 | 0.01119 | +0.03650 | 0.01275 |
| RACS-mid minus RACS-low | −0.05492 | 0.01068 | +0.01155 | 0.01303 |

Thus the large integrated z contrast between 887.5 and 1400 MHz essentially disappears in the 1367.5 versus 1400 MHz comparison, while the peak-flux contrast persists. Changing frequency also changes selection, observing epoch and calibration. The measurements do not isolate a cause. After saturated ring nuisance fits, the integrated mid-minus-NVSS transverse pair is (−0.00154, −0.00705), with paired patch SDs (0.00382, 0.00469). This is an observed, matched-footprint comparison with shared patches, not a catalogue crossmatch or a joint sky-null experiment.

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.r162.radio_flux_composition \
  --mid /mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv
```
