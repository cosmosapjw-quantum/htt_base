# R177 — Matter-constrained identifiability of homogeneous photon transport

Research note, 2026-12-05 KST. Baseline: `bd6c8128ec99418c9cbec91bbe76088a695a3f4b`, tree `738e48b2e0df68dea52c6e4404006052314731f9`. This is the consolidated statement after independent review. The constructor notes and their hashes are retained as provenance; this note controls the distinction between finite `G_F` and its rate and the strengthened matter comparisons.

## 1. Question, lineage and claim

What homogeneous geometry can an identified instantaneous scalar photon characteristic field determine, and what extra information about matter or time evolution removes its remaining ambiguity? This is an inverse problem about an operator on the entire direction sphere. A CMB temperature realization is not that operator. Neither the five observed map products nor a low-multipole reconstruction is assumed to measure its time derivative.

The starting geometry is already present in HTT R69 and R70. R69 contains general Bianchi Lie data, constraints, material tilt and the photon flux–stress body. R70 contains the normal-frame scalar streaming field and its E1/E2/B2 angular decomposition, including trace-N invisibility. R63 distinguishes endpoint observer transformations from material tilt. The original signed tensor carrier and dependent views are retained. R175/R176 provide frozen map-level carriers and a separate contraction-geometry methods paper; they are supporting numerical inputs here. R165–R174 observational pipelines are not the scientific basis of this extension.

The RKTE contribution is specific: the observer-adapted mass-shell Liouville equations, projected direction drift and horizontal frame term give the all-type characteristic field below. The recovered RKTE Kasner Simpson oracle supplies an independently identified finite-history test background. Its energy, longitudinal pressure and spin multipoles are not occupancy F. Canonical document revision, provider revision and source SHA-256 are recorded separately in `SOURCE_REUSE.json`; no unidentified BHIF label is substituted for a verified source.

The candidate contribution is the organization of the inverse fibre and a sharp material-dependent criterion for overlap of the two allowed shear-jet sets. The forward Bianchi equations, quadratic moment existence theorem and positive-semidefinite base-norm identity are antecedents, not new claims. External priority for their Bianchi inverse specialization is unresolved. No cosmological detection or global all-type Einstein–Boltzmann solution is asserted.

## 2. Conventions and all-type geometry

Use signature (-,+,+,+), a geodesic normal n to homogeneous slices, normal proper time t, and an oriented invariant orthonormal spatial triad chosen time-Fermi. Put κ=8πG/c⁴. Define

\[
[v,w]=N(v\times w)+(a\cdot v)w-(a\cdot w)v,
\qquad N=N^T,\quad Na=0.
\]

The Jacobi condition is `N a=0`. N and a have units of inverse length. H and the STF shear σ have units of inverse time. The extrinsic curvature convention is K=−(HI+σ)/c. Normal energy ε=T(n,n), normal flux j_i=−T(e_i,n), pressure P_ij=T(e_i,e_j), and π=P_STF all have energy-density units; physical energy current is cj. These definitions prevent a hidden factor of c in Codazzi.

Let A v=a×v. Koszul contraction gives

\[
\operatorname{Ric}=2N^2-(\operatorname{tr}N)N+
[\tfrac12(\operatorname{tr}N)^2-\operatorname{tr}(N^2)-2a^2]I+AN-NA,
\quad R=\tfrac12(\operatorname{tr}N)^2-\operatorname{tr}(N^2)-6a^2.
\]

The constraints and shear equation are

\[
R+\frac{6H^2-\|\sigma\|_F^2}{c^2}=2\kappa\epsilon+2\Lambda,
\qquad L\sigma=-3\sigma a+\epsilon_{ijk}\sigma_{j\ell}N_{\ell k}=-\kappa c j,
\]
\[
Y\equiv\frac{D_t\sigma+3H\sigma}{c^2},\qquad
\kappa\pi=Y+\operatorname{Ric}_{\rm STF}.
\]

In class A, diagonal N gives (Lσ)_i=(n_k−n_j)σ_jk. The rank depends on the eigenvalues in the actual orthonormal metric. A signed normal form alone is insufficient.

