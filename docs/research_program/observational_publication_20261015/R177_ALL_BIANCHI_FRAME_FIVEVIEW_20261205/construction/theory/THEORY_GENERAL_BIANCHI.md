# R177. Homogeneous initial data and instantaneous scalar photon transport

The common base is htt_base commit bd6c8128ec99418c9cbec91bbe76088a695a3f4b, tree 738e48b2e0df68dea52c6e4404006052314731f9. R69 §C already covered general class A/B Lie data, Einstein constraints, tilted stress and Type I/II/V counterexamples. The additional results here resolve the metric-dependent rank, fixed-energy flux body, scalar streaming equivalence, how spin sees its missing component, and an exact transport-of-occupancy witness. They are direct derivations. No global solution for an arbitrary equation of state, inverse observation theorem, or priority is claimed.

## 1. Geometry and sources

Use signature (−,+,+,+), spatially homogeneous slices with oriented simply-transitive invariant orthonormal triad, geodesic unit normal n (n·n=−1), proper time t, zero shift, spatially homogeneous unit lapse. The spatial metric is allowed to be arbitrary and evolves in general. The oriented normal orthonormal frame may be chosen time-Fermi. Bracket data and curvature have units inverse length and inverse length squared. Put

    [v,w]=N(v×w)+(a·v)w−(a·w)v,     N=Nᵀ,    Na=0,
    A v=a×v,   K=−(HI+σ)/c,   tr σ=0,    H,σ in s⁻¹,
    ρ=T(n,n), j_i=−T(e_i,n), S_ij=T(e_i,e_j), π=S_STF.

Here ρ, j and S are in J m⁻³. Physical energy current is cj and physical momentum density is j/c. N and a are Lie data, not matter acceleration. With C_ijk=<[e_i,e_j],e_k>, 2Γ_ijk=C_ijk−C_jki+C_kij follows from Koszul. Jacobi gives −2Na in the oriented cyclic (123) component. With R(X,Y)Z=D_X D_Y Z−D_Y D_X Z−D_[X,Y]Z, Ric_ij=Σ_k<R(e_k,e_i)e_j,e_k>. Thus

    Ric_ij=Σ_km(Γ_ijm Γ_kmk−Γ_kjm Γ_imk−C_kim Γ_mjk),
    Ric=2N²−tr(N)N+[½(tr N)²−tr(N²)−2|a|²]I+(AN−NA),
    R=½(tr N)²−tr(N²)−6|a|².

To verify the reduction without assuming a canonical metric, diagonalize N by a proper rotation. With a≠0, choose e1=a/|a| and diagonalize the restriction to a-perp, so n1=0. The class-A diagonal terms are ½[n_i²−(n_j−n_k)²]. Class B adds −2|a|² to each diagonal, and Ric23=a(n2−n3). These cover every case by equivariance and follow on inserting the brackets in the displayed contraction. Round IX gives Ric=n²I/2 and V gives Ric=−2a²I.

Einstein constraints and the mixed shear equation in the above frame are

    R+(6H²−||σ||²_F)/c²=16πGρ/c⁴+2Λ,
    Lσ=D_j σ^j_i=−3σa+ε_ijk σ_jl N_lk=−8πG j/c³,
    D_tσ+3Hσ=(8πG/c²)π−c² Ric_STF.

For Codazzi, contract homogeneous covariant derivatives as Σ_jm[Γ_jmj σ_mi−Γ_jim σ_jm]; the homogeneous trace K has zero spatial derivative. This gives the indicated sign for the ADM current. D_t uses the normal spatial connection for a rotating frame. These are instantaneous exact identities. The Hamiltonian and momentum constraints admit initial data without prescribing future closure or observational transfer.

A perfect fluid with rest energy ε, pressure p, future velocity u=U/c=γ(n+β) in unit four-velocity convention, gives

    ρ=(ε+p)γ²−p,    j=(ε+p)γ² β,   S=pI+(ε+p)γ² ββᵀ.

For a mixture add stress tensors, not velocities. For intrinsic rest heat flux or anisotropic stress transform the full tensor before summing. For ε+p>0, the direction of β is fixed by j and β=0 iff j=0. Vacuum energy p=−ε carries no material velocity information. With any two equal opposite tilted dusts j vanishes while π=2εγ² STF(ββᵀ) ≠0 for β≠0. A change of observing tetrad by local boost does not change geometric n, physical fluid u, or their relative Lorentz factor −n·u; it changes measured components. For a physically moving observer o, ε+p>0 and a separately specified normal, the relative scalars −u·n and −u·o refer to different pairs. R63 proves how endpoint temperature and redshift depend on the boosted observer. A measured dipole alone supplies neither n nor its entire tilt history.

