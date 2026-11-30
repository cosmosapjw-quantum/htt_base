# HTT: positive moment realization and connection transport

Date: 2026-11-30. Scope: R4–R7 mathematical contribution to one htt_base-only theory loop. Status: derived, literature-supported, and exactly checked on the listed finite examples. This note does not change the project or run a native campaign.

## 1. Source binding and the specific extension

The actual source read is the R151 research snapshot at `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`, in particular `R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/R5_DERIVATION.md`, `LOCAL_ANALYSIS_HANDOFF.md`, and the fetched beginning of `htt/obsstat/spectral_moments.py`. The corresponding excerpts are in `../source_work/`.

R151 already supplies direct moments M0 through M6, independent exponential moments B3/B4, exact binomial frame/recentering maps, and conditional Taylor bounds. It explicitly retains signed native moment defects and does not infer a positive underlying distribution from a few Gram tests. Repeating those identities would not extend the work. The present extension supplies:

1. An exact finite criterion and constructive witness for the *polynomial* moment carrier on a declared compact interval, including singular cases.
2. An explicit interval of allowed seventh matrix moments, with range conditions.
3. Naturality of this certificate under the actual log-temperature shift and screen map, and a perturbation rule that treats kernels correctly.
4. A joint witness contract including B3/B4, finite atomic existence, and observation bounds over all admissible completions.
5. Two explicit positive polarized measures agreeing on the entire R151 finite carrier while having different exact spectra.

The basic matrix Hausdorff criterion is known after translation of notation. A self-contained finite-dimensional proof is given here so that its exact assumptions and the HTT application are reviewable. No priority claim is made.

## 2. Definitions, conventions, and the physical carrier

At one ray choose a real orthonormal screen dyad. Write the coherency-valued measure as `W(du)` to avoid confusion with HTT's anchor-Q. It is a finite positive-semidefinite matrix measure of size p. The present real I/Q/U screen has p=2 and

\[
W=\tfrac12\begin{pmatrix}I+Q&U\\U&I-Q\end{pmatrix}.
\]

The labels Q and U in this displayed screen matrix are Stokes components, not HTT's body gauge. Positivity is a matrix condition; the individual polarized components may have either sign. The mathematical results also allow complex Hermitian matrices, with conjugate transpose denoted by a star. No normalization `tr M0=1` is imposed.

Let

\[
u=\log(T/T_{\rm ref}),\quad
M_k=\int u^k W(du),\quad
B_p=\int e^{pu}W(du),\quad p=3,4.
\tag{M1}
\]

All these quantities are dimensionless in the R151 occupation convention. For this note the dimensionless frequency is denoted by \(\xi=h\nu/(k_B T_{\rm ref})\), with \(h=2\pi\hbar\), to avoid colliding with HTT's x view. The matrix occupation spectrum is

\[
N(\xi)=\int n_P(\xi e^{-u})W(du),\qquad n_P(z)=(e^z-1)^{-1}.
\tag{M2}
\]

Metric signature remains (-,+,+,+). None of the results below requires a new spacetime field equation or replaces R151's elastic cold-Thomson physical assumptions. The interval premise \(u\in[a,b]\), with finite \(a<b\), is an explicit mathematical/physical input. A fitted atomic measure does not establish the support of a separate native solution.

## 3. A constructive finite matrix Hausdorff criterion

For a Hermitian sequence \(M_0,\ldots,M_{2d+1}\), define

\[
H_d=(M_{i+j})_{i,j=0}^d,\qquad
J_d=(M_{i+j+1})_{i,j=0}^d.
\tag{M3}
\]

**Theorem M-A.** Such a sequence has a positive Hermitian matrix measure on [a,b] if and only if

\[
\boxed{J_d-aH_d\succeq0,\qquad bH_d-J_d\succeq0.}
\tag{M4}
\]

