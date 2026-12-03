# R4–R7 statistical construction and audit: fixed covariance envelopes, finite simulation calibration, and paired blocks

Date: 2026-12-03. Scope: statistical theory and synthetic numerical checks for signed CF4/map comparisons and same-source radio closure. No GR/BASS manuscript is included. This is an intermediate technical handoff, not an assertion of calibrated significance for the actual catalogs.

**Primary application verdict: conditional on named inputs.** A fixed Gaussian covariance-family experiment has a uniformly valid conservative test. Empirical working covariance matrices alone do not establish that experiment. The required remaining input is a justified sampling model or a confidence set covering the actual covariance, including shared calibration and selection effects.

Evidence: the probability inequalities and radio algebra below are **derived**; the existing covariance-envelope construction is **literature-supported**, with no novelty claim; the stated small numerical checks are **numerically checked**; local code tests are **implementation-verified within their scope**. The real-data R161 adapter import remains **not run locally**, because that implementation is remote. I independently derived the statistics before seeing the R161 implementation; I subsequently authored the local module, so its local tests are self-review, not an independent production-code review.

## 1. Experiment and normalized claim

Let the fixed, unselected vector be

\[
D=\widehat\theta_1-\widehat\theta_2\in\mathbb R^p,\qquad E_0D=0.
\]

The two estimates must target the same signed output coordinates with the same normalization. Suppose their population marginal covariances are fixed known SPD matrices \(C_1,C_2\), and their joint error is Gaussian. Write

\[
X=C_1^{1/2}KC_2^{1/2},\quad \|K\|_2\le\rho,\quad 0\le\rho\le1,
\]

\[
S(K)=C_1+C_2-X-X^T.
\]

The joint covariance is PSD exactly when \(\|K\|_2\le1\). The stricter cap is equivalent to \(X^TC_1^{-1}X\preceq\rho^2C_2\). This is the same bounded-correlation condition as Hanebeck–Horn (2003), Eq. (2). Their one-parameter covariance bounds and modified Mahalanobis distance are the prior construction reused here. [S1]

For \(\rho<1\),

\[
(1-\rho)(C_1+C_2)\preceq S(K)\preceq(1+\rho)(C_1+C_2),
\]

so every difference covariance is SPD. For \(\rho=1\), some members may be singular. The scalar-envelope test below remains valid even then, using Gaussian quadratic domination rather than an unqualified inverse of a singular covariance.

The tested \(p\) is the dimension/rank of the prespecified contrast experiment. It is not the number of catalog objects. One cannot automatically subtract the number of upstream fitted parameters from \(p\): their sampling uncertainty may already be represented in the covariance of the parameter estimates. If there is an exact fixed linear residual projection, its rank and its actual covariance determine the appropriate reduced-dimensional test.

## 2. Sharp fixed-direction variance and the existing scalar envelope

For a nonzero fixed vector \(w\), put

\[
a=w^TC_1w,\qquad b=w^TC_2w.
\]

Cauchy–Schwarz and the spectral cap give

\[
|w^TXw|\le\rho\sqrt{ab},
\]

hence the sharp interval

\[
v_-(w)=a+b-2\rho\sqrt{ab}\le w^TS(K)w\le
v_+(w)=a+b+2\rho\sqrt{ab}.
\]

Both endpoints are attained: with \(u=C_1^{1/2}w/\sqrt a\), \(v=C_2^{1/2}w/\sqrt b\), choose \(K=+\rho uv^T\) for the minimum difference variance and \(K=-\rho uv^T\) for the maximum. The sign matters: positive cross correlation reduces variance of a difference.

For any \(t>0\), Young's inequality gives

\[
2\sqrt{ab}\le ta+b/t,
\]

so every admissible \(S\) is bounded by

\[
H(t)=(1+\rho t)C_1+(1+\rho/t)C_2.
\]

Consequently

\[
q_t(d)=d^TH(t)^{-1}d\le d^TS^{-1}d.
\]

