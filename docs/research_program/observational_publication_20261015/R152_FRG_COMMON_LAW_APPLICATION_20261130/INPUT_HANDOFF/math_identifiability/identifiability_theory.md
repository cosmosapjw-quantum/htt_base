# HTT physical-observable quotient and anchor-constrained fibers

Date: 2026-11-30. Author task: `/root/htt_identifiability`.
Selected work: R4–R7 construction within the parent's single htt_base-only THEORY loop.
Status: direct finite-dimensional derivations, with exact representative checks; project implementation and empirical inference not executed.

## 1. Contract and connection to the original HTT purpose

The physical target is an optical/kinematical state inferred through tensor-valued observables. The state is not identified with its five HTT views. A declared observation map and a declared physical anchor determine which state functions can be read from observations and which remain set-valued. This makes the FRG/DAD fiber language operational for HTT without changing the meanings of `x,Q,Pi,F,G_F`.

Three complementary constructions are used: (A) quotient by an actual observation/nuisance kernel; (B) physical-anchor restriction of the remaining fiber; (C) joint probes with a common nuisance model. A local radial/transverse tensor model discriminates them. This is an application and synthesis of standard linear estimation and convex duality, not a claim of a new general theorem in those subjects. D6's common-law/Fisher-loss results are reused as context but are not re-proved as the new contribution.

The parent supplies the current repository source map. This note makes no claim that an arbitrary Euclidean ball is the actual HTT/MES body, or that a local velocity-gradient model is already a calibrated cosmological forward model.

## 2. Units, hypotheses and the nuisance quotient

Let `z` belong to a finite-dimensional real physical state space `V`, `eta` to a nuisance space, and `y` to an observation space. At a declared state, frame, redshift and linearization point, consider

\[
y=A z+B\eta+\epsilon,\qquad E\epsilon=0,\qquad \operatorname{Cov}(\epsilon)=C>0. \tag{I1}
\]

Units are carried by the columns of `A` and `B` and by entries of `C`. Matrix norms on state coordinates require a declared unit conversion or physical metric; changing units must transform the anchor too. The following algebra can be performed after a fixed invertible unit conversion. Gaussianity is unnecessary for identifiability and the BLUE statement. It is required for the exact chi-square calibration given later. Nuisance parameters are unrestricted in this linear theorem; constrained nuisance sets require the corresponding joint feasible set instead of orthogonal elimination.

Put

\[
W=C^{-1/2},\quad P=I-WB(WB)^+,\quad M=PWA,\quad b=PWy. \tag{I2}
\]

`P` is the orthogonal projection onto the complement of `im(WB)`. One can equivalently choose an orthonormal column matrix `U` spanning `im(P)` and work with `U^T W A`, `U^T W y`; its noise covariance is the identity. Formulas below involving Euclidean balls are understood in this reduced observation space, or equivalently in `im(P)`.

Define

\[
N=\ker M=\{v\in V:Av\in\operatorname{im}B\}. \tag{I3}
\]

The equality follows because `PWA v=0` exactly when `WA v` belongs to `im(WB)`, and `W` is invertible. Thus `N` does not depend on the positive-definite noise covariance. The covariance determines metric precision, while the exact equality relation of noiseless means is determined by `A` and `B`.

The quotient `V/N` is the physically typed version of observation descent in this model. A linear target `Lz` descends to this quotient if and only if

\[
\boxed{N\subseteq\ker L.} \tag{I4}
\]

Proof: equality of nuisance-equivalence classes permits replacing `z` by `z+n` for every `n in N`. Constancy of the target is exactly `Ln=0`. Conversely this condition defines `bar L([z])=Lz` unambiguously. For a restricted physical set `K`, the exact weaker criterion is

\[
(K-K)\cap N\subseteq\ker L. \tag{I5}
\]

Indeed, any vector in that intersection is the difference of two `K` states in one observational fiber. In particular, structural physical constraints can identify a target even if unrestricted linear identifiability fails.

### 2.1 Computational form avoiding square roots

Set

\[
R=C^{-1}-C^{-1}B(B^TC^{-1}B)^+B^TC^{-1},\quad I=A^TRA. \tag{I6}
\]

Then `R=W P W`, `R C R=R`, `R B=0`, `I=M^T M` and `ker I=N`. These identities allow a rank-aware implementation using the actual joint covariance, without forming a covariance inverse square root. `I` here is an information/precision matrix, not a new definition of any HTT view.