## 2. Codazzi image by Bianchi type

Indices are cyclic. For class A, (Lσ)_i=(n_k−n_j)σ_jk. Each nonzero difference spans its coordinate axis independently, so the image contains precisely those axes with nonzero opposite difference. Ties concern N in the actual orthonormal metric, not merely its abstract signed normal form. The table uses signs modulo a simultaneous reversal and relabeling. At a two-eigenvalue tie, the image is the plane perpendicular to the simple eigenaxis.

| Family | N eigenvalue signs | a | rank L and image |
|---|---|---|---|
| I | 0,0,0 | 0 | 0 |
| II | +,0,0 | 0 | 2, plane perpendicular to nonzero eigenaxis |
| VI₀ | 0,+,− | 0 | 3 |
| VII₀ | 0,+,+ | 0 | 3 if positive pair differs, 2 if tied |
| VIII | −,+,+ | 0 | 3 if positive pair differs, 2 if tied |
| IX | +,+,+ | 0 | 3 if all distinct, 2 if precisely two equal, 0 if all equal |
| III = VI₋₁ | 0,+,− | a>0, h=−1 | 3 |
| IV | 0,+,0 | a>0 | 3 |
| V | 0,0,0 | a>0 | 3 |
| VI_h | 0,+,− | a²=h n₂n₃, h<0 | 3 except h=−1/9 |
| VI₋₁/₉ | 0,+,− | a²=−n₂n₃/9 | 2, plane n₂j₂+3aj₃=0 |
| VII_h | 0,+,+ | a²=h n₂n₃, h>0 | 3 |

Class B with a=(a,0,0), a>0, n1=0, gives

    C1=−3aσ11+(n3−n2)σ23,
    (C2,C3)ᵀ=[−3a, −n3; n2, −3a](σ12,σ13)ᵀ.

The first coordinate ranges freely, independently of the other two. The subblock determinant 9a²+n2n3 is zero precisely in the special VI₋₁/₉. There it has rank one and left-null row (n2,3a). Hence no metric-independent type count from sign patterns alone is warranted for the tied class-A cases. The exception and two independent tilt velocity components are established in Hervik, van den Hoogen, Lim and Coley, arXiv:0706.3184, especially (2.17)–(2.20), in a different frame. The above parameter eliminates normalization ambiguities. A shear axis with no normal flux can still be present. For class A, kernel = commuting STF shears; for class B the displayed equations give the kernel.

## 3. Sharp homogeneous constraint body and construction

At fixed metric, Λ, H, and prescribed ρ>0, define

    B=6H²+c²(R−2Λ−16πGρ/c⁴),
    y=−8πG j/c³,    L⁺ the Moore–Penrose inverse for STF Frobenius norm.

There is a positive timelike dust realization on this slice exactly when

    y∈im L,    ||L⁺y||²_F≤B,    |j|<ρ.

In a raw five-component chart the Frobenius norm must be weighted; e.g. off-diagonal entries count twice. The constraints require Lσ=y, ||σ||²=B. The general solution is σ=L⁺y+z with z∈ker L, orthogonal in the Frobenius metric, and dim ker L≥2. Every remaining nonnegative squared norm is attainable. Dust with β=j/ρ and ε=ρ(1−β²)>0 gives the prescribed stress-energy projections. This proves both directions and supplies initial data (including B=0). For the wider dominant-energy matter class, the closed outer |j|≤ρ is sharp at |j|=ρ if null dust is admitted; usual timelike dust covers only the open ball. At ρ=0 and DEC, stress energy vanishes. A specified matter prescription can impose further restrictions.

For constant barotropic p=wε, −1<w≤1, the same timelike interior is realizable: r=|j|/ρ=(1+w)b/(1+w b²) strictly increases on 0≤b<1. Set b=2r/[1+w+sqrt((1+w)²−4wr²)], ε=ρ(1−b²)/(1+w b²). These formulae include dust and radiation, with zero rapidity when j=0. For freely chosen H the ellipsoidal restriction can always be satisfied by increasing H, with ρ held fixed. For arbitrary fixed H it cannot be dropped. At fixed shear there is a unique geometric j. Type I therefore forbids nonzero single ordinary fluid tilt on the homogeneous slice, while balanced multifluid tilt and every timelike measuring observer remain possible.

