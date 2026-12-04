# Nonisometric coasting VIII/IX backgrounds with identical homogeneous scalar photon propagation

**Verdict.** Both metrics and their proposed total stresses solve all Einstein projections for every \(t\ge t_0\). The total stresses obey strict DEC throughout. Under a common labeling of energy and propagation direction in the oriented, time-Fermi normal frames, the two histories propagate every identically initialized homogeneous collisionless scalar photon distribution identically. A dimensionless four-dimensional curvature invariant separates the spacetimes at every point. Even if an arbitrary normal-frame isotropic source is added, separately collisionless homogeneous massless radiation cannot furnish the required anisotropic stress by itself on either branch.

## Frame and Einstein tensor

Use signature \((-+++)\), \(\Lambda=0\), \(\kappa=8\pi G/c^4\), \(n=c^{-1}\partial_t\), \(A=t/t_0\), \(t_0=\ell_0/(3c)\), and \(D=\operatorname{diag}(-3,1,2)\). For each simply connected Lie group, choose oriented left-invariant fields \(\bar e_i\), orthonormal for \(\bar h\), with \([\bar e_i,\bar e_j]=\epsilon_{ijk}\bar n_k\bar e_k\). The triples \(\ell_0\bar n_i\) are \((-1/2,7/2,9/2)\) and \((-11/2,-3/2,-1/2)\). Jacobi holds and their signatures give VIII and IX respectively. In \(g=-c^2dt^2+A^2\bar h\) use \(e_i=A^{-1}\bar e_i\). Then
\[
 [n,e_i]=-(H/c)e_i,\quad [e_i,e_j]=A^{-1}\epsilon_{ijk}\bar n_ke_k,\quad
 \nabla_n e_i=0,\quad H=1/t,\quad \sigma=0,\quad \dot N=-HN.
\]
This last identity is needed for the mixed spacetime Jacobi identity. The oracle checks every component, including \(n(C_{ij}^k)\).

Spatial Koszul gives \(r_i=\ell_0^2\bar{\mathrm{Ric}}_{ii}=\ell_0^2[\bar n_i^2-(\bar n_j-\bar n_k)^2]/2\) cyclically. The four-frame Koszul formula gives \(\nabla_{e_i}n=(H/c)e_i\) and the temporal part of \(\nabla_{e_i}e_j\) is \((H/c)\delta_{ij}n\). With \(R(X,Y)Z=\nabla_X\nabla_Y Z-\nabla_Y\nabla_X Z-\nabla_{[X,Y]}Z\), contraction gives
\[
 R_{nn}=-3\ddot A/(Ac^2)=0,\quad R_{ni}=0,\quad
 R_{ij}=A^{-2}\bar{\mathrm{Ric}}_{ij}+c^{-2}(\ddot A/A+2H^2)\delta_{ij}.
\]
The second term in \(\ell_0^2A^2R_{ij}\) equals \(18\delta_{ij}\). The four-scalar curvature is \(395/(8\ell_0^2A^2)\). Subtracting half the metric trace gives the Einstein tensor in the table.

| Frame quantity | VIII | IX |
|---|---|---|
| \(r_i\) | \((-3,-51,17)/8\) | \((117,-91,-63)/8\) |
| \(\ell_0^2\bar R\) | \(-37/8\) | \(-37/8\) |
| \(\ell_0^2\bar S_{ii}\), \(\bar S=\bar{\mathrm{Ric}}_{\rm STF}\) | \((7,-29,22)/6\) | \((97,-59,-38)/6\) |
| \(\ell_0^4A^4\,{}^{(3)}R_{ij}{}^{(3)}R^{ij}\) | \(2899/64\) | \(25939/64\) |
| \(\ell_0^2A^2\,{}^{(4)}R_{ii}\) | \((141,93,161)/8\) | \((261,53,81)/8\) |
| \(\ell_0^2A^2G_{nn}\) | \(395/16\) | \(395/16\) |
| \(\ell_0^2A^2G_{ii}\) | \((-113,-209,-73)/16\) | \((127,-289,-233)/16\) |
| \({}^{(4)}R_{\mu\nu}{}^{(4)}R^{\mu\nu}/({}^{(4)}R)^2\) | \(54451/156025\) | \(77491/156025\) |