| Type / metric stratum | Rank L | Consequence for one ordinary tilted fluid |
|---|---:|---|
| I | 0 | Total j=0; one fluid with ε_*+p_*>0 has zero material tilt |
| II | 2 | Flux is perpendicular to the single nonzero N eigenaxis |
| VI₀ | 3 | No additional linear restriction on flux direction |
| VII₀, VIII, unequal same-sign pair | 3 | No additional linear restriction on flux direction |
| VII₀, VIII, equal same-sign pair | 2 | One flux component is forbidden |
| IX, three distinct eigenvalues | 3 | No additional linear restriction on flux direction |
| IX, exactly two equal eigenvalues | 2 | One flux component is forbidden |
| Round IX | 0 | Total j=0, with the same single-fluid qualification as I |
| III = VI₋₁ | 3 | General class-B flux allowed by the linear constraint |
| IV, V | 3 | General class-B flux allowed by the linear constraint |
| VI_h, h≠−1/9 | 3 | General class-B flux allowed by the linear constraint |
| VI₋₁/₉ | 2 | n₂j₂+3aj₃=0 in the specified frame |
| VII_h | 3 | General class-B flux allowed by the linear constraint |

For class B choose a=(a,0,0), N=diag(0,n₂,n₃). The transverse Codazzi block is `[[-3a,-n3],[n2,-3a]]`, with determinant 9a²+n₂n₃. The exceptional VI₋₁/₉ plane follows directly. The exceptional type and its reduced tilt degrees of freedom are known in the Hervik et al. literature. III is included explicitly, rather than lost between naming conventions.

For a single perfect fluid, let β=v/c be its velocity relative to the geometric normal and γ=(1−β²)^−1/2. Then

\[
\epsilon=(\epsilon_*+p_*)\gamma^2-p_*,\quad
j=(\epsilon_*+p_*)\gamma^2\beta,\quad
P=p_*I+(\epsilon_*+p_*)\gamma^2\beta\beta^T.
\]

For mixtures add stress tensors. Two oppositely tilted components can have j_total=0 while each tilt and total anisotropic stress are nonzero. A passive local observer boost changes the components measured in the tetrad but neither the normal n nor physical material four-velocities. All timelike observers are possible in every type; material velocities must satisfy the constraints. These are different statements.

At fixed metric, H, Λ and positive ε, define B=6H²+c²(R−2Λ−2κε). Timelike dust initial data exist with prescribed j exactly when

\[
-\kappa c j\in\mathrm{im}\,L,\qquad
\|L^+(-\kappa c j)\|_F^2\le B,\qquad |j|<\epsilon.
\]

The proof decomposes σ into the minimum-norm solution and ker L, which has dimension at least two. The remaining nonnegative squared norm can be assigned to that kernel. Dust with β=j/ε and ε_*=ε(1−β²) supplies the matter projections. This is an exact initial-data existence statement; no chosen equation of state, collision model or global evolution is supplied by it. The code uses the original R68 orthonormal Frobenius basis, so off-diagonal components receive their correct norm.

## 3. The scalar inverse fibre

Use future photon propagation direction k; a sourceward map direction is n_sky=−k. RKTE mass-shell transport gives

\[
\frac{d\ln E}{dt}=-H-k^T\sigma k,\qquad
V(k)=\dot k=-P_k\sigma k-c[P_k a+k\times Nk],\quad P_k=I-kk^T.
\]

Given this complete field in an identified triad, its monopole and quadrupole determine H and σ. After removing shear, the angular field is the sum of an E1 gradient and B2 rotated gradient. Their orthogonality determines a and N₀=N−τI, τ=tr N/3. The only remaining scalar-characteristic freedom is the trace shift. This is the converse formulation of a known forward insensitivity, not a claim that the forward formula is new.

In class B, Jacobi fixes τ=−aᵀN₀a/|a|², provided N₀a is parallel to a. In class A,

\[
R=-\operatorname{tr}(N_0^2)+\tfrac32\tau^2,\qquad
\operatorname{Ric}_{\rm STF}=2(N_0^2)_{\rm STF}+\tau N_0.
\]