The companion exact check uses 16 representatives, including exceptional VI, tied VII₀, VIII and IX strata and round IX. In reference units c=8πG=1, Λ=0, take ρ=10 and a common STF matrix with entries (σ11,σ22,σ12,σ13,σ23)=(1,−1,1,2,3)/10. The script substitutes j=−Lσ, ε=ρ(1−|j|²/ρ²), chooses H²=(2ρ−R+||σ||²)/6 and checks causal timelikeness and both constraints. These finite witnesses supplement the all-family existence proof.

## 4. Exact scalar streaming and its inverse on a slice

Take a scalar, spatially homogeneous geodesic photon distribution in future propagation direction k (opposite the received sourceward direction), measured by the geodesic normal. Work in the time-Fermi invariant triad. In RKTE notation U=cn, E=−U·p, q=E/c, and d/dλ=p·∇, dt/dλ=E/c². RKTE observer-adapted mass-shell (3.1), (4.1), and horizontal lift (5.1) give

    d ln E/dt=−H−s(k),   s(k)=kᵀσk,   P=I−kkᵀ,
    V(k)=dk/dt=−Pσk−c[Pa+k×Nk].

Indeed g(D_k k,w)=−g([k,w],k) for invariant extensions, giving Γ(k,k)=|k|²a−(a·k)k+k×Nk. Direction evolution follows by combining this horizontal frame drift with the RKTE projected kinematic rate. For massive particles with q>0 the spatial connection term carries physical particle speed c²q/E in place of c, and dE/dt=−(c²q²/E)(H+s). These statements are local in time and exact; collisions, arbitrary internal connections, and spin dynamics require additional inputs.

Suppose the complete instantaneous scalar characteristic field is known in a fixed oriented triad and time convention. Its radial function recovers H (mean) and σ (quadrupole). Its even angular drift, −[V(k)+V(−k)]/(2c), equals

    ∇_S(a·k) + (1/2)k×∇_S(kᵀN₀k),     N₀=N−τI, τ=tr N/3.

The gradient of a degree-one function and the rotated gradient of a degree-two function are orthogonal vector spherical harmonics. Equivalently, taking intrinsic divergence extracts −2(a·k). With that gradient removed, a zero remaining toroidal field implies kᵀN₀k is constant, hence zero by its vanishing mean, hence N₀=0 by polarization. This proves uniqueness for a and N₀. Consequently the only scalar-characteristic ambiguity in N is addition of τI (for fixed orientation and identified labels), subject to Jacobi. For a≠0, Na=0 fixes τ=−aᵀN₀a/|a|², with perpendicular compatibility P_a N₀a=0. In class A, the scalar curvature R=−tr N₀²+3τ²/2 gives |τ| if measured; signed trace remains potentially ambiguous. These are statements about access to an entire characteristic operator. The phase-space distribution or a single sky map can supply far less.

For class A, Ric_STF=2(N₀²)_STF+τN₀. If N₀≠0, only one extra scalar contraction is required:

    τ=tr{N₀[Ric_STF−2(N₀²)_STF]}/tr(N₀²).

A specified Einstein shear derivative and π can supply that Ric_STF; an unmeasured stress driver cannot. When N₀=0, class A is I (τ=0) or round IX (τ≠0), R=3τ²/2, and Ric_STF is identically zero. Orientation reversal changes conventions for a pseudoscalar τ.

Explicit pair: take a=0, N₀=diag(−3,1,2)/l₀, N±=N₀±(5/2l₀)I. N+ is VIII and N− is IX (negative definite). Both have R=−37/(8l₀²), common σ,H, ρ,j and identical instantaneous scalar angular and energy drift. To obtain identical matter data choose σ=0 and e.g. H=c/l₀, Λ=0, so ρ=(11/8)c⁴/(16πG l₀²)>0 and j=0. The Ric_STF difference is (5/l₀)N₀. This geometric difference changes the shear driver for the same π. Thus even the entire instantaneous scalar generator plus the Hamiltonian/Codazzi data can fail to distinguish VIII from IX. Temporal histories need not coincide.

