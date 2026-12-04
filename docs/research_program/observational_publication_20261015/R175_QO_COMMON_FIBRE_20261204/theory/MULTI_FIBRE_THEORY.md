# R175 constructive theory: common-fibre cross-product geometry

Author task: `/root/r175_theory`, 2026-12-04. This is a derived mathematical packet for R3–R7, not a claim of literature priority or observational detection. Sole write scope was `nextpaper/theory/`; no production repository files or observational inputs were modified/downloaded.

## 1. Selected question and relation to the original programme

**Question.** What additional joint information is retained by cross-products of several rank-three STF angular carriers when the same quadrupole contraction is used to summarize each carrier? Can the information that contraction/chirality loses be measured stably without a generic Krylov inversion?

Three mechanisms were examined:

1. Normalized single-map chirality at fixed contraction efficiency. This follows almost immediately from the existing R32 ellipsoid/AM–GM proof and does not constitute a suitable new main result.
2. **Common-fibre compatibility and cross-map scatter.** This yields a complete joint realization criterion, constructive counterexamples, a stable four-dimensional residual, and a directly executable data comparison. This is selected.
3. Generic finite-law completion of marginal/pair constraints. The R152 code already executes this; a new unrestricted framework would repeat existing work. It can later propagate uncertainty in the selected tensor statistics, but is not the new central claim.

The selected result extends, rather than repeats, R32 Theorem 1. Its underlying linear algebra is orthogonal decomposition and Gram realization. Those mechanisms are established mathematics; novelty must be assessed for the exact STF operator, quantitative stability, scientific question and application. A numerical rank/PSD pass on a Gram matrix constructed from full tensors is an implementation check, not new scientific evidence.

## 2. Definitions and source result

Let \(V=\mathrm{STF}_3(\mathbb R^3)\), with the full ordered-index Frobenius inner product, so \(\dim V=7\). Fix \(0\ne Q\in\mathrm{STF}_2(\mathbb R^3)\), with \(t=Q:Q>0\). Define

\[
C_QO=O:Q,\qquad L_Q=C_Q^*,\qquad M_Q=C_QL_Q={t\over3}I+{2\over5}Q^2.
\]

The existing R32 manuscript gives

\[
(L_Qw)_{ijk}={w_iQ_{jk}+w_jQ_{ik}+w_kQ_{ij}\over3}
-{2\over15}\{\delta_{ij}(Qw)_k+\delta_{ik}(Qw)_j+\delta_{jk}(Qw)_i\}.
\]

It proves \(M_Q>0\), \(\dim\ker C_Q=4\), and the minimum-norm lift \(L_QM_Q^{-1}v\). Define the orthogonal projectors on \(V\)

\[
P_Q=L_QM_Q^{-1}C_Q,\qquad N_Q=I_V-P_Q.
\]

For every \(O\), write \(O=P_QO+N_QO\). The two terms are orthogonal. If \(Q\) has units \(q\) and \(O\) units \(u\), then \(C_QO\) has units \(qu\), \(M_Q\) units \(q^2\), and both projections have units \(u\). All statements are rotation covariant and do not require a simple spectrum, nonzero chirality, or a cyclic Krylov chart. At \(Q=0\), this rank-3/4 decomposition is undefined and must be represented as unavailable, rather than filled by an arbitrary inverse.

**Read source:** `docs/research_program/observational_publication_20261015/PUBLICATION_ACCELERATION_20261025/products/R32-01-QO-METHODS/report/main.tex`, Theorem 1, equations (3)–(8). A read-only cache is `r32_original.tex` in this task directory.

## 3. Complete multi-map common-fibre realization

**Theorem 1.** Given \(m\) vectors \(v_a\in\mathbb R^3\) and a symmetric matrix \(S\in\mathbb R^{m\times m}\), tensors \(O_1,\dots,O_m\in V\) satisfying

\[
C_QO_a=v_a,\qquad O_a:O_b=S_{ab}
\]

