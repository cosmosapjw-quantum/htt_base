"""C6. Bianchi IX sky projection by multipole operators (Volume X, Section 7).

On S^3 = SU(2) the matrix coefficients of the spin-j representation are the
harmonics of degree n = 2j. For the radial ray map Gamma(n) = exp(-i theta n.sigma/2)
(geodesic distance chi = theta/2 from the observer at the identity),
  (a) A_lm(j) := int d^2n conj(Y_lm(n)) D^j(R_n(theta))
      has a single multipole rank: A_lm(j) = c_jl(theta) T^(j)_{l, m'} with
      |m'| = |m|, and c_jl = 0 for l > 2j; T^(j)_LM are the normalized
      tensor operators (tr T^dag T = 1), the generalized harmonics of End(V_j)
      under the observer's rotations (RKTE Theorem 4.1 with the conjugation action);
  (b) c_jl(theta) is proportional to sin^l(chi) C^(l+1)_{2j-l}(cos chi),
      the hyperspherical radial function of closed-FLRW codes (beta = 2j + 1);
  (c) Wigner-Eckart for products: tr(T_lm T_LM T_l'm'^dag)
      = <l m; L M | l' m'> R(l, L, l'; j), with |R| = sqrt((2l+1)(2L+1)) |{l L l'; j j j}|;
  (d) banded sky covariance: with an anisotropic block covariance
      K_j = H_j^(-3/2), H_j = sum_a c_a^2 J_a^2, the covariance
      C_{lm,l'm'} = sum_j (2j+1) tr[A_lm(j) K_j A_l'm'(j)^dag]
      couples |l - l'| <= L only through the rank-L content of K_j, which
      falls like eps^(L/2) with the anisotropy eps: the bands |l - l'| = 1, 2
      scale like eps (rank 2) and 3, 4 like eps^2 (rank 4). Odd offsets occur:
      the 6j coefficient carries no parity selection, and the anisotropic
      left-invariant metric is not invariant under g -> g^-1.
"""
from math import factorial, sqrt
import numpy as np
from scipy.linalg import expm
from scipy.special import eval_gegenbauer, sph_harm_y
from sympy.physics.wigner import wigner_6j


def fact(x):
    return factorial(int(round(x)))


def cg(j1, m1, j2, m2, J, M):
    if abs(m1 + m2 - M) > 1e-9 or J < abs(j1 - j2) - 1e-9 or J > j1 + j2 + 1e-9:
        return 0.0
    if abs(m1) > j1 or abs(m2) > j2 or abs(M) > J:
        return 0.0
    pre = sqrt((2 * J + 1) * fact(j1 + j2 - J) * fact(j1 - j2 + J) * fact(-j1 + j2 + J)
               / fact(j1 + j2 + J + 1))
    pre *= sqrt(fact(j1 + m1) * fact(j1 - m1) * fact(j2 + m2) * fact(j2 - m2)
                * fact(J + M) * fact(J - M))
    s = 0.0
    for k in range(0, int(round(j1 + j2 - J)) + 1):
        args = [j1 + j2 - J - k, j1 - m1 - k, j2 + m2 - k, J - j2 + m1 + k, J - j1 - m2 + k]
        if min(args) < -1e-9:
            continue
        s += (-1) ** k / (fact(k) * np.prod([fact(x) for x in args]))
    return pre * s


def spin_mats(j):
    ms = np.arange(j, -j - 1, -1)                 # m descending
    Jz = np.diag(ms).astype(complex)
    Jp = np.zeros((len(ms), len(ms)), complex)
    for a, m in enumerate(ms):
        if a > 0:
            Jp[a - 1, a] = sqrt((j - m) * (j + m + 1))
    Jx = 0.5 * (Jp + Jp.conj().T)
    Jy = -0.5j * (Jp - Jp.conj().T)
    return ms, Jx, Jy, Jz


