# R165 existing-code inventory and conditional linear-PV component

Date: 2026-12-03. This note records an executed physical covariance component for the fixed Pantheon+ experiment, using an already installed CAMB. It does not claim empirical joint-null calibration or a cosmological detection. No catalog downloads, installations, environment changes, or repository writes were performed by this subagent.

## Bounded inventory and selected execution

The authorized remote device was cosmosapjw, ID edd1b263-56a0-4391-8a2a-677dd00eabf5. Inspection was limited to package metadata, actual installed API signatures, immediate children of relevant project directories, the applicable repository instructions, and the fixed Pantheon producer.

| Existing resource | Observed status | Use in this task |
|---|---|---|
| Installed CAMB | Version 2.0.5, /home/cosmosapjw/.local/lib/python3.12/site-packages/camb | Executed for the reference linear matter spectrum, H(z), sigma8, and fsigma8 |
| Installed Cobaya | Version 3.6.2 | No sampler needed for this fixed-reference covariance calculation |
| classy, nbodykit, pyccl in default Python | Not importable by find_spec | No installation attempted |
| /home/cosmosapjw/cobaya_packages/code/CAMB_2.0.6_master_unused | Directory exists | Not used; runtime identity is the installed 2.0.5 package |
| /home/cosmosapjw/workdir/htt_external_physics_20261015/reference_code | AniCLASS, AniLoS, legacy_bianchi_VIIh directories | No new solver adoption needed for the scoped isotropic-LSS component |
| /home/cosmosapjw/Dropbox/RKTE_GENERAL_RKT_HARMONIC_HANDOFF_20261110/RKT_AC_COSMO_03_20261125 | fftw_oracle.cpp, fftw_oracle.csv, fftw_oracle filenames | No usable N-body mock-covariance API was established by this bounded inspection |
| RKTE_ACTIVE_WEB_20261129 | Existing collective/joint-cosmology and CLASS evidence archives | Archive contents were not broadened into a new search; no mock-generator API is claimed |

The inventory therefore reduced the immediate blocker through CAMB, without making claims about all RKTE contents or the absence of other external codes.

## Reference experiment and assumptions

Use the existing fixed selection zHD > 0.023, zHD <= 0.10, IS_CALIBRATOR == 0: **411 rows, 349 distinct CIDs**. Directions use ICRS RA/DEC; pairwise covariance is rotationally invariant. Radial coordinates use exactly the existing radiation-free flat-Omega_m=0.3 convention,

\[
r_i=\frac{c}{100}\int_0^{z_{{\rm CMB},i}}
\frac{dz}{\sqrt{0.3(1+z)^3+0.7}}\quad {\rm Mpc}/h,
\qquad c=299792.458\ {\rm km\,s^{-1}}.
\]

The selected reference parameters are assumptions, not a fitted cosmology:

\[
H_0=70\ {\rm km\,s^{-1}Mpc^{-1}},\quad h=0.7,\quad
\Omega_m=0.3,\quad \omega_b=0.0245,\quad\omega_c=0.1225,
\]
\[
\Omega_K=0,\quad \sum m_\nu=0,\quad N_{\rm eff}=3.044,\quad
A_s=2.1\times10^{-9},\quad n_s=0.965,\quad \tau=0.06,\quad T_{\rm CMB}=2.7255\ {\rm K}.
\]

The full actual CAMB parameter representation, including numerical defaults, transfer-redshift settings and primordial-power settings, is serialized in the result JSON. WantCls=False; the matter spectrum is linear.

The resulting sigma8(0) is **0.8264050134803574** and fsigma8(0) is **0.42376551250751615**. For this massless-neutrino reference model use \(fD(z)=f\sigma_8(z)/\sigma_8(0)\), interpolated over 65 transfer redshifts. CAMB's actual API defines fsigma8 through the velocity-density correlation for general models, so the scale-independent interpretation is specific to the stated late-time reference assumptions. Official documentation: https://camb.readthedocs.io/en/latest/results.html#get_fsigma8 . Installed signatures and runtime results were also inspected.

The largest relative difference between CAMB's radiation-containing comoving background and the fixed position convention is **8.7578677735e-6**. Positions retain the exact fixed convention; H(z) and the growth prefactor come from CAMB.

## Covariance derivation and units

