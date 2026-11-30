# R151 R4 — constructive alternatives for spectral observables

This note defines competing implementations for the same cold-Thomson photon problem. Use metric signature \((-+++)\), \(x=h\nu/(k_BT_{\rm ref})\), and a real symmetric transverse coherency measure \(q(u)\succeq0\), with \(u=\ln(T/T_{\rm ref})\). The project carries 3×3 screen tensors with trace equal to its scalar intensity normalization. In a two-dimensional screen basis, use that same trace normalization explicitly.

## A. Transport a finite log-temperature moment jet

Define \(M_k=\int u^kq(u)\,du\), \(k=0,\dots,N\).
If a path step shifts every temperature by \(a\) and maps screen tensors by \(R\), then
\[
 M_k^{+}=R\left[\sum_{j=0}^{k}\binom{k}{j}a^{k-j}M_j^{-}\right]R^T.
\]
This is the direct binomial theorem, hence it needs no temperature remap and is exact for every retained order for that specified shift. It is not a claim that a discretized geodesic or collision solver is exact.

In the local electron frame the cold Thomson operator is linear and frequency independent. Consequently each raw moment has the same collision operator and the free redshift term at order \(k\) only refers to \(M_{k-1}\). Transform incoming moments into the electron frame, apply the angular screen collision map, and transform back. In a non-electron frame, keep the incoming/outgoing Doppler shifts and angular Jacobians; simply applying the unboosted angular kernel is not equivalent.

Choose \(b=\operatorname{tr}M_1/\operatorname{tr}M_0\) and
\[
 C_k=\sum_{j=0}^k\binom{k}{j}(-b)^{k-j}M_j,\qquad
 N^{[N]}(x)=\sum_{k=0}^{N}\frac{C_k}{k!}D^k n_P(xe^{-b}),\quad
 D=-x\partial_x .
\]
Centering removes the arbitrary original temperature reference at fixed retained order, provided the moments and the binomial transform are exact. It does not eliminate real angular and collision errors. Lower-moment closure and finite-frequency reconstruction accuracy are separate: the first follows from the cold operator, the second requires convergence or a separately justified remainder.

An implementation through \(N=4\) or \(6\) can compare order 2/4/6 on actual HFI integrals while retaining \(M_0\) and all signed polarization components. For moment positivity diagnostics, use block Hankel forms \(\sum_{ij}v_i^\dagger M_{i+j}v_j\ge0\) in the declared screen basis; signed defects must be reported, not silently projected away. A truncated derivative expansion need not be a positive spectrum outside its verified frequency range.

## B. Direct frequency evolution

Evolve the coherency occupation \(N_\nu\) on a log-frequency grid, retaining the same ray trajectories, frame transforms and angular collision operator. The physical transport is unchanged; Doppler/redshift interpolation and frequency-boundary conditions become explicit errors. This gives an independent comparator for reconstruction from moments. It needs a grid broad enough to contain all shifted contributing frequencies and an equilibrium-preserving representation. It costs more than A and is best run on selected witnesses.

## C. Improve the positive temperature measure

Use positive mass elements or quadrature in log-temperature space with exact characteristic shifts, adapting/compressing only under measured moment-error tolerances. A finite representation gives an exact spectrum of its represented measure. Maintaining positivity while conserving selected moments is useful, but a coarse remap can introduce artificial variance. Refining the bin count is not enough unless the variance, higher moments and measured bandpass outputs converge on the physical scale of interest.

The R150 discrepancy motivates comparing this route with A, not interpreting the current bin variance as physical. Matching only \(B_3\) and \(B_4\) does not fix \(M_2\) or the spectrum: exponential moments and log moments are different functionals.

## D. Thermal frequency basis / orthogonal polynomials

The 2026 frequency-hierarchy and orthogonal-polynomial methods are published alternatives once electron thermal redistribution or more general distortions are included. They provide useful benchmark spectra and equilibrium conditions. Importing their coefficients does not supply missing finite-tilt transport or an electron temperature history. Their physical regime differs from the cold project experiment, so a change to this route is a new declared model, not a numerical repair of the same one.

## Representative construction actually checked

For an equally weighted two-temperature unpolarized measure at \(u=\pm a\), its scalar moments are \(M_0=1,M_1=M_3=0,M_2=a^2,M_4=a^4\), and
\[
 N(x)=\tfrac12[n_P(xe^{-a})+n_P(xe^{a})],\qquad B_p=\cosh(pa).
\]
Thus
\[
 y_{\log}=\tfrac14\log\cosh(4a)-\tfrac13\log\cosh(3a)
 =\tfrac12a^2-\tfrac{37}{12}a^4+O(a^6).
\]
At \(a=0.01\), a 70-digit mpmath evaluation gives
\(y_{\log}=4.996918401265018\times10^{-5}\), while \(M_2/2=5\times10^{-5}\).
On \(x=0.5,1,2,4,6,10\), the maximum absolute occupation error of the order-2 expansion is \(8.4510051364\times10^{-10}\), and of the order-4 expansion is \(9.9244067133\times10^{-15}\).
These six finite tests and their exact inputs are in R4_REPRESENTATIVE_CHECK.json; the script reproduces them. They verify neither a universal fourth-order bound nor a native Bianchi trajectory.

## Recommendation

Choose A as the primary computational route if the existing native geometry/ray replay exposes the needed transport operators. Use B or C on a small independent set to assess reconstruction. The present literature does not justify calling the generic moment hierarchy new; the measured Bianchi source/observer/channel application is the scientific target.

