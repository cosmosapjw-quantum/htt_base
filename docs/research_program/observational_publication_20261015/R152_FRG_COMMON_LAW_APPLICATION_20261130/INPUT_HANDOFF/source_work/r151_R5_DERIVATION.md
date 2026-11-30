# R151 — direct polarized log-temperature moments and spectral reconstruction

## Scope, conventions, and evidence

This is the constructive R4–R5 contribution and one algebra/numerical R6–R7 lane.
It is not the independent final reviewer. Native source inspection used the
preserved `r150_endpoint/sources/src/homogeneous_sky/spectral.rs`: its five carriers
are `B3,B4,M0,M1,M2`; rest-frame collision is one 6 by 6 system with five independent
right-hand sides. No native run was performed in this task. The numerical witnesses
below are explicitly constructed positive measures, not reconstructed native data.

The hierarchy principle is established in the temperature-transform literature
(Stebbins; Pitrou–Stebbins, with the exact primary-source applicability checked by
the separate literature task). The equations here provide a direct derivation and
the precise computational contract for the htt_base application. A novel hierarchy
is not claimed. The prospective new result is what the source-matched Bianchi
application measures with direct higher moments and the real HFI response.

Signature is `(-,+,+,+)`. Photon propagation direction is `e`, outward sky direction
is `n=-e`. Beta is velocity divided by c. SI `h=2 pi hbar`, c, and k_B remain in
`x=h nu/(k_B T_ref)`. Occupation and log-temperature moments are dimensionless.
Native 3 by 3 transverse coherency has trace I; an unpolarized unit-intensity screen
is P/2. On a real orthonormal screen dyad, Stokes are `I=S11+S22`, `Q=S11-S22`,
`U=2 S12`. The signed Q/U carrier is never required to be positive.

The physical model is elastic, frequency-independent Thomson scattering by cold
electrons with the supplied bulk velocity and electron-density history, on the
accepted BASS background trajectory. Thermal Compton redistribution, finite photon-energy recoil in the electron rest
frame, newly coupled chemistry, and feedback from this spectral replay into that
trajectory are outside this calculation.

## 1. Positive-measure definition and the generating object

For each ray let `Q(du)` be a positive-semidefinite coherency-valued measure and
`u=ln(T/T_ref)`, with the cosmological reference already removing the homogeneous
redshift. Define

\[
 H(s)=\int e^{su}Q(du),\qquad M_k=\int u^kQ(du),\quad
 B_3=H(3),\quad B_4=H(4).
\]

Existence of the moments used below is an assumption. For finite positive measures
the trace gives a scalar nonnegative measure; every Stokes linear functional obeys
`|Stokes_A Q| <= tr Q`. B3/B4 are independent exponential moments, not truncated
Taylor sums of the finite M list.

The spectrum at dimensionless frequency x is

\[
 N(x)=\int n_P(xe^{-u})Q(du),\qquad n_P(z)=(e^z-1)^{-1}.
\]

Finite values of M0 through M6 do not uniquely identify N at arbitrary frequency.
Direct moment transport and a finite-order reconstruction are different claims.

## 2. Exact shifts, frames, and the lower-triangular hierarchy

For a log-temperature increment delta and a frequency-independent screen map A,

\[
 H'(s)=e^{s\delta}A H(s)A^T,
 \quad M'_k=A\left[\sum_{j=0}^{k}{k\choose j}
 \delta^{k-j}M_j\right]A^T. \tag{1}
\]

This follows by substituting `u'=u+delta` in the defining integral and expanding the
polynomial. It uses no small-delta approximation. Consequently the order-k moment
depends on orders at most k. Two shifts compose exactly by the binomial identity;
the inverse has `-delta`.

For the native geometric cell, `delta=log_energy+Delta eta` and A is the supplied
screen rotation. This replaces manual degree-two formulas by (1), without placing
a temperature grid between source and observer. In differential form, for a ray
with log-temperature rate r and screen connection Omega,

