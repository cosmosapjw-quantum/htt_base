# R152 moment realization: exact extension, native application, and observation contract

Date: 2026-11-30. Selected work: R2–R5 theory construction and coding handoff.
Scientific state: **derived**, **literature-supported** for the compact-interval criterion, and **exactly checked** only where the attached execution record says so. This document is not a production-code acceptance receipt.

## 1. Source and conventions

The input is the supplied `HTT_BASE_FRG_THEORY_HANDOFF_20261130` attachment, in particular `math_moments/MOMENT_REALIZATION_AND_TRANSPORT.md`, `moment_exact_checks.py`, `COMPUTATION_CONTRACT.json`, `MOMENT_PROVENANCE.json`, and its repaired exact results. The canonical project HEAD was independently read as `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d` before any R152 writes. Read project consumers are `htt/obsstat/spectral_moments.py` and `scripts/r151/realizability.py`.

At one ray let W be a finite positive Hermitian p×p matrix measure. Define

\[
u=\log(T/T_{\rm ref}),\qquad M_k=\int u^kW(du),\qquad B_s=\int e^{su}W(du),\quad s=3,4.
\tag{R152-M1}
\]

For a real I/Q/U screen, p=2 and W=(1/2)[[I+Q,U],[U,I−Q]]. Q and U are signed Stokes components; the positivity predicate applies to W. Native tensors are stored as real symmetric 3×3 Cartesian screen matrices; a fixed real 3×2 matrix E produces EᵀM_kE exactly. If E consists of finite float coefficients interpreted as exact dyadic rationals, its exact orthonormality is not assumed or needed for this forward positive-measure implication. A positive reduced measure does not conversely prove that the original 3×3 tuple has a positive measure.

The quantities u, M_k and B_s use R151's dimensionless occupation convention. Set ξ=hν/(k_B T_ref), h=2πħ. The occupation spectrum is

\[
N(\xi)=\int (e^{\xi e^{-u}}-1)^{-1}W(du).
\tag{R152-M2}
\]

The physical intensity is I_ν=(2hν³/c²) tr N. Metric signature remains (−,+,+,+). This is a moment-analysis extension of the existing radiative carrier; it introduces no new spacetime equation, collision closure, initial condition, or native temperature bound.

## 2. Odd-degree interval theorem, including singular data

For Hermitian M_0,…,M_{2d+1}, define H=(M_{i+j}) and J=(M_{i+j+1}), i,j=0,…,d. For finite real a<b,

\[
\exists W\succeq0,\quad\operatorname{supp}W\subset[a,b],\quad\int u^kW=M_k
\iff J-aH\succeq0\ \hbox{and}\ bH-J\succeq0.
\tag{R152-M3}
\]

Necessity follows by integrating (u−a)v(u)*Wv(u) and (b−u)v(u)*Wv(u), with v a degree-d vector polynomial. For sufficiency, the sum of localizers gives H≥0. Factor H=S* S with S full row rank r. For v∈kerH, both localizers have zero quadratic form on v and hence annihilate v; therefore Jv=0. Let R=S*(SS*)⁻¹, so SR=I, and T=R*JR. Then T=T*, J=S*TS, and aI≤T≤bI.

Writing V_j=SE_j for the block injections, the Hankel identities give

\[
S^*TV_j=JE_j=HE_{j+1}=S^*V_{j+1}\quad(j<d).
\]

Injectivity of S* gives TV_j=V_{j+1}. Thus M_k=V_0*T^kV_0 for k≤2d+1: use V_i*V_j for k=i+j≤2d, and V_d*TV_d for k=2d+1. A spectral decomposition T=Σ_λ λP_λ gives the positive atomic measure

\[
W=\sum_\lambda V_0^*P_\lambda V_0\,\delta_\lambda.
\tag{R152-M4}
\]

It has at most r distinct locations, all in [a,b]. r=0 gives the zero measure. No inverse of H or M_0 was used. This is a self-contained proof of a known matrix Hausdorff criterion, not a novelty claim.

For even data M_0,…,M_6, d=3, H is fixed and the sole unknown block of J is M_7. Existence on [a,b] is therefore equivalent to existence of a Hermitian M_7 obeying (R152-M3).

## 3. Exact singular Schur interval without a numerical pseudoinverse

Partition the two localizers before the final block:

\[
A_-=(M_{i+j+1}-aM_{i+j})_{i,j<d},\qquad
B_-=(M_{i+d+1}-aM_{i+d})_{i<d},
\]
\[
A_+=(bM_{i+j}-M_{i+j+1})_{i,j<d},\qquad
B_+=(bM_{i+d}-M_{i+d+1})_{i<d}.
\tag{R152-M5}
\]

First require A_±≥0 and solve **exactly** A_±X_±=B_±. Inconsistency is a range-condition failure. If X and X′ are two solutions of AX=B, then X−X′ lies in kerA and B* (X−X′)=0 because ranB⊆ranA. Consequently B*X is well defined independently of the chosen solution and equals B*A†B.

Completing the square gives

\[
\begin{pmatrix}x\\y\end{pmatrix}^*
\begin{pmatrix}A&B\\B^*&D\end{pmatrix}
\begin{pmatrix}x\\y\end{pmatrix}
=(x+Xy)^*A(x+Xy)+y^*(D-B^*X)y.
\tag{R152-M6}
\]

Thus the complete interval test is A_±≥0, both exact linear systems soluble, and L≤U, where

\[
L=aM_{2d}+B_-^*X_-,\qquad U=bM_{2d}-B_+^*X_+.
\tag{R152-M7}
\]

Every Hermitian M_{2d+1} with L≤M_{2d+1}≤U is attainable, and no other one is. The midpoint is one convenient construction, not a privileged physical completion. This formulation avoids treating a small floating eigenvalue as an exact kernel.

For the uniform law on [0,1], M_k=1/(k+1), k≤6, direct rational solution yields

\[
L=153/1225,\quad U=613/4900,\quad U-L=1/4900,\quad L<1/8<U.
\tag{R152-M8}
\]

For a=b, bypass the divided interval formula: existence is exactly M_0≥0 and M_k=a^kM_0. Zero trace mass forces every moment of a positive matrix measure to vanish. These cases require no intensity centering.

## 4. Support-free even-degree Hamburger criterion

The native source does not currently provide an authority for a bounded log-temperature support. The following exact finite criterion therefore supplies a useful support-free computation.

**Theorem.** For Hermitian M_0,…,M_{2d}, d≥1, put

\[
H=(M_{i+j})_{i,j=0}^{d},\quad
H_0=(M_{i+j})_{i,j=0}^{d-1},\quad
H_1=(M_{i+j+2})_{i,j=0}^{d-1}.
\]

Then these moments admit a positive matrix measure on ℝ if and only if

\[
H\succeq0,\qquad \ker H_0\subseteq\ker H_1.
\tag{R152-M9}
\]

Equivalently,

\[
H\succeq0,\qquad
\exists X=X^*\quad J(X)\ker H=0,
\tag{R152-M10}
\]

where J(X) is the shifted Hankel matrix with its last block M_{2d+1}=X. A realizing measure may be chosen with at most rankH distinct locations. The selected atom support is a support of that mathematical witness; it does not establish the support of a separate native continuum solution.

**Necessity of (R152-M9).** H is a Gram matrix. Let c∈kerH_0 and f(u)=Σ_{j<d}u^jc_j. Its squared L²(W) norm is zero, so W^{1/2}f=0 almost everywhere relative to the trace measure. Hence W^{1/2}(uf)=0 almost everywhere. The latter polynomial has degree d, so its squared norm is defined by the supplied degree-2d moments and equals c*H_1c=0. Positivity of H_1 implies H_1c=0. This argument needs only the supplied finite even moment, not an unprovided M_{2d+1} of the original measure.

**Sufficiency and finite construction.** Factor H=S*S and let V_j=SE_j. On the finite Hilbert space ℂ^r, define D=span ranV_0+⋯+ranV_{d−1}. Set

\[
T_0\!\left(\sum_{j<d}V_jc_j\right)=\sum_{j<d}V_{j+1}c_j.
\tag{R152-M11}
\]

The kernel condition in (R152-M9) is exactly the condition that this definition is independent of the representation of its argument. Hankel symmetry gives ⟨T_0f,g⟩=⟨f,T_0g⟩ on D. Choose the orthogonal decomposition ℂ^r=D⊕D^⊥. A symmetric operator defined on D has block column (A,B) with A=A*. Choosing the full operator T=[[A,B*],[B,C]] with any C=C* gives a self-adjoint extension of T_0. Therefore TV_j=V_{j+1}, V_j=T^jV_0, and

\[
M_k=V_0^*T^kV_0\qquad(0\le k\le2d).
\]

