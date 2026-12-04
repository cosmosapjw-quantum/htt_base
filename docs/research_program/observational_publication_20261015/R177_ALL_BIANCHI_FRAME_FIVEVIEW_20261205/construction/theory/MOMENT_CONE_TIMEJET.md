# R177 addendum. Discriminating the scalar-streaming trace ambiguity with a material shear derivative

## Prior result and material assumptions

R70 THEORY.md, P2-T1 already derives the full normal-frame streaming field, E1/E2/B2 sphere decomposition and trace-N invisibility in its angular velocity. P2-T4 already proves the photon flux-pressure cone by reference to R69. R69's scripts/r69/fiveview_response.py, kinetic_flux_stress_gauge, calculates the exact joint radial Minkowski gauge. This addendum uses these results. The new comparison is a fixed shear time derivative, the all-type Einstein shear driver, and the prior kinetic body tested on two previously indistinguishable type VIII/IX scalar-streaming candidates. Identified full characteristic fields, matched triad, and a supplied shear derivative are theoretical inputs; a single measured sky does not provide these by itself.

Let κ=8πG/c⁴, with gravitational length factor κ times energy density, and let ε>0 be the normal energy density of a nonnegative angular radiation energy measure at one event. A scalar distribution may be bolometric or monochromatic, but all three moments must use the same energy weighting. Define flux j in energy-density units (physical energy flow cj), pressure tensor P, and π=P−εI/3 from this radiation. For Einstein source selection below either all material stress is due to massless radiation, or independently identified other material contributions have been subtracted and the radiation-sector energy/flux are specified. An unknown massive fluid, anisotropic nonradiative stress, or unspecified sector decomposition changes the inference.

## Sharp moment condition and minimal beam construction

A nonnegative finite measure dμ on unit propagation directions k obeys ε=∫dμ, j=∫k dμ, P=∫kkᵀdμ. Therefore tr P=ε and M=[[ε,jᵀ],[j,P]]=∫(1,k)(1,k)ᵀdμ is positive semidefinite. Conversely, these two conditions suffice for measures and if r=rank M>0 one may use exactly r≤4 beams.

Indeed write M=BBᵀ, B a real 4×r matrix of full column rank. G=diag(−1,1,1,1) gives tr(BᵀGB)=0. A real symmetric traceless r×r form admits an orthonormal basis on which all diagonal values are zero. If the form vanishes choose any basis. Otherwise its extrema have opposite signs, and continuity along their spanning circle gives a unit vector with zero quadratic value. The restriction to the orthogonal complement remains traceless. Induction completes the basis q_i. Then z_i=Bq_i is nonzero, G-null, z_i0≠0, and M=Σ z_i z_iᵀ. Choose w_i=z_i0²>0 and k_i=z_i,spatial/z_i0, so |k_i|=1 and M=Σ w_i(1,k_i)(1,k_i)ᵀ. Fewer than r beams cannot sum to a matrix of rank r. The proof is a sphere specialization of Sturm–Zhang rank-one decomposition, used for quadratic moment problems by Fialkow and Nie, Prop. 4.1. It proves existence of a nonnegative measure, including singular beams. A truncation of that measure's harmonic series can be negative, and higher moments are generally undetermined. For ε=0 the only admissible moment block is zero.

For ε>0 define f=j/ε and S=π/ε. The congruence by diag(1,sqrt(3)I) normalizes the isotropic block to the identity. Thus the project’s existing radial gauge is

    Q_rad(f,S)=max(0,−λ_min [[0,√3fᵀ],[√3f,3S]]),
    moment realizability ⇔ Q_rad≤1.

The Schur complement I/3+S−ffᵀ≥0 is equivalent, hence 3λ_max(ffᵀ−S)≤1 tests the same boundary. This latter scalar is quadratic in pure flux; for f=(1/3,0,0), S=0 it gives 1/3 while Q_rad=√3/3. Use Q_rad for radial amplitudes. In particular Q_rad=0 characterizes vanishing first two anisotropic moments and does not by itself assert an isotropic distribution.

## Einstein time-jet slice