\[
 {\cal L}M_k=krM_{k-1}+\Omega M_k+M_k\Omega^T+{\cal C}_k,
\]

where the angular characteristic operator is the one used by the accepted native
ray transport. This local expression is a description of the same characteristic
update, not permission to replace the angular streaming algorithm.

For a Lorentz boost into the electron or observer frame,

\[
 D=\gamma(1-\boldsymbol\beta\cdot\boldsymbol e),\quad
 d\Omega'=D^{-2}d\Omega,\quad \delta=\ln D,
\]

and A is the native Lorentz-plus-gauge screen lift J. Thus
`B_p'=D^p J B_p J^T`, and every M uses (1). Returning from the electron frame uses
the inverse screen lift and `delta=-ln D`. The Doppler transformation of each
moment is a polynomial shift; Q and U must undergo the same screen congruence.

In the rest frame the cold Thomson collision operator is linear and independent
of u. Differentiation with respect to s therefore commutes with it. If the native
implicit source solve is `L S_k=b_k`, L is the same 6 by 6 angular/coherency matrix
for every k. Extending its right-hand-side column count from five to nine transports
`B3,B4,M0,...,M6` without new closure at M6. In exact arithmetic the original five
columns are unchanged. This is an exact finite lower-order subsystem of the stated
model, while time integration and angular projection retain their numerical errors.

The native gain normalization is constructed from the B4 mesh and collision
geometry. Its source identity must remain the same; an old B4 source must not be
substituted for a new Mk source. Existing SDIRK2 weights and finite-band angular
projection do not in general preserve realizability of an underlying positive
measure. Adding higher moments does not repair that separate numerical property.

## 3. Exact recentering and the finite spectral series

Choose a scalar center a, normally the intensity-weighted log-temperature
`a=tr(M1)/tr(M0)` for each ray. Define

\[
 C_k(a)=\sum_{j=0}^k{k\choose j}(-a)^{k-j}M_j,
 \qquad x_a=xe^{-a},\qquad D_x=-x\partial_x.
\]

Then

\[
 N_K(x)=\sum_{k=0}^{K}\frac{D_x^k n_P(x_a)}{k!}C_k(a). \tag{2}
\]

The recentering map itself is exact; (2) is a Taylor approximation in the residual
log-temperature `u-a`. Intensity has `tr(C1)=0` at this center, but `C1_Q` and `C1_U`
generally remain nonzero. Deleting all three C1 Stokes components loses polarized
temperature correlations.

Changing reference temperature by `T_ref'=e^r T_ref` gives
`u'=u-r`, `x'=xe^-r`, `a'=a-r`, and leaves `x_a` and all C_k unchanged. Thus the
centered finite-order expression is reference-invariant when the center is
transformed consistently. Changing the expansion center alone at fixed reference
changes a truncated series by higher-order terms; it is not an exact identity.
Instrument background/calibration must continue to use the declared fiducial T_ref.

Raw moments can suffer cancellation when a large common mean is removed from a
tiny physical spread. The numerical implementation must report signed C2/C4/C6
and scaled moment/Gram defects; it must not clip them into a positive distribution.
A center equal to a measured mean is a useful approximation choice, not a proof of
positivity or small truncation error.

## 4. Stable Planck derivatives and background subtraction

For k>=1 the exact Euler/Stirling representation is

\[
 D_x^k n_P(x)=\sum_{j=1}^k(-1)^{k+j}S(k,j)x^j
 \operatorname{Li}_{-j}(e^{-x}),\quad
 \operatorname{Li}_{-j}(q)=\frac{q A_j(q)}{(1-q)^{j+1}}, \tag{3}
\]

with S the Stirling numbers of the second kind and A_j the Eulerian polynomial.
Use `q=exp(-x)` and `1-q=-expm1(-x)`. Near zero, avoid cancellation with

\[
 D_x^k n_P(x)=x^{-1}-\tfrac12\delta_{k0}
 +\sum_{r\ge1}\frac{B_{2r}}{(2r)!}[-(2r-1)]^k x^{2r-1}.
\]

