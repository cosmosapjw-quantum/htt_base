# R168 Theoretical Research Loop (R1–R10): Association Provenance, Instrumental Step Response, and Dependent Predictive Uncertainty

**Scope & Parent Baseline:** Continuation of verified R167 (`a8894e5db8bb3067d276d3c05479adc02d9fc7e9`; parent R166 `1599eb2c5`, R165 `8860fab06`) on active branch `research/r162-frg-observable-closure-20261202`. Covers relative radio photometry and threshold-selection methodology on existing local catalogue snapshots only; zero new acquisitions, zero BASS/native solver work, zero cosmic dipole or absolute flux-gain attribution claims.

---

## R1–R2: Problem Formulation & Literature Positioning

R167 established three concrete scientific obstructions preventing a same-source relative log-flux mode ($z \approx +0.01896$ on the $10''$ clean outer-band parent, $n=25{,}697$) from transporting cleanly to thresholded source counts:

1. **Unresolved association provenance (Axis A):** On the full $10''$ outer-band parent ($n=25{,}860$), retaining $126$ NVSS-only and $4$ mid-only asymmetric associations reduced the $100\;\mathrm{mJy}$ threshold-event $z$ coefficient from $+0.011096$ (`both_associated`) to $+0.002694$ via $-0.008275$, and flipped the $200\;\mathrm{mJy}$ coefficient from $+0.000967$ to $-0.001685$ via $-0.002652$. R167 left the cause of those $131$ asymmetric/neither rows unattributed.
2. **Confounded instrumental configuration step vs smooth dipole (Axis B):** Adding the prespecified NVSS D/DnC configuration boundary $h(\delta) = \mathbb{I}(\delta < -10^\circ)$ (Condon et al. 1998; Wagenveld et al. 2023; Oayda et al. 2024) shifted the smooth $z$ coefficient of $y_{1,\mathrm{int}}$ from $0.01896 \pm 0.00331$ to $0.00275 \pm 0.00580$ with partial design correlation $\rho_{z,h \mid X_{-z}} = -0.8026$. Yet in the combined model $r_M$ carried $-0.01333$ while $r_N$ carried $+0.00048$, leaving channel attribution and metadata dependence unresolved.
3. **Dependent spatial cross-validation uncertainty (Axis C):** Leave-one-$\ns=4$-block-out MSE and proper-score comparisons reuse $123/124 = 99.19\%$ of training blocks between any pair of folds. By **Bengio & Grandvalet (2004, JMLR 5, 1089)** no universal distribution-free unbiased estimator of $k$-fold CV variance exists; **Bates, Hastie & Tibshirani (2024, JASA 119, 1434, `10.1080/01621459.2023.2197686`)** show naive CV standard errors severely under-cover because fold training-set reuse induces positive error covariance, and propose nested/grouped refitted schemes.

Related survey provenance verified from release papers and local snapshots:
- **RACS-mid DR1** (`AS110.racs_mid_25arcsec_sources_v01`, Duchesne et al. 2024, PASA 41, e003, `10.1017/pasa.2023.60`): common $25''$ restoring beam; `flag == 0` single-Gaussian, `flag == 1` multi-Gaussian, `flag == 2` tiles/sources where the native PSF exceeds $25''$ (concentrated near the northern declination limit $\delta \gtrsim +20^\circ$) or carries reliability flags. Flux scale tied via PKS B1934-638 with SUMSS/NVSS checks.
- **RACS-high DR1** (`AS110.racs_high_sources_v01`, Duchesne et al. 2025, PASA 42, e038, `10.1017/pasa.2025.2`): variable native PSF ($\sim 8''\text{--}20''$) with NVSS-ratio time-dependent flux-scale tie ($\S3.1$).
- **SPICE-RACS DR2 / RACS-low3** (Thomson et al. 2026, PASA 43, e089, `10.1017/pasa.2026.10214`): $943.5\;\mathrm{MHz}$, third ASKAP low-band epoch (`sources.dat.gz` locally available on `/mnt/extdrive`, $3{,}980{,}923$ sources).
- **SUMSS V2.1** (Mauch et al. 2003, MNRAS 342, 1117, `10.1046/j.1365-8711.2003.06605.x`): $843\;\mathrm{MHz}$ MOST telescope, $\delta \le -30^\circ$, independent of both ASKAP and VLA hardware (`sumss212.dat.gz` locally available).
- **NVSS** (Condon et al. 1998, AJ 115, 1693): $1400\;\mathrm{MHz}$, VLA D ($\delta \ge -10^\circ$) and DnC ($\delta < -10^\circ$, plus northernmost cap outside our mask) configurations; local NRAO `CATALOG.FIT` (`1,810,672` AIPS VL rows) provides `I RMS`, `JD PROCESSED`, `MAJOR AX`, `MINOR AX`, `RES PEAK`, `CENTER X/Y`, `FIELD`, and mosaic-overlap duplicates absent from `Full_NVSS_combined_named.dat`.