exist if and only if

\[
E:=S-B\succeq0,\qquad \operatorname{rank}E\le4,
\qquad B_{ab}:=v_a^TM_Q^{-1}v_b.
\]

**Proof.** Every admissible tensor has the unique decomposition
\(O_a=l_a+k_a\), where \(l_a=L_QM_Q^{-1}v_a\) and \(k_a\in\ker C_Q\). By orthogonality,

\[
O_a:O_b=l_a:l_b+k_a:k_b
=v_a^TM_Q^{-1}v_b+k_a:k_b.
\]

Hence \(E\) is the Gram matrix of vectors in the four-dimensional kernel, proving necessity. Conversely, every PSD matrix of rank at most four has a real factorization \(E=K^TK\) with \(K\in\mathbb R^{4\times m}\). Choose any orthonormal basis of \(\ker C_Q\), interpret columns of \(K\) as \(k_a\), and set \(O_a=l_a+k_a\). These tensors have all required contractions and inner products. This is a constructive sufficiency proof. The basis choice is a common \(O(4)\) kernel freedom and is not generally a physical spatial \(SO(3)\) rotation. ∎

The diagonal gives the existing individual feasibility inequalities \(r_a^2:=S_{aa}-v_a^TM_Q^{-1}v_a\ge0\). The joint theorem adds restrictions that cannot be checked on each product separately.

**Exact pair corollary.** When only \(v_a,v_b\) and norms \(o_a,o_b\) are fixed, set \(r_a^2=o_a^2-v_a^TM_Q^{-1}v_a\) and analogously for \(b\). Then

\[
O_a:O_b\in[v_a^TM_Q^{-1}v_b-r_ar_b,
                 v_a^TM_Q^{-1}v_b+r_ar_b],
\]

and

\[
\|O_a-O_b\|^2\in[
(v_a-v_b)^TM_Q^{-1}(v_a-v_b)+(r_a-r_b)^2,
(v_a-v_b)^TM_Q^{-1}(v_a-v_b)+(r_a+r_b)^2].
\]

Both endpoints are attained by parallel/antiparallel kernel vectors. Intermediate values are attained continuously because the kernel dimension is at least two. Zero-radius cases are included.

### Two explicit cross-summary incompatibility examples

1. Set three contractions to zero, all norms to one, and all off-diagonal cross-inner-products to \(-3/4\). Every pair is feasible, but \(E\) has eigenvalues \((-1/2,7/4,7/4)\), so the three cannot share a joint realization.
2. Set five contractions to zero and \(S=I_5\). This is a PSD Gram matrix realizable in the full seven-dimensional STF space. Every subset of at most four maps is realizable in the kernel, but the five-map joint condition fails because \(\operatorname{rank}E=5>4\).

These are exact counterexamples to replacing joint realization by separate/pairwise feasibility. They are not a claim that actual tensors violate the theorem; full-tensor inputs automatically obey it apart from numerical error.

## 4. The observable decomposition: what chirality agreement can conceal

Choose fixed nonnegative weights \(w_a\), \(\sum_aw_a=1\), and let \(\bar O=\sum_aw_aO_a\), \(\bar v=\sum_aw_av_a\). Then

\[
S_{\mathrm{tot}}:=\sum_aw_a\|O_a-\bar O\|^2
=S_{\mathrm{vis}}+S_{\mathrm{hid}},
\]

\[
S_{\mathrm{vis}}=\sum_aw_a(v_a-\bar v)^TM_Q^{-1}(v_a-\bar v),
\qquad
S_{\mathrm{hid}}=\sum_aw_a\|N_Q(O_a-\bar O)\|^2.
\]

Equivalently,

\[
S_{\mathrm{tot}}=\operatorname{tr}(\operatorname{diag}(w)S)-w^TSw,
\quad S_{\mathrm{vis}}=\operatorname{tr}(\operatorname{diag}(w)B)-w^TBw,
\quad S_{\mathrm{hid}}=\operatorname{tr}(\operatorname{diag}(w)E)-w^TEw.
\]