For an irrotational linear growing velocity field,
\[
\boldsymbol v(\boldsymbol k,z)
=i\,aHfD\,\frac{\boldsymbol k}{k^2}\delta_0(\boldsymbol k).
\]

After converting k to h/Mpc and the spectrum to (Mpc/h)^3, define
\[
q_i=\frac{H(z_i)}{h(1+z_i)}\frac{f\sigma_8(z_i)}{\sigma_8(0)}.
\]
For \(\boldsymbol r=\boldsymbol x_i-\boldsymbol x_j\), the angular Fourier identity is
\[
\int\frac{d\Omega_k}{4\pi}\,
\widehat k_a\widehat k_b e^{ikr\widehat k\cdot\widehat r}
=\frac{j_0(kr)+j_2(kr)}3\delta_{ab}
-j_2(kr)\widehat r_a\widehat r_b.
\]

Thus the radial component is
\[
C_{ij}^{v}=
\frac{q_iq_j}{2\pi^2}\int dk\,P_0(k)
\left[
\frac{j_0(kr)+j_2(kr)}3\,\widehat n_i\cdot\widehat n_j
-j_2(kr)(\widehat n_i\cdot\widehat r)(\widehat n_j\cdot\widehat r)
\right].
\]

This is a covariance of linear functionals of the same random field, hence PSD before numerical approximation. At zero separation,
\[
C_{ii}^{v}=\frac{q_i^2}{6\pi^2}\int dk\,P_0(k).
\]
This one-dimensional radial variance is one third of the local vector-velocity variance in the isotropic model.

The model is an **unconditioned** LSS velocity covariance evaluated at fixed coordinates. It is not the residual covariance after conditioning on CF4, the observed density field, the observer's velocity, or shared distance calibrations. No ordering between this component and the unknown actual total covariance is claimed.

## Transport to existing coefficient estimators

The magnitude Jacobian matches the existing R165 endpoint, which fixes the zHEL luminosity prefactor and changes the comoving-distance argument:
\[
J_i=-\frac5{\ln10}\frac{1+z_i}{H_{\rm flat}(z_i)\chi_i},
\qquad C^\mu_{ij}=J_iJ_j C^v_{ij}.
\]

This is the derivative of the stated endpoint convention, not an assertion that every relativistic luminosity-distance perturbation term is included.

Let the frozen released-covariance GLS estimator be \(\widehat\beta=B Y\), after fitting the existing nuisance design. The reported component contribution is \(B C^\mu B^T\). Exactly the same B is applied to the benchmark
\[
C^\mu_{250}=\operatorname{diag}\{(250\,{\rm km\,s^{-1}})^2J_i^2\}.
\]
This isolates the effect of a physically structured covariance on the same estimator.

**No component was subtracted from, added to, or substituted into the published full covariance.** The published VPEC column cannot be treated as a cleanly removable shared-velocity block without its full provenance. In particular, all rows remain in the original released-covariance calculation; duplicate CIDs are not turned into independent spatial realizations.

## Final corrected numerical results

| Quantity | kmax = 0.2 h/Mpc | kmax = 1 h/Mpc |
|---|---:|---:|
| Median radial-velocity SD, km/s | 280.800305 | 305.219306 |
| Correlation effective rank, tr(R)^2 / ||R||F^2 | 26.744452 | 35.940555 |
| Smallest / largest eigenvalue | -2.903e-17 | -2.893e-17 |
| Coarse-to-fine covariance Frobenius change | 2.548e-5 | 5.440e-5 |
| Kernel interpolation probe error / I0(0) | 3.899e-12 | 1.917e-11 |

The effective rank is a descriptive property of this normalized model covariance. It is not a chi-square degree of freedom, a count of independent mock universes, or a substitute for an estimator-specific sampling analysis.

Joint four-template coefficient component standard deviations:

| Fixed coefficient | LSS, kmax 0.2 | LSS, kmax 1 | Independent 250 km/s benchmark |
|---|---:|---:|---:|
| released_zHD | 0.198750 | 0.210433 | 0.127832 |
| cf4_128 | 0.319833 | 0.328199 | 0.140486 |
| cf4_gp64 | 0.344938 | 0.350725 | 0.118340 |
| cf4pp | 0.217125 | 0.225327 | 0.110738 |