def tensor_ops(j):
    ms = np.arange(j, -j - 1, -1)
    T = {}
    for L in range(0, int(round(2 * j)) + 1):
        for M in range(-L, L + 1):
            Tm = np.zeros((len(ms), len(ms)), complex)
            for a, mp in enumerate(ms):
                for b, m in enumerate(ms):
                    Tm[a, b] = sqrt((2 * L + 1) / (2 * j + 1)) * cg(j, m, L, M, j, mp)
            T[(L, M)] = Tm
    return T


nt, nph = 48, 96
xg, wg = np.polynomial.legendre.leggauss(nt)
TH = np.arccos(xg)
PH = 2 * np.pi * np.arange(nph) / nph
W2 = np.outer(wg, np.full(nph, 2 * np.pi / nph))


def projections(j, theta, lmax):
    """A[l, m] = int conj(Y_lm) D^j(R_n(theta)) d^2n by quadrature."""
    ms, Jx, Jy, Jz = spin_mats(j)
    Dz = np.diag(np.exp(-1j * theta * ms))
    keys = [(l, m) for l in range(lmax + 1) for m in range(-l, l + 1)]
    Ylm = np.array([sph_harm_y(l, m, TH[:, None], PH[None, :]) for (l, m) in keys])
    d = len(ms)
    Dn = np.zeros((nt, nph, d, d), complex)
    for it, th in enumerate(TH):
        Ry = expm(-1j * th * Jy)
        for ip_, ph in enumerate(PH):
            R = np.diag(np.exp(-1j * ph * ms)) @ Ry
            Dn[it, ip_] = R @ Dz @ R.conj().T
    Aarr = np.einsum("kij,ij,ijab->kab", np.conj(Ylm), W2, Dn)
    return {key: Aarr[n] for n, key in enumerate(keys)}


report = {}
# ---- (a), (b)
worst_rank, worst_mag, ratios = 0.0, 0.0, {}
for j in (1, 1.5, 2, 3):
    T = tensor_ops(j)
    lmax = int(round(2 * j)) + 1
    for theta in (0.7, 1.9, 3.4):
        A = projections(j, theta, lmax)
        for l in range(lmax + 1):
            mags = []
            for m in range(-l, l + 1):
                tot = np.sqrt(np.sum(np.abs(A[(l, m)]) ** 2))
                if l > 2 * j + 1e-9:
                    worst_rank = max(worst_rank, tot)
                    continue
                x = {k: np.trace(T[k].conj().T @ A[(l, m)]) for k in T}
                on = [abs(x[(l, mp)]) for mp in (m, -m)]
                off = max([abs(v) for k, v in x.items()
                           if not (k[0] == l and abs(k[1]) == abs(m))] + [0.0])
                worst_rank = max(worst_rank, off / max(tot, 1e-300))
                mags.append(max(on))
            if l <= 2 * j and mags:
                worst_mag = max(worst_mag, (max(mags) - min(mags)) / max(mags))
                chi = theta / 2
                g = np.sin(chi) ** l * eval_gegenbauer(int(round(2 * j - l)), l + 1, np.cos(chi))
                if abs(g) > 1e-8:
                    ratios.setdefault((j, l), []).append(mags[0] / abs(g))
spread = max(np.max(np.abs(np.array(v) / np.mean(v) - 1)) for v in ratios.values())
report["(a) off-rank content of A_lm (rel)"] = worst_rank
report["(a) |c_jl| independent of m (rel spread)"] = worst_mag
report["(b) |c_jl| / |sin^l chi C^(l+1)_(2j-l)(cos chi)| spread over theta"] = spread

