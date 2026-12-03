# HTT R163 — Solver-Free Observable, Optical, Multi-Component CMB, and Dossier VIII–X Closure

This round consolidates the solver-free observational, statistical, optical, and mathematical deliverables built on top of `R162_FRG_OBSERVABLE_CLOSURE_20261202` (`PROGRAM_EVIDENCE.json` SHA-256 `690edbb26d3da84e7debcf416868d4821d4c0984f0df86fb8199397be7aaa595`) without executing the native BASS Boltzmann solver. All results below are transfer-conditional results, morphology compatibility upper bounds, diagnostic-only certificates, or standalone mathematical verifications. Canonical science-graph states remain unchanged (`canonical_state_changes = 0`, `canonical_next = "SQ-CF4"`).

## 1. PR3 Twisted-Background CMB Temperature Campaign (`B02`–`B05`)

Using the pinned `R155` regular-mode templates (`TWIST_TEMPLATES.npz`, SHA-256 `24a5706cb32ce4b1cdefe56b55f57afd6ab581f1e6dd6d736e1d9e551f154045`) and the isotropic Planck fiducial TT Gaussian null (`N_sim = 200`, `seed = 155`, `SO(3)` orientation marginalization), we evaluated all `73/73` PR3 Commander likelihood rows and `37` matched PR3 SMICA rows, including the high-resolution `220'`, `Nside = 32` check at `n = 3` ([TWISTED_FULL_CAMPAIGN.md](TWISTED_FULL_CAMPAIGN.md), [TWISTED_FULL_CAMPAIGN.json](TWISTED_FULL_CAMPAIGN.json)).

| Component | Completed Rows | All Grids Resolved | Injection Coverage `[min, med, max]` | Null Count `/201` `[min, med, max]` | Rows with Null `<= 2/201` | Fiducial `n=3` (`220'`, `Nside=32`) `‖Σ₀‖₉₅` |
|---|---:|---|---:|---:|---:|---:|
| PR3 Commander | `73/73` | `True` | `[0.950, 0.980, 0.995]` | `[44, 194, 201]` | `0` | `2.0378e-07` (`168/201`) |
| PR3 SMICA | `37/73` | `True` | `[0.955, 0.980, 0.995]` | `[77, 194, 200]` | `0` | `2.0448e-07` (`168/201`) |

- Across all `37` matched Commander–SMICA pairs, the maximum relative difference in `‖Σ₀‖₉₅` is `0.84%`.
- In the small-twist limit (`n = 0.05`), `‖Σ₀‖₉₅` agrees with the `J1` radial quadrupole reference within `11.52%` across all 8 Commander settings (driven by the `0.8×`/`1.2×` fiducial spectrum-scaling settings `clx0.8`/`clx1.2`) and within `3.44%` across the 4 unscaled SMICA mask/beam settings (`clx0.8`/`clx1.2` were Commander-only).
- No setting produces a persistent low null count across masks or component separations; every bound is a transfer-conditional morphology compatibility upper limit and does not identify a Bianchi geometry or family.

## 2. Multi-Component Planck PR3 Low-ℓ Closure (`L02`–`L04`, `B03`–`B04`, `SQ-CMB-NULL`)

Across six reduced PR3 bundles (`commander_l2`, `smica_l2`, `nilc_cond_commander`, `nilc_cond_smica`, `sevem_cond_commander`, `sevem_cond_smica`) and the full `Nside = 2048` PR3 Commander/SMICA maps with the common intensity mask (`f_sky = 0.7794`), we evaluated temperature `‖Σ₀‖₉₅`, three-treatment FFP10 null ranks (`centred`, `about_zero`, `free_amplitude`), paired 15D `L = 2, 3, 4, 6` bandlimit drift, direct cut-sky pixel OLS, and `lmax = 256` vs `512` (`iter = 3`) kernel stability ([PLANCK_MULTICOMPONENT_CLOSURE.md](PLANCK_MULTICOMPONENT_CLOSURE.md), [PLANCK_MULTICOMPONENT_CLOSURE.json](PLANCK_MULTICOMPONENT_CLOSURE.json)):

