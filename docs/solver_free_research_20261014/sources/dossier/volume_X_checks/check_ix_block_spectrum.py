"""C7. The Bianchi IX representation block as an asymmetric top (Volume X, 7.3-7.5).

On the spin-j block the Laplacian of a left-invariant metric with frame scales
c_a is H_j = sum_a c_a^2 J_a^2 (Volume VIII, IX block of viii:prop:homcov).
  (a) Rank content: f(H_j) has only even multipole ranks L and even M
      (time reversal, D2 symmetry); for c = (1, 1+eps, 1+2 eps) the rank-L
      content of H_j^(-3/2) falls like eps^(L/2), independent of j;
  (b) a propagated block exp(-i tau sqrt(H_j)) has rank-2 content that grows
      with tau j eps: at fixed tau j it is nearly j-independent;
  (c) Berezin-Lieb: with spin coherent states and d mu = (2j+1) dOmega/(4 pi),
      lower symbol Q = sum c_a^2 [ j(j-1/2) x_a^2 + j/2 ],
      upper symbol P = sum c_a^2 [ (j+1)(j+3/2) x_a^2 - (j+1)/2 ],
      int exp(-s Q) d mu <= tr exp(-s H_j) <= int exp(-s P) d mu ,
      a rigorous two-sided bound on the heat-kernel block trace (sum rule SCI18)
      whose relative width falls like 1/j;
  (d) Weyl law: N_j(lam) = #{E/(j+1/2)^2 <= lam} = (2j+1) A(lam)/(4 pi) + O(1),
      A(lam) the area of {x in S^2 : sum c_a^2 x_a^2 <= lam}, whose level
      curves are real loci of genus-one curves (two quadrics in P^3); the
      level spacing is smallest near lam = c_2^2, the saddle (separatrix) value
      of the Morse function sum c_a^2 x_a^2 on S^2 (log-divergent density),
      while near the stable axes the levels pair into tunnelling doublets.
"""
from math import sqrt
import numpy as np
from scipy.linalg import expm


def spin_mats(j):
    ms = np.arange(j, -j - 1, -1)
    Jz = np.diag(ms).astype(complex)
    Jp = np.zeros((len(ms), len(ms)), complex)
    for a, m in enumerate(ms):
        if a > 0:
            Jp[a - 1, a] = sqrt((j - m) * (j + m + 1))
    return ms, 0.5 * (Jp + Jp.conj().T), -0.5j * (Jp - Jp.conj().T), Jz


def tensor_basis(j, Lmax):
    """Orthonormal rank-L tensor operators built from the spin matrices:
    T_LL proportional to J_+^L, lowered by ad(J_-); stable for large j
    (no Clebsch-Gordan sums). Norms of rank components do not depend on phases."""
    ms, Jx, Jy, Jz = spin_mats(j)
    Jp = Jx + 1j * Jy
    Jm = Jx - 1j * Jy
    basis = {}
    for L in range(Lmax + 1):
        T = np.linalg.matrix_power(Jp, L)
        T = T / np.sqrt(np.trace(T.conj().T @ T).real)
        basis[(L, L)] = T
        for M in range(L, -L, -1):
            T = Jm @ T - T @ Jm
            T = T / np.sqrt(np.trace(T.conj().T @ T).real)
            basis[(L, M - 1)] = T
    return basis


def rank_content(X, j, Lmax):
    """||kappa_L|| = sqrt(sum_M |tr(T_LM^dag X)|^2) for L <= Lmax; also max over odd M."""
    B = tensor_basis(j, Lmax)
    out, oddM = [], 0.0
    for L in range(Lmax + 1):
        vals = [np.trace(B[(L, M)].conj().T @ X) for M in range(-L, L + 1)]
        out.append(np.sqrt(sum(abs(v) ** 2 for v in vals)))
        oddM = max([oddM] + [abs(v) for M, v in zip(range(-L, L + 1), vals) if M % 2])
    return np.array(out), oddM


report = {}
# ---- (a) static block covariance
for j in (10, 20):
    ratios = []
    for eps in (0.01, 0.02):
        c2 = np.array([1.0, 1 + eps, 1 + 2 * eps]) ** 2
        ms, Jx, Jy, Jz = spin_mats(j)
        H = c2[0] * Jx @ Jx + c2[1] * Jy @ Jy + c2[2] * Jz @ Jz
        w, V = np.linalg.eigh(H)
        K = (V * w ** -1.5) @ V.conj().T
        kap, oddM = rank_content(K, j, 6)
        ratios.append(kap / kap[0])
        report[f"(a) j={j} eps={eps}: odd L, odd M content"] = (max(kap[1::2] / kap[0]), oddM / kap[0])
    report[f"(a) j={j}: rank 2, 4, 6 content at eps=0.01"] = tuple(ratios[0][[2, 4, 6]])
    report[f"(a) j={j}: doubling eps multiplies rank 2, 4, 6 by"] = tuple(
        ratios[1][[2, 4, 6]] / ratios[0][[2, 4, 6]])

# ---- (b) propagated block
prop = {}
for eps in (0.005, 0.01):
    c2 = np.array([1.0, 1 + eps, 1 + 2 * eps]) ** 2
    for j in (10, 20, 40):
        ms, Jx, Jy, Jz = spin_mats(j)
        H = c2[0] * Jx @ Jx + c2[1] * Jy @ Jy + c2[2] * Jz @ Jz
        w, V = np.linalg.eigh(H)
        tau = 20.0 / j
        Uprop = (V * np.exp(-1j * tau * np.sqrt(w))) @ V.conj().T
        kap, _ = rank_content(Uprop, j, 2)
        prop[(eps, j)] = kap[2] / kap[0]