The final ratio is a distinct constant on each spacetime, ruling out a local isometry even if time slices are relabeled. All mixed and off-diagonal Einstein components vanish. The oracle contracts the complete spacetime curvature from the frame brackets with rational arithmetic. The required source is
\[
 \varepsilon=\frac{395}{16\kappa\ell_0^2A^2},\qquad j=0,\qquad
 p=-\varepsilon/3,\qquad \pi_\pm=\bar S_\pm/(\kappa A^2).
\]
The Hamiltonian constraint gives \(2\kappa\varepsilon=\bar R/A^2+6H^2/c^2\). Codazzi vanishes at \(\sigma=0\). The shear equation requires \(\kappa\pi={}^{(3)}{\rm Ric}_{\rm STF}\). Raychaudhuri gives \(3(\dot H+H^2)=-\kappa c^2(\varepsilon+3p)/2=0\). Energy conservation follows from \(\dot\varepsilon+3H(\varepsilon+p)=0\). Since the normal is geodesic and \(j=0\) throughout, spatial conservation requires \(D_jP^j{}_i=0\). Its isotropic terms have zero spatial gradient and the contracted spatial Bianchi identity gives \(D^j{}^{(3)}R_{ji}=\tfrac12D_i{}^{(3)}R=0\).

In the zero-flux frame strict DEC is \(\varepsilon>\max_i |P_i|\). The minima of \(\kappa\ell_0^2 A^2(\varepsilon-|P_i|)\) are \(93/8\) and \(53/8\). For a positive massive or massless free-particle distribution \(P=\int vv^\mathsf{T}d\mu\) with \(|v|\le1\); its pressure trace is nonnegative. The required trace equals \(-\varepsilon<0\). The construction supplies a conserved phenomenological total stress. A dynamical initial-value law for matter, its stability, and a common microscopic model for the branches require further input.

## Scalar propagation and the anisotropic-stress obstruction

Let \(k\in S^2\) denote the normal observer's future propagation direction and \(E\) the measured energy. For homogeneous massless characteristics in the Fermi frame,
\[
 \dot E=-HE,\qquad \dot k=-c\,k\times N_\pm(t)k .
\]
Equivalently the spatial term is \(-c\Gamma_{ij}{}^\ell k_i k_j\). The difference \(N_+-N_-=5I/(\ell_0A)\) cancels. At \(s=\log A\) the two characteristic equations become
\[
 k'=-\tfrac13 k\times Dk,\qquad E=E_i A_i/A .
\]
The smooth tangent vector field on the compact sphere has a unique complete flow. Energy evolution is invertible at every finite \(A>0\). Thus the complete homogeneous scalar flow and its action on any common initial distribution agree exactly for all \(t\ge t_0\). A blackbody or initially isotropic spectrum is a special case.

A position-dependent distribution also sees \(c\,k^i e_i f\), involving the distinct Lie algebras. For a screen vector \(q\perp k\) the contraction \(\Gamma_{ij}{}^\ell k_iq_j\) changes by \(5(k\times q)/(2\ell_0 A)\). Any polarization comparison must specify screen gauges and source/observer conventions. No equivalence of spatial endpoints, optical Jacobi maps, or polarized observations follows.

The quantity \(I(k)=k^\mathsf{T}Dk\) is conserved since \((Dk)\cdot(k\times Dk)=0\). The sphere velocity is a rotated spherical gradient and preserves \(d\Omega\). For a homogeneous separately collisionless massless distribution with finite energy moment, \(E\propto A^{-1}\) in the bolometric \(E^3dE\) integral gives \(A^4d\mu_t=(\Phi_{t,t_i})_*[A_i^4d\mu_{t_i}]\). Beams obey the same pushforward by linearity. Consequently
\[
 A^4 D:\pi_{\rm rad}=A^4\int I(k)\,d\mu_t(k)=\mathrm{constant}.
\]
The required \(A^4D:\pi_{\rm total}\) is \(-A^2/(\kappa\ell_0^2)\) on VIII and \(-71 A^2/(\kappa\ell_0^2)\) on IX. On any nontrivial expansion interval this rules out sourcing that entire anisotropic-stress projection by homogeneous, separately collisionless massless radiation, even when another sector with \(D:\pi_{\rm other}=0\) supplies arbitrary isotropic pressure and energy. Interacting radiation or a sector with nonzero complementary projection is outside this argument.

A separately conserved isotropic radiation component with \(\varepsilon_r=1/(\kappa\ell_0^2A^4)\) and pressure \(\varepsilon_r/3\) may be present on \(A\ge1\). Its anisotropic stress vanishes. Define \(z=A^{-2}\le1\), \(E_*=\kappa\ell_0^2A^2\varepsilon\), and \(P_{i*}=\kappa\ell_0^2A^2P_i\). After subtraction, the DEC margins obey \(E_*+P_{i*}-4z/3\ge127/24\) and \(E_*-P_{i*}-2z/3\ge193/12\) on both branches. The residual energy is positive, and separate conservation follows by subtraction. The residual material still supplies the full anisotropic projection.

## Numerical control and prior work