A realizing measure can be constructed with at most \(r=\operatorname{rank}H_d\le p(d+1)\) distinct atom locations. Atom weights need not have rank one. This bound concerns the polynomial moment problem; additional exponential constraints are treated in Section 6.

**Necessity.** For \(v(u)=\sum_{j=0}^d u^j v_j\), the two quadratic forms are

\[
\sum_{i,j}v_i^*(M_{i+j+1}-aM_{i+j})v_j
=\int (u-a)v(u)^*W(du)v(u)\ge0,
\]

and the same expression with b-u. Thus (M4) follows.

**Sufficiency, including singular H.** Adding the inequalities gives \((b-a)H_d\succeq0\). Factor \(H_d=S^*S\), where \(S\in\mathbb C^{r\times p(d+1)}\) has full row rank. The zero-rank case gives the zero measure and is immediate.

For \(v\in\ker H_d\), both positive matrices in (M4) have zero quadratic form on v; a positive matrix with zero quadratic form annihilates that vector. Hence \(J_d v=0\). With the right inverse

\[
R=S^*(SS^*)^{-1},\qquad SR=I_r,
\]

define \(T=R^*J_dR\). It is Hermitian, \(J_d=S^*TS\), and \(aI_r\preceq T\preceq bI_r\). The factorization follows because \(RS\) is the orthogonal projector onto \((\ker S)^\perp\) and J annihilates \(\ker S\). The bounds follow by evaluating (M4) on R times any vector.

Let \(E_j:\mathbb C^p\to\mathbb C^{p(d+1)}\) inject block j and \(V_j=SE_j\). For \(0\le j<d\), the Hankel form gives

\[
S^*TV_j=J_dE_j=H_dE_{j+1}=S^*V_{j+1}.
\]

Since \(S^*\) is injective, \(TV_j=V_{j+1}\), so \(V_j=T^jV_0\). Consequently

\[
M_k=V_0^*T^kV_0\quad(0\le k\le2d+1).
\tag{M5}
\]

For k at most 2d choose indices i,j at most d with i+j=k and use \(V_i^*V_j=M_k\). For k=2d+1 use \(V_d^*TV_d=M_{2d+1}\). The spectral decomposition \(T=\sum_\lambda\lambda P_\lambda\) gives

\[
\boxed{W=\sum_{\lambda\in\operatorname{spec}T}
V_0^*P_\lambda V_0\,\delta_\lambda.}
\tag{M6}
\]

Every atom lies in [a,b] and every weight is positive. This proves the theorem without assuming H or M0 invertible.

**HTT degree-six specialization.** For supplied M0 through M6, H3 is known and only the lower-right block of J3, namely M7, is unknown. Therefore

\[
\boxed{\exists W\succeq0\text{ on }[a,b]\text{ matching }M_0{:}M_6
\iff\exists M_7=M_7^*:aH_3\preceq J_3\preceq bH_3.}
\tag{M7}
\]

This full interval-extension condition is stronger than the existing necessary Gram checks. It proves existence of a compatible positive measure for the stated polynomial data; it does not certify that a given unverified native spectrum is that measure.

## 4. An explicit seventh-moment interval

Partition both matrices in (M4) into the first d block rows and the final block. Set

\[
A_-=(M_{i+j+1}-aM_{i+j})_{i,j=0}^{d-1},\quad
B_-=(M_{i+d+1}-aM_{i+d})_{i=0}^{d-1},
\]

\[
A_+=(bM_{i+j}-M_{i+j+1})_{i,j=0}^{d-1},\quad
B_+=(bM_{i+d}-M_{i+d+1})_{i=0}^{d-1}.
\tag{M8}
\]

These depend only on M0 through M2d. A Hermitian block matrix \(\left(\begin{smallmatrix}A&B\\B^*&D\end{smallmatrix}\right)\) is positive exactly when \(A\succeq0\), \(AA^\dagger B=B\), and \(D-B^*A^\dagger B\succeq0\). To see this, positivity first forces the columns of B into the range of A by testing kernel vectors and arbitrary final-block vectors. On that range, completing the square gives the Schur inequality; the resulting factorization proves the converse.