Its spectral measure proves existence. Taking X=V_d*TV_d constructs a solution of (R152-M10). Conversely, if (R152-M10) holds, the same quotient construction as in Section 2 defines a Hermitian T with J=S*TS; no interval bounds are needed. It yields the measure and hence (R152-M9). This proves the equivalence.

For rational real symmetric data, (R152-M10) is a finite rational linear system in p(p+1)/2 entries. It is a useful independent check of the shifted-kernel criterion and directly provides a rational next moment. The proof above is the authority for this specific computational form; source novelty is not claimed.

**Discriminator.** M_0=1, M_1=⋯=M_5=0, M_6=1 gives H=diag(1,0,0,1)≥0. H_0=diag(1,0,0) and H_1=diag(0,0,1), so kerH_0⊄kerH_1. Equivalently, a kernel vector e_2 of H has J(X)e_2=e_3 for every X. This stored scalar tuple has no positive representing measure on any support. It is a finite counterexample to Gram-only sufficiency, not a global no-go claim about the physical programme.

## 5. Rational operator witness: no approximate eigenvalue is a proof

For rational H≥0 of rank r, select r independent columns I. The principal matrix G=H[I,I] is positive definite. Set C=G⁻¹H[I,:], so C[:,I]=I_r and H=C*GC. If J kerH=0, then J=C*J[I,I]C. Define

\[
T=G^{-1}J[I,I],\qquad V=C[:,0:p].
\tag{R152-M12}
\]

Then GT=T*G, J=C*GTC, and M_k=V*GT^kV through the supplied degree. All identities are rational and can be checked by exact substitution. T is self-adjoint in the G inner product; equivalently G^{1/2}TG^{-1/2} is an ordinary Hermitian matrix. Its spectral measure gives the positive atomic measure. On [a,b], exact localizer positivity additionally proves aG≤GT≤bG.

The exact result may return this finite operator representation instead of algebraic eigenvalue expressions. A numerical diagonalization produces a useful approximate atom list, labeled `numerical_atomic_reconstruction`; its residuals do not change the exact certificate status. Tests use the exact operator identities as the decisive construction evidence.

An exact rational PSD check can use recursive Schur elimination with explicit negative-vector propagation. For a positive pivot a, the Schur residual is S=D−bb*/a and any negative y for S lifts to x=(−b*y/a,y). A negative diagonal directly supplies a negative unit vector. If A_ii=0 but A_ij=b≠0, x=e_i−b/(1+|A_jj|)e_j has negative quadratic form in the real case. If all remaining entries vanish, the residual is PSD of rank zero. There is no rank threshold or clipping.

## 6. Frame transport and singular perturbations

For u′=αu+δ, α≠0, and a frequency-independent screen map A,

\[
M_k'=A\sum_{j\le k}\binom{k}{j}\alpha^j\delta^{k-j}M_jA^*.
\]

Let B_{ij}=binom(i,j)α^jδ^{i−j} for j≤i and ℬ=B⊗A. Direct binomial expansion gives

\[
H'=\mathcal B H\mathcal B^*,\qquad
J'=\mathcal B(\alpha J+\delta H)\mathcal B^*.
\tag{R152-M13}
\]

For α>0, a′=αa+δ and b′=αb+δ; the lower and upper localizers become αℬ(J−aH)ℬ* and αℬ(bH−J)ℬ*. For α<0 the endpoints and localizers exchange. Invertible A gives equivalence; singular or rectangular A gives the forward implication. The physical reference/recentering transformation uses α=1. On a full same-witness carrier, B_s′=e^{sδ}AB_sA* for α=1; a general α changes the exponential indices to sα and is not closed on B_3,B_4 alone.

At a strictly positive localizer, a Hermitian perturbation with norm below its smallest eigenvalue preserves positivity. At a singular localizer, a small norm alone does not: diag(1,0)+diag(0,−ε) is indefinite for every ε>0. Exact kernel-annihilation plus an appropriate range-restricted positive gap is one sufficient perturbation contract. Native numerical error bounds, if supplied, must address the original stored tensor and these rank strata; exact dyadic signs themselves measure no continuum error.

## 7. Polynomial and full-carrier witnesses

The polynomial certificate concerns M_0,…,M_6. For the full carrier use

\[
\mathcal C_{a,b}(M,B)=\{W\succeq0:\operatorname{supp}W\subset[a,b],\ \int u^kW=M_k\ (k\le6),\ \int e^{3u}W=B_3,\ \int e^{4u}W=B_4\}.
\tag{R152-M14}
\]