Writing \(k=(x,y,z)\) gives \(x'=-yz/3,\ y'=5zx/3,\ z'=-4xy/3\). For \(a^2+b^2=1,\ b^2<4a^2\), an exact solution is \((a\,{\rm dn},\sqrt5 b\,{\rm sn}/2,b\,{\rm cn})\) with argument \(2\sqrt5\,as/3+\phi\) and Jacobi parameter \(m=b^2/(4a^2)\). If \(b^2>4a^2\), \((a\,{\rm cn},\sqrt5 a\,{\rm sn},b\,{\rm dn})\) has argument \(\sqrt5\,bs/3+\phi\) and \(m=4a^2/b^2\). Substitution using the derivatives of sn, cn and dn verifies the three components. At \(b=2a\), \(z=2x\) and \(y'=2(1-y^2)/3\), so \(y=\tanh(2s/3+\phi)\) and \(x=\operatorname{sech}(2s/3+\phi)/\sqrt5\). Each numerical check uses a nonzero phase.

DOP853 integrates each branch's spatial Koszul connection independently in \(A\) at relative tolerances \(10^{-9}\) and \(10^{-12}\). At 389 log-spaced points on \(1\le A\le20\), the maximum fine-grid direction-component discrepancy from the three analytic trajectories is \(1.12\times10^{-13}\), the maximum normalized-energy error is \(8.13\times10^{-13}\), and the two independently integrated branch solutions differ by at most \(8.89\times10^{-16}\). These are sampled numerical errors against exact functions. Exact continuum equivalence rests on the common vector field and existence/uniqueness.

Run check_history.py with Python, SciPy, NumPy and single-threaded BLAS. RESULT.json retains the rational projections, conservation, curvature invariants, DEC margins and numerical residuals. The independent calculation used no separate CAS-axis outputs.

Mimoso and Crawford (1993) treat orthogonal homogeneous shear-free imperfect-fluid models. Coley and McManus (1994, section 4) allow an arbitrary spatial three-metric with zero heat flux. Pailas and Christodoulakis (2019) explicitly include frozen Bianchi VIII and IX geometries with charged matter and electromagnetism. Their matter prescriptions are more specific than an Einstein-inverted DEC stress. Nilsson, Uggla and Wainwright give the general all-type geodesic equations. The candidate result is the explicit nonisometric pair with matched *entire homogeneous scalar propagator for arbitrary initial data*, its energy-condition margins, and the conserved-moment obstruction to a proposed source. External priority, a common material closure and observational equivalence remain unestablished.

