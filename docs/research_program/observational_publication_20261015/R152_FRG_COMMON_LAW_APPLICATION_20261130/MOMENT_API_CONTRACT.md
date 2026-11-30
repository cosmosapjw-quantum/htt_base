# R152 moment-realization API contract

Status: theory-to-code handoff after exact prototype execution. The prototype is `moment_prototype.py`; production changes begin only when the parent opens the coding track.

## Input identity and array conventions

The mathematical core handles **one ray at a time**. `moments` has shape `(2*d+1, p, p)`, with d≥1; R151 uses d=3, hence `(7,p,p)`. Native p=3 refers to full Cartesian tensors. A declared reduced real I/Q/U screen uses p=2. Multi-ray arrays remain a wrapper concern; shape `(7,nray,3)` from `spectral_moments.py` is I/Q/U and is not accepted as if it were matrix data.

`arithmetic='exact_rational'` accepts nested sequences or an object ndarray whose entries are Python `int`, `fractions.Fraction`, or explicit rational decimal-free strings such as `"153/1225"`; a SymPy backend may additionally accept `Integer` and `Rational`. Boolean values, complex values, NaN, infinity, unspecified symbols, floating arrays, and non-symmetric matrices are rejected. This mode must not silently apply `Rational(str(float))` or `limit_denominator`.

`arithmetic='exact_binary'` accepts a real finite NumPy floating ndarray and converts each stored value using its exact binary integer ratio (`Fraction.from_float` or equivalent), after validating the intended dtype. For the R151 adapter the original producer fields are float64. Float32 values may be explicitly admitted as their exactly represented float32 values promoted losslessly to float64; float128/longdouble must be rejected or converted through its own exact ratio without a float64 cast. Integer/object arrays must use the exact-rational path. Record original dtype, source SHA-256, ray index, frame, screen representation, and reference temperature. The exact core receives rational matrices after this explicit conversion.

The prototype's `exact_binary` helper is a bounded float64 demonstration, not the complete production dtype validator. Its caller explicitly starts from `float.fromhex` of native float64 values.

Matrix symmetry is checked exactly on supplied entries. A floating asymmetry may be reported but cannot be repaired by averaging while retaining original-input certificate status. No moment clipping, nearest-PSD projection, background normalization, or rank tolerance is part of the exact core.

For exact reduced-screen input, the adapter takes native `(7,3,3)` rational moments and a declared `(3,2)` real matrix E whose finite binary coefficients are converted exactly. It computes `E.T * M[k] * E` in rational arithmetic and records E. These entries differ in general from a previously rounded `(7,2,2)` array. Positive contraction is a forward implication; reduced feasibility does not certify full3D feasibility. No exact orthonormality assertion is needed.

All entries and operator eigenvalues are dimensionless in R151's log-temperature convention. `T_reference_K` remains a separately recorded positive temperature. Frequencies ξ are dimensionless; physical intensity conversion retains h=2πħ, k_B, and c.

## Proposed core functions

### `hamburger_realization(moments, *, arithmetic, metadata)`

Returns an exact decision for the supplied even-degree polynomial tuple on ℝ.

1. Build H with shape `(p*(d+1),p*(d+1))`.
2. Check H≥0 by exact rational elimination, retaining a negative vector if it fails.
3. Check `ker Hlow ⊆ ker Hshift`, where both matrices have shape `(p*d,p*d)` and shifts are 0 and 2.
4. Solve the linear system `J(X)*K=0` for a symmetric p×p next moment X, with K any exact kernel basis of H. The number of unknowns is p(p+1)/2. A free choice may be zero; identify it as a construction choice.
5. Return the exact rational operator witness below, or a failure witness.

Decisive statuses are `feasible_exact` and `infeasible_exact`. Unsupported input types are validation errors, not physical infeasibility. An actual resource/time limit may return `unresolved_resource_limit` with partial evidence. A numerical eigensolver alone cannot return `feasible_exact`.

### `hausdorff_realization(moments, interval, *, support_authority, arithmetic, metadata)`

The interval is an explicit ordered pair of finite exact rational numbers a≤b for this exact implementation. General algebraic endpoints require a separately verified exact algebraic backend. `support_authority` is a nonempty structured source or reference; the interval of a synthetic fixture is authorized by the fixture definition. An automatically fitted atom span is a property of the chosen witness and must not be relabeled as native support authority.

For a<b, solve the two rational range systems A_±X_±=B_± and verify A_±≥0 and U−L≥0 exactly. A_± have shape `(p*d,p*d)`, B_± and X_± shape `(p*d,p)`, and L,U shape `(p,p)`. Return all Hermitian feasible next moments as the Loewner interval `[L,U]`; optionally return its midpoint's operator witness. This is a matrix interval, not independent bounds on entries.

The a=b case verifies `M[k] == a**k*M[0]` with M0≥0. Zero mass is permitted and returns the zero measure. Reversed endpoints, absent authority, or invalid types are input failures. If the adapter is called on a native job without support authority, report `interval_status='not_evaluated_missing_support_authority'` while allowing the independent Hamburger analysis to run.

## Exact rational operator witness

For rank r≤p(d+1), return:

| Field | Shape | Meaning |
|---|---|---|
| `G` | `(r,r)` | Exact positive-definite Gram matrix of a selected quotient basis |
| `T` | `(r,r)` | Multiplication operator in that basis, satisfying `G*T == T.T*G` |
| `V` | `(r,p)` | Constant-polynomial embedding |
| `next_moment` | `(p,p)` | Exact selected M_(2d+1) |
| `basis_indices` | `(r,)` integers | Independent Hankel columns used to define the quotient |
| `rank` | integer | Exact rank, with no threshold |

