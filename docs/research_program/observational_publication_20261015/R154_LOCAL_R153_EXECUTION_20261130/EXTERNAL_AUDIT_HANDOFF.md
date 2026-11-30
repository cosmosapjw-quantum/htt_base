# External audit handoff: R154, local execution of R153-CLOUD (state of 2026-12-01)

Claim ceiling: deterministic templates of single histories. Nothing here is a fit, a detection, a covariance, a null or
a family attribution. No observational data were used. Earlier conclusions were not edited. The results are frozen as
they stood at htt_base `5bf03efbe`; this file and `SHA256SUMS` are the only additions, and open questions are listed
rather than resolved.

Korean originals: `RESULTS_KO.md` (results), `F0_REVIEW_KO.md` (code review), `C2_TABLE_KO.md` (table per round).
The task text and its acceptance criteria are in `../R153_CLOUD_REGULAR_MASSIVE_SKY_20261130/LOCAL_AGENT_HANDOFF.md`
(sections 2 and 4).

## 1. Where things are

| Item | Location |
|---|---|
| Results and drivers | htt_base, branch `research/r69-observable-physics-bridges-20261118`: this directory and `scripts/r154/` |
| R153 code under test | bass `bf6de531` (`research/r153-cloud-native-universal-sky-20261130`), rec_bianchi `b4e5017f`, rei_bianchi `bf254cea`; pins in `NATIVE_PINS.json` of the R153 directory |
| Local merges (`--no-ff`) | bass `13a9410e` on `research/r109-native-nonlinear-sky-20261124`; rec_bianchi `bd301edd` on `research/r109-finite-tilt-ray-thomson-20261124`; rei_bianchi `38fa3f392` on `research/htt-tilted-thomson-20261124`; htt_base `1c316ba0a` |
| Local code change | bass `4f429764`, `_rustcore/src/homogeneous_sky/initial.rs`: a relative Codazzi gate for flux-free slices. It only adds rejections |
| Compute binary | built from the pin `bf6de531`, before `4f429764`; hashes in `F_STAGE.json` and at the head of each JSON |
| File hashes | `SHA256SUMS` |
| Not in Git | raw run directories (7.3 GB, local only). The committed JSON and NPZ files were extracted from them |

## 2. Verdicts as recorded

| Stage | Verdict | Evidence |
|---|---|---|
| F0 review | no blocking defect; F0-1 fixed in bass `4f429764`, F0-2 to F0-6 recorded only | `F0_REVIEW_KO.md`, `F0_INDEPENDENT_CHECKS.json`, `F0_EDGE_PROBES.json` |
| F1, F2 | BASS 326, REC 150, REI 358 passed, 0 failed; legacy identity 14/14. With `4f429764`: BASS 327, 14/14 | `F_STAGE.json`, `F1_*.json` |
| F3 | every compared value of the five reports identical | `F3_COMPARE.json` |
| C1 atlas | passes on the largest mode of each component; not established for l >= 4 (section 3) | `C1_REGULAR_ATLAS.json`, `C1_PER_ELL.json`, `C1_TEMPLATES.npz` |
| C2 re-baseline | table complete; one label is wrong (section 3) | `C2_REBASELINE.json`, `C2_TEMPLATES.npz` |
| C3 polarization | table complete | `C3_POLARIZATION.json` |
| C4 massive neutrinos | passes from 2048 steps; not at 1024 | `C4_MASSIVE.json` |
| C5 tilt | balance closures meet the Codazzi criterion; two criteria not met (section 3) | `C5_TILT.json`, `C5_SHEAR_DRIFT.json` |
| C6 early harmonic routes | 0 failures; gaps against rays T 8.9e-10, E 4.4e-8, B 7.7e-8 | `C6_ROUTES.json` |
| C7 species chemistry | BLOCKED_INPUT, not run | `C7_SPECIES_COVERAGE.json` |

## 3. Criteria not met, and known defects

