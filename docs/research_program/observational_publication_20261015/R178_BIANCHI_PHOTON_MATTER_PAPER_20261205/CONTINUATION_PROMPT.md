# Compact Continuation Prompt — After R178

Continue from the verified R178 checkpoint in `/home/cosmosapjw/Dropbox/bianchi/htt_base` on branch `research/r162-frg-observable-closure-20261202`.

## 1. Settled R178 Deliverables (Preserve Immutable)
- **Canonical 4-axis CAS restored:** Genuine `/usr/local/bin/sage -c` (SageMath 10.9, Singular 44100) restored by finishing the editable Meson/ninja build; unchanged R177 `CAS_CONTRACT.json` + `RUN_SPEC.json` re-adjudicated to `CAS_4AXIS_PASS` (`R178/.../cas/R177_CANONICAL_ADJUDICATION.json`, zero exceptions, zero edits to R177 or `cas_gate.py`).
- **Massive collisionless finite-history theorem:** Proved in `R178/.../MASSIVE_THEORY_PROOF.md` and implemented/verified in `scripts/r178/massive_vlasov_history.py` + `tests/r178/test_massive_vlasov_history.py` (bounded holomorphicity on `{Re z > 0}`, double Laplace--Stieltjes injectivity under finite energy alone, constructive positive 3-shell collocation on `A in {1,2,3}`, exact coupled LRS `VII_0` positive massive Einstein--Vlasov sharpness realization, and 36-ray `V_4`-symmetric 3D `DOP853` verification).
- **Scoped manuscript:** `R178/.../paper/main.tex` -> `main.pdf` with 5 programmatic tables and 3 vector figures built strictly from frozen R177/R178 JSONs, plus `PUBLICATION_DISPOSITION.md` (concise conditional mathematical/kinetic article; `HOLD` pending owner and human specialist prior-art check; external novelty `not_established`).

## 2. Highest-Value Bounded Next Directions (Choose One Only If Owner Directs)
1. **Triaxial short-interval boundary at `s = s_*(D)`:** Determine analytically whether a strictly positive triaxial (`d1 < d2 < d3`) massless or massive collisionless Vlasov distribution with `d nu(lambda) = 0` can satisfy the non-conserved orthogonal shear balance `kappa A^4 B_perp(D) : pi(t) = A^2 |B_perp(D)|_F^2` on a short bounded interval `(t_0 - eps, t_0 + eps)`, or whether the time-derivative tower of `B_perp(D) : pi` forces non-existence even locally.
2. **Polarization / optical Jacobi transport operator:** Extend the exact Class-A VIII/IX coasting pair of Proposition 3 by computing screen parallel transport (electric/magnetic polarization angle precession) and Sachs optical Jacobi maps explicitly to quantify how much of the scalar trace degeneracy is broken by polarized or angular-diameter observables.
3. **Human specialist review & polish for external submission:** Obtain human domain-specialist verification of novelty against relativistic kinetic-theory literature before unfreezing `HOLD`.

Preserve all 15 dirty tracked files, 1,129 baseline untracked paths, frozen R165--R178 packages, R32/R176 manuscripts, BASS/native solver, R78 DAG, and both 291-entry PR backlogs. Enforce `taskset -c 0-7`, single-thread BLAS/OMP, `PYTHONDONTWRITEBYTECODE=1`, and scoped staging only.