The proof is the Pythagorean identity applied to every centered tensor. Thus the cross-Gram information and vector contractions suffice; no tensor reconstruction in a generic Krylov frame is needed. If \(S_{\mathrm{tot}}>0\), the hidden fraction is \(f_H=S_{\mathrm{hid}}/S_{\mathrm{tot}}\in[0,1]\). At zero total scatter the ratio is undefined, although both components vanish.

**Nonzero-chirality counterfamily.** Fix \(Q=\operatorname{diag}(-1,0,1)\), \(v=(1/10,1/5,3/10)\), and \(l=L_QM_Q^{-1}v\). Here \(\|l\|^2=123/800\) and \(\chi=\det[v,Qv,Q^2v]=3/250\ne0\). Choose five unit kernel vectors forming a regular four-simplex, \(k_a:k_b=-1/4\) for \(a\ne b\), \(\sum_ak_a=0\), and let \(O_a=l+k_a\). All five products have identical contraction, identical nonzero chirality, and identical norm \(\sqrt{923/800}\). Yet, with equal weights, \(S_{\mathrm{hid}}=S_{\mathrm{tot}}=1\). Agreement of these familiar summaries can therefore conceal all between-product octupole scatter. This does not assert that all polynomial invariants or the full Krylov16 packet lose this information.

**Scientific interpretation.** On Planck/WMAP products this measures the part of *processed-carrier cross-product disagreement* invisible to a chosen contraction. It does not identify its cause as instrument noise, foreground, cosmology, or shear. Relative calibration, common processing, masks, low-ell response, units and frame must be fixed before comparing products. Normalize each octupole only in a separately named shape analysis; that nonlinear normalization changes the target and invalidates linear covariance formulas unless propagated.

## 5. Cross-operator and stable change of quadrupole reference

For arbitrary STF quadrupoles \(P,Q\), direct contraction gives

\[
\boxed{C_PL_Q={P:Q\over3}I+{2\over3}QP-{4\over15}PQ.}
\]

The matrix need not be symmetric; transposing swaps \(P,Q\). In detail, contracting the three symmetric terms of \(L_Qw\) with \(P_{jk}\) gives \((P:Q)w/3+2QP\,w/3\). The two nonvanishing trace-subtraction terms give \(-4PQ\,w/15\); the third is zero because \(\operatorname{tr}P=0\). This proves the ordering and coefficients without assuming commuting quadrupoles. Its symmetric part is \((P:Q)I/3+(PQ+QP)/5\), and its antisymmetric part is \(7(QP-PQ)/15\).

### Sharp conditioning of the single-reference lift

**Proposition 2.** For every nonzero STF \(Q\),

\[
{t\over3}I\preceq M_Q\preceq{3t\over5}I,
\qquad \boxed{\kappa_2(M_Q)\le5/3.}
\]

The first two individual eigenvalue bounds are sharp. The condition-number bound is also sharp, with equality at eigenvalue ratios \((1,-1/5,-4/5)\), up to scale, sign and permutation.

**Proof.** The eigenvalues of \(M_Q\) are \(t/3+2\lambda_i^2/5\). For a traceless triple, \(\lambda_i^2\le2t/3\), proving the first bounds. After a sign/scale change, order the eigenvalues as \(a,-ax,-a(1-x)\), with \(a>0\) and \(0\le x\le1/2\). The largest absolute eigenvalue is \(a\), the smallest \(ax\), and \(t=2a^2(1-x+x^2)\). Hence

\[
\kappa_2(M_Q)={16-10x+10x^2\over10-10x+16x^2},
\quad {5\over3}-\kappa_2(M_Q)
={(5x-1)^2\over3(8x^2-5x+5)}\ge0.
\]

Equality requires \(x=1/5\). ∎