For a trace shift Δ, the change in the entire spatial connection is δΓ_ijk=Δ ε_ijk/2. Its contraction with k twice vanishes; contraction with a transverse screen vector f instead produces δ(D_k f)=(Δ/2)k×f at identical components. Relative to an identified time-Fermi invariant triad and screen gauge, parallel transport of components thus acquires −cΔ(k×f)/2, giving a double component phase for a spin-two coherency quantity for the same rotation (phase sign depends on convention). A local screen-basis gauge may remove a connection rate at a point; observable comparisons need matching source and observer conventions and integrated transport. Scalar streaming equivalence therefore does not establish equality of full polarized RKTE streaming. A time-rotating triad adds a rigid angular rotation, which must be specified or removed before interpreting the component generator.

## 5. Occupancy transported by the scalar generator

For collisionless angular blackbody temperature T and a geometric reference dot T_ref=−H T_ref, take x=T/T_ref−1, with the source-defined reference kept fixed throughout. Liouville gives ∂t x+V·∇_S x=−s(1+x). For F=(4π)⁻¹∫1_{x>0}dΩ, a regular zero contour gives, by differentiating the indicator and integrating its angular transport by parts on the closed sphere,

    dot F=(4π)⁻¹[∫_{x>0} div_S V dΩ −∫δ(x)s dΩ],
    div_S V=3s+2c(a·k).

The divergence follows from Δ_S s=−6s, Δ_S(a·k)=−2(a·k) and the zero divergence of k×∇_S(kᵀN₀k). The δ-integral is equivalently the line integral of s/|∇_S x| on the zero contour. A reference tracking a sky mean would obey a different derivative. Intrinsic angular occupancy uses sphere area, not a distribution on Bianchi model space or photon energy itself.

Exact finite-history test: massless test photons initially isotropic at t₀ on a vacuum axisymmetric Kasner solution with scale factors (u^{2/3},u^{2/3},u^{−1/3}), u=t/t₀>1. Directional Planck temperature follows from conserved covariant spatial momenta. With μ=k_z and T_ref=T₀u^{−1/3},

    1+x=u^{2/3}/sqrt[u²−(u²−1)μ²],
    m=(u²−u^{4/3})/(u²−1),   F=1−sqrt(m).

The caps have |μ|>sqrt(m); V^μ=μ(1−μ²)/t, div V=(1−3μ²)/t, s=(1/3−μ²)/t. Both integrals reduce to −V^μ(sqrt(m))−s(sqrt(m))/∂μx(sqrt(m)) and exactly equal −m'(u)/(2t₀sqrt(m)). At u=3, F=0.235698743207417 and t₀ dot F=−0.0467798283915399. The identity is checked symbolically. At u=1 the entire sphere is the zero set, outside the regularity hypothesis. The background is an exact vacuum solution and the radiation is a test field, without gravitational backreaction. The same exponents and p angular rescaling appear in the recovered historical RKTE Simpson oracle. Its E, P_z and spin moments are distinct from F. No assumption of Planck closure under collisions or general all-type matter evolution enters this witness.

## 6. Validation and provenance

Run `OPENBLAS_NUM_THREADS=1 python check_geometry.py` to reproduce `geometry_checks.json`. SymPy 1.14.0 checked the independent connection contractions in the general diagonal frame, the class-B off-diagonal sign and determinant, every table stratum represented above, the scalar degeneracy, connection shift and exact Kasner derivative. The full-class proof uses proper-rotation equivariance and the Jacobi restriction. The previous RKTE angular projector theorem restricts to an appropriate homogeneous angular connection; finite angular closure does not follow. Current checks are exact SymPy plus a resolved previous-code comparison. They do not certify multi-CAS agreement, full Einstein–Boltzmann evolution, likelihood calibration, measured extragalactic tilt, or novelty.

RKTE source, historical revision domains, geometry sources and primary comparison papers are in SOURCE_REUSE.json. The paired primary papers are Hervik et al. (2007), arXiv:0706.3184, Eqs. (2.17)–(2.20), and Pontzen–Challinor (2007), arXiv:0706.2075, sections on geodesic and polarization propagation. The latter compares near-FRW observational propagation; this note's algebra is a slice calculation without a small-shear expansion. An exact source named BHIF was not identified by that literal string within the specified folders and their archive inventories; no BHIF-specific formula is attributed solely by that label. The canonical RKTE Paper and separately hashed derivation, including its horizontal-lift term, were read directly.
