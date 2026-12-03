"""C4. Positive angular filters for adaptive multipole order (RKTE Theorem 4.2).

 (a) RKTE (4.22): sum_{J in N0/2} (2J+1) z^{2J} chi_J(psi)
       = (1 - z^2) / (1 - 2 z cos(psi/2) + z^2)^2 > 0 ,
     chi_J(psi) = sin((2J+1) psi/2) / sin(psi/2); the integer-J part is
     (p_z + p_{-z})/2, also positive, with multipliers z^{2l} on S^2.
 (b) Exactly band-limited positive filter on SO(3) (Fejer type):
       F = |sum_{j<=j0} a_j chi_j|^2 / sum a_j^2 ,  a_j >= 0, integer j,
     multipliers lambda_J = (1/(2J+1)) int F chi_J dg satisfy lambda_0 = 1,
     0 <= lambda_J <= 1 and lambda_J = 0 for J > 2 j0.
 (c) On a narrow positive beam f = exp(kappa (mu - 1)) on S^2, the hard
     truncation at l <= 2 j0 goes negative (Gibbs), the Fejer-filtered and
     the Abel-Poisson-filtered reconstructions stay non-negative, and the
     Abel-Poisson tail obeys ||A_z f - P_{<=J} A_z f|| <= z^{2(J+1)} ||(1-P_{<=J}) f||.
"""
import numpy as np
from numpy.polynomial import legendre as L

# Haar measure for class functions on SO(3): dg = (1 - cos psi) dpsi / pi
psi, wpsi = np.polynomial.legendre.leggauss(2000)
psi = 0.5 * np.pi * (psi + 1)
wpsi = 0.5 * np.pi * wpsi * (1 - np.cos(psi)) / np.pi


def chi(J, ps):
    return np.sin((2 * J + 1) * ps / 2) / np.sin(ps / 2)


report = {}
# ---- (a)
worst, minval = 0.0, np.inf
for z in (0.3, 0.7, 0.9):
    lhs = sum((n + 1) * z**n * chi(n / 2, psi) for n in range(0, 2000))
    rhs = (1 - z**2) / (1 - 2 * z * np.cos(psi / 2) + z**2) ** 2
    worst = max(worst, np.max(np.abs(lhs - rhs) / rhs))
    pz_int = 0.5 * (rhs + (1 - z**2) / (1 + 2 * z * np.cos(psi / 2) + z**2) ** 2)
    minval = min(minval, pz_int.min())
    for ell in range(0, 12):
        lam = np.sum(wpsi * pz_int * chi(ell, psi)) / (2 * ell + 1)
        worst = max(worst, abs(lam - z ** (2 * ell)))
report["(a) Thm 4.2 closed form and integer multipliers z^{2l}"] = worst
report["(a) min of integer-J kernel (must be > 0)"] = -minval if minval < 0 else 0.0

# ---- (b)
j0 = 6
a = np.ones(j0 + 1)
F = sum(a[j] * chi(j, psi) for j in range(j0 + 1)) ** 2 / np.sum(a**2)
lam = np.array([np.sum(wpsi * F * chi(J, psi)) / (2 * J + 1) for J in range(2 * j0 + 6)])
report["(b) lambda_0 - 1"] = abs(lam[0] - 1)
report["(b) lambda_J outside [0,1]"] = max(0.0, -lam.min(), lam.max() - 1)
report["(b) lambda_J for J > 2 j0"] = np.max(np.abs(lam[2 * j0 + 1:]))

# ---- (c) narrow beam
mu, wmu = np.polynomial.legendre.leggauss(600)
kappa = 400.0
f = np.exp(kappa * (mu - 1))
lmax = 2 * j0
Lfull = 200
P = np.array([L.legval(mu, np.eye(Lfull + 1)[k]) for k in range(Lfull + 1)])
coef = (2 * np.arange(Lfull + 1) + 1) / 2 * ((P * wmu) @ f)
hard = coef[: lmax + 1] @ P[: lmax + 1]
fej = (lam[: lmax + 1] * coef[: lmax + 1]) @ P[: lmax + 1]
z = 0.8
ap = (z ** (2 * np.arange(Lfull + 1)) * coef) @ P
report["(c) hard truncation min/max (negative expected)"] = hard.min() / hard.max()
report["(c) Fejer-filtered min (must be >= 0)"] = max(0.0, -fej.min() / fej.max())
report["(c) Abel-Poisson-filtered min (must be >= 0)"] = max(0.0, -ap.min() / ap.max())
norm2 = lambda c: np.sqrt(np.sum(c**2 * 2 / (2 * np.arange(len(c)) + 1)))
Jcut = 10
tail_smoothed = norm2(np.where(np.arange(Lfull + 1) > Jcut, z ** (2 * np.arange(Lfull + 1)) * coef, 0))
bound = z ** (2 * (Jcut + 1)) * norm2(np.where(np.arange(Lfull + 1) > Jcut, coef, 0))
report["(c) tail bound violation (must be 0)"] = max(0.0, tail_smoothed - bound)

ok = True
for k, v in report.items():
    print(f"{k:58s} {v: .3e}")
for k, v in report.items():
    if k.startswith("(c) hard"):
        ok &= v < -1e-3
    else:
        ok &= v < 1e-10
print("C4", "PASS" if ok else "FAIL")
