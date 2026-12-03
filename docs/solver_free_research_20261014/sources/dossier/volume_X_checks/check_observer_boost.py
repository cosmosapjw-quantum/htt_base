"""C3. Observer change of generalized-harmonic moments (RKTE Sec. 4.10.1: a change
of the physical observer changes E, n and the count measure and mixes ranks).

For massless particles let F_1(n) = int E^3 f(E n) dE (energy per solid angle).
Under a boost from observer u to u' with velocity v,
    D(n) = gamma (1 - v.n),  n' = (n + (gamma-1)(n.vh) vh - gamma v) / D,
    F'_1(n') = D^4 F_1(n),    dOmega' = dOmega / D^2 .
Tests
 (a) the rank <= 2 moments of F'_1 equal Lambda T Lambda^T, with
     T^{ab} = int (1, n)^a (1, n)^b F_1 dOmega (covariance of the stress tensor);
 (b) rank mixing: a pure Legendre mode F_1 = 1 + eps P_l(mu) boosted along its
     axis feeds l' = l +- q with amplitude O((l v)^q) (the "l v" parameter);
     the measured exponents in v are q = 1, 2, and the first-order amplitude
     equals the exact coefficient v (l+1)(l+4)/(2l+1) -> v l/2, obtained from
     F' = D^4 F with (1-mu^2) P_l' = l(l+1)(P_{l-1} - P_{l+1})/(2l+1).
"""
import numpy as np
from numpy.polynomial import legendre as L

rng = np.random.default_rng(3)
nt, nph = 96, 192
x, w = np.polynomial.legendre.leggauss(nt)
TH = np.arccos(x)
PH = 2 * np.pi * np.arange(nph) / nph
TT, PP = np.meshgrid(TH, PH, indexing="ij")
WQ = np.outer(w, np.full(nph, 2 * np.pi / nph))
N = np.stack([np.sin(TT) * np.cos(PP), np.sin(TT) * np.sin(PP), np.cos(TT)], -1)


def lorentz(v):
    g = 1 / np.sqrt(1 - v @ v)
    vh = v / np.linalg.norm(v)
    Lam = np.eye(4)
    Lam[0, 0] = g
    Lam[0, 1:] = -g * v
    Lam[1:, 0] = -g * v
    Lam[1:, 1:] = np.eye(3) + (g - 1) * np.outer(vh, vh)
    return Lam, g, vh


# ---- (a) stress-tensor covariance
worst = 0.0
for trial in range(5):
    v = rng.normal(size=3)
    v *= rng.uniform(0.05, 0.6) / np.linalg.norm(v)
    Lam, g, vh = lorentz(v)
    b = 0.5 * rng.normal(size=3)
    B = rng.normal(size=(3, 3)); B = 0.3 * (B + B.T)
    F1 = np.exp(N @ b + np.einsum("...i,ij,...j->...", N, B, N))
    one_n = np.concatenate([np.ones(N.shape[:2] + (1,)), N], -1)
    T = np.einsum("ij,ija,ijb->ab", WQ * F1, one_n, one_n)
    D = g * (1 - N @ v)
    nprime = (N + (g - 1) * (N @ vh)[..., None] * vh - g * v) / D[..., None]
    one_np = np.concatenate([np.ones(N.shape[:2] + (1,)), nprime], -1)
    Tp = np.einsum("ij,ija,ijb->ab", WQ * D**2 * F1, one_np, one_np)
    worst = max(worst, np.max(np.abs(Tp - Lam @ T @ Lam.T)) / np.max(np.abs(T)))
print(f"(a) boosted rank<=2 moments vs Lambda T Lambda^T: {worst:.2e}")

# ---- (b) rank mixing along the boost axis
mu, wmu = np.polynomial.legendre.leggauss(400)


def boosted_legendre(ell, eps, vz):
    """Legendre coefficients of F'_1(mu') for F_1 = 1 + eps P_ell(mu), boost along z."""
    g = 1 / np.sqrt(1 - vz**2)
    mu_src = (mu + vz) / (1 + vz * mu)          # inverse aberration
    Dn = 1 / (g * (1 + vz * mu))                # D(n) expressed in mu'
    Fp = Dn**4 * (1 + eps * L.legval(mu_src, np.eye(ell + 1)[ell]))
    lmax = ell + 6
    P = np.array([L.legval(mu, np.eye(lmax + 1)[k]) for k in range(lmax + 1)])
    return (2 * np.arange(lmax + 1) + 1) / 2 * ((P * wmu) @ Fp)


def mixing(ell, vz, eps=1e-3):
    c = boosted_legendre(ell, eps, vz) - boosted_legendre(ell, 0.0, vz)
    return {q: abs(c[ell + q]) / eps for q in (1, 2)}


rows = []
for ell in (10, 20, 40):
    m1, m2 = mixing(ell, 1e-3), mixing(ell, 2e-3)
    e1 = np.log(m2[1] / m1[1]) / np.log(2)
    e2 = np.log(m2[2] / m1[2]) / np.log(2)
    rows.append((ell, m1[1], m1[2], e1, e2))
    print(f"(b) l={ell:3d}: amp(l+1)={m1[1]:.3e} amp(l+2)={m1[2]:.3e} "
          f"v-exponents {e1:.3f}, {e2:.3f}")
first = max(abs(r[1] / (1e-3 * (r[0] + 1) * (r[0] + 4) / (2 * r[0] + 1)) - 1) for r in rows)
print(f"(b) amp(l+1) / [v (l+1)(l+4)/(2l+1)] - 1, max over l: {first:.2e}")
ok = (worst < 1e-12
      and all(abs(r[3] - 1) < 0.01 and abs(r[4] - 2) < 0.02 for r in rows)
      and first < 5e-3)
print("C3", "PASS" if ok else "FAIL")