Applied to (M4), the complete feasibility test is

\[
A_\pm\succeq0,\qquad A_\pm A_\pm^\dagger B_\pm=B_\pm,
\qquad L\preceq U,
\tag{M9}
\]

where

\[
\boxed{L=aM_{2d}+B_-^*A_-^\dagger B_-,\quad
U=bM_{2d}-B_+^*A_+^\dagger B_+.}
\tag{M10}
\]

Every Hermitian M2d+1 in the Loewner interval [L,U] gives a realizing measure by Theorem M-A; no other M2d+1 does. For d=0 the empty-block convention gives simply aM0 through bM0. Pseudoinverses here are exact algebraic objects; treating a floating small eigenvalue as exactly zero needs a separate perturbation contract.

Two finite exact examples demonstrate the boundary cases:

- The three atom locations -1,0,2 with vectors \((1,0)^T,(1/2,1/2)^T,(0,1)^T\) and weights vv* have noncommuting matrix weights. Their H3 has rank3. Both range conditions hold and L=U=M7. The witness is unique at the next-moment level despite singular leading blocks.
- The scalar moments \(M_k=1/(k+1)\), k=0,…,6, on [0,1] give
  \[
  \frac{153}{1225}\le M_7\le\frac{613}{4900},\qquad U-L=\frac1{4900}.
  \tag{M11}
  \]
  The original uniform measure has M7=1/8 strictly between the endpoints. Both endpoints and every intermediate value are attainable for these six-order data.

**A Gram-only failure.** Take scalar M0=1, M1=…=M5=0, M6=1. Then H3=diag(1,0,0,1) and every lower moment Gram matrix is positive. But M2=0 would force any positive representing measure onto u=0, contradicting M6=1. The extension test detects this: e2 is in ker H3 whereas J3 e2=(0,0,0,1)^T for every M7. This is one explicit finite counterexample, not a blanket impossibility claim about moment methods.

## 5. Naturality under reference, center, and screen transport

