# R150 HFI bandpass application

Read-only actual source inspection used astropy on the authorized remote
device and the local file `R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130/
OBSERVATIONAL_INPUTS/HFI_RIMO_R3.00.fits`. The complete source is
1,005,120 bytes with SHA256
`deb55a5c6f76a8578e86c122f56c3f61998b803818b09c4f3e709897881fe222`.
Official URL:
https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/HFI_RIMO_R3.00.fits

The source contains two BANDPASS_F100 HDUs at indices 2 and 3. Their headers
have different HISTORY modification times; all three arrays and the full
binary-table data bytes are equal. Their table-byte SHA256 is
`b863ddda732859ed70c45affe53d73e37552918f5010b9e7161c85ac8c7337f5`.
The default loader chooses the first equal table and records both indices.
Differing duplicates require an explicitly supplied matching HDU index.

| Channel | HDU | Rows | Negative response rows | FLAG T / F |
|---|---:|---:|---:|---:|
| 100 | 2,3 | 12297 | 0 | 132 / 12165 |
| 143 | 4 | 12602 | 20 | 370 / 12232 |
| 217 | 5 | 12600 | 0 | 242 / 12358 |
| 353 | 6 | 12930 | 0 | 353 / 12577 |

WAVENUMBER is in 1/cm and runs from zero to 600. The exact SI speed of light
gives nu_Hz=100*c*WAVENUMBER. Each table has one zero-frequency row whose
TRANSMISSION is positive. The complete integrands nu³*n and nu³*G have the
exact limit zero there; their zero endpoint is retained in trapezoidal
integration. No response truncation is applied. F143 has minimum response
-0.00043770167394541204. These signed tabulated values are retained, and
their contribution to the calibration denominator is separately recorded.
The response is consequently treated as the supplied measured linear
functional, rather than reinterpreted as an everywhere-positive opacity.

FLAG is a character array of shape (N,1), with values T and F. Every value
and row is retained without flag selection. The first inspection attempted
numeric min/max on this character column and failed; the corrected
inspection reported its dtype, unique values and counts. This read-only
inspection failure did not modify source data or analysis code.

For native scalar occupation I (including background) and signed Q,U,

K_IQU = T_ref * integral R(nu)*nu³*(n_IQU-[n_P,0,0]) dnu
                   / integral R(nu)*nu³*G dnu.

The constants 2h/c² cancel. The implementation divides every nu³ by the
same (10^11 Hz)³ for numerical scaling; this common factor also cancels.
It evaluates complete-table composite trapezoidal integration with at most
64 frequency rows per temporary node-frequency array. Exact-zero trace
nodes are skipped only after confirming their whole 3x3 screen is exactly
zero. Native matrix weights already include their scalar traces and are
never multiplied by those traces a second time.

The separate closed-moment estimator uses
k0=T_ref*integral R nu³ n_P / denominator,
k1=T_ref,
k2=(T_ref/2)*integral R nu³ D²n_P / denominator,
and K=k0*(M0-[1,0,0])+k1*M1+k2*M2.
`apply_moment_bandpass` returns kelvin-valued fields; callers convert to
microkelvin before their declared harmonic/measurement projection. It uses
the native independent spectral moment hierarchy and does not subtract
the finite-mixture remapping spread. Its third-order remainder remains
unquantified without independent positive-measure support/third-moment data.

The same declared channel-average response acts on I,Q,U. The RIMO also
contains BANDPASS_PSB353, but this adapter explicitly uses BANDPASS_F353.
Detector-specific polarization efficiency/leakage, actual detector weights,
component-separation response, foregrounds and noise are separate inputs.

Validation: six local tests passed, including an independent scipy adaptive
quadrature reference; infinitesimal blackbody calibration; response scaling
and frequency-chunk invariance; I/Q/U screen basis and signed response;
duplicate identity/error handling; and cubic convergence of the difference
between the exact finite-temperature bandpass and the second-order moment
estimator. Local astropy is unavailable; actual FITS inspection used remote
astropy, and the final integrated loader/real-data run belongs to root's
remote validation. Native production source and existing analyze_mixture.py
were unchanged by this addition.
