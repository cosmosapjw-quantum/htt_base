"""C2. Weight-s (spin-weighted) generalized harmonics on the observer sphere:
RKTE eqs. (4.34)-(4.37) and the nonlinear polarization drift of Volume IX.

Harmonics sY_jm are built symbolically by eth-raising from Y_jm with
    eth  eta = -(sin t)^s (d_t + i csc t d_p) (sin t)^-s eta ,
    ethb eta = -(sin t)^-s (d_t - i csc t d_p) (sin t)^s eta ,
divided by the analytic ladder factors, so that
    eth sY = sqrt((j-s)(j+s+1)) s+1Y,   ethb sY = -sqrt((j+s)(j-s+1)) s-1Y .
Orthonormality on the grid checks the normalization.

Tests
 T1  orthonormality of sY_jm, |s| <= 3, j <= JMAX;
 T2  Bochner block K_{j,s} = j(j+1) - s^2 from <D eta, D eta> with
     |D eta|^2 = (|eth eta|^2 + |ethb eta|^2)/2 (RKTE (4.35), canonical line);
 T3  axial streaming, RKTE (4.34): cos(t) sY_jm = a_{j+1} Y_{j+1} + b_j Y_j + a_j Y_{j-1},
     a_j = sqrt((j^2-s^2)(j^2-m^2)/(j^2(4j^2-1))), b_j = -s m/(j(j+1));
 T4  gradient recoupling, RKTE (4.36):
     M_{grad phi . D} = (-K M_phi + M_phi K + L(L+1) M_phi)/2,
     phi = Y_LM, L = 1, 2, weights s = 0, +2, -2, with
     grad phi . D = (eth phi ethb + ethb phi eth)/2  (dyad form (4.37));
 T5  Volume IX drift on weight s: V = grad_S phi + e x grad_S psi with
     phi = -(a + udot).e - e.sigma e/2,  psi = -Omega.e - e.n e/2, and
     X_s = V.D - i s omega_s, omega_s = Omega.e + n:ee - tr(n)/2:
     (i) X_s couples only |j - j'| <= 2;  (ii) the Omega part is the rotation
     generator (j-diagonal);  (iii) isotropic n = nu 1 gives X_s = i s nu/2.
"""
import itertools
from math import sqrt
import numpy as np
import sympy as sp

JMAX = 6
t = sp.symbols("t", real=True)

nt, nph = 40, 80
xg, wg = np.polynomial.legendre.leggauss(nt)
TH = np.arccos(xg)
PH = 2 * np.pi * np.arange(nph) / nph
W2 = np.outer(wg, np.full(nph, 2 * np.pi / nph))


def chain_factor(s, j):
    """Product of ladder coefficients from weight 0 to weight s."""
    out = 1.0
    for q in range(0, s):
        out *= sqrt((j - q) * (j + q + 1))
    for q in range(0, s, -1):
        out *= -sqrt((j + q) * (j - q + 1))
    return out


_theta = {}


def Y(s, j, m):
    """sY_jm on the (theta, phi) grid."""
    key = (s, j, m)
    if key not in _theta:
        expr = sp.expand_func(sp.Ynm(j, m, t, 0))
        q = 0
        while q < s:
            expr = -(sp.diff(expr, t) - q * sp.cot(t) * expr - m / sp.sin(t) * expr)
            q += 1
        while q > s:
            expr = -(sp.diff(expr, t) + q * sp.cot(t) * expr + m / sp.sin(t) * expr)
            q -= 1
        fun = sp.lambdify(t, expr, "numpy")
        vals = np.asarray(fun(TH), dtype=complex) * np.ones_like(TH)
        _theta[key] = vals / chain_factor(s, j)
    return _theta[key][:, None] * np.exp(1j * m * PH)[None, :]


def ip(A, B):
    return np.sum(np.conj(A) * B * W2)


def basis(s):
    return [(j, m) for j in range(abs(s), JMAX + 1) for m in range(-j, j + 1)]


ZERO = np.zeros((nt, nph), complex)


def eth_Y(s, j, m):
    c = (j - s) * (j + s + 1)
    return sqrt(c) * Y(s + 1, j, m) if c > 0 else ZERO


def ethb_Y(s, j, m):
    c = (j + s) * (j - s + 1)
    return -sqrt(c) * Y(s - 1, j, m) if c > 0 else ZERO


report = {}
# ---- T1 orthonormality
worst = 0.0
for s in range(-3, 4):
    B = basis(s)
    G = np.array([[ip(Y(s, *u), Y(s, *v)) for v in B] for u in B])
    worst = max(worst, np.max(np.abs(G - np.eye(len(B)))))
report["T1 orthonormality |s|<=3"] = worst

# ---- T2 Bochner block
worst = 0.0
for s in (0, 1, 2, -2):
    for (j, m) in basis(s):
        up, dn = eth_Y(s, j, m), ethb_Y(s, j, m)
        K = 0.5 * (ip(up, up) + ip(dn, dn)).real
        worst = max(worst, abs(K - (j * (j + 1) - s * s)))
report["T2 Bochner K=j(j+1)-s^2"] = worst