[Shear-free models, 1993](https://doi.org/10.1088/0264-9381/10/2/013) · [Shear-free congruences, 1994](https://arxiv.org/abs/gr-qc/9405034) · [Frozen Bianchi geometries, 2019](https://arxiv.org/abs/1903.07473) · [General Bianchi geodesics](https://arxiv.org/abs/gr-qc/9908062)

## Corollary for a nonstationary class-A history

Consider a connected time interval, two class-A histories with identical *entire* homogeneous normal-frame scalar photon generators in one identified time-Fermi, oriented triad, and a positive common scale \(A\) satisfying \(\dot A/A=H\) with a fixed common normalization. Equality of the generator fixes \(H,\sigma,N_0\), so \(N_1-N_2=\delta\tau I\). In a time-Fermi frame the class-A bracket evolution is
\[
 \dot N=-HN+\sigma N+N\sigma .
\]
It follows directly from differentiating the brackets, or from the expansion-normalized equation (16b) of Nilsson, Uggla and Wainwright after restoring the dimensional variables. Subtraction gives \(\dot{\delta\tau}=-H\delta\tau\) and \(2\delta\tau\,\sigma=0\). Thus an offset nonzero at one time is nonzero everywhere on this interval and forces \(\sigma=0\) throughout. Consequently \(N_r=(D+s_rI)/A\) with common constant STF \(D\) and constant \(s_r\). The angular velocity is a time-dependent scalar multiple of \(k\times Dk\) for general \(A\), so \(k^\mathsf{T}Dk\) and the angular area measure remain conserved. The conformal time variable here is proportional to \(\int dt/A\). The logarithmic variable used for the explicit coasting example is unnecessary.

Suppose, in each history, that separately collisionless homogeneous massless radiation carries all of \(D:\pi_{\rm total}\). Any normal-frame isotropic additional matter obeys this condition. Class-A spatial curvature gives \(\kappa\pi_r=[2(D^2)_{\rm STF}+s_rD]/A^2\). The conserved massless moment then requires
\[
 A^4D:\pi_r=\frac{A^2}{\kappa}\left(2\,\mathrm{tr}\,D^3+s_r\,\mathrm{tr}\,D^2\right)=\mathrm{constant}.
\]
If \(A\) takes two distinct values in the interval, its constant coefficient must vanish. For \(D\ne0\) the only possible coefficient is
\[
 s_r=-\frac{2\,\mathrm{tr}\,D^3}{\mathrm{tr}\,D^2}.
\]
This contradicts a nonzero sheet offset between two admissible histories, independently of the other sector's mean pressure and energy. An interval can turn around; monotonicity and \(H\ne0\) at every instant are unnecessary. Nonconstant \(A\) on the connected comparison interval suffices. The condition is necessary and does not construct a kinetic solution at the selected trace. If \(D=0\), the contraction cannot separate the round-IX signed representations or the zero-trace flat case. A constant scale, unspecified rotating frame, interacting radiation, or another anisotropic material projection changes the hypotheses. For the witness, write \(D=D_{\rm dimensionless}/\ell_0\) in this paragraph. Then \(\mathrm{tr}\,D^2=14/\ell_0^2\), \(\mathrm{tr}\,D^3=-18/\ell_0^3\), and the necessary \(s_r=18/(7\ell_0)\) differs from both proposed geometric values. This corollary combines the known bracket, shear and geodesic equations. The checked primary sources do not establish external priority of the combined inverse condition.

## Targeted production comparison

I read the new production coasting_background and characteristic_control and their tests. In the actual remote checkout I evaluated both branches at \(A=1,3.25,20\) under each of \((c,G,\ell_0)=(7,0.033,1.31)\) and \((299792458,6.67430\times10^{-11},8.8\times10^{22})\) in consistent units. For each of the 12 states I compared the normal energy, all pressures, subtracted radiation energy/pressures, spatial Ricci norm squared, and \(D:\pi\) against the exact projections. Maximum absolute discrepancy after restoring the dimensionless factors was \(2.28\times10^{-13}\). The actual coasting_history.py SHA-256 was 947dcc0908291989e14d06885aa74173501226aabe82fe60b7a40002e532a5d1. Its reduced log-time characteristic equation has the correct \(ct_0/\ell_0=1/3\) factor and sign. The independent Koszul/elliptic trajectory comparisons above supply an external numerical reference. This targeted check found no remaining discrepancy in the named history's implementation, physical units or stated source domain.

## Source binding for the final trace-condition API

The subsequently added massless_history_trace API, rotation/scale/domain test and THEORY.md §§6.1–6.2 were inspected against the derivation above. Their SHA-256 identities are c5c15d4ea7efd7b7d239d021b1902460fb1e4d37c9f4b816ca0d3a119e9dbccc (production), f3b9105947450c6f962bcec7eae389ec64c4fe0e00dbc137a8cf68f71cb416e6 (test) and 579e904401903043d4e150a4b02fc7881e3df98e8439fb4e12394d8fece7d9c6 (theory). For \(B=D/\max|D_{ij}|\), the implemented homogeneous formula reduces algebraically to \(-2\,\mathrm{tr}(D^3)/\mathrm{tr}(D^2)\). The test uses a rotated known tensor at three scales and rejects zero, non-STF and complex inputs. The domain restrictions, stress assumption, units and necessary-only interpretation in the new sections are consistent with the proof. The project reports 37 tests plus 28 subtests passing and full-history runner exit 0; this closeout bound the sources without repeating that execution.

One binary64 edge remains in that exact source version. For \(D=5\times10^{307}(\mathbf1\mathbf1^\mathsf{T}-I)\), \(\mathrm{tr}(B^3)=\sum B_{ij}^2=6\) and the correct answer \(-10^{308}\) is representable. The left-to-right final expression multiplies by 6 before dividing by 6, overflowing in the intermediate product. Computing the normalized quotient before multiplying by the scale resolves this specific case. It does not affect the reported physical examples or the verified formula.


## Closure of the operation-order counterexample

The final production file has SHA-256 81c2eb829a2b6fbeffc8fd85c8cc44e991622a5c82626e5555076848f92231c0 and its test has SHA-256 519dd8243164f4e5fc6ee4e07b40537ccfc4a7507ed559a3c4d77ad16dae08fb. Inspection confirms that the normalized quotient is now evaluated before multiplication by the dimensional scale. The added regression requires the finite result −1e308 on the exact off-diagonal 5e307 STF matrix. The project reproduced negative infinity with an overflow warning on the superseded c5c15d4e… version and obtained −1e308 on this final version. Its NUMERIC_ORDER_CLOSEOUT.json records both runs and the preserved superseded source. The final project suite passed 37 tests and 28 subtests, and the full-history runner exited 0. This closes the recorded counterexample and the bounded source review. The two backgrounds and the necessary-only massless-history identification condition retain the domains established above.
