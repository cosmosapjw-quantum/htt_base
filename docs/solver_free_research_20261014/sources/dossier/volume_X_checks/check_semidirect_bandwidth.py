"""C5. Bandwidth of the windowed fibre covariance in the semidirect p-picture
(dossier Volume VIII, Proposition viii:prop:ppic and Section 7, open item
"quantitative bound on the bandwidth of K_p(k_t, k_t')").

Fibre operator for the reference triad: H = -d_t^2 + c_M^2 + W_p(t),
W_p(t) = |exp(t M^T) p|^2, covariance P(H) with P(lam) = lam^(-3/2).
Windowed dictionary covariance (Gaussian window chi, width sigma_w):
    Khat(k, k') = < chi e_k | P(H) | chi e_k' > ,  e_k = exp(i k t).

Prediction (Volume X, Proposition X.7): the Weyl symbol P(xi^2 + c^2 + W(T))
is analytic in |Im T| < beta, beta = pi/(2|a|) for W = p^2 exp(2 a T) (types V
and VII_h with n2 = n3), so |Khat| decays off the diagonal like
|Delta|^(1/2) exp(-beta |Delta|), Delta = k - k', uniformly in the mean k.
For VII_h with n2 != n3, W carries cos(2 w t) with w = sqrt(n2 n3): sidebands
at Delta = 2 w m decay geometrically in m.
Also: hard banding of the PSD matrix Khat can break positivity; a Schur
product with the positive-definite Toeplitz taper rho^|i-j| cannot.
"""
import numpy as np
from scipy.linalg import eigh_tridiagonal


def fibre_eigs(W, c, ta, tb, N):
    t = np.linspace(ta, tb, N + 2)[1:-1]
    h = t[1] - t[0]
    d = 2.0 / h**2 + c**2 + W(t)
    e = -np.ones(N - 1) / h**2
    lam, U = eigh_tridiagonal(d, e)
    return t, h, lam, U


def khat_pairs(t, h, lam, U, chi, ks, kps):
    E1 = np.exp(1j * np.outer(t, ks)) * chi[:, None]
    E2 = np.exp(1j * np.outer(t, kps)) * chi[:, None]
    B1, B2 = U.T @ E1, U.T @ E2
    Pl = lam ** -1.5
    return h * np.einsum("n,nk,nk->k", Pl, np.conj(B1), B2)


report = {}
# ------------------------------------------------- Bianchi V: W = p^2 e^{2 a t}
a, p = 1.0, 20.0
c = a                                   # c_M = tr(M)/2 = a
t, h, lam, U = fibre_eigs(lambda s: p**2 * np.exp(2 * a * s), c, -25.0, 4.0, 3000)
xi = 20.0
tstar = 0.5 / a * np.log((xi**2 + c**2) / p**2)
chi = np.exp(-((t - tstar) ** 2) / (2 * 1.0**2))
D = np.arange(0.0, 18.01, 0.25)
K = khat_pairs(t, h, lam, U, chi, xi + D / 2, xi - D / 2)
r = np.abs(K) / np.abs(K[0])
sel = (D >= 7) & (D <= 14)
slope = np.polyfit(D[sel], np.log(r[sel]) - 0.5 * np.log(D[sel]), 1)[0]
report["V: fitted off-diagonal rate (pred. pi/2a)"] = (-slope, np.pi / (2 * a))
t0, h0, lam0, U0 = fibre_eigs(lambda s: 0 * s, c, -25.0, 4.0, 3000)
K0 = khat_pairs(t0, h0, lam0, U0, chi, xi + D / 2, xi - D / 2)
r0 = np.abs(K0) / np.abs(K0[0])
report["V: r(Delta=10) with W vs window only"] = (r[D == 10][0], r0[D == 10][0])
rates = []
for xb in (12.0, 30.0):
    ts = 0.5 / a * np.log((xb**2 + c**2) / p**2)
    ch = np.exp(-((t - ts) ** 2) / 2)
    Kx = khat_pairs(t, h, lam, U, ch, xb + D / 2, xb - D / 2)
    rx = np.abs(Kx) / np.abs(Kx[0])
    rates.append(-np.polyfit(D[sel], np.log(rx[sel]) - 0.5 * np.log(D[sel]), 1)[0])