The illustrative checker uses twelve Bernoulli terms at x<0.35. The branch must be
verified against high precision at its boundary. For bandpass integrals the needed
`nu^3 D^k n` tends to zero at nu=0; compute this limit explicitly rather than form
zero times infinity. A native spectrum evaluation at positive frequency need not
accept the singular occupation value at zero.

For a tiny nonzero center a, direct subtraction `n_P(x exp(-a))-n_P(x)` loses
precision. Put `z=x exp(-a)` and `d=-x expm1(-a)=x-z`. Its stable numerator is

\[
 e^{-z}[-\operatorname{expm1}(-d)]\quad(a\ge0),\qquad
 e^{-x}\operatorname{expm1}(d)\quad(a<0),
\]

and the common denominator is `[-expm1(-x)][-expm1(-z)]`. This avoids both close
subtraction and a gratuitous positive exponential overflow. The intensity residual
against the instrument fiducial blackbody is evaluated as

\[
 \Delta N_I=[n_P(x_a)-n_P(x)]+n_P(x_a)(M_{0I}-1)
 +\sum_{k=1}^{K}D_x^k n_P(x_a)C_{kI}/k!.
\]

For Q/U retain `n_P(x_a)M0_Q/U` and all retained moment terms. Gray M0 is physical
input from transport and is not silently normalized away.

## 5. Conditional finite-support Taylor bounds

If Q is positive and `|u-a|<=w`, define
`A_r=integral |u-a|^r tr Q` and
`L_r=sup_{z in [x_a exp(-w),x_a exp(w)]}|D_z^r n_P(z)|`. The integral Taylor
remainder gives, for every I/Q/U component and for the screen spectral norm,

\[
 |R_{K,A}|\le\frac{L_{K+1}}{(K+1)!}A_{K+1}. \tag{4}
\]

Proof: apply the scalar integral remainder to `f(v)=n_P(x_a exp(-v))`, then use
`|tr(sigma_A Q)|<=tr Q` for each Stokes Pauli matrix. This also controls matrix
operator norm by the positive trace measure. No normalization M0=1 is needed.

An explicit conservative envelope is obtained from (3). For `l=x_a exp(-w)` and
`b=x_a exp(w)`,

\[
 L_r\le\sum_{j=1}^{r}S(r,j)b^j\operatorname{Li}_{-j}(e^{-l}). \tag{5}
\]

Here `z^j<=b^j` and the positive polylog sum is decreasing in z. Float64 evaluation
of this analytic upper bound is a numerical bound evaluation; interval rounding
has not been used and must not be described as machine-certified exact arithmetic.

Cauchy–Schwarz gives `A3<=sqrt(tr C2 tr C4)` and
`A5<=sqrt(tr C4 tr C6)`. With the support premise, `A7<=w tr C6`; alternatively
M8 would yield `A7<=sqrt(tr C6 tr C8)`. The first two estimates do not remove the
support premise needed for L_r. Finite M0..M6, or a finite discretized-mixture
support, do not by themselves establish support of the independent native moment
solution. In a calculation without qualified support, retain order2/4/6 differences
as measured truncation sensitivity and leave (4) conditional.

## 6. A support-free second-order bound using existing B3 and new M6

A conservative alternative can avoid a finite-support assumption. For r>=1,

\[
 |zD_z^r n_P(z)|\le C_r,\qquad
 C_r=\sum_{j=1}^{r}S(r,j)\sum_{m=0}^{j-1}
 A(j,m)\left(\frac{j+1}{m+1}\right)^{j+1}e^{m-j}. \tag{6}
\]

To prove this, `1-e^-z>=z/(1+z)` follows from `e^z>=1+z`. In the positive
polylog representation, each term `z^(j+1) exp[-(m+1)z]/(1-e^-z)^(j+1)` is at
most `(1+z)^(j+1) exp[-(m+1)z]`. Its maximum over z>=0 occurs at
`z=(j+1)/(m+1)-1` and equals the term displayed in (6). Summing absolute values
of the Stirling representation proves the claim. The constant is deliberately
conservative, and is an analytic estimate rather than a numerical maximization.