- **Component spread**: flat-tensor `T` `‖Σ₀‖₉₅` spans `1.8172e-05` (`sevem_cond_smica`) to `1.8274e-05` (`smica_l2`), a maximum deviation of `0.53%` relative to `commander_l2` (`1.8269e-05`) and a full peak-to-peak spread of `0.56%` across all six bundles.
- **Bandlimit drift (`L = 2, 3, 4, 6`)**: 15D temperature drift upper ranks are `265/301` pooled (`141/151` odd-ID held-out) for Commander and `258/301` pooled (`140/151` odd-ID held-out) for SMICA. Seven-view joint ranks remain governed by the non-zero FFP10 polarization bank mean (`B5` mean `χ²₅ = 2277.2` for Commander, `1258.7` for SMICA).
- **Direct cut-sky pixel OLS & kernel cutoff**: `Nside = 2048` pixel-space OLS reproduces archived `L2` vectors within `7.2831e-14 μK` (Commander) and `7.9048e-14 μK` (SMICA), yielding `+0.0000%` shift in `‖Σ₀‖₉₅`. Varying `lmax = 256` vs `512` under iterative quadrature (`iter = 3`) changes masked-map extractions by at most `3.583e-06 μK` (Commander) and `3.661e-06 μK` (SMICA), and inpainted-map extractions by at most `3.844e-06 μK` (Commander) and `3.855e-06 μK` (SMICA).

## 3. Window-Integrated Regular Optics, Pantheon+ CID-Disjoint Holdouts & 3D Field Scale Separation (`S03`, `H03`–`H05`, `PHY-01`, `PHY-07`)

Three optical and velocity-field diagnostics quantify regular-sector sensitivity, out-of-sample supernova model competition, and radial mode coherence ([PANTHEON_WINDOW_OPTICS.md](PANTHEON_WINDOW_OPTICS.md), [PANTHEON_WINDOW_OPTICS.json](PANTHEON_WINDOW_OPTICS.json)):

- **S03 window-integrated optical kernel `K_L(z)`**: over `z ∈ [0.01, 0.10]`, the pinned R155 regular homogeneous distance kernel satisfies `|K_L(z)| ∈ [1.000718, 1.002413]`. Consequently, any nonnegative redshift weighting over `[0.01, 0.10]` shifts `|K_L|` from window-centre evaluation by at most `0.1687%` (`<= 0.0445%` across the tested densities and bandwidths `0.008, 0.012, 0.016`). The EDD P1 95% flat-tensor minimum apparent-to-regular score shifts at most from `656.98` to `656.86` (baseline) and stays `191.83` (FP-excluded).
- **Pantheon+ CID-disjoint Schur-complement holdouts (`411` rows, `349` distinct CIDs, full `STAT+SYS` covariance)**: relative to the isotropic survey-offset baseline `M0_isotropy_survey_zp`, adding a constant STF2 quadrupole (`M3_const_stf2`) degrades 5-fold CID-disjoint log predictive density by `Δ log p = -2.199` (`σ_phys = 0.10 mag`) and `-2.532` (`σ_phys = 0.50 mag`), a `400 h⁻¹ Mpc` velocity-gradient quadrupole (`M6_vgrad_400mpch`) degrades CV5 by `-2.070` and `-2.461` (`Inner→Outer = -0.651 / -0.730`), and a radially varying `PHY-07` STF2 (`M4_radial_stf2_phy07`) degrades CV5 by `-5.901` and `-6.884`. The kinematic dipole (`M1_kinematic_dipole`) yields `Δ log p = +1.908 / +1.852` on CV5 (`-0.490 / -0.805` on South→North).
- **3D velocity-field shell scale separation**: comparing `CF4++`, `2MPP_redshift`, and `2MRS_redshift` across spherical shells `r = 30, 60, 100, 140, 180 h⁻¹ Mpc`, the large-angle (`l = 1, 2`) correlation `Corr(CF4++, 2MPP)` decreases from `+0.834, +0.830, +0.773` (`30–100 h⁻¹ Mpc`) to `+0.006` (`140 h⁻¹ Mpc`) and `-0.429` (`180 h⁻¹ Mpc`), while `RMS(CF4++/2MPP)` rises to `3.027` and `10.581` on `l = 1, 2` compared with `2.935` and `3.364` on `l = 3..16`. This scale separation is inconsistent with a single global multiplicative rescaling across multipoles.

