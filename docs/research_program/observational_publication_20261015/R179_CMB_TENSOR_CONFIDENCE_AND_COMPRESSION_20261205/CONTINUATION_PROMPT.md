# Local coding agent handoff — after R179 signed-CMB confidence manuscript

You are continuing in `/home/cosmosapjw/Dropbox/bianchi/htt_base` on
`research/r162-frg-observable-closure-20261202`.

## Verify current authority and preserve user work

Read actual `git rev-parse HEAD`, `git rev-parse HEAD^{tree}` and
`git status --porcelain=v1 -uno`; do not assume the checkout stopped moving.
R179's execution baseline is R178 commit
`1b77bed3d5304fea32dde75158d283db1ac1d36c`, tree
`8b6fa581eb1f4b98179e1f30c15a9b389e177686`.
The R179 closure commit is given by the delivery/remote Git receipt, not a
self-referential hash inside its own committed files.

Package:
`docs/research_program/observational_publication_20261015/R179_CMB_TENSOR_CONFIDENCE_AND_COMPRESSION_20261205/`

Read `BASELINE.json`, `DECISION.json`, `PRESERVATION.json`, `MANIFEST.json`,
`COMPUTATION_MANIFEST.json`, `THEORY_AND_CODE_TRACE.md`, `REVISION_LOG.md`,
`INDEPENDENT_REVIEW.md`, and `REVIEW_CLOSEOUT.md`.
Preserve all 22 baseline dirty tracked files, including seven R178 files already
zero bytes at baseline; do not restore them from Git. Use `git show` for frozen
R178 source where needed. Preserve all pre-existing untracked paths, frozen
R165–R179 numerical evidence, R78 DAG, both 291-entry PR ledgers, BASS/native
solver and theoretical manuscripts. Use this checkout and one production
writer. No clone/worktree, main merge, force push, submission or message to
another person is implied.

Resource cap: `taskset -c 0-7`, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`,
`PYTHONPATH=.:htt/src:htt`, `.venv/bin/python -B`, pytest `-p no:cacheprovider`.
Routine authorized in-scope research-branch publication uses
`git -c pack.threads=8 push`; preserve unrelated staged work.

## Results already established for this experiment

R179 completed the R1–R10/C1–C10 observational study and four bounded review
repairs. Main paper: `paper/main.tex`, `paper/main.pdf`, with JSON-generated
macros, three tables and two vector figures. It is an observational-methods
working manuscript. Decisive cosmological novelty/significance and worldwide
priority are **not established**; do not promote that field to PASS.

The primary source is R156/J1 native common-mask Commander/SMICA, 300 paired
FFP10 CMB+noise IDs, ell0..6 joint fit, retained signed ell2+3. Even150 train,
odd150 calibrate. Two products are one sky, not two cosmological samples.

* Common-only 5D cutoff: 10.96339047696; zero-shift inclusive p=144/151;
  maximum accepted coefficient norm=155.1185313859 microK.
  Conditional leading-order fixed-axis Bianchi-I endpoint interpretation:
  ||integral sigma dt||_F <=4.3968656709e-5. This is neither present sigma/H
  nor a foreground-robust limit or a general-all-type parameter constraint.
* Full paired 10D minimum=1392.5061550966 versus cutoff22.0634171507: empty.
  Minimum deterministic differential correction=2.0286822309 microK coefficient
  norm=0.572281 microK full-sphere RMS. It is not an inferred foreground.
* Full 24D/free-common12 minimum2248.5584579548 versus49.0647166445: empty.
  Pure common5 inside24D minimum2280.8720718128. Profiled p=1/151; do not
  extrapolate smaller tails or attach Gaussian sigma.
* A free differential quadrupole on the Solar-dipole axis lowers the minimum
  only to1266.3599089. It does not repair the joint fit and is not full deboosting.
* Candidatewise residual F acceptance interval=[0.4274849578,0.5725150422],
  observed common F=0.4857119083. Its inverse admits an unbounded quadrupole
  sequence even with the observed octupole fixed. Both continuum proof and
  finite-grid dominance witness are present. Computing F(x-theta) still uses
  signed x; do not equate this with retaining only the stored scalar F(x), or
  claim the full translated F-family has no information.
* Physical G_F is unmeasured. Product differences, fit-cutoff changes, template
  amplitudes and observer sensitivity are not time transport.
* A fixed public VII_h fixture was projected to ell<=6 before native response.
  Common amplitude interval=[-12.4512,6.5115] fixture units; paired region empty.
  About11.626% of total fixture power is aboveell6. This is a truncated,
  registered-orientation temperature control, not a full-template/family bound.

## Minimal public acquisition already implemented and executed

`scripts/r179/acquire.py` downloads exactly three files from author repository
`hnofi/ELC_Paper1`, commit `631a16d926abdd738e6dc5f4eff6e6a72fb11963`:
ELC94GHz, ELC100GHz and the1%mask, total3,957,120bytes. It checks expected byte
length and Git-blob SHA1 before accepting, records SHA256, fails closed for
bad cached bytes, and does not overwrite or bulk-download other inputs.

Cache: `/mnt/extdrive/htt_r179_minimal_public/`.
Raw URL prefix:
`https://raw.githubusercontent.com/hnofi/ELC_Paper1/631a16d926abdd738e6dc5f4eff6e6a72fb11963/`
Files: `ELC_Maps/ELC_94GHz.fits`, `ELC_Maps/ELC_100GHz.fits`,
`ELC_Masks/ELC_1percent_mask.fits`.

