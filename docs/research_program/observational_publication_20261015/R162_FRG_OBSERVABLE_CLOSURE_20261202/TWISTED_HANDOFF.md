# PR3 Commander twisted-background likelihood

The original B03 J2 grid was stopped while BASS was changing. In R156 the 10 partial runs contributed 60 rounded h=0 rows, each through n=1.5. They lack the original null count, grid-resolution flag, and complete precision record. The workstation had no completed setting in the J2 output directory. No subsequent finished J2 campaign was found in the inspected Git history. R162 computed four previously unreported h=0.25 rows with the original R155 BASS templates, R3.00 Commander inpainted intensity and common mask, and Planck fiducial TT spectrum. It retained the full original per-setting random sequence. No completed case was rerun.

| Mask, 440 arcmin, Nside 16 | n | observed shear norm 95% | upper null count | coverage of 200 injected skies | axis grid |
|---|---|---:|---:|---:|---|
| 0.9 | .05 | 1.31508e-5 | 197/201 | .970 | resolved |
| 0.9 | .10 | 1.30499e-5 | 199/201 | .980 | resolved |
| 0.8 | .05 | 1.34268e-5 | 196/201 | .995 | resolved |
| 0.8 | .10 | 1.33292e-5 | 194/201 | .970 | resolved |

Acceptance in R155 LOCAL_AGENT_HANDOFF J2 requires coverage ≥ .90, the grid to resolve the template, and the small-twist comparison to agree with matched J1 within about 15%. For n=.05 the two values differ from R156's comparable fixed-shape, radial-prior J1 value 1.354e-5 by 2.9% and 0.84%. A null count of 1 or 2/201 surviving mask and map variations would call for a foreground residual check. These four upper counts give no such indication. Each row retains its full-width prior dependence, log evidence, injection band and input identities in TWISTED_COMMANDER.json. Scientific use is conditional on the specified old BASS transfer; the R156 J8 independent replay matched 13 template arrays at that pin. A newly selected producer version needs a fresh comparison and a separate output root.

## Local replay

Use the repository checkout containing scripts/r162, the existing healpy/SciPy NumPy environment, and the R156 files. Commands below start with a plan only. To execute on this workstation, append `--run` to the same command. Under the current Commander-only component scope run only Commander. The optional SMICA enumeration preserves the historical J2 specification.

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
program=docs/research_program/observational_publication_20261015
prior="$program/R155_CLOUD_CONVERGENT_CLOSURE_20261201"
# Set archived_rows to the R162 TWISTED_COMMANDER.json in this revision.
archived_rows=$(find "$program" -path '*R162*' -name TWISTED_COMMANDER.json -print -quit)
.venv/bin/python -m scripts.r162.twisted_campaign \
  --templates "$prior/TWIST_TEMPLATES.npz" --twist "$prior/TWIST.json" \
  --data-root /home/cosmosapjw/htt-r156-run-20261201/data \
  --output-dir /home/cosmosapjw/htt-r156-run-20261201/j2_r162 \
  --prior-rows "$archived_rows" --component commander --cached-geometry
```

The campaign includes each of the six thresholds/beams (threshold .8/.9/.95 × 440/600 arcmin), plus the low-ℓ theory ×.8 and ×1.2 variants at threshold .9 and 440 arcmin, with nine cases each. It includes the isolated n=3 run at threshold .9, 220 arcmin, Nside 32. These are 73 rows per component. There are 69 full Commander rows outstanding after the four new ones; the original two-component historical grid has 142 outstanding. The runner uses SO(3) orientation averaging with the original uniform measure on axis and handedness, 280 amplitude points, seed 155, 200 nulls and 200 injections per template. For the high-resolution standalone n=3 setting it follows the original single-tag seed sequence. For regular settings it advances every draw consumed by skipped full-order cases. Atomic per-row receipts and matched input/source hashes support restarts. A partial progress line cannot satisfy a missing original acceptance condition.

The optimized path stores a float64 norm for each handed orientation and reuses its data-independent harmonic Gram across scans. The second bank keeps the original fresh null/injection draws and template rotations. A max-shifted, in-place log-sum-exp uses the same grid and relative orientation weights. No interpolation or pruning of any angle or amplitude is used. Validation on the workstation compares original versus optimized best fits, norms, and log likelihood, changes templates/angle order to test cache invalidation, tests the exact NumPy RNG state after two skips, and checks atomic no-overwrite (three tests passed). SHA-256 hashes in the results distinguish the two executed program snapshots from later CLI/handoff changes.

Original 0.9 row pair took 94.07 s, 3,333,476 KiB peak; optimized 0.8 took 66.19 s, 3,340,216 KiB peak including map preprocessing. On a common synthetic subproblem with cut 21, two equatorial rings (512 handed orientations), 280 grid points and 201 data columns, original and cached group log likelihoods agreed within 8.9e-16. The single measurements took 10.719 s original, 0.277 s cold-cache, 0.248 s second bank. Host load affects timings; this small timing does not establish whole-campaign speedup.

For the n=3 template, cut 21 and l95=18 imply axis Nside 32 and 2,433,024 handed orientations for both Nside 16 beams and the Nside 32/220′ test; each case evaluates 273,179,934,720 fixed-grid likelihood terms across both banks. The norm cache alone takes 18.6 MiB; caching all rotated 484-component vectors would exceed 8.7 GiB, so the driver regenerates those vectors per group. Straight scaling of just the two cached equatorial-ring timings suggests about 42 minutes per n=3 case; ring sizes change, and this excludes I/O, Cholesky, basis construction and OS contention. Nside 32 can have ~10,000 retained pixels: each dense float64 covariance-sized array alone is ~0.8 GB and several are live during setup. Record measured peak RSS locally. Completed 0.9 and 0.8 product times are the available end-to-end measurements.