## 4. Historical `R54`–`R94` CF4 VizieR → EDD Reconciliation (`S05`, `H05`, `K06`, `SQ-CF4`)

Historical `R54`–`R94` archives remain untouched on disk for provenance, while every VizieR `J/ApJ/944/94` (`35,970` groups, inverted SDSS Fundamental Plane sign and low group redshifts) quantity is mapped to its canonical post-EDD (`edd_20261201`, `35,932` groups) replacement ([CF4_R54_R94_RECONCILIATION.md](CF4_R54_R94_RECONCILIATION.md), [CF4_R54_R94_RECONCILIATION.json](CF4_R54_R94_RECONCILIATION.json)):

- `39` archived `R54`–`R94` directories classified: `30` `direct_vizier_35970_superseded`, `4` `method_genealogy_diagnostic_only`, and `5` `unaffected_non_cf4`.
- `8` canonical replacement entries (`CF4-REP-01` through `CF4-REP-08`) trace directly to `R158`, `R160`, `R162`, and `R163` JSON outputs.
- Active manuscript quarantine check across `13` TeX files in `docs/manuscript/*.tex` confirms the `HTTCF4PZeroLegacyReproduction` guard is intact in `main.tex` with `0` unquarantined VizieR `35,970` violations.

## 5. Dossier Volumes VIII, IX, and X Standalone Mathematical Checks (`B01`, `B02`, `B04`, `SQ-OPTICAL`, `SQ-FRAME`, `PHY-02`, `PHY-06`)

All `16/16` standalone symbolic and numerical verification scripts accompanying `volume_VIII.tex`, `volume_IX.tex`, `volume_IX_R164.tex`, and `volume_X.tex` execute cleanly and pass ([DOSSIER_VIII_X_SUMMARY.md](DOSSIER_VIII_X_SUMMARY.md), [DOSSIER_VIII_X_VERIFICATION.json](DOSSIER_VIII_X_VERIFICATION.json)):

- **Volume VIII** (`2/2`): linear observer-boost harmonic ladder ratio (`-5.000000`, exact) and tilted moving-electron Thomson response (`max|exact-pred| = 5.607e-06` vs `max|pred| = 6.390e-03`).
- **Volume IX** (`7/7`): 40-digit nonlinear 1+3 orthonormal-frame identities (`3.85e-18`), evolution closure (`2.77e-27`, generic signs `1.32e-27`), spatial Jacobi and screen-rotation transport (`3.73e-41`, `5.02e-42`), PSTF hierarchy (`3.64e-15`), and factor-sparsity JVP (`2.3e-13`).
- **Volume X** (`7/7`, `C1`–`C7 PASS`): RKTE moment transport, spin-weighted recoupling, observer-boost rank mixing, positivity-preserving SO(3) filters, class-B semidirect bandwidth (`π/(2|a|)`) and Schur taper positivity, and Bianchi IX single-rank sky projection / `6j` banded covariance / Berezin–Lieb spectral bounds.

## 6. Canonical 60-Node Science Graph & Provenance Register

The machine-readable overlay [PROGRAM_EVIDENCE.json](PROGRAM_EVIDENCE.json) chains `R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json` (`90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`, `60` nodes, `129` edges) and `R162_FRG_OBSERVABLE_CLOSURE_20261202/PROGRAM_EVIDENCE.json` (`690edbb26d3da84e7debcf416868d4821d4c0984f0df86fb8199397be7aaa595`) to the SHA-256 digests of all six R163 JSON products and this synthesis document. Source-level CF4 physical covariance/heldout (`SQ-CF4`), unmounted external-drive raw archives (`/mnt/extdrive`), unreleased upstream catalogs (DESI DR1 object-level FP VAC, Manticore N256 full fields, synchronized CF4++ HMC cell draws), and live native BASS solver runs remain explicitly blocked and outside the scope of these solver-free artifacts.
