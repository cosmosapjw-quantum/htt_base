# R180 Physical Review D Editorial Working Package

## Status

- **Target journal profile:** Physical Review D (`revtex4-2`, `aps,prd,reprint,nofootinbib,superscriptaddress,floatfix`)
- **Author metadata status:** `UNPOPULATED_PLACEHOLDER_PENDING_OWNER_INPUT` (`metadata_populated=false`)
- **Submission performed:** `false`
- **Compiled PDF:** `paper/main.pdf` (7 pages, 536,067 bytes, max overfull `0.00 pt`, 0 errors, 0 undefined references/citations, 0 REVTeX/BibTeX/float/rerun warnings, 0 badness-10000 underfull boxes)
- **Frozen evidence binding:** Strictly derived from SHA-256-verified R179 JSON outputs (`RESULTS.json`, `EXTERNAL_CONTROL.json`, `TEMPLATE_CONTROL.json`, `ACQUISITION.json`) and R156 `GRAM.npz` without re-running FFP fits or altering R179.

## How to Populate Author Metadata and Rebuild

Edit `editorial_metadata.json` (or pass a partial/full JSON via `--metadata /path/to/meta.json`; partial files are merged safely onto the PRD defaults and `metadata_status` is reconciled automatically):

```json
{
  "authors": [
    {
      "name": "Your Name",
      "email": "you@institution.edu",
      "orcid": "0000-0000-0000-0000",
      "affiliations": [
        "Department of Physics, Institution, City, Country"
      ]
    }
  ],
  "date": "December 5, 2026"
}
```

Then rebuild and verify in one step (8-core capped):

```bash
taskset -c 0-7 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:htt/src:htt \
  .venv/bin/python -B scripts/r180/build_editorial_paper.py
```

The builder re-verifies all 67 frozen `R179/MANIFEST.json` entries and out-of-scope preservation invariants, regenerates `paper/author_metadata.tex`, `paper/numbers.tex`, `paper/tables/*.tex`, `paper/figures/*.pdf`, compiles `paper/main.pdf` via `latexmk`, and enforces zero errors, zero REVTeX/BibTeX/float/rerun/missing-character warnings, and `< 2.0 pt` overfull width.

## Preserved Scientific Claim Ceilings (Unchanged from R179)

- `decisive_cosmological_novelty_significance`: `not_established`
- `worldwide_methodological_priority`: `not_established`
- `physical_shear_detection`: `not_supported`
- `all_Bianchi_family_inference`: `not_supported`
- `measured_G_F`: `not_available`
- `submission_performed`: `false`

## Smallest Remaining Unresolved Obligations

1. **Editorial:** Owner supplies real author name(s), affiliation(s), optional email/ORCID, and final journal-submission sign-off in `editorial_metadata.json` (no submission performed by agent).
2. **Physical (only if pursuing a future science upgrade beyond this bounded methods manuscript):** Acquire or model a calibrated upstream component-separation response and common-bias bound, or an anisotropic stochastic residual law / multi-epoch transport observable for $G_F$.
