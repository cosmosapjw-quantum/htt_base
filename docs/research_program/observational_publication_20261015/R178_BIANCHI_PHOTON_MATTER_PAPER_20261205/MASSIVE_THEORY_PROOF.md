# R178 Bounded Massive and Multi-Species Collisionless Finite-History Extension

## 1. Pre-Computation Contract and Hypotheses

We extend R177's massless finite-history trace-uniqueness condition (`R177/review/full_history/PROOF.md`) to arbitrary finite or countable mixtures of separately collisionless massive and massless Vlasov species in Class-A Bianchi spacetimes, using the mass-shell Liouville equations of `GENERAL_RKT_MASS_SHELL_LIOUVILLE_20261110.md` (SHA-256 `5bc7ca09220dd46a50abd11c8ca9c44e234cbb663bb1b767a2ac68e84fd14c4c`) and R177's immutable Lie/constraint conventions.

1. **Normal and time-Fermi frame identification.** Both candidate Class-A histories share the synchronized hypersurface-orthogonal unit normal $n = c^{-1}\partial_t$ (with $a_i = 0$ in Class A; general $a_i$ retained in all-type kinematics) and an identified time-Fermi propagated spatial orthonormal triad $\{e_1,e_2,e_3\}$ ($\nabla_n e_i = 0$, $\Omega_i = 0$) on a connected nondegenerate proper-time interval $I \subset \mathbb{R}$.
2. **Comparison interval and scale factor.** Fix $t_0 \in I$ and define $A(t) = \exp\!\left(\int_{t_0}^t H(s)\,ds\right) > 0$ with $H \in C^0(I)$, $A(t_0)=1$. Assume $A$ is **nonconstant** on $I$, so its continuous image $\{A(t)^2 : t \in I\}$ contains a nonempty open interval $(x_-, x_+) \subset (0,\infty)$.
3. **Supplied operator data.** Assume the two candidate histories agree on $I$ under either:
   - **(O1)** the full homogeneous scalar test-photon characteristic generator $(\mathcal{R}_\gamma, V_\gamma) = (d\ln E_\gamma/dt, \dot k)$ on $I \times S^2$; or
   - **(O2)** the full homogeneous fixed-mass-shell characteristic generator $(dE/dt, \dot k)$ on $I \times (mc^2,\infty) \times S^2$ for a test species of known rest mass $m > 0$.
4. **Material law and finite-energy regularity.** The spacetime stress-energy tensor is the sum of:
   - a finite or countable family of separately collisionless spatially homogeneous Vlasov species of rest masses $m_\alpha \ge 0$, represented at $t_0$ in comoving spatial momentum $\vec{u} = A(t)\vec{q} \in \mathbb{R}^3$ by nonnegative Borel measures $\nu_{0,\alpha}$ on $\mathbb{R}^3$ (permitting smooth densities, singular beams, or cold dust atoms at $\vec{u}=0$) with **finite total normal energy density at $t_0$**:
     $$\sum_\alpha \varepsilon_\alpha(t_0) = \sum_\alpha \int_{\mathbb{R}^3} \sqrt{m_\alpha^2 c^4 + c^2|\vec{u}|^2}\, d\nu_{0,\alpha}(\vec{u}) < \infty,$$
   - plus any additional homogeneous sector whose normal anisotropic stress is orthogonal to $D$ on $I$ ($D:\pi_{\mathrm{other}}(t) = 0$, including normal-isotropic fluids, $\Lambda$, or a homogeneous scalar field $\phi(t)$).

---

## 2. All-Type Massive Characteristics and Identical Trace Kernel