Scalar curvature can thus leave two signed roots. Let D=diag(−3,1,2), ℓ₀>0 and

\[
N_\pm=\ell_0^{-1}(D\pm\tfrac52I),\qquad a=0.
\]

The + geometry is VIII and the − geometry IX. They have R=−37/(8ℓ₀²) and the same instantaneous scalar characteristic field for common H,σ. With σ=0, H=c/ℓ₀ and Λ=0 they also have common j=0 and κεℓ₀²=11/16. Their STF Ricci tensors differ by 5D/ℓ₀². They do not have identical Einstein histories, polarization transport, spatial metrics or observed CMB skies.

A trace shift changes the spatial connection by δΓ_ijk=δτ ε_ijk/2. Its contraction with k twice vanishes, but its action on a transverse screen vector does not. A screen phase is gauge-dependent; source and observer bases and integrated transport must be specified before an observable polarization difference is claimed.

There is an additional temporal shortcut. In the same Fermi frame,

\[
D_tN_0=-HN_0+\{\sigma,N_0\}_{\rm STF}+2\tau\sigma.
\]

If σ≠0 and the first time derivative of the *whole* identified generator is supplied, contraction with σ determines τ independently of a matter model. Its inverse sensitivity diverges as σ→0. The shear-only jet Y and the whole-generator jet are different input contracts. The explicit σ=0 example is informative because the first Lie-data derivative then fails to determine τ.

## 4. Known moment body and its correct physical meaning

For a nonnegative radiation energy measure dμ(k) on S², ε=∫dμ, j=∫k dμ and P=∫kkᵀdμ. The exact degree-two moment condition is

\[
M=\begin{pmatrix}\epsilon&j^T\\j&P\end{pmatrix}\succeq0,
\qquad \operatorname{tr}P=\epsilon.
\]

It is necessary and sufficient for a finite nonnegative measure, and a rank-r block admits exactly r≤4 beams. This is a specialization of the quadratic moment theorem and rank-one decomposition in Fialkow–Nie/Sturm–Zhang. It was also already used internally in R69/R70. Singular boundary measures are not nonzero integrable angular densities. A negative low-order harmonic reconstruction need not imply failure of moment realizability: higher moments remain free.

For ε>0, f=j/ε and S=π/ε, the existing R69 radial gauge is

\[
Q_\gamma=\max\left(0,-\lambda_{\min}
\begin{pmatrix}0&\sqrt3 f^T\\\sqrt3 f&3S\end{pmatrix}\right).
\]

Realizability is Qγ≤1. The Schur level test 3λ_max(ffᵀ−S)≤1 describes the same set, but its scalar is not generally the radial gauge. For pure f=(1/3,0,0), S=0, the two values are √3/3 and 1/3. Production calls the original R69 function.

There is a useful extension when only (ε,j,π), rather than isotropic pressure, is specified. Any positive kinetic mixture of massive or massless particles has velocity-ball moments ε,j,P with P−jjᵀ/ε⪰0 and tr P≤ε. Its radiation-equivalent pressure is Pγ=π+εI/3=P+(ε−trP)I/3, so Qγ≤1 is necessary for the entire positive kinetic mixture. It is sufficient if massless particles are allowed. Qγ<1 permits an entirely massive realization with unrestricted number density: choose a common speed b<1 sufficiently close to one, realize sphere moments (f/b,S/b²), then rescale velocities and energy weights. Qγ=1 excludes any massive component of positive energy. This does not assign photon pressure trace to arbitrary total matter or solve a fixed-species equation of state. Scalar fields, vacuum energy, fixed number constraints and prescribed closures require their own admissibility body.

## 5. Sharp overlap theorem for the two shear-jet sets

Assume the class-A Lie data, Gauss/Codazzi inputs and positive ε,j have already been qualified. Let the two trace roots be ±t, t≥0. For pure radiation, or unrestricted positive kinetic realizability of (ε,j,π), define

\[
d=\epsilon-\frac{|j|^2}{\epsilon},\qquad
\Delta=\frac{2t}{\kappa}N_0.
\]

