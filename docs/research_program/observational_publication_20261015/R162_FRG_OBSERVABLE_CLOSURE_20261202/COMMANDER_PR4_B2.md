# PR4 Commander polarization on 50 held-out skies

The PR4 Commander full-mission polarization product and 100 full signal-plus-noise simulations (IDs 0300–0399) were reduced in R36 with the same native-NSIDE-2048 binary mask, COSMO convention and spin-2 operator. The delivered products are Galactic pseudo-harmonics. To estimate what the mask and processing may make predictable, extract the five orthonormal real components of each pseudo-E and pseudo-B quadrupole from the packed complex coefficients. For 50 fixed even-ID simulations fit the linear model

```math
b=\bar b + (e-\bar e) A + \epsilon
```

by least squares in row-vector convention. Estimate the full residual covariance on these training rows with 44 degrees of freedom. The other 50 skies set the upper rank of the observed Mahalanobis residual; the observation is included once, so resolution is 1/51. Under independent identically distributed draws from the processed null, this rank is valid conditional on training even if the linear mean is misspecified. The jointly sampled E and B of the observation are used exactly as for held-out simulations. This checks the unconditional distribution of the prediction error; it does not calibrate a test conditional on an externally specified E realization.

The observed residual has norm 0.05723 μK and squared distance 2.014, with upper rank 46/51. Centering B without using E gives 0.08246 μK, squared distance 2.323, and upper rank 44/51. The linear adjustment reduces the observed residual but raises held-out mean squared prediction error from 0.01908 to 0.01998 μK². There is no evidence of a predictive gain in this split. These fits estimate a statistical correlation on the observed mask; they do not supply the instrumental E-to-B transfer or a deconvolved physical B-mode. The finite bank cannot resolve a 1% rejection threshold with this 50-sky holdout. This Commander diagnostic addresses SQ-CMB-NULL without substituting PR3 FFP10, imputing other processing pipelines, or attributing a Bianchi mode.

Replay on the workstation with `python -m scripts.r162.commander_pr4_b2 /mnt/extdrive/workdir/htt_open_data/r36_pr4_actual/analysis`. Each coefficient file is SHA-256 checked against its R36 reduction receipt and the common mask/operator. The aggregate digest in the JSON covers ordered labels, coefficient hashes and recorded source-map hashes. Raw FITS-to-coefficient reduction is inherited from R36. The R162 run starts at those archived coefficient files.