In an oriented orthonormal time-Fermi triad on any Bianchi Lie geometry $(a, N)$ with Koszul coefficients $\Gamma_{ijk} = \frac{1}{2}(C_{ijk} - C_{jki} + C_{kij})$ and $C_{ijk} = \varepsilon_{ijm} N_{mk} + a_i\delta_{jk} - a_j\delta_{ik}$, the RKTE mass-shell geodesic equations for rest mass $m \ge 0$ and physical spatial momentum $\vec{q} \in \mathbb{R}^3$ ($E(\vec{q}) = \sqrt{m^2 c^4 + c^2|\vec{q}|^2} > 0$) take the Cartesian form (smooth across the rest locus $\vec{q}=0$ whenever $m>0$):
$$\frac{d\vec{q}}{dt} = -(H I + \sigma)\vec{q} - \frac{c^2}{E(\vec{q})}\bigl(|\vec{q}|^2 \vec{a} - (\vec{a}\cdot\vec{q})\vec{q} + \vec{q} \times (N\vec{q})\bigr).$$
Since $\vec{q}\times(\tau I \vec{q}) \equiv 0$, the trace $\tau = \operatorname{tr}(N)/3$ drops out identically for all $m \ge 0$ and all $\vec{q} \in \mathbb{R}^3$. For $|\vec{q}|>0$ ($E > mc^2$, $k = \vec{q}/|\vec{q}|$, $\beta = c|\vec{q}|/E \in (0,1]$):
$$\frac{d\ln E}{dt} = -\beta^2(H + k^{\mathsf T}\sigma k), \qquad \frac{d\ln|\vec{q}|}{dt} = -H - k^{\mathsf T}\sigma k, \qquad \dot k = -P_k\sigma k - c\beta(P_k\vec{a} + k\times N_0 k).$$
As $m\to 0^+$ ($\beta\to 1^-$), this converges uniformly on $S^2$ to R177's `scalar_stream`, and on any fixed shell $E > mc^2$ the linear inverse recovers $(H, \sigma, \vec{a}, N_0)$ uniquely with exact 1D kernel $\tau$.

---

## 3. Theorem (Massive & Multi-Species Collisionless Finite-History Trace Uniqueness)

**Theorem.** *Under hypotheses 1--4 above, suppose two Class-A Bianchi histories $(H,\sigma,N_1)$ and $(H,\sigma,N_2)$ share the same operator data (O1) or (O2) on $I$ while $\tau_1(t_*) \ne \tau_2(t_*)$ at some $t_* \in I$. Then:*

1. *(Shear-free reduction.)* $\sigma \equiv 0$ on $I$, and there exist a constant nonzero-or-zero $D \in \mathrm{STF}_2(\mathbb{R}^3)$ and distinct constants $s_1 \ne s_2$ such that $N_r(t) = (D + s_r I)/A(t)$ for $r=1,2$ and all $t \in I$.
2. *(Stieltjes representation and bounded holomorphicity.)* For every $t \in I$,
   $$A(t)^4\, D:\pi_{\mathrm{kin}}(t) = c_0 + \sum_{m_\alpha>0} \int_{(0,\infty)} \frac{u}{\sqrt{m_\alpha^2 c^2 A(t)^2 + u^2}}\, d\tilde\mu_\alpha(u) =: L_{\mathrm{kin}}\bigl(A(t)^2\bigr),$$
   where $c_0 \in \mathbb{R}$ is the massless Casimir constant and $d\tilde\mu_\alpha$ are finite signed Borel measures on $(0,\infty)$ satisfying $|c_0| + \sum_{m_\alpha>0}\|d\tilde\mu_\alpha\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_\alpha \varepsilon_\alpha(t_0) < \infty$. The function $L_{\mathrm{kin}}(z)$ extends to a bounded holomorphic function on the open right half-plane $\mathbb{C}_+ = \{\operatorname{Re} z > 0\}$ with $\lim_{x\to+\infty} L_{\mathrm{kin}}(x) = c_0$.
3. *(Necessary trace uniqueness.)* If $D \ne 0$, then Einstein's tracefree shear equation on $I$ forces
   $$s_r = s_*(D) := -\frac{2\operatorname{tr}(D^3)}{\operatorname{tr}(D^2)},$$
   contradicting $s_1 \ne s_2$. Thus no two distinct non-degenerate ($D\ne 0$) Class-A histories with nonconstant $A$ can share (O1) or (O2) within this material class.
4. *(Speed-shell Casimir vanishing at $s = s_*(D)$.)* For any single shear-free ($\sigma \equiv 0$) Class-A history with $N = (D + s_*(D) I)/A$ ($D\ne 0$, $A$ nonconstant on $I$) in this material class, necessarily $c_0 = 0$ and the combined dimensionless speed-shell Casimir measure
   $$d\nu(\lambda) := \sum_{m_\alpha>0} (f_\alpha)_* d\tilde\mu_\alpha(\lambda), \qquad f_\alpha(u) := \frac{u^2}{m_\alpha^2 c^2} \in (0,\infty),$$
   vanishes identically on $(0,\infty)$. In particular, for a single massive species, $d\tilde\mu \equiv 0$ identically on $(0,\infty)$.