The boundary scaling relation is \((k_1-1)(k_2-1)=\rho^2\), with \(k_1=1+\rho t\), \(k_2=1+\rho/t\). To map to Hanebeck–Horn notation, take

\[
\eta=\tfrac12(k_1^{-1}+k_2^{-1}),\qquad
\kappa=\tfrac12(k_2^{-1}-k_1^{-1}).
\]

This gives \(k_1=(\eta-\kappa)^{-1}\), \(k_2=(\eta+\kappa)^{-1}\). Their covariance family and this family coincide. [S1]

### Attainment and reusable computation

For \(\rho>0\) and \(d\ne0\), \(q_t\) is continuous, positive somewhere, and tends to zero as \(t\to0\) or \(t\to\infty\). At an interior maximum let

\[
w=H(t)^{-1}d,\quad a=w^TC_1w,\quad b=w^TC_2w.
\]

Differentiation yields

\[
\frac{dq_t}{dt}=-\rho(a-b/t^2),
\]

so \(t^2=b/a\). Define

\[
X_*=-\rho\frac{(C_1w)(C_2w)^T}{\sqrt{ab}}.
\]

Its whitened cross block has norm \(\rho\), and direct multiplication gives

\[
S_*w=(1+\rho t)C_1w+(1+\rho/t)C_2w=d.
\]

Therefore

\[
Q_{\min}(d):=\min_{\|K\|\le\rho}d^TS(K)^{-1}d
=\max_{t>0}q_t(d),
\]

with the conventional extended quadratic at singular covariance members. The minimizing witness above is nonsingular even at \(\rho=1\): equality in the zero-variance condition would require simultaneously \(C_1^{1/2}z\parallel C_1^{1/2}w\) and \(C_2^{1/2}z\parallel-C_2^{1/2}w\), impossible for nonzero \(z\).

For the generalized eigensystem \(V^TC_1V=I\), \(V^TC_2V=\operatorname{diag}(\lambda_j)\), put \(z=V^Td\). Then

\[
q_t=\sum_j\frac{z_j^2}{h_j(t)},\quad
h_j(t)=1+\rho t+\lambda_j(1+\rho/t).
\]

The root is bracketed by \(\sqrt{\lambda_{\min}}\) and \(\sqrt{\lambda_{\max}}\). Its sign is obtained from

\[
g(t)=\sum_j\frac{z_j^2(t^2-\lambda_j)}{h_j(t)^2}.
\]

Bisection is justified by uniqueness. Every stationary point yields the stationarity condition for minimizing

\[
g_0(w)-2d^Tw,\quad
g_0(w)=a+b+2\rho\sqrt{ab}
=(1-\rho)(a+b)+\rho(\|C_1^{1/2}w\|+\|C_2^{1/2}w\|)^2.
\]

This function is strictly convex for SPD marginals, including \(\rho=1\), so its minimizing \(w\), and thus \(t\), are unique for \(d\ne0\). At \(\rho=0\), use \(d^T(C_1+C_2)^{-1}d\) directly.

**Numerical calibration rule.** Any \(q_t\) is a lower bound on \(Q_{\min}\), even before optimization converges. A value obtained from an arbitrary feasible \(S\) is an upper bound on \(Q_{\min}\) and does not provide the same safe calibration. The local real-data adapter reuses the R161 direction, constructs a scalar \(t\), and evaluates the lower envelope. It uses the variational form \(2d^Tu-u^THu\), which is below \(d^TH^{-1}d\) for any approximate solve \(u\). Ordinary floating-point roundoff has been checked numerically; interval certification is not claimed.

## 3. Uniform conservative Gaussian tests

### Joint envelope test

Under the fixed experiment in Section 1, for every admissible true \(S_0\),

\[
p_{\rm env}(d)=\overline F_{\chi_p^2}(Q_{\min}(d))
\]

is super-uniform:

\[
\sup_{S_0}P_{0,S_0}\{p_{\rm env}(D)\le\alpha\}\le\alpha.
\]