---

## R3–R5: Mathematical Derivations for Axes A, B, and C

### Axis A: Mutually Exclusive Exhaustive Association Partition & Exact OLS Additivity

Let $\mathcal{P}_r = \{1,\dots,n\}$ denote the fixed outer-band parent anchored on RACS-high (`flag != 2`) and reciprocally matched to RACS-low (`s_code == 'S'`) within $r \in \{5'', 10''\}$, with $50 \le S_\star \le 1000\;\mathrm{mJy}$, compactness $0.8 \le R_L, R_H \le 1.3$, and $30''$ outer isolation. Let $A_M, A_N \in \{0,1\}^n$ be the exact R167 target-association indicators in the filtered snapshots (`flag != 2` for $M$, `Full_NVSS_combined_named.dat` for $N$).

For each target $j \in \{M, N\}$, define a strict deterministic priority partition of the unassociated event $1 - A_j$:
1. $U_{j,\mathrm{flag2}}$: raw unfiltered target snapshot contains a finite, positive-flux candidate within $\le r$ carrying `flag == 2` (excluded solely by pre-match quality filtering).
2. $U_{j,\mathrm{nonfin}}$: not in (1); retained snapshot has a reciprocal match within $\le r$, but non-finite or $\le 0$ integrated flux.
3. $U_{j,\mathrm{nonrec}}$: not in (1)–(2); retained snapshot has nearest neighbour $\le r$ that fails reciprocity (`~mutual`).
4. $U_{j,\mathrm{rad30s}}$: not in (1)–(3); retained snapshot has a single candidate in $(r, 30'']$ (`second > 30''`). At $r=5''$, we further split $(5'', 10'']$ vs $(10'', 30'']$ to isolate the exact $5'' \to 10''$ gain.
5. $U_{j,\mathrm{multi30}}$: not in (1)–(4); retained snapshot has a candidate in $(r, 30'']$ with at least one other target entry within $\le 30''$ (`second <= 30''`).
6. $U_{j,\mathrm{gt30}}$: not in (1)–(5); no retained candidate within $30''$. For transparent provenance without asserting physical identity beyond $30''$, we sub-partition $U_{j,\mathrm{gt30}} = U_{j,\mathrm{cand30\_120}} + U_{j,\mathrm{absent120\_unk}}$ according to whether a target entry exists in $(30'', 120'']$ (recording its morphology `flag` and flux) or no target entry exists within $120''$ (where snapshot flux cut, blending, artefact, or non-detection cannot be separated and remains explicitly `unknown`).

**Exact Partition Identity (Pointwise):**
$$\forall i \in \mathcal{P}_r, \qquad A_{j,i} + \sum_{c \in \mathcal{C}_j} U_{j,c,i} = 1, \qquad U_{j,c,i} U_{j,c',i} = 0 \; (c \ne c'), \qquad A_{j,i} U_{j,c,i} = 0.$$

Furthermore, partition the jointly associated set $A_M A_N = I_{\mathrm{clean}} + I_{\mathrm{morph\_crowd}}$, where $I_{\mathrm{clean}}$ imposes target compactness $0.8 \le R_M, R_N \le 1.3$ and target $30''$ isolation (`25,697` at $10''$), and $I_{\mathrm{morph\_crowd}} = A_M A_N (1 - I_{\mathrm{clean}})$ (`32` rows at $10''$). Substituting into $D_t = A_M B_M - A_N B_N$ yields the exact additive channel decomposition on the full parent $\mathcal{P}_r$:
$$D_t = \underbrace{I_{\mathrm{clean}}(B_M - B_N)}_{\text{clean both}} + \underbrace{I_{\mathrm{morph\_crowd}}(B_M - B_N)}_{\text{target morph/crowd both}} + \sum_{c \in \mathcal{C}_N} \underbrace{A_M U_{N,c} B_M}_{\text{mid-only, } N\text{-fail } c} - \sum_{c \in \mathcal{C}_M} \underbrace{U_{M,c} A_N B_N}_{\text{minus NVSS-only, } M\text{-fail } c}.$$