The verification identities are `M[k] == V.T*G*T**k*V` for every supplied k and for the selected next moment. G>0 is an exact predicate. For an interval witness, `G*(T-aI)` and `G*(bI-T)` are symmetric PSD. r=0 uses empty G,T and `(0,p)` V and all moments zero.

T is **G-self-adjoint**, not generally symmetric in Euclidean coordinates. Its eigenvalues are real and define finite atom locations. If A=G^(1/2)T G^(−1/2) has spectral projectors P_λ and Vhat=G^(1/2)V, the atom weight is Vhat.T P_λ Vhat. These facts follow from the exact proof. Returning G,T,V is a constructive finite certificate even if a numerical algebraic-eigenvalue display is omitted.

A separate `numerical_atoms` operation may diagonalize a whitened Hermitian operator and return approximations. Record reconstruction residuals and `atomic_arithmetic='floating'`. Such a display is not an exact eigenvalue isolation proof, a B3/B4 witness, or a native support certificate.

## Failure witnesses

A failed H PSD check returns a rational vector c of length p(d+1), split into polynomial coefficients c_0,…,c_d. The reported exact q=c.T H c<0 must be independently reproducible as Σ_(i,j)c_i.T M_(i+j)c_j using untouched inputs.

A shifted-kernel failure returns v of length pd with `Hlow*v == 0` and `Hshift*v != 0`. Under H≥0 this invalidates the polynomial multiplication map and proves no positive representing measure exists for the supplied tuple.

A range failure returns v with `A*v == 0` and `v.T*B != 0`. A bound-order failure returns z with `z.T*(U-L)*z < 0`. Leading-localizer PSD failures return their exact negative quadratic vectors. Validation failures remain distinct from these mathematical results.

## Full carrier and observation interfaces

`verify_joint_atomic_witness` consumes one nodes array `(natoms,)`, one PSD weights array `(natoms,p,p)`, the original moments, B3/B4 each `(p,p)`, and support metadata if supported existence is claimed. It checks all nine functions on the same candidate. Exact algebraic/symbolic mode must prove every residual zero; undecidable symbolic equality returns `unresolved_symbolic`, not failure or success. Numeric mode reports residuals and `candidate_matches_numerically`; it must not return exact existence merely because a tolerance is met.

`candidate_failed` means that this atom list failed. It does not establish emptiness of the full completion set. `same_witness_status='not_established'` remains the default for a polynomial operator witness. A full optimizer for movable atoms is outside this bounded implementation unless separately added and validated.

Supported spectrum envelope: at positive ξ the analytic inequality is `nP(ξ*exp(-a))*M0 ≤ N(ξ) ≤ nP(ξ*exp(-b))*M0`. In words the lower coefficient is f(a), upper f(b), with f(u)=nP(ξe^(−u)) increasing. This algebraic ordering is correct because the expressions contain exp(−a) and exp(−b), respectively. Output units are occupation. Signed Stokes errors use a common positive matrix error envelope, never per-component positivity.

Floating evaluation of a proved endpoint or Taylor envelope is labeled `analytic_bound_evaluated_float`; if outward-rounded interval arithmetic is not implemented, no `certified_numerical_interval` status is emitted. An absent native support premise leaves supported envelopes uninstantiated. R151's support-free second-order bound additionally requires B3 on the same positive measure and remains unapplied by a polynomial-only result.

## Native adapter: fixed finite scope

Read and verify original R151 `FIELDS.npz` bytes and report/input receipt hashes. Reuse the 29 prior exact negative-witness jobs. Apply the new exact classifier to the existing 14 selected rays in the four previously unresolved jobs; no exhaustive all-ray or new native campaign is required.

The executed prototype found 14 full3D negative exact witnesses and 14 positive-definite reduced H3 matrices of rank 8, with rational operator witnesses. The negative values were independently recomputed directly with `fractions.Fraction` from raw native hex and saved coefficient vectors. This gives **four additional jobs with a selected stored-full3D negative witness**, conditional on preserved receipt identity, not an all-ray classification. The reduced result covers only the named rays and the declared exact E contraction. Full3D vs reduced states both appear in output.

Report fields include `scope='selected_rays'`, `selected_rays`, `total_rays_in_job`, `source_fields_sha256`, `source_frame`, `screen_representation`, `exact_input_interpretation`, `polynomial_status`, `same_witness_status`, `interval_status`, `native_positive_law_status`, and `observation_bound_status`.

## Acceptance fixtures and completed prototype evidence

Executed in `PROTOTYPE_RESULTS.json`: uniform sharp M7 interval; uniform support-free witness; Gram-positive nonrealizable tuple; its interval rejection; singular noncommuting matrix atoms with L=U=M7; the same singular support-free witness; zero measure; collapsed interval; a tiny exact negative diagonal retained; absent support authority rejected. Each successful operator checks the complete original moment identities exactly.

`INDEPENDENT_NEGATIVE_CHECK.json` re-evaluates all 14 new native negative vectors using direct Fraction arithmetic and no SymPy import. `WOLFRAM_INITIAL.json` preserves the first 0^0 summation defect; `WOLFRAM_CORRECTED.json` preserves exact uniform and full-carrier ambiguity checks. This handoff does not claim production API tests, project installation tests, or native execution.

The first prototype uses SymPy 1.14.0 and NumPy 2.3.5 in the local environment. Actual dependency versions are read from the result record; production may use a lazy optional SymPy import or an explicitly declared dependency, with its environment availability verified in C2–C4. No dependency is assumed from the prototype alone.
