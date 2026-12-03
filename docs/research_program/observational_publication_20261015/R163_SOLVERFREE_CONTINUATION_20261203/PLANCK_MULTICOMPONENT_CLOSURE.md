# Planck PR3 Multi-Component Low-ℓ Closure & Kernel-Cut Stability

Transfer-conditional evaluation of the R155 regular Bianchi quadrupole tensor bound, three-treatment FFP10 null ranks (`centred`, `about_zero`, `free_amplitude`), paired `L = 2, 3, 4, 6` temperature bandlimit drift, and `lmax = 256` vs `lmax = 512` / direct cut-sky pixel-space OLS stability across PR3 Commander, SMICA, and conditional NILC/SEVEM.

## Multi-Component Temperature Limits & Three-Treatment Null Ranks (`J1` / `J3`)

| Bundle | `T` `‖Σ₀‖₉₅` (flat tensor) | `Δ` vs Commander | `T5` upper (/301) C / Z / F | 7-View Min (/301) C / Z / F | Bank `B5` Mean `χ²₅` |
|---|---:|---:|---|---|---:|
| `commander_l2` | `1.8269e-05` | +0.00% | 287/292/291 | 3/49/38 | 2277.2 |
| `smica_l2` | `1.8274e-05` | +0.03% | 286/292/287 | 3/5/8 | 1258.7 |
| `nilc_cond_commander` | `1.8244e-05` | -0.14% | 288/294/291 | 4/69/66 | 2277.2 |
| `nilc_cond_smica` | `1.8233e-05` | -0.20% | 288/293/290 | 4/23/15 | 1258.7 |
| `sevem_cond_commander` | `1.8183e-05` | -0.48% | 291/295/291 | 3/17/18 | 2277.2 |
| `sevem_cond_smica` | `1.8172e-05` | -0.53% | 290/294/290 | 3/4/4 | 1258.7 |

## Paired `L = 2, 3, 4, 6` Bandlimit Drift (15D Temperature)

| Component | Pooled Upper Rank (/301) | Odd-ID Held-Out Rank (/151) | `2→3` Norm (μK) | `3→4` Norm (μK) | `4→6` Norm (μK) |
|---|---:|---:|---:|---:|---:|
| `commander` | 265/301 | 141/151 | 3.648 | 6.916 | 6.511 |
| `smica` | 258/301 | 140/151 | 3.643 | 7.160 | 6.940 |

## Kernel-Cut (`lmax = 256` vs `512`, `iter = 3`) & Direct Cut-Sky Pixel OLS (`J1` Step 3)

| Component | `f_sky` | Pixel OLS vs `L2` Max |Δ| (μK) | `‖Σ₀‖₉₅` Shift (OLS vs `L2`) | Masked `iter=3` `256` vs `512` Max |Δ| (μK) | Inpainted `iter=3` `256` vs `512` Max |Δ| (μK) |
|---|---:|---:|---:|---:|---:|
| `commander` | 0.7794 | 7.2831e-14 | +0.0000% | 3.583e-06 | 3.844e-06 |
| `smica` | 0.7794 | 7.9048e-14 | +0.0000% | 3.661e-06 | 3.855e-06 |

## Physical Scope

- Maximum temperature `‖Σ₀‖₉₅` deviation from Commander across SMICA and conditional NILC/SEVEM is `0.53%` (full peak-to-peak spread across all six bundles: `0.56%`, well below the 10% sensitivity threshold).
- Both Commander and SMICA exhibit unremarkable temperature quadrupole and bandlimit-drift ranks, while seven-view joint ranks remain driven by the non-zero FFP10 polarization bank mean (`B5` mean `χ²₅ > 10³`).