**Proposition.** If d≥0, there exists at least one common shear jet Y realizable on both sheets if and only if

\[
\operatorname{tr}\Delta_+=\frac12\|\Delta\|_*=
\frac{t}{\kappa}\|N_0\|_*\le d.
\tag{1}
\]

**Proof.** The pressure Schur complements G±=P±−jjᵀ/ε are PSD, have trace d and obey G+−G−=Δ for a common Y. If E is the positive spectral projector of Δ, then tr Δ+=tr(EG+)−tr(EG−)≤tr G+=d. Conversely, if (1) holds choose C⪰0 of trace d−tr Δ+ and set G+=Δ++C, G−=Δ−+C. Adding jjᵀ/ε gives trace-ε pressure tensors and valid angular measures; their π difference equals the Ricci difference divided by κ, so the inferred Y is the same. This constructs a sufficient pair. It does not classify every noncommuting feasible pair as a positive common-C decomposition.

At d>0 the quantity QΔ=||Δ||*/(2d) is the radial gauge of the difference body of the trace-d PSD body. QΔ>1 makes the two possible-Y sets disjoint. QΔ≤1 means that *some* Y is common; it does not assert that the supplied Y is feasible on both sheets. That Y must still be tested with Qγ separately. At equality the unique contact pair is (Δ+,Δ−); for nonzero Δ both are singular. Strict inequality is needed for both to have nonzero smooth positive angular densities. At d=0 only Δ=0 permits common G=0. At ε=0 one must use the unnormalized zero block rather than divide by ε.

The PSD base-norm identity underlying (1) is established mathematics, including the account by Reeb–Kastoryano–Wolf. The new application candidate is its use as a material-conditioned separation threshold for the Bianchi inverse sheets. `kinetic_sheet_overlap` implements the bound and a constructive witness. It uses a stabilized dimensionless flux ratio and does not admit a branch by borrowing an absolute tolerance from total energy or a large unrelated curvature scale.

### Explicit excluded, boundary and overlapping cases

For D and t=5/(2ℓ₀) above, the threshold is d=15/(κℓ₀²). At zero flux set u=κεℓ₀² and adjust H to satisfy Gauss, H²=(2u+37/8)c²/(6ℓ₀²). The fixed chosen jet Y=−Ric_STF(N+) has π+=0 and κℓ₀²π−=(15,−5,−10). Its minus-sheet gauge is Qγ,−=30/u; the different *set-overlap* gauge is QΔ=15/u.

| u | Fixed-jet Qγ,− | QΔ | What follows |
|---:|---:|---:|---|
| 11/16 | 480/11 | 240/11 | The given IX jet fails kinetic realizability and every total DEC completion |
| 14 | 15/7 | 15/14 | Both kinetic Y sets are disjoint; the fixed IX jet can nevertheless satisfy DEC with nonkinetic mean pressure |
| 15 | 2 | 1 | Some common Y exists on the singular kinetic boundary; the originally chosen Y still rejects IX |
| 16 | 15/8 | 15/16 | Strictly positive common-Y examples exist; the originally chosen Y still rejects IX |

At u=15 a common pair is κℓ₀²G+=diag(0,5,10), κℓ₀²G−=diag(15,0,0). At u=16 add I/3 to each. These are explicit counterexamples to interpreting QΔ≤1 as feasibility of every observed or supplied Y.

For the original fixed Y at u=11/16, the whole pre-Gauss radiation interval is τℓ₀∈[229/96,371/144], and only +5/2 remains. The rejected IX pressure eigenvalues are (731,−229,−469)/(48κℓ₀²). These exact rational statements are the bounded A1–A4 CAS contract; the abstract overlap theorem and all physical evolution are not silently folded into that CAS coverage.

## 6. A stronger energy-condition statement and its boundary

At total j=0 the normal is an energy eigenframe. The dominant energy condition allows some unspecified mean pressure p precisely when each |p+λ_i(π)|≤ε can hold. The intersection is

\[
p\in[-\epsilon-\lambda_{\min}(\pi),\ \epsilon-\lambda_{\max}(\pi)],
\]