### Proof

**Step 1 (Shear-free reduction).** By (O1) or (O2), $(H, \sigma, N_0)$ agree identically on $I$ in the common time-Fermi triad. In Class A ($\vec{a}=0$), the Jacobi/commutator evolution of $N = N_0 + \tau I$ in a time-Fermi frame ($\Omega=0$) is
$$\dot N = -H N + \sigma N + N \sigma = \bigl(-H N_0 + \{\sigma, N_0\}_{\mathrm{STF}} + 2\tau\sigma\bigr) + \left(-H\tau + \frac{2}{3}\operatorname{tr}(\sigma N_0)\right) I.$$
Subtracting the two histories gives $\dot{\delta\tau} = -H\delta\tau$ and $2\delta\tau\,\sigma = 0$ on $I$, where $\delta\tau = \tau_1 - \tau_2$. Since $\delta\tau(t) = \delta\tau(t_*)\, A(t_*)/A(t) \ne 0$ everywhere on connected $I$, we have $\sigma \equiv 0$ on $I$, hence $\dot N_r = -H N_r$, so $N_r(t) = (D + s_r I)/A(t)$ with constant $D \in \mathrm{STF}_2(\mathbb{R}^3)$ and constants $s_1 \ne s_2$.

**Step 2 (Shell-wise Casimir invariance and phase-space volume conservation).** Set comoving momentum $\vec{u} = A(t)\vec{q}$. With $\sigma \equiv 0$, $\vec{a}=0$, and $N_r = (D + s_r I)/A$, substituting $\vec{q} = \vec{u}/A$ and $E(\vec{q}) = \frac{c}{A}\sqrt{m_\alpha^2 c^2 A^2 + |\vec{u}|^2}$ into $\dot{\vec{u}} = A(\dot{\vec{q}} + H\vec{q})$ yields
$$\frac{d\vec{u}}{dt} = -\omega_\alpha(t, |\vec{u}|)\,(\vec{u}\times D\vec{u}), \qquad \omega_\alpha(t, u) := \frac{c}{A(t)\sqrt{m_\alpha^2 c^2 A(t)^2 + u^2}}.$$
Although different radial shells $u = |\vec{u}| > 0$ precess at different angular rates when $m_\alpha > 0$, along every trajectory:
- $\vec{u} = 0$ is a fixed point (contributing zero spatial pressure);
- $\frac{d}{dt}|\vec{u}|^2 = -2\omega_\alpha\,\vec{u}\cdot(\vec{u}\times D\vec{u}) = 0$, so $u = |\vec{u}|$ is invariant;
- $\frac{d}{dt}(\vec{u}^{\mathsf T} D\vec{u}) = -2\omega_\alpha\,(D\vec{u})\cdot(\vec{u}\times D\vec{u}) = 0$, so the quadratic Casimir $\vec{u}^{\mathsf T} D\vec{u}$ is invariant;
- $\nabla_{\vec{u}}\cdot\dot{\vec{u}} = 0$ (since $\nabla_{\vec{u}}\omega_\alpha \parallel \vec{u} \perp (\vec{u}\times D\vec{u})$ and $\nabla_{\vec{u}}\cdot(\vec{u}\times D\vec{u}) = \varepsilon_{ijk} D_{ki} = 0$ by symmetry of $D$).