# ---- T3 axial streaming (4.34)
worst = 0.0
mu = np.cos(TH)[:, None] * np.ones((1, nph))
for s in (0, 2, -2):
    for (j, m) in basis(s):
        for (jp, mp) in basis(s):
            if mp != m:
                continue
            val = ip(Y(s, jp, m), mu * Y(s, j, m))
            if jp == j + 1:
                pred = sqrt((jp**2 - s**2) * (jp**2 - m**2) / (jp**2 * (4 * jp**2 - 1)))
            elif jp == j - 1:
                pred = sqrt((j**2 - s**2) * (j**2 - m**2) / (j**2 * (4 * j**2 - 1)))
            elif jp == j:
                pred = 0.0 if j == 0 else -s * m / (j * (j + 1))
            else:
                pred = 0.0
            worst = max(worst, abs(val - pred))
report["T3 axial streaming (4.34)"] = worst

# ---- T4 gradient recoupling (4.36)
worst = 0.0
for s in (0, 2, -2):
    B = basis(s)
    Kd = np.diag([j * (j + 1) - s * s for (j, m) in B]).astype(complex)
    for L in (1, 2):
        for M in range(-L, L + 1):
            phi, ethphi, ethbphi = Y(0, L, M), eth_Y(0, L, M), ethb_Y(0, L, M)
            Mphi = np.array([[ip(Y(s, *u), phi * Y(s, *v)) for v in B] for u in B])
            lhs = np.zeros_like(Mphi)
            for b, v in enumerate(B):
                act = 0.5 * (ethphi * ethb_Y(s, *v) + ethbphi * eth_Y(s, *v))
                for a_, u in enumerate(B):
                    lhs[a_, b] = ip(Y(s, *u), act)
            rhs = 0.5 * (-Kd @ Mphi + Mphi @ Kd + L * (L + 1) * Mphi)
            worst = max(worst, np.max(np.abs(lhs - rhs)))
report["T4 gradient recoupling (4.36)"] = worst

# ---- T5 Volume IX drift on weight s
rng = np.random.default_rng(7)
TT, PP = np.meshgrid(TH, PH, indexing="ij")
E = np.stack([np.sin(TT) * np.cos(PP), np.sin(TT) * np.sin(PP), np.cos(TT)], -1)
e_t = np.stack([np.cos(TT) * np.cos(PP), np.cos(TT) * np.sin(PP), -np.sin(TT)], -1)
e_p = np.stack([-np.sin(PP), np.cos(PP), 0 * PP], -1)
mvec = (e_t + 1j * e_p) / np.sqrt(2)
dot = lambda A, Bv: np.einsum("...i,...i->...", A, Bv)


def drift_matrix(s, V, omega_s):
    """Matrix of X_s = V.D - i s omega_s, with V.D = -(v- eth + v+ ethb)/sqrt2,
    v+ = V.m, v- = V.mbar (RKTE (4.37))."""
    vp, vm = dot(V, mvec), dot(V, np.conj(mvec))
    B = basis(s)
    X = np.zeros((len(B), len(B)), complex)
    for b, v in enumerate(B):
        act = (-(vm * eth_Y(s, *v) + vp * ethb_Y(s, *v)) / np.sqrt(2)
               - 1j * s * omega_s * Y(s, *v))
        for a_, u in enumerate(B):
            X[a_, b] = ip(Y(s, *u), act)
    return X, B


S = rng.normal(size=(3, 3)); sig = 0.5 * (S + S.T) - np.trace(S) / 3 * np.eye(3)
ud = rng.normal(size=3); av = rng.normal(size=3)
S = rng.normal(size=(3, 3)); nm = 0.5 * (S + S.T); Om = rng.normal(size=3)
sige, ne = E @ sig, E @ nm
V = (-sige + dot(E, sige)[..., None] * E - av + dot(E, av)[..., None] * E
     - ud + dot(E, ud)[..., None] * E - np.cross(E, ne) + np.cross(Om, E))
Pi = lambda vec: vec - dot(vec, E)[..., None] * E
gphi = -Pi(np.broadcast_to(av + ud, E.shape)) - Pi(sige)
gpsi = -Pi(np.broadcast_to(Om, E.shape)) - Pi(ne)
report["T5 V = grad phi + e x grad psi (pointwise)"] = np.max(np.abs(V - (gphi + np.cross(E, gpsi))))
omega_s = E @ Om + dot(E, ne) - 0.5 * np.trace(nm)
wb, wr, wi = 0.0, 0.0, 0.0
for s in (2, -2):
    X, B = drift_matrix(s, V, omega_s)
    wb = max([wb] + [abs(X[a_, b]) for a_, u in enumerate(B) for b, v in enumerate(B)
                     if abs(u[0] - v[0]) > 2])
    Xr, B = drift_matrix(s, np.cross(Om, E), E @ Om)
    wr = max([wr] + [abs(Xr[a_, b]) for a_, u in enumerate(B) for b, v in enumerate(B)
                     if u[0] != v[0]])
    nu = 0.7
    Xi, B = drift_matrix(s, 0 * E, (nu - 1.5 * nu) * np.ones(E.shape[:2]))
    wi = max(wi, np.max(np.abs(Xi - 1j * s * nu / 2 * np.eye(len(B)))))
report["T5 (i) band |j-j'|<=2 of V.D - i s omega_s"] = wb
report["T5 (ii) Omega part j-diagonal"] = wr
report["T5 (iii) isotropic n gives i s nu/2"] = wi

ok = True
for k_, v_ in report.items():
    print(f"{k_:48s} {v_:.2e}")
    ok &= v_ < 1e-10
print("C2", "PASS" if ok else "FAIL")