which is nonempty iff λ_max(π)−λ_min(π)≤2ε. This uses Hawking–Ellis algebraic type I, which is unrelated to Bianchi type I. The explicit low-energy IX branch has spectral spread 25/(κℓ₀²)>2ε=11/(8κℓ₀²), so arbitrary mixtures satisfying total DEC cannot rescue it. At u=14, the allowed dimensionless p interval is [−4,−1]; p=−5/2 gives principal pressures (25/2,−15/2,−25/2), satisfying DEC while the radiation/positive-kinetic completion fails. This prevents an unjustified universal matter claim. Nonzero total flux and fixed pressure-trace information require a different DEC analysis.

### 6.1 An exact nonisometric pair over an entire time interval

The last bounded repair removes the initial-slice limitation for a specified
phenomenological DEC source, without promoting it to Einstein--Vlasov. Let
\(\bar D=\operatorname{diag}(-3,1,2)/\ell_0\),
\(\bar N_\pm=\bar D\pm5I/(2\ell_0)\), and \(a=0\). Choose left-invariant
spatial metrics \(h_\pm\) realizing those oriented orthonormal brackets, and set

\[
g_\pm=-c^2dt^2+A(t)^2h_\pm,\qquad
A=t/t_0,\quad t_0=\ell_0/(3c),\quad t\ge t_0,\quad\Lambda=0.
\]

Then \(H=1/t\), \(\sigma=0\), \(N_\pm=\bar N_\pm/A\), and the reduced normal
homogeneous scalar photon generators coincide at all times. Both energy drift
and direction drift agree for every identified initial photon state, not just
for an initially isotropic distribution. This identification includes energy
and triad directions, not spatial coordinates, optical Jacobi fields or screen
connections.

Writing \(\kappa=8\pi G/c^4\), the exact Einstein source has

\[
\epsilon=\frac{395}{16\kappa\ell_0^2 A^2},\quad j=0,\quad
p=-\epsilon/3,\quad \pi_\pm=\bar S_\pm/(\kappa A^2),
\]
\[
\kappa\ell_0^2A^2P_+=\tfrac1{16}\operatorname{diag}(-113,-209,-73),\qquad
\kappa\ell_0^2A^2P_-=\tfrac1{16}\operatorname{diag}(127,-289,-233).
\]

Every absolute principal pressure is strictly smaller than \(\epsilon\).
Temporal conservation follows from \(\epsilon\propto A^{-2}\) and
\(p=-\epsilon/3\); spatial conservation follows from the contracted spatial
Bianchi identity and homogeneous scalar curvature. The geometry also obeys
\(\dot N=-HN\). The four-dimensional ratios
\(R_{\mu\nu}R^{\mu\nu}/R_4^2\) are respectively
\(54451/156025\) and \(77491/156025\), proving local nonisometry independently
of a proposed time-coordinate identification.

The source is defined by the Einstein tensor. It is conserved and satisfies DEC,
but \(\operatorname{tr}P=-\epsilon<0\), excluding a total nonnegative free-particle
source. No common matter action or equation of state for its anisotropic part
has been supplied. One may include an actual separately conserved isotropic
radiation component \(\epsilon_r=1/(\kappa\ell_0^2 A^4)\) on both backgrounds;
subtracting it leaves a strict-DEC remainder for every \(A\ge1\). At \(A=1\)
the minimum remainder margins \(\epsilon_{\rm rem}-|P_{{\rm rem},i}|\), in units
\(1/(\kappa\ell_0^2 A^2)\), are \(247/24\) and \(127/24\); these are the
minimum over the stated interval.

Independent four-frame Koszul integration, two nonprincipal Jacobi-elliptic
orbits and one separatrix check the photon characteristics on
\(1\le A\le20\). The fine direction error is at most \(1.12\times10^{-13}\)
on the tested grid. This numerical control complements the exact equality; it
does not prove equality outside the stated reduced operator.

### 6.2 A necessary trace condition from a finite collisionless history

Consider two class-A Einstein histories on a connected interval in the same
identified Fermi triad. Suppose their entire normal homogeneous scalar photon
generators agree. Their Lie data can differ only by
\(N_1-N_2=\delta\tau I\). The commutator evolution gives