Thus the flow $\Phi_t^\alpha : \mathbb{R}^3 \to \mathbb{R}^3$ preserves Lebesgue measure in $\vec{u}$ (equivalently physical phase-space volume $A(t)^3 d^3q = d^3u$), $|\Phi_t^\alpha(\vec{u})| = |\vec{u}|$, and $\Phi_t^\alpha(\vec{u})^{\mathsf T} D \Phi_t^\alpha(\vec{u}) = \vec{u}^{\mathsf T} D\vec{u}$. Since $D$ is tracefree, $D:\pi_\alpha(t) = D:P_\alpha(t)$, yielding
$$A(t)^4\, D:\pi_\alpha(t) = \int_{\mathbb{R}^3\setminus\{0\}} \frac{c^2\,\Phi_t^\alpha(\vec{u})^{\mathsf T} D \Phi_t^\alpha(\vec{u})}{\sqrt{m_\alpha^2 c^4 A(t)^2 + c^2|\vec{u}|^2}}\, d\nu_{0,\alpha}(\vec{u}) = \int_{\mathbb{R}^3\setminus\{0\}} \frac{|\vec{u}|}{\sqrt{m_\alpha^2 c^2 A(t)^2 + |\vec{u}|^2}}\,\frac{c\,(\vec{u}^{\mathsf T} D\vec{u})}{|\vec{u}|}\, d\nu_{0,\alpha}(\vec{u}).$$
For massless species ($m_\alpha = 0$), the factor $|\vec{u}|/\sqrt{|\vec{u}|^2} = 1$, contributing the constant $c_0 = \sum_{m_\alpha=0}\int_{\mathbb{R}^3\setminus\{0\}} c\,(\vec{u}^{\mathsf T} D\vec{u})/|\vec{u}|\, d\nu_{0,\alpha}(\vec{u})$. For each massive species ($m_\alpha > 0$), push the signed measure $\frac{c(\vec{u}^{\mathsf T} D\vec{u})}{|\vec{u}|} d\nu_{0,\alpha}|_{\mathbb{R}^3\setminus\{0\}}$ forward along $\vec{u} \mapsto u = |\vec{u}| \in (0,\infty)$ to define $d\tilde\mu_\alpha(u)$. Because
$$\left|\frac{c\,(\vec{u}^{\mathsf T} D\vec{u})}{|\vec{u}|}\right| \le \|D\|_{\mathrm{op}}\, c|\vec{u}| \le \|D\|_{\mathrm{op}} \sqrt{m_\alpha^2 c^4 + c^2|\vec{u}|^2} = \|D\|_{\mathrm{op}}\, E_\alpha(\vec{u}),$$
we obtain the uniform total-variation bound
$$|c_0| + \sum_{m_\alpha>0} \|d\tilde\mu_\alpha\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_\alpha \varepsilon_\alpha(t_0) < \infty.$$

**Step 3 (Bounded holomorphicity on $\mathbb{C}_+$ and Identity Theorem).** For any $z \in \mathbb{C}_+ = \{\operatorname{Re} z > 0\}$ and any $m_\alpha > 0, u > 0$, we have $\operatorname{Re}(m_\alpha^2 c^2 z + u^2) = m_\alpha^2 c^2 \operatorname{Re} z + u^2 > u^2 > 0$, so the principal square root $\sqrt{m_\alpha^2 c^2 z + u^2}$ is holomorphic on $\mathbb{C}_+$ and obeys
$$\left|\frac{u}{\sqrt{m_\alpha^2 c^2 z + u^2}}\right| < 1 \qquad \forall z \in \mathbb{C}_+,\ u > 0.$$
Because the constant dominating function $1$ is integrable with respect to the finite total-variation measure on the disjoint union $\bigsqcup_{m_\alpha>0}(0,\infty)$ (equivalently the single pushed-forward measure $d\hat\mu(\gamma)$ in Step 4), Dominated Convergence establishes continuity of $L_{\mathrm{kin}}(z)$ on $\mathbb{C}_+$, and Fubini's theorem around every closed triangle $\Delta \subset \mathbb{C}_+$ together with Morera's theorem establish that $L_{\mathrm{kin}}(z)$ is holomorphic on $\mathbb{C}_+$ and uniformly bounded by $|L_{\mathrm{kin}}(z)| \le |c_0| + \sum_{m_\alpha>0}\|d\tilde\mu_\alpha\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_\alpha \varepsilon_\alpha(t_0)$. Likewise, along the positive real axis $x \in (0,\infty)$, $\frac{u}{\sqrt{m_\alpha^2 c^2 x + u^2}} \to 0$ pointwise for every fixed $(\alpha, u)$ with $m_\alpha>0$ as $x\to+\infty$ while bounded by $1$, so Dominated Convergence yields $\lim_{x\to+\infty} L_{\mathrm{kin}}(x) = c_0$ (a purely analytic property of the Stieltjes function $L_{\mathrm{kin}}$, requiring no global-in-time existence of the spacetime).