**Proposition A1 (Exact OLS & CR1 Additivity):** Let $X \in \mathbb{R}^{n \times 14}$ be the fixed full-parent outer design with full column rank ($X^\top X \succ 0$) and let $P_X = (X^\top X)^{-1} X^\top$. Because $P_X$ is linear:
$$\widehat{\theta}(D_t) = P_X D_t = \sum_{k=1}^{K} P_X D_{t,k} = \sum_{k=1}^{K} \widehat{\theta}(D_{t,k}),$$
and with block scores $u_{g,k} = X_g^\top (D_{t,k,g} - X_g \widehat{\theta}_k)$ satisfying $\sum_k u_{g,k} = u_g$, the CR1 variance of $\widehat{\theta}_z(D_t)$ equals $\mathbf{1}^\top \widehat{\Sigma}_{\mathrm{CR1},z} \mathbf{1}$ exactly, where $\widehat{\Sigma}_{\mathrm{CR1},z}$ is the $K \times K$ cross-channel CR1 covariance matrix.

**Counterexample A2 (Why subset-restricted regression breaks additivity):** Regressing $B_M - B_N$ only on the subset $S = \{i : A_{M,i} A_{N,i} = 1\}$ replaces $(X^\top X)^{-1}$ by $(X_S^\top X_S)^{-1} \ne (X^\top X)^{-1}$. Even if $U_{M,c}$ concentrates at high $\delta$, $(X_S^\top X_S)^{-1} X_S^\top (B_M - B_N)_S$ is *not* equal to $P_X [A_M A_N (B_M - B_N)]$, and cannot be added to asymmetric terms to recover $\widehat{\theta}(D_t)$.

**Boundary Semantics:** None of $U_{j,c}$ implies astrophysical non-detection. In particular, if $U_{M,\mathrm{flag2}}$ occurs at the northern beam-convolution boundary ($\bar{\delta} \approx +24.5^\circ$, $n_z > 0$), then $-U_{M,\mathrm{flag2}} A_N B_N$ places negative events systematically in the north, generating a negative $n_z$ coefficient purely from catalogue flag exclusion!

---

### Axis B: Partitioned Frisch–Waugh–Lovell Algebra for Step vs Smooth Mode & Channel Attribution

Consider the four fixed models on identical clean sample $(X, Y)$ ($n = 25{,}697$ at $10''$; $n = 25{,}633$ at $5''$):
- `M0`: $X_0 \in \mathbb{R}^{n \times 6}$ (intercept + 5 outer controls)
- `M1`: $X_1 = [X_0,\; n_x, n_y, n_z, Q_1, \dots, Q_5] \in \mathbb{R}^{n \times 14}$
- `M2`: $X_2 = [X_0,\; h] \in \mathbb{R}^{n \times 7}$, where $h_i = \mathbb{I}(\delta_i < -10^\circ)$
- `M3`: $X_3 = [X_1,\; h] \in \mathbb{R}^{n \times 15}$

Let $X_{-z} \in \mathbb{R}^{n \times 13}$ be all columns of $X_1$ except $n_z$, and define the orthogonal projector $M_{-z} = I_n - X_{-z}(X_{-z}^\top X_{-z})^{-1} X_{-z}^\top$. Set $\tilde{n}_z = M_{-z} n_z$, $\tilde{h} = M_{-z} h$, and $\tilde{y} = M_{-z} y$.

**Proposition B1 (Exact FWL Shift Identity):** In OLS on any outcome $y \in \{r_M, r_N, y_{1,\mathrm{int}}, y_{1,\mathrm{peak}}, y_{1,\mathrm{int}}-y_{1,\mathrm{peak}}, y_{2,\mathrm{int}}, y_{2,\mathrm{peak}}\}$,
$$\widehat{\theta}_z^{(\mathrm{M1})} = \frac{\tilde{n}_z^\top \tilde{y}}{\|\tilde{n}_z\|^2}, \qquad \widehat{\theta}_z^{(\mathrm{M1})} - \widehat{\theta}_z^{(\mathrm{M3})} = \frac{\tilde{n}_z^\top \tilde{h}}{\|\tilde{n}_z\|^2}\,\widehat{\gamma}_{\mathrm{step}}^{(\mathrm{M3})},$$
and the variance inflation factor of $\widehat{\theta}_z$ from adding $h$ under homoscedastic noise is $(1 - \rho_{z,h\mid X_{-z}}^2)^{-1}$, where $\rho_{z,h\mid X_{-z}} = \frac{\tilde{n}_z^\top \tilde{h}}{\|\tilde{n}_z\|\|\tilde{h}\|} = -0.80257$ (implying VIF $= 2.81$, SD inflation $\approx 1.68\times$ — closely matching the observed CR1 SD inflation $0.00580 / 0.00331 = 1.75\times$).

