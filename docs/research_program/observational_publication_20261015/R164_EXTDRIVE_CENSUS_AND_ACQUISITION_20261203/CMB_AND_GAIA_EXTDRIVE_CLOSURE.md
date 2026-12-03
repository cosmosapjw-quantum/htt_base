# PR3 Commander 300-Pair Ensemble, Multi-Release Cut-Sky Splits, and Gaia DR3 `D10` `agn_cross_id` Closure

## 1. PR3 Commander `300`-Pair (`00000..00299`) Cut-Sky `ℓ = 2` Closure

- **Estimator SHA-256**: `8cd655f2e95a4cc53027aa67122bdd15265f641222cc91ab6fab60cdd2ee8102` (`300` pairs, `1/301 = 0.00332` resolution; `600` raw FITS verified at `603,987,840` bytes each).
- **Overlap (`00003..00029`) & linearity**: `27` overlap pairs max diff = `0.000e+00 μK`, `max|paired - (signal + noise)|` = `0.000e+00 μK`.

| Field | Obs MS (`μK²`) | Sim-300 Median (`μK²`) | Unwhitened Rank (`30` -> `300`) | Held-out `d²` (`about_zero`, `1/151`) | Held-out `d²` (`centred`, `1/151`) | Noise Trace Frac |
|---|---:|---:|---|---:|---:|---:|
| `T` | `185.7218` | `908.8203` | `0.9677` (`29/30`) -> `0.9867` (`296/300`) | `0.79` (`p=0.9801`) | `1.02` (`p=0.9669`) | `0.0000` |
| `E` | `0.0570` | `0.0504` | `0.4516` (`13/30`) -> `0.4385` (`131/300`) | `5.38` (`p=0.4172`) | `5.27` (`p=0.4305`) | `0.3175` |
| `B` | `0.0855` | `0.0551` | `0.2258` (`6/30`) -> `0.2126` (`63/300`) | `11.13` (`p=0.0530`) | `40.86` (`p=0.0066`) | `0.9216` |

- **Held-out PR3 Commander `B2 | E2` (even train `150` / odd held-out `150`, matching R162 PR4 algebra)**: marginal `d² = 40.862` (rank `1/151 = 0.0066`), `E2_linear_residual` `d² = 41.212` (rank `1/151 = 0.0066`).

## 2. Multi-Release Cut-Sky `ℓ = 2` Half-Difference Zero-Signal Checks

- **PR3 Commander R108 splits (`32` FITS verified against receipts)**:
  - `Commander hm1-hm2` (`n_noise = 7`): obs MS `T, E, B = [0.00352, 0.00321, 0.00245] μK²`, upper-tail ranks `[0.875, 0.125, 1.000]`.
  - `Commander oe1-oe2` (`n_noise = 7`): obs MS `T, E, B = [0.00028, 0.00116, 0.00043] μK²`, upper-tail ranks `[0.750, 0.375, 1.000]`.

| Split Half-Difference (`0.5 (X1 - X2)`) | Kept Frac `(T, P)` | Excluded in Mask `(T, P)` | Half-Diff MS `T, E, B` (`μK²`) | Ratio to Full Commander Obs `T, E, B` |
|---|---|---|---|---|
| `PR3_SMICA_hm1_hm2` | `(0.7794, 0.7814)` | `(0, 0)` | `[0.00879, 0.00532, 0.00397]` | `[4.734e-05, 9.327e-02, 4.643e-02]` |
| `PR4_NPIPE_100GHz_ringhalf` | `(0.7794, 0.7814)` | `(0, 0)` | `[0.00565, 0.01314, 0.00779]` | `[3.040e-05, 2.306e-01, 9.113e-02]` |
| `PR4_NPIPE_143GHz_ringhalf` | `(0.7794, 0.7814)` | `(0, 0)` | `[0.00073, 0.00546, 0.01064]` | `[3.956e-06, 9.573e-02, 1.245e-01]` |
| `PR4_NPIPE_217GHz_ringhalf` | `(0.7794, 0.7814)` | `(0, 0)` | `[0.00348, 0.01476, 0.01570]` | `[1.873e-05, 2.590e-01, 1.837e-01]` |

## 3. Gaia DR3 `D10` `agn_cross_id` Closure on `634,233` R106 Quaia Sources

- **ESA bulk `agn_cross_id`**: `1,971` `.csv.gz` shards (`30.14 MB`), `1,614,173` total rows.
- **R106 Quaia membership**: `634,233 / 634,233` matched (`0` unmatched; `0` multi-catalogue rows), closing R108's `D10 not acquired (BLOCKED)` item.
- **`aip_crf3_gaia_source` mirror**: `277` slices (`902.52 MB`).

| `D10` Catalogue Split | `n_A` / `n_B` | Status | `all48` Diff Test `p` (`spin6`, `magnetic16`, `joint32`) | `excl_8_47` Diff Test `p` (`spin6`, `magnetic16`, `joint32`) |
|---|---:|---|---|---|
| `d10_allwise_vs_other` | `339,932` / `294,301` | `RUN` | `[0.1294, 0.1940, 0.3632]` | `[0.0348, 0.2488, 0.4826]` |
| `d10_optical_radio_vs_wise_only` | `67,098` / `567,135` | `RUN` | `[0.6617, 0.6766, 0.4030]` | `[0.7114, 0.7214, 0.8109]` |