For SPD \(S_0\), the proof is the pointwise inequality

\[
Q_{\min}(D)\le D^TS_0^{-1}D\sim\chi_p^2.
\]

For a possibly singular \(S_0\), write \(D=LZ_r\), where \(LL^T=S_0\), \(r=\operatorname{rank}S_0\), and \(Z_r\sim N_r(0,I)\). Because \(H(t)\succeq LL^T\),

\[
L^TH(t)^{-1}L\preceq I_r,
\]

and therefore \(\sup_tq_t(D)\le\|Z_r\|^2\). The \(\chi_p^2\) threshold is conservative because \(r\le p\).

The data dependence of the nuisance minimizer is explicitly included in this proof. It does not invalidate the conservative envelope. This is different from treating \(Q_{\min}\) as exactly \(\chi_p^2\), or treating the selected covariance as a population estimate. With proportional marginals \(C_2=cC_1\), a single largest covariance exists,

\[
S_{\max}=(1+c+2\rho\sqrt c)C_1,
\]

and the test is exact at \(K=-\rho I\). For general marginals its actual null distribution can be strictly more conservative. The supremum of the pointwise Mahalanobis p-values need not equal the exact least-favorable tail probability of the new statistic \(Q_{\min}(D)\).

### Fixed-direction test

For \(w\) chosen independently of the complete tested vector,

\[
p_w=2\overline\Phi\left(\frac{|w^Td|}{\sqrt{v_+(w)}}\right)
\]

is uniformly valid and sharp for that direction, since \(w^TD\) is Gaussian with variance at most \(v_+(w)\). A two-sided \(1-\alpha\) interval for a nonzero directional mean is

\[
w^Td\pm z_{1-\alpha/2}\sqrt{v_+(w)}.
\]

A finite family of fixed directions can use Bonferroni/Holm without knowing their cross dependence. A jointly calibrated max statistic can improve power if its joint null experiment is justified.

### Direction-selection counterexample and honest prediction

If \(D\sim N_p(0,I)\) and \(w=D/\|D\|\), then \((w^TD)^2=\|D\|^2\sim\chi_p^2\). Applying a 1-df cutoff after this selection is invalid. For \(p=20\), a nominal 5% 1-df test rejects with probability **0.9999666906858335**.

Choosing \(w\) on CF4 and then testing \(D=\mathrm{CF4}-\mathrm{map}\) still reuses the CF4 noise, even if the two catalogs were independent. A direction-training experiment must be independent of the entire tested residual. Spatially disjoint subsets alone do not supply that independence when they share long modes or calibrations.

For jointly Gaussian training \(U\) and test \(V\), with covariance blocks \(A=\operatorname{Cov}U\), \(B=\operatorname{Cov}(V,U)\), \(C=\operatorname{Cov}V\), valid conditioning uses

\[
V\mid U=u\sim N(BA^{-1}u,\ C-BA^{-1}B^T)
\]

under a zero-mean null. A training-dependent direction can be applied to the conditional residual \(V-BA^{-1}U\) with its conditional covariance. Unknown \(B\) creates uncertainty in both conditional mean and covariance; setting \(B=0\) is an independence assumption, not a consequence of sample labels.

A fixed linear forward prediction is also directly usable. If \(Y_i=H_i\theta+\epsilon_i\), \(\widehat\theta=L Y_1\), and \(LH_1=I\), let \(G=H_2L\). Then

\[
R=Y_2-GY_1,\quad
\operatorname{Cov}R=C_2+GC_1G^T-GX-X^TG^T.
\]

Apply the same variance envelope to this covariance using \(a=w^TGC_1G^Tw\), \(b=w^TC_2w\). A fitted nonlinear transfer or a transfer selected using the tested residual needs a corresponding full fitting/selection null experiment.

## 4. Why profiled Gaussian likelihood needs its own calibration