\[
\dot{\delta\tau}=-H\delta\tau,\qquad 2\delta\tau\,\sigma=0.
\]

If the traces differ at one time, they differ throughout the interval and
\(\sigma=0\). Thus \(N_i=(D+s_iI)/A\), with \(D\) fixed, symmetric and STF,
\(s_i\) constant, and \(\dot A/A=H\). Assume \(D\ne0\), and that \(A\)
takes at least two different values in the interval. Monotonic expansion is
not required.

Assume all anisotropic stress is supplied by separately collisionless
homogeneous massless radiation; another normal-isotropic matter sector is
allowed. More generally it suffices that \(D:\pi_{\rm other}=0\) at all times.
The angular field \(-c k\times Dk/A\) preserves both sphere area and
\(k^TDk\), while photon energy scales as \(A^{-1}\). Hence

\[
A^4 D:\pi_r=\text{constant}.
\]

This statement does not assume that individual stress components scale as
\(A^{-4}\): the anisotropic distribution is advected. On the other hand,
Einstein shear balance gives

\[
\pi_{\rm total}=\frac{2(D^2)_{\rm STF}+s_iD}{\kappa A^2},\qquad
A^4 D:\pi_{\rm total}=\frac{A^2}{\kappa}
       [2\operatorname{tr}(D^3)+s_i\operatorname{tr}(D^2)].
\]

Two different values of \(A\) therefore force the necessary condition

\[
\boxed{s_i=-\frac{2\operatorname{tr}(D^3)}{\operatorname{tr}(D^2)}.}
\]

At most one trace history can survive in this source class. This is a
conditional uniqueness/obstruction statement, not existence or sufficiency.
The cases \(D=0\), constant scale factor, unmatched/non-Fermi identifications,
interacting radiation and general massive or anisotropic matter are outside
the argument. The theorem matters even on a bounded nonstationary interval;
the simpler late-time stress-amplitude bound alone does not establish that.
For the explicit pair the necessary shift is \(18/(7\ell_0)\), which excludes
both \(\pm5/(2\ell_0)\). Their DEC backgrounds remain valid with their stated
phenomenological sources.

These results are applications of known shear-free Einstein and homogeneous
Vlasov formulas. Coley--McManus and eFLRW work already supply the background
mechanism; Pailas--Christodoulakis even provide matter-based VIII/IX frozen
anisotropy examples. The Euler--Nambu literature already relates identical
angular motion to inequivalent VIII/IX Lie--Poisson structures. The candidate
contribution is the scoped inverse statement, explicit pair and material
condition, not those antecedent mechanisms. External firstness remains
unresolved. `review/full_history/PROOF.md` gives an independent derivation and
`literature/FULL_HISTORY_PRIOR_AUDIT.md` records the closest competing results.

## 7. Five dependent views and finite transport

For the actual low-multipole products, x_a(n)=Q_a^(T):nn+O_a^(T):nnn is a signed reconstructed temperature field in μK, in a common sourceward Galactic frame. Physical Qγ uses the specified positive blackbody completion T=T0+10⁻⁶x K, T0=2.7255 K. A Landau energy-frame version removes local observer dependence of the stress eigenvalue ratios. It does not identify the gravitational normal or material tilt. Single-beam null stresses have no resolved timelike Landau frame and return that state explicitly.

Statistical Q is separately the norm in a training-only coefficient covariance. Π is a finite-law exceedance calibrated on held-out IDs for the same operator. F uses a declared angular measure and strict event x>0. Joint events use the same direction in all products; multiplying marginal F values changes the law.

The original finite transport view is G_F(t₀,t₁)=F(t₁)−F(t₀). Its regular rate is dF/dt. For a collisionless blackbody, x=T/T_ref−1 and dot T_ref=−HT_ref, scalar transport gives

\[
\partial_t x+V\cdot\nabla_Sx=-s(1+x),\quad s=k^T\sigma k,
\]
\[
\dot F=\frac1{4\pi}\left[\int_{x>0}(3s+2ca\cdot k)d\Omega-
\int\delta(x)s\,d\Omega\right].
\]