This is a condition number, not an amplitude-independent inverse norm: \(\|C_Q^+\|\le\sqrt3/\|Q\|\) still diverges as the quadrupole amplitude vanishes. It remains stable with respect to eigenvalue degeneracy at fixed nonzero amplitude, including zero-chirality cases.

### Exact reference sensitivity and a global bound

Let \(H_Q=L_QM_Q^{-1/2}\); its three columns are orthonormal in \(V\). For nonzero \(P,Q\), set

\[
Z_{PQ}=M_P^{-1/2}(C_PL_Q)M_Q^{-1/2}.
\]

The singular values of \(Z_{PQ}=H_P^TH_Q\) are the cosines of the three principal angles between the lift subspaces. Therefore

\[
\boxed{d_{PQ}:=\|P_P-P_Q\|_2
=\sqrt{1-\sigma_{\min}(Z_{PQ})^2}.}
\]

This reduces the exact reference-change diagnostic to one 3×3 matrix. It is a standard principal-angle identity applied to the explicit STF cross-operator.

Define \(\hat P=P/\|P\|\), \(\hat Q=Q/\|Q\|\), and \(\delta=\min_{s=\pm1}\|\hat P-s\hat Q\|_F\). Then

\[
 d_{PQ}\le\min\{1,(3/\sqrt5)\delta\}.
\]

To prove this, use scale/sign invariance of the projector and the equal-rank projector identity \(\|P_A-P_B\|=\|(I-P_B)P_A\|\). Since \((I-P_B)C_B^*=0\),

\[
\|(I-P_B)P_A\|
\le {\|C_A-C_B\|\over\sigma_{\min}(C_A)}.
\]

For unit-norm quadrupoles, \(\sigma_{\min}(C_A)\ge1/\sqrt3\) and \(\|C_{A-B}\|\le\sqrt{3/5}\|A-B\|\). The result follows. The global bound is useful and valid; no sharpness claim is made for its constant.

If \(T_O=\sum_aw_a(O_a-\bar O)\otimes(O_a-\bar O)\succeq0\), then

\[
|S_{\mathrm{hid}}(P)-S_{\mathrm{hid}}(Q)|
=|\operatorname{tr}[(P_Q-P_P)T_O]|
\le d_{PQ}S_{\mathrm{tot}}.
\]

For nonzero total scatter, \(|f_H(P)-f_H(Q)|\le d_{PQ}\). This is an exact, data-usable reference-sensitivity control; the unit coefficient is sharp over arbitrary scatter matrices.

## 6. Several probes of one octupole: algebraic completeness and its limit

Stack \(A O=(C_{Q_1}O,\dots,C_{Q_m}O)\). Its block Gram matrix is given by the explicit cross-operator above. Two probes have at most rank six, so cannot determine a general seven-dimensional STF octupole. Three probes can suffice. A concrete example is

\[
Q_1=\operatorname{diag}(1,-1,0),\quad
Q_2=\operatorname{diag}(1,1,-2),\quad
Q_3=\begin{pmatrix}0&1&0\\1&0&0\\0&0&0\end{pmatrix}.
\]

If the first two contractions vanish, trace freedom implies \(O_{ixx}=O_{iyy}=O_{izz}=0\) for each \(i\). Symmetry then leaves only \(O_{123}\). The third contraction has third component \(2O_{123}\), forcing it to vanish. Thus \(A\) is injective. A nonzero 7×7 minor at this example is a polynomial witness that three-probe injectivity is generic (outside a proper algebraic set).

This statement is **representation completeness**, not new information created by postprocessing one already-measured octupole. Three arbitrary contractions made from the same full input remain the same experiment. To interpret this as instrument tomography, independent response operators and their joint likelihood must actually be supplied. The five-product data analysis does not need this extension.

## 7. Noise, analytical reference and the physical boundary

For a **fixed deterministic** \(Q\), suppose seven-coordinate product vectors satisfy \(y_a=\mu_a+\epsilon_a\), \(E\epsilon_a=0\), \(E\epsilon_a\epsilon_b^T=\Sigma_{ab}\). No Gaussian assumption is needed for

