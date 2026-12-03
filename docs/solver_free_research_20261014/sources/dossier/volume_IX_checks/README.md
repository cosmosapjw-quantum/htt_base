# R163 check scripts (Volume IX)

Run every script from this directory: `fit_onf_evolution.py`, `check_generic_evolution.py`,
`check_spatial_jacobi.py` and `check_screen_rotation.py` load the machinery of
`check_onf_identities.py` by relative path.

Requirements: Python 3, numpy, scipy (for `sph_harm_y`), mpmath. The mpmath scripts work at 40
digits with fourth-order finite differences (step 1e-6) on a generic inhomogeneous test metric
(lapse and all nine triad components depend on t, x, y, z; zero shift); each takes a few minutes.

Sign convention: the scripts use Omega_chk = -Omega, where Omega is the dossier triad rotation of
Volume II (2.25)-(2.26) and Volume IX. A script line such as "omega_s = -Omega.e + ..." is therefore
Volume IX (5.4), omega_s = Omega.e + n:ee - tr(n)/2, in dossier sign.

| script | checks (Volume IX) | residual |
|---|---|---|
| `check_onf_identities.py` | Gauss (3.3), Codazzi (3.4), Raychaudhuri (3.7), energy (3.11), u̇ = e(ln N), photon R and V (5.1), (5.3) | 2e-37, 2e-36, 6e-37, 4e-25, 2e-27, 4e-18 |
| `fit_onf_evolution.py` | shear (3.8) and momentum (3.12) by least squares over all admissible terms (integer coefficients) | 9e-28, 3e-27 |
| `check_generic_evolution.py` | Jacobi index form (3.14), Ricci evolution of K, a (3.9), n (3.10) | 2e-27, 1e-41, 4e-28, 1e-27 |
| `check_spatial_jacobi.py` | spatial Jacobi constraint (3.5); V = g x e; screen transport db = g x b | 2e-27, 6e-42, 4e-41 |
| `check_screen_rotation.py` | screen rotation rate (5.4) | 5e-42 |
| `check_pstf_hierarchy.py` | every coupling coefficient of the PSTF hierarchy (5.9), l = 1..5, k = 4 (edit `k` for k = 3) | <= 4e-14 relative |
| `check_factor_sparsity.py` | Addendum A: selection rules and nonzeros per row of the factorized photon operator (Prop. 16.1); exact central-difference JVP of the bilinear operator (Prop. 16.2). The multipole range in the script is a test parameter, not a solver bound | no entry outside the rules; JVP 2e-13 |

The fit in `fit_onf_evolution.py` also prints the failed identification of the a and n equations
with an incomplete basis (NEGATIVE_RESULTS N1); those two equations are established by
`check_generic_evolution.py`.
