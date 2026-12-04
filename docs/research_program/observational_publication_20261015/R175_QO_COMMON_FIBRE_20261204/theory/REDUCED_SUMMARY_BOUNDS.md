# Exact hidden-scatter interval from reduced Q/O summaries

Derived refinement, 2026-12-04. This is the polygon-resultant theorem applied to the existing R32 common fibre, not a claim that the polygon inequality is new. No production files were edited.

Fix a nonzero STF quadrupole \(Q\), nonnegative weights \(w_a\) with \(\sum_aw_a=1\), contraction vectors \(v_a=C_QO_a\), and octupole norms \(o_a\ge0\). Write

\[
M_Q={\|Q\|^2\over3}I+{2\over5}Q^2,\qquad
l_a=C_Q^*M_Q^{-1}v_a,\qquad
r_a^2=o_a^2-v_a^TM_Q^{-1}v_a\ge0.
\]

Each admissible tensor is \(O_a=l_a+k_a\), where \(k_a\in\ker C_Q\), \(\|k_a\|=r_a\), and \(\dim\ker C_Q=4\). Define

\[
\mu=\sum_aw_ar_a^2,\quad
L=\sum_aw_ar_a,\quad
\ell_{\max}=\max_a(w_ar_a),\quad
s_{\min}=\max(2\ell_{\max}-L,0).
\]

**Sharp identified interval.** Without cross-Gram information, the attainable hidden scatter is exactly

\[
\boxed{S_{\rm hid}\in[\mu-L^2,\ \mu-s_{\min}^2].}
\]

Every value is attained by tensors with the supplied contractions and norms. The visible scatter is fixed,

\[
S_{\rm vis}=\sum_aw_av_a^TM_Q^{-1}v_a-
\bar v^TM_Q^{-1}\bar v,\qquad \bar v=\sum_aw_av_a,
\]

so the exact total-scatter interval is this hidden interval plus \(S_{\rm vis}\).

**Proof.** Orthogonality of lift and kernel gives

\[
S_{\rm hid}=\sum_aw_a\|k_a-\bar k\|^2
=\mu-\|\bar k\|^2,\qquad \bar k=\sum_aw_ak_a.
\]

The vectors \(w_ak_a\) have prescribed lengths \(\ell_a=w_ar_a\). Their resultant norm cannot exceed \(L\), and the reverse triangle inequality gives the lower bound \(s_{\min}\). Both bounds and every intermediate length can be realized within a common two-dimensional plane in the four-dimensional kernel. A constructive induction proves the full interval: if the existing resultant lengths fill \([a,b]\), adding a planar vector of length \(\ell\) gives

\[
\bigcup_{s\in[a,b]}[|s-\ell|,s+\ell]
=[\max(a-\ell,\ell-b,0),\ b+\ell].
\]

Starting with one vector and iterating yields \([s_{\min},L]\). The upper endpoint uses aligned vectors; the lower uses the dominant vector opposite all others when \(2\ell_{\max}>L\), or a closed polygon otherwise. Substitution into \(\mu-\|\bar k\|^2\) proves the interval and its attainment. Jensen/Cauchy–Schwarz gives \(L^2\le\mu\), so its lower endpoint is nonnegative. Zero radii and zero weights contribute zero-length segments and are covered. A one-product sample yields the singleton \(\{0\}\). If an input \(r_a^2<0\), the supplied individual summary is infeasible; this theorem does not repair it by truncation. ∎

**Exactly what joint information closes the width.** The width is
\(L^2-s_{\min}^2\). A single additional scalar

\[
h=\|\bar k\|^2=w^TEw,\qquad
E_{ab}=k_a:k_b=S_{ab}-v_a^TM_Q^{-1}v_b,
\]

fixes \(S_{\rm hid}=\mu-h\). Thus a full cross-Gram matrix suffices, but is more information than this particular target requires. Equivalently, the weighted mean-carrier norm
\(g=\|\sum_aw_aO_a\|^2\) suffices because
\(h=g-\bar v^TM_Q^{-1}\bar v\). This is information supplied by the same joint carrier, not an extra independent observation or an assumed likelihood. Uncertainty in the summaries or in \(g\) requires its own joint propagation.

**Executed exact boundary checks.** SymPy 1.14.0 evaluated the endpoint formulas using rational weights/radii; aligned and opposite/closed-triangle constructions give:

| Weights \(w\) | Radii \(r\) | Exact hidden interval | Upper-endpoint construction |
|---|---|---|---|
| \((1)\) | \((3)\) | \([0,0]\) | One vector |
| \((1/2,1/2)\) | \((1,2)\) | \([1/4,9/4]\) | Opposite vectors |
| \((1/3,1/3,1/3)\) | \((1,1,1)\) | \([0,1]\) | Directions \(0,2\pi/3,4\pi/3\) |
| \((1/2,1/3,1/6)\) | \((4,1,1)\) | \([9/4,25/4]\) | Dominant vector opposite other two |
| \((1/2,1/2,0)\) | \((0,2,7)\) | \([1,1]\) | Only one nonzero weighted vector |

These checks supplement the proof. They do not calibrate observational uncertainty or establish literature priority.
