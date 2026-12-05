"""Physical Review D (revtex4-2) LaTeX template and audited BibTeX for R180.

All numerical macros, tables, and vector figures are injected strictly from
frozen R179 JSON artifacts without rerunning science fits or inventing
personal metadata. Author/affiliation/date/title metadata is injected from
externalized `author_metadata.tex` generated from `editorial_metadata.json`.
"""
from __future__ import annotations

DEFAULT_EDITORIAL_METADATA = {
    "schema": "r180.editorial_metadata.v1",
    "metadata_status": "UNPOPULATED_PLACEHOLDER_PENDING_OWNER_INPUT",
    "journal_profile": {
        "target_journal": "Physical Review D",
        "documentclass": "revtex4-2",
        "layout_mode": "prd_twocolumn_reprint",
        "class_options": ["aps", "prd", "reprint", "nofootinbib", "superscriptaddress", "floatfix"],
        "submission_performed": False,
    },
    "title": "Confidence regions for signed CMB tensors and their occupancy images",
    "date": "December 5, 2026",
    "authors": [],
    "placeholder_author": "Working manuscript (author and affiliation metadata pending owner specification)",
    "placeholder_affiliation": (
        "Editorial working package prepared from frozen R179 observational-methods "
        "evidence; no personal metadata invented"
    ),
    "acknowledgments": (
        "Numerical tables, macros, and vector figures in this editorial working draft "
        "are generated directly from frozen R179 observational-methods outputs "
        "(archived Planck PR3 native Commander--SMICA scores and the pinned 2026 ELC "
        "and Bianchi~$\\mathrm{VII}_h$ public controls) without modifying historical evidence or "
        "re-running Monte Carlo fits."
    ),
}