One candidate atom list must satisfy all nine constraints on the **same** atoms and weights. A polynomial completion's B_3/B_4 mismatch rejects that candidate as a full witness; it does not prove that the full completion set is empty. No independent positivity check of B_3 and B_4 resolves the shared-witness condition.

If (R152-M14) is nonempty, a representative exists with at most 9 dim_R Herm_p rank-one atoms: write W relative to its fixed trace measure, decompose PSD matrices into rank-one atoms, and apply finite-dimensional Carathéodory in the affine trace-mass hyperplane. This gives 27 atoms for real symmetric p=2 and 36 for complex Hermitian p=2. Compact support makes the atom set compact and the completion set weakly compact. This is an existence result; it does not assert that an arbitrary finite-grid optimizer will find the witness.

Use separate fields `polynomial_status`, `same_witness_status`, and `native_positive_law_status`. Exact stored-float feasibility is a theorem about precisely that dyadic tuple. Approximate recovery within a norm budget is a different problem and must preserve its original signed residual.

## 8. Exact finite-carrier ambiguity and observation bounds

Let c(z)=(z−1)^7(z−8)(z−16)=Σ_{j=0}^9c_jz^j. Its coefficients are

`(-128, 920, -2857, 4991, -5341, 3563, -1435, 317, -31, 1)`.

The positive and negative coefficient masses are both 9792. Put the two normalized parts at u_j=j log2. Multiplicity seven at z=1 gives Σ_jc_jj^k=0 for k≤6; c(8)=c(16)=0 gives equality of B_3 and B_4 on the same two laws. For any fixed positive screen R, multiply both laws by R. Then

\[
\Delta M_7=(3675/68)(\log2)^7R,\qquad
\Delta\!\int e^uW=(7/816)R.
\tag{R152-M15}
\]

Uniform convergence of ξ/(exp(ξe^{−u})−1) to e^u on finite support proves

\[
\lim_{\xi\downarrow0}\xi[N_+(\xi)-N_-(\xi)]=(7/816)R\ne0.
\]

Thus the supplied finite carrier allows different exact spectra. This exact fixture tests whether an implementation falsely equates one completion with a unique reconstructed law.

For a continuous Hermitian observation kernel F, if finite-span kernels P_−≤F≤P_+ hold **throughout** [a,b], integration against the same W gives lower and upper linear combinations of the supplied M_k,B_3,B_4. It is enough to use an explicit uniform scalar bound |f−p|≤ε: then −εM_0≤∫fW−∫pW≤εM_0, and each Stokes matrix with operator norm≤1 has absolute error≤ε trM_0. A sampled grid cannot replace the all-interval inequality.

For a basic always-available supported occupation envelope at ξ>0, f(u)=(exp(ξe^{−u})−1)⁻¹ is increasing because df/du=ξe^{−u}exp(ξe^{−u})/(exp(ξe^{−u})−1)²>0. Hence

\[
f(a)M_0\preceq N(\xi)\preceq f(b)M_0.
\tag{R152-M16}
\]

This envelope is conservative and depends on the declared support; floating evaluation of f(a),f(b) is a numerical evaluation of an analytic bound, not interval-certified outward rounding. Tighter polynomial or exponential majorants can replace it when their pointwise certificate is supplied. The native application must leave this output uninstantiated when support authority is missing.

## 9. Concrete R151 application and bounded work

R151's `FINAL_REPORT.json` records 33 native jobs, 29 jobs with an exact negative selected witness, and zero changes to scientific acceptance. The exact witness report SHA-256 is `35dc40d18ddac827035bf7eca51ec46322b145e7246fc030cbf56df6aef1f7f8`. Its candidates are four bounded selectors per job: minimum centered C4, C6, scaled Hankel, and unscaled Hankel. Its absence of a negative candidate is correctly recorded as unresolved.

The four jobs with no previous selected negative witness are:

| Job | Native rays | Existing selected rays |
|---|---:|---|
| FLRW_actual_he30_s2048_l12_spec12_harmonic | 450 | 0,215,245,411 |
| VIh_actual_he30_s2048_l12_spec12_rays | 32 | 15,16,23 |
| VIIh_actual_he30_s4096_l16_spec20_harmonic | 1058 | 222,257,324,525 |
| VIIh_actual_he30_s2048_l12_spec12_rays | 32 | 15,19,21 |