Acquisition hashes are in `ACQUISITION.json`. The ELC control is Galactic RING
N128, thermodynamic mK converted to microK from pinned author-code evidence,
delivered1-degree smoothing without deconvolution. AtL6, quadrupole product
difference3.0024349microK, F94=.5086463,F100=.5073356, disagreement1.3883%.
L12 difference2.9926687microK. This is one-sky processing sensitivity; never
reuse the native R156 FFP covariance or count extra independent skies.

## Next work: complete the bounded paper, not another identical fit loop

1. Verify the closure identities and use the existing manuscript. Incorporate
   owner-supplied author/affiliation/journal metadata in a new editorial working
   package while keeping frozen numerical evidence immutable. Do not invent
   those personal or submission details and do not submit automatically.
2. Tighten prose/figures only within the present claim ceiling. Closest priors
   include Bunn1996, Campanelli2007, Cea2020, Saadeh2016, Tedesco2026 including
   the25-November preprint, Dufour2006, Messoudi2022, Novaes2016, Nofi/Herold2026.
   General signed likelihood, covariance penalty, rank inversion and area are
   not new. The bounded contribution is the source-qualified inverse comparison
   and required differential discrepancy budget.
3. Reopen numerical science only for a named changed assumption. Unknown common
   quadrupolar bias is exactly aliased with shear. More local FFP repetitions or
   a more favorable mask cannot resolve that. A physical upgrade needs a
   calibrated upstream response/common-bias model and the corresponding
   anisotropic stochastic law. General-type or polarized inference also needs
   the actual supported transport response, including distinct tilt/observer
   conventions. Do not replace these with a guessed covariance or relabel a
   delivered-map injection as an upstream validation.
4. The R178 massive Einstein--Vlasov theorem and canonical CAS gate are already
   settled in their own scope; do not restart them as blockers for this paper.
   New all-type dynamics would be a separately selected study, not a hidden
   extension of this observational note.

## Narrow reproduction, only if relevant changes need it

Run the targeted tests with the resource environment above:

```sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/r179/test_inference.py
```

To replay results without overwriting frozen artifacts, use a fresh directory
such as `/tmp/htt_r179_replay`; pass its paths explicitly:

```sh
.venv/bin/python -B -m scripts.r179.run_analysis --output /tmp/htt_r179_replay/RESULTS.json
.venv/bin/python -B -m scripts.r179.external_control --output /tmp/htt_r179_replay/EXTERNAL_CONTROL.json
.venv/bin/python -B -m scripts.r179.template_control --package /tmp/htt_r179_replay
.venv/bin/python -B -m scripts.r179.build_paper --package /tmp/htt_r179_replay
```

Only if the three approved cache files are absent, restore them through:

```sh
.venv/bin/python -B -m scripts.r179.acquire --allow-network --output /tmp/htt_r179_replay/ACQUISITION.json
```

Return exact HEAD/tree and scope diff, changed scientific/editorial claims,
actual test/build commands and exits, output hashes, preserved-file status,
and the smallest next unresolved obligation. Do not claim PASS for the whole
repository, physical discovery or publication acceptance from these checks.