Now invoke Einstein's tracefree shear equation with $\sigma \equiv 0$: $\kappa \pi_{\mathrm{total}} = \mathrm{Ric}_{\mathrm{STF}}(N_r)$. Using $\mathrm{Ric}_{\mathrm{STF}}(N_r) = \bigl(2(D^2)_{\mathrm{STF}} + s_r D\bigr)/A^2$ and $D:\pi_{\mathrm{other}} = 0$, contracting with $A^4 D$ gives
$$L_{\mathrm{kin}}\bigl(A(t)^2\bigr) = C_r\, A(t)^2 \qquad \forall t \in I, \qquad C_r := \frac{2\operatorname{tr}(D^3) + s_r\operatorname{tr}(D^2)}{\kappa}.$$
Because $A$ is continuous and nonconstant on connected $I$, the holomorphic function $L_{\mathrm{kin}}(z) - C_r z$ vanishes on a nonempty open interval $(x_-, x_+) \subset \mathbb{C}_+$. By the Identity Theorem on connected $\mathbb{C}_+$, $L_{\mathrm{kin}}(z) = C_r z$ for all $z \in \mathbb{C}_+$. Dividing by $x > 0$ and letting $x\to+\infty$ gives
$$C_r = \lim_{x\to+\infty} \frac{L_{\mathrm{kin}}(x)}{x} = 0.$$
When $D \ne 0$, $\operatorname{tr}(D^2) > 0$, so $s_r = s_*(D) = -2\operatorname{tr}(D^3)/\operatorname{tr}(D^2)$, excluding $s_1 \ne s_2$.

**Step 4 (Double Laplace--Stieltjes injectivity at $s = s_*(D)$).** When $C_r = 0$, we have $L_{\mathrm{kin}}(x) = 0$ for all $x > 0$, hence $c_0 = \lim_{x\to+\infty} L_{\mathrm{kin}}(x) = 0$. Push $d\tilde\mu_\alpha$ forward along $g_\alpha(u) = m_\alpha^2 c^2 / u^2 \in (0,\infty)$ and sum over $m_\alpha > 0$ to obtain the finite signed Borel measure $d\hat\mu(\gamma)$ on $(0,\infty)$ ($\|d\hat\mu\|_{\mathrm{TV}} \le \|D\|_{\mathrm{op}}\sum_{m_\alpha>0}\varepsilon_\alpha(t_0) < \infty$), so that
$$0 = \int_{(0,\infty)} \frac{1}{\sqrt{1 + \gamma x}}\, d\hat\mu(\gamma) \qquad \forall x > 0.$$
Using the Gamma-function identity $(1+\gamma x)^{-1/2} = \pi^{-1/2}\int_0^\infty t^{-1/2} e^{-tx}\,\gamma^{-1/2} e^{-t/\gamma}\,dt$ ($x,\gamma > 0$), Tonelli's theorem gives
$$\int_{(0,\infty)} \int_0^\infty \frac{1}{\sqrt{\pi}}\, t^{-1/2} e^{-tx} \gamma^{-1/2} e^{-t/\gamma}\, dt\, d|\hat\mu|(\gamma) = \int_{(0,\infty)} \frac{1}{\sqrt{1+\gamma x}}\, d|\hat\mu|(\gamma) \le \|d\hat\mu\|_{\mathrm{TV}} < \infty$$
for every $x > 0$. By Fubini's theorem,
$$0 = \frac{1}{\sqrt{\pi}} \int_0^\infty e^{-tx}\, t^{-1/2} h(t)\, dt \qquad \forall x > 0, \qquad h(t) := \int_{(0,\infty)} \gamma^{-1/2} e^{-t/\gamma}\, d\hat\mu(\gamma).$$
Evaluating the Tonelli bound at $x = 1$ gives $\int_0^\infty t^{-1/2} e^{-t} |h(t)|\, dt \le \sqrt{\pi}\|d\hat\mu\|_{\mathrm{TV}} < \infty$, so $t^{-1/2} e^{-t} h(t) \in L^1(0,\infty)$ (controlling both $t \to 0^+$ and $t \to \infty$). Independently, for any $t_0 > 0$ and $t \ge t_0/2$, $\sup_{\gamma>0} \gamma^{-1/2} e^{-t/\gamma} \le (e t_0)^{-1/2}$, so Dominated Convergence establishes continuity of $h$ on $(0,\infty)$. Uniqueness of the Laplace transform of $t^{-1/2} e^{-t} h(t) \in L^1(0,\infty)$ in $x > 1$ therefore gives $h(t) = 0$ for all $t > 0$. Changing variable to $\lambda = 1/\gamma = u^2/(m_\alpha^2 c^2) \in (0,\infty)$ with $d\nu = (\mathrm{inv})_* d\hat\mu$ ($\|d\nu\|_{\mathrm{TV}} = \|d\hat\mu\|_{\mathrm{TV}} < \infty$), fix any $t_1 > 0$. Since $\lambda \mapsto \lambda^{1/2} e^{-t_1\lambda}$ is bounded and strictly positive on $(0,\infty)$, the finite signed Borel measure $d\rho_{t_1}(\lambda) := \lambda^{1/2} e^{-t_1\lambda}\, d\nu(\lambda)$ satisfies $\int_{(0,\infty)} e^{-s\lambda}\, d\rho_{t_1}(\lambda) = h(t_1+s) = 0$ for all $s > 0$. Uniqueness of the Laplace--Stieltjes transform of finite signed Borel measures on $(0,\infty)$ implies $d\rho_{t_1} \equiv 0$, hence $d\nu \equiv 0$ identically on $(0,\infty)$. $\square$