Let \(u'=\alpha u+\delta\), \(\alpha\ne0\), and let A be a frequency-independent screen map. The physical frame/recentering cases have alpha=1. General alpha is a mathematical change of the log-temperature coordinate. Define

\[
M_k'=A\sum_{j=0}^k {k\choose j}\alpha^j\delta^{k-j}M_jA^*.
\tag{M12}
\]

Let \(B_d(\alpha,\delta)_{ij}={i\choose j}\alpha^j\delta^{i-j}\) for j≤i, zero otherwise, and \(\mathcal W=B_d\otimes A\). Direct expansion gives

\[
\boxed{H_d'=\mathcal W H_d\mathcal W^*,\qquad
J_d'=\mathcal W(\alpha J_d+\delta H_d)\mathcal W^*.}
\tag{M13}
\]

For alpha>0 the transformed interval is \([a',b']=[\alpha a+\delta,\alpha b+\delta]\), and

\[
J_d'-a'H_d'=\alpha\mathcal W(J_d-aH_d)\mathcal W^*,\quad
b'H_d'-J_d'=\alpha\mathcal W(bH_d-J_d)\mathcal W^*.
\tag{M14}
\]

For alpha<0 the endpoints reverse and the two source localizers swap, with multiplier -alpha. Thus all supplied shift/screen maps carry a valid moment witness to a valid moment witness. If A is square invertible this is an equivalence; for a rectangular or singular A only the forward implication is automatic. In the finite Hilbert construction the operator becomes alpha T+delta I and its atom weights become A W_lambda A*.

The same transformation acts on the full next-moment interval. At odd degree2d+1 it is

\[
M_{2d+1}'=\alpha^{2d+1}AM_{2d+1}A^*+C,
\]

with C fixed by the already-known lower moments. For invertible A and positive alpha, [L,U] maps to [alpha^(2d+1) ALA*+C, alpha^(2d+1) AUA*+C]; for negative alpha the endpoints swap. This makes the completion set itself a compatible object under the connection, rather than transforming only a preferred fitted atom list.

For two transformations the exact parameters compose as \((\alpha_2\alpha_1,\alpha_2\delta_1+\delta_2,A_2A_1)\). An approximate transported moment vector has a defect e. Across two stages its defect is exactly e2+C2 e1, where C2 is the second linear moment transformation. This is the concrete moment instance of D10's typed connection-defect composition.

**Perturbations and rank strata.** If an exact transported localizer has positive minimum eigenvalue gamma, any Hermitian perturbation of operator norm at most gamma preserves positivity. At a singular localizer a norm bound alone cannot do so: diag(1,0)+diag(0,-epsilon) is indefinite for every epsilon>0. A sufficient singular-case condition is that the perturbation annihilate the exact kernel and that its restriction to the range have norm at most the smallest positive eigenvalue. The two perturbations to check are \(\Delta J-a'\Delta H\) and \(b'\Delta H-\Delta J\). An observed negative eigenvalue must be retained as an admissibility defect; clipping changes the supplied moments.

Zero trace mass makes every positive matrix moment zero, so no intensity-mean center is defined or needed. A collapsed interval a=b has the separate exact criterion \(M_k=a^kM_0\), M0 positive. These cases are not handled by dividing by a mass or interval width.

## 6. B3/B4 require the same positive witness

The small witness from (M6) matches the polynomial moments; it generally has its own B3/B4. The full R151 carrier therefore uses the stricter completion set

\[
\mathfrak C_{a,b}(M,B)=\left\{W\succeq0:\operatorname{supp}W\subset[a,b],\ 
\int u^kW=M_k\ (0\le k\le6),\ 
\int e^{3u}W=B_3,\ \int e^{4u}W=B_4\right\}.
\tag{M15}
\]

A proposed atomic witness must check all nine moment functions on the same weights and locations. Checking the polynomial and exponential blocks with different witnesses is insufficient.

**Finite joint-witness existence.** If (M15) is nonempty, it has a representative with at most \(9\dim_{\mathbb R}\operatorname{Herm}_p\) rank-one positive atoms. This is36 for a complex2×2 screen and27 for a real symmetric2×2 I/Q/U screen. This bound is not the rank-Hankel bound in Section3.

Here is the finite convex proof. Put \(\phi(u)=(1,u,\ldots,u^6,e^{3u},e^{4u})\) and consider the compact atom set \(\{\phi(u)\otimes vv^*:u\in[a,b],\|v\|=1\}\) in a real vector space of dimension D=9 dim Herm_p. Every atom lies in the affine hyperplane having trace of its first block equal to1. If m0=tr M0>0, the normalized target moment vector belongs to the convex hull of this atom set. Otherwise a separating real linear functional would be bounded below on every positive rank-one atom yet smaller on the target; integration against W contradicts separation. The convex hull is compact. Carathéodory's finite-dimensional theorem in that affine hyperplane gives at most D atoms, with positive rank-one weights scaled by m0. The zero-mass case is the zero measure. This proves existence; it does not provide an unconstrained numerical solver for finding atom locations.

The set (M15), when nonempty, is weakly compact: its trace mass is fixed, its support is compact, matrix total variations are controlled by the trace measure, and all nine constraint functions are continuous. Therefore every continuous linear observation of W has attained minimum and maximum over this set. This gives a concrete admissible-witness set for the FRG–DAD observation fiber.

## 7. An exact full-carrier spectral ambiguity

Set

\[
c(z)=(z-1)^7(z-8)(z-16)=\sum_{j=0}^9 c_jz^j,
\]

\[
(c_0,\ldots,c_9)=(-128,920,-2857,4991,-5341,3563,-1435,317,-31,1).
\tag{M16}
\]

The positive coefficients sum to9792 and the negative coefficients sum to-9792. Define two probability measures at \(u_j=j\log2\) by

\[
\mu_+=\frac1{9792}\sum_{c_j>0}c_j\delta_{u_j},\quad
\mu_-=\frac1{9792}\sum_{c_j<0}(-c_j)\delta_{u_j}.
\tag{M17}
\]

The zero of c at1 has multiplicity7. Hence \(((z\partial_z)^k c)(1)=\sum c_jj^k=0\) for k≤6. Also c(8)=c(16)=0. Thus the two laws have exactly the same M0…M6, B3 and B4. This is an identity of finite sums, not a tolerance-based match.

Choose

\[
R=\begin{pmatrix}3/4&1/8\\1/8&1/4\end{pmatrix},\quad
\operatorname{tr}R=1,\quad\det R=11/64>0,
\]

and set \(W_\pm=R\mu_\pm\). These are positive polarized matrix measures with identical full R151 finite carriers. Nevertheless

\[
\Delta M_7=\frac{3675}{68}(\log2)^7R,\qquad
\Delta H(1)=\int e^u(W_+-W_-)(du)=\frac7{816}R.
\tag{M18}
\]

For a finite supported measure, \(\xi n_P(\xi e^{-u})\to e^u\) uniformly on its support as xi tends to0. Therefore

\[
\lim_{\xi\downarrow0}\xi\,[N_+(\xi)-N_-(\xi)]
=\frac7{816}R\ne0.
\tag{M19}
\]

The exact spectra differ for all sufficiently small positive frequency despite the matching polynomial and independent B3/B4 data. In the physical intensity convention \(I_\nu=(2h\nu^3/c^2)\operatorname{tr}N\), their leading Rayleigh–Jeans difference is \((2k_B T_{\rm ref}\nu^2/c^2)(7/816)\). No measured cosmological spectrum is represented by this illustrative family.

This also explains the appropriate constructive output: retain the completion set and bound the desired spectrum, instead of treating one positive completion as uniquely reconstructed physics. Adding source information or more observation functionals can shrink that set.

## 8. Observation bounds on one completion set

Let \(F(u)\) be a continuous Hermitian matrix-valued observation kernel and

\[
\mathcal O_F(W)=\int\operatorname{tr}[F(u)W(du)].
\]

For a polarized spectrum one may take \(F(u)=n_P(\xi e^{-u})S_A\), where \(S_A\) is the relevant Hermitian Stokes matrix. The scalar I/Q/U kernels share the same underlying W.

Suppose Hermitian coefficients define two finite-span functions

\[
P_\pm(u)=\sum_{k=0}^6Y_{\pm,k}u^k+Z_{\pm,3}e^{3u}+Z_{\pm,4}e^{4u}
\]

and satisfy \(P_-(u)\preceq F(u)\preceq P_+(u)\) for every u in[a,b]. Positive-measure integration gives the explicit certificates

\[
\sum_k\operatorname{tr}(Y_{-,k}M_k)+\sum_{p=3,4}\operatorname{tr}(Z_{-,p}B_p)
\le\mathcal O_F(W)\le
\sum_k\operatorname{tr}(Y_{+,k}M_k)+\sum_{p=3,4}\operatorname{tr}(Z_{+,p}B_p)
\tag{M20}
\]

for every W in the same completion set. This is a weak-duality certificate with a direct proof. No unspecified strong-duality or global optimizer claim is required. Polynomial-only bounds set Z=0. A pointwise interval or polynomial certificate must cover the complete interval, not only sampled frequencies or atoms.

A simpler matrix envelope follows if scalar functions p and nonnegative e obey |f-p|≤e. Then

\[
-E\preceq\int fW-\int pW\preceq E,\quad E=\int eW,
\]

and any Stokes matrix with operator norm at most1 obeys an absolute output bound tr E. Thus signed Q/U remain controlled without being declared positive. For a uniform scalar envelope e=epsilon, the bound is epsilon tr M0. Spectral and bandpass response operators, units, and the same-screen covariance still need to be supplied by the HTT observation map.

## 9. Proposed project contract

The immediate mathematical consumer of `htt/obsstat/spectral_moments.py` can carry the following fields; this is a proposal, not an implemented API:

| Field | Meaning |
|---|---|
| `source_id`, `frame_id`, `screen_basis`, `T_ref` | Source and convention binding, with no inferred equality between different native runs |
| `moments_0_6`, `B3`, `B4` | Original signed carrier, without clipping or gray normalization |
| `support_interval`, `support_authority` | The actual interval premise and why it applies |
| `polynomial_realization` | Interval-Hankel/Schur result: feasible, infeasible, or unresolved |
| `M7_interval`, `range_residuals` | L/U and exact or justified approximate kernel conditions |
| `joint_witness` | Optional atoms/weights verifying all nine functions on one measure |
| `native_positive_law_status` | Distinct from mathematical completion existence |
| `connection_map`, `connection_defect` | Shift, screen congruence, and signed discrepancy |
| `observable_envelope` | Kernel, common completion set, lower/upper certificate, units |

An interval certificate can strengthen the mathematical qualification of a radiative carrier x. It cannot by itself define an HTT physical anchor-Q, a source-matched null law for Pi, an occupancy measure F_nu, or a same-system depth law for G_F. Those downstream maps may be evaluated jointly on this carrier after their own domains and laws are supplied. The criterion is useful before a numerical campaign: it specifies exactly which missing object is needed and provides finite exact acceptance witnesses.

## 10. Literature, computation, and remaining status

The primary result checked is Fritzsche, Kirstein and Mädler, *The Matricial Szegő Mapping from the Perspective of Schur Analysis*, Complex Analysis and Operator Theory19,21(2025), published28December2024, DOI[10.1007/s11785-024-01629-8](https://link.springer.com/article/10.1007/s11785-024-01629-8). Actual reading covered §5, equation(5.1), the definitions preceding Theorem5.3, and Theorems5.3 and5.11. Its interval-Hankel matrices translate to J−aH and bH−J; it includes singular complex Hermitian data. This authenticates the overlap as **known after translation of notation**. Its cited2006/2007 original works were identified bibliographically but not read in full. The proof and explicit examples above were developed directly for this handoff. No novel Hausdorff moment theorem is claimed.

Exactly27 finite assertion records passed in `run_exact_repaired/MOMENT_EXACT_RESULTS.json`. They check the noncommuting three-atom construction, rank/kernel handling, Schur intervals, affine sign and screen congruences, Gram-only failure, the two full-carrier completions, zero mass, and a polynomial envelope identity. The script uses SymPy exact arithmetic with no random sampling or native imports. The first run failed on a structural rather than algebraic equality test for u−u² versus u(1−u); the comparison was repaired by polynomial normalization and the failed receipt retained. This was a checker representation defect.

Reproduction, from this note's directory:

```bash
python3 moment_exact_checks.py --output reproduced/MOMENT_EXACT_RESULTS.json
```

The authoritative bounded run used the installed mathbox `run_experiment.py` with45seconds wall time,40CPU seconds,2GiB address-space bound, one core and one thread. Its `run_exact_repaired/manifest.json` was validated with `validate_manifest.py --root` and records completed status and unchanged input hash. Finite computation supports the examples; the general theorems rest on their displayed proofs and the checked source.

Skill context actually read: PhysMath Research Loop1.3.0 main, POLICY_INTEGRATION, SUBAGENT_MODE; Mathbox4.0.0 research-program, program-protocol, computation-audit, checklist and runner. Parent delegated R4–R7 only to this contributor. No child delegation or additional review loop occurred. The contribution stops here with a usable theorem and exact witness set; native positivity/source qualification and a real observation likelihood remain project-specific inputs.
