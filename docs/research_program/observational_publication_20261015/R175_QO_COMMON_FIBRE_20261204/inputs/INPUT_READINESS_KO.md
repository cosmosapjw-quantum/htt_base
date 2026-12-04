# R175 Q/O multi-product input readiness

## Scope and baseline

Read-only inventory on 2026-12-04 for the proposed common-fibre Q/O analysis. No observation download, repository mutation, simulation campaign, or new scientific fit was performed by this worker. The actual baseline is commit `9f01a658bf869e456e04703a9259c81db024a424`, tree `ed90c115111f8232bcb6eb795e4e9370cd16fec6`; 15 pre-existing dirty tracked paths remain. Exact status, FITS headers, source SHA and Git carrier identities are in `INPUT_READ_EVIDENCE.json`; the current donor code is recorded in `source_read_evidence.json`.

## Immediately executable data path

All five temperature products exist on the external drive. They measure the same sky and are not five independent cosmological realizations.

| Product | Absolute path | Directly read convention | Delivered beam |
|---|---|---|---|
| PR3 SMICA | `/mnt/extdrive/workdir/raw/planck_data/COM_CMB_IQU-smica_2048_R3.00_full.fits` | NSIDE2048 NESTED, Galactic, `I_STOKES`, K_CMB | extension2 `INT_BEAM`, ell2/3 = 1.0002756119 / 1.0002956390 |
| PR3 Commander | `/mnt/extdrive/workdir/raw/planck_data/COM_CMB_IQU-commander_2048_R3.00_full.fits` | same | 0.9999103546 / 0.9999096990 |
| PR3 NILC | `/mnt/extdrive/workdir/raw/planck_pr3_component_controls/COM_CMB_IQU-nilc_2048_R3.00_full.fits` | same | 1.0003063679 / 1.0003460646 |
| PR3 SEVEM | `/mnt/extdrive/workdir/raw/planck_pr3_component_controls/COM_CMB_IQU-sevem_2048_R3.01_full.fits` | same | 0.9999601245 / 0.9999579191 |
| WMAP9 ILC | `/mnt/extdrive/workdir/raw/wmap_9yr/core/wmap_ilc_9yr_v5.fits` | NSIDE512 NESTED, primary-header SKYCOORD=Galactic, `TEMPERATURE`, thermodynamic mK | No beam extension; an external release description is needed before adopting a 1-degree effective Gaussian beam |

SMICA/SEVEM have both original `I_STOKES` and inpainted `I_STOKES_INP`. Select the exact field explicitly and preserve it. `BAD_DATA=-1.6375e30` in Planck headers requires validity treatment. Header `FWHM` and `BEAM` are absent; this does **not** mean no beam: the actual Planck transfer arrays are in extension2. Preserve ell0/1 special handling: several Planck beam arrays contain zero placeholders there. These nuisance modes may be fitted jointly and discarded, but must not be divided by zero.

Masks already local:

- Planck common intensity: `/mnt/extdrive/workdir/raw/planck_data/COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits`.
- WMAP mask archive: `/mnt/extdrive/workdir/raw/wmap_9yr/core/wmap_analysis_masks_9yr_v5.tar.gz`, containing `wmap_temperature_kq75_analysis_mask_r9_9yr_v5.fits` and corresponding KQ85/r10 products. Use an exact selected member; no extraction/download is required to read with `tarfile` and `astropy.io.fits`.

For a genuine new common-mask comparison, apply the same Galactic unit convention, explicitly defined mask reduction, beam/response treatment, harmonic fitting order and truncation to all five products. One defensible bounded route is an explicit NSIDE resolution sequence and joint ell0..L fit followed by Q/O retention, with L/resolution sensitivity reported. This is a new estimator and does not inherit historical FFP10 calibration automatically. Per-product covariance and Planck–WMAP cross-calibration/noise covariance were not identified in this selected input path.

## Existing small paired carriers: usable without re-reading 700+ GB

The current working tree no longer has the historical `docs/generated/planck_pr3_paired300_irrep_carrier/` directory, but the Git blobs are present and directly readable at:

`ccba350d7b725b227c64436e32af96abfe786449` (tree `e91b8a4f57777c71c2bf1fc0f8c21395753481ba`).

| Blob path | SHA-256 | Contents |
|---|---|---|
| `docs/generated/planck_pr3_paired300_irrep_carrier/carrier.npz` | `0a296c21902b691eb2e2b68a9b39f626020aa8c2b14fb93a1b12116215886b93` | observed32D, null300×32, explicit row IDs |
| `docs/generated/planck_mes_smica_cmbonly_999_irrep/observable_irreps.npz` | `99530ed25fe0bb09471c15152c6515a437bf6c684ea70cc17dfc96f115552b97` | carrier_rows1000×32, observed plus999CMB-only simulations; ID00970 absent |
| `docs/generated/planck_pr3_paired300_irrep_carrier/metadata.json` | `08be4f0ab0025969cb13b0cf4fed135ebfbc5fb2f0597ce0bfd0f1caf3f0721e` | units, same-pass provenance, operator identity |
| `docs/generated/planck_mes_smica_cmbonly_999_irrep/operator_identity_receipt.json` | `ca4d8a3e61d5dd5e2909dc716074eff694abfc391985619e817a55b62e9835d3` | same operator and transfer identity as paired300 |

