# R150 independent C9 review

## Physics/math audit verdict

**No blocking implementation or physical-convention defect found in the reviewed C5 code.** This is a bounded source review plus explicit numerical checks; it is not certification of continuum convergence, a complete spectral model of observed CMB data, or Bianchi-family identification. The main campaign was still running when this review was frozen. Its time/angular/table/mixture comparisons remain a separate pending interpretation step.

Reviewed branch: `research/r69-observable-physics-bridges-20261118`. Latest directly observed HEAD: `1e6693d1c8f2a8c89f028c22c18a6fbbdc23e073`. Remote checkout was read only. No producer, production source, run or Git mutation was performed by this reviewer. Supplementary checks used existing local R7 arrays and synthetic vectors; no native solver was launched.

Applied repository guidance: `AGENTS.md`, `htt-physics-math-audit`, and `htt-observable-statistics`. The active R101 owner authorization takes precedence over historical no-native defaults. Requested/observed reviewer model settings were not independently queried and are not asserted here.

## Assumptions and conventions

The audited problem is a prescribed REC/REI source intervention followed by an explicitly conditional low-redshift electron-completion law. The geometry/material trajectory and cold elastic Thomson replay come from the immutable BASS executable. Host observer and normal frame are distinct; propagation is `e`, outward direction is `n=-e`; signature is `(-,+,+,+)`. The real transverse screen has trace I and unpolarized unit screen P/2, with the outward meridian dyad defining Q/U. No V is supplied.

The scale factor clock is eta=ln(a/a_emit), and centered temperature coordinate xi=ln(T/T_emit)+eta. B3, B4, M0, M1, M2 are dimensionless moments in this coordinate. Frequency output uses h and k_B in SI, frequencies in GHz converted to Hz, and T_emit=4363.49348 K, giving T_ref=2.72548 K at eta=ln1601. Results of the bolometric map remain dimensionless. The instrument K_CMB conversion of an explicitly supplied spectrum is linear; the resulting number is not a finite inverse-Planck temperature or a bandpass/component-separated data prediction.

## Evidence read

- Actual source: `htt/obsstat/spectral_observables.py`; `scripts/r150/{lateionization,projection,native_io,analyze_observer,analyze_mixture,campaign,plan,prepare}.py`.
- Theory and contract: R150 `R3.md`, `R5.md`, `R6.md`, `R9.md`, `R10.md`.
- Tests: actual `C5_TEST.txt` reports 48 passed and 48 subtests passed in 2.92 s. This reviewer read the evidence and selected projection tests; the reviewer did not independently rerun the entire test suite.
- R7 actual VIh compact arrays and native metadata; array SHA256 `72402596859e97159bcb451920c60a91ad174fa704df07474f260ca34f608c67` and local metadata SHA256 `73de001399644f6004e00186cd84cf4bb1d7bb97559465ca47b3c7de4a032f1c`.
- Actual main-campaign z0 OBSERVER.json for VIh, VIIh, and FLRW. At one direct campaign snapshot 9/20 main runs had completed; this is a time-stamped observation of a running campaign, not its final count.

## Equation and definition audit

| Item | Evidence state | Finding | Required fix |
|---|---|---|---|
| Endpoint-preserving late source | implementation-inspected | Original float64 rows are copied, appended eta is ordered, tanh endpoints are anchored, and electron count is bounded. The source is explicitly a conditional completion. | None |
| Reference optical depth | derived / implementation-inspected | c sigma_T n_H0 (1+z)^2/H dz and its eta form agree. SI dimensions cancel. FLRW reference depth is kept separate from native geometry depth. | None |
| Matrix fourth root | derived / implementation-inspected | Positive Stokes matrix eigenvalues I±P, stable divided difference, small-P even series, and common temperature-monopole scaling are consistent. Polarization is rescaled with the same temperature factor. | None |
| Number/energy moments | derived / implementation-inspected | T_N=(B3/M0)^(1/3), T_E=(B4/M0)^(1/4), y_log and y_energy are separate. Gray amplitude M0 remains in spectral synthesis. | None |
| Positive-mixture identifiability | derived / scope-correct | Same B4 does not determine the spectrum; code consumes independent moments or actual mixture nodes. Necessary moment inequalities are not promoted to sufficient realizability. | None |
| Cumulant and support bounds | derived / implementation-inspected | Positive integral kernel for y_log, kernel mass 1/2 and first moment 7/6, and the stated finite-width bound are consistent. Taylor envelope bounds each positive absolute derivative term. | None |
| Planck and K_CMB kernels | derived / implementation-inspected | G=-x n', Y=(D^2-3D)n and centered moment expansion are correct. h, k_B, GHz and kelvin conversion are explicit. | None |
| Native mixture coordinate/weights | implementation-inspected | Uncentered native node log T is shifted by eta. Screen already carries its weight and is not multiplied by scalar node weight twice. | None |
| Scalar and tensor observer transform | derived / numerically checked | D=gamma(1-beta.e), dOmega'=D^-2 dOmega; independent full-screen check below agrees on actual R7 data. | None |
| Signed all-m projection | implementation-inspected / supplied tests | Scalar and spin-2 Wigner conventions, E/B combination and real-field relation are consistent with the stated convention. Analytic E20/B20 signs and independent scalar SciPy tests are present. | None |
| Runner and provenance | implementation-inspected | Exact binary/source/table hashes, attempt-specific directories, exit/timeout handling, pre/post input checks, retained failures and compact arrays are implemented. Completed-result reuse checks artifact bytes. | None |

