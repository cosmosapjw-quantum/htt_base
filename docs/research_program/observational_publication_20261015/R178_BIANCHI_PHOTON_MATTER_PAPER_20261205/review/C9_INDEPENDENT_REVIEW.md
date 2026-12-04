# R178 Independent Fresh-Context Read-Only Review and Closeout (`C9`)

- **Reviewer agent:** Fresh-context read-only `research` subagent (`43e41e95-8e67-47d8-b0ae-6c59e1c47db1`, closed via `manage_subagents(Action="kill")` upon completion).
- **Initial verdict:** `REVISE BEFORE FREEZE/COMMIT` (`0 CRITICAL, 8 MAJOR, 5 MINOR, 4 NOTES`). Core Theorem 1 mechanism, constructive witnesses (3-shell positive collocation & LRS $\mathrm{VII}_0$ coupled Einstein--Vlasov realization), 4-axis CAS restoration (`CAS_4AXIS_PASS`), and repository preservation confirmed sound; 8 concrete MAJOR and 5 MINOR manuscript/proof/table/BibTeX defects identified.
- **Post-closeout verdict:** **ALL 8 MAJOR + ALL 5 MINOR + 3 ACTIONABLE NOTES RESOLVED AND RE-VERIFIED** (zero LaTeX errors, zero undefined refs/cites, zero overfull `\hbox`, zero `hyperref` PDF-string warnings, `47 passed, 28 subtests passed`).

---

## Closeout Ledger

### MAJOR Findings (8 / 8 Closed)

| ID | Finding | Resolution & Verification |
|---|---|---|
| M1 | Displayed Koszul formula had wrong permutation $\frac{1}{2}(C_{ijk}-C_{kij}+C_{jki})$, violating metric compatibility. | Fixed to $\Gamma_{ijk}=\frac{1}{2}(C_{ijk}-C_{jki}+C_{kij})$ matching `scripts/r177/bianchi_geometry.py:113` in both `paper_sources.py` (`eq:koszul`) and `massive_vlasov_history.py` (`MASSIVE_THEORY_PROOF.md`). |
| M2 | Missing $1/A(t)$ factor in comoving Euler frequency $\omega_\alpha(t,u)$ in Theorem 1 Step 2 proof. | Fixed to $\omega_\alpha(t,u)=\frac{c}{A(t)\sqrt{m_\alpha^2 c^2 A(t)^2+u^2}}$ in both `paper_sources.py` (`eq:comoving_euler`) and `massive_vlasov_history.py` (`MASSIVE_THEORY_PROOF.md`), consistent with Prop. 3 at $m_\alpha=0$ and `massive_cartesian_drift`. |
| M3 | Theorem 1 Part 4 switched to a single Class-A history with $N=(D+s_*(D)I_3)/A$ without stating $\sigma\equiv 0$ (counterexample when $n_i+n_j=0$ admits nonzero $\sigma_{ij}$). | Explicitly added *"shear-free ($\sigma\equiv 0$)"* to Theorem 1 Part 4 across `paper_sources.py` (Abstract + Theorem 1) and `massive_vlasov_history.py` (`contract` + `MASSIVE_THEORY_PROOF.md`). |
| M4 | Step 4 $L^1(0,\infty)$ justification for $t^{-1/2}e^{-t}h(t)$ cited pointwise $(2et)^{-1/2}$ bound, which gives non-integrable $O(t^{-1})$ at $t\to 0^+$. | Replaced with direct Tonelli bound Eq. (22) at $x=1$ ($\int_0^\infty t^{-1/2}e^{-t}|h(t)|dt \le \sqrt{\pi}\|d\hat\mu\|_{\TV} < \infty$) for $L^1(0,\infty)$ integrability, and separate Dominated Convergence on $[t_0/2,\infty)$ using $\gamma^{-1/2}e^{-t/\gamma}\le(et_0)^{-1/2}$ for continuity of $h$ on $(0,\infty)$. |
| M5 | Table III labeled covariant diagonal $G_{\mu\nu}$ `(395, ...)` as mixed $G^\mu{}_\nu$ (sign flip in $G^0{}_0$ under signature $(-,+,+,+)$). | Corrected Table III row label to `$16\,G_{\mu\nu}$ diag. (A=1)` in `build_paper.py`. |
| M6 | Proposition 2(2) and Abstract stated "only atomic" measures at $Q_\Delta=1$, whereas rank-2 branch $G_+=\operatorname{diag}(0,5,10)$ admits atomless singular 1D great-circle measures. | Tightened Abstract and Prop. 2(2) to *"only singular (non-$L^1(S^2)$) angular measures realize the boundary contact (with at least one branch having rank 1 and therefore purely atomic support)"*. |
| M7 | Six bibliographic errors in `references.bib` (`Okabe2011` 4th author, `Pichard2016` 5th author, `LeeNungesserStalker2021` journal/vol/pages, `HernandezNormannRodriguez2026` 1st author initial, `Heissel2012` & `LimNilssonWainwright2001` page ranges). | Verified all six directly against primary bibliographic metadata and corrected all six in `paper_sources.py` (`Okabe2011`: `J. E. {Friedrichsen III}` & `L. C. Shepley`; `Pichard2016`: `M. Frank`; `LeeNungesserStalker2021`: `Class. Quantum Grav. 39, 105006 (2022)`; `HernandezNormannRodriguez2026`: `N. {Hern\'andez}`; `Heissel2012`: `2901--2922`; `LimNilssonWainwright2001`: `5583--5590`), cleanly regenerating `main.bbl`. |
| M8 | Called $(H,\sigma,a,N_0)$ "13-dimensional" instead of 14-dimensional ($1+5+3+5=14$). | Corrected to *"14-dimensional"* in Intro item 1 and Proposition 1 (`paper_sources.py`). |

