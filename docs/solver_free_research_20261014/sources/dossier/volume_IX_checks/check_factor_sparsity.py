"""R163b: support for Volume IX Addendum A, Propositions 16.1 (factorized photon operator) and
16.2 (exact Jacobian-vector product of a degree-two right-hand side).

1. For each of the 21 geometric basis coefficients c (H; 5 shear STF basis matrices; 3 for u-dot;
   3 for a; 6 symmetric basis matrices for n; 3 for Omega, dossier sign), build the matrix
   C_c[(L',M'),(L,M)] = < Y_L'M' | -k R_c Y_LM + V_c . grad_S Y_LM >  in the complex basis, with
   R and V of Volume IX (5.1)-(5.3). The tangential gradient is the Euclidean gradient of the
   degree-L homogeneous extension r^L Y_LM minus its radial part (central differences, h = 1e-5).
   Check the selection rules (Delta L as in Proposition 5.2, |Delta M| <= rank) and count nonzeros
   per row. The multipole range is a test parameter of this script, not a solver bound.
2. For the bilinear map P(g, F) = sum_c g_c C_c F, check that the central difference
   [P(U+sv) - P(U-sv)]/(2s) equals the analytic derivative for s over six decades."""
import numpy as np
from scipy.special import sph_harm_y

LTEST, k = 8, 4.0                       # test range and energy-moment index (parameters of the check)
nth, nph = 48, 96
x, w = np.polynomial.legendre.leggauss(nth)
TH, PH = np.meshgrid(np.arccos(x), np.linspace(0, 2*np.pi, nph, endpoint=False), indexing='ij')
W = np.outer(w, np.full(nph, 2*np.pi/nph))
E = np.stack([np.sin(TH)*np.cos(PH), np.sin(TH)*np.sin(PH), np.cos(TH)], -1)

def Y(L, M, P):                          # Y_LM at points P (unit or not; direction is used)
    r = np.linalg.norm(P, axis=-1)
    th = np.arccos(np.clip(P[..., 2]/r, -1, 1)); ph = np.arctan2(P[..., 1], P[..., 0])
    return sph_harm_y(L, M, th, ph)

def grad_S(L, M, h=1e-5):               # tangential gradient on the unit sphere
    G = np.zeros(E.shape, dtype=complex)
    for i in range(3):
        d = np.zeros(3); d[i] = h
        fp = np.linalg.norm(E+d, axis=-1)**L*Y(L, M, E+d); fm = np.linalg.norm(E-d, axis=-1)**L*Y(L, M, E-d)
        G[..., i] = (fp - fm)/(2*h)
    return G - E*(L*Y(L, M, E))[..., None]

modes = [(L, M) for L in range(LTEST+3) for M in range(-L, L+1)]
idx = {m: i for i, m in enumerate(modes)}
src = [(L, M) for L in range(LTEST+1) for M in range(-L, L+1)]
Yc = {m: Y(m[0], m[1], E) for m in modes}
Gs = {m: grad_S(*m) for m in src}

def basis():
    out = [('H', 0, dict(H=1.0))]
    stf = [np.diag([1, -1, 0]), np.diag([1, 1, -2])/np.sqrt(3)]
    for (i, j) in [(0, 1), (0, 2), (1, 2)]:
        m = np.zeros((3, 3)); m[i, j] = m[j, i] = 1; stf.append(m)
    for s in stf: out.append(('sigma', 2, dict(sig=s)))
    for i in range(3):
        u = np.zeros(3); u[i] = 1
        out += [('udot', 1, dict(ud=u)), ('a', 1, dict(a=u)), ('Omega', 1, dict(Om=u))]
    for (i, j) in [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]:
        m = np.zeros((3, 3)); m[i, j] = m[j, i] = 1; out.append(('n', 2, dict(n=m)))
    return out

def RV(c):
    R = np.zeros(E.shape[:-1]); V = np.zeros(E.shape)
    if 'H' in c: R -= c['H']
    if 'sig' in c:
        se = E @ c['sig']; see = np.einsum('...i,...i->...', se, E)
        R -= see; V += -se + see[..., None]*E
    if 'ud' in c:
        ue = E @ c['ud']; R -= ue; V += -c['ud'] + ue[..., None]*E
    if 'a' in c:
        ae = E @ c['a']; V += -c['a'] + ae[..., None]*E
    if 'n' in c: V += -np.cross(E, E @ c['n'])
    if 'Om' in c: V += np.cross(c['Om'], E)          # dossier sign: V contains Omega x e
    return R, V

allowed = dict(H={0}, sigma={-2, 0, 2}, udot={-1, 1}, a={-1, 1}, n={-1, 1}, Omega={0})
bound = dict(H=1, sigma=15, udot=6, a=6, n=10, Omega=3)
C = []; worst_rule = 0.0; nnz_max = {}
for name, rank, c in basis():
    R, V = RV(c)
    Mx = np.zeros((len(modes), len(src)), dtype=complex)
    for j, (L, M) in enumerate(src):
        O = -k*R*Yc[(L, M)] + np.einsum('...i,...i->...', V, Gs[(L, M)])
        for i, (Lp, Mp) in enumerate(modes):
            if abs(Lp - L) <= 2:
                Mx[i, j] = np.sum(W*np.conj(Yc[(Lp, Mp)])*O)
    scale = np.max(np.abs(Mx)); thr = 1e-8*scale
    for i, (Lp, Mp) in enumerate(modes):
        for j, (L, M) in enumerate(src):
            if abs(Mx[i, j]) > thr and ((Lp - L) not in allowed[name] or abs(Mp - M) > rank):
                worst_rule = max(worst_rule, abs(Mx[i, j])/scale)
    rows = [np.count_nonzero(np.abs(Mx[i, :]) > thr) for i in range(len(modes)) if modes[i][0] <= LTEST - 2]
    nnz_max[name] = max(nnz_max.get(name, 0), max(rows))
    C.append(Mx)
print(f"selection-rule violations (largest relative entry outside the rules): {worst_rule:.1e}")
for name in bound:
    print(f"  max nonzeros per row  {name:6s}: {nnz_max[name]:3d}   (bound {bound[name]})")
# streaming: multiplication by e_alpha
for a_ in range(3):
    Sx = np.array([[np.sum(W*np.conj(Yc[mp])*E[..., a_]*Yc[m]) for m in src] for mp in modes])
    r = max(np.count_nonzero(np.abs(Sx[i]) > 1e-8*np.max(np.abs(Sx))) for i in range(len(modes)) if modes[i][0] <= LTEST - 2)
    print(f"  max nonzeros per row  S_{a_+1}    : {r:3d}   (bound 6)")
# exact JVP of the bilinear map P(g, F) = sum_c g_c C_c F
rng = np.random.default_rng(1)
g, F = rng.normal(size=len(C)), rng.normal(size=len(src)) + 1j*rng.normal(size=len(src))
dg, dF = rng.normal(size=len(C)), rng.normal(size=len(src)) + 1j*rng.normal(size=len(src))
P = lambda g_, F_: sum(gc*(Cc @ F_) for gc, Cc in zip(g_, C))
exact = sum(dgc*(Cc @ F) + gc*(Cc @ dF) for gc, dgc, Cc in zip(g, dg, C))
for s in [1e-3, 1e-1, 1e1, 1e3]:
    cd = (P(g + s*dg, F + s*dF) - P(g - s*dg, F - s*dF))/(2*s)
    print(f"central-difference JVP, s = {s:7.0e}: relative error {np.max(np.abs(cd - exact))/np.max(np.abs(exact)):.1e}")
