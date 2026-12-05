"""Generate all numerical manuscript material from R179 JSON and build its PDF."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse


BIB=r"""
@article{Bunn1996,author={Bunn, Emory F. and Ferreira, Pedro G. and Silk, Joseph},title={How Anisotropic Is Our Universe?},journal={Physical Review Letters},volume={77},pages={2883--2886},year={1996},doi={10.1103/PhysRevLett.77.2883}}
@article{Campanelli2007,author={Campanelli, Leonardo and Cea, Paolo and Tedesco, Luigi},title={Cosmic Microwave Background Quadrupole and Ellipsoidal Universe},journal={Physical Review D},volume={76},pages={063007},year={2007},doi={10.1103/PhysRevD.76.063007}}
@article{Cea2020,author={Cea, Paolo},title={Confronting the Ellipsoidal Universe to the Planck 2018 Data},journal={European Physical Journal Plus},volume={135},pages={150},year={2020},eprint={1909.05111},archivePrefix={arXiv},url={https://arxiv.org/abs/1909.05111}}
@article{Saadeh2016,author={Saadeh, Daniela and Feeney, Stephen M. and Pontzen, Andrew and Peiris, Hiranya V. and McEwen, Jason D.},title={A framework for testing isotropy with the cosmic microwave background},journal={Monthly Notices of the Royal Astronomical Society},volume={462},pages={1802--1811},year={2016},doi={10.1093/mnras/stw1731}}
@article{SaadehPRL,author={Saadeh, Daniela and Feeney, Stephen M. and Pontzen, Andrew and Peiris, Hiranya V. and McEwen, Jason D.},title={How Isotropic is the Universe?},journal={Physical Review Letters},volume={117},pages={131302},year={2016},doi={10.1103/PhysRevLett.117.131302}}
@article{Tedesco2026,author={Tedesco, Luigi},title={A Quantitative Framework for Testing the Hubble Tension in a Bianchi Type I Cosmological Background},journal={Universe},volume={12},number={8},pages={232},year={2026},doi={10.3390/universe12080232}}
@misc{TedescoNovember,author={Tedesco, Luigi},title={From the CMB Quadrupole to Weak-Lensing B-Modes: A Multi-Epoch Consistency Test of the Ellipsoidal Universe},year={2026},note={Preprint, posted 25 November; not peer reviewed},url={https://www.preprints.org/manuscript/202611.2620}}
@article{PlanckIV,author={{Planck Collaboration}},title={Planck 2018 results. IV. Diffuse component separation},journal={Astronomy and Astrophysics},volume={641},pages={A4},year={2020},doi={10.1051/0004-6361/201833881}}
@article{PlanckVII,author={{Planck Collaboration}},title={Planck 2018 results. VII. Isotropy and statistics of the CMB},journal={Astronomy and Astrophysics},volume={641},pages={A7},year={2020},doi={10.1051/0004-6361/201935201}}
@article{Dufour2006,author={Dufour, Jean-Marie},title={Monte Carlo tests with nuisance parameters: A general approach to finite-sample inference and nonstandard asymptotics},journal={Journal of Econometrics},volume={133},pages={443--477},year={2006},doi={10.1016/j.jeconom.2005.06.007}}
@inproceedings{Messoudi2022,author={Messoudi, Soundouss and Destercke, S{\'e}bastien and Rousseau, Sylvain},title={Ellipsoidal conformal inference for Multi-Target Regression},booktitle={Proceedings of the Eleventh Symposium on Conformal and Probabilistic Prediction with Applications},series={Proceedings of Machine Learning Research},volume={179},pages={294--306},year={2022},url={https://proceedings.mlr.press/v179/messoudi22a.html}}
@article{Novaes2016,author={Novaes, C. P. and Bernui, A. and Marques, G. A. and Ferreira, I. S.},title={Local analyses of Planck maps with Minkowski functionals},journal={Monthly Notices of the Royal Astronomical Society},volume={461},pages={1363--1373},year={2016},doi={10.1093/mnras/stw1427}}
@article{Nofi2026,author={Nofi, Hayley C. and Addison, Graeme E. and Bennett, Charles L. and Herold, Laura and Weiland, J. L.},title={Nearly Full-Sky Low-Multipole Cosmic Microwave Temperature Anisotropy: I. Foreground Cleaned Maps},journal={The Astrophysical Journal},volume={1005},pages={144},year={2026},doi={10.3847/1538-4357/ae685f}}
@article{Herold2026,author={Herold, Laura and Addison, Graeme E. and Bennett, Charles L. and Nofi, Hayley C. and Weiland, J. L.},title={Nearly Full-Sky Low-Multipole Cosmic Microwave Background Temperature Anisotropy: III. CMB Temperature Anomalies},journal={The Astrophysical Journal},volume={1005},pages={146},year={2026},doi={10.3847/1538-4357/ae6860}}
@article{McEwen2006,author={McEwen, Jason D. and Hobson, Michael P. and Lasenby, Anthony N. and Mortlock, Daniel J.},title={Non-Gaussianity detections in the Bianchi VIIh corrected WMAP one-year data made with directional spherical wavelets},journal={Monthly Notices of the Royal Astronomical Society},volume={369},pages={1858--1868},year={2006},doi={10.1111/j.1365-2966.2006.10434.x}}
@article{PlanckI,author={{Planck Collaboration}},title={Planck 2018 results. I. Overview and the cosmological legacy of Planck},journal={Astronomy and Astrophysics},volume={641},pages={A1},year={2020},doi={10.1051/0004-6361/201833880}}
"""


TEX=r"""\documentclass[11pt]{article}
\usepackage[a4paper,margin=23mm]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern,amsmath,amssymb,amsthm,booktabs,graphicx,array}
\usepackage[numbers,sort&compress]{natbib}
\usepackage[colorlinks=true,allcolors=blue]{hyperref}
\usepackage{microtype}
\newcommand{\uK}{\,\mu\mathrm K}
\newcommand{\STF}{\mathrm{STF}}
\newcommand{\tr}{\operatorname{tr}}
\newtheorem{proposition}{Proposition}
\input{numbers.tex}
\title{Confidence regions for signed CMB tensors\\and their occupancy images}
\author{Working manuscript: author and affiliation metadata pending}
\date{5 December 2026}
\begin{document}
\maketitle
\begin{abstract}
We compare a signed low-multipole temperature carrier with its zero-threshold
sky-area image in a response-qualified Planck PR3 experiment. The analysis uses
300 paired Commander--SMICA CMB-plus-noise realizations, preserving their common
sky and cross covariance. A training covariance and a disjoint finite-rank
calibration define simultaneous confidence regions for deterministic quadrupole
shifts. In the arithmetic-common experiment the maximum allowed coefficient
norm is $\CommonRadius\uK$; the zero shift is compatible. Under a specified
leading-order Bianchi-I endpoint model this corresponds to a dimensionless
integrated-shear Frobenius norm of $\BBound\times10^{-5}$. The full paired
experiment has an empty common-shift region: its profiled minimum is
$\JointMinimum$, above the calibrated cutoff $\JointCutoff$. The smallest
differential quadrupole correction that restores compatibility in this metric
is $\Correction\uK$, or $\CorrectionRMS\uK$ full-sphere RMS. This measures a
required change to the adopted residual experiment, not a foreground detection.
In contrast, the calibrated hot-area interval contains $1/2$. We prove that its
inverse permits unbounded quadrupole amplitude even with an arbitrary fixed
octupole. A pinned 2026 WMAP--Planck low-resolution release supplies a separate
same-sky processing control. The results demonstrate the observational roles
and limits of retaining the signed carrier, its confidence body, and its
occupancy image; they do not establish physical shear or a Bianchi family.
\end{abstract}

\section{Question and relation to earlier work}
An anisotropic temperature field has signs, directions and cross correlations
that may be lost when it is replaced by a single magnitude or area statistic.
Here the physical question is which additive homogeneous-redshift quadrupoles
are compatible with a specified low-multipole experiment. The methodological
question is whether the same finite data permit a finite amplitude limit when
the acceptance score for each trial shift uses only its residual hot-area
fraction. Computing these candidate residuals still requires the signed carrier.
A separate consistency question is
whether two cleaned products of the same sky admit any common deterministic
shift under their paired simulation law.

These questions use established ingredients. Deterministic Bianchi templates
and simulated anisotropy limits were already studied with COBE
\citep{Bunn1996}. The ellipsoidal-universe analyses fit a quadrupolar endpoint to
WMAP and Planck data \citep{Campanelli2007,Cea2020}. Full signed-template
likelihoods, injection tests, and the information lost by power-only compression
are explicit in \citet{Saadeh2016,SaadehPRL}. A covariance penalty on five
integrated-shear quadrupole coefficients is proposed in
\citet{Tedesco2026}; a later, not yet peer-reviewed common-history proposal
includes the stochastic primordial quadrupole and multiple observables
\citep{TedescoNovember}. Finite-rank tests and ellipsoidal conformal regions
also have direct methodological precedents \citep{Dufour2006,Messoudi2022}.
Zero-threshold area is the Minkowski functional $V_0(0)$, not a new morphology
statistic \citep{Novaes2016}.

The present contribution is the comparison within one source-bound experiment:
a finite signed-tensor radius, the impossibility of a common-shift joint fit,
the minimum discrepancy budget needed to remove that incompatibility, and an
explicit fixed-octupole witness for the unbounded inverse of the occupancy
summary. The product contrast discrepancy itself was found in the preceding
archival analysis; it is not rediscovered here as a new cosmological anomaly.
Recent multi-release CMB studies already establish the importance of cleaning
and mask choices \citep{Herold2026}. We therefore do not assign novelty to
agreement among maps or present it as independent-sky replication.

\section{Physical carrier and the observational experiment}
\subsection{From photon transport to a signed quadrupole}
We use signature $(-,+,+,+)$, proper time $t$, and an orthonormal frame of
geodesic homogeneous normal observers. The propagation direction of a photon
is $k^a$, while the observed sourceward sky direction is $n^a=-k^a(t_o)$.
For a prescribed collisionless homogeneous ray history,
\begin{equation}
 \frac{d\log E}{dt}=-H-\sigma_{ab}k^ak^b,\qquad
 \delta\log T(n)=-\int_{t_e}^{t_o}\sigma_{ab}(t)k^a(t,n)k^b(t,n)\,dt.
 \label{eq:transport}
\end{equation}
The second equation subtracts isotropic expansion and assumes isotropic
blackbody emission on the specified emission surface. The direction history
must be computed from the geometry; replacing $k(t,n)$ by a constant vector in
a general curved Bianchi type is invalid.

For fixed-axis Bianchi I,
$ds^2=-c^2dt^2+a^2(t)\sum_i e^{2\beta_i(t)}(dx^i)^2$,
$\sum_i\beta_i=0$, conserved spatial covectors give
\begin{equation}
 \frac{T(n)}{\bar T}=\bigl[n^{\mathsf T}e^{2B}n\bigr]^{-1/2},\quad
 B=\int_{t_e}^{t_o}\sigma\,dt,\quad
 \frac{\delta T(n)}{\bar T}=-n^{\mathsf T}Bn+O(\|B\|^2).
 \label{eq:endpoint}
\end{equation}
$\bar T=T_ea(t_e)/a(t_o)$ is the isotropic background temperature, not the
nonlinear angular mean of $T(n)$.
$B$ is dimensionless and symmetric tracefree. It is an endpoint integral, not
the present value of $\sigma/H$. In the real orthonormal Condon--Shortley basis,
ordered $m=0,\sqrt2\Re Y_{\ell1},\sqrt2\Im Y_{\ell1},\ldots$, write the
quadrupole coefficients as $u\in\mathbb R^5$ in $\mu\mathrm K$. The fourth
spherical moment yields
\begin{equation}
 \|u\|_2^2=T_\mu^2\frac{8\pi}{15}\tr B^2,
 \qquad T_\mu=2.7255\times10^6\,\mu\mathrm K.
 \label{eq:isometry}
\end{equation}
The physical dictionary is used only at leading order with the stated
emission and propagation model. An anisotropy-dependent change in the
stochastic CMB or upstream cleaning is not calibrated by translating a released
map. Physical matter tilt changes the matter congruence and kinetic stress;
an observer boost changes the endpoint measurement and its angular measure.
They are not interchangeable shear parameters. This experiment neither fits
them nor attributes a product contrast to either.

\subsection{Native scores, response and sample identity}
The main inputs are archived native-$N_{\rm side}=2048$ scores for Commander and
SMICA. They retain temperature columns through $\ell=6$, separate CMB and noise
arms, and a source manifest binding all 300 matching realization IDs. The
temperature mask retains a fraction $0.7794118722$ of native pixels. The
reduction simultaneously fits monopole, dipole and all temperature multipoles
through $L$ before dividing each retained coefficient by its released beam and
pixel response. $L=6$ is primary; $L=3,4$ are fixed sensitivity cases.

Let $G$ store the synthesized-column normal equations, with injected modes as
rows. For a sky perturbation $c$ supported through $\ell=6$, the response is
\begin{equation}
 H_{p,L}c=R_{p,L}^{-1}G_{LL}^{-1}G_{:,L}^{\mathsf T}D_pc,
 \label{eq:response}
\end{equation}
where $D_p$ is the released beam--pixel operator and $R_{p,L}$ applies the
matching output deconvolution. Pure $\ell=2,3$ inputs reproduce the signed
carrier to floating precision in each registered fit. This is a test of the
specified downstream released-map operator. It does not establish the full
upstream response of foreground estimation, masking or inpainting
\citep{PlanckIV}. The simulations already include their higher-multipole sky
through the native mask. A newly injected template above $\ell=6$ requires
separate propagation; it cannot be tested by the cached 49-column matrix.

The paired rows describe one common simulated sky per ID. Commander and SMICA
are correlated cleanings, not independent realizations. The residual model
contains the released CMB-plus-noise arms. It supplies no independently sampled
foreground-cleaning error law for the real sky \citep{PlanckIV,PlanckVII}.

\section{Finite-simulation regions and paired consistency}
\subsection{Training, calibration and coverage}
For a specified response $A$, the experiment is
\begin{equation} y=A\theta+Z. \label{eq:experiment}\end{equation}
Even realization IDs train a mean $\mu$ and covariance $S$ with denominator
$149$. The 150 odd IDs calibrate $T(z)=(z-\mu)^{\mathsf T}S^{-1}(z-\mu)$.
Let $t$ be the 144th ascending score. The confidence set is
\begin{equation}
 \mathcal C(y)=\{\theta:T(y-A\theta)\le t\}.
 \label{eq:region}
\end{equation}
Conditional on the training bank, exchangeability of the calibration scores and
the true residual score gives coverage at least $144/151=0.953642\ldots$.
This averages over the calibration sample and a new target. It is not coverage
conditional on the realized calibrators, a posterior probability for this sky,
or a guarantee against unmodeled foregrounds. Inclusive acceptance is conservative
with ties. The inclusive test value is
\begin{equation}
 p(\theta)=\frac{1+\#\{i:T(Z_i)\ge T(y-A\theta)\}}{151}.
\end{equation}
The small calibration bank resolves no value below $1/151$.

The archive and its earlier contrast anomaly were known before this stage.
Thus the frozen procedure has the stated repeated-experiment property; the
research selection path has no newly established selection-adjusted guarantee.
We do not select a favorable $L$, product, orientation or tail after computing
the results. Counting calibration points below their own order statistic would
not validate real-sky coverage, and is not used as a validation experiment.

\subsection{An exact common--contrast decomposition}
Subtract the training means and form $j=(y_C+y_S)/2$ and $d=y_C-y_S$.
Estimate all blocks directly from transformed paired training rows, defining
$J=\operatorname{Cov}j$, $E=\operatorname{Cov}d$,
$K=\operatorname{Cov}(j,d)$, $V=J-KE^{-1}K^{\mathsf T}$ and
$z=j-KE^{-1}d$. When the responses are equalized on the signal space, a common
signal $G\theta$ has zero contrast. Block elimination gives
\begin{equation}
 T_\theta=d^{\mathsf T}E^{-1}d+
 (z-G\theta)^{\mathsf T}V^{-1}(z-G\theta).
 \label{eq:schur}
\end{equation}
This is algebra, not an assumption of Gaussian conditional independence. For
$G=I$, the minimum over every possible common shift is
$m=d^{\mathsf T}E^{-1}d$. If $m>t$, the entire common-shift confidence set is
empty. No orientation, shape or amplitude of that signal can rescue it. The
common-only experiment instead uses $J$, its own mean and its own cutoff; a
nonempty common-only region does not repair joint incompatibility.

For a pure five-component quadrupole in a 24-dimensional two-product
quadrupole--octupole readout, $G=[I_5,0]^{\mathsf T}$. The minimum also includes
the unexplained common-octupole residual. More generally, if $S=LL^{\mathsf T}$,
$D=L^{-1}A$ and $b=L^{-1}(y-\mu)$, then
\begin{equation}
 m=\|(I-DD^+)b\|^2,\qquad
 T_\theta=m+\|D(\theta-D^+b)\|^2.
 \label{eq:projection}
\end{equation}
Rank-deficient responses leave a cylinder; the pseudoinverse does not create a
finite bound in unmeasured directions. A standalone goodness-of-fit rank for
$m$ profiles every calibration row by the same rule. It is different from the
full-score cutoff used to invert Eq.~\eqref{eq:region}.

\subsection{Radius and the minimum discrepancy budget}
A nonempty, full-rank region has center $a$ and form
$\theta=a+Hu$, $\|u\|\le1$. With $P=H^{\mathsf T}H$ and
$g=H^{\mathsf T}a$, the squared maximum norm has the dual bound
\begin{equation}
 \sup_{\mathcal C}\|\theta\|^2\le
 \|a\|^2+\lambda+g^{\mathsf T}(\lambda I-P)^{-1}g,
 \quad\lambda>\lambda_{\max}(P).
 \label{eq:dual}
\end{equation}
The secular equation gives equality; the top-eigenspace hard case is handled
separately. The implementation uses dimensionless eigenvalue equations and
checks primal feasibility and the dual gap. An independent constrained primal
optimization reproduces the reported radius.

If a free common mean fails, the smallest differential additive correction that
would enter the same fixed joint region is
\begin{equation}
 r_* = \min_{e^{\mathsf T}E^{-1}e\le t}\|d-e\|_2.
 \label{eq:budget}
\end{equation}
This is a deterministic distance to an ellipsoid. In an eigenbasis of $E$,
the boundary point is $e_i=d_i\lambda_i/(\lambda_i+\eta)$, with $\eta>0$
chosen to meet the boundary. It is not a fitted foreground variance. A pair of
opposite corrections can split the differential change equally; no data-driven
probability law is assigned to those corrections. An arbitrary common bias
$b_{\rm sys}$ remains exactly aliased with $\theta$, since
$(\theta,b_{\rm sys})\mapsto(\theta+h,b_{\rm sys}-h)$ leaves every product
unchanged. Agreement of products cannot bound that common bias.

\section{What zero-threshold occupancy retains}
Define
\begin{equation}
 F(x)=\frac1{4\pi}\int_{S^2}\mathbf1\{x(n)>0\}\,d\Omega.
 \label{eq:occupancy}
\end{equation}
The numerical experiment uses fixed Gauss--Legendre--azimuth grids and the
score $|F-1/2|$. Calibration and each candidate use exactly the same grid.
Doubling both resolutions is a sensitivity check, not a certified continuum
integration bound.

\begin{proposition}
Fix any octupole $O$, any measured quadrupole $q_0$, and allow an unrestricted
five-component additive quadrupole $\theta$. If an occupancy acceptance interval
contains $1/2$, its continuum inverse under $F(q_0-\theta+O)$ is unbounded in
$\|\theta\|_2$.
\end{proposition}
\begin{proof}
Let $Q(n)=n_x^2-n_y^2$. A continuous proper rotation about $z$ through
$\pi/2$ takes $Q$ to $-Q$. For every $\lambda>0$, octupole parity gives
$F(\lambda Q+O)+F(-\lambda Q+O)=1$. Nonzero finite harmonic fields have
zero-area nodal sets, so occupancy is continuous along this rotation path.
Some rotation $R_\lambda$ therefore has
$F(\lambda Q_{R_\lambda}+O)=1/2$. Set
$\theta=q_0-\lambda Q_{R_\lambda}$. Its norm grows without bound while the
occupancy is accepted. No asymptotic distribution is needed.
\end{proof}

A fixed direction also suffices when $1/2$ is strictly interior:
$F(x-\lambda Q)\to1/2$ by dominated convergence. On the numerical grid we
choose a rotated $Q$ with no nodal samples. Beyond an explicitly computed
dominance amplitude every sampled sign equals its limiting sign, and the
numerical occupancy is exactly $1/2$ to summation precision. This separately
establishes the unbounded inverse for the actual discretized statistic.
The theorem concerns the additive coefficient model; it does not extend a
weak-shear approximation to arbitrarily large physical anisotropy. It also
does not imply the same failure for every vector of Minkowski functionals or
for every fixed-orientation one-parameter template.

A candidate-indexed quadratic score is not the same compression as retaining
only $T(y)$. Indeed,
$T(y-A\theta)-T(y+A\theta)=-4\theta^{\mathsf T}A^{\mathsf T}S^{-1}(y-\mu)$.
The family of translated scores preserves signed projections. Similarly,
the occupancy result concerns candidatewise acceptance by a single residual
fraction; it does not assert that the entire translated $F$ family carries no
amplitude information. We claim no
increase in the Fisher information of the full likelihood merely by naming
these dependent views.

\section{Observed results}
\subsection{A finite common region and an empty joint region}
\input{tables/common.tex}
The primary arithmetic-common region contains zero with inclusive
$p=\CommonP$. Its maximum coefficient norm is $\CommonRadius\uK$.
Equation~\eqref{eq:isometry} supplies the conditional leading-order endpoint
translation $\|B\|_F\le\BBound\times10^{-5}$. The quantity cannot be compared
numerically with limits on current $\sigma/H$ without a shear history. It is
also not a real-sky systematic-robust confidence bound: the additive residual
law and physical response remain assumptions.

\input{tables/joint.tex}
The paired experiment is incompatible with every common five-component shift.
Allowing a free common octupole also leaves an empty region. The profiled rank
is at the available resolution floor $1/151$ in both cases; there is no
supported conversion to a more extreme tail or a high-significance Gaussian
number. The differential correction $r_*=\Correction\uK$ is
$\CorrectionRMS\uK$ RMS on the full reconstructed sphere, not the measured
amplitude of a physical contaminant. The profile identity shows why further
searches over common shear orientations cannot resolve this particular failure.

As a targeted sensitivity to an omitted kinematic correction, we also permit
an arbitrary signed differential quadrupole parallel to the independently
reported Solar-dipole axis $(l,b)=(264.021^\circ,48.253^\circ)$
\citep[Table 2]{PlanckI}. Its profiled minimum is $\SolarMinimum$, still above
the same $\JointCutoff$ full-score cutoff. Thus this pure map-space axisymmetric
shape does not repair the discrepancy. This exploratory diagnostic neither
estimates a velocity nor excludes the full Lorentz response, matter tilt or
other cleaning errors.

\begin{figure}[tb]
 \centering\includegraphics[width=.98\linewidth]{figures/confidence.pdf}
 \caption{Left: a two-coordinate projection of the primary five-dimensional
 common region, with measured signed center and zero. Right: minimum joint
 residuals versus full calibrated cutoffs. The left experiment discards the
 product contrast; it does not supersede the incompatible full experiment.
 Curves and markers are generated from the archived numerical results.}
 \label{fig:confidence}
\end{figure}

\subsection{Occupancy, directional support and paired disagreement}
The common low-multipole field has $F=\ObservedF$. Its calibrated interval is
$[\Flower,\Fupper]$. The observed value is compatible with the registered
reference, but this interval accepts a sequence of arbitrarily large
quadrupolar shifts. Figure~\ref{fig:compression} evaluates a fixed signed
direction from zero to $10^4\uK$. The translated quadratic score excludes
the larger amplitudes while occupancy remains accepted. This is a comparison
of inverses of the same observed carrier under different summaries, not a
claim that sky area is useless for morphology.

The two products disagree in sign over $\DisagreePercent\%$ of the reconstructed
$\ell=2,3$ sphere. Their paired simulated disagreement has inclusive rank
$1/151$. This is a second image of the same paired experiment and cannot be
multiplied into an independent significance. The five-dimensional common
confidence body includes zero, hence its simultaneous quadrupole support band
has no direction certified strictly positive or strictly negative. Observed
hot regions and a sign-certified deterministic component are distinct objects.

\begin{figure}[tb]
 \centering\includegraphics[width=.98\linewidth]{figures/compression.pdf}
 \caption{A registered fixed quadrupole direction is subtracted from the
 observed common carrier while its observed octupole stays fixed. Left: hot-area
 fraction and its fixed calibrated acceptance interval. Right: full signed
 quadrupole residual score divided by its cutoff. Amplitude is a coefficient
 shift in $\mu$K. The plot is an injection response, not measured cosmic-time
 transport or a likelihood scan over Bianchi families.}
 \label{fig:compression}
\end{figure}

\subsection{Minimal external controls}
The 2026 ELC release supplies a cleaned WMAP 94 GHz map, a cleaned Planck
100 GHz map, and a common 1\% mask \citep{Nofi2026}. We acquire exactly these
three pinned files, totalling 3,957,120 bytes. Source code establishes their
thermodynamic mK units and Galactic coordinates, which the FITS headers do not
fully specify; the headers do verify $N_{\rm side}=128$ and RING ordering.
Both delivered maps are smoothed to $1^\circ$. We fit the same native N128
pixel operator through $L=6,12$ and report delivered-map coefficients without
beam deconvolution. The masks were themselves derived using foreground
information, and the two maps share cleaning templates. The comparison is
therefore a processing control, not an independent cosmological experiment.
\input{tables/external.tex}
These data are not assigned the R156 FFP covariance or its rank probabilities.
Differences from the primary result combine cleaning, sky mask, beam and
estimator changes. Recent anomaly work already documents such dependencies
\citep{Herold2026}; the present panel tests the signed-carrier implementation.

An additional registered control uses the existing public Bianchi VII$_h$
temperature fixture \citep{McEwen2006}. Only its $\ell\le6$ projection is
propagated through Eq.~\eqref{eq:response}, at its fixed released orientation.
The common-only amplitude interval is $[\TemplateLower,\TemplateUpper]$
in multiples of that fixture. The paired region remains empty. No angular
search, high-multipole response, polarization likelihood or full-template
physical exclusion is inferred from this control.

\section{Interpretation for a tensor-based research program}
The carrier $x$ is the signed multipole field with its source and response.
The body gauge $Q$ identifies which residual vector is being measured, and
the source-conditioned exceedance $\Pi$ records its empirical tail, distinct
from the inclusive rank probability. Occupancy $F$ describes the positive
region under a specified measure. Their common dependence is retained rather
than interpreted as several independent tests. A physical transported
$G_F=F(t_2)-F(t_1)$ requires identified physical epochs and transport; it is
unmeasured here. An amplitude scan or product difference is not $G_F$.

The all-type homogeneous transport and photon/matter identifiability results
motivating this analysis concern a much richer operator than a single
temperature sky. The present data supply its low-order image. Lie-algebra
parameters, full angular drift, matter tilt, observer velocity and a temporal
generator cannot be recovered merely by retaining five tensor components.
The observational extension of the earlier theory is thus an explicitly
qualified inverse problem with a measured response, a finite residual law and
an identifiable parameter set. It is not a replacement of the original
geometry by a scalar anomaly ranking.

The paired discrepancy could arise from imperfections of several parts of the
residual experiment. These data do not identify the cause. Nor can a minimally
downloaded map repair the missing joint law for upstream cleaning errors. The
minimum budget in Eq.~\eqref{eq:budget} makes that limitation quantitative.
The exact common-bias invariance specifies what additional information a
physical analysis needs: an external bound or calibrated response for the
absolute common quadrupolar systematic, together with a justified residual
distribution under the proposed anisotropic sky.

\section{Conclusions}
The paired Planck experiment gives a finite common-only signed-quadrupole
region and an empty full common-shift region. Both are reproducible properties
of the stated response and residual bank. Their difference is explained by the
same-sky contrast, whose minimum required correction has been quantified in
coefficient norm and full-sphere RMS. Zero-threshold occupancy preserves a
useful geometric image but admits an unbounded quadrupole inverse in this
experiment, including when the actual octupole remains fixed. These findings
support a bounded observational-methods contribution. A cosmological shear
detection, a family classification, an observed time-transport result, or a
claim of first general covariance-based Bianchi inference is not supported.

\appendix
\section{Computational provenance and checks}
All main numerical values and tables are generated from the deposited
\texttt{RESULTS.json}; the external and projected-template controls have
separate result files. The archive contains source input hashes, paired ID
bindings, reconstructed signed carriers, fixed training/calibration IDs,
full covariances, rank scores, primal/dual certificates, source reuse and
execution receipts. No native simulation maps are redownloaded or multiplied
into extra sample units. The main stored sufficient scores occupy about
1.4 MB, excluding their small provenance manifests.

Validation covers signed harmonic synthesis against the original carrier,
parity of the octupole, normal-equation response, independent direct and Schur
profiling, rank rules including ties, singular-response failure, hard-case
radius optimization, change of temperature units, and input integrity. An
independent implementation solved the archived native system by singular-value
least squares and maximized the common region by constrained primal
optimization. Published digits agree. Higher grid resolution checks the
reported occupancies; it does not create an unproved error certification.

The data products and this analysis were selected retrospectively. The nominal
coverage theorem is explicitly conditional on the experimental law. The code
does not turn model assumptions, successful tests, or a compiled PDF into
evidence for physical anisotropy. Source paths, Git identities and exact
regeneration commands are provided with the accompanying computational package.

\bibliographystyle{unsrtnat}
\bibliography{references}
\end{document}
"""


def table(path,caption,label,headers,rows):
    text="\\begin{table}[tb]\n\\centering\\small\n\\caption{"+caption+"}\\label{"+label+"}\n"
    text+="\\begin{tabular}{"+"l"+"r"*(len(headers)-1)+"}\\toprule\n"
    text+=" & ".join(headers)+r" \\"+"\n\\midrule\n"
    text+="\n".join(" & ".join(row)+r" \\" for row in rows)
    text+="\n\\bottomrule\\end{tabular}\n\\end{table}\n"
    path.write_text(text)


def build(package):
    package=Path(package).resolve()
    r=json.loads((package/"RESULTS.json").read_text())
    e=json.loads((package/"EXTERNAL_CONTROL.json").read_text())
    t=json.loads((package/"TEMPLATE_CONTROL.json").read_text())
    paper=package/"paper"
    (paper/"figures").mkdir(parents=True,exist_ok=True)
    (paper/"tables").mkdir(exist_ok=True)
    p=r["fits"]["6"];a=r["angular_primary"]["fine"]
    numbers={"CommonRadius":f'{p["common_q5"]["maximum_norm"]["radius"]:.4f}',
             "CommonP":f'{p["common_q5"]["zero_p_inclusive"]:.4f}',
             "BBound":f'{p["common_q5"]["linear_integrated_B_norm_bound"]*1e5:.5f}',
             "JointMinimum":f'{p["joint_free5"]["minimum_score"]:.4f}',
             "JointCutoff":f'{p["joint_free5"]["cutoff"]:.5f}',
             "SolarMinimum":f'{p["solar_axis_differential_control"]["minimum_score"]:.4f}',
             "Correction":f'{p["joint_free5"]["minimum_contrast_correction"]["distance"]:.5f}',
             "CorrectionRMS":f'{p["joint_free5"]["minimum_contrast_correction"]["distance"]/np.sqrt(4*np.pi):.5f}',
             "ObservedF":f'{a["common_F"]:.5f}',"Flower":f'{a["F_interval"][0]:.5f}',"Fupper":f'{a["F_interval"][1]:.5f}',
             "DisagreePercent":f'{a["observed_disagreement_F"]*100:.3f}',
             "TemplateLower":f'{t["common_amplitude_interval"][0]:.3f}',"TemplateUpper":f'{t["common_amplitude_interval"][1]:.3f}'}
    (paper/"numbers.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k,v in numbers.items())+"\n")
    rows=[]
    for L in (3,4,6):
        for name,title in (("commander","Commander"),("smica","SMICA"),("common","Common")):
            q=r["fits"][str(L)][name+"_q5"]
            rows.append([str(L),title,f'{q["cutoff"]:.4f}',f'{q["zero_p_inclusive"]:.4f}',f'{q["maximum_norm"]["radius"]:.4f}'])
    table(paper/"tables/common.tex","Five-dimensional marginal confidence experiments. The maximum norm is in $\\mu$K. Primary fit: $L=6$.","tab:common",
          ["$L$","Carrier","Cutoff","$p(0)$","Maximum norm"],rows)
    rows=[]
    for key,title in (("joint_free5","10D, free common 5"),("joint_free12","24D, free common 12"),("joint_pure_quadrupole_in_24D","24D, pure common 5")):
        q=p[key];budget=q.get("minimum_contrast_correction")
        rows.append([title,f'{q["cutoff"]:.4f}',f'{q["minimum_score"]:.4f}',"Empty",f'{budget["distance"]:.5f}' if budget else "--"])
    table(paper/"tables/joint.tex","Paired confidence inversions at $L=6$. Last column: minimum differential coefficient correction in $\\mu$K, with a free common mean.","tab:joint",
          ["Experiment","Cutoff","Minimum","Region","$r_*$"],rows)
    rows=[]
    for L in (6,12):
        q=e["fits"][str(L)]
        rows.append([str(L),f'{q["product_q5_difference_norm_microK"]:.4f}',f'{q["F"][0]:.5f}',f'{q["F"][1]:.5f}',f'{100*q["disagreement_F"]:.3f}'])
    table(paper/"tables/external.tex","ELC WMAP 94 GHz and Planck 100 GHz same-sky control. Delivered-map coefficient difference is in $\\mu$K; no FFP rank is assigned.","tab:external",
          ["$L$","$\\|q_{94}-q_{100}\\|$","$F_{94}$","$F_{100}$","Disagree (\\%)"],rows)
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
    fig,axes=plt.subplots(1,2,figsize=(10,3.6),constrained_layout=True)
    q=p["common_q5"];center=np.array(q["center"]);cov=np.array(q["covariance_shape"])*q["budget"]
    indices=[0,3];sub=cov[np.ix_(indices,indices)]
    vals,vec=np.linalg.eigh(sub);ang=np.degrees(np.arctan2(vec[1,-1],vec[0,-1]))
    axes[0].add_patch(Ellipse(center[indices],2*np.sqrt(vals[-1]),2*np.sqrt(vals[0]),angle=ang,facecolor="#bedde9",edgecolor="#216a88",alpha=.8))
    axes[0].plot(*center[indices],"o",color="#216a88",label="Signed center")
    axes[0].plot(0,0,"+",color="#a53e36",ms=10,label="Zero signal")
    rad=1.2*np.sqrt(max(vals));axes[0].set_xlim(center[0]-rad,center[0]+rad);axes[0].set_ylim(center[3]-rad,center[3]+rad)
    axes[0].set(xlabel=r"$u_{20}$ [$\mu$K]",ylabel=r"$u_{22,c}$ [$\mu$K]",title="Common-only region: projection")
    axes[0].legend(frameon=False,fontsize=8)
    keys=["joint_free5","joint_free12","joint_pure_quadrupole_in_24D"]
    x=np.arange(3)
    axes[1].bar(x-.16,[p[k]["cutoff"] for k in keys],.32,label="Full-score cutoff",color="#216a88")
    axes[1].bar(x+.16,[p[k]["minimum_score"] for k in keys],.32,label="Profiled minimum",color="#a53e36")
    axes[1].set_yscale("log");axes[1].set_xticks(x,["10D / free 5","24D / free 12","24D / pure 5"])
    axes[1].set(ylabel="Dimensionless squared score",title="Full paired regions: empty")
    axes[1].set_ylim(10,15000)
    axes[1].legend(frameon=False,fontsize=8,loc="upper left")
    fig.savefig(paper/"figures/confidence.pdf");fig.savefig(paper/"figures/confidence.png",dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,3.6),constrained_layout=True)
    x=np.asarray(a["witness_amplitudes_microK"])
    axes[0].axhspan(*a["F_interval"],color="#bedde9",label="F acceptance interval")
    axes[0].plot(x,a["witness_F"],"o-",color="#a53e36");axes[0].axhline(.5,ls=":",color="grey")
    axes[0].set(ylabel="Full-sphere hot-area fraction F",title="Occupancy accepts the large shifts")
    axes[1].plot(x,np.array(a["witness_Q_squared"])/p["common_q5"]["cutoff"],"o-",color="#216a88")
    axes[1].axhline(1,ls="--",color="#a53e36");axes[1].set_yscale("log")
    axes[1].set(ylabel="Signed residual score / cutoff",title="Full tensor constrains amplitude")
    for ax in axes:
        ax.set_xscale("symlog",linthresh=50)
        ax.set_xlim(0,12000)
        ax.set_xticks([0,50,200,1000,10000],["0","50","200",r"$10^3$",r"$10^4$"])
        ax.minorticks_off()
        ax.set_xlabel(r"Subtracted quadrupole amplitude [$\mu$K]")
    fig.savefig(paper/"figures/compression.pdf");fig.savefig(paper/"figures/compression.png",dpi=160);plt.close(fig)
    (paper/"main.tex").write_text(TEX)
    (paper/"references.bib").write_text(BIB)
    command=["latexmk","-pdf","-interaction=nonstopmode","-halt-on-error","main.tex"] if shutil.which("latexmk") else None
    if command is None:raise RuntimeError("latexmk unavailable; no compiled-PDF claim")
    proc=subprocess.run(command,cwd=paper,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (package/"PAPER_BUILD.log").write_text(proc.stdout)
    log=(paper/"main.log").read_text(errors="replace") if (paper/"main.log").exists() else proc.stdout
    over=[float(x) for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)",log)]
    undefined=[line for line in log.splitlines() if re.search(r"undefined|multiply defined|not found",line,re.I)]
    generated={str(p.relative_to(paper)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paper.rglob("*") if p.is_file() and p.suffix in (".tex",".bib",".pdf",".png")}
    report={"command":command,"exit_code":proc.returncode,"max_overfull_pt":max(over,default=0.),
            "undefined_or_missing":undefined,"entrypoint":str(paper/"main.tex"),"outputs_sha256":generated,
            "figure_producer":"scripts/r179/build_paper.py","number_sources":["RESULTS.json","EXTERNAL_CONTROL.json","TEMPLATE_CONTROL.json"]}
    if proc.returncode==0:
        info=subprocess.run(["pdfinfo",str(paper/"main.pdf")],capture_output=True,text=True)
        report["pdfinfo"]=info.stdout
    (package/"PAPER_BUILD.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("outputs_sha256","pdfinfo")},indent=2))
    if proc.returncode or undefined:raise RuntimeError("paper build or reference audit failed")


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--package",required=True,type=Path)
    build(p.parse_args().package)


if __name__=="__main__":main()
