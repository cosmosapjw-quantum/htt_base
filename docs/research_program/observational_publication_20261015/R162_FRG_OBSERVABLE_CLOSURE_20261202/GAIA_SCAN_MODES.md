# How much can a scan-coupled astrometric field move a nonradial Gaia mode?

K03 asks for a nonradial observable and its matched covariance. The input here is the curl-free quadrupole (E2) of tangential proper motions on the observer's sky. It is fitted jointly with the glide, spin, and curl quadrupole in four redshift shells of 634,233 Gaia/Quaia quasars. We apply the two R103 second-divided-difference rows to the four shell coefficients. Their ten E2 coordinates have units of μas yr⁻¹ per redshift squared. This contrast annihilates affine functions of shell-median redshift. It has a different response to a trend in individual source redshift when the precision-weighted redshift varies within a shell.

The R98 sufficient statistics and two Cartesian components of the tangent field underlie the observed vector. Five R108 ensembles provide separate simulated covariance models. They share the real sky footprint, but the stochastic proper-motion realization in each ensemble is synthetic. The catalogue bank draws independent noise with each source's published 2×2 astrometric covariance. The scan-shape bank uses commanded-scan pixel covariances rescaled to each catalogue trace. Three additional banks add a six-hour scan-coherent error to catalogue noise. Its source coupling is uniform, proportional to standardized colour, or proportional to standardized G magnitude. Each coherent bank uses the primary R108 upper calibration. The calibrating data and static footprint are shared. No new scan simulation or instrument calibration is counted here.

## Estimator

For each scenario, learn a vector on even-indexed draws via the symmetric generalized eigenproblem $C_s v=\lambda C_c v$, choosing the largest eigenvalue with $v^T C_c v=1$. This maximizes projected scenario variance relative to the catalogue baseline on the training set. Numerical scale and basis of the ten coordinates cancel in the ratio. Orient the vector by making its largest absolute coordinate positive. Odd-indexed draws provide an independent variance-ratio estimate on the *frozen* direction. Only after fixing this direction is the data vector projected. Real proper-motion fluctuations, centroid motion and physical signal can each enter this projection.

For $b_c,b_s$ independent held-out simulations let $R=s_s^2/s_c^2$. Conditional on the learned axis and independent Gaussian mock generators, the ratio $R/(\sigma_s^2/\sigma_c^2)$ has an $F_{b_s-1,b_c-1}$ distribution. The intervals below refer to conditional Monte Carlo uncertainty within each pair of models. The four comparisons reuse the same catalogue bank. A familywise interpretation and an unconditional statement on the instrument would require additional steps.

| Scenario | Training variance ratio | Held-out ratio (95% MC interval) | Observed projection in catalogue / scenario SD |
|---|---:|---:|---:|
| Scan covariance shape | 1.51 | 1.09 (0.91–1.30) | −0.66 / −0.63 |
| Uniform six-hour error | 3.70 | 2.55 (2.03–3.23) | −0.26 / −0.16 |
| Colour coupling | 4.42 | 2.84 (2.26–3.61) | −1.34 / −0.80 |
| G-magnitude coupling | 29.03 | 21.23 (16.92–26.96) | +1.09 / +0.24 |

Catalogue-only and scan-shape each provide 500 training and 500 held-out draws. Each six-hour model provides 200 of each. The order-of-magnitude change for G coupling survives held-out directions testing. It identifies a component of measured tangential E2 curvature particularly sensitive to the assumed correlation path. On the one observed sky its projection is small even under the catalogue-only variance. The result does not establish the true amplitude of the G-coupled instrument error and confers no physical vorticity, acceleration, or tilt attribution. The external covariance and independent source qualification remain open.

From the HTT checkout run `PYTHONPATH=. .venv/bin/python -m scripts.r162.gaia_scan_modes --output /tmp/gaia_scan_modes.json`. The default scan banks are in `/mnt/extdrive/htt_downloads/htt_r108/gaia/scan_null`; `--scan-dir` accepts another copy. The R108 summary and all five input banks are SHA-checked, as is the R98 cache through its existing loader. Three focused tests verify common-basis invariance, independence from held-out samples when choosing the axis, and inconsistent-dimension rejection.