This rate formula requires a regular zero contour. The N₀ toroidal drift is divergence-free, so pure class-A geometrical advection with σ=0 preserves all scalar occupancies even while it changes the angular field. The views are dependent, incomplete summaries; the signed x must remain available.

On vacuum LRS Kasner with exponents (2/3,2/3,−1/3), negligible test photons initially isotropic at t_e, and t>t_e, put r=(t_e/t)^(2/3). Then

\[
F=1-(1+r+r^2)^{-1/2},\qquad
\dot F=-\frac{r+2r^2}{3t(1+r+r^2)^{3/2}}.
\]

F(2t_e)=0.297585616080685, F(3t_e)=0.235698743207417 and G_F(2t_e,3t_e)=−0.061886872873268. The integral of the regular rate agrees. At emission, however, x≡0 and strict F(t_e)=0 while F(t_e+)=1−1/√3. Thus G_F(t_e,2t_e)=+0.297585616080685 includes a +0.422649730810374 jump; the integral of the regular rate alone is negative. This is a source-semantic counterexample, not numerical noise.

## 8. What the actual maps and small public inputs show

The five released Planck/WMAP products are one sky. The frozen common mask has 27,117 N64 pixels (f_sky≈0.551697). After fitting ceilings L=5,8,12 and retaining ℓ=2,3, the canonical whole-sphere sign-disagreement fractions are respectively 0.0659966, 0.0336131 and 0.0179715 on the 192×384 quadrature. An independent longitude-zero-contour calculation gives 0.0661753, 0.0337712 and 0.0180715. The trend is resolved; additional decimal places are quadrature-specific and are not error bars from new observations.

For L5 the joint warm fraction is 0.500375, whereas the product of marginal warm fractions is approximately 0.043034. These are different events/measures, demonstrating why the common-direction data relation must be preserved.

For the separately frozen historical SMICA operator, even FFP realization IDs train the 12D metric (150 rows), odd IDs calibrate it (150 rows). The observed squared norm is 7.6589433, with 132/150 strict exceedances. Removing each row's model-completed local boost tangent gives 7.4509952 and 111/150. The projection's formal unconstrained β norm is about 0.08793 on the observed row and reaches about 0.904 on calibrators: it is an algebraic tangent sensitivity, not a physical deboost. The finite F count 55/150 is stable under the tested grids and independent longitude integration. Historical reuse of the observed sky and statistic design does not yield a fresh discovery-level trial correction.

The automated acquisition fetched only a 205,647-byte official Planck PR3 fiducial spectrum and a 204,480-byte fixed-commit VII_h temperature simulation. D₂,D₃ convert to C₂=1064.7171662 and C₃=504.6062772 μK². These are full-sky theoretical reference variances, not masked-map measurement or joint product covariance. The template's mK map was converted to μK and applied through the same common masked linear fit. Adding the same registered template to all five products leaves their coefficient contrasts unchanged, while moving zero contours and their F contrasts. Direct pixel-map injection and refitting agrees with coefficient-level addition to at most 7.1×10⁻¹¹ μK. The nominal fixture orientation and amplitudes −1,0,+1 are controls, without an orientation search or physical amplitude fit.

At L5 the disagreement fractions under those amplitudes are 0.0630073, 0.0659966 and 0.0585250. Thus the finite-sign summary responds to a coherent common signal even when all linear product contrasts are unchanged. This supports retaining the signed common carrier and dependent views together. It does not establish increased Fisher information or new observational significance.

## 9. Validation, remaining limitations and paper decision

The source-to-API path is explicit: R68 Frobenius basis → all-type geometry and constraint construction; R69 moment gauge → time-jet pressure feasibility; R7 harmonics and Lorentz sky adapter → same-direction F and boost tests; RKTE mass-shell formula → scalar characteristic inverse and Kasner transport; fixed original source IDs → finite conditional Π. The production code is under `scripts/r177`, the tests under `tests/r177`, and results and exact command receipts accompany this note.