Retaining the determinant in a Gaussian likelihood is statistically necessary for likelihood comparison but does not make a naive chi-square reference valid. With an unrestricted mean alternative and the same covariance family, the generalized likelihood-ratio statistic is

\[
T_{\rm LR}(d)=\min_S\{d^TS^{-1}d+\log\det S\}-\min_S\log\det S.
\]

Only determinant ratios are meaningful; the dimensionful determinant constants cancel in this expression. There is generally no pointwise inequality \(T_{\rm LR}\le D^TS_0^{-1}D\).

A scalar counterexample is already within the present family: \(C_1=C_2=1\), \(\rho=0.6\), so the difference variance is \(s\in[0.8,3.2]\). Writing \(u=d^2\),

\[
T_{\rm LR}=
\begin{cases}
u/0.8,&u<0.8,\\
1+\log(u/0.8),&0.8\le u\le3.2,\\
u/3.2+\log4,&u>3.2.
\end{cases}
\]

At true variance 3.2 and a \(\chi_1^2\) 95th-percentile cutoff, its rejection probability is **0.1171388994969429**, not 0.05.

A generic conservative repair for \(\rho<1\) is available: if

\[
\Delta=\max_S\log\det S-\min_S\log\det S,
\]

then \(T_{\rm LR}\le Q_{S_0}+\Delta\). Hence \(\overline F_{\chi_p^2}(\max\{0,T_{\rm LR}-\Delta\})\) is conservative. It is often weak. A more powerful likelihood-ratio calibration requires the supremum of its null tail over the admissible covariance family. Simulating only at the covariance fitted to the observed vector does not establish this supremum, and an uncertified finite covariance grid does not cover a continuous family.

## 5. Estimated covariances: exact F correction and a coverage-set route

Suppose

\[
D\sim N_p(0,\Sigma),\quad \nu\widehat\Sigma\sim W_p(\Sigma,\nu),
\]

independently, with \(\nu\ge p\). Then

\[
\frac{\nu-p+1}{\nu p}D^T\widehat\Sigma^{-1}D
\sim F_{p,\nu-p+1}.
\]

One derivation whitens to \(\Sigma=I\), separates the independent Gaussian radius \(R^2\sim\chi_p^2\), rotates its direction to the first coordinate, and uses the Wishart Schur complement \(1/(W^{-1})_{11}\sim\chi^2_{\nu-p+1}\). This gives \(D^T\widehat\Sigma^{-1}D=\nu R^2/U\) with independent \(U\sim\chi^2_{\nu-p+1}\), proving the stated F law. Sellentin–Heavens (2016), Eq. (19), uses the same normalization. [S2]

For a covariance estimated from \(N\) independent Gaussian mock vectors after subtracting their sample mean, \(\nu=N-1\). If the test residual also subtracts that independent mock mean, then

\[
\operatorname{Cov}(D-\overline D_{\rm mock})=(1+1/N)\Sigma.
\]

Divide its quadratic by \(1+1/N\) before applying the F factor. Gaussian sample-mean/sample-covariance independence is required. If the mock mean is estimated from an independent ensemble of size \(M\), use \(1+1/M\) instead, subject to the same covariance target.

The familiar one-sample Hotelling statistic \(N(\overline Y-\mu_0)^T\widehat\Sigma^{-1}(\overline Y-\mu_0)\) follows the same law with \(\nu=N-1\). These are unconditional repeated-experiment statements over both target data and covariance estimation.

The Hartlap factor \((\nu-p-1)/\nu\), for \(\nu>p+1\), corrects the mean of the precision estimator. It does not change this F-distributed statistic into a chi-square random variable. [S3] At \(p=20,\nu=30\), applying a chi-square 5% cutoff to the Hartlap-scaled quadratic has true size **0.1332735708982483**.

There is no automatic exact F law for a sum of separately estimated heterogeneous covariances, estimated cross blocks, a spatial block covariance, shrinkage covariance, or arbitrarily many bootstrap resamples from one catalog. Their underlying sampling laws need to be established separately. The number of bootstrap replicates reduces simulation noise; it does not create independent skies or the corresponding Wishart degrees of freedom.