These are contributions to uncertainty under the model and frozen estimator. They are not a refit of the four amplitudes and do not imply a detection. The corresponding five-STF covariance matrices and component standard deviations are in the JSON.

The kmax=1 calculation is an ultraviolet-cut sensitivity of the linear spectrum; it does not validate linear physics through k=1 h/Mpc. The full covariance matrices at the two cutoffs differ by approximately 5.595% in relative Frobenius norm. Long correlated modes materially affect the projected uncertainties even when a diagonal velocity dispersion has comparable magnitude.

## Numerical-domain correction and validation

The initial request used kmin=1e-5 h/Mpc. A targeted domain check found that the installed CAMB interpolator actually supports
\[
k\in[7.142857066355646\times10^{-5},\ 1.4999998807907104]\ h/{\rm Mpc}.
\]
The implementation now sets the integration lower limit to max(1e-5, interpolator.kmin) and validates the upper limit before any evaluation. No result is obtained by extrapolating outside that domain. Missing power below the lower limit is an explicit infrared truncation of this model component, not a fitted correction.

The initial output, NPZ and script were preserved remotely with the suffix .initial_out_of_support. Their values are superseded. The numerical correction changes the quoted velocity SDs by about 0.0014 km/s and is retained as a resolved numerical-domain finding.

Four local tests passed after the correction: direct angular quadrature of the Fourier tensor; the zero-separation identity with an analytic Gaussian spectrum; rotational covariance, amplitude scaling and PSD; invalid geometry rejection. The fixed 411-row computation separately checked PSD, zero-separation normalization, direct-quadrature interpolation probes, and a doubled quadrature/radial grid. Tiny negative eigenvalues are at rounding scale; no eigenvalue clipping or diagonal jitter is applied.

## Exact execution and provenance

Final calculation completed with exit code 0 in **4.885 seconds**, using **/usr/bin/python3, Python 3.12.3, CAMB 2.0.5, NumPy 2.4.2, SciPy 1.17.0**. All BLAS/OpenMP limits were set to at most two threads. The current repository virtual environment was not used for CAMB; the kernel tests do not import CAMB.

Default-Python imports of the existing Pantheon producer emitted caught optional pandas numexpr/bottleneck NumPy-ABI warnings and a Matplotlib Axes3D warning. These are recorded as runtime warnings; the scientific calculation completed with exit code 0. No package or environment was modified.

Reproduction command:
```bash
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 \
python3 /home/cosmosapjw/htt_r165_session_20261203/linear_pv_component.py \
  --repo /home/cosmosapjw/Dropbox/bianchi/htt_base \
  --output-base /home/cosmosapjw/htt_r165_session_20261203/CAMB_LINEAR_PV_COMPONENT
```

| Artifact | Identity |
|---|---|
| Executed proposed module SHA256 | f03aff3dc10374cbf738088aaa895e78b06a9dc974610f34563a7ab3ddea1ad1 |
| Installed camb/camblib.so SHA256 | f6e0cfb59f919ad166e801306096a723d61c6e6b73a3e1135dd2a2096f5bffcf |
| Final remote component NPZ SHA256 | 5068d3c84e513c6b2a994c94545643c4a43bf00e8eb2b0c75f0c0f80a78f9a30 |
| Final remote result JSON SHA256 | 6e72750b58f342c51caa05f1df81fb8665c93356d09f3a7f2bac072665a24bef |
| Pantheon data SHA256 | 1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8 |
| Published full covariance SHA256 | abf806d966485e64afdb359c87bffc0ecc00d05eff0a31ced66f247385df0fdc |
| Actual imported Pantheon producer SHA256 | c72178752d15dec8b3fb51b5083a7c56ae600f5ed8453011a15ae6d09dcdf360 |

Remote output files are /home/cosmosapjw/htt_r165_session_20261203/CAMB_LINEAR_PV_COMPONENT.json and .npz. The result JSON and proposed source/test are also available in shared scratch as linear_pv_component_results.json, linear_pv_component.py, and test_linear_pv_component.py. The remote run log is CAMB_LINEAR_PV_COMPONENT_RUN.log in the same directory.

This subagent authored the implementation and conducted the listed checks. Independent code/scientific review must be supplied by root or another reviewer before production adoption. The covariance algebra and source physics are established ingredients; this task's contribution is a scoped executed model component and a reproducible comparison on the existing fixed experiment.

