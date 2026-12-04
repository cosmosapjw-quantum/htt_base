# R177 equation-to-code contract

| Mathematical quantity | Callable production API | Input domain / units | Evidence |
|---|---|---|---|
| Bianchi brackets, Ricci, scalar curvature | `bianchi_geometry.LieGeometry` | real symmetric N, real a, Na=0; inverse length | Koszul oracle, 16 rotated metric strata |
| Momentum constraint image | `LieGeometry.codazzi_space` | original R68 orthonormal STF basis | metric-dependent SVD rank; exceptional VI plane |
| Fixed-H dust existence | `construct_dust` | H/sigma per second; energy and j in J m^-3 by default; explicit c,G | Hamiltonian/Codazzi closure and causal velocity |
| Physical material tilt | `perfect_fluid`, `Stress.__add__` | beta=v/c relative to geometric normal | one fluid and counterflow mixtures |
| Measuring observer change | `observer_boost`, `observed_stress` | separate beta_observer | Lorentz congruence and rest-frame controls |
| Scalar characteristic field/inverse | `scalar_stream`, `invert_scalar_stream` | identified unit future k, time-Fermi frame, rates per second | 16-type inversion and VIII/IX degeneracy |
| Class B / class A trace | `jacobi_trace`, `class_a_trace_candidates` | supplied a,N0 and scalar curvature | direct Jacobi and Gauss identities |
| Supplied shear jet | `shear_jet`, `timejet_radiation` | Y=(D_t sigma+3Hsigma)/c^2, pure radiative or explicitly residual source | original R69 gauge actually called |
| Pre-Gauss PSD interval | `class_a_timejet_interval` | fixed positive energy/flux; tau in inverse length | exact rational interval, independent generalized-eigenvalue checks; unresolved tangencies raise |
| Complete generator first jet | `sheet_identifiability.generator_jet_trace` | N0_dot plus nonzero sigma in same Fermi frame | constructed exact identity; sensitivity grows near sigma=0 |
| Two allowed-jet sets | `kinetic_sheet_overlap` | already constraint-qualified roots, epsilon>0; positive kinetic body | sharp trace-norm proof, 80 rotated/random constructions, extreme/near-null controls |
| General DEC at total zero flux | `zero_flux_dec_pressure_interval` | total j=0 and unspecified isotropic pressure | spectral interval and kinetic-vs-DEC examples |
| Exact two-branch history | `coasting_history.coasting_background` | t>=ell0/(3c); explicit c,G,ell0; named phenomenological DEC family | exact Einstein projections, conserved source, 4D curvature ratios, analytic photon orbits |
| Massless history trace | `coasting_history.massless_history_trace` | nonzero STF D; nonconstant A; all D:pi supplied by separately collisionless massless radiation | necessary trace only, rotation/scale checks and independent conserved-moment proof |
| Same-direction events | `radiation_views.joint_warm` | finite real signed x; common normalized nonnegative angular weights | rotated grids and independent longitude-root oracle |
| Physical radiation Q | `blackbody_stress`, `observer_gauge`, `landau_frame` | explicit T0+ell2,3 model; contravariant stress J m^-3; future k=-n_sky | R69 direct call, transformed-sky integral, null-frame limits |
| Conditional statistical Q/Pi | `TrainingMetric`, `rank_tail`, `match_ffp_rows` | metric fitted only to 150 even IDs; 150 odd IDs held out | exact source IDs, covariance, step-halving and finite counts |
| Finite transport and rate | `kasner_transport`, `kasner_occupancy` | normal proper seconds, t>=t_e>0; test radiation | R69 temperature oracle, independent integral and emission jump |
| Minimal public input | `acquire_minimal.fetch` | two fixed HTTPS source records, exact size/schema/SHA | 410127 bytes first execution, zero-byte cache replay |

The numerical interval returns a tuple or None only when its floating-point classification is resolved in the implemented sense. `MomentBoundaryUnresolved` is a distinct numerical state, not an excluded physical branch. All array validation preserves realness and STF symmetry. Statistical missing values retain undefined Pi; they are not zero-filled. The formal CAS A1–A4 scope does not include every API, the abstract overlap proof or an all-type global evolution.
