#!/usr/bin/env python3
"""R154 F0: checks of the R153 formulas that do not call any R153 code.

c1  regular coefficients c_Sigma, r_Psi: adaptive DOP853 in ln y against the
    analytic limits and the values printed in R153 THEORY V3.
c2  divergence identity L(S(N,A)) = 0 with S from an independent Koszul Ricci.
c3  sign and normalization of Codazzi: the time derivative of 3 Omega F - L(Sigma)
    under the Einstein and Vlasov moment equations, on random Jacobi algebras
    with Gauss and Codazzi imposed, must vanish; the opposite sign must not.
c4  particle law: the momentum-space divergence of the Vlasov flow by finite
    differences against -3 + 2 v A.e, and <e e I> for Theta = -Psi:ee.
c5  Saha: three-stage equilibrium by brentq with CODATA constants.
"""
import argparse
import json
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

EPS = np.zeros((3, 3, 3))
for i, j, k, s in [(0, 1, 2, 1), (1, 2, 0, 1), (2, 0, 1, 1), (0, 2, 1, -1), (2, 1, 0, -1), (1, 0, 2, -1)]:
    EPS[i, j, k] = s


def structure(n, a):
    """C[c, a, b]: [e_a, e_b] = C^c_ab e_c."""
    d = np.eye(3)
    return (np.einsum("abd,dc->cab", EPS, n) + np.einsum("a,cb->cab", a, d)
            - np.einsum("b,ca->cab", a, d))


def ricci(n, a):
    """Ricci of the left-invariant metric from Koszul coefficients."""
    c = structure(n, a)
    # G[c,a,b] = <nabla_a e_b, e_c>
    g = 0.5 * (np.einsum("cab->cab", c) - np.einsum("abc->cab", c) + np.einsum("bca->cab", c))
    # R^d_{cab} = G^d_{ae}G^e_{bc} - G^d_{be}G^e_{ac} - C^e_{ab} G^d_{ec}
    r = (np.einsum("dae,ebc->dcab", g, g) - np.einsum("dbe,eac->dcab", g, g)
         - np.einsum("eab,dec->dcab", c, g))
    return np.einsum("acab->cb", r)


def lmap(t, n, a):
    return 3 * t @ a + np.einsum("abc,bd,dc->a", EPS, n, t)


def stf(m):
    m = (m + m.T) / 2
    return m - np.eye(3) * np.trace(m) / 3


def algebra(rng, kind):
    """Random symmetric N with N A = 0 (kind 'B': nonzero A in the kernel)."""
    if kind == "A":
        m = rng.normal(size=(3, 3))
        return (m + m.T) / 2 * 0.3, np.zeros(3)
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    ev = np.array([0, *rng.normal(size=2)]) * 0.3
    n = q @ np.diag(ev) @ q.T
    return (n + n.T) / 2, q[:, 0] * rng.normal() * 0.3


def c1():
    def coeff(y, f):
        x0 = math.log(1e-7 * min(1, y))
        k = lambda y: y * y / (1 + y)

        def rhs(x, u):
            y = math.exp(x)
            q = 1 - y / (2 * (1 + y))
            # u = (sigma/k, psi/k) keeps the integration well scaled
            return [(q - 2 - 2 * q) * u[0] - 1 - 1.6 * f * u[1] / (1 + y), u[0] - 2 * q * u[1]]
        c0 = 1 / (3 + 0.8 * f)
        s = solve_ivp(rhs, (x0, math.log(y)), [-c0, -c0 / 2], method="DOP853", rtol=1e-13, atol=1e-15)
        return -s.y[0, -1], s.y[1, -1] / s.y[0, -1]
    out = {}
    for y, f in [(0.034, 0.4089135831658588), (1e-7, 0.4089), (1e7, 0.4089), (0.3423, 0.40828), (3.4, 0.40828)]:
        out[f"y={y},f={f}"] = coeff(y, f)
    ref = out["y=0.034,f=0.4089135831658588"]
    out["gap_to_theory_v3"] = [ref[0] - 0.302262756362, ref[1] - 0.504627170138]
    # A start from an arbitrary irregular state converges: checked by changing x0.
    return out


def c2(rng):
    worst = 0.0
    for t in range(2000):
        n, a = algebra(rng, "AB"[t % 2])
        s = stf(ricci(n, a))
        worst = max(worst, np.linalg.norm(lmap(s, n, a)) / (np.linalg.norm(n) + np.linalg.norm(a)) ** 3)
    return worst