If (I4) holds, the best linear unbiased estimator is

\[
\widehat{Lz}=L I^+A^TRy=L M^+b,
\qquad
\operatorname{Cov}(\widehat{Lz})=L I^+L^T. \tag{I7}
\]

Proof of unbiasedness: `R B=0` and `L I^+ I=L`, since the rows of `L` lie in `im I`. For the covariance use `R C R=R` and `I^+ I I^+=I^+`. In reduced whitened coordinates every unbiased linear estimator has coefficient `D` with `DM=L`. Write `D=L M^++H`, where `HM=0`. The cross terms in `DD^T` vanish because the columns of `(M^+)^T` lie in `im M`, while `H` annihilates that image. Hence

\[
DD^T=L I^+L^T+HH^T\succeq L I^+L^T.
\]

This proves the variance ordering directly. Unbiased linear estimators in the unreduced model must annihilate `B`, hence are represented on `im P`; the reduction loses no admissible linear estimator.

The representative `I^+A^TRy` is coordinate-metric dependent when `N` is nonzero. Every identifiable target in (I7) is independent of that representative. Under `z'=Tz`, transform `A'=AT^{-1}`, `L'=LT^{-1}`, `K'=TK`, and `N'=TN`; target estimates, target covariance and anchor compatibility remain unchanged. Reusing an untransformed Euclidean norm after changing units would violate this statement.

## 3. Sharp deterministic target regions

Let `K` be a supplied compact convex physical set and let `rho>=0` be a declared whitened residual budget. If the actual physical set is nonconvex, a declared compact convex outer approximation gives valid outer bounds; its support values are not asserted to be sharp for the original nonconvex set. Define

\[
S_\rho(b)=\{z\in K:\|Mz-b\|\le\rho\}. \tag{I8}
\]

This is a deterministic compatibility set. Its existence does not specify a posterior, occupancy measure, null law or independent likelihood for an HTT view.

Write `h_K(l)=sup_{z in K} l^T z`. If `S_rho(b)` is nonempty, its sharp support is

\[
\boxed{h_{S_\rho(b)}(l)=
\inf_v\{h_K(l-M^Tv)+v^Tb+\rho\|v\|\}.} \tag{I9}
\]

Thus the exact compatible interval for `l^T z` is

\[
[-h_{S_\rho(b)}(-l),\;h_{S_\rho(b)}(l)]. \tag{I10}
\]

**Proof of weak duality.** For a feasible `z`,
`l^Tz=(l-M^Tv)^Tz+v^T(Mz-b)+v^Tb`, bounded above by the braces in (I9). The sign of the last term is therefore positive.

**Proof of equality.** Consider the compact convex image

\[
\mathcal D=\{(Mz+e,l^Tz):z\in K,\|e\|\le\rho\}.
\]

The function `phi(b)=max{t:(b,t) in D}`, extended by minus infinity outside the projection of `D`, is proper upper-semicontinuous and concave. Its hypograph is closed: convergence of feasible `(z,e)` is controlled by compactness, and limits preserve the upper bound. A separating supporting hyperplane, equivalently the finite-dimensional closed concave biconjugate representation, gives
`phi(b)=inf_v [v^Tb+sup_{z,e}(l^Tz-v^T(Mz+e))]`, which is (I9). An infimum is asserted; a finite minimizing `v` need not exist at a boundary fiber. A sufficient condition for dual attainment is
`b in ri(MK+rho B)`. For `rho>0`, the familiar condition `exists z0 in ri K: ||Mz0-b||<rho` suffices. For `rho=0`, `b in ri(MK)` suffices. This separates equality of values from attainment, and covers exact noiseless fibers.

### 3.1 Explicit unconstrained ellipsoid

For `K=V`, put `hat z=M^+b`, `r0=(I-MM^+)b`, and `Rho=sqrt(rho^2-||r0||^2)` when the radicand is nonnegative. Orthogonality gives

\[
\|Mz-b\|^2=\|M(z-\hat z)\|^2+\|r_0\|^2. \tag{I11}
\]

For a descended target `l`, the sharp endpoints are

\[
l^T\hat z\ \pm\ Rho\sqrt{l^TI^+l}. \tag{I12}
\]

Use Cauchy–Schwarz on `l^T M^+ [M(z-hat z)]`; equality is attained in the direction `M I^+l`, with normalization. If `l` does not annihilate `N`, the interval is unbounded in both directions. A supplied compact `K` restores finite bounds through (I9), with whatever additional physical assumptions define that body.