Even scalar independent covariance estimation can invalidate a naive chi-square reference: with \(D\sim N(0,1)\) and \(\widehat\sigma^2\sim\chi_2^2/2\), \(D^2/\widehat\sigma^2\sim F_{1,2}\). A nominal 5% chi-square cutoff then rejects with probability **0.1890624114684614**.

### Covariance confidence sets

If a random covariance set \(\mathcal C_\gamma\) satisfies

\[
P_{S_0}(S_0\in\mathcal C_\gamma)\ge1-\gamma,
\]

define

\[
p_{\rm cs}=\min\{1,\gamma+\sup_{S\in\mathcal C_\gamma}p_S(D)\}.
\]

This is valid even if the confidence set and \(D\) are dependent. For \(\alpha\ge\gamma\), the rejection event, restricted to covariance-set coverage, implies \(p_{S_0}(D)\le\alpha-\gamma\); add the at-most-\(\gamma\) noncoverage probability. This is the Berger–Boos nuisance-confidence-set construction specialized to covariance. [S4]

A practical fixed-direction version needs only variance bounds. If \(\nu_i\widehat v_i/v_i\sim\chi^2_{\nu_i}\), set

\[
v_i^U=\nu_i\widehat v_i/\chi^2_{\nu_i,\gamma_i},\qquad
V^U=v_1^U+v_2^U+2\rho\sqrt{v_1^Uv_2^U}.
\]

Then

\[
\min\{1,\gamma_1+\gamma_2+2\overline\Phi(|w^TD|/\sqrt{V^U})\}
\]

is conservative. This only requires the two claimed one-sided coverage statements and the cross cap; it does not require independent variance estimates. The direction still must satisfy its prespecification/independence contract. A matrix confidence bound covering all directions can instead support subsequent direction selection, with the joint \(p\)-dimensional calibration.

## 6. Paired heterogeneous spatial influence and multiplier covariance

Let each catalog estimator solve weighted estimating equations. If

\[
J_A=-\sum_i a_i\partial_\beta\psi_{Ai},\qquad
h_{Ai}=J_A^{-1}a_i\psi_{Ai},
\]

then \(\widehat\beta_A-\beta_A\approx\sum_i h_{Ai}\). Include the Jacobian to the final shared coordinates in each influence. This normalization matters: rows in the implementation are contributions to the estimator, not unnormalized scores.

Construct a common collection of source/host/spatial blocks \(g=1,\ldots,G\) over the union of both catalogs, and set

\[
H_{Ag}=\sum_{i\in A\cap g}h_{Ai},\qquad H_{Bg}=\sum_{i\in B\cap g}h_{Bi}.
\]

A block absent from one catalog contributes a zero vector there. With centered block contributions and **the same multiplier** \(\xi_g\) for both catalogs,

\[
\Delta_A^*=\sqrt{c_G}\sum_g\xi_g\widetilde H_{Ag},\qquad
\Delta_B^*=\sqrt{c_G}\sum_g\xi_g\widetilde H_{Bg},
\]

the exact conditional multiplier covariance is

\[
\widehat C_A=c_G\sum_g\widetilde H_{Ag}\widetilde H_{Ag}^T,
\quad
\widehat C_B=c_G\sum_g\widetilde H_{Bg}\widetilde H_{Bg}^T,
\quad
\widehat X=c_G\sum_g\widetilde H_{Ag}\widetilde H_{Bg}^T.
\]

Consequently

\[
\widehat S=c_G\sum_g(\widetilde H_{Ag}-\widetilde H_{Bg})
(\widetilde H_{Ag}-\widetilde H_{Bg})^T.
\]

The joint covariance is PSD by construction. \(c_G=G/(G-1)\) is the usual equal-block sample correction; it is not an exact finite-block correction for arbitrary heterogeneity. Independent multipliers for A and B produce \(\widehat X=0\) by construction and therefore discard the desired shared dependence.