\[
E[y_a^TN_Qy_b]=\mu_a^TN_Q\mu_b+
\operatorname{tr}(N_Q\Sigma_{ba}).
\]

For weights \(w\), let \(D_w=\operatorname{diag}(w)-ww^T\). The expected hidden scatter equals its mean-carrier value plus

\[
\operatorname{tr}[(D_w\otimes N_Q)\Sigma].
\]

The cross-covariance blocks are essential. For two identical noisy products with identical error \(\epsilon_1=\epsilon_2\), the correct mean contrast noise is zero. Replacing the cross blocks by zero falsely subtracts \(2\sigma^2\) from the hidden scatter when each marginal covariance is \(\sigma^2I_7\). For \(\epsilon_2=-\epsilon_1\), the correct term is \(4\sigma^2\), twice the independence value. This is a concrete failure mechanism, not a generic warning.

If \(Q\) is itself estimated from these products, \(N_Q\) is random and correlated with the octupoles: the displayed fixed-projector subtraction cannot simply be reused. A genuinely conditional law or a correctly paired end-to-end simulation can propagate that dependence. The code must keep descriptive scatter distinct from a calibrated significance test.

**Analytical rank reference.** If a single nonzero difference vector \(z\in\mathbb R^7\) has a spherically symmetric direction independent of fixed \(Q\), then

\[
{\|N_Qz\|^2\over\|z\|^2}\sim\operatorname{Beta}(2,3/2),
\qquad E[f_H]=4/7.
\]

Proof: represent the uniform direction as \(g/\|g\|\), \(g\sim N(0,I_7)\). The orthogonal squared lengths are independent \(\chi^2_4\) and \(\chi^2_3\), giving the beta ratio. This is a **rank-only analytical reference** for one spherical vector. Same-sky Planck/WMAP residuals, anisotropic mask/noise, correlated products and a data-dependent reference do not automatically satisfy it. A high hidden fraction alone is not anomalous: four of the seven dimensions are hidden by construction.

**Haar-rotation benchmark (fixed real data).** Let \(D_3(R)\) be the orthogonal rank-three STF representation of \(R\in SO(3)\), and rotate only the quadrupole reference. Covariance gives

\[
P_{RQR^T}=D_3(R)P_QD_3(R)^T.
\]

The Haar average commutes with every \(D_3(R)\). Because \(\mathrm{STF}_3(\mathbb R^3)\) is the irreducible degree-three representation, its self-adjoint invariant endomorphisms are scalar. The trace is three, so

\[
E_R[P_{RQR^T}]={3\over7}I_V,
\quad E_R[S_{\mathrm{hid}}(RQR^T)]={4\over7}S_{\mathrm{tot}}.
\]

For nonzero fixed total scatter, the hidden-fraction Haar mean is exactly \(4/7\). This is Schur averaging applied to the present explicit projector, not a newly claimed general theorem. A finite SO(3) sample can give a **geometric orientation benchmark** at the observed quadrupole shape and fixed observed cross-product scatter. It is not a cosmological null or a probability that the data contain an anomaly. Its full distribution is **not automatically** \(\operatorname{Beta}(2,3/2)\): a three-dimensional SO(3) orbit is not a uniform sphere in seven dimensions or a Haar-random three-plane in \(\mathbb R^7\). The beta result above assumes a distinct isotropic seven-dimensional vector experiment. In particular, if the scatter operator is proportional to identity, the rotated-reference hidden fraction is identically \(4/7\), showing that a universal beta law for this benchmark would be false.

**Optical interpretation.** In R32's local magnitude response, \(O_\mu=\kappa L_Sd+R_3\), with \(S=\sigma/H\), \(d=-A/(cH)\), \(\kappa=5/\ln10\). Thus the leading acceleration–shear optical octupole belongs to the projector range **when the reference quadrupole is the physical shear tensor \(S\)**. A CMB temperature quadrupole is not equal to \(S\); a physical transfer relation and its units/uncertainty would be required. The present CMB product diagnostic makes no acceleration, shear or Bianchi detection claim. Metric signature in that optical statement is \((-+++)\), with \(c\) retained.