For Gaussian errors and a correct fixed linear model, the profile likelihood increment is `||M(z-hat z)||^2`; at the true state it is chi-square with `rank M` degrees of freedom. A quantile of this distribution gives a confidence region on `V/N`. The full residual `||Mz-b||^2` instead uses `rank P` degrees of freedom. These are different calibrations. Physical restriction to a predeclared true-containing `K` preserves coverage; a data-chosen body or target requires a separate selection calculation.

## 4. Minimum compatible anchor gauge

Suppose now that `K` is a compact convex body with zero in its interior. Its Minkowski gauge is

\[
p_K(z)=\inf\{t\ge0:z\in tK\}.
\]

The actually supplied anchor may justify a specifically body-typed `Q_K=p_K`; the result is conditional on that physical identification. The current R151 source, fetched by the parent's source mapper, instead contains the signed scalar `Q_sigma=x_C/U_sigma`. That scalar is not replaced by `Q_K`. Let `pi:V->V/N`. Then

\[
\boxed{p_{\pi K}(\pi z)=\min_{n\in N}p_K(z+n).} \tag{I13}
\]

Proof: `pi z in t pi K` exactly means there is `k in K` with `z-tk in N`. Taking the infimum over `t` gives the formula. Coercivity of the gauge in finite dimension, `p_K(z)>=||z||/R_K` for a bounding radius `R_K`, guarantees attainment in the closed fiber. The quotient gauge measures the smallest anchor cost consistent with the observation, not the unknown state's actual anchor cost.

For exact `b in im M`,

\[
q_{\min}(b)=\min_{Mz=b}p_K(z)=p_{MK}(b)
=\sup_{v:h_K(M^Tv)\le1}v^Tb. \tag{I14}
\]

The last equality is the polar representation of a closed convex gauge on `im M`. Observation compatibility with `K` is exactly `q_min(b)<=1`. If `N!=0`, the original gauge does not descend on all `V`: `0` and any nonzero `n in N` have identical observation classes but gauges zero and positive. This is a scoped linear-fiber fact. It does not preclude identifying particular targets, restricting the physical model, adding probes, or using approximate inference.

A residual-budget version is

\[
q_{\min,\rho}(b)=\inf_{\|Mz-b\|\le\rho}p_K(z)
=\sup_{v:h_K(M^Tv)\le1}\bigl(v^Tb-\rho\|v\|\bigr), \tag{I15}
\]

when the feasible set is nonempty and the same closed convex finite-dimensional duality applies; dual attainment is not asserted at all boundary cases. One direct justification is that the sublevel sets are `t MK+rho B`, which are compact, and their closed convex epigraph has support dual (I15). The supremum includes `v=0`, so the value is nonnegative.

Example with a **declared illustrative unit disk**, `M=(1,0)`, `b=3/5`: the exact fiber is `z=(3/5,t)` and compatibility with the disk gives `|t|<=4/5`. The minimum gauge is `3/5`, the maximal compatible gauge is `1`, and `t=+4/5` and `t=-4/5` have the same observation and the same gauge. The observation does not identify the hidden sign. This disk is not asserted to be the project's MES body. For `rho=1/5`, the sharp upper hidden-coordinate endpoint becomes `sqrt(21)/5`; (I9) reaches it at `v=-2/sqrt(21)`. The minimum compatible gauge becomes `2/5`.

### 4.1 The current signed shear-anchored scalar has a different contract

The parent's read-only current-source mapping identifies the P1 quantities

\[
x_C=\frac{\sigma_{ab}\sigma^{ab}-\omega_{ab}\omega^{ab}}{6H^2}
       +\Omega_{\rm tilt}+\Delta\Omega_k,
\qquad U_\sigma=\frac32 B_\sigma^2>0,
\qquad Q_\sigma=\frac{x_C}{U_\sigma}. \tag{I16a}
\]

The source is `htt/obsstat/publication_functionals.py` at commit `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`, Git blob `ba20b4d9707de94011fc9e3f8e3d18f93905e5d7`, as fetched and preserved in the parent's `source_work` packet. This equation is a source-dependent input to the following derivation. The spatial contractions use the declared congruence and positive spatial metric. `H` and the kinematical tensors have units inverse time; the other quantities and the normalized anchor `B_sigma` are dimensionless. A shear anchor is not asserted to bound the total `x_C`, which also contains vorticity, tilt and curvature sectors. In particular `Q_sigma` may be negative or exceed one without contradicting the definition.