**Counterexample B2 (Why $\delta = -10^\circ$ step in $y_1 = r_M - r_N$ does NOT identify NVSS D/DnC as the cause):**
Suppose band $N$ has a purely linear declination drift $r_N(\delta) = \beta_N \sin\delta$ (zero discontinuity at $-10^\circ$) while band $M$ has a non-monotone or curved declination response $r_M(\delta)$ with zero net linear projection onto $\tilde{n}_z$ in `M1` ($\widehat{\theta}_z^{(\mathrm{M1})}(r_M) \approx 0$) but non-zero projection onto the subspace $\mathrm{span}(\tilde{n}_z, \tilde{h})$ (i.e. $r_M$ is higher near $\delta \in (-10^\circ, +10^\circ)$ and lower both south of $-10^\circ$ and at the northernmost declinations!). Then:
- In `M1`: $\widehat{\theta}_z^{(\mathrm{M1})}(r_M) \approx 0$, $\widehat{\theta}_z^{(\mathrm{M1})}(r_N) = \beta_N < 0$, so $\widehat{\theta}_z^{(\mathrm{M1})}(y_1) \approx -\beta_N > 0$.
- In `M3`: $\widehat{\gamma}_{\mathrm{step}}^{(\mathrm{M3})}(r_N) = 0$ and $\widehat{\theta}_z^{(\mathrm{M3})}(r_N) = \beta_N$, whereas $r_M$ projects onto both $\tilde{n}_z$ and $\tilde{h}$ with *same-sign* coefficients $\widehat{\theta}_z^{(\mathrm{M3})}(r_M) < 0$ and $\widehat{\gamma}_{\mathrm{step}}^{(\mathrm{M3})}(r_M) < 0$ (which oppose in sky value because $\rho_{z,h\mid X_{-z}} < 0$!).
- Consequently, in $y_1 = r_M - r_N$, $\widehat{\gamma}_{\mathrm{step}}^{(\mathrm{M3})}(y_1) = \widehat{\gamma}_{\mathrm{step}}^{(\mathrm{M3})}(r_M) - 0 < 0$ and $\widehat{\theta}_z^{(\mathrm{M3})}(y_1) = \widehat{\theta}_z^{(\mathrm{M3})}(r_M) - \beta_N \approx 0$!
Thus **an apparent $-10^\circ$ step in $y_1$ that collapses $\widehat{\theta}_z(y_1)$ can arise entirely from curved declination structure in $r_M$ cancelling a smooth declination trend in $r_N$**, without any $-10^\circ$ discontinuity in NVSS at all. Testing $r_M$ and $r_N$ separately across `M0..M3`, against declination bins, and against local observation-level metadata (`NVSS CATALOG.FIT`, `RACS-low` VOTables, `SUMSS 843 MHz`, `SPICE-RACS DR2 / RACS-low3 943.5 MHz`) directly tests this mechanism.

**Gauge Non-Identifiability Limit:** Even with observation-level covariates in NVSS and RACS-low plus southern SUMSS ($-37^\circ \le \delta \le -30^\circ$) and RACS-low3 ($943.5\;\mathrm{MHz}$), the local RACS-mid and RACS-high CSV snapshots omit `sbid`, `tile_id`, `epoch`, `T_PAF`, `separation_tile_centre`, and tile `rms`/PSF. Therefore, without those per-observation ASKAP metadata, causal separation of ASKAP elevation/temperature systematics from NVSS clean-bias/configuration systematics remains formally unidentifiable.

---

### Axis C: Dependence-Aware Predictive Uncertainty for Overlapping Spatial Holdouts