def c3(rng):
    """Constraint propagation for one collisionless + arbitrary (E, q, P)."""
    worst, control = 0.0, 1e9
    gauss = 0.0
    for t in range(500):
        n, a = algebra(rng, "AB"[t % 2])
        sig = stf(rng.normal(size=(3, 3))) * 0.2
        ric = ricci(n, a)
        k = -np.trace(ric) / 6
        om = 1 - np.sum(sig * sig) / 6 - k
        for sign in (1.0, -1.0):
            m = sign * lmap(sig, n, a)          # 3 Omega F = +/- L(Sigma)
            p = rng.normal(size=(3, 3))
            p = om * (0.2 * np.eye(3) + 0.05 * (p + p.T))   # Omega * P/E
            q = np.sum(sig * sig) / 3 + (om + np.trace(p)) / 2
            pi = 3 * stf(p)
            ds = (q - 2) * sig - stf(ric) + pi
            dn = q * n + sig @ n + n @ sig
            da = q * a - sig @ a
            # energy/flux per H^2: rho' law of THEORY D4.3 plus 2(1+q) from H'
            f = m / 3
            dom = (2 * (1 + q) - 3) * om - np.trace(p) - np.sum(sig * p) + 2 * a @ f
            df = (2 * (1 + q) - 4) * f - sig @ f + 3 * p @ a - a * np.trace(p) \
                + np.einsum("abc,bd,dc->a", EPS, n, p)
            dm = 3 * df
            dl = lmap(ds, n, a) + 3 * sig @ da + np.einsum("abc,bd,dc->a", EPS, dn, sig)
            r = np.linalg.norm(dm - sign * dl)
            if sign > 0:
                worst = max(worst, r)
                e = 1e-6
                dk = (-np.trace(ricci(n + e * dn, a + e * da)) + np.trace(ricci(n - e * dn, a - e * da))) / (12 * e)
                gauss = max(gauss, abs(np.sum(sig * ds) / 3 + dk + dom))
            else:
                control = min(control, r)
    return {"codazzi_propagation_max": worst, "opposite_sign_min": control, "gauss_propagation_max": gauss}


def c4(rng):
    worst = 0.0
    for t in range(500):
        n, a = algebra(rng, "AB"[t % 2])
        sig = stf(rng.normal(size=(3, 3))) * 0.2
        rot = rng.normal(size=3) * 0.1
        m = abs(rng.normal())

        def flow(p):
            e = math.sqrt(m * m + p @ p)
            u = p / math.sqrt(p @ p)
            v = math.sqrt(p @ p) / e
            return -p - sig @ p + np.cross(rot + v * np.cross(a, u) + v * (n @ u), p)
        p = rng.normal(size=3)
        h = 1e-5
        div = sum((flow(p + h * np.eye(3)[i])[i] - flow(p - h * np.eye(3)[i])[i]) / (2 * h) for i in range(3))
        want = -3 + 2 * a @ p / math.sqrt(m * m + p @ p)
        worst = max(worst, abs(div - want))
    mu, w = np.polynomial.legendre.leggauss(40)
    ph = np.arange(80) * 2 * math.pi / 80
    e = np.array([[math.sqrt(1 - x * x) * math.cos(f), math.sqrt(1 - x * x) * math.sin(f), x] for x in mu for f in ph])
    ww = np.repeat(w, 80) / 160
    psi = stf(rng.normal(size=(3, 3))) * 1e-5
    i = np.exp(-4 * np.einsum("ki,ij,kj->k", e, psi, e))
    pr = np.einsum("k,k,ki,kj->ij", ww, i, e, e) / (ww @ i)
    return {"divergence_gap": worst, "pi_over_minus_8_15_psi_gap":
            float(np.linalg.norm(stf(pr) + 8 / 15 * psi) / np.linalg.norm(8 / 15 * psi))}


def c5(rec_json):
    kb, h, me, ev = 1.380649e-23, 6.62607015e-34, 9.1093837015e-31, 1.602176634e-19
    n0 = 11.223846333047 * 0.0224 * (1 - 0.2454)
    fhe = 0.2454 / ((1 - 0.2454) * 3.97153)

    def xe(z):
        t, n = 2.7255 * (1 + z), n0 * (1 + z) ** 3
        s = lambda chi, g: g * (2 * math.pi * me * kb * t / h ** 2) ** 1.5 * math.exp(-chi * ev / (kb * t)) / n
        rh, r1, r2 = s(13.598434599702, 1), s(24.587389, 4), s(54.417765, 1)

        def g(x):
            a, b = r1 / x, r2 / x
            return rh / (x + rh) + fhe * (a + 2 * a * b) / (1 + a + a * b) - x
        return brentq(g, 1e-12, 1.3, xtol=1e-15, rtol=1e-14)
    out = {z: xe(z) for z in (1400, 1700, 2300, 3000, 5000, 6000, 7000, 8000, 10000, 20000, 1e5)}
    if rec_json:
        want = json.load(open(rec_json))
        return {"xe": out, "gap_to_rust": {z: out[z] - want[str(z)] for z in out if str(z) in want}}
    return {"xe": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec-values")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = np.random.default_rng(154)
    rep = {"schema": "htt.r154.f0_checks/1", "c1_regular_coefficients": c1(),
           "c2_divergence_identity_max": c2(rng), "c3_constraint_propagation": c3(rng),
           "c4_particle_law": c4(rng), "c5_saha": c5(a.rec_values)}
    with open(a.out, "x") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep, indent=1))