Given the same physical compatibility set `S`, the correct object is the image

\[
Q_\sigma(S)=\{x_C(z)/U_\sigma(z):z\in S\}. \tag{I16b}
\]

If the anchor is fixed and the exact extrema of `x_C` on `S` are `a,b`, then its sharp extreme interval is `[a/U_sigma,b/U_sigma]`. When `x_C` is an affine functional of a justified lifted physical state, (I9) supplies these extrema. The quadratic expression in (I16a) must not be silently treated as linear in the original kinematical tensors.

For varying `U_sigma`, suppose `S` is compact, `x_C,U_sigma` are continuous and `U_sigma>=u0>0` throughout. Then

\[
q_{\max}=\inf\{q:\sup_{z\in S}[x_C(z)-qU_\sigma(z)]\le0\},
\quad
q_{\min}=\sup\{q:\inf_{z\in S}[x_C(z)-qU_\sigma(z)]\ge0\}. \tag{I16c}
\]

This follows by multiplying the pointwise ratio inequality by the positive denominator. It preserves the common physical dependence of numerator and anchor. If only the rectangular outer bounds `x_C in [a,b]`, `U_sigma in [u,v]`, `0<u<=v` are supplied, a safe outer interval uses the minimum and maximum of the four ratios `a/u,a/v,b/u,b/v`. It is sharp only if the relevant corners are jointly attainable. For example an everywhere negative numerator has its greatest ratio at the larger denominator, so unsigned ratio formulas are unsafe here.

For a local tangent at `H!=0` and `B_sigma!=0`, put `S_sigma=sigma:sigma`, `S_omega=omega:omega`. Direct differentiation gives

\[
\delta x_C=\frac{\sigma:\delta\sigma-\omega:\delta\omega}{3H^2}
-\frac{S_\sigma-S_\omega}{3H^3}\delta H
+\delta\Omega_{\rm tilt}+\delta(\Delta\Omega_k),
\]
\[
\delta U_\sigma=3B_\sigma\delta B_\sigma,
\qquad \delta Q_\sigma=\frac{\delta x_C}{U_\sigma}
-\frac{x_C\delta U_\sigma}{U_\sigma^2}. \tag{I16d}
\]

The linear identifiability test (I4) applies to this explicitly declared differential. It does not establish finite-neighborhood identifiability. For example, at `omega=0`, the vorticity term in the differential vanishes, but changing only the hidden vorticity tensor gives the exact shift

\[
\Delta Q_\sigma=-\frac{\delta\omega:\delta\omega}{6H^2U_\sigma}. \tag{I16e}
\]

Radial shear identification therefore cannot by itself supply a full physical `Q_sigma`, even when its first-order vorticity derivative happens to vanish. Physical constraints or additional calibrated probes can still bound that sector. Equation (I16e) diagnoses the specific nonlinear information loss and supplies its size; it is not a blanket impossibility result.

## 5. Multiple probes: the common nuisance matters

For probes `j=1,...,J`, stack `A_j`, `B_j` and `y_j` and retain the full positive-definite block covariance. If every probe has an independently free nuisance `eta_j`,

\[
N_{\rm independent}=\bigcap_j\{v:A_jv\in\operatorname{im}B_j\}. \tag{I16}
\]

If the nuisance is one common `eta`,

\[
N_{\rm shared}={v:\exists e,\ A_jv+B_je=0\ \text{for all }j\}
\subseteq N_{\rm independent}. \tag{I17}
\]

These equalities follow by writing the stacked linear system. The inclusion can be strict. Take

\[
y_1=z+\eta+\epsilon_1,\qquad y_2=\eta+\epsilon_2.
\]

Neither individual probe identifies `z`; jointly `z=y_1-y_2` in the noiseless model. With covariance `C`,

\[
\operatorname{Var}(\hat z)=C_{11}+C_{22}-2C_{12}. \tag{I18}
\]

For `C=[[4,1],[1,1]]`, the exact variance is `3`; setting the off-diagonal entry to zero would report `5`. Replacing the one shared nuisance by two unrelated free offsets removes identifiability entirely. Thus cross-probe dependence and shared nuisance identity have separate, testable roles: covariance governs precision; physical nuisance sharing can change the quotient itself. Neither can be inferred from matching field names.

## 6. A discriminating tensor example

At one local patch and a specified reference frame, write an affine velocity field