---

## 4. Constructive Sharpness, Multi-Point Collocation Counterexample, and Open Boundaries

1. **Why fitting at finitely many scale factors is not a proof (constructive positive $N$-shell collocation).** For $D = \operatorname{diag}(-3,1,2)/\ell_0$ and *excluded* traces $s_\pm \ell_0 = \pm 5/2$ ($C_+ = -1$, $C_- = -71$ in $\kappa=\ell_0=c=1$, matching `R177/FULL_HISTORY_RESULTS.json`), on any finite grid of $N$ distinct scale factors (e.g. $A \in \{1,2,3\}$) the $N\times N$ Cauchy-like kernel matrix $M_{jk} = u_k/\sqrt{m^2 c^2 A_j^2 + u_k^2}$ is invertible. Solving $M\tilde\mu = C_\pm A^2$ and lifting positive (negative) $\tilde\mu_k$ to symmetric antipodal beams along the maximum (minimum) eigenvector of $D$ (which are exact fixed points of the Euler flow $\vec{u}\times D\vec{u}=0$) produces a **strictly positive, zero-flux** finite-energy massive Vlasov distribution matching $A_j^4 D:\pi = C_\pm A_j^2$ to machine precision ($\le 5\times 10^{-13}$) at $A \in \{1,2,3\}$, while failing visibly at every off-grid scale factor ($A = 1.5, 2.5, 4.0, 5.0$).
2. **Sharpness (exact LRS positive massive Einstein--Vlasov realization).** When $D \ne 0$ has two equal eigenvalues ($D = \operatorname{diag}(-2,1,1)/\ell_0$), $s_*(D)\ell_0 = 2$ gives $N = \operatorname{diag}(0,3,3)/(\ell_0 A)$ (LRS Bianchi $\mathrm{VII}_0$ presentation of flat space, ${}^{(3)}\mathrm{Ric} = 0$, $B_\perp(D) := 2(D^2)_{\mathrm{STF}} + s_*(D)D = 0$). A strictly positive multi-shell massive Vlasov distribution on the 8 cube corners $(\pm 1,\pm 1,\pm 1)/\sqrt{3}$ undergoes nontrivial differential shell precession while maintaining $j \equiv 0$, $\pi \equiv 0$, and solving the coupled Einstein--Vlasov system exactly on $[t_0, 3t_0]$.
3. **Open triaxial boundary.** When $D$ has three distinct eigenvalues ($d_1 < d_2 < d_3$), $B_\perp(D) \ne 0$ (specifically $B_\perp(D) = \operatorname{diag}(20/21, -100/21, 80/21)/\ell_0^2$ for $D=\operatorname{diag}(-3,1,2)/\ell_0$). Although late-time $A\to\infty$ survival is excluded ($|\pi_{\mathrm{kin}}| \le \varepsilon_{\mathrm{kin}} = O(A^{-3})$ versus $A^{-2}$), $A^4 B_\perp(D):\pi_{\mathrm{kin}}(t)$ is not conserved along Euler orbits, leaving existence of a triaxial positive Einstein--Vlasov solution at $s = s_*(D)$ on a short bounded interval explicitly open.
