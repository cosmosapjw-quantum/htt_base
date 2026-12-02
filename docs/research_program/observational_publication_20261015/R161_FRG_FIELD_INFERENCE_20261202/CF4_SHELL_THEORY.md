# Four-shell response information in the CF4 HTT observation

## Experiment and provenance

At HTT commit `e7bf71200d0250f2607e3473c10016853089b024`, the EDD owner selects 35,932 groups in 0.01 ≤ Vcmb/c ≤ 0.10. The 2M++ redshift-space grid supports 21,185. The shell counts at the adopted 0.02, 0.03, 0.045 boundaries are 4,103, 4,470, 5,804 and 6,808. The HTT quantity being calibrated is the line-of-sight **velocity-map amplitude** by redshift, with dimensionless signed coefficients; it is distinct from a velocity-gradient or a Bianchi shear measurement. Use the R160 dimensionless response, fixed diagonal errors, redshift-convention and field interpolation. In particular the radial factor is (1+v/c)/v where v is the released fV in km/s. The map velocity uses the same units.

The inference attachment supplies Eq. (11) under “How much information survives the radial compression?” The scalar projected vs complement split there fixes an independent regression target. The foundations attachment Prop. XX.1, Eq. (324) gives Gaussian target-law loss as the covariance of the conditional mean innovation. Enßlin §2.4, Eq. (46) supplies the Gaussian precision update. The four-shell data-specific spectrum, finite-prior comparison and repair are derived here. Under these hypotheses the algebra is standard Gaussian inference. The shell experiment is a candidate project-level contribution. Literature-wide priority requires a dedicated comparison. [Enßlin, Information theory for fields](https://arxiv.org/abs/1804.03350)

## Derivation

1. With d the response vector, set W=diag(1/sigma). B indexes the four hard bins and R=I−proj(WB). Let X=R W diag[(1+v/c)u/v] B and y=R W d with u the interpolated LOS velocity. Work on ran(R) with unit measurement covariance. Shell constants are removed before compression. This fixes the order of operations.
2. Let A map object responses to the 32 retained dipole/STF coefficients. Q orthonormally spans R W^{-1} Aᵀ; P=QQᵀ. This is the residualized object-level window experiment in Eq. (11). The published raw coefficient likelihood with its different covariance answers a separate question. No joint map or selection covariance follows from object errors.
3. Orthogonality gives independent Gaussian noises in ran(P) and its complement within ran(R). F_K=Xᵀ P X, h_K=Xᵀ P y, F_C=Xᵀ(I−P)X and h_C=Xᵀ(I−P)y. The full Fisher and score are their sums. Each quadratic likelihood is log L = aᵀh − ½aᵀFa + const. A common amplitude gives s=(1ᵀh)/(1ᵀF1), with error 1/√(1ᵀF1).
4. For each direction with positive full information, the retained fraction is (bᵀF_K b)/(bᵀF b). On the identifiable full subspace the extrema are the extreme eigenvalues of F^{-1/2} F_K F^{-1/2}. Prior choice has no role here.
5. For a~N(m,H), H positive definite, D_j=(H^{-1}+F_j)^{-1} and m_j=m+D_j(h_j−F_j m). Conditional mutual information is ½ log[det(D_K)/det(D_full)] in nats, by the differential entropy of a Gaussian. The observed KL of full relative to window is ½[tr(D_K^{-1}D_full)−p+(m_full−m_K)ᵀD_K^{-1}(m_full−m_K)+log(det D_K/det D_full)]. It depends on the particular catalogue. The conditional prior-predictive expectation of the latter at fixed window equals the former.
6. By total covariance, E_T=D_K−D_full is the covariance of the posterior mean innovation. With H positive definite its rank equals rank(F_C). If B_c is an orthonormal basis for col((I−P)X), augment the window with B_cᵀy. Orthogonality reconstructs the full score and Fisher. Any added linear readout of k components increases retained Fisher rank by at most k, after residualizing against the original windows. Thus rank(F_C) suffices and is minimal for linear score recovery across all four amplitudes in this working likelihood. For a prespecified single direction one extra matched score can suffice.

## Measured values

| Quantity | Value |
|---|---|
| Effective retained window rank after nuisance projection | 32 |
| Fraction in the common-amplitude direction | 0.2657483615 |
| Common amplitudes, full / retained / complement | 0.789139115 / 1.518445129 / 0.525180728 |
| Four directional retained fractions, ascending | 0.0391763, 0.1807312, 0.2642925, 0.3876617 |
| Minimum added linear scores to recover four-shell posterior | 4 |
| Eigenvalues of E_T for H=.25 I | 0.0133703, 0.0217359, 0.0571949, 0.0858080 |

For an illustrative prior mean of one in each shell and independent common prior standard deviation τ, the information left outside the windows is 2.45620, 3.16889, 3.48221, 3.57960 nats for τ=.25,.5,1,2. The corresponding realized KL values are 30.23295, 40.38282, 46.27986, 48.36953 nats. With τ=.5 the full posterior means are [.72705,.73944,.95844,1.03781] and the window-only posterior means are [2.07303,.41374,1.87852,1.79593]. Reading the divergence as cosmological evidence requires a validated joint covariance and calibration likelihood. These numbers describe the fixed map and fixed diagonal working experiment only. The 2M++ map may correlate with the catalogue, and the observed posterior shift is also sensitive to effects outside the template. Shell-boundary choices, indicator zero points, correlated nonlinear velocities, and support selection must be included in an inference that estimates significance.

## Reproduction and local follow-up

With the repository working directory, the R160 data environment and this module directory on the Python path, run `PYTHONPATH=.:<module-directory> OPENBLAS_NUM_THREADS=1 .venv/bin/python <module-directory>/cf4_driver.py`. It prints sufficient statistics, shell prior scans, and input cohort digest. The NumPy-only algebra and analytic, dense-projection, rank, real-data regression tests run with `python test_shell_information.py` from the module directory. Computing the projection requires O(Nk) storage for k=32 windows; the code never constructs a square N-by-N array in the data run.

| Source | SHA-256 |
|---|---|
| CF4 EDD kcf4allvel.csv | d1a658b6d76e571b6f33eb3aab47ccc8344b7b3c43f8c794110aaf34693a5484 |
| CF4 EDD kcf4allgroup.csv | c41f3c480a0d20d45076e6542412650b7449cc08da63989ddf58274144ca4829 |
| CF4 anchor error fallback table4.dat | b6edfec68bdfddeada8f3b8f11938f3bbda98a8e2894ff136a369c2ad6594e94 |
| 2MPP_redshift.txt | cc39a3db9cc02b52afc372bc81d26791c41f81c7991fd118f4388b221c86eecc |
| Map-supported ordered PGC IDs (little-endian int64) | 005c7bed2203e65428caad910690beef6d1a4789a83aebca758af6eecb4f508d |

Use independent mock realizations with shared reconstruction/selection, or public draws with an explicitly compatible cross covariance, to calibrate residuals. A one-point grid or a published 32×32 window covariance cannot determine complement correlations. The appropriate correlated-noise extension whitens object-level templates and windows with the same full measurement-and-map covariance on the supported cohort. Separately estimating the real-data KL does not supply a null distribution.