Independent review reproduced and repaired a broad feasible interval falsely returned as a singleton when its minimum eigenvalue was tiny, complex-field truncation, loss of the finite G_F endpoint jump, and underflow/tolerance errors near null flux. Numerical pencils whose positivity sign remains unresolved now fail explicitly rather than certify an arbitrary singleton. The repair receipt records tested counterexamples and remaining precision scope. CAS A1–A4 has independently executed Wolfram/xAct, SymPy, Sage/Singular and Lean proofs; the canonical observed gate has a separate runtime status in `cas/ADJUDICATION.json`. Engine-level verification must not be equated with a successful canonical gate if its Sage entry point is blocked, nor with verification of the new abstract theorem beyond the bounded component contract.

The defensible paper is a conditional mathematical/kinetic methods paper organized around the inverse-sheet question and sharp overlap theorem, with all-type constraints, matter/observer separation, counterexamples and implementation. Observational controls belong in a clearly qualified validation section or appendix. No data acquisition in this package measures the full characteristic operator, shear jet or physical joint noise law. A standalone observational Bianchi discovery remains unsupported. A first-in-literature or decisive high-impact novelty claim remains unestablished after comparison with the primary literature.

## Primary references

1. Nilsson, Uggla & Wainwright, *A dynamical systems approach to geodesics in Bianchi cosmologies*, especially (13)–(21), (24). https://arxiv.org/abs/gr-qc/9908062
2. Pontzen & Challinor, *Bianchi Model CMB Polarization and its Implications for CMB Anomalies*. https://arxiv.org/abs/0706.2075
3. Sandin & Uggla, *Bianchi type I models with two tilted fluids*. https://arxiv.org/abs/0806.0759
4. Hervik et al., general VI_h: https://arxiv.org/abs/gr-qc/0703038 ; exceptional VI₋₁/₉: https://arxiv.org/abs/0706.3184 . These are distinct papers.
5. Fialkow & Nie, *Positivity of Riesz Functionals and Solutions of Quadratic and Quartic Moment Problems*, theorem 4.7(a). https://arxiv.org/abs/0908.3230
6. Reeb, Kastoryano & Wolf, *Hilbert’s projective metric in quantum information theory*, §III, (16)–(18). https://arxiv.org/abs/1102.5170
7. Maeda & Martínez, *Energy conditions in arbitrary dimensions*, proposition 5. https://arxiv.org/abs/1810.02487
8. Calogero & Heinzle, *Bianchi Cosmologies with Anisotropic Matter: Locally Rotationally Symmetric Models*. https://arxiv.org/abs/0911.0667
9. Heißel, *Dynamics of locally rotationally symmetric Bianchi type VIII cosmologies with anisotropic matter*. https://arxiv.org/abs/1203.2852
10. Vicente, Pereira & Pitrou, *CMB line-of-sight integrators for nearly-isotropic cosmological models*, 2026 version. https://arxiv.org/html/2506.07786v2
11. McEwen BIANCHI v1.1 documentation and fixed test fixture. https://astro-informatics.github.io/bianchi/
12. Official Planck PR3 ancillary spectrum index. https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/cosmoparams/
13. Coley & McManus, *On Spacetimes Admitting Shear-free, Irrotational, Geodesic Timelike Congruences*, §4. https://arxiv.org/abs/gr-qc/9405034
14. Thorsrud, Normann & Pereira, *Extended FLRW Models: dynamical cancellation of cosmological anisotropies*, §2. https://arxiv.org/abs/1911.05793
15. de la Cruz et al., *Classification of the classical SL(2,R) gauge transformations in the rigid body*, (47), Table IX. https://arxiv.org/abs/1612.08824
16. Okabe et al., *Hamiltonian Dynamics of Spatially-Homogeneous Vlasov-Einstein Systems*, (38)--(40). https://arxiv.org/abs/1106.4807
17. Pailas & Christodoulakis, *Dynamically equivalent LambdaCDM equations with underlying Bianchi Type geometry*. https://arxiv.org/abs/1903.07473

Full source-by-source novelty comparisons, additional primary sources, access limitations and the Deep Research discovery receipt are in `literature/`. No result depends on an unread restricted preprint being correct.