## Independent full-screen Lorentz check

Starting from a normal-frame transverse polarization four-vector (0,f), apply the standard Lorentz boost to the new observer, then remove its temporal component by the photon gauge direction. With e'=k'_spatial/k'_0 this gives

`J = 1 + [gamma^2/(gamma+1)] beta beta^T + gamma e' beta^T`.

For e.f=0, Jf is transverse to e' and preserves screen inner products. The independent check used Bp'=D^p J Bp J^T and the complete shifted M1/M2 expressions, without reusing the production analyzer. On all 450 actual R7 VIh paired rays:

| Carrier | Max absolute matrix residual | Relative L2 residual |
|---|---:|---:|
| B3 | 2.220446049250313e-16 | 1.4414034303095585e-16 |
| B4 | 2.220446049250313e-16 | 1.484278988123209e-16 |
| M0 | 1.1102230246251565e-16 | 9.458091244350751e-17 |
| M1 | 2.0816681711721685e-17 | 1.3840539855043814e-16 |
| M2 | 1.734723475976807e-18 | 1.3865550509056386e-16 |

The actual host boost is small, so a separate deterministic 100-vector synthetic check used speed magnitudes up to 0.97 and compared the formula with an explicit 4x4 Lorentz matrix plus gauge subtraction. Maximum direct-vector discrepancy was 7.49e-16, screen-isometry error 2.33e-15, transverse residual 3.81e-15, and direction norm defect 6.22e-15. These are finite numerical checks, not a new theorem of the producer implementation. Supporting results are `lorentz_matrix_check.json` and `finite_boost_check.json`.

## Consequential interpretation limits

1. The same-grid matrix-minus-native correction measures a representation change on one B4 field. It is not an estimate of missing collision physics or an independently detected signal. The current code preserves this distinction.
2. VIh z0 has matrix-minus-native relative changes of about 0.1440 in E and 0.08927 in B, while its joint relative norm is 5.19266e-4 because T dominates. Report the existing channel-specific quantities alongside any joint norm. VIIh changes are much smaller, about 1.5983e-4 in E and 1.4267e-4 in B. These values are current finite-resolution measurements pending the planned refinement comparison.
3. The FLRW output is around 1e-15 in dimensionless harmonic RMS. Its O(1) relative LOS mismatch and 2.47% relative matrix difference are ratios of numerical cancellation residuals. Absolute defects are the interpretable controls. Negative y_log of order 1e-16 and Gram eigenvalues of order -1e-16 are preserved, which is appropriate; they do not establish physical negative mixing.
4. A source hash or successful execution is not a continuum error certificate. Full time/angular/table comparisons and positive-mixture cell spread are still needed for the stated campaign result. No new observation operator, matched null or likelihood has been supplied by this application.
5. The 128-epsilon residual allowance in mixture analysis is explicitly a numerical allowance; the mathematical Taylor support bound is conditional on a genuinely positive measure and declared support. These two statements should remain separate.

## Findings requiring only document correction

- **DOC-1, low:** `R5.md:204` points to `WOLFRAM_CHECK.json`, whereas the actual referenced verification is `R6_WOLFRAM.json`. Correct the file pointer; no numerical rerun is required.
- **DOC-2, low:** `R9.md:15` names `scripts/r150/analyze.py`, which is not the implemented entry point. Name `analyze_observer.py` and `analyze_mixture.py`, with the actual campaign-comparison module when it exists. This removes an inaccurate handoff path; no calculation is affected.

## Fatal blockers

None found in the audited equations and C5 implementation. Completion of the whole C6-C10 campaign is not yet established by this review. The supplementary frame module proposed after C5 was not part of the frozen code reviewed here; its defining equation is independently verified above, and its own code/tests need the usual targeted verification.

## Safe claims and next consuming decision

The reviewed code implements the specified conditional late-source native application and mathematically consistent finite bolometric/spectral observer adapters. Existing test receipts support their tested contracts. Actual R7 data independently satisfy the complete screen Lorentz map to float64 roundoff. Continue the authorized bounded campaign and use the planned comparisons to state which numerical effects are resolved or unresolved. Fix the two documentary paths when writing C9. No producer modification, broader literature restart, new audit stage, or new observational claim is justified by this review.