PRD_BIB = r"""@article{Bunn1996,
  author  = {Bunn, Emory F. and Ferreira, Pedro G. and Silk, Joseph},
  title   = {How Anisotropic Is Our Universe?},
  journal = {Phys. Rev. Lett.},
  volume  = {77},
  pages   = {2883--2886},
  year    = {1996},
  doi     = {10.1103/PhysRevLett.77.2883}
}

@article{Campanelli2007,
  author  = {Campanelli, Leonardo and Cea, Paolo and Tedesco, Luigi},
  title   = {Cosmic Microwave Background Quadrupole and Ellipsoidal Universe},
  journal = {Phys. Rev. D},
  volume  = {76},
  pages   = {063007},
  year    = {2007},
  doi     = {10.1103/PhysRevD.76.063007}
}

@article{Cea2020,
  author        = {Cea, Paolo},
  title         = {Confronting the Ellipsoidal Universe to the {Planck} 2018 Data},
  journal       = {Eur. Phys. J. Plus},
  volume        = {135},
  pages         = {150},
  year          = {2020},
  eprint        = {1909.05111},
  archivePrefix = {arXiv}
}

@article{Saadeh2016,
  author  = {Saadeh, Daniela and Feeney, Stephen M. and Pontzen, Andrew and Peiris, Hiranya V. and McEwen, Jason D.},
  title   = {A framework for testing isotropy with the cosmic microwave background},
  journal = {Mon. Not. R. Astron. Soc.},
  volume  = {462},
  pages   = {1802--1811},
  year    = {2016},
  doi     = {10.1093/mnras/stw1731}
}

@article{SaadehPRL,
  author  = {Saadeh, Daniela and Feeney, Stephen M. and Pontzen, Andrew and Peiris, Hiranya V. and McEwen, Jason D.},
  title   = {How Isotropic is the Universe?},
  journal = {Phys. Rev. Lett.},
  volume  = {117},
  pages   = {131302},
  year    = {2016},
  doi     = {10.1103/PhysRevLett.117.131302}
}

@article{Tedesco2026,
  author  = {Tedesco, Luigi},
  title   = {A Quantitative Framework for Testing the {Hubble} Tension in a {Bianchi} Type {I} Cosmological Background},
  journal = {Universe},
  volume  = {12},
  number  = {8},
  pages   = {232},
  year    = {2026},
  doi     = {10.3390/universe12080232}
}

@misc{TedescoNovember,
  author = {Tedesco, Luigi},
  title  = {From the {CMB} Quadrupole to Weak-Lensing {B}-Modes: A Multi-Epoch Consistency Test of the Ellipsoidal Universe},
  year   = {2026},
  note   = {Preprint, posted 25 November 2026; not peer reviewed},
  url    = {https://www.preprints.org/manuscript/202611.2620}
}

@article{PlanckI,
  author  = {{Planck Collaboration}},
  title   = {{Planck} 2018 results. {I}. {Overview} and the cosmological legacy of {Planck}},
  journal = {Astron. Astrophys.},
  volume  = {641},
  pages   = {A1},
  year    = {2020},
  doi     = {10.1051/0004-6361/201833880}
}

@article{PlanckIV,
  author  = {{Planck Collaboration}},
  title   = {{Planck} 2018 results. {IV}. {Diffuse} component separation},
  journal = {Astron. Astrophys.},
  volume  = {641},
  pages   = {A4},
  year    = {2020},
  doi     = {10.1051/0004-6361/201833881}
}

@article{PlanckVII,
  author  = {{Planck Collaboration}},
  title   = {{Planck} 2018 results. {VII}. {Isotropy} and statistics of the {CMB}},
  journal = {Astron. Astrophys.},
  volume  = {641},
  pages   = {A7},
  year    = {2020},
  doi     = {10.1051/0004-6361/201935201}
}

@article{Dufour2006,
  author  = {Dufour, Jean-Marie},
  title   = {{Monte Carlo} tests with nuisance parameters: A general approach to finite-sample inference and nonstandard asymptotics},
  journal = {J. Econometrics},
  volume  = {133},
  pages   = {443--477},
  year    = {2006},
  doi     = {10.1016/j.jeconom.2005.06.007}
}

@inproceedings{Messoudi2022,
  author    = {Messoudi, Soundouss and Destercke, S{\'e}bastien and Rousseau, Sylvain},
  title     = {Ellipsoidal conformal inference for Multi-Target Regression},
  booktitle = {Proceedings of the Eleventh Symposium on Conformal and Probabilistic Prediction with Applications},
  series    = {Proceedings of Machine Learning Research},
  volume    = {179},
  pages     = {294--306},
  year      = {2022},
  url       = {https://proceedings.mlr.press/v179/messoudi22a.html}
}

@article{Novaes2016,
  author  = {Novaes, C. P. and Bernui, A. and Marques, G. A. and Ferreira, I. S.},
  title   = {Local analyses of {Planck} maps with {Minkowski} functionals},
  journal = {Mon. Not. R. Astron. Soc.},
  volume  = {461},
  pages   = {1363--1373},
  year    = {2016},
  doi     = {10.1093/mnras/stw1427}
}

@article{Nofi2026,
  author  = {Nofi, Hayley C. and Addison, Graeme E. and Bennett, Charles L. and Herold, Laura and Weiland, J. L.},
  title   = {Nearly Full-Sky Low-Multipole Cosmic Microwave Temperature Anisotropy: {I}. {Foreground} Cleaned Maps},
  journal = {Astrophys. J.},
  volume  = {1005},
  pages   = {144},
  year    = {2026},
  doi     = {10.3847/1538-4357/ae685f}
}

@article{Herold2026,
  author  = {Herold, Laura and Addison, Graeme E. and Bennett, Charles L. and Nofi, Hayley C. and Weiland, J. L.},
  title   = {Nearly Full-Sky Low-Multipole Cosmic Microwave Background Temperature Anisotropy: {III}. {CMB} Temperature Anomalies},
  journal = {Astrophys. J.},
  volume  = {1005},
  pages   = {146},
  year    = {2026},
  doi     = {10.3847/1538-4357/ae6860}
}

@article{McEwen2006,
  author  = {McEwen, Jason D. and Hobson, Michael P. and Lasenby, Anthony N. and Mortlock, Daniel J.},
  title   = {Non-{Gaussianity} detections in the {Bianchi} {$\mathrm{VII}_h$} corrected {WMAP} one-year data made with directional spherical wavelets},
  journal = {Mon. Not. R. Astron. Soc.},
  volume  = {369},
  pages   = {1858--1868},
  year    = {2006},
  doi     = {10.1111/j.1365-2966.2006.10434.x}
}
"""