### MINOR Findings (5 / 5 Closed) & Actionable Notes (3 / 3 Closed)

- **m1 (Prose numeric bounds):** Updated Appendix A.2 $\mathrm{VII}_h$ inter-product invariance to $\le 1.5\times 10^{-14}\,\mu\mathrm{K}$ across $L\in\{5,8,12\}$ ($3.6\times 10^{-15}\,\mu\mathrm{K}$ at $L=5$); updated Sec. IV elliptic/separatrix match to $1.12\times 10^{-13}$ and included `high_integral` in Table III max calculation; updated `MASSIVE_THEORY_PROOF.md` collocation on-grid bound to $\le 5\times 10^{-13}$.
- **m2 ($\ell_0$ dimensional consistency):** Fixed double-division of $D$ in Abstract (`D = diag(-3,1,2)`, `\bar N_\pm = (D\pm 5/2 I)/\ell_0`) and restored `/\ell_0` on $D_0 = D/\ell_0$ in Sec. V.
- **m3 (CAS A1--A4 scope):** Removed *"and coasting"* from Intro CAS scope statement so A1--A4 strictly covers homogeneous slice algebra only, matching `R177/cas/CAS_CONTRACT.json` and `SAGE_RESTORATION_RECEIPT.json`.
- **m4 (Table III superscripts):** Escaped `{{(3)}}` and `{{(4)}}` in `build_paper.py` f-strings so `${}^{(3)}\Ric$` and `${}^{(4)}\Ric$` render with parentheses.
- **m5 (Source count & `hyperref` warnings):** Updated disposition count from 39 to 40 cited primary sources and wrapped `\mathrm{VII}_h` in `\texorpdfstring` in Appendix A.2 heading.
- **Notes 1–3:** Explicitly stated disjoint-union measure $\bigsqcup_{m_\alpha>0}(0,\infty)$ + DCT continuity before Morera in Step 3; formatted Table IV zero values and Fig. 2B / Fig. 3A annotations programmatically from JSON; added inline flux-balancing / pre-Codazzi clarification for $j\neq 0$ on $\sigma=0$ in Prop. 2.
- **Note 4 (Recorded transparently):** Restored SageMath 10.9 ships Singular `44100` (4.4.1) vs `4.3.2` in `R177/cas/CAS_CONTRACT.json`; `cas_gate.py` accepted `CAS_4AXIS_PASS` with zero exceptions, and `SAGE_RESTORATION_RECEIPT.json` records `44100` explicitly.
