# CF4–Pantheon+ source-separated transport: independent theory contract

Status: direct derivation plus synthetic numerical checks; no new observations.
This document fixes the R5–R10 theoretical unit. The new scientific hypothesis is
**transport of a released-distance angular pattern across disjoint distance
methods**, conditional on the released calibrations and observed sampling design.
It is not identification of a separate spacetime shear or a joint independent-data
likelihood. Standard linear algebra below is prior methodology, not new theory.

## R5. Constructive derivation and computational form

Use metric (-,+,+,+), n from observer to source, positive radial velocity receding,
c=299792.458 km/s. At leading low redshift, r is physical distance in Mpc:

    c z = H0 r + n·B + r nᵀ(S_exp + E_PV)n.

The antisymmetric part of the velocity gradient does not enter nᵀE n; its trace
is degenerate with the isotropic expansion/calibration. With STF tensors and
|B|/(cz), ||S||/H0, ||E||/H0 small, the distance-modulus residual at fixed z is

    Δμ = -(5/ln 10)[n·B/(cz) + nᵀ(S_exp+E_PV)n/H0] + higher-order terms.

Thus the geometry and a coherent peculiar-velocity gradient have the same five
columns at this order. The transformation S_exp→S_exp+Δ, E_PV→E_PV−Δ leaves the
prediction invariant. This is a local-order identifiability statement, not a
general no-go theorem for all redshifts or independently specified dynamics.

For the elementary derivation an unnormalised basis q_u=(nx²−nz²,ny²−nz²,2nxny,2nxnz,2nynz) contracts with (Sxx,Syy,Sxy,Sxz,Syz), Szz=−Sxx−Syy. Production code and every X_Q/t_SN formula below instead use the Frobenius-orthonormal basis

    q=((nx²−ny²)/sqrt(2), (2nz²−nx²−ny²)/sqrt(6), sqrt(2)nxny, sqrt(2)nxnz, sqrt(2)nynz).

For production coefficients e, Sxx=e1/sqrt(2)−e2/sqrt(6), Syy=−e1/sqrt(2)−e2/sqrt(6), Szz=2e2/sqrt(6), Sxy=e3/sqrt(2), Sxz=e4/sqrt(2), Syz=e5/sqrt(2). Thus q·e=nᵀS n and ||e||_2=||S||_F is rotation invariant. The norm of the unnormalised coordinate vector is not. The independent derivation used q_u; the implementation uses q. This explicit mapping resolves the independent reviewer finding without changing numerical results.

### Finite-redshift source Doppler check

For a flat FLRW reference let χ_dim(z)=∫0^z dz'/E(z'), χ_Mpc=(c/H0)χ_dim,
and dL=(1+z)χ_Mpc. Neglect lensing, gravitational-potential terms and observer
velocity after a consistent CMB-frame transformation. At first order in u/c:

    z_c = z - (1+z)u/c,
    dL_obs(z) = dL(z_c)[1+2u/c],
    δln dL = -K_SN(z)u,
    K_SN = (1+z)/(H(z)χ_Mpc) - 1/c
         = (1+z)/(c E(z)χ_dim) - 1/c.

K has units (km/s)^−1. Its leading low-z limit is 1/(cz); receding velocity
decreases inferred distance at fixed observed z. This is not a general full GR
correction at finite redshift: velocity evolution, potential terms and indicator
definitions can matter. In particular an FP distance convention need not equal
the bolometric luminosity-distance convention.

### Approved empirical primary response

For released CF4 moduli, use the explicit operational response

    y_CF4 = 5 log10[fV/(1 km/s)] - DM,
    fV = c z f(z),
    K_rel = (1+z)/c [1/z + d ln f(z)/dz].

Method/bin intercepts absorb zero points. The primary design may be

    X_B = (5/ln10) K_rel 300 n,
    X_Q = (5/ln10) K_rel (c χ_dim) 0.01 q.

The coefficients are dimensionless velocity-equivalent pattern amplitudes.
For a mixed-redshift SN endpoint with the observed (1+zHEL) prefactor held fixed,

    y_SN = m_b - 5log10[(1+zHEL)χ_dim(zCMB)] - 25,
    t_SN = -(5/ln10) K_endpoint
           [300 n·b + (cχ_dim)0.01 q·e],
    K_endpoint=(1+zCMB)/(c E χ_dim).

This is a declared released-observable transformation, not the full source
Doppler law. Report the full-Doppler K_endpoint−1/c and 1/(cz) as specified
sensitivity contrasts. Use zCMB consistently for the main raw-flow-equivalent
contrast; using zHD instead defines a residual contrast after the release's
existing peculiar-velocity correction. Do not mix those estimands.

## R6. Independent symbolic verification

Wolfram Language evaluated the first-order series of
5 log10[(cz−εb)/(H+εq)/(cz/H)], returning
−5ε[q/H+b/(cz)]/ln10. The STF trace was zero and contraction gave the basis
above. The evaluator emitted harmless undefined-symbol warnings while returning
the exact formal expression; this is symbolic algebra, not a GR proof. The original tool request, output and warnings are preserved in `WOLFRAM_CHECK_RECEIPT.json`.

## R7. Discriminating numerical verification

`tests/r171/independent_theory_checks.py` executed with Python, NumPy 2.3.5, SciPy 1.17.0,
seed 171608. Results are in the package `INDEPENDENT_THEORY_CHECKS.json`. The finite-redshift toy uses Omega_m=.3121 and H0=70 km/s/Mpc; it checks a generic identity rather than reproducing the main Omega_m=.3 dataset response:

* Full-Doppler kernel analytic versus centered finite difference at z=.01,.03,.1:
  maximum relative error 2.65e−9.
* Geometry+PV STF combined design has rank 5 for 10 columns; repartition of the
  two tensors changes predictions by at most 6.25e−17.
* A low-order source template is in the corresponding target bulk+STF span:
  relative residual after projection 7.95e−16.
* Conditional held-out covariance/mean below agree with the diffuse Gaussian
  coefficient-prior limit to 4.42e−11 and 1.35e−9 respectively.
* A synthetic template copied from pure target noise gives a nominal fixed-
  template Δχ²=73.05. This is a leakage counterexample, not observed evidence.

These checks establish implementation contracts only. They are not new data,
cosmological detections, or evidence for scientific novelty.

## R8. Scientific decision and identifiable quantities

CF4 TF/FP patterns constructed after excluding every SN-bearing group and groups
shared by the two methods reduce direct distance-observation reuse. Released
global calibration dependence remains. Independence of TF, FP and Pantheon+
likelihoods is not established by these cuts. Cross-method agreement is a
conditional robustness observation; disagreement is a measured transport failure.

A bulk+STF source template contains no target angular mode outside that span.
After target nuisance projection onto all the same bulk+STF columns, its unique
increment must vanish. Testing its externally fixed direction/amplitude or a
training-fitted single scale on held-out SN is meaningful as a transport test.
Calling that an additional newly discovered sky component is not meaningful.

Let a=s+p be the apparent STF carrier. No finite model-independent bound on s
follows without a bound or prior on p. If an externally justified set P for p
is available, the identified set is s∈a−P (with the sampling confidence region
propagated). A chosen numerical template/kernel envelope is a conditional
sensitivity set, not automatically a physical confidence region for s.

Novelty remains unresolved until actual data demonstrate a stable cross-method
transport result or a quantitatively new failure with consequences. Known bulk
absorption, low-order degeneracy and FWL projections are not novel contributions.

## R9. Coding and held-out scoring contract

All rows of the same Pantheon CID must stay in one fold. Shared-group removal is
at the group level. A common-support weight using SN positions/redshifts only is
valid conditional on that observed design; call it conditional/transductive
transport rather than a blind prediction of a new population. Construct target
cell mass from unique CIDs. Record retained target/source fractions, per-cell
support and effective sample sizes; large weights cannot create missing support.

For a fixed released target covariance C, split training T and held-out D, and
consider y=Xβ+ε. Templates can be columns of X only if generated without held-out
distance/modulus values. With full-rank X_T define

    Vβ=(X_Tᵀ C_TT^−1 X_T)^−1,
    βhat=Vβ X_Tᵀ C_TT^−1 y_T,
    A=X_D−C_DT C_TT^−1 X_T,
    m_D=X_D βhat+C_DT C_TT^−1(y_T−X_T βhat),
    S_D=C_DD−C_DT C_TT^−1 C_TD+A Vβ Aᵀ.

These are Gaussian conditional predictions with a flat coefficient prior.
Cholesky solves must replace explicit C inverse in implementation. Evaluate
log predictive score with both the quadratic and log determinant; models with
different predictive covariance cannot be compared by χ² alone. With coefficients
fixed before seeing T, remove the A Vβ Aᵀ estimation-uncertainty term.

Conditional-on-template scores do not include uncertainty in the source-derived
template. A source-group bootstrap can provide a sensitivity distribution but
does not resolve unknown global calibration covariance. Avoid adding a new PV
covariance to the released target covariance without component provenance; it
can double-count. Known target off-diagonal C should be retained for conditional
prediction. Folds sharing training/calibration are not independent experiments;
their summed score is not automatically a likelihood ratio or calibrated p-value.

Acceptance tests: sign injection; tensor rotation and trace invariants; local
geometry/PV rank deficiency; exact template-span redundancy; CID/group disjointness;
finite positive Cholesky pivots; no held-out label dependence; source reweighting
uses geometry only; deterministic seeds; physical versus empirical kernels named.

## R10. Stop/restart rule and primary sources

Proceed to actual source-separated fitting and transport. No further audit loop
is needed for the derived identities unless a convention/input changes. Reopen
the earliest affected step if distance conventions or frames change. A study
can close with a precisely scoped negative transfer result; it cannot upgrade an
unresolved geometry/PV decomposition into a discovery.

Sources actually read through primary-page extraction:

* Kalbouneh et al., `https://arxiv.org/html/2401.12291v2`, especially equations
  (36), (39), (41), (49) and Section 9: local expansion gradient and Doppler mapping.
* Kaiser & Hudson, `https://academic.oup.com/mnras/article/450/1/883/1010557`,
  MNRAS 450 (2015) 883: limits of velocity-only distance perturbations and
  velocity-evolution/gravitational-redshift consistency.
* Closest recent integration (literature reviewer independently examining):
  `https://arxiv.org/html/2512.16591v3`; CF4 HAMLET→local expansion→Pantheon+.
* Closest radial-bulk interpretation (literature reviewer independently examining):
  `https://arxiv.org/html/2509.14997v2`; a disappearing apparent dipole after
  radial bulk freedom cannot itself be claimed new.


## Exact independent-check reproduction

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python tests/r171/independent_theory_checks.py --output docs/research_program/observational_publication_20261015/R171_CF4_SN_METHOD_TRANSPORT_20261204/INDEPENDENT_THEORY_CHECKS.json
```

`sky5` in the original experiment is interleaved HEALPix-group cross-validation; it is not a contiguous-region holdout. `followup.py` adds true RA-quadrant and hemispheric target holdouts.
