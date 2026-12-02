# BASS, REC and REI as finite inputs to the HTT observation

Three registered calculations give an HTT receiver concrete predictions for changes of covariance shape, electron-history column, and transmitted power. The joint calculation below applies a scalar screen operator to a prescribed input covariance. The epochs and microphysics belonging to the three producers are recorded separately.

## BASS stochastic quadrupole

The source is the paired finite-shear and zero-geometry control covariance for collisionless, thin emission at fixed kχ=6 in observer-normalized axes. Both cases share an expansion history. The stochastic component C is stored separately from the deterministic mean. For the l=2 principal block, map complex a_m to the five real orthonormal components a_0, √2 Re(a_1), √2 Im(a_1), √2 Re(a_2), √2 Im(a_2), using a_{−m}=(−1)^m a_m*. This is a unitary change on the complexified representation and gives the real covariance K=UCU†. Positivity and real symmetry are checked.

Adopt a zero-mean Gaussian mock with covariance K and define the squared quadrupole amplitude q=bᵀb. If λ_j are the five eigenvalues, then q has the law of Σ λ_j χ²_{1,j} for independent terms. This yields E[q]=tr K and Var[q]=2 tr K². Matching those moments to a scaled chi-square gives effective degrees of freedom ν=(tr K)²/tr K². A rotationally invariant comparison is K_iso=(tr K/5)I. Equal traces cancel the linear terms in the normal KL, leaving D=−½Σ log(λ_j / mean λ). Thus a conventional angle-averaged quadrupole amplitude and an anisotropic stochastic law can have the same mean q and retain distinct variances and likelihoods.

| Producer covariance | E[q], dimensionless mock units | Var[q] | ν | KL to trace-matched isotropic law, nats |
|---|---:|---:|---:|---:|
| Same-expansion zero-geometry control | .0875379 | .00306515 | 5.00000 | 0 to 10⁻¹⁵ |
| Finite-shear Bianchi I | .1196372 | .00719009 | 3.98133 | .380433 |

This quadrupole-only marginal omits cross-l covariance, deterministic sky terms, transfer effects outside the fixed k shell, foregrounds and experimental noise.

## REC early electron-history response

The reduced REC runs share ln a ∈ [−7.06301578964, −7.01301578964]. For an illustrative pure-matter background, the Thomson weight per d ln a is proportional to n_H/H ∝ a^{-3/2}. Use w=exp[−3(u−u₀)/2] and the hydrogen electron fraction x. The normalized interval column is ∫x w du/∫w du, so an unspecified baryon normalization cancels. The centroid is ∫(u−u₀)x w du/∫x w du. Endpoints agree in all four trajectories. Intermediate trajectory rows enter both integrals. The kernel is prescribed and dimensionless. Absolute optical depth near recombination would require the physical H(a), n_H, full free-electron history and transfer law. Radiation in H(a) can be appreciable at this epoch.

| Change from 20 shells, group 140, 320 steps | Normalized column | Shift |
|---|---:|---:|
| Base | .206423785 | 0 |
| 640 time steps | .206423718 | −6.67×10⁻⁸ |
| 561 frequency grid | .206424894 | +1.11×10⁻⁶ |
| 32 atomic shells | .206361505 | −6.23×10⁻⁵ |

The base centroid is .02271455 in ln a from the start. The largest measured variation comes from the atomic-shell change. These signed pairwise differences characterize the supplied trajectories; they provide no statistical error bars or convergence order.

## REI late interval and the conditional screen experiment

For the complete S32 packet trajectories, integrate τ=cσ_T n_{H,0}∫x_e(t)a^{-3}dt from z=20 to z=4 with the producer's proper time, c=2.99792458×10¹⁰ cm/s, σ_T=6.6524587321×10⁻²⁵ cm² and n_{H,0}=1.8981984532788196×10⁻⁷ cm⁻³. The result is dimensionless. The kinematic damping operator for **only the unscattered component** multiplies amplitude by exp(−τ), covariance by exp(−2τ), and variance of q by exp(−4τ). At l=2, scattered-in anisotropy and polarization generally matter. They are outside this receiver, so these factors do not predict the total observed low-l transfer. [Optical-depth integral, Planck 2018 VI](https://doi.org/10.1051/0004-6361/201833910) · [Scattering survival, W. Hu](https://background.uchicago.edu/~whu/physics/aux/secondary.html)

The fine ZERO calculation gives τ=.03218079963. Its change relative to 4096 steps is −6.64417×10⁻⁹. PLUS−ZERO is −2.6019963×10⁻⁷ at 4096 and −2.6020672×10⁻⁷ at 8192. These pairings share the selected source and compression settings. They do not test all numerical variations documented by the producer.

Applying the fine ZERO screen as a **prescribed external operator** to the synthetic finite-shear BASS K gives a power ratio of .937665879 and a variance ratio of .879217301. Scaling cancels in both ν and the trace-matched KL, algebraically for any τ. Direct computation gives a shape-KL difference of −2.22×10⁻¹⁶ nats. This is an explicit observed-channel degeneracy. A new low-l polarization source, anisotropic screen, or independent amplitude reference can change the experiment. The REC column and REI interval have separate support. The finite calculations require no interpolation across the gap between them.

## Replay

Run `python producer_observation.py --bass /path/to/bass --rec /path/to/rec --rei /path/to/rei` with NumPy. Each local repository must contain the requested Git object. The script reads nine blobs by immutable commit and path with git cat-file; it accepts any current branch. The result JSON records the three exact commits and SHA-256 of every consumed blob. Run `python test_producer_observation.py -v` beside the result for independent algebraic checks, time-grid checks, and the pinned regression. Next local tests that can discriminate physical effects are multi-k BASS transfer, native-background REC weighting and an independently controlled scattered-in REI quadrupole. No observational detection follows from these synthetic receivers.
