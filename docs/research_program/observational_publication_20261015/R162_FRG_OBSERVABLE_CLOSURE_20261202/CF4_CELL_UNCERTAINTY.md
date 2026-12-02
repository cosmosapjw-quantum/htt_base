# Map uncertainty for signed Cosmicflows windows

The CF4++ public reconstruction supplies one posterior mean and one RMS per radial grid cell. Its October 13, 2026 correction addresses the radial velocity. The source page attributes the published statistics to 10,000 HMC steps. An RMS in each cell leaves cross-cell correlations unspecified. The question here is what those reported RMS values alone imply for a particular signed tensor coordinate of the flow prediction. [Provider and correction](https://projets.ip2i.in2p3.fr/cosmicflows/) · [Courtois et al. 2025](https://www.aanda.org/articles/aa/full_html/2025/09/aa53677-25/aa53677-25.html)

## Derivation and realized experiment

For object i, let A_ki be the frozen influence coefficient of R98/R157 and b_i = (1 + v_i/c)/v_i, where v_i is the release fV in km/s. For a prespecified signed combination t of STF coordinates, its weight on the radial velocity in cell c is w_c = Σ_{i in c} b_i Σ_k t_k A_ki. This is the fixed nearest-cell radial observation of the R161 primary comparison. Predictions and RMS values below are in dimensionless log-Hubble coordinates. Repeated samples of one cell share its radial velocity exactly. Compute w before propagating uncertainty.

Denote the reported radial posterior SD by s_c. A cell correlation matrix is a Gram matrix of unit vectors e_c. The projected SD is the length of Σ_c w_c s_c e_c. Write L_c = |w_c|s_c. Triangle and reverse triangle inequalities give the upper bound ΣL and lower bound max(2 max L − ΣL, 0). Both are attained over PSD correlations. Align all signed vectors for the upper end. If a single length dominates, oppose all others for the lower end. Otherwise the lengths can form a closed planar polygon, attaining zero. For example, possible resultant lengths after adding a vector of length b to lengths in [a,d] fill [max(a−b,b−d,0), d+b]; induction gives the lower endpoint for any finite list. Independent cells give the interior value (ΣL²)^(1/2). Extremizers for different projections generally differ. Smooth dynamics and common HMC histories may substantially restrict the actual correlations.

The actual R161 EDD/pvhub cohort has 21,185 groups in 10,191 occupied CF4++ cells. The four overlapping redshift windows are centered at 0.025, 0.040, 0.060 and 0.080. The reported ranges summarize their five signed tensor coordinates each. The final row uses the signed fourth-minus-first window operator before grouping cells.

| Fixed projections | Range of sharp minimum SD | Range of independent-cell SD | Range of sharp maximum SD | Range of distance-only SD |
|---|---:|---:|---:|---:|
| 20 STF coordinates | 0 | 0.000776–0.005216 | 0.02905–0.05225 | 0.003662–0.012287 |
| 5 depth differences | 0 | 0.002612–0.005277 | 0.06691–0.08045 | 0.010023–0.012881 |

In the 20 coordinates, the admissible maximum divided by the independent-cell SD ranges from 10.02 to 41.69. Even under independent cells, treating each galaxy group as an independent map error underestimates the SD by a factor of 1.003–1.359. These data identify the cost of a missing common field realization for a specific survey operator. No observed correlation model, significance, independence of CF4 and CF4++, or bound on cosmological shear follows from these ratios. The continuum, Cartesian LOS and trilinear models need their own response weights and covariance inputs.

## Local replay and further inputs

From the repository root the following prints all 25 projections with the cohort, occupied-cell and grid hashes.

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.r162.cf4_cell_bounds \
  --grid /mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz
```

For an empty cache, the existing R161 downloader checks the corrected public archive and its companion reader before installing them.

```bash
.venv/bin/python -m scripts.r161.prepare_external \
  --download-cf4pp /mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013
```

To replace the envelope by a measured posterior covariance, obtain synchronized radial cell draws from the provider for the same reconstruction and calibrations. Add `--export-operator NEW_PATH.npz` to the local replay command to export the exact flat and three-dimensional cell indices, 25 signed weights and coordinate names. A common draw on these cells can then be projected without reopening the EDD catalogue. Prepare an NPZ with scalar strings `units="km/s"`, `field="CF4++ nearest-cell radial velocity"`, `grid_sha256` equal to the pinned grid hash, ordered ascending `cell_ids` (C-order flat integer offsets into the corrected 128³ grid), unique `draw_ids`, and a matrix `vr_km_s[draw,cell]` aligned to those IDs. The result records the expected occupied-cell SHA-256. Passing the NPZ with `--posterior` computes the full empirical covariance of the 25 signed projections using denominator N−1. The compact archive is a receiver specification. The provider page supplies summary maps; it does not list that draw product. File metadata and self-declared labels alone cannot establish upstream sample identity. Preserve the reconstruction identity and HMC chain provenance, assess mixing, and model observational overlap before any joint likelihood interpretation.

The existing Manticore receiver at `scripts/r103/manticore_cf4_pv.py` prepares an alternative conditional 2M++-based ensemble. On December 2, 2026, the two registered N256 field endpoints timed out from the workstation with zero bytes, while the CF4++ release index returned HTTP 206. The individual cluster catalogue, the Pantheon+ light curves, and the PR3 Commander CMB/noise pairs have different support. In particular, the R149 300 paired Commander reductions descend from R3.00/dx12_v3; they do not calibrate the R66 PR4 fit-band contrast. The joint PR4 release response would require matching thermodynamic I, mask, band and transfer throughout the simulations. [Manticore data access](https://digitaltwin.fysik.su.se/data-access.html) · [Planck release documentation](https://wiki.cosmos.esa.int/planck-legacy-archive/index.php/CMB_maps)

The optional draw reader also compares the supplied per-cell means and sample SDs with the published grid and counts constant draw cells with positive release RMS. These checks can reveal unit or alignment mistakes. Their sampling variation depends on the chain and selection.