1. **C1, l >= 4.** The z_i-pair criterion (T 1e-6, E 1e-4) holds when a gap is divided by the largest mode of the
   component, which is the quadrupole. Divided per l, l = 4 reaches T 2.9e-5 (gap 3.5e-14 on 1.2e-9) and E 3.0e-3
   (gap 2.0e-14 on 6.6e-12), both in type IX. These gaps are at the absolute floor of the replay, about 2e-14 to
   4e-14 there. The handoff text says "where the component is above 1e-12" and can be read either way; under the
   per-l reading the criterion fails. Only one structure scale (1.2e-5 at z = 1e5) was run.
2. **C2, label of slice s079.** Found while preparing this handoff; not corrected. Type VII_h, round R121. The old
   shear is 0 and the regular shear is 5.0e-25, which is roundoff. `c2_rebaseline.py` tests `t == 0` exactly, so the
   slice is labelled `zero_shear_start` instead of `no_shear_either`. Corrected counts would be zero_shear_start 11 and
   no_shear_either 13. Thirteen `decaying_mode_model` slices also have a regular shear of 4e-21 or less. Their label is
   right, but their shear ratio (up to 1.4e21) is meaningless.
3. **C4, 1024 steps.** The massive Omega today differs from the quadrature by 1.0e-5 to 1.2e-5 against 1e-5. At 2048
   steps the gap is 2.1e-6 to 2.8e-6, at 4096 steps at most 4e-7. At l = 4 the EE and BB differences reach 1.1e-2; the
   amplitudes are 3.5e-13 and 1.1e-14, below the 1e-12 floor, and were not judged.
4. **C5, stream velocity times a.** The criterion is 1e-6. Type I meets it (1.8e-8). VII_h meets it to z = 1100 (6.5e-8)
   but changes by 1.2e-4 to z = 0. We read this as the physical drift of a geodesic in a sheared background.
   `C5_SHEAR_DRIFT.json` predicts it to 2.9e-8 from the change of the neutrino anisotropic stress. That prediction uses
   the solver's own shear and the free-streaming relation at first order, so it does not test the shear itself.
5. **C5, shear closure.** Codazzi 3.3e-9 (CDM velocity 1e-5) and 3.3e-8 (1e-4) against 1e-10. Doubling the steps at
   1e-4 halves both Codazzi and Gauss (first order). Initial |Sigma| is 0.035 and 0.34. At 1e-3 the solver refuses
   the slice because the matter density is not positive.
6. **C5, dipole.** In VII_h the l = 1 mode and the boost computed from observer and photon frames differ by 1.6e-4
   relative (8.9e-4 at velocity 1e-5). A coupling to the quadrupole (1.7e-4) is our interpretation; it was not derived.
   With the neutrino carrier the photons do not move, the dipole is about 1e-10, and the relative gap (0.44 to 0.75)
   has no meaning.
7. **C2 start.** The R153 handoff says the old templates start near z = 1100. Every recorded R119-R151 plan starts at
   z = 1600, and the matching was done there. The repository record was followed.
8. **C3 split.** The recombination share of EE (9.7e-5 at l = 2, 4.8e-4 at l = 3) is a ratio of C_l. The cross term
   between recombination and reionization is not separated, so it is not an additive split.
9. **C6 timings** were taken on a CPU shared with other lanes and are not benchmarks.

## 4. Questions for the owner that are open (please comment)

- **Q1. The 118 decaying_mode_model slices of C2.** 55 have a nonzero regular shear, and the old shear exceeds it by a
  factor of 6.0 to 9.1e4 (median 68). For the other 63 the regular shear is zero (50 exactly, 13 to roundoff): the
  regular counterpart has no shear. Nothing was replaced and no earlier conclusion was changed. Should they be kept as
  decaying-mode models, withdrawn, or replaced round by round? Which earlier statements depend on them?
- **Q2. Shear closure.** Is the first-order convergence a defect to fix (a design note comes first), or a limit of use,
  as rule R3 of the R153 handoff suggests?
- **Q3. Criterion for velocity times a.** Should it be applied after removing the predicted drift? If the literal
  criterion is kept, VII_h fails at z = 0.
- **Q4. REC species reference.** It covers z <= 2800, with gaps at 1650-1600 and 20-0. A HeIII kinetic owner above the
  He I phase is also missing. Should the reference be extended to z = 1e5 so that C7 can run?

