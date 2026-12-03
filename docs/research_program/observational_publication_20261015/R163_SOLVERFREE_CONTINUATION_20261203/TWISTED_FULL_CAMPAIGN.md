# PR3 Twisted-Background CMB Temperature Likelihood Campaign

Transfer-conditional limits on the regular tensor mode of pinned R155 twisted Bianchi templates (`TWIST_TEMPLATES.npz`) against Planck PR3 inpainted Commander and SMICA temperature maps (`I_STOKES_INP`) under the fiducial Planck best-fit TT Gaussian null (`N_sim = 200`, `seed = 155`, `SO(3)` invariant orientation marginalization).

## Coverage & Acceptance Overview

| Component | Completed / Requested | Coverage [min, med, max] | All Grid Resolved | Null Count [min, med, max] (/201) | Null ≤ 2/201 | Small-Twist `n=0.05` Max |Δ| vs J1 |
|---|---:|---:|---|---:|---:|---:|
| Commander | 73/73 | [0.950, 0.980, 0.995] | True | [44, 194, 201] | 0 | 11.52% |
| SMICA | 37/73 | [0.955, 0.980, 0.995] | True | [77, 194, 200] | 0 | 3.44% |

## Fiducial Setting (`mask = 0.9`, `440'`, `Nside = 16`, plus `220'` `Nside = 32` for `n = 3`)

| Setting | `(h, n)` | `l_95` | Axis `Nside` | Resolved | Commander `‖Σ₀‖₉₅` | Null /201 | Cov95 | `ln B` (1× / 3×) |
|---|---|---:|---:|---|---:|---:|---:|---:|
| `commander_t0.9_f440` | `(0.0, 0.05)` | 2 | 4 | True | `1.3145e-05` | 199/201 | 0.990 | -1.181 / -2.239 |
| `commander_t0.9_f440` | `(0.0, 0.1)` | 2 | 4 | True | `1.3031e-05` | 198/201 | 0.985 | -1.198 / -2.257 |
| `commander_t0.9_f440` | `(0.0, 0.2)` | 2 | 4 | True | `1.2554e-05` | 199/201 | 0.985 | -1.214 / -2.275 |
| `commander_t0.9_f440` | `(0.0, 0.4)` | 3 | 4 | True | `1.0549e-05` | 195/201 | 0.990 | -1.182 / -2.240 |
| `commander_t0.9_f440` | `(0.0, 0.8)` | 5 | 8 | True | `2.0047e-06` | 142/201 | 0.980 | -0.927 / -1.962 |
| `commander_t0.9_f440` | `(0.0, 1.5)` | 9 | 16 | True | `7.4247e-07` | 87/201 | 0.975 | -0.624 / -1.625 |
| `commander_t0.9_f440` | `(0.0, 3.0)` | 18 | 32 | True | `2.1786e-07` | 149/201 | 0.955 | -0.689 / -1.705 |
| `commander_t0.9_f440` | `(0.25, 0.05)` | 2 | 4 | True | `1.3151e-05` | 197/201 | 0.970 | -1.209 / -2.269 |
| `commander_t0.9_f440` | `(0.25, 0.1)` | 2 | 4 | True | `1.3050e-05` | 199/201 | 0.980 | -1.197 / -2.256 |
| `commander_t0.9_f220_nside32` | `(0.0, 3.0)` | 18 | 32 | True | `2.0378e-07` | 168/201 | 0.965 | -0.746 / -1.769 |

## Mask, Beam, and Fiducial Spectrum Sensitivity (Commander)