A spatially correlated multiplier vector with PSD correlation kernel \(R\) generalizes this to \(\widehat X=H_A^TRH_B\). Constructing the same multiplier field on common coordinates is essential. Spatial dependent wild bootstrap theory supplies asymptotic validity under explicit restrictions on dependence, moments, kernel/bandwidth, and estimator linearization; it does not identify unrestricted dependence from one sky. Conley et al. (2023) treat heterogeneous spatial dependence under a linear-array model and connect the multiplier covariance to spatial HAC estimation. [S5]

**What the data must supply.** Catalog-specific influence rows require the actual fit, residuals, weights, masks, nuisance response, and duplicate/shared-source mapping. Summary \((d,C_1,C_2)\) and positions alone cannot recover these rows or identify \(X\). Under suitable replication/ergodic assumptions, paired blocks estimate covariance of fluctuations on scales represented by the blocks. Arbitrary long-wavelength/common calibration covariance is not identified by increasing the number of resamples.

For a shared random calibration vector \(\zeta\), include

\[
\delta\beta_A=D_A\zeta,\quad\delta\beta_B=D_B\zeta,\quad
X_{\rm cal}=D_A\operatorname{Cov}(\zeta)D_B^T.
\]

A single common calibration draw must be shared by both catalogs and all blocks in each replicate. Its covariance needs external information or genuine calibration replication. If calibration is a fixed unknown bias rather than a random effect, it belongs in the mean model; turning it into a variance requires an additional model assumption.

For block consistency, the needed conditions include many informative blocks, no dominant block, finite moments, a valid influence expansion, and controlled inter-block dependence. In a spatial increasing-domain design, block scale must grow enough to capture dependence while remaining small compared with the survey domain. Fixed-domain infill does not by itself replicate the largest physical modes.

## 7. Same-source radio spectral closure and simultaneous dipole inference

Let \(\ell_j=\log S_j\), \(x_j=\log\nu_j\), and use the signed convention \(S_\nu\propto\nu^\alpha\). With

\[
r=\frac{x_M-x_N}{x_H-x_L},\qquad
y=\ell_M-\ell_N-r(\ell_H-\ell_L),
\]

the coefficient vector is \(c=(1,-1,-r,r)^T\) in order \((M,N,H,L)\). It satisfies \(c^T1=c^Tx=0\), so a same-source exact power law \(\ell=a+\alpha x\) gives \(y=0\) for every amplitude and spectral index. Pure shifts in the spectral-index population therefore cancel in the noiseless power-law experiment.

With curvature and log calibration,

\[
\ell_j=a+\alpha x_j+\tfrac12\kappa x_j^2+b_j,
\]

one obtains the exact quadratic expansion

\[
y=\frac\kappa2(x_M-x_N)
[(x_M+x_N)-(x_H+x_L)]
+b_M-b_N-r(b_H-b_L).
\]

The measurement variance is \(c^TV_{\ell}c\), including correlations when slope and flux ratio share measurements. If labels refer to the same underlying measurement, combine their coefficients first. A low-S/N nonlinear log-flux transformation, nondetections, or truncation needs the corresponding measurement/selection model rather than only first-order error propagation.

Compact one-to-one matches make the closure interpretable as a source-level observable and reduce resolution/blending contamination. They do not by themselves separate directional calibration from curvature mixtures, flux-error selection, variability between observing epochs, residual resolution differences, or incorrect associations. Flux cuts can correlate measurement errors with selection even if the underlying spectrum is a power law. A closure dipole thus tests a specified conditional population/measurement null; attributing it to a physical cosmological dipole requires the competing contributions to be modeled or constrained.

For fixed catalog variants \(v\), fit

\[
y_{iv}=m_v+b_v^T\widehat n_i+\text{prespecified controls}+\epsilon_{iv}.
\]