Denote τ=tr N/3, N₀=N−τI. In class A the instantaneous complete scalar characteristics fix N₀, while the ordinary Gauss/Codazzi conditions can allow two signed values τ=±|τ| at the same normal ε. In an identified time-Fermi triad, a specified shear jet Y=(D_tσ+3Hσ)/c² has units length⁻². The same geometric equation applies to every simply transitive Bianchi type, κπ_total=Y+Ric_STF. For pure massless matter the remaining class-A feasibility family is

    π(τ)=κ⁻¹[Y+2(N₀²)_STF+τN₀],     P(τ)=εI/3+π(τ).
    M(τ)=[[ε,jᵀ],[j,P(τ)]]≥0.

For fixed ε,j,Y,N₀ this matrix is affine in τ. Its feasible set is a closed convex interval, possibly empty or reduced to one point. If N₀≠0 its STF slope has both signs and bounds both ends of any nonempty interval. If N₀=0 the whole line or the empty set is possible before Gauss. Intersect the interval with the signed Gauss roots and Jacobi if needed. The interval statement holds at fixed ε; when Gauss is instead used to vary ε with τ, M(τ) before taking roots need not be affine. With additional known matter use π_radiation=κ⁻¹(Y+Ric_STF)−π_other, j_radiation=j_total−j_other and ε_radiation=ε_total−ε_other. Class B Jacobi already determines τ when the vector a and N₀ have been recovered, but the same body tests kinetic compatibility of its required radiation stress.

## Exact different-type witness

Set D=diag(−3,1,2), N₀=D/l₀, N±=(D±5I/2)/l₀, a=0, l₀>0, Λ=0, σ=0 and H=c/l₀. N+ has type VIII and negative-definite N− has type IX. Both give R=−37/(8l₀²), j=0 and Gauss energy ε=11/(16κl₀²). Select the first derivative D_tσ=−c² Ric_STF(N+) so the + branch has π+=0. It admits a smooth isotropic radiation distribution at this instant. For the alternate branch at that same jet, κπ−=Ric_STF(N−)−Ric_STF(N+)=−5D/l₀² (equivalently −5N₀/l₀). Hence

    κl₀² P−=diag(731,−229,−469)/48,
    Q_rad,+=0,   Q_rad,−=480/11.

For any pre-Gauss trial T=τl₀, κl₀²P(T)=11I/48+(T−5/2)D, so the exact feasible interval is [229/96,371/144]. The roots ±5/2 leave only +5/2. This compatibility test includes all nonnegative angular measures, far beyond the single perfect-fluid radiation ansatz. On the positive branch four equal tetrahedral beams yield the same second moments as the smooth isotropic distribution. The negative branch fails through its two negative pressure eigenvalues. Only the supplied first time derivative and radiation sector have been matched; neither sign selection from a catalog nor full global Einstein–Boltzmann evolution follows. With a different material sector the rejection must be recomputed.

Within the five-view scheme, the branch comparison acts on the signed carrier (j,π,Y,N₀) via the existing physical body and Q_rad. It does not define a sampling law for statistical Π. Neither a second-moment block nor its gauge fixes an occupancy F or its rate: higher angular moments can differ even at the isotropic block. The Kasner solid-angle F and derivative in the companion note instead use the specified full radiation field and its streaming evolution. The three scalar outputs carry distinct source requirements.

## Identity and checks

- htt_base commit bd6c8128ec99418c9cbec91bbe76088a695a3f4b. R70 THEORY.md SHA-256 faa735f97f7a8a590172dc6c26db374ad6a5476ca2eb4859cb72e5c72d542785. The exact kinetic gauge implementation in scripts/r69/fiveview_response.py SHA-256 52d1a0c83399a40b41188e8c5905f5facf8003bfd6121aa0cc82ea5516ca1a1c. The common scientific directory is docs/research_program/observational_publication_20261015/R70_P2_KINETIC_LIE_LOWELL_20261119.
- Primary mathematical comparison: L. Fialkow and J. Nie, Prop. 4.1, after Sturm–Zhang, Corollary 4. https://cs.newpaltz.edu/~fialkowl/files/riesz.pdf
- Symbolic check: OPENBLAS_NUM_THREADS=1 python check_moment_timejet.py. It computes the spatial Ricci for each full N, reconstructs P at the common jet, solves the three pressure inequalities over the full real line, and checks the exact four-beam block and distinct radial/Schur values. Results in moment_timejet_checks.json. This is an independent computational check of the selected time-jet witness, not a replacement for the general measure proof.