## 8. Executed checks and computational contract

The independent script `check_multi_fibre.py` constructs an orthonormal 27-component symmetric basis, imposes the three trace constraints, and obtains a seven-dimensional STF basis numerically. It does not use the proposed production implementation or R32's own adjoint routine as its numeric oracle. SymPy additionally contracts the adjoint directly with completely symbolic, noncommuting STF quadrupoles.

Executed command:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -B nextpaper/theory/check_multi_fibre.py
```

Observed Python library versions: NumPy 2.3.5, SciPy 1.17.0, SymPy 1.14.0. Seed 175032; 1,000 random trials. Latest run exit 0. An initial script failed because a Python bool multiplied a symbolic SymPy `Add`; changing Kronecker booleans to integer indicators corrected that implementation error. It was not a mathematical counterexample.

| Check | Actual result |
|---|---:|
| Arbitrary-symbolic cross-operator remainder | exactly `(0,0,0)` |
| Maximum numeric cross-operator Frobenius residual | `3.885780586188048e-15` |
| Maximum kernel-Gram identity residual | `1.4886099511196336e-14` |
| Maximum scatter decomposition residual | `2.6645352591003757e-15` |
| Maximum principal-angle formula absolute error | `2.1649348980190553e-15` |
| Positive violation of projector perturbation bound | `0.0` |
| Largest random condition number | `1.6666665750755494` |
| Exact-condition witness numerical value | `1.6666666666666665` |
| One/two/three-probe example ranks | `3/6/7` |
| Nonzero-chi regular-simplex example | identical `chi≈0.012`, `S_hid=1` |

The script results are in `CHECK_RESULTS.json`. Numerical agreement supplements the proofs; it is not an interval-arithmetic certificate or a formal Lean proof. No four-axis CAS completion is claimed.

### Minimal production contract for the parent

Inputs: same-frame, same-units STF2 reference \(Q\ne0\), STF3 product tensors \(O_a\), fixed weights, source metadata. Optional full joint covariance or correctly paired simulations must have their own provenance. Core computations: Cholesky solves with \(M_Q\); \(v_a\); \(P_QO_a=L_QM_Q^{-1}v_a\); residuals; cross-Gram matrices; total/visible/hidden scatter; rank/PSD residual; alternate-reference distance and hidden-fraction envelope. Record absolute quadrupole amplitude as well as matrix conditioning.

Meaningful checks: independent component oracle; noncommuting cross-operator; common rotation covariance; arbitrary nonzero amplitude/sign invariance of the projector; axisymmetric/noncyclic quadrupoles; exactly zero quadrupole unavailable; zero scatter ratio unavailable; pair/PSD/rank counterexamples; nonzero-chi simplex; same-noise versus anti-correlated-noise subtraction. Do not independently rotate each map to its own principal frame, which destroys relative sky geometry. Do not silently clip a noise-subtracted indefinite Gram matrix to PSD and describe it as the original statistic.

## 9. Scientific decision for this packet

- **Derived:** common-fibre realization, exact pair range, scatter decomposition, STF cross-operator, sharp `5/3` condition number, reference sensitivity, three-probe generic completeness, conditional second-moment correction.
- **Numerically checked:** independent basis/component verification and explicit examples above.
- **Established mechanism:** orthogonal projection, Gram factorization, principal angles, chi-square/beta ratio; these are not claimed as new general mathematics.
- **Unresolved:** literature priority of the STF-specific synthesis, and whether the real cross-product application gives a sufficiently informative result to support a standalone paper rather than a concise methods extension.
- **No observational significance established by this packet:** the parent must execute and interpret the actual data comparison. A matrix identity or hidden fraction above `4/7` does not establish a cosmological result.