def render_main_tex(*, class_options: list[str], twocolumn: bool, acknowledgments: str) -> str:
    opts = ",".join(class_options)
    fig_env = "figure*" if twocolumn else "figure"
    fig_pos = "tb" if twocolumn else "htb"
    return (
        f"\\documentclass[{opts}]{{revtex4-2}}\n"
        r"""
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{graphicx}
\usepackage{microtype}
\usepackage{xcolor}
\usepackage{xurl}
\usepackage[colorlinks=true,linkcolor=blue!60!black,citecolor=blue!60!black,urlcolor=blue!60!black]{hyperref}

\newcommand{\uK}{\,\mu\mathrm{K}}
\newcommand{\tr}{\operatorname{tr}}
\newtheorem{proposition}{Proposition}

\input{numbers.tex}

\begin{document}

\input{author_metadata.tex}

\begin{abstract}
We compare a signed low-multipole cosmic microwave background (CMB) temperature carrier with its zero-threshold sky-area occupancy image within a single response-qualified Planck PR3 experiment. The analysis uses 300 paired Commander--SMICA CMB-plus-noise realizations, preserving their common sky and cross-covariance structure. A training covariance on 150 even realization IDs and a disjoint finite-rank calibration on 150 odd IDs define simultaneous confidence regions for deterministic quadrupole shifts. In the five-dimensional arithmetic-common experiment at primary fit cutoff $L=6$, the zero shift is compatible ($p=\CommonPFrac$) and the maximum accepted coefficient norm is $\CommonRadius\uK$; under a specified leading-order fixed-axis Bianchi-I endpoint dictionary this translates to a dimensionless integrated-shear Frobenius norm $\|B\|_F \le \BBound\times 10^{-5}$. In contrast, the full paired 10D common-shift confidence region is empty: its profiled minimum is $\JointMinimum$, well above the full-score cutoff $\JointCutoff$, and allowing a free common octupole in 24D still yields an empty region (minimum $\JointFreeTwelveMin$ vs.\ cutoff $\JointFreeTwelveCut$). The smallest deterministic differential quadrupole correction that restores joint compatibility in this fixed metric is $r_* = \Correction\uK$ in coefficient norm, or $\CorrectionRMS\uK$ full-sphere root-mean-square ($\CorrectionHalfRMS\uK$ per map under an equal opposite split); this quantifies a discrepancy budget for the adopted residual experiment rather than an inferred foreground. Conversely, the calibrated candidatewise hot-area interval $[\Flower,\Fupper]$ contains $1/2$ (observed common $F=\ObservedF$), and we prove that its continuum inverse under $F(q_0-\theta+O)$ is unbounded in $\|\theta\|_2$ even with an arbitrary fixed octupole $O$, corroborated by a separate finite-grid dominance witness. A pinned 2026 WMAP--Planck low-resolution ELC release supplies an uncalibrated same-sky processing control, and an $\ell\le 6$ projected Bianchi $\mathrm{VII}_h$ fixture provides a registered-orientation temperature control. These results clarify the observational roles and limits of retaining the signed carrier, its confidence body, and its occupancy image; they do not establish physical cosmic shear, a Bianchi family, or measured cosmic-time transport $G_F$.
\end{abstract}

\maketitle

\section{Question and relation to earlier work}
\label{sec:intro}

An anisotropic temperature field carries signs, directions, and inter-mode correlations that may be lost when replaced by a scalar magnitude or area summary. Here the physical question is which additive homogeneous-redshift quadrupoles are compatible with a specified low-multipole observational experiment. The methodological question is whether the same finite data permit a finite amplitude bound when the acceptance rule for each trial shift uses only its single residual hot-area fraction $F(x-\theta)$ (noting that evaluating $F(x-\theta)$ still retains the signed carrier $x$). A companion consistency question is whether two component-separated products of the same observed sky admit \emph{any} common deterministic shift under their paired simulation law.

All ingredients build on established methodology. Deterministic Bianchi templates and simulated anisotropy limits were studied with COBE \citep{Bunn1996}, and ellipsoidal-universe analyses fitted quadrupolar endpoints to WMAP and Planck data \citep{Campanelli2007,Cea2020}. Full signed-template likelihoods, injection tests, and the information lost by power-only compression are explicit in \citet{Saadeh2016,SaadehPRL}. A covariance penalty on five integrated-shear quadrupole coefficients was proposed in \citet{Tedesco2026}, and a subsequent non-peer-reviewed preprint discusses a signed common-history model including a stochastic primordial quadrupole and multiple observables \citep{TedescoNovember}. Finite-rank Monte Carlo tests and ellipsoidal conformal regions have direct statistical precedents \citep{Dufour2006,Messoudi2022}, and zero-threshold excursion area is the classical Minkowski functional $V_0(0)$ \citep{Novaes2016}. Recent multi-release low-multipole studies already document the sensitivity of anomalies to cleaning and sky-cut choices \citep{Nofi2026,Herold2026}.

Accordingly, general signed likelihoods, covariance weighting, rank inversion, and zero-threshold area are not claimed as new, nor is the product contrast discrepancy itself rediscovered here (it was already noted in the preceding archival reduction). The bounded contribution of this study is the unified comparison within one source-qualified experiment: (i) a finite common-only signed-tensor confidence body, (ii) an empty full paired common-shift region, (iii) the exact minimum deterministic differential correction $r_*$ required to restore joint compatibility, (iv) a constructive fixed-octupole witness showing unboundedness of the candidatewise residual-$F$ acceptance inverse, and (v) explicit response, residual-law, and common-bias confounding conditions.

\section{Physical carrier and observational experiment}
\label{sec:experiment}

\subsection{From homogeneous photon transport to a signed quadrupole}
We use signature $(-,+,+,+)$, proper time $t$, and an orthonormal frame of geodesic homogeneous normal observers. Let $k^a$ denote the photon propagation direction and $n^a = -k^a(t_o)$ the observed sourceward sky direction. Along a prescribed collisionless homogeneous ray history,
\begin{align}
  \frac{d\log E}{dt} &= -H - \sigma_{ab}k^a k^b, \nonumber \\
  \delta\log T(n) &= -\!\int_{t_e}^{t_o}\!\sigma_{ab}(t)k^a(t,n)k^b(t,n)\,dt,
  \label{eq:transport}
\end{align}
subtracting isotropic expansion and assuming isotropic blackbody emission on the emission surface. In a general curved Bianchi spacetime the direction history $k^a(t,n)$ must be transported by the geometry; replacing $k(t,n)$ with a constant vector is invalid outside fixed-axis flat space.

For a fixed-axis Bianchi~I line element,
\begin{equation}
  ds^2 = -c^2 dt^2 + a^2(t)\!\sum_{i=1}^{3} e^{2\beta_i(t)}(dx^i)^2,
  \;\; \sum_{i=1}^{3} \beta_i = 0,
  \label{eq:bianchi1}
\end{equation}
conserved spatial covectors yield
\begin{align}
  \frac{T(n)}{\bar T} &= \bigl[n^{\mathsf T} e^{2B} n\bigr]^{-1/2},
  \qquad B = \int_{t_e}^{t_o}\sigma\,dt, \nonumber \\
  \frac{\delta T(n)}{\bar T} &= -n^{\mathsf T} B n + O(\|B\|^2),
  \label{eq:endpoint}
\end{align}
where $\bar T = T_e a(t_e)/a(t_o)$ is the background-redshifted emission temperature (not the nonlinear angular average of $T(n)$) and $B$ is a dimensionless symmetric trace-free (STF) integrated shear---an endpoint integral, not the present value of $\sigma/H$. In the real orthonormal Condon--Shortley basis ordered $m=0,\sqrt{2}\,\Re Y_{\ell 1},\sqrt{2}\,\Im Y_{\ell 1},\ldots$, write the quadrupole vector as $u\in\mathbb{R}^5$ in $\mu\mathrm{K}$. Evaluating the fourth spherical moment gives the exact leading-order isometry
\begin{equation}
  \|u\|_2^2 = T_\mu^2 \frac{8\pi}{15}\tr(B^2), \qquad
  T_\mu = 2.7255\times 10^6\uK.
  \label{eq:isometry}
\end{equation}
This physical dictionary applies strictly at leading order under the stated emission and propagation law. Translating a released map does not calibrate an anisotropy-dependent change in the stochastic CMB or upstream foreground cleaning. Physical matter tilt (changing the matter congruence and kinetic stress) and a passive endpoint observer boost (changing the observer tetrad and sky measure) are distinct physical quantities; neither is fitted here, nor is any product contrast attributed to either.

\subsection{Native scores, response operator, and sample identity}
The primary inputs are archived native-$N_{\mathrm{side}}=2048$ normal-equation scores for Planck PR3 Commander and SMICA retaining temperature modes through $\ell=6$, separate CMB and noise arms, and a manifest binding all 300 paired realization IDs (\texttt{00000}--\texttt{00299}). The common binary temperature mask retains a pixel fraction $\MaskKeepFrac$. The linear reduction fits monopole, dipole, and all multipoles through cutoff $L$ jointly before dividing each retained harmonic by its released product beam and pixel window. We designate $L=6$ as primary and retain $L=3,4$ as fixed sensitivity checks.

Let $G$ hold the synthesized-column normal equations with injected modes as rows. For a perturbation $c$ supported through $\ell\le 6$, the downstream operator response is
\begin{equation}
  H_{p,L}c = R_{p,L}^{-1} G_{LL}^{-1} G_{:,L}^{\mathsf T} D_p c,
  \label{eq:response}
\end{equation}
where $D_p$ applies the released beam--pixel transfer and $R_{p,L}$ applies the matching output deconvolution. Pure $\ell=2,3$ injections recover the signed carrier to floating-point precision in every registered fit. This tests the specified downstream released-map operator; it does not establish the upstream response of foreground separation, masking, or inpainting \citep{PlanckIV}. Higher simulated multipoles are already present inside the FFP10 realizations through the native mask, whereas any newly injected template carrying power above $\ell=6$ requires explicit propagation beyond the cached 49-column matrix.

Each paired row represents one common simulated sky per ID: Commander and SMICA are correlated cleanings of the same sky, not two independent cosmological realizations. The simulation bank contains CMB-plus-noise arms and supplies no independently sampled foreground-cleaning error distribution for the real sky \citep{PlanckIV,PlanckVII}.

\section{Finite-simulation confidence regions and paired consistency}
\label{sec:methods}

\subsection{Split training, finite-rank calibration, and coverage}
For a specified response $A$, consider the additive translation model
\begin{equation}
  y = A\theta + Z.
  \label{eq:experiment}
\end{equation}
The 150 even-indexed IDs train a sample mean $\mu$ and covariance $S$ (denominator $149$). The disjoint 150 odd-indexed IDs calibrate the quadratic residual score $T(z)=(z-\mu)^{\mathsf T} S^{-1}(z-\mu)$. Let $t = T_{(144)}$ denote the 144th ascending held-out score; the inverted confidence set is
\begin{equation}
  \mathcal{C}(y) = \{\theta : T(y - A\theta) \le t\}.
  \label{eq:region}
\end{equation}
Conditional on the training split, exchangeability of the 150 calibration residuals and a new target residual guarantees coverage at least $144/151 \approx 0.95364$ marginally over the calibration sample and new target, conservatively under ties \citep{Dufour2006,Messoudi2022}. This is neither coverage conditional on realized calibrators, nor a Bayesian posterior probability for our sky, nor a guarantee against unmodeled foregrounds. The inclusive finite-rank test value is
\begin{equation}
  p(\theta) = \frac{1 + \#\{i : T(Z_i) \ge T(y - A\theta)\}}{151},
  \label{eq:pvalue}
\end{equation}
distinct from the strict empirical tail exceedance $\Pi$, and bounded below by the finite resolution floor $1/151$.

Because the archive and its contrast anomaly were known prior to this stage, the frozen rule carries the stated repeated-experiment property, whereas the retrospective research path has no newly established post-selection guarantee. We do not select a favorable $L$, product, orientation, or tail after inspecting outcomes, and we do not count calibrators below their own order statistic as real-sky validation.

\subsection{Exact common--contrast Schur decomposition}
Centering by training means, form $j=(y_C+y_S)/2$ and $d=y_C-y_S$, and estimate $J=\operatorname{Cov}(j)$, $E=\operatorname{Cov}(d)$, $K=\operatorname{Cov}(j,d)$, $V=J-KE^{-1}K^{\mathsf T}$, and $z=j-KE^{-1}d$ directly from transformed paired training rows to avoid subtractive cancellation. When responses are equalized on the signal subspace, a common signal $G\theta$ produces zero contrast and block elimination yields the exact algebraic identity
\begin{equation}
  T_\theta = d^{\mathsf T} E^{-1} d + (z - G\theta)^{\mathsf T} V^{-1}(z - G\theta),
  \label{eq:schur}
\end{equation}
without assuming Gaussian conditional independence. When $G=I$, the minimum score over all common shifts is $m = d^{\mathsf T} E^{-1} d$. If $m > t$, the joint common-shift region $\mathcal{C}(y)$ is \emph{empty}: no orientation, shape, or amplitude of a common signal can restore compatibility. The marginal arithmetic-common experiment instead uses $(J, j)$ with its own cutoff $t_j$; a nonempty common-only region does not repair joint incompatibility.

For a pure five-component quadrupole embedded in a 24D paired $\ell=2,3$ readout, $G=[I_5,0]^{\mathsf T}$, so the profiled minimum adds an extra nonnegative common-octupole residual. For general $A$ with Cholesky factor $S=LL^{\mathsf T}$, whitened response $D=L^{-1}A$, and $b=L^{-1}(y-\mu)$,
\begin{equation}
  m = \|(I - D D^+)b\|_2^2,\qquad
  T_\theta = m + \|D(\theta - D^+ b)\|_2^2.
  \label{eq:projection}
\end{equation}
Rank-deficient responses leave an unbounded cylinder along $\ker D$. A standalone goodness-of-fit rank for $m$ profiles every odd calibration row identically and is distinct from the full-score cutoff $t$ that defines Eq.~\eqref{eq:region}.

\subsection{Maximum norm, minimum discrepancy budget, and common-bias confounding}
Any nonempty full-rank ellipsoid $\mathcal{C}(y) = \{a + Hu : \|u\|_2 \le 1\}$ with $P = H^{\mathsf T} H$ and $g = H^{\mathsf T} a$ obeys the trust-region dual bound
\begin{align}
  \sup_{\theta\in\mathcal{C}(y)} \|\theta\|_2^2
  &\le \|a\|_2^2 + \lambda + g^{\mathsf T}(\lambda I - P)^{-1} g, \nonumber \\
  &\qquad \text{for all } \lambda > \lambda_{\max}(P),
  \label{eq:dual}
\end{align}
with exact equality at the secular solution (and explicit handling of the top-eigenspace hard case). Our nondimensionalized solver checks both primal feasibility and the primal--dual gap and agrees with independent constrained primal optimization.

When a free common mean fails ($m > t$), the smallest deterministic differential correction $d - e$ that brings the paired contrast onto the same fixed-$t$ ellipsoid boundary is
\begin{equation}
  r_* = \min_{e^{\mathsf T} E^{-1} e \le t} \|d - e\|_2.
  \label{eq:budget}
\end{equation}
In an eigenbasis of $E$ with eigenvalues $\lambda_i$, the unique minimizer satisfies $e_i = d_i \lambda_i / (\lambda_i + \eta)$ with $\eta > 0$ meeting $e^{\mathsf T} E^{-1} e = t$. This is a deterministic distance in a fixed metric, not a fitted foreground variance or contaminant detection. Equal opposite corrections to the two maps require $r_*/2$ per map (or $r_*/(2\sqrt{4\pi})$ in full-sphere RMS). Independently, any arbitrary common systematic quadrupole $b_{\mathrm{sys}}$ is exactly confounded with $\theta$, since $(\theta, b_{\mathrm{sys}}) \mapsto (\theta + h, b_{\mathrm{sys}} - h)$ leaves every product unchanged; product agreement alone cannot bound $b_{\mathrm{sys}}$.

\section{What zero-threshold occupancy retains}
\label{sec:occupancy}

Define the full-sphere strict hot-area occupancy fraction
\begin{equation}
  F(x) = \frac{1}{4\pi}\int_{S^2} \mathbf{1}\{x(n) > 0\}\,d\Omega.
  \label{eq:occupancy}
\end{equation}
In the numerical experiment we evaluate $F$ on fixed Gauss--Legendre--azimuth grids using the two-sided deviation score $|F - 1/2|$, applying the exact same grid to calibration rows and candidate shifts. Doubling grid resolution provides a numerical sensitivity check rather than a certified continuum integration bound.

\begin{proposition}
\label{prop:occupancy}
Fix any octupole $O$, any measured quadrupole $q_0$, and allow an unrestricted five-component additive quadrupole $\theta$. If an occupancy acceptance interval contains $1/2$, its continuum inverse under candidatewise residual evaluation $F(q_0 - \theta + O)$ is unbounded in $\|\theta\|_2$.
\end{proposition}

\begin{proof}
Set $Q(n) = n_x^2 - n_y^2$. Continuous proper rotation about the $z$ axis through $\pi/2$ maps $Q$ to $-Q$. For every $\lambda > 0$, odd antipodal parity of $O$ and even parity of $Q$ yield $F(\lambda Q + O) + F(-\lambda Q + O) = 1$. Because nonzero finite spherical harmonic fields have zero-area nodal sets, $F$ varies continuously along the rotation path by dominated convergence, so some rotation $R_\lambda$ satisfies $F(\lambda Q_{R_\lambda} + O) = 1/2$. Setting $\theta = q_0 - \lambda Q_{R_\lambda}$ gives $\|\theta\|_2 \to \infty$ as $\lambda \to \infty$ while every residual attains $F = 1/2$ and is accepted.
\end{proof}

When $1/2$ lies strictly inside the acceptance interval, a fixed quadrupole direction also suffices since $F(x - \lambda Q) \to 1/2$. Separately, on the discrete numerical quadrature grid, choosing a rotated $Q$ with no nodal samples on the grid produces an explicit finite dominance threshold ($\GridDominanceAmp\uK$ on the fine grid) above which every pixel attains its limiting sign and the discretized weighted fraction equals $1/2$ to summation precision. Proposition~\ref{prop:occupancy} is a statement about the additive linear coefficient model; it neither extends weak-shear linearization to large physical anisotropy nor implies failure for full vectors of Minkowski functionals or fixed-orientation one-parameter templates.

Crucially, candidatewise evaluation of $F(x-\theta)$ still requires retaining the signed carrier $x$ to form each shifted residual, so archiving only the scalar $F(x)$ at $\theta=0$ would not reconstruct this test. Likewise, candidatewise acceptance by a single residual $F$ is distinct from the full translated quadratic family $T(y-A\theta)$ (whose differences $T(y-A\theta) - T(y+A\theta) = -4\theta^{\mathsf T} A^{\mathsf T} S^{-1}(y-\mu)$ recover signed projections), and Proposition~\ref{prop:occupancy} does not claim that the entire translated function $\theta \mapsto F(x-\theta)$ carries no amplitude information. Naming these dependent views never increases the Fisher information of the underlying likelihood.

\section{Observed results}
\label{sec:results}

\subsection{Finite common-only region and empty joint regions}
\input{tables/common.tex}

Table~\ref{tab:common} summarizes the five-dimensional marginal and arithmetic-common experiments across $L \in \{3,4,6\}$. At the primary cutoff $L=6$, the arithmetic-common confidence region has cutoff $\CommonCutoff$, includes $\theta = 0$ with inclusive $p = \CommonPFrac$ ($\CommonP$), and admits a maximum coefficient norm of $\CommonRadius\uK$. Via Eq.~\eqref{eq:isometry}, this translates conditionally under the leading-order fixed-axis Bianchi-I endpoint dictionary to $\|B\|_F \le \BBound \times 10^{-5}$. This endpoint integral cannot be compared numerically with bounds on present-day $\sigma/H$ without specifying a shear history, nor does it constitute a foreground-robust real-sky confidence limit.

\input{tables/joint.tex}

Table~\ref{tab:joint} reports the full paired inversions at $L=6$, and Fig.~\ref{fig:confidence} contrasts the two-coordinate projection of the nonempty common-only region with the empty paired inversions. Allowing an arbitrary common 5D quadrupole yields minimum score $\JointMinimum$ against full cutoff $\JointCutoff$, leaving an empty region. Allowing an arbitrary 12D common $\ell=2,3$ shift in 24D yields minimum $\JointFreeTwelveMin$ against cutoff $\JointFreeTwelveCut$, and embedding a pure common 5D quadrupole inside the 24D readout raises the minimum to $\JointPureFiveMin$; all three paired regions are empty. Profiled ranks hit the finite calibration floor $1/151$, which does not support extrapolation to smaller tails or Gaussian sigma equivalents. The minimum deterministic differential quadrupole correction is $r_* = \Correction\uK$ in coefficient norm ($\CorrectionRMS\uK$ full-sphere RMS; $\CorrectionHalfRMS\uK$ per map if split equally in opposite directions). By Eq.~\eqref{eq:schur}, no search over common shear orientations can resolve this contrast-driven incompatibility.

As an exploratory kinematic sensitivity check, we additionally allow a free signed differential pure quadrupole coaxial with the published Solar CMB dipole $(l,b)=(264.021^\circ, 48.253^\circ)$ \citep[Table~2]{PlanckI}. Profiling this extra axis lowers the 10D minimum only from $\JointMinimum$ to $\SolarMinimum$, still well above $\JointCutoff$. This map-space diagnostic tests one delivered pure axisymmetric shape; it neither fits a physical velocity nor excludes full Lorentz aberration/deboosting, physical matter tilt, beam asymmetry, or general cleaning residuals.

\begin{"""
        + fig_env
        + "}["
        + fig_pos
        + r"""]
  \centering
  \includegraphics[width=\textwidth]{figures/confidence.pdf}
  \caption{Left: two-coordinate projection $(u_{20}, u_{22,c})$ of the primary $L=6$ five-dimensional arithmetic-common confidence region showing the signed center and zero shift. Right: profiled minimum joint scores compared against full-score calibrated cutoffs on a logarithmic scale for the three paired $L=6$ inversions in Table~\ref{tab:joint}. The common-only projection discards the product contrast and does not supersede the empty paired regions. Curves and bars are generated directly from frozen R179 \texttt{RESULTS.json}.}
  \label{fig:confidence}
\end{"""
        + fig_env
        + r"""}

\subsection{Occupancy, directional support, and paired disagreement}
The primary common $\ell=2,3$ carrier has hot-area fraction $F = \ObservedF$, lying well inside the calibrated acceptance interval $[\Flower, \Fupper]$. Because $1/2$ lies strictly inside this interval, Proposition~\ref{prop:occupancy} and the discrete grid witness ($\GridDominanceAmp\uK$) establish that arbitrarily large quadrupolar shifts remain accepted by the candidatewise $F$ rule. Figure~\ref{fig:compression} traces a registered fixed quadrupole direction from $0$ to $10^4\uK$ with the observed octupole held fixed: the candidatewise occupancy stays accepted across the entire range, whereas the full signed quadratic score rejects amplitudes outside the confidence ellipsoid.

Commander and SMICA disagree in temperature sign over $\DisagreePercent\%$ of the reconstructed $\ell=2,3$ sphere (paired simulated rank $1/151$). This is a second dependent view of the same paired contrast and cannot be multiplied into an independent significance. Because the 5D common confidence ellipsoid contains $\theta = 0$, its simultaneous directional support band certifies zero strictly positive and zero strictly negative sky fraction; observed hot patches are distinct from a sign-certified deterministic signal.

\begin{"""
        + fig_env
        + "}["
        + fig_pos
        + r"""]
  \centering
  \includegraphics[width=\textwidth]{figures/compression.pdf}
  \caption{Response to subtracting a registered fixed quadrupole direction from the observed $L=6$ common carrier while keeping the observed octupole fixed. Left: full-sphere hot-area fraction $F$ and its calibrated acceptance band $[\Flower,\Fupper]$ (shaded). Right: full signed quadratic residual score normalized by its calibrated cutoff $\CommonCutoff$. This compares inverse sets of the same carrier under different summaries; it is not measured cosmic-time transport $G_F$ or a Bianchi family likelihood scan.}
  \label{fig:compression}
\end{"""
        + fig_env
        + r"""}

\subsection{Minimal external same-sky and projected-template controls}
Three pinned public files from the 2026 External Linear Combination (ELC) release \citep{Nofi2026} (WMAP 94\,GHz, Planck 100\,GHz, and the 1\% mask, totaling $\ELCAcqBytes$ bytes at verified Git-blob identities) provide a separate same-sky processing control. Pinned author code establishes Galactic coordinates and thermodynamic $\mathrm{mK}$ units (converted to $\mu\mathrm{K}$), while FITS headers confirm $N_{\mathrm{side}}=128$ RING storage; both maps carry $1^\circ$ smoothing and are fitted with the same native N128 operator through $L=6,12$ without beam deconvolution, yielding delivered quadrupole differences of $\ELCLSixDiff\uK$ at $L=6$ and $\ELCLTwelveDiff\uK$ at $L=12$, with $\ELCDisagreePct\%$ sign disagreement at $L=6$ (Table~\ref{tab:external}). Because the maps share cleaning templates and a data-derived mask on the same sky, we neither borrow the R156 FFP10 covariance nor treat them as independent skies.

\input{tables/external.tex}

As a registered-orientation template control, we also propagate the $\ell\le 6$ projection of the pinned public Bianchi $\mathrm{VII}_h$ temperature fixture \citep{McEwen2006} through Eq.~\eqref{eq:response}. The common-only amplitude interval is $[\TemplateLower, \TemplateUpper]$ fixture units while the paired region remains empty. Because $\TemplateOmittedPct\%$ of the fixture's total power lies above $\ell=6$, this serves strictly as a truncated, fixed-orientation temperature control rather than a full-template or family-wide shear bound.

\section{Interpretation for a tensor-based research program}
\label{sec:interpretation}

Within the typed five-view representation $(x,\allowbreak Q,\allowbreak \Pi,\allowbreak F,\allowbreak G_F)$, the signed multipole carrier $x$ retains directional and cross-product structure; $Q$ specifies the residual body gauge (distinguishing marginal common-only from paired joint bodies); $\Pi$ records source-conditioned empirical exceedance (distinct from inclusive rank $p$); and $F$ measures positive-region occupancy under a declared angular measure. All views are dependent projections of the same observation and are never combined into summed significances. A physical transported change $G_F = F(t_2) - F(t_1)$ requires identified physical epochs and transport dynamics; it is unmeasured here, and neither product contrasts, fit-cutoff changes, nor amplitude scans supply $G_F$.

The broader homogeneous Bianchi photon-transport and Einstein--Vlasov identifiability theorems operate on a much richer operator (full angular drift and time jets in an identified Fermi triad) than a single observed CMB temperature sky. A five-component low-multipole carrier cannot recover Lie-algebra parameters, matter tilt, observer boost, or global Bianchi family membership. Quantitatively, Eq.~\eqref{eq:budget} and the exact common-bias invariance $(\theta,b_{\mathrm{sys}})\mapsto(\theta+h,b_{\mathrm{sys}}-h)$ specify the minimal upstream inputs required for any future physical upgrade: a calibrated upstream response and common-bias model together with the appropriate anisotropic stochastic residual law.

\section{Conclusions}
\label{sec:conclusions}

On the archived native Planck PR3 Commander--SMICA experiment, signed-tensor confidence inversion yields a finite common-only quadrupole region ($\|\theta\|_2 \le \CommonRadius\uK$, zero compatible) and an empty full paired common-shift region in both 10D and 24D, with an exact minimum deterministic differential correction $r_* = \Correction\uK$ ($\CorrectionRMS\uK$ full-sphere RMS). Candidatewise acceptance using only the single residual hot-area fraction $F(x-\theta)$ admits an unbounded quadrupole inverse even with the observed octupole held fixed. Together with the uncalibrated 2026 ELC same-sky control and the truncated $\mathrm{VII}_h$ control, these results establish a bounded observational-methods contribution. Decisive cosmological novelty, physical cosmic shear detection, Bianchi family classification, and measured cosmic-time transport $G_F$ are not supported by these data.

\begin{acknowledgments}
"""
        + acknowledgments
        + r"""
\end{acknowledgments}

\appendix
\section{Computational provenance and frozen-evidence checks}
\label{app:provenance}

All numerical macros, tables, and vector figures in this editorial working package are generated deterministically from the frozen R179 JSON records (\path{RESULTS.json}, \path{EXTERNAL_CONTROL.json}, \path{TEMPLATE_CONTROL.json}, and \path{ACQUISITION.json}) and the pinned R156 \path{GRAM.npz} mask summary after SHA-256 verification against \path{R179/MANIFEST.json}. No native N2048 simulation maps (724.8\,GB) are reprocessed or redownloaded; the archived sufficient scores occupy $\approx 1.4\,\mathrm{MB}$. Prior R179 validation covered signed harmonic synthesis, octupole parity, normal-equation response identity, independent direct and Schur profiling, finite-rank tie rules, singular-response handling, hard-case radius optimization, temperature-unit invariance, independent SLSQP replay from raw J1 scores, and pinned public-file integrity. Because the archive was selected retrospectively, nominal coverage remains conditional on the stated simulation law; passing code tests, manifests, or a clean PDF build does not certify physical anisotropy or external priority.

\section*{Data and code availability}
The editorial build script (\path{scripts/r180/build_editorial_paper.py}), externalized metadata configuration (\path{editorial_metadata.json}), frozen R179 source bindings (\path{FROZEN_SOURCE_BINDING.json}), and regression tests (\path{tests/r180/}) are tracked alongside the frozen R179 computational archive in the canonical repository checkpoint. Public external controls derive from the pinned \path{hnofi/ELC_Paper1} commit (\path{631a16d926abdd738e6dc5f4eff6e6a72fb11963}) and the pinned \path{astro-informatics/bianchi} fixture commit (\path{1c90b9867b96eedf93983e33de72b3394f39d58e}).

\bibliography{references}

\end{document}
"""
    )