Let $G = 125$ be the occupied $\ns = 4$ sky blocks. For any two fixed competing models $A$ and $B$ (e.g., `M1` vs `M0`, `M2` vs `M1`, `M3` vs `M2`, or empirical-CDF `outer_angular` vs `outer_only`), let $S_g(A,B) = \sum_{i \in g} [\ell_i(\widehat{\beta}_{-g}^A) - \ell_i(\widehat{\beta}_{-g}^B)]$ be the out-of-sample loss reduction in block $g$ (positive favours $B$ for MSE/Brier; reverse sign for log score so positive always favours the more complex/second model) and $n_g = |g|$.

**Two Distinct Estimands:**
1. **Source-weighted (micro) loss difference** (ratio of totals):
   $$\widehat{\Delta}_{\mathrm{src}}(A,B) = \frac{\sum_{g=1}^G S_g}{\sum_{g=1}^G n_g}.$$
2. **Equal-block (macro) loss difference**:
   $$\widehat{\Delta}_{\mathrm{blk}}(A,B) = \frac{1}{G} \sum_{g=1}^G \frac{S_g}{n_g}.$$

**Why Naive Block SE and Fixed-Prediction Deletion Fail:**
Let $d_i = \ell_i(\widehat{\beta}_{-g(i)}^A) - \ell_i(\widehat{\beta}_{-g(i)}^B)$. Between two blocks $g \ne g'$, $\widehat{\beta}_{-g}$ and $\widehat{\beta}_{-g'}$ share $G-2$ of $G-1$ blocks, inducing $\mathrm{Cov}(S_g, S_{g'}) \ne 0$ (both from parameter-estimation overlap and from long-range spatial calibration correlation across adjacent blocks). Treating $\{S_g/n_g\}_{g=1}^G$ as i.i.d. or deleting one evaluation block while holding $\widehat{\beta}_{-g}$ fixed ignores parameter-refitting variance and inter-block spatial dependence (Bengio & Grandvalet 2004; Bates et al. 2024).

**Dependence-Aware Estimators Derived & Evaluated:**
Partition the sky into $C$ coarse contiguous super-blocks ($c = 1,\dots,C$, each a union of $\ns=4$ blocks: specifically **$C = 8$ R.A. octants** of $45^\circ$ width — chosen because every octant spans both $\delta < -10^\circ$ and $\delta \ge -10^\circ$, ensuring the $-10^\circ$ step remains well-conditioned in every leave-out subset — plus **$C = 12$ $\ns=1$ HEALPix super-blocks** and **$C = 40$ $\ns=2$ super-blocks** as scale sensitivity):

1. **Nested Refitted Delete-One-Superblock Jackknife** (grouped analog of Bates et al. 2024):
   For each super-block $c \in \{1,\dots,C\}$, remove all observations in $c$ completely, and **re-run the entire inner leave-one-$\ns=4$-block-out CV** on the remaining $C-1$ super-blocks, yielding $\widehat{\Delta}_{\mathrm{src}}^{(-c)}$ and $\widehat{\Delta}_{\mathrm{blk}}^{(-c)}$. Define the jackknife standard error:
   $$\widehat{\mathrm{SE}}_{\mathrm{refit\text{-}JK}}(\widehat{\Delta}) = \sqrt{\frac{C-1}{C} \sum_{c=1}^{C} \bigl(\widehat{\Delta}^{(-c)} - \overline{\Delta}^{(\cdot)}\bigr)^2}.$$
   Notice this captures **both** (i) spatial correlation within coarse $45^\circ$-scale super-blocks and (ii) full training-fold refitting variability, AND automatically handles the ratio-estimator structure of $\widehat{\Delta}_{\mathrm{src}}$ without assuming fixed weights!
   For direct comparison, we also compute the **fixed-prediction super-block ratio-linearized SE** (holding $\widehat{\beta}_{-g}$ fixed):
   $$\psi_c^{\mathrm{src}} = \frac{C}{N}(S_c - \widehat{\Delta}_{\mathrm{src}} N_c), \qquad \psi_c^{\mathrm{blk}} = \frac{C}{G}(B_c - \widehat{\Delta}_{\mathrm{blk}} M_c),$$
   where $S_c = \sum_{g \in c} S_g$, $N_c = \sum_{g \in c} n_g$, $B_c = \sum_{g \in c} (S_g/n_g)$, $M_c = |\{g \in c\}|$, giving $\widehat{\mathrm{SE}}_{\mathrm{fixed\text{-}SB}}^2 = \frac{1}{C(C-1)} \sum_{c=1}^C (\psi_c - \bar{\psi})^2$. Comparing $\widehat{\mathrm{SE}}_{\mathrm{refit\text{-}JK}}$ against $\widehat{\mathrm{SE}}_{\mathrm{fixed\text{-}SB}}$ directly quantifies the omitted refitting variance!

2. **Paired Refitted Super-Block Out-of-Bag (OOB) Bootstrap** ($B = 1{,}000$ resamples over $C$ super-blocks):
   Draw multinomial weights $w^{(b)} \sim \mathrm{Multinomial}(C; 1/C, \dots, 1/C)$. Fit models $A$ and $B$ on the resampled super-blocks (`w_c > 0`, weighted by $w_c$) and evaluate the paired loss difference strictly on the **disjoint OOB super-blocks (`w_c == 0`)**, eliminating train/test overlap in every replicate.

3. **Disjoint Two-Half R.A. Cross-Split** (zero training overlap):
   Split the sky into two non-overlapping R.A. hemispheres ($H_1$: $\mathrm{RA} \in [0^\circ, 180^\circ)$, $H_2$: $\mathrm{RA} \in [180^\circ, 360^\circ)$), fit on $H_1$ to predict $H_2$ and vice versa, reporting both halves and their average.

**Synthetic Control Contract (Semantic Verification Only):**
On the exact $25{,}697$ sky positions and $125$ $\ns=4$ / $8$ R.A.-octant geometry, simulate paired target fluxes under two known mechanisms:
- *Null + correlated block calibration noise + threshold selection*: true smooth/step signal $= 0$, spatially correlated $\ns=4$ & $\ns=2$ block calibration errors $\sigma_{\mathrm{blk}} > 0$, threshold cut applied to simulated $M, N$ fluxes -> true $\Delta(A,B) \le 0$ (extra noise parameters strictly worsen expected out-of-sample risk).
- *Shared smooth/step signal + correlated block noise + threshold selection*: known $\theta_z$ or $\gamma_{\mathrm{step}} \ne 0$ + selection -> true $\Delta(A,B) > 0$.
Verify that (a) $\widehat{\mathrm{SE}}_{\mathrm{refit\text{-}JK}}$ tracks Monte Carlo SD across realizations and avoids naive i.i.d. under-coverage, and (b) no synthetic null is substituted for an actual observational calibration law.

---

## R6–R10: Algebraic Checks, Estimands, Acceptance Criteria & Stop Conditions

- **Exact algebraic checks (verified in `tests/r168/`):**
  1. Exhaustive mutually exclusive partition $\sum_c I_c = \mathbf{1}_n$ at $5''$ and $10''$; exact OLS category sum $\max|\widehat{\theta}(D_t) - \sum_k \widehat{\theta}(D_{t,k})| \le 10^{-13}$ and CR1 covariance sum identity.
  2. Exact FWL shift identity $\max|\widehat{\theta}_z^{(\mathrm{M1})} - \widehat{\theta}_z^{(\mathrm{M3})} - (\tilde{n}_z^\top \tilde{h}/\|\tilde{n}_z\|^2)\widehat{\gamma}_{\mathrm{step}}^{(\mathrm{M3})}| \le 10^{-13}$ across all 7 outcomes.
  3. Exact polynomial gauge invariance $\bm c_2^\top (\bm g + V\bm h) = \bm c_2^\top \bm g$ for arbitrary quadratic $\bm h$.
  4. Exact ratio-linearization consistency of source-weighted vs equal-block jackknife on synthetic and observed block totals.
- **Reproducibility & Non-Mutation Gate:** Exact reproduction of R167 outer-parent index hashes (`74742899...` at $10''$, `644bd57a...` at $5''$) and all headline numbers in `R167/SELECTION_AUDIT.json`; zero mutation of R165/R166/R167/R78/15 dirty files.
- **Stop Condition:** Once Axis A (`flag==2` + multi-component centroid shifts), Axis B (channel-separated FWL + `NVSS CATALOG.FIT` / `RACS-low` VOTable / `SUMSS` / `RACS-low3` + explicit missing `RACS-mid`/`high` per-SBID `T_PAF` blocker), and Axis C (nested refitted super-block jackknife + OOB bootstrap + disjoint split + synthetic semantic control) are computed, tested, independently audited, and integrated into the revised compiled `manuscript.pdf`, stop without searching new thresholds, angular bases, or unverified cosmological claims.