Let `m0=tr M0`, `c6=tr C6(a)`, and `b3a=exp(-3a) tr B3`. The third derivative
along a Taylor interval satisfies `|f'''(t)| <= C3 exp(t)/x_a`; thus

\[
 |R_{2,A}|\le\frac{C_3}{6x_a}
 \sqrt{c_6}\sqrt{m_0+m_0^{1/3}b_{3a}^{2/3}}. \tag{7}
\]

Indeed, with v=u-a, the pointwise remainder is at most
`C3 |v|^3 max(1,exp(v))/(6 x_a)`. Cauchy–Schwarz bounds its integral by
`sqrt(c6) sqrt(integral max(1,exp(v))^2 tr Q)`. Since `max(1,exp(v))^2<=1+exp(2v)`,
Hölder gives `integral exp(2v) tr Q <= m0^(1/3)b3a^(2/3)`.

This is a complete derived inequality, with explicit finite M6/B3 assumptions.
It remains conditional on an actual positive measure matching the inputs. Passing
finitely many moment PSD checks is necessary, not sufficient, for that premise.
Negative native c6 cannot be clipped or inserted into (7); report the diagnostic
and no positive-measure certificate. The bound may be much looser than measured
order differences. No extension to a sharp order-six native error is asserted.

## 7. Actual finite checks

Command: `python3 checks.py` in this task directory. Exit code was zero.

`CHECKS.json` contains the actual source SHA, Python/NumPy/SymPy/mpmath versions,
seed151, the tested domain, all witness results, and the measured runtime. SymPy
proves the derivative-versus-log-temperature identity and the translation group
law for degrees0 through6. A separate Wolfram Language evaluation returned zeros
for the same identities; its preserved tool result contains an undefined-symbol
warning about the global name L despite the concrete output. No CAS4-axis claim
is made. The finite high-precision comparison differentiates directly in log T,
using65decimal digits, across34 positive x values for orders0 through7.

Observed maximum error divided by `max(1,abs(reference))` was
`7.537291928936207e-12`. The five-node positive matrix mixture had maximum absolute
I/Q/U occupation errors `8.421163354421779e-7`, `1.1236211960863329e-10`, and
`5.6251878155499924e-14` at orders2,4,6 over30–857GHz. Its exact discrete support
and trace weights were used in (4); all tested errors lay below the computed bounds.
The support-free order-two bound was also checked on that same witness. These
values validate the finite example and implementation formulas, not a native
cosmological error estimate.

The stable background-difference expression was additionally compared with
65-digit arithmetic for84 combinations: x from1e-6 to80 and shifts
`-0.1,-1e-6,-1e-12,0,1e-12,1e-6,0.1`. Maximum relative error for nonzero references
was `7.944250900640448e-15`; zero shift returned zero. The final execution including
these checks completed with exit0 in3.1003seconds on the recorded environment.

## 8. Immediate implementation obligation

Extend the consumer-owned frozen native source to nine carriers and output their
full signed screen tensors. Run lower-order parity against the unmodified binary
on identical input, plus pure-FLRW and controlled screen/boost witnesses. For the
actual VIh/VIIh jobs compare centered order2/4/6 spectra and source differences
under the same REC baseline, REI intervention, angular/time resolution and HFI
calibration. Report signed moment/Gram defects and the continuum/time/angle
comparators separately. Exact high-order inputs are generated by this new native
pass; the R150 temperature-grid mixture must not be relabeled as those inputs.

## Skill context actually used

- physmath-research-loop1.3.0 `SKILL.md`, `references/THEORY_LOOP.md` R4–R7,
  and `references/POLICY_INTEGRATION.md` read through skills tools.
- mathbox `computation-audit/SKILL.md` read through skills tools.
- Selected boundary: constructive derivation and one finite computation lane;
  no production publication, producer edits, recursive delegation, or new gate.

