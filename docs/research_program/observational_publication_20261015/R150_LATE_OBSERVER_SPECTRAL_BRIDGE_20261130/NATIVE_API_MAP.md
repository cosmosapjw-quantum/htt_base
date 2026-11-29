# R150 native endpoint and spectral consumer interface

Read-only source investigation, 2026-11-30 KST. No producer code, production checkout, native run, or Git ref was changed by this task.

## Executable and source identity

The preserved `homogeneous_sky` executable is
`/home/cosmosapjw/htt-r148-consumer.9b1p9gs0/binaries/homogeneous_sky`, SHA256
`ddc43f13b1576a5939e72ffcc26533d761fa9523948322c33524404305e90667`.
R145 built it from BASS commit `75655a24540323b3668d3c2998d3de440ea37118`,
crate `_rustcore` tree `ff9d52b6bd872780506cc3271b415e563e8bfa62`, the exact
R120 dependency overlay, and REC crate tree `877e918c0b92a9be456c26544bf75682be4879c0`.
Latest observed production tree equivalence is separately checked by root.

Exact retrieved source files, their SHA256, and content are in
`producer_sources.json` and `producer_extra.json`; readable copies are under
`sources/`. These are source evidence, not modifications.

## Why R145–R149 end at z=4

`scripts/r145/common.py` defines `JOIN=log(1601/21)` and `END=log(1601/5)`.
`finite_table` explicitly removes a conditional placeholder after the exact
REI donor's last point. The REI `bass_ionization` report names it
`z_below_low_is_conditional_placeholder`. The z=4 cutoff is a source-coverage
choice, not an intrinsic integration limit. `scripts/r146/native.py:run`
already accepts an optional duration, and BASS CLI accepts any positive finite
duration compatible with the supplied ionization table.

R114's `C1_HARMONIC_LONG_ATLAS.json` already records actual 13-family calculations
to `eta=log(1601)=7.3783837129967145`, using its HYREC reference. It is engine
evidence, not a replay of the R148 REC/REI composition. There are 91 old standard
runs with 1480.47 total wall seconds. R148's VIh/high/1600 runs take approximately
8 seconds in the recorded campaign environment.

The ZERO donor endpoint has `xe_per_H=1.0833943523191649`,
`x_HII=0.99999731709879314`, `x_HeI=7.5811881798393266e-6`,
`x_HeII=0.97420810123745383`, `x_HeIII=0.025784317574366333`.
The denominator is hydrogen count, and `f_He=Yp/[4(1-Yp)]` with Yp=0.2454.
Full H/He ionization therefore gives `1+2 f_He=1.16260270341903`.

## Conditional late-time continuation

An implementable endpoint-preserving sensitivity family is

`S(z; zh,w)=(1+tanh((zh-z)/w))/2`,
`b(z)=[S(z)-S(4)]/[S(0)-S(4)]`,
`xe(z)=xe4+(1+2 f_He-xe4)b(z)` for 0<=z<=4.

Take zh=2.5,3.0,3.5 and w=0.3 as explicit scenario parameters, preserving
the complete original donor through z4. This is a monotone electron-completion
closure (dominated by HeII completion, with the tiny residual H/HeI also
completed), not a newly computed REI low-z history. An exact endpoint bridge
does not prove the derivative continuous at z4. Refine its table knots and
native time steps independently. A source-response perturbation may either
persist into this closure or taper to a common endpoint; those are different
interventions and must be separately named. Avoid silently changing them.

`LOWZ_REFERENCE_WITNESS.json` evaluates the independent FLRW anchor integral
`c sigma_T n_H0 int_0^4 xe(z)(1+z)^2/H(z) dz` with 128-point Gauss–Legendre.
It gives tau=0.0211574050 for the constant endpoint continuation and
0.0227042500 for complete-ionization everywhere, with smooth examples
0.0219633400,0.0221941359,0.0224306730. These are reference-H depths; native
geometry/recoil depths must be read from the actual execution.

## Native spectral moments

`--spectral-moments harmonic --spectral-lmax 12 --spectral-ntheta 15
--spectral-nphi 30` replays each accepted geometry/collision record using
independent B3, B4, M0, M1, M2 screen fields. It uses the accepted background
and material velocity; it does not feed spectral evolution back into them.
`--spectral-moments rays --spectral-ntheta 8 --spectral-nphi 16` is an
independent angular representation with the same accepted schedule.

