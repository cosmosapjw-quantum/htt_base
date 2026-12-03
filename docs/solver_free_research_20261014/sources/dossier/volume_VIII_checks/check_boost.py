# Numerical checks for Volume VIII derivations (unpolarized part).
# (a) first-order moving-electron Thomson term  C = kappa{(S-1)J + [S,K4]J + phi(1-S)J}
# (b) harmonic coefficients of xi.grad Y_lm: factors -l (to l+1), l+1 (to l-1)
import numpy as np
from scipy.special import sph_harm_y
rng = np.random.default_rng(1)
nth, nph = 200, 400
x, w = np.polynomial.legendre.leggauss(nth)
th = np.arccos(x); ph = np.linspace(0, 2*np.pi, nph, endpoint=False)
TH, PH = np.meshgrid(th, ph, indexing='ij'); W = np.outer(w, np.full(nph, 2*np.pi/nph))
E = np.stack([np.sin(TH)*np.cos(PH), np.sin(TH)*np.sin(PH), np.cos(TH)], -1)
def Y(l, m, t, p): return sph_harm_y(l, m, t, p)
def J_of(e):
    # anisotropic test brightness: monopole + quadrupole + octupole, real
    t = np.arccos(np.clip(e[...,2], -1, 1)); p = np.arctan2(e[...,1], e[...,0])
    return 1.0 + 0.3*np.real(Y(2,1,t,p)) + 0.2*np.real(Y(2,0,t,p)) + 0.1*np.real(Y(3,2,t,p)) + 0.05*np.real(Y(1,1,t,p))
def S_rest(Jfun_vals):
    # unpolarized Thomson redistribution: (3/16pi) int (1+(e.e')^2) J(e') dOmega'
    mono = np.sum(W*Jfun_vals)/(4*np.pi)
    Q = np.einsum('ij,ija,ijb->ab', W*Jfun_vals, E, E)  # int J e e
    # (3/16pi)[int J + e_a e_b int J e_a e_b]
    return (3/(16*np.pi))*(4*np.pi*mono + np.einsum('ija,ab,ijb->ij', E, Q, E))
def exact_C(beta):
    b = np.asarray(beta); g = 1/np.sqrt(1-b@b)
    D = g*(1 - E@b)
    # rest-frame direction e' for lab direction e (photon), from k = n+e, u = g(1,b): e' = k/D - u (spatial part in rest frame)
    # build rest-frame components via Lorentz boost of k
    bb = b@b
    def boost(k0, k):
        bk = k@b if k.ndim==1 else k@b
        kp0 = g*(k0 - bk)
        kp = k + ((g-1)*bk/bb - g*k0)[...,None]*b
        return kp0, kp
    kp0, kp = boost(np.ones(E.shape[:2]), E)
    ep = kp/kp0[...,None]                         # rest-frame direction, D = kp0
    Jl = J_of(E)
    # rest-frame brightness as function on rest-frame sphere: J'(e') = D^4 J(e); need J' on a rest-frame grid:
    # invert map: rest grid direction q -> lab direction via inverse boost
    def inv(q):
        k0, k = boost_inv(np.ones(q.shape[:2]), q)
        return k/k0[...,None], k0
    def boost_inv(k0, k):
        bk = k@b
        kl0 = g*(k0 + bk)
        kl = k + ((g-1)*bk/bb + g*k0)[...,None]*b
        return kl0, kl
    elab, kl0 = inv(E)          # lab direction for each rest grid point; kl0 = lab energy for unit rest energy
    Drest = 1.0/kl0             # D at that lab direction = E_rest/E_lab
    Jrest_grid = Drest**4*J_of(elab)
    Srest_grid_vals = None
    # S applied on rest sphere, evaluated at ep (rest direction of each lab grid point)
    mono = np.sum(W*Jrest_grid)/(4*np.pi)
    Q = np.einsum('ij,ija,ijb->ab', W*Jrest_grid, E, E)
    S_at_ep = (3/(16*np.pi))*(4*np.pi*mono + np.einsum('ija,ab,ijb->ij', ep, Q, ep))
    return D**-3*S_at_ep - D*Jl       # kappa = 1
def grad_dot(fvals_fun, xi):
    # directional derivative along tangent field xi via finite difference on the sphere
    h = 1e-5
    e2 = E + h*xi; e2 /= np.linalg.norm(e2, axis=-1)[...,None]
    e1 = E - h*xi; e1 /= np.linalg.norm(e1, axis=-1)[...,None]
    return (fvals_fun(e2) - fvals_fun(e1))/(2*h)
def first_order(beta):
    b = np.asarray(beta); phi = E@b; xi = b - phi[...,None]*E
    J = J_of(E)
    K4J = grad_dot(J_of, xi) - 4*phi*J
    SJ = S_rest(J)
    def S_fun_on(e):  # S[J] as function of direction (degree<=2 polynomial)
        mono = np.sum(W*J)/(4*np.pi); Q = np.einsum('ij,ija,ijb->ab', W*J, E, E)
        return (3/(16*np.pi))*(4*np.pi*mono + np.einsum('...a,ab,...b->...', e, Q, e))
    K4SJ = grad_dot(S_fun_on, xi) - 4*phi*SJ
    SK4J = S_rest(K4J)
    return (SJ - J) + (SK4J - K4SJ) + phi*(J - SJ)
for eps in [1e-2, 5e-3, 2.5e-3]:
    beta = eps*np.array([0.3, -0.5, 0.8])/np.linalg.norm([0.3,-0.5,0.8])
    ex = exact_C(beta); fo = first_order(beta)
    print(f"beta={eps:.4g}  max|exact-firstorder| = {np.max(np.abs(ex-fo)):.3e}  (should scale as beta^2)  max|first-order part| = {np.max(np.abs(fo-first_order(0*beta))):.3e}")
# (b) harmonic factors
for l in [2, 3, 5]:
    m = 1; v = np.array([0.2, 0.4, -0.7]); phi = E@v; xi = v - phi[...,None]*E
    Yf = lambda e: Y(l, m, np.arccos(np.clip(e[...,2],-1,1)), np.arctan2(e[...,1], e[...,0]))
    gY = grad_dot(Yf, xi); pY = phi*Yf(E)
    for lp in [l-1, l+1]:
        num = 0; den = 0
        for mp in range(-lp, lp+1):
            Ylp = Y(lp, mp, TH, PH)
            a = np.sum(W*np.conj(Ylp)*gY); c = np.sum(W*np.conj(Ylp)*pY)
            if abs(c) > 1e-8: num += a/c; den += 1
        print(f"l={l} -> l'={lp}: ratio (xi.grad Y)/(phi Y) = {num/den:.6f}  expected {(-l if lp==l+1 else l+1)}")