| Setting | `h=0, n=0.05` `‖Σ₀‖₉₅` | `h=0, n=0.4` `‖Σ₀‖₉₅` | `h=0, n=1.5` `‖Σ₀‖₉₅` | `h=0, n=3` `‖Σ₀‖₉₅` | Min Null /201 |
|---|---:|---:|---:|---:|---:|
| `commander_t0.8_f440` | `1.3421e-05` | `1.0754e-05` | `7.1088e-07` | `1.9535e-07` | 114/201 |
| `commander_t0.8_f600` | `1.3336e-05` | `1.0794e-05` | `7.0540e-07` | `1.8976e-07` | 118/201 |
| `commander_t0.9_f440` | `1.3145e-05` | `1.0549e-05` | `7.4247e-07` | `2.1786e-07` | 87/201 |
| `commander_t0.9_f600` | `1.3216e-05` | `1.0582e-05` | `6.9173e-07` | `2.4574e-07` | 125/201 |
| `commander_t0.95_f440` | `1.3050e-05` | `1.0315e-05` | `7.4709e-07` | `2.4218e-07` | 83/201 |
| `commander_t0.95_f600` | `1.3208e-05` | `1.0475e-05` | `7.5360e-07` | `2.1878e-07` | 99/201 |
| `commander_t0.9_f440_clx0.8` | `1.1980e-05` | `9.8480e-06` | `7.9205e-07` | `2.1987e-07` | 44/201 |
| `commander_t0.9_f440_clx1.2` | `1.4220e-05` | `1.1230e-05` | `7.1806e-07` | `2.1671e-07` | 129/201 |
| `commander_t0.9_f220_nside32` | — | — | — | `2.0378e-07` | 168/201 |

## Commander vs SMICA Cross-Component Comparison (37 Paired Rows)

Maximum absolute relative difference in `‖Σ₀‖₉₅` between SMICA and Commander across all 37 matched rows is `0.84%`.

| Setting Suffix | Tag | Commander `‖Σ₀‖₉₅` | SMICA `‖Σ₀‖₉₅` | Rel. Diff | Cmd Null | SMICA Null |
|---|---|---:|---:|---:|---:|---:|
| `t0.9_f220_nside32` | `h0_n3_d2.22e-06` | `2.0378e-07` | `2.0448e-07` | +0.34% | 168/201 | 168/201 |
| `t0.9_f440` | `h0.25_n0.05_d0.05` | `1.3151e-05` | `1.3177e-05` | +0.20% | 197/201 | 197/201 |
| `t0.9_f440` | `h0.25_n0.1_d0.025` | `1.3050e-05` | `1.3075e-05` | +0.19% | 199/201 | 199/201 |
| `t0.9_f440` | `h0_n0.05_d0.05` | `1.3145e-05` | `1.3173e-05` | +0.21% | 199/201 | 199/201 |
| `t0.9_f440` | `h0_n0.1_d0.025` | `1.3031e-05` | `1.3056e-05` | +0.19% | 198/201 | 198/201 |
| `t0.9_f440` | `h0_n0.2_d0.05` | `1.2554e-05` | `1.2571e-05` | +0.14% | 199/201 | 200/201 |
| `t0.9_f440` | `h0_n0.4_d0.000125` | `1.0549e-05` | `1.0537e-05` | -0.11% | 195/201 | 195/201 |
| `t0.9_f440` | `h0_n0.8_d3.12e-05` | `2.0047e-06` | `2.0165e-06` | +0.59% | 142/201 | 141/201 |
| `t0.9_f440` | `h0_n1.5_d4.44e-06` | `7.4247e-07` | `7.4646e-07` | +0.54% | 87/201 | 83/201 |
| `t0.9_f440` | `h0_n3_d2.22e-06` | `2.1786e-07` | `2.1810e-07` | +0.11% | 149/201 | 149/201 |

## Physical Scope & Caveats

- Every limit above is conditional on the pinned R155 BASS regular-mode templates (`TWIST_TEMPLATES.npz`) and isotropic Planck fiducial TT Gaussian null.
- No row exhibits a persistent low null count (`<= 2/201`) across masks and component separations; these results represent morphology compatibility upper bounds and do not identify a Bianchi geometry or family.
- Unresolved orientation grids (`grid_resolves_template == False`, if any at `n=3` under `axis_nside_cap=32`) are explicitly flagged and excluded from resolved-grid claims.
