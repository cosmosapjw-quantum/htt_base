# R165 independent science review — Pantheon covariance and CF4 lineage

Date: 2026-12-03. Reviewer scope: read-only review of the R165 theory contract and existing Pantheon/CF4 inputs, followed by authorized, bounded calculations. Repository baseline `2da8f5a1879fa1eda58fc5e281150c936abd879f`, branch `research/r162-frg-observable-closure-20261202`. No repository, external-drive, or remote-session files were changed. These local scratch notes and a read-only audit script/result are intermediate handoff artifacts.

## Interim disposition

**Caution, with a specific blocked interpretation.** The current R165 contract's frozen full-covariance conditional endpoint comparison is a legitimate explicitly conditional comparison. A physically refitted velocity likelihood or independent validation of CF4 cannot be claimed. A naive attempt to manufacture a PV-free covariance from the public component files fails a necessary positive-definiteness condition. Keeping the conditional claim boundary avoids a blocking scientific defect. Production C9 review is pending separately.

## Reproducible calculation

- Script: `/workspace/scratch/471d2068fd01/independent_pantheon_audit.py`.
- Full result: `/workspace/scratch/471d2068fd01/independent_pantheon_audit_results.json`.
- Remote working directory: `/home/cosmosapjw/Dropbox/bianchi/htt_base`.
- Execution: `.venv/bin/python -` with script supplied verbatim on stdin; `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`. No network I/O or writes by the script. Actual exit status 0, runtime 1.94 s.
- Runtime: Python 3.12.3, NumPy 2.5.4, pandas 3.1.1, SciPy 1.18.1, Linux x86_64.
- The JSON records before/after SHA256 for all inputs, current HEAD, tracked dirty paths, original row indices, and the complete 349-CID geometric-candidate ledger. Every recorded input hash was unchanged.
- Finite assertion tested: covariance symmetry, eigenvalues and Cholesky validity on the exact frozen 411 non-calibrator rows with `0.023 < zHD <= 0.10`, plus source-column counts and geometric associations. This does not reconstruct a physical covariance or prove independence.

## 1. Public VPEC grouping cannot be subtracted as a common additive covariance

All covariance matrices were parsed using their leading dimension 1701, reshaped to 1701 x 1701, and identically restricted to the 411 rows. Units below are mag squared. No clipping, jitter or projection was used.

| Matrix | Minimum eigenvalue | Negative eigenvalues | Cholesky |
|---|---:|---:|---|
| Released STAT+SYS, C | 0.00525155758768 | 0 | succeeds |
| Released STATONLY, S | 0.00510016815630 | 0 | succeeds |
| Released VPEC group, V | 0.00629244720503 | 0 | succeeds |
| C-S | -0.00013130820456 | 43 | fails |
| V-S | -0.04271644920892 | 88 | fails |
| C-V+S | -0.01374578915290 | 13 | fails |
| Hypothetical C-diag(eVPEC squared) | 0.00246267659620 | 0 | succeeds |
| Hypothetical C-[sameCID(i,j) eVPEC_i eVPEC_j] | -0.08176458183718 | 2 | fails |

The VPEC grouping demonstrably does not have STATONLY as a common full additive baseline. For duplicate CID 1999gp, S_ij=0.00442895 but V_ij=0; their subtraction introduces a negative off-diagonal contribution. The release README explicitly says STATONLY contains intrinsic-scatter off-diagonals for the same SN observed by different surveys. Therefore dropping those terms while pretending the group files share the same statistical baseline is not justified.

An additional diagnostic, C-V+diag(diag(S)), is SPD (minimum 0.00521680156892), while V-diag(diag(S)) still has minimum -0.00014298716728. This may suggest differing duplicate-SN treatments and numerical precision, but **SPD alone is not provenance**. It does not establish that the resulting matrix is the officially intended PV-free covariance. Do not promote this diagnostic to a replacement.

The public source-directory metadata at release `c447f0fea703fcd0fff57de5000947b5ca81286b` gives VPEC blob `ecc6e59a3e954f93ece55f0883c3cf104d9329fc`; recomputing the Git blob hash of the existing local VPEC file agrees. Thus the failure is not explained by an unverified local file substitution.

### Column-based subtraction is a hypothetical sensitivity only

Although subtracting the diagonal eVPEC column squared leaves an SPD matrix on these rows, it is not justified as complete removal of physical PV uncertainty. Shared-CID subtraction is invalid as a covariance, and the column itself exhibits a documented semantic mismatch. For both observations of CID 2005eu:

- zHD=0.03516, zCMB=0.03369, zHDERR=0.00507, VPECERR=250 km/s.
- m_b_corr_err_VPEC=0.3185 mag, while a pure 250 km/s redshift error at this redshift is approximately 0.052 mag.
- The supplied value instead approximately equals `(5/ln(10)) (1+zHD)/(zHD(1+zHD/2)) zHDERR`, which uses the much larger combined redshift error.
- The hypothetical shared PV term is 0.10144225 mag squared, whereas the released statistical off-diagonal is only 0.00476291 mag squared.

The README describes this column as VPECERR propagated under a fiducial LCDM model, but the counterexample prevents using that description as proof that every value isolates PV variance. The underlying measurement/redshift construction must be recovered before physical subtraction. A retained sensitivity should be named explicitly as subtraction of the supplied column, with failure of the shared-CID variant reported.

### Literature and source semantics

The official release README was fetched at the exact release commit through the GitHub connector; blob `8d2d0b9af0633573b4d1c190e44adcd135bbec85`. An identical already-local README exists at `/mnt/extdrive/workdir/raw/observational_bundles/PantheonPlus_SH0ES/README` with its source blob recorded in `MANIFEST_GIT_SHA1.csv`.