T1 to T6 of the R153 handoff (section 5) remain on hold; no code was written for them.

## 5. Questions for the auditor

- **A1.** Are the Codazzi sign and normalization, the regular coefficients and the Saha constants right? Our checks do
  not call R153 code (`scripts/r154/f0_independent_checks.py`), but the same local session wrote and ran them.
- **A2.** Is the relative gate of bass `4f429764` (|L(Sigma)| <= 1e-2 |N| |Sigma| plus a roundoff floor, for flux-free
  slices only) sound? Could it reject a valid slice or still pass a bad one?
- **A3.** Which reading of the C1 criterion is right (section 3, item 1)? Is the l >= 4 gap really roundoff? A run at a
  larger structure scale would test this; it has not been done.
- **A4.** Is the factor-3 rule a fair basis for the C2 labels when the regular shear is zero or of order 1e-9? The 16
  under_sheared slices and 5 of the zero_shear slices have a regular shear between 1e-12 and 1e-8.
- **A5.** Is the drift explanation of section 3, item 4 sufficient without an independent geodesic integration?
- **A6.** What sets the order of the shear closure: the closure, the start, or the time stepping?
- **A7.** Can the dipole difference of section 3, item 6 be derived from the quadrupole coupling?
- **A8.** The five R153 reports were reproduced with deviation 0 from another build. Does `f3_compare.py` compare every
  numerical leaf it should? It excludes wall-clock values and binary hashes, and summarizes gaps and constraint
  residuals in a separate class.

## 6. Independence and coverage

- Computations, analysis and this text come from one local agent session. The F0 review was made by that session, which
  did not write the R153 code. No third party has reviewed the R154 drivers or numbers.
- F3 reproduces R153 values with R153 code, so it tests reproducibility, not correctness.
- Not tested: more than one structure scale in C1; tilt in C1; starts inside recombination; the matched-recombination
  reference expansion with massive species; the production compute with the binary that contains `4f429764` (only the
  tests, the legacy identity and 108 regular-atlas files were compared).

## 7. Reproduce

1. Check out the three pins. Build `homogeneous_sky` (bass), `rec_early_history` (rec_bianchi) and the
   `bass_ionization` example (rei_bianchi) with `--release --locked`. Put them in `RUN_ROOT/bin` as `hs_new`,
   `rec_early_history` and `bass_ionization`, and the uncompressed REI file
   `research/rei_igm_sync_20261116/approximation_validity/incremental_fifth/results_five/five_case_abundances.csv.gz`
   as `AX08.csv`. C7 also reads `RUN_ROOT/src/rec/research/r116_species_thermal/*.tsv.gz` (the rec_bianchi checkout).
   F0-6 in `F0_REVIEW_KO.md` lists paths that a sparse checkout also needs.
2. Set `R154_BASS_TREE` to the bass checkout and `R154_REC_HISTORY` to the REC file
   `research/rec_r3o_grid_frontiers_20261019/reused_h_trace_001/producer_inputs/independent_integer_z_history.csv`.
   Input hashes are at the head of each JSON. Binary hashes depend on the build path and toolchain.
3. From `scripts/r154`, with Python, NumPy and SciPy:
   - `c1_atlas.py`, `c2_rebaseline.py`, `c456.py c4`, `c456.py c5`, `c456.py c6`: `--run-root RUN_ROOT --work WORK --out OUT`
     (optional `--workers`, `--threads`); runs resume from finished directories.
   - `c7_species_coverage.py`, `f0_edge_probes.py`, `c1_per_ell.py`: `--run-root RUN_ROOT --work WORK --out OUT`
   - `f0_independent_checks.py`: `--out OUT`; `c5_shear_drift.py`: `--work WORK --c5 C5_TILT.json --out OUT`;
     `f3_compare.py`: `--pair NAME LOCAL CLOUD` (repeatable) `--out OUT`.
   - `c1_per_ell.py` and `c5_shear_drift.py` read the raw run directories of C1 and C5.
4. Verify this directory with `sha256sum -c SHA256SUMS`.