Use shared source/spatial clusters, fit the restricted null \(b_v=0\), and generate null residual wild multipliers shared across every variant and every duplicate-source representation. Refit and studentize each replicate. For example,

\[
Q_v=\widehat b_v^T\widehat V_v^{-1}\widehat b_v,\quad
T_{\max}=\max_v Q_v.
\]

Calibrate the maximum using the corresponding joint bootstrap maximum. This addresses the prespecified family of variants; an omitted search over cuts or templates remains outside that family. Joint resampling and studentization are the ingredients of established max/stepdown multiple-testing methods. [S6]

The Monte Carlo formula \((1+\#\{T_b^*\ge T_{\rm obs}\})/(B+1)\) avoids zero p-values. It does not make a residual wild bootstrap finite-sample exact. Exact randomization requires the appropriate conditional sign/exchangeability symmetry; ordinary fitted-residual cluster wild bootstrap is an asymptotic procedure under its own regularity conditions. If a flux-dependent selection is part of the population claim, either model/reproduce that selection in the null generator or state explicitly that the statistic is conditional on the frozen selected sample.

## 8. Executed checks and integration contract

Files in shared scratch:

- `calibrated_stats.py`: real-data R161 adapter, known-covariance Gaussian envelope, fixed direction, exact independent-Wishart F test, independent vectorized synthetic solver, paired-block covariance algebra.
- `test_calibrated_stats.py`: 12 tests, of which **11 passed and one remote R161 integration test was skipped locally**.
- `run_calibration_mc.py`: no-download synthetic calibration runner, at most two BLAS/OpenMP threads.
- `calibration_mc_results.json`: actual seeded output with null cases, binomial confidence intervals, versions, and invalid-reference controls.

Executed commands:

```bash
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 python -m unittest -v test_calibrated_stats
python run_calibration_mc.py --trials 30000 --seed 20261203 --output /workspace/scratch/471d2068fd01/calibration_mc_results.json
```

Environment: Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, SymPy 1.14.0. The JSON is authoritative for the exact runtime version. Seed 20261203, 30,000 replicates per null case, dimension 20 for covariance-envelope tests and dimension 3 with 13 independent simulations for F tests. Monte Carlo computation took approximately 1.054 seconds in this environment.

At nominal size 0.05:

| Null | Estimated size | Exact binomial 95% interval |
|---|---:|---:|
| \(\rho=0\), known covariance | 0.051067 | [0.048603, 0.053618] |
| Proportional marginals, least-favorable \(K=-\rho I\) | 0.051233 | [0.048765, 0.053789] |
| Noncommuting marginals, \(K=-\rho I\) | 0.041500 | [0.039271, 0.043818] |
| Noncommuting marginals, rank-one cap | 0.000167 | [0.000054, 0.000389] |
| Noncommuting marginals, rotated full-rank cap | 0.000233 | [0.000094, 0.000481] |
| Noncommuting marginals, \(K=+\rho I\) | 0 | [0, 0.000123] |
| Exact F, known mean | 0.050567 | [0.048114, 0.053107] |
| Exact F, estimated independent mean | 0.050933 | [0.048472, 0.053482] |

All prespecified gross-overrejection diagnostics were negative. Their familywise binomial false-alarm budget was 0.001; finite cases are implementation checks, not a proof of uniformity. The theorem in Section 3 supplies uniformity under the stated experiment.

An independent noncommuting two-dimensional check used

\[
C_1=\begin{pmatrix}2&0.6\\0.6&1\end{pmatrix},\quad
C_2=\begin{pmatrix}1&-0.4\\-0.4&3\end{pmatrix},\quad
d=(1.2,-0.7)^T,\quad\rho=0.6.
\]

It obtained \(t=1.1432895410130888\), \(Q_{\min}=0.3964412884422061\); primal/dual discrepancy was \(-2.8\times10^{-16}\), \(\|S_*w-d\|=9.9\times10^{-16}\), and the joint-covariance smallest eigenvalue was 0.48210011758688237. The witness norm was 0.6000000000000004, showing the expected floating-point boundary roundoff.

Wolfram Language independently returned the three invalid-reference sizes 0.1890624114684614, 0.1171388994969429, and 0.9999666906858335. It also verified \(F_{1,2}(x)=\sqrt{x/(x+2)}\) for positive \(x\). SymPy verified the derivative identity and the radio-curvature simplification. An initial SciPy call received a SymPy object and failed with a dtype TypeError; converting the scalar to native floating point fixed that interface error, and the independent numerical values agreed.

**Remaining integration check:** run `test_r161_integration_when_available` in the actual repository so the existing solver, adapter, and independent synthetic implementation are compared at \(\rho=0,0.2,0.6,1\). The local injection check only verifies safe handling of an intentionally inaccurate solver output. Because I authored these files after the independent derivation, another agent/root must perform production-code independent review.

## 9. Primary sources and exact relation

S1. Hanebeck, U. D., and Horn, J. (2003), *Data Validation in the Presence of Imprecisely Known Correlations*, ECC 2003, especially Eq. (2), Section 3, and Section 4. https://skoge.folk.ntnu.no/prost/proceedings/ecc03/pdfs/444.pdf . Read 2026-12-03. Supports prior bounded-correlation and scalar-envelope construction. A displayed shortcut equating PSD with nonnegative leading principal minors is false at singular boundaries; the derivation here uses the spectral-norm/Schur condition directly and does not rely on that shortcut. This local source issue does not create novelty for the envelope.

S2. Sellentin, E., and Heavens, A. F. (2016), *Parameter inference with estimated covariance matrices*, arXiv:1511.05969v2, Eq. (19), and the Gaussian/Wishart hypotheses in Section 2. https://arxiv.org/html/1511.05969v2 . Read 2026-12-03. Their inverse-Wishart marginal likelihood uses a stated prior; it should not be conflated with an assumption-free frequentist calibration for unknown cross dependence.

S3. Hartlap, J., Simon, P., and Schneider, P. (2007), *Why your model parameter confidences might be too optimistic*, arXiv:astro-ph/0608064v2, Eqs. (16)–(17). https://arxiv.org/html/astro-ph/0608064v2 . Read 2026-12-03. Supports the Gaussian-independent-realization precision-mean correction, not a chi-square tail replacement.

S4. Berger, R. L., and Boos, D. D. (1994), *P Values Maximized Over a Confidence Set for the Nuisance Parameter*, JASA 89, 1012–1016. https://doi.org/10.1080/01621459.1994.10476836 . Bibliographic record/abstract checked 2026-12-03; direct publisher full-text open failed. The precise confidence-set probability bound used here is proved directly in Section 5.

S5. Conley, T. G., Gonçalves, S., Kim, M. S., and Perron, B. (2023), *Bootstrap inference under cross-sectional dependence*, Quantitative Economics 14, 511–569. https://onlinelibrary.wiley.com/doi/full/10.3982/QE1626 . Read 2026-12-03, especially introduction and Theorem 3.1 discussion. Supports a conditional asymptotic route; no assertion is made that the astrophysical catalogs satisfy its assumptions without checking them.

S6. Romano, J. P., and Wolf, M. (2005), *Stepwise Multiple Testing as Formalized Data Snooping*, Econometrica 73, 1237–1282, Section 4. https://www.ssc.wisc.edu/~bhansen/718/RomanoWolf2005.pdf . Read 2026-12-03. Supports joint resampling/studentization for multiple testing under appropriate asymptotic conditions.

Audit obligation status: the fixed known-covariance theorem and directional extrema are passed within stated assumptions; exact Gaussian/Wishart normalization is passed; scalar profile-likelihood and direction-selection counterexamples refute the naive chi-square claims; applicability to empirical catalog covariance is conditional; R161 source integration is not run locally; unrestricted cross-covariance identification from summaries is not asserted.
