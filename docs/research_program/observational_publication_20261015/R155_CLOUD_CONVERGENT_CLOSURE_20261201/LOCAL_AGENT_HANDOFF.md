# R155-CLOUD handoff to the local session: data analysis toward the six results

State of 2026-12-01. Read `RESULTS_KO.md` first, then `NODE_CLOSURE.json`. The theory is
in BASS `research/r155_cloud_convergent_closure/THEORY.md` (Phases 1-10).

## 0. Position

R155 reduces the regular homogeneous (Bianchi) class to one trace-free tensor at leading
order and bounds it with the Commander temperature quadrupole: |Sigma0|_F < 1.83e-5
(95 %). That bound is 2.6 decades or more below the apparent CF4 quadrupole and gives
ceilings for distance and drift. Programming for the remaining analyses is done; what is
left needs the local data. The aim is final outputs for the six papers, not new branches
of the graph.

Rules for this round.

- Add no node and no edge. Change no canonical state: write proposals, the owner decides.
- Write to a new directory `R156_LOCAL_R155_EXECUTION_YYYYMMDD/`. Do not edit the files of
  this directory; a replication that disagrees is recorded there with both values.
- Separate facts, interpretation and open points. A run that was not made is `NOT_RUN`.
- Synthetic numbers (`TWISTED_SYNTHETIC.json`) are expectations, never results.
- No statement about an anomaly from the l = 2 polarization of the FFP10 bank
  (`NULL_TREATMENT.json`).

## 1. Fetch and verify (about 15 minutes)

| Repository | Branch | Head |
|---|---|---|
| bass | `research/r155-cloud-convergent-closure-20261201` | `c8034749` (base `4f429764`) |
| htt_base | `research/r155-cloud-convergent-closure-20261201` | record commit `c1b01727`, then the push record (`PUSH_RECORD.json`); base `3a21b92c` |
| rec_bianchi, rei_bianchi | unchanged | `bd301edd`, `38fa3f39` |

```sh
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
R=docs/research_program/observational_publication_20261015
C=$R/R155_CLOUD_CONVERGENT_CLOSURE_20261201
.venv/bin/python -B -m pytest tests/r155 -q -p no:cacheprovider        # 51 passed
(cd ../bass/_rustcore && cargo test --release --locked)                 # 41 suites, 327 passed
```

Replay the five results from committed inputs into a scratch directory with the commands
of `RESULTS_KO.md`, section 4, and compare numbers with the files here
(`NATIVE_PINS.json` holds the hashes). Expected: identical up to the last digits of the
linear algebra. Report any leaf that differs by more than 1e-9 relative.

## 2. Jobs, in order of value

Each job names its nodes, inputs, command, what to record and what would overturn the
cloud result.

### J1. Tensor limit from independent reductions (P5: B03, B04; P1: SQ-P1-ANCHOR)

The cloud limit uses the R105 reduction of Commander (l <= 256 kernel) and the FFP10
pairs; SMICA was checked only against the Commander bank (`COMPONENT_CHECK.json`,
+0.09 %).

1. Rebuild the 15-coefficient reduction for SMICA (and NILC, SEVEM if present) with
   their own FFP10 CMB and noise simulations through `scripts/r105/commander_transfer.py`
   (`reduce_files`), in the layout of `COMMANDER_INPUTS.npz` (`observed` (15,), `signal`,
   `noise`, `paired` (300, 15)).
2. Run `scripts.r155.commander_tensor` on each bundle with `--transfer $C/TRANSFER.json`.
3. Repeat the Commander reduction with the kernel cut raised (512) or with a pixel-space
   fit, to measure the dependence on the kernel.

Record: the 95 % limit per map and kernel, the improvement rank, ln B.
Overturns: a limit that moves by more than 10 % between maps or kernels; a rank of the
improvement at or below 5/301.

### J2. Twisted backgrounds on the actual map (P5: B03)

`scripts/r155/twisted_limit.py` in data mode. Inputs: the component-separated
temperature map with its inpainted column, the common intensity mask, and the Planck
best-fit theory table (`DATA_PREPARATION.json`, item 1; download it, record size and
SHA-256).

```sh
PL=/mnt/extdrive/workdir/raw/planck_data
.venv/bin/python -B -m scripts.r155.twisted_limit \
  --templates $C/TWIST_TEMPLATES.npz --twist $C/TWIST.json \
  --map $PL/COM_CMB_IQU-commander_2048_R3.00_full.fits --map-field I_STOKES_INP \
  --mask $PL/COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits --mask-field 0 \
  --theory $PL/COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt \
  --n-sim 200 --axis-nside-cap 32 --output NEW_DIR/TWISTED_COMMANDER.json
```

Check the column names in the FITS header before the run (`--map-field` takes a name or
an index; the script lists the columns if the name is absent). The map unit is assumed to
be kelvin (`--map-unit-uk 1e6`). If the map has no inpainted column, do not smooth across
the Galactic plane: stop and record it.

Runs to make: Commander and SMICA; mask threshold 0.8, 0.9, 0.95; beam 440 and 600
arcmin; for n = 3 also `--nside 32 --fwhm-arcmin 220` (the 440 arcmin beam keeps only
l <= 21 of that template; at N_side 32 the covariance is a dense matrix of about 10^4
rows, so check the memory first); the fiducial C_l with l = 2..5 scaled by 0.8 and 1.2 (edit a
copy of the theory table) to show the dependence on the assumed spectrum.