\[
v(\mathbf r)=H\mathbf r+S\mathbf r+\boldsymbol\Omega\times\mathbf r,
\quad S=S^T,\quad\operatorname{tr}S=0. \tag{I19}
\]

Here `H`, every component of `S`, and every component of `Omega` have units time inverse. This is a declared local model, not a general redshift-distance relation. The vector `Omega` is defined by the cross product in (I19); its local velocity curl is `2 Omega`. This convention avoids silently identifying it with an unspecified relativistic vorticity convention. The metric signature of any parent relativistic embedding remains `(-,+,+,+)`; no natural-units convention is introduced.

For a unit direction `n` at known local radius `r`,

\[
v_r/r=H+n^TSn,\qquad
v_\perp/r=(I-nn^T)Sn+\boldsymbol\Omega\times n. \tag{I20}
\]

The first relation follows because `n^T(Omega cross n)=0`. Use the STF coordinates

\[
S=\begin{pmatrix}s_1&s_3&s_4\\s_3&s_2&s_5\\s_4&s_5&-s_1-s_2\end{pmatrix}.
\]

Six radial observations at

\[
e_1,e_2,e_3,(3/5,4/5,0),(3/5,0,4/5),(0,3/5,4/5)
\]

have design rank six for `(H,s1,...,s5)` and rank zero for all three rotation columns. The first three readings determine `H=(y1+y2+y3)/3`, `s1=y1-H`, `s2=y2-H`; the last three independently determine `s3,s4,s5`, with nonzero coefficient `24/25` each. Exact checks use these rational directions and full design matrices.

After subtracting the determined `S`, transverse components along `(n,t)=(e1,e2),(e1,e3),(e2,e3)` give respectively `Omega3,-Omega2,Omega1`. Adding these three rows gives total rank nine. A free reference-frame spin with the same three response columns restores the rotation degeneracy: nuisance elimination returns rank six. Consequently a successful algebraic transverse reconstruction is conditional on a calibrated reference frame and the physical validity of the local affine model; it is not evidence of observed cosmic vorticity.

At the isotropic/zero-shear point the radial design rank is unchanged because these are coordinates, not eigenvectors selected from the signal. By contrast, eigenframe orientation of a zero or repeated-eigenvalue `S` is not identifiable. Using the full tensor carrier avoids promoting an arbitrary eigenbasis into physical data. Reversing `Omega` leaves every radial observation unchanged. A rotation-invariant scalar gauge can also remain unchanged under that reversal, while a suitable calibrated transverse datum changes sign.

## 7. Approximation and implementation contract

For a nonlinear physical forward model, a proved uniform whitened remainder bound `delta` on a declared state domain gives the elementary inclusions

\[
S^{\rm lin}_{\rho-\delta}(b)\subseteq
S^{\rm true}_\rho(b)\subseteq S^{\rm lin}_{\rho+\delta}(b),\qquad\rho\ge\delta, \tag{I21}
\]

when the same physical set and nuisance treatment are used. This follows from both triangle inequalities. It supplies a safe interpretation of linearized anchor intervals; no remainder bound is supplied for actual htt_base observations in this task.

Suggested downstream inputs are the physical chart and units, `A`, `B`, joint `C`, anchor `K`, target `L`, declared residual budget, and optional forward-remainder budget. Suggested outputs are `N`, an explicit target-descent decision, identified estimate/covariance if applicable, compatible target support bounds, minimum anchor gauge, and provenance of the declared common nuisance. These are mathematical interfaces, not newly implemented repository functions.

## 8. Evidence and scope

`identifiability_exact.py` performs exact rational/SymPy checks of the radial and transverse ranks, blind rotation columns, free frame-spin degeneracy, nuisance precision identities, sharp disk dual supports, quotient gauges, coordinate covariance, and the analytic ellipsoid endpoint. The written proofs establish the general assertions; a finite script does not independently certify the universal theorems.

Skill context actually read: PhysMath1.3 main, `POLICY_INTEGRATION.md`, `SUBAGENT_MODE.md`, selected `THEORY_LOOP.md`; mathbox4.0 research-program main and program protocol; computation-audit main, checklist and manifest schema. No child reviewer or new research cycle was dispatched. One construction/verification pass is returned to the parent for integration.

Completed scope: conditional exact theory and discriminating examples. Unresolved application inputs: current physical response, actual MES anchor, joint data covariance/null calibration, reference-frame and same-system transport data. These are project-specific obligations, not mathematical impossibility claims.