The centered scalar variable is `u=log(T/T_emit)+eta`. The five matrix fields
are `B_p=int exp(p u) q(du)` for p=3,4 and `M_k=int u^k q(du)` for k=0,1,2.
The initial isotropic screen is `P/2` and has trace one.
`spectral_observer.tsv` contains propagation direction `e_x,e_y,e_z`, angular
weight, b3,b4,m0,mean_log_t,variance,y_m,min_primary_eigenvalue,
min_log_gram_eigenvalue, then six symmetric Cartesian components of each carrier
in order xx,yy,zz,xy,xz,yz. The observer boost is applied in this file.
`spectral_normal.tsv` remains the normal tetrad; `spectral_modes.tsv` is also
normal-frame coefficients, with carrier,spin,ell,m,re,im and spin order 0,+2,-2.
Do not label those native normal coefficients as final host-observer T/E/B.

Scalar diagnostics are `mean=M1/M0`, `variance=M2/M0-mean^2`,
`y_m=[log(B4/M0)-(4/3)log(B3/M0)]/4`. The native absolute necessary-check
tolerance is 1e-9; negativity is retained rather than clipped. Check actual
scale and resolution before interpreting a tiny spectral difference.
Screen4 physical intensity is `exp(-4 eta) B4` in emission normalization.
Observer Doppler D gives Bp -> D^p J Bp J^T, M1 -> J(M1+logD M0)J^T and
M2 -> J(M2+2logD M1+(logD)^2 M0)J^T; angular weight is divided by D^2.

The native `run.txt` includes spectral collision-number and material-energy
defects, class-B number-continuity trapezoid defect, bolometric integral and
screen parity gaps, and spectral wall time. The continuity residual compares
`N_end-N_start` with `int 2 A dot F_N deta`; a varying class-B N is permitted.

## Positive temperature-mixture route

`--temperature-mixture 32 --temperature-log-extent 0.1 --temperature-nmu 4
--temperature-nphi 8` is a reasonable pilot, subject to examining escape/tail
receipts before accepting the selected extent. Extent must satisfy 0<extent<=4,
bins must be even, nrays<=256, and nrays^2*(bins+1)<=20 million. The exact
emission atom is at node zero. Narrow grids need width/extent refinements;
the source does not guarantee a given pilot extent contains every history.

`temperature_nodes.tsv` contains ray,node,log_temperature,weight,q_xx,q_yy,
q_zz,q_xy,q_xz,q_yz. Here log_temperature is UNCENTERED `log(T/T_emit)`.
The scalar weight is trace(q), not an extra factor multiplying q.
`temperature_rays.tsv` has directions, angular weights, reconstructed b3/b4,
and independent spectral-ray reference b3/b4/m0/mean_log_t/variance.

Crucially these temperature files are always in the final HOST material frame,
independent of `--observer-frame`; `temperature_material_beta` records it.
Thus choosing `--observer-frame host` aligns this route with the main output.
The positive nodal method reports escape number/energy, projection-energy and
material-energy defects, stage residual, numerical second-temperature-moment
spread and discarded-tail bounds. A small B3/B4 gap alone is insufficient to
establish frequency-spectrum convergence.

The evolved mixture supplies a direct frequency occupation screen
`F(nu)=sum_j q_j/[exp(h nu/(k_B T_emit exp(logT_j)))-1]`.
For an initially unpolarized pure blackbody the trace is the usual Planck
occupation. Use expm1 and its derivative stably; do not multiply the screen by
its trace twice. Frequency intensities use `2 h nu^3/c^2` times scalar trace.
Linear K_CMB Stokes conversion divides by `dB_nu(T_ref)/dT`, while nonlinear
brightness temperature is its own frequency-dependent inverse-Planck map.
The moment four-root tensor is another representation and requires a spectral
closure before it can equal a thermodynamic-temperature tensor.

## Sky convention

Native screen directions are photon propagation `e`; outward observed direction
is `n=-e`. Let az=(-sinphi,cosphi,0), mer=az cross n. Then intensity is trace(Q),
Stokes Q=mer.Q.mer-az.Q.az and U=2 mer.Q.az. Native bolometric outputs divide
Q,U by 4*angular_mean(I) and use T=I^(1/4)/angular_mean(I^(1/4))-1.
They are dimensionless and have not acquired physical K_CMB simply from adding
the late interval.

## Minimal existing CLI continuation

Reuse the R148 invocation, exact lie file and anchor values, changing only:

1. `--out` to a new R150 attempt directory;
2. `--ionization` to a validated, separately hashed table covering eta0;
3. `--duration 7.3783837129967145`;
4. `--steps 2048` (comparable deta to previous1600), then4096 for convergence;
5. add the spectral or temperature options above.

Keep `--feedback recoil --collision sdirk2 --lie-update congruence`,
`--observer-frame host`, and `--recombination table` for already-composed
REC/REI arms. Do not run matched recombination a second time on REC_full.
Use isolated outputs, OPENBLAS_NUM_THREADS=1,OMP_NUM_THREADS=1,RAYON_NUM_THREADS=2.
The source has no bolometric-route adaptive-step CLI for this path. Uniform
step refinement is currently the supported way to isolate temporal error;
adaptive species grids are a different species-sdirk chemistry route.