Record per case: `delta_95`, `shear_norm_95`, the expected band, the coverage, the null
count of the best fit, `grid_resolves_template`.
Accept a limit only if coverage >= 0.9 and the grid resolves the template (raise
`--axis-nside-cap` otherwise). Consistency: for n = 0.05 the shear limit must agree with
J1 within about 15 % (synthetic expectation 1.74e-5 against 1.83e-5).
Overturns: a best fit whose null count is 1 or 2 of 201 in a case that survives the mask
and map variations. Then examine foreground residuals near the mask edge before any
reading; do not call it a detection.

Synthetic expectations (plateau spectrum, f_sky 0.81): shear norm limits 1.7e-5
(n <= 0.2), 1.35e-5 (0.4), 2.2e-6 (0.8), 7.5e-7 (1.5), 2.3e-7 (3).

### J3. P2 closing analysis (L03, L04)

The cloud numbers come from the committed reduction. Replicate
`scripts.r155.null_treatment`; if J1 produced bundles for other maps, run it on them too.
Record the table of `RESULTS_KO.md` 1.3 per map. The reading to draft for L05 is a robust
negative: the temperature view is unremarkable (upper 287/301, lower 15/301), the
polarization views depend on the treatment of the bank mean.

### J4. P1 with the physical anchor (S02, S03, S04)

Replicate `scripts.r155.p1_anchor`. Then S03: rerun the P1 functional with the declared
depth and selection variants of `CONTINUATION_20261018/P1` from the CF4 source and
evaluate `anchored_score` at the physical anchor for each variant. Record the least score
per variant. The cloud value is 459 (393 to 772 over anchor variants).
Overturns: a variant in which the least score falls below 10.

### J5. P3: is the apparent quadrupole a velocity effect? (SQ-CF4, H02, H04, H05)

Existing jobs `cf4_overlap`, `cf4_kband`, `cf4_twompp`, `cf4_joint`. Download the 2M++
field first (`DATA_PREPARATION.json`, item 2); confirm the axis order on a known structure
before use. The question is no longer whether a homogeneous shear fits: it cannot
(`REGULAR_OPTICS.json`). Record how much of the apparent STF the 2M++ velocity model
removes in each window, with the covariance that includes the velocity field.

### J6. P4: kinematic test of the radio dipole (SQ-RADIO, SQ-FRAME, V05, PHY-03)

Existing jobs `radio_c1`, `radio_racs`, `frame_registry`, `frame_lie`. Use the dipole law
d = b - (4/5) Q b for T / T_0 - 1: a global tilt and a local boost differ by |Q| < 3.4e-5,
so the two columns are not separable by the CMB dipole. Record the radio amplitude and
direction against the kinematic expectation as a null test; V06 states the
non-identifiability.

### J7. P6: quadrupole proper motion as a null (SQ-GAIA, K03, K05; K04)

Existing jobs `gaia_replay`, `gaia_agn_split`, `gaia_frame`. Record the fitted l = 2
E-type amplitude and its error against the ceiling 1.86e-4 micro-arcsec per year
(`REGULAR_OPTICS.json`), per redshift shell with K_D(z).

### J8. Code checks (SQ-NATIVE, B02, SQ-OPTICAL)

- Rerun the BASS stages (`README_KO.md`, section 4) with local binaries and compare with
  `RESULTS/` (g_T, g_E to 1e-6; twist templates to 1e-6 relative).
- One run of the R100 ray tracer (`scripts/r100/optical_drift.py`,
  `finite_redshift_position_drift`) on an `OpticalHistory` built from
  `REGULAR_HISTORY.json` with a small shear: the projected distance and drift must follow
  K_L(z) and K_D(z) of `REGULAR_OPTICS.json`.

## 3. For the owner

- Acceptance in scope of the eleven `acceptance_review` nodes of `NODE_CLOSURE.json`.
- The four proposals Q1 to Q4 of BASS `THEORY.md`, Phase 10.
- Novelty of the P5 statement against Saadeh et al. 2016 (PRL 117, 131302) and Pontzen and
  Challinor 2011: the reduction to one tensor for all types, the type-wise shape sets and
  the limits for types that were not fitted before.
- Whether the decaying-mode family and the tilted and rotating sectors become targets;
  they are outside every R155 statement.

## 4. Return format

One file `RESULTS_KO.md` in the new directory with, per job: status (`DONE`, `PARTIAL`,
`NOT_RUN` with the reason), inputs with SHA-256, the command, the numbers, the comparison
with the cloud value, and the three headings facts / interpretation / open. Push the
branch and report the heads.

## 5. Prompt to paste

```
Fetch bass and htt_base branch research/r155-cloud-convergent-closure-20261201.
Read htt_base docs/research_program/observational_publication_20261015/
R155_CLOUD_CONVERGENT_CLOSURE_20261201/LOCAL_AGENT_HANDOFF.md, RESULTS_KO.md and
NODE_CLOSURE.json, and BASS research/r155_cloud_convergent_closure/THEORY.md Phase 10.
Verify (section 1), then run jobs J1 to J8 in that order with the local data; J1 and J2
come first. Do data analysis only: the code is written; fix a defect if one blocks a job
and report it. Add no DAG node, change no canonical state, do not edit the R155 record.
Write results to R156_LOCAL_R155_EXECUTION_<date>/ with facts, interpretation and open
points separated, mark anything not run as NOT_RUN, treat synthetic numbers as
expectations only, and make no anomaly claim from l = 2 polarization. Download only the
two items of DATA_PREPARATION.json and record size and SHA-256. Commit, push the branch
and report the heads and the per-job table.
```