report["V: rate at mean k = 12, 30"] = tuple(rates)

# ------------------------------------------------- positivity under banding
kg = np.arange(4.0, 40.01, 0.25)
Bfull = U.T @ (np.exp(1j * np.outer(t, kg)) * chi[:, None])
Kmat = h * (np.conj(Bfull).T * lam ** -1.5) @ Bfull
Kmat = 0.5 * (Kmat + Kmat.conj().T)
nrm = np.linalg.norm(Kmat, 2)
idx = np.arange(len(kg))
dist = np.abs(idx[:, None] - idx[None, :])
neg_hard = [np.linalg.eigvalsh(np.where(dist <= Bw, Kmat, 0)).min() / nrm for Bw in (2, 4, 8)]
rho = np.exp(-0.25 * np.pi / 2)
neg_taper = np.linalg.eigvalsh(Kmat * rho ** dist).min() / nrm
report["PSD: min eig, hard band 2,4,8 steps (rel)"] = tuple(neg_hard)
report["PSD: min eig, Schur taper (rel)"] = (neg_taper,)

# ------------------------------------------------- VII_h with n2 != n3: sidebands
a7, n2, n3 = 0.25, 2.0, 0.5
om = np.sqrt(n2 * n3)
pv = np.array([20.0, 0.0])


def W7(s):
    co, si = np.cos(om * s), np.sin(om * s)
    q1 = co * pv[0] + (n3 / om) * si * pv[1]
    q2 = -(n2 / om) * si * pv[0] + co * pv[1]
    return np.exp(2 * a7 * s) * (q1**2 + q2**2)


t7, h7, lam7, U7 = fibre_eigs(W7, a7, -40.0, 14.0, 5000)
xi7 = 30.0
ts7 = 2 * np.log(xi7**2 / 1000.0)        # where the mean of W7, 1000 e^{0.5 t}, is xi^2
chi7 = np.exp(-((t7 - ts7) ** 2) / (2 * 3.0**2))
D7 = np.arange(0.0, 10.01, 0.05)
K7 = khat_pairs(t7, h7, lam7, U7, chi7, xi7 + D7 / 2, xi7 - D7 / 2)
r7 = np.abs(K7) / np.abs(K7[0])
peaks = [r7[np.abs(D7 - 2 * om * m) < 0.4].max() for m in (1, 2, 3, 4)]
troughs = [r7[np.abs(D7 - (2 * om * m + om)) < 0.2].min() for m in (1, 2, 3)]
report["VII_h: sideband peaks at Delta = 2wm, m=1..4"] = tuple(peaks)
report["VII_h: between-sideband troughs m=1..3"] = tuple(troughs)

for k_, v_ in report.items():
    print(f"{k_:52s}", "  ".join(f"{x:.3e}" for x in np.atleast_1d(v_)))
rate_ok = abs(report["V: fitted off-diagonal rate (pred. pi/2a)"][0] - np.pi / 2) < 0.08
unif_ok = all(abs(x - np.pi / 2) < 0.12 for x in rates)
psd_ok = min(neg_hard) < -1e-6 and neg_taper > -1e-13
side_ok = all(peaks[i + 1] < peaks[i] for i in range(3)) and all(
    troughs[i] < 0.5 * peaks[i] for i in range(3))
print("rate_ok", rate_ok, "unif_ok", unif_ok, "psd_ok", psd_ok, "side_ok", side_ok)
print("C5", "PASS" if (rate_ok and unif_ok and psd_ok and side_ok) else "FAIL")
