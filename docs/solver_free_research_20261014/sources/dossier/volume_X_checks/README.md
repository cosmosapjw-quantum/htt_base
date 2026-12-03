# R164 verification scripts (dossier Volume X)

Each script is standalone (numpy, scipy, sympy), prints its residuals and ends
with `C<n> PASS` or `C<n> FAIL`. Run from this directory with `python3 <script>`.
Wall times are for one desktop CPU core.

| id | script | what it checks | result (R164 run) | time |
|---|---|---|---|---|
| C1 | `check_rkte_moment_transport.py` | RKTE eq. (4.46) all-rank raw-moment transport against quadrature of the advective form, l = 0..4; divergence (4.44); Koszul drift -Gamma(e,e) of an orthonormal triad; Volume IX drift V = RKTE xi + Omega x e + connection term | 2.7e-14; 2.7e-14; 4.4e-16; 8.9e-16 | 0.5 s |
| C2 | `check_spin_weighted_recoupling.py` | weight-s harmonics by eth-raising; Bochner block j(j+1)-s^2; axial streaming (4.34) incl. the diagonal -sm/(j(j+1)); gradient recoupling (4.36) for s = 0, +-2 and L = 1, 2; Volume IX polarization drift: V = grad phi + e x grad psi, band \|j-j'\| <= 2, Omega part j-diagonal, isotropic n gives i s nu/2 | <= 7.9e-13 everywhere | 9 s |
| C3 | `check_observer_boost.py` | boosted rank <= 2 energy moments equal Lambda T Lambda^T; rank mixing exponents 1 and 2 in v; first-order amplitude v(l+1)(l+4)/(2l+1) | 6.8e-15; 1.000/2.000; 2.1e-4 (second order in v) | 0.2 s |
| C4 | `check_positive_filters.py` | RKTE Theorem 4.2 closed form and integer multipliers z^{2l}; Fejer-type SO(3) kernel with exactly band-limited multipliers in [0, 1]; positivity of filtered narrow-beam reconstructions (hard truncation: -12 %); Abel-Poisson tail bound | <= 9.3e-13; filtered minima >= 0 | 1.3 s |
| C5 | `check_semidirect_bandwidth.py` | windowed fibre covariance of P(-Delta_p) for Bianchi V: off-diagonal rate pi/(2a) uniform in the mean k; VII_h (n2 != n3) sidebands at 2 w m; hard banding breaks positivity, Schur taper does not | rate 1.546 (k=20), 1.539 (12), 1.548 (30) vs 1.571; sidebands 0.174, 0.033, 0.0068, 0.0014; min eig -9.0e-2 (hard) vs +4.8e-4 (taper) | 8.5 s |
| C6 | `check_su2_sky_projection.py` | Bianchi IX: single-rank sky projection by tensor operators T^(j)_LM; hyperspherical radial function sin^l chi C^(l+1)_(2j-l)(cos chi); Wigner-Eckart with 6j symbols; banded covariance from an anisotropic block (bands 1, 2 ~ eps; 3, 4 ~ eps^2) | 2.2e-11; 4.5e-14; 6.6e-16; ratios 1.96 and 3.85 for doubled eps | 5 s |
| C7 | `check_ix_block_spectrum.py` | IX block as asymmetric top: even ranks only, rank-L content ~ eps^(L/2) independent of j; propagated block rank-2 content ~ tau j eps; Berezin-Lieb two-sided bounds with verified symbols, width ~ 1/j; Weyl law O(1); density maximum at the separatrix c_2^2 | odd ranks < 3e-16; doubling factors 1.98/3.92/7.77; widths 0.115, 0.050, 0.023, 0.011; \|N - Weyl\| <= 0.35; peak 1.57 vs 1.6 | 2.3 s |

Notes

- C2 builds spin-weighted harmonics symbolically, so its ladder relations hold by
  construction; orthonormality (T1) checks the normalization independently.
- C6 uses a Racah-formula Clebsch-Gordan routine, adequate for j <= 6. C7 builds the
  tensor operators from the ladder operators (T_LL proportional to J_+^L), which stays
  stable at j = 80 where factorial products overflow double precision.
- C5 fits the decay rate of |Khat| / sqrt(Delta) over Delta in [7, 14]; the residual
  1.6 % offset from pi/2 is the fit window and the finite-difference fibre operator.