- README: https://github.com/PantheonPlusSH0ES/DataRelease/blob/c447f0fea703fcd0fff57de5000947b5ca81286b/Pantheon%2B_Data/4_DISTANCES_AND_COVAR/README
- Brout et al. (2022), *The Pantheon+ Analysis: Cosmological Constraints*, equations (3) and (5), and section 3.1.3. Equation (5) states that shared-SN off-diagonals contain floor, lensing, redshift and PV contributions. Section 3.1.3 describes a 240 km/s floor after other covariance contributions, while the DAT VPECERR column is 250 km/s. These are additional reasons to avoid a guessed subtraction. Primary paper: https://pure.port.ac.uk/ws/portalfiles/portal/61191181/Brout_2022_ApJ_938_110.pdf
- Stiskalek, Desmond & Lavaux, arXiv:2509.14997v2, section 3.2, explicitly use a reduced covariance supplied by Anthony Carr in private communication; they do not state that it equals full minus the public VPEC grouping. https://arxiv.org/html/2509.14997v2

## 2. CF4/Pantheon overlap is substantial, but the available IDs do not close exact genealogy

Current CF4 tables were read through the hash-checking `scripts/cf4_release.py` owner. Counts from the current EDD release:

- 55,874 galaxy rows in kallcf4; 1,004 have an SNIa modulus.
- 38,057 total group rows; 35,932 groups in the owner's `0.01 <= Vcmb/c <= 0.10` selection.
- 854 selected groups have Nsn>0 or a positive DM_SNIa; 35,078 do not.
- The result records the exact PGC IDs of the no-SNIa subset. This subset is an explicit catalogue selection, not an independent reconstruction.

The Pantheon DAT has **zero valid HOST_RA/HOST_DEC pairs** on the 411 rows. `kcf4sniagroup.csv` provides PGC/group distances and positions, but no Pantheon CID. `kallcf4.csv` has PGC, 1PGC, SNIa distance and galaxy coordinates but no CID. Therefore no exact CID-to-host-to-group identity crosswalk can be certified solely from these tables.

A read-only candidate ledger uses each unique Pantheon CID's actual SN RA/DEC and the nearest of the 1,004 EDD SNIa-host entries, retaining second-neighbour separation and velocity difference. This is useful evidence of dependency, but it is deliberately not certified identity.

| Radius | abs(c zCMB-Vcmb) <= 500 km/s | <= 1500 km/s |
|---:|---:|---:|
| 5 arcsec | 118 | 121 |
| 10 arcsec | 190 | 195 |
| 30 arcsec | 302 | 313 |
| 60 arcsec | 328 | 339 |

These counts are out of 349 unique CIDs. Several entries are exactly coincident at the released coordinate precision and have velocity differences around 1 km/s: ASASSN-15jt -> PGC94030/1PGC44715, PS15bbn -> PGC9003177/1PGC3091040, SN2017coa -> PGC9003191, 2014bj -> PGC5068220/1PGC63099, 2008050 -> PGC9003159, 2007kh -> PGC5067986, SN2016ixf -> PGC9003190, and PS15bwh -> PGC9003180. This is strong evidence against treating the frozen CF4 field predictions as independent Pantheon validation.

The EDD catalogue documentation exposes a `kpantheonshoes` schema that includes a host/group PGC relation, but no such local file was found in the bounded raw-file search; no new table was downloaded. Exact overlap reconciliation would require an already-local authoritative CID-host crosswalk or a later explicitly authorized source acquisition. It is not necessary to block the current conditional endpoint diagnostic.

Dropping SNIa groups from a *new direct catalogue estimator* is feasible from the current EDD tables. It cannot retroactively remove those data from already-published CF4, CF4-GP or CF4pp velocity grids, nor remove the common calibration network, spatially correlated structure, or reuse of non-SN groups in the same reconstruction. Consequently an “independent nonSN validation” label would be false without an appropriate training-data exclusion or covariance model.

## Input identity

All paths below are on device cosmosapjw. Full before/after evidence is in the JSON.

| Input | SHA256 |
|---|---|
| Pantheon DAT | 1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8 |
| Pantheon STAT+SYS | abf806d966485e64afdb359c87bffc0ecc00d05eff0a31ced66f247385df0fdc |
| Pantheon STATONLY | 9f177129a332735d3637affd20054080d5260815f3ca0809120c05b2c902297f |
| Pantheon VPEC grouping | 6a88ca946c86c20914e0dfdcbdf8caea7610f9d5bab99ff96579ff8a38a39c51 |
| kallcf4 | be66e6b5dd0829333245b06caa7f8f12d7c4f104b2cb7d0cbb4cc47e6d418690 |
| kcf4allgroup | c41f3c480a0d20d45076e6542412650b7449cc08da63989ddf58274144ca4829 |
| kcf4allvel | d1a658b6d76e571b6f33eb3aab47ccc8344b7b3c43f8c794110aaf34693a5484 |
| kcf4sniagroup | acc26c99f13f3245627f7ea8867c71971ed0c089b8304d40882e0e9624d35559 |

## Required handoff boundaries

1. Preserve the full released covariance as the principal conditional comparison. Report naive-subtraction failures and any explicitly hypothetical diagonal sensitivity without claiming physical covariance reconstruction.
2. Keep cross-validation scores as conditional held-out prediction. CID grouping blocks repeated light-curve leakage but does not remove reconstruction training overlap, host siblings, or common calibration.
3. Preserve the candidate-overlap ledger and no-SNIa group IDs as reusable evidence. Do not interpret angular candidates as an authoritative identifier join.
4. C9 production review remains to be done on the final modules and tests; these notes do not approve code not yet inspected.