# ---- (c) Wigner-Eckart for products and the 6j coefficient
worst_we, worst_6j = 0.0, 0.0
for j in (2, 2.5, 3):
    T = tensor_ops(j)
    for (l, L, lp) in [(1, 2, 1), (2, 2, 2), (2, 2, 3), (3, 2, 1), (2, 4, 3), (3, 4, 4)]:
        if lp > 2 * j or l > 2 * j or L > 2 * j:
            continue
        Rs = []
        for m in range(-l, l + 1):
            for M in range(-L, L + 1):
                mp = m + M
                if abs(mp) > lp:
                    continue
                c_ = cg(l, m, L, M, lp, mp)
                X = np.trace(T[(l, m)] @ T[(L, M)] @ T[(lp, mp)].conj().T)
                if abs(c_) > 1e-8:
                    Rs.append(X / c_)
                else:
                    worst_we = max(worst_we, abs(X))
        Rs = np.array(Rs)
        worst_we = max(worst_we, np.max(np.abs(Rs - Rs[0])) / max(abs(Rs[0]), 1e-300))
        sixj = float(wigner_6j(l, L, lp, j, j, j))
        pred = sqrt((2 * l + 1) * (2 * L + 1)) * abs(sixj)
        worst_6j = max(worst_6j, abs(abs(Rs[0]) - pred) / max(pred, 1e-300))
report["(c) Wigner-Eckart consistency of tr(T T T^dag)"] = worst_we
report["(c) |R| vs sqrt((2l+1)(2L+1)) |6j|"] = worst_6j

# ---- (d) banded covariance from an anisotropic block covariance
theta = 1.3
lmax = 6
bands = {}
for eps in (0.02, 0.04):
    c2 = np.array([1.0, 1.0 + eps, 1.0 + 2 * eps]) ** 2
    C = {}
    for j in [k / 2 for k in range(2, 13)]:
        ms, Jx, Jy, Jz = spin_mats(j)
        H = c2[0] * Jx @ Jx + c2[1] * Jy @ Jy + c2[2] * Jz @ Jz
        w, V = np.linalg.eigh(H)
        K = (V * w ** -1.5) @ V.conj().T
        A = projections(j, theta, lmax)
        for (l, m) in A:
            for (lp, mp) in A:
                C[(l, m, lp, mp)] = C.get((l, m, lp, mp), 0) + (2 * j + 1) * np.trace(
                    A[(l, m)] @ K @ A[(lp, mp)].conj().T)
    diag = sum(abs(v) ** 2 for k, v in C.items() if k[0] == k[2])
    bands[eps] = {d: np.sqrt(sum(abs(v) ** 2 for k, v in C.items() if abs(k[0] - k[2]) == d) / diag)
                  for d in range(1, lmax + 1)}
for d in range(1, 5):
    report[f"(d) band |l-l'|={d}: eps=0.02, 0.04, ratio"] = (
        bands[0.02][d], bands[0.04][d], bands[0.04][d] / max(bands[0.02][d], 1e-300))

for k_, v_ in report.items():
    print(f"{k_:66s}", "  ".join(f"{x:.3e}" for x in np.atleast_1d(v_)))
# (a): quadrature and roundoff floor; entries near a zero of c_jl inflate the ratio
ok = (report["(a) off-rank content of A_lm (rel)"] < 1e-9
      and report["(a) |c_jl| independent of m (rel spread)"] < 1e-10
      and report["(b) |c_jl| / |sin^l chi C^(l+1)_(2j-l)(cos chi)| spread over theta"] < 1e-10
      and report["(c) Wigner-Eckart consistency of tr(T T T^dag)"] < 1e-12
      and report["(c) |R| vs sqrt((2l+1)(2L+1)) |6j|"] < 1e-12
      # (d): rank-2 content O(eps) feeds |dl| = 1, 2; rank-4 content O(eps^2) feeds 3, 4
      and all(1.8 < report[f"(d) band |l-l'|={d}: eps=0.02, 0.04, ratio"][2] < 2.2 for d in (1, 2))
      and all(3.5 < report[f"(d) band |l-l'|={d}: eps=0.02, 0.04, ratio"][2] < 4.5 for d in (3, 4)))
print("C6", "PASS" if ok else "FAIL")
