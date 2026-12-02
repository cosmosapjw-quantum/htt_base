# Measurement–map covariance completion for the R160 STF contrast

## Scientific question and source contract

The cosmological inference draft, §V pp.18–19, gives the covariance of a signed tensor defect between two estimators in the same observable subspace. §VII pp.23–25 gives an actual CF4 discrepancy after subtraction of the 2M++ peculiar-velocity template. R160 uses a measurement covariance and a surrogate map-error covariance estimated from 256 CORAS conditional velocity realizations. Neither the true 2M++ prediction-error marginal nor its measurement cross block has been measured. The calculation below holds the two named working marginals fixed and varies their shared second moments. Its output is a sensitivity of the existing CF4 statistic. CF4 supplies no measurement of CMB temperature shear or material stress here.

The foundations draft §XI.A, Theorem XI.1, constructs common laws from specified edge laws. Its distinction between marginal and joint inputs also appears in the 2026-11-30 ZIP’s `COMMON_LAW_AND_LIKELIHOOD.md` §2 and `STATISTICAL_METHODS.md` §1. Here one joint positive matrix witnesses all twenty signed STF coordinates. The same admissible block must act on every contrast of these coordinates. Historical source anchor for the R160 calculation is commit `e7bf71200d0250f2607e3473c10016853089b024`, `scripts/r160/verify.py`, `prepared` and the all-sample, 2MPP-redshift row. ZIP SHA256 is `abbcc827d6071427f97a5211211dc288b88fc767420745026173a8fd961ed15a`. Literature on minimization of discrepancies over missing correlation information includes Koch (2021). We derive the specialization to a signed two-vector difference and apply it to the published HTT window experiment. [Phys. Rev. D 103, 113008](https://doi.org/10.1103/PhysRevD.103.113008)

## Sharp minimum conditional on fixed marginal covariances

Write the residual as $d=X-Y$. Absorb any fixed units-converting response into $Y$ and its covariance before this calculation. All quantities refer to the same coordinate basis, cuts, response convention and physical support. Let $C_1=A A^T$ and $C_2=B B^T$ be positive definite. By whitening the joint block and applying its Schur complement, the admissible cross blocks are $X_{12}=A K B^T$ with $\|K\|_2\le\rho\le 1$. Their residual covariances are $S=C_1+C_2-X_{12}-X_{12}^T$. The cap $\rho$ is a sensitivity parameter. Every such joint covariance can be realized by a centered Gaussian law, including possibly degenerate endpoint laws. Physical constraints on catalogue or field errors may shrink that set.

For any direction $w$, put $a^2=w^TC_1w$ and $b^2=w^TC_2w$. Then
\[
 w^TSw\le a^2+b^2+2\rho ab,\qquad
 Q(d,S)\ge\frac{(w^Td)^2}{a^2+b^2+2\rho ab}.
\]
Here $Q=d^TS^{-1}d$ in the nonsingular case. A singular covariance gives $d^TS^+d$ on support and infinite discrepancy outside support. The second bound follows by Cauchy–Schwarz on support. The denominator is attained by the single negative rank-one cross block
\[
 X_{12}=-\rho (C_1w/a)(C_2w/b)^T .
\]
For nonzero $d$ and $\rho>0$, set $w(\theta)=M(\theta)^{-1}d$, with
\[
 M(\theta)=(1+\rho e^{-\theta})C_1+(1+\rho e^\theta)C_2 .
\]
Choose a root of $\theta=\log[a(w)/b(w)]$. If $C_2v_i=\lambda_i C_1v_i$ and $v_i^TC_1v_j=\delta_{ij}$, the right hand side is in $[-\log(\lambda_{\max})/2,-\log(\lambda_{\min})/2]$. Continuity gives a root. At that root $S w=Mw=d$, so the witness realizes equality in both inequalities. Thus $w^Td$ is the exact data-dependent minimum. Every such root gives the same minimum. For $\rho=0$ this reduces to $d^T(C_1+C_2)^{-1}d$ and for $d=0$ the minimum is zero. Scaling both errors and data by a common nonsingular transformation preserves $Q$ and the cap on canonical correlation. In one dimension the exact answer is $d^2/(\sigma_1^2+\sigma_2^2+2\rho\sigma_1\sigma_2)$. $Q$ is dimensionless.

Diagonalization requires $O(p^3)$ work once per call. Every scalar root evaluation in that basis takes $O(p)$ work. The directional optimality check $\|S w-d\|/\|d\|$ and the attainability of the joint block provide independent checks on the answer. Singular supplied marginals require specifying their physical support before calling this implementation.

## Why the upper range can diverge

If a direction $u$ has $u^TC_1u=u^TC_2u=1$ and $u^Td\ne0$, the positive cross block $X_{12}=t(C_1u)(C_2u)^T$ has whitened norm $t<1$ and $u^TSu=2(1-t)$. The quadratic is at least $(u^Td)^2/[2(1-t)]$. This witness proves an unbounded supremum as $t\uparrow1$. When the generalized spectrum strictly straddles one, a pair of generalized eigenvectors with eigenvalues on opposite sides supplies an equal-variance direction. Choosing their relative sign avoids cancellation of the observed projection. The executable reports the actual vector and both variances. Its absence gives no upper-limit conclusion.

## Source reduction and numerical results

The original CF4 release selection and 2M++ map-support filter yield 21,185 groups. Each of four redshift windows contributes five STF coordinates, selected in the order in `scripts/r157/stf_windows.STF`. For the exact R160 reduction $d=(\mathrm{obs}-A[\mathrm{conv}(s)u])_{\rm STF}$, $C_1$ is the corresponding window-measurement submatrix and $C_2$ the sample-matched CORAS submatrix returned by `prepared`. The source replay uses the native release and 256 realizations on the analysis host. A portable sufficient-statistics file preserves the residual, both matrices, row-order digest, and retained mode indices. The retained group IDs have SHA256 `005c7bed2203e65428caad910690beef6d1a4789a83aebca758af6eecb4f508d` in little-endian signed int64 order.

| Canonical cross-correlation cap | Minimum STF20 quadratic |
|---:|---:|
| 0 | 36.01491994 |
| 0.25 | 29.38065215 |
| 0.50 | 24.86767439 |
| 0.75 | 21.58939386 |
| 1 | 19.09505492 |

The greatest witness residual across those five caps is $1.83\times10^{-15}$. The generalized eigenvalues range from 0.01707743 to 2.06292338. The upper-divergence witness gives $|u^Td|=5.10184429$ and both directional variances equal 1 within $3\times10^{-16}$. Hence the full-cap supremum is unbounded even across strictly positive definite residual covariances. The minimizer and the divergence witness depend on the observed residual. Neither measures the actual measurement–map correlation.

For scale only, the 95th percentile of $\chi^2_{20}$ is 31.41043284. The attainable minimum passes that line at $\rho=0.16181796$. A likelihood ratio requires the log determinant as well as the quadratic. Calibration of a physical null further requires the true map, calibration, selection and shared-input law. There is no measured physical significance or inferred tensor amplitude in the completion curve. To reduce its breadth, generate matched measurement/map errors on the original group mask using the same selection and calibration, derive an externally defensible bound on the canonical correlation, or supply the full joint block.

## Replay

From repository root, run `python -m scripts.r161.r160_cross_application --input PATH/TO/R160_STF_INPUT.json`. The data-host replay is `OPENBLAS_NUM_THREADS=2 .venv/bin/python -m scripts.r161.r160_cross_application --from-r160 --save-input /tmp/R160_STF_INPUT.json`. Six regression cases exercise the scalar limit, noncommuting covariance, direct angle search, competitors, coordinate and sign transformations, PSD/cap witnesses, divergent-upper construction, and input contracts. Use `python -m unittest discover -s tests -p test_r161_cross_covariance.py -v`.
