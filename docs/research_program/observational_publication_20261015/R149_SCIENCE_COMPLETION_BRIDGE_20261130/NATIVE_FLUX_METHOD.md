# R149 finite native Codazzi diagnostic

## Definitions and domain

The input contains the 63 frozen R120 chart points and the initial-data reference
fields from 40 actual R148 native runs covering 12 distinct geometries. The latter
are replay references, not newly executed evolutions. Each point supplies the
symmetric structure tensor N, class-B vector A and trace-free shear S. All are
Hubble normalized as in the native input contract. With physical H in inverse
seconds, N=c n/H, A=c a/H and S=sigma/H. Define

    K = [tr(N^2) - (tr N)^2/2]/6 + A.A,
    Omega_E = 1 - tr(S^2)/6 - K - Omega_Lambda,
    F = 3 S A + ax(N S),
    f = F/(3 Omega_E).

Here ax(X)=(X23-X32,X31-X13,X12-X21), Omega_E=8 pi G E/(3 c^2 H^2),
and f is physical normal-frame energy flux divided by c E. The admissible domain
requires N A=0, Omega_E>0 and |f|<1. The metric signature is (-,+,+,+).

## Independent momentum-constraint calculation

For [e_i,e_j]=C^k_ij e_k, use

    C^k_ij = epsilon_ijm N_mk + A_i delta_jk - A_j delta_ik,
    Gamma[k,j,i] = (-C[i,j,k]+C[j,k,i]+C[k,i,j])/2.

The homogeneous derivative of the covariant tensor gives

    (div S)_i = -sum_jk [Gamma[k,i,j] S_kj + Gamma[k,j,j] S_ik].

The new analysis computes this connection contraction independently from the
compact axial formula and checks div S+F=0 at every frozen point. The maximum
relative residual over the 63 points is 7.979550582550489e-17. The reconstructed
K, Omega_E, f and Jacobi norm agree with all 40 R148 initial-data records with
zero floating-point difference. The recorded maximum native Codazzi residual,
7.557658219363341e-11, remains an inherited evolution diagnostic; the new
calculation does not relabel it as an independently rerun evolution.

## Rank and the exceptional stratum

An explicit Frobenius-orthonormal STF basis defines the 3 by 5 linear map
M(N,A):s5 -> F. Its SVD returns the attainable flux subspace, every left-null
direction, and the minimum shear norm for a supplied normalized flux. Singular
values and subspaces are attached to each exact (N,A) point, not a whole Bianchi
class. The isotropic N of the R120 IX representative gives rank zero; the
triaxial IX representative in the older R108 atlas need not have that rank.

For N=diag(0,k,-k), A=(k/3,0,0),

    F1=k S11+2k S23,
    F2=k(S12-S13),
    F3=-k(S12-S13).

Therefore F2+F3=0 and the exceptional left-null direction is (0,1,1)/sqrt(2).
The finite numerical map has rank two at both frozen VI* representatives. The
test suite also verifies a rank-three triaxial IX point, so a zero-rank
isotropic representative cannot silently become a generic family assertion.

## Exact local derivative

The four coordinates are log k, log A, u and log shear. For a variation,

    dK = [2 N:dN - tr(N)tr(dN)]/6 + 2 A.dA,
    dOmega_E = -S:dS/3 - dK,
    dF = 3 dS A + 3 S dA + ax(dN S + N dS),
    df = dF/(3 Omega_E) - f dOmega_E/Omega_E.

The final denominator term is retained; freezing Omega_E would change the
finite constrained tangent. The native chart has dN=N for log k, dA=A for log A,
dN=diag(0,N22,-N33) for u, and dS=S for log shear. Independent centered
differences using the existing width 0.04 and 0.02 points give error ratios
4.0002400 to 4.0002419 on all eight VIh/VIIh columns, as expected for these
smooth centered stencils. This concerns the initial-data derivative, not the
time order of the radiation solver.

## Tests and interpretation

Four tests passed: independent connection/sign and proper-rotation covariance,
exceptional blind directions with isotropic/triaxial IX counterexamples,
analytic tangents including the Gauss denominator, and inadmissible Jacobi or
energy data. The actual 63-point replay also executed successfully.

These results supply a concrete deterministic continuation of SQ-LIE-FLUX and
PHY-05. A measured physical flux test still needs independent shear, covariance,
matter/observer-frame modeling and the group-to-sky orientation. Rank-zero total
flux does not force every species velocity or every observer boost to vanish.
No original observational gate or physical source-closure requirement is
removed by this finite calculation.