All four preserved `FIELDS.npz` files were observed present. Their hashes are respectively `df17342ddea2c163be700dec0434f0695b10f527e01b43a937d907e77cf324d0`, `0089a00a399da8838639856cd7388f3249fc79c0fc0be1d567578b21e597d49f`, `b914fcd3d508c8bc90e2ea28a68c275dee2d65efb4c385460a83e0e338261a5b`, and `6748569acbb40e1daf1b554bc9c93c64af9433067cb20d2662a1b56fa8e8aba1` in the prior report. The application must verify actual current bytes against those receipts before classifying the inputs.

Reuse the 29 negative exact witnesses after verifying the report/input binding. For the remaining four jobs, inspect the 14 existing selected rays with exact rational full3D H first; optional reduced-screen certificates must use EᵀM_kE in rational arithmetic from the native raw values. Report the selected-ray scope. A negative exact polynomial on any ray excludes a positive matrix measure matching that job's exact stored tuple at that ray. Positive selected-ray certificates certify only those rays. They do not establish global ray coverage or a physical continuum law.

If full3D stored-roundoff artifacts obstruct feasibility, retain them as full3D exact tuple defects. A separately declared reduced-screen positive result is not a repair of the input. Use no new native campaign. Do not infer a support bound from atom extrema, fitted grids, moments, or a numerical center/width. `support_authority` remains required for interval-specific results.

R151 `spectral_moments.support_free_second_order_bound` already requires a true PSD coherency measure with the supplied M_0…M_6 and B_3. Its finite-float evaluation is not an interval arithmetic certificate. A support-free **polynomial** realization from (R152-M9) does not discharge the B_3 same-witness premise, so the native conditional bound remains unapplied unless that premise is separately supplied.

**Executed selected-ray result.** The exact prototype read 14 selected rays from these four jobs after verifying each actual FIELDS hash and each raw hex value against the R151 receipt. Every full3D tuple has a negative exact Hankel polynomial; every reduced tuple formed by exact rational EᵀM_kE has positive-definite H3 of rank 8 and an exact rational operator witness. The 14 negative quadratic forms were independently evaluated by direct `fractions.Fraction` summation from the raw native hex, without importing SymPy, and all agree exactly with the saved values. Consequently these four jobs now each have a selected stored-full3D inconsistency witness, while the named reduced-screen rays admit polynomial measures. This is selected-ray coverage, not an all-ray classification. The full3D and reduced tests concern different tuples; the result does not determine the error mechanism or continuum positivity. Evidence: `PROTOTYPE_RESULTS.json`, `SELECTED_NATIVE_INPUTS.json`, and `INDEPENDENT_NEGATIVE_CHECK.json`.

## 10. Evidence status and source comparison

The primary source checked here is B. Fritzsche, B. Kirstein, C. Mädler, *The Matricial Szegő Mapping from the Perspective of Schur Analysis*, Complex Analysis and Operator Theory 19,21 (2025), published 2024-12-28, DOI [10.1007/s11785-024-01629-8](https://link.springer.com/article/10.1007/s11785-024-01629-8). Section 5, the definitions preceding Theorem 5.3, equations (5.4)–(5.5), and Theorem 5.11 identify the interval-Hankel criterion and allowed next-moment interval. Section 4 distinguishes equality moment matching from the modified problem that only upper-bounds the final moment; Proposition 4.3's Gram positivity statement is for that modified problem and must not be cited as equality sufficiency. These are known results under notation translation.

The attachment's 27 exact checks are retained as prior finite evidence. A separate Wolfram exact query confirmed (R152-M8) and the coefficients/ambiguity differences. The first Wolfram query accidentally evaluated 0^0 in the k=0 sum and returned `Indeterminate` for that component; a repaired query used repeated z∂_z and returned all five requested assertions True. Both tool receipts are preserved. This was a computation-expression defect, with no change to the mathematical claim.

The support-free quotient proof, exact linear-system formulation, rational operator witness, and bounded native adapter design were derived for this R152 handoff. They are not claimed as new moment-problem theorems. The exact prototype and its result record determine which finite examples were executed. Scientific acceptance, native continuum positivity, full-carrier same-witness feasibility, and support authority remain distinct statuses.

Skill context actually read: PhysMath Research Loop **1.3.0** cloud main, `POLICY_INTEGRATION.md`, `SUBAGENT_MODE.md`, and selected R2–R5 instructions supplied by the parent. No child delegation, review tree, remote mutation, native run, or push was performed by this contributor.