Match simulation IDs00000–00299 explicitly. The paired arm IDs have prefix `FFP10-SMICA-CMBNOISE-`; the CMB-only arm `FFP10-SMICA-CMB-`. Both have identical observed row and identical ordered real harmonic basis. Subtracting matched 32D carriers gives the additive noise-induced response **for their existing historical linear operator**. This is appropriate for a paired sensitivity experiment and preserves same-realization dependence. It is not a new independent Monte Carlo sample or an observation-conditioned posterior.

Both operator receipts agree on `operator_identity_sha256=2710e18a6c4908fd7625e49be2449cd2b398984466b00335c0b346aecf89b4fa`, common mask `34390a5c2d9c1462af87d51a9a3e88971781b23054d923563723531b7f30ea94`, 36 fitted /32 retained dimensions and condition number6.20750380646. Raw map unit is microK_CMB. The legacy `real_alm` field contains the **orthonormal real coefficient** convention, not unscaled complex-alm Re/Im. Do not apply an extra sqrt2/sign transform.

Critical operator detail from the historical source: `prepare_planck_pr3_admission.reduce_temperature_map` first did `hp.map2alm(source,lmax=5,iter=3,pol=False)` on the full map, then `alm2map(...,nside=16,lmax=5)` before the low-resolution masked joint fit. Thus the carrier is already band-limited from a full-sky transform before the named mask. Do not describe this as a high-resolution cut-sky reconstruction immune to Galactic leakage. It also means that a new direct masked-pixel estimator must not reuse the paired300 error law as if identical.

Metadata labels the pool as conditional observer-space evidence: finite-pool/null fidelity, exact execution source bytes not captured, no full released-product likelihood supplied. R7 consumer explicitly records measurement covariance=None. The preserved source admits numerical scientific replay rather than byte-exact execution replay. These are limitations, not reasons to discard the actual 32D carrier.

## Current executable code to reuse

`scripts/observed_runs/rebuild_mes_tensor_carriers.py` (SHA `c5e47ac8d57a56c385230653a41ca0dea891f977bd60534b553710b30c8f27de`) contains:

- `_load_sources(repo)` / `_blob(repo,path,ledger)`: exact Git-source carrier reads and shape/ID checks.
- `harmonic_stf_matrices()`: angular-quadrature STF bridge for **orthonormal real** coefficient rows.
- `project_carrier(rows, matrices)`: rows N×32 → full Q(N,3,3), O(N,3,3,3), powers. Checks Q:Q =75 C2/(8π), O:O =245 C3/(8π). Reconstruct from `carrier_rows`; do not consume old `q_components`/`o_components` in the CMB-only archive, which were the subject of representation repair.

`htt/obsstat/r7_cmb_product_response.py` (SHA `62108cdf916d2be56b7145ed6ea366b804209cdc93b870127d9d708594127332`) contains `real_design(directions,ell_max)` and `stored_to_real`/`real_to_stored` for **complex-alm Re/Im** ↔ orthonormal-real conventions. Its old WMAP consumer in `run_tensor_joint_r7.py` used full-sky NSIDE64 ud_grade and ell0..5 fit, so it is not estimator-matched to the older Planck arm.

`htt/obsstat/planck_lowell_irrep_projection.py` (SHA `ecccebc39c4814546552b9fbc6b6ed798cc644fec1f6616a26003fda17932216`) supplies explicit STF2/3 encoder/decoder and harmonic conversions for stored complex-alm convention. The two conversion entrypoints cannot be interchanged without the declared sqrt2/sine sign transformation.

The lower-dimensional algebra can run under `.venv/bin/python -B` with `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=NUMEXPR_NUM_THREADS=1`, `taskset -c 0-7`. The inventory itself read FITS headers/members and small Git blobs only.

## Scientific use and remaining boundaries

The proposed fixed-reference identity for the five octupoles,

`R_ab = <O_a,O_b> - (C_Q O_a)^T M_Q^{-1}(C_Q O_b)`,

is an exact kernel Gram matrix, hence PSD and rank≤4 when Q≠0. For already known full O_a, positivity is an algebraic identity rather than an independent empirical consistency test. A useful new question is the attainable joint lift when only contractions/selected Gram constraints are retained, or the amount of actual inter-product discrepancy hidden by the contraction. The real-data test should report those hidden/visible fractions, all reference-Q sensitivity, common-estimator sensitivity and paired-noise responses. It must not identify cosmic parity violation, physical shear, five independent detection significances, or a new calibrated cosmological likelihood from these inputs alone.

Existing R32 `report/RESULT.json` and `independent_assessment/PUBLICATION_STATUS.json` were read. The 14-page source remains a scoped deterministic/conditional methods paper, with exact candidate PDF/main-TeX identities unchanged and no original42-node acceptance promotion. The new experiment is a downstream consumer; it should preserve that source unchanged.