report["(b) rank-2/rank-0 of exp(-i tau sqrt H), tau j = 20, eps=0.005: j=10,20,40"] = tuple(
    prop[(0.005, j)] for j in (10, 20, 40))
report["(b) same at eps=0.01"] = tuple(prop[(0.01, j)] for j in (10, 20, 40))

# ---- (c) Berezin-Lieb
c2 = np.array([1.0, 1.6, 2.5])
nt, nph = 160, 320
xg, wg = np.polynomial.legendre.leggauss(nt)
TH = np.arccos(xg)
PH = 2 * np.pi * np.arange(nph) / nph
W2 = np.outer(wg, np.full(nph, 2 * np.pi / nph)) / (4 * np.pi)
X = np.stack([np.outer(np.sin(TH), np.cos(PH)), np.outer(np.sin(TH), np.sin(PH)),
              np.outer(np.cos(TH), np.ones(nph))], -1)
worst_symbol, worst_order, gaps = 0.0, 0.0, {}
for j in (5, 10, 20, 40):
    ms, Jx, Jy, Jz = spin_mats(j)
    H = c2[0] * Jx @ Jx + c2[1] * Jy @ Jy + c2[2] * Jz @ Jz
    w = np.linalg.eigvalsh(H)
    h2 = np.einsum("ija,a->ij", X**2, c2)
    Qs = j * (j - 0.5) * h2 + 0.5 * j * c2.sum()
    Ps = (j + 1) * (j + 1.5) * h2 - 0.5 * (j + 1) * c2.sum()
    if j <= 10:   # verify both symbols directly with coherent states
        top = np.zeros(len(ms), complex)
        top[0] = 1.0
        Hrec = np.zeros_like(H)
        for it, th in enumerate(TH):
            Ry = expm(-1j * th * Jy) @ top
            for ip_, ph in enumerate(PH):
                psi = np.exp(-1j * ph * ms) * Ry
                worst_symbol = max(worst_symbol, abs((psi.conj() @ H @ psi).real - Qs[it, ip_]))
                Hrec += (2 * j + 1) * W2[it, ip_] * Ps[it, ip_] * np.outer(psi, psi.conj())
        worst_symbol = max(worst_symbol, np.max(np.abs(Hrec - H)) / np.max(np.abs(H)))
    for sj2 in (0.1, 1.0, 5.0):
        s = sj2 / j**2
        lower = (2 * j + 1) * np.sum(W2 * np.exp(-s * Qs))
        upper = (2 * j + 1) * np.sum(W2 * np.exp(-s * Ps))
        tr = np.sum(np.exp(-s * w))
        worst_order = max(worst_order, (lower - tr) / tr, (tr - upper) / tr)
        gaps[(j, sj2)] = (upper - lower) / tr
report["(c) symbols: Q from <H>, P-representation of H"] = worst_symbol
report["(c) Berezin-Lieb ordering violation (must be <= 0)"] = worst_order
report["(c) relative width at s j^2 = 1: j=5,10,20,40"] = tuple(gaps[(j, 1.0)] for j in (5, 10, 20, 40))

# ---- (d) Weyl law and separatrix
phi = np.linspace(0, 2 * np.pi, 40001)[:-1]
q = c2[0] * np.cos(phi) ** 2 + c2[1] * np.sin(phi) ** 2


def area(lam):
    r = np.clip((lam - q) / (c2[2] - q), 0, None)
    return np.mean(2 * np.minimum(1.0, np.sqrt(r))) * 2 * np.pi


dev, sep = [], []
for j in (10, 20, 40, 80):
    ms, Jx, Jy, Jz = spin_mats(j)
    H = c2[0] * Jx @ Jx + c2[1] * Jy @ Jy + c2[2] * Jz @ Jz
    lam = np.sort(np.linalg.eigvalsh(H)) / (j + 0.5) ** 2
    mids = 0.5 * (lam[1:] + lam[:-1])
    N = np.arange(1, len(lam))
    weyl = np.array([(2 * j + 1) * area(x) / (4 * np.pi) for x in mids])
    dev.append(np.max(np.abs(N - weyl)))
    # smoothed level density (the smallest raw spacings are tunnelling doublets
    # near the stable axes, so the density, not the spacing, locates the saddle)
    grid = np.linspace(lam[0] + 0.05, lam[-1] - 0.05, 400)
    dens = np.array([np.sum(np.abs(lam - g) < 0.04) for g in grid])
    sep.append(grid[np.argmax(dens)])
report["(d) max |N - Weyl| for j=10,20,40,80 (O(1) expected)"] = tuple(dev)
report["(d) argmax of smoothed level density vs c_2^2 = 1.6"] = tuple(sep)

for k_, v_ in report.items():
    print(f"{k_:74s}", "  ".join(f"{x:.3e}" for x in np.atleast_1d(v_)))
okA = all(v[0] < 1e-12 and v[1] < 1e-12 for k, v in report.items() if "odd L" in k)
okA &= all(1.8 < v[0] < 2.2 and 3.5 < v[1] < 4.5 and 7.0 < v[2] < 9.0
           for k, v in report.items() if "doubling" in k)
okB = (max(prop[(0.005, j)] for j in (10, 20, 40)) / min(prop[(0.005, j)] for j in (10, 20, 40)) < 1.2
       and all(1.8 < prop[(0.01, j)] / prop[(0.005, j)] < 2.2 for j in (10, 20, 40)))
okC = worst_symbol < 1e-10 and worst_order <= 1e-12 and gaps[(40, 1.0)] < gaps[(10, 1.0)] / 3
okD = max(dev) < 3.0 and all(abs(x - 1.6) < 0.08 for x in sep[1:])
print("okA", okA, "okB", okB, "okC", okC, "okD", okD)
print("C7", "PASS" if (okA and okB and okC and okD) else "FAIL")
