"""C1. RKTE Proposition 4.4 (all-rank raw-moment transport) and the normal-frame
connection term of dossier Volume IX.

(a) Massless transport (v = 1) with acceleration a, shear sigma (symmetric,
    trace free) and vorticity omega_ij = eps_ijk w_k. The angular moment
        G_A = int n_A (xi . grad_S F) domega ,   domega = dOmega / (4 pi),
    with the drift xi of RKTE eq. (4.43), equals RKTE eq. (4.46) for ranks
    l = 0..4. G_A is evaluated by quadrature of the advective form, so the
    check does not reuse the divergence formula (4.44); (4.44) is checked
    separately through the conservative form.
(b) For an orthonormal triad with commutators
        [e_a, e_b] = (a_a d_bc - a_b d_ac + eps_abd n_dc) e_c ,
    the direction drift of a spatial geodesic, -Gamma(e, e) from the Koszul
    formula, equals -(a - (a.e) e) - e x (n e). With it, the drift V of
    Volume IX eq. (ix:eq:V) is RKTE's xi (with a -> udot, omega = 0) plus the
    frame rotation Omega x e plus this connection term: Volume IX's V is
    RKTE's xi with the frame connection Gamma_X written out.
"""
import itertools
import numpy as np

rng = np.random.default_rng(164)
EPS = np.zeros((3, 3, 3))
for i, j, k in itertools.permutations(range(3)):
    EPS[i, j, k] = np.linalg.det(np.eye(3)[[i, j, k]])

# ---------------------------------------------------------------- quadrature
nt, nph = 64, 128
x, w = np.polynomial.legendre.leggauss(nt)
th = np.arccos(x)
ph = 2 * np.pi * np.arange(nph) / nph
TH, PH = np.meshgrid(th, ph, indexing="ij")
WQ = np.outer(w, np.full(nph, 2 * np.pi / nph)) / (4 * np.pi)
N = np.stack([np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), np.cos(TH)], -1)


def proj(vec):
    """Project ambient vectors (..., 3) onto the tangent plane of the sphere."""
    return vec - N * np.einsum("...i,...i->...", vec, N)[..., None]


def raw_moment(F, rank):
    """R_{i1..il} = int n_i1 ... n_il F domega."""
    out = F * WQ
    if rank == 0:
        return out.sum()
    tensor = np.zeros((3,) * rank)
    for idx in itertools.product(range(3), repeat=rank):
        prod = out.copy()
        for i in idx:
            prod = prod * N[..., i]
        tensor[idx] = prod.sum()
    return tensor


def slot_sum(X):
    """Given X with free index in slot 0 and rank-(l-1) remainder, return
    sum_r X_{i_r, A minus i_r} placed back into slot r (rank l)."""
    return sum(np.moveaxis(X, 0, r) for r in range(X.ndim))


def rkte_G(R, a, sig, om, rank):
    """RKTE eq. (4.46) with v = 1."""
    M = sig + om
    out = np.zeros((3,) * rank) if rank else 0.0
    if rank >= 1:
        X = np.multiply.outer(a, R[rank - 1]) if rank > 1 else a * R[0]
        out = out + slot_sum(X)
        Y = np.tensordot(M, R[rank], axes=([1], [0]))
        out = out + slot_sum(Y)
    out = out - (rank + 2) * np.tensordot(a, R[rank + 1], axes=([0], [0]))
    out = out - (rank + 3) * np.tensordot(sig, R[rank + 2], axes=([0, 1], [0, 1]))
    return out


# ------------------------------------------------------------ part (a)
worst_a, worst_div = 0.0, 0.0
for trial in range(4):
    a = rng.normal(size=3)
    S = rng.normal(size=(3, 3))
    sig = 0.5 * (S + S.T) - np.trace(S) / 3 * np.eye(3)
    wv = rng.normal(size=3)
    om = np.einsum("ijk,k->ij", EPS, wv)
    b = 0.6 * rng.normal(size=3)
    B = rng.normal(size=(3, 3))
    B = 0.3 * (B + B.T)
    F = np.exp(N @ b + np.einsum("...i,ij,...j->...", N, B, N))
    gradSF = proj(F[..., None] * (b + 2 * N @ B))
    an = N @ a
    snn = np.einsum("...i,ij,...j->...", N, sig, N)
    xi = proj(-a - N @ (sig + om).T + N * (an + snn)[..., None])  # eq. (4.43)
    adv = np.einsum("...i,...i->...", xi, gradSF)
    divxi = 2 * an + 3 * snn                                        # eq. (4.44)
    R = [raw_moment(F, r) for r in range(7)]
    for rank in range(5):
        G_quad = raw_moment(adv, rank)
        G_rkte = rkte_G(R, a, sig, om, rank)
        scale = max(np.max(np.abs(G_quad)), 1e-300)
        worst_a = max(worst_a, np.max(np.abs(G_quad - G_rkte)) / scale)
        cons = -raw_moment(F * divxi, rank)
        if rank >= 1:
            Xt = np.stack([raw_moment(F * xi[..., i], rank - 1) for i in range(3)], 0)
            cons = cons - (slot_sum(Xt) if rank > 1 else Xt)
        worst_div = max(worst_div, np.max(np.abs(cons - G_quad)) / scale)
print(f"(a) G_A by quadrature vs RKTE (4.46), l=0..4: max rel err {worst_a:.2e}")
print(f"(a) conservative form with div xi = 2a.n + 3 sigma_nn (4.44): {worst_div:.2e}")

# ------------------------------------------------------------ part (b)
worst_b, worst_V = 0.0, 0.0
for trial in range(20):
    av = rng.normal(size=3)
    S = rng.normal(size=(3, 3))
    nm = 0.5 * (S + S.T)
    c = np.zeros((3, 3, 3))           # c[g, a, b] = c^g_{ab}
    for al in range(3):
        for be in range(3):
            for ga in range(3):
                c[ga, al, be] = (av[al] * (be == ga) - av[be] * (al == ga)
                                 + EPS[al, be] @ nm[:, ga])
    # Gamma[al, be, ga] = <e_al, nabla_{e_ga} e_be> (Koszul, orthonormal frame)
    Gam = 0.5 * (np.einsum("agb->abg", c) - np.einsum("gba->abg", c)
                 + np.einsum("bag->abg", c))
    e = rng.normal(size=3)
    e /= np.linalg.norm(e)
    drift = -np.einsum("abg,b,g->a", Gam, e, e)
    pred = -(av - (av @ e) * e) - np.cross(e, nm @ e)
    worst_b = max(worst_b, np.max(np.abs(drift - pred)))
    ud = rng.normal(size=3)
    S2 = rng.normal(size=(3, 3))
    sg = 0.5 * (S2 + S2.T) - np.trace(S2) / 3 * np.eye(3)
    Om = rng.normal(size=3)
    V_ix = (-sg @ e + (e @ sg @ e) * e - av + (av @ e) * e - ud + (ud @ e) * e
            - np.cross(e, nm @ e) + np.cross(Om, e))
    xi_rkte = -ud - sg @ e + e * (ud @ e + e @ sg @ e)
    worst_V = max(worst_V, np.max(np.abs(V_ix - (xi_rkte + np.cross(Om, e) + drift))))
print(f"(b) Koszul drift -Gamma(e,e) vs -(a-(a.e)e) - e x (n e): {worst_b:.2e}")
print(f"(b) Volume IX V = RKTE xi + Omega x e + connection drift: {worst_V:.2e}")
ok = worst_a < 1e-12 and worst_div < 1e-12 and worst_b < 1e-13 and worst_V < 1e-13
print("C1", "PASS" if ok else "FAIL")
