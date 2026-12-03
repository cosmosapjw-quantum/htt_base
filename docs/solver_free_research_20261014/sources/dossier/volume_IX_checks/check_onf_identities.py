"""R163 check: 1+3 orthonormal-frame (normal frame, omega = 0) identities on a generic
inhomogeneous spacetime, conventions of BASS dossier Volume I (1.2):
  [e_0, e_a] = udot_a e_0 - (H delta_ab + sigma_ab - eps_abc Omega_c) e_b
  [e_a, e_b] = (2 a_[a delta_b]^c + eps_abd n^dc) e_c
Matter is defined by G_ab (Einstein tensor), so every equation checked is an identity of
geometry; a nonzero residual means a wrong formula. Photon transport coefficients are
checked against the geodesic equation in the frame.  Derivatives: 4th-order central
differences in mpmath at 40 digits."""
import itertools, sys
import mpmath as mp
import numpy as np
mp.mp.dps = 40
H_FD = mp.mpf('1e-6')
EPS = np.zeros((3,3,3), dtype=object)
for i,j,k in itertools.permutations(range(3)):
    EPS[i,j,k] = mp.mpf(np.sign(np.linalg.det(np.eye(3)[[i,j,k]])))
for i in range(3):
    for j in range(3):
        for k in range(3):
            if EPS[i,j,k] == 0: EPS[i,j,k] = mp.mpf(0)
ETA = np.diag([mp.mpf(-1), mp.mpf(1), mp.mpf(1), mp.mpf(1)]).astype(object)

def lapse(X):
    t,x,y,z = X
    return 1 + mp.mpf('0.15')*mp.sin(x + mp.mpf('0.3')*y) + mp.mpf('0.05')*mp.cos(mp.mpf('0.7')*t - z)
def Espat(X):
    t,x,y,z = X
    return [[1 + mp.mpf('0.1')*mp.sin(x + t), mp.mpf('0.05')*mp.cos(y - z), mp.mpf('0.07')*mp.sin(z + t/2)],
            [mp.mpf('0.03')*mp.cos(x*y + mp.mpf('0.2')), mp.mpf('1.2') + mp.mpf('0.08')*mp.sin(y + t), mp.mpf('0.04')*mp.cos(x - t)],
            [mp.mpf('0.06')*mp.sin(z - y), mp.mpf('0.02')*mp.cos(t + x + z), mp.mpf('0.9') + mp.mpf('0.1')*mp.cos(mp.mpf('0.7')*z + t)]]
def frame(X):
    e = np.zeros((4,4), dtype=object); e[:] = mp.mpf(0)
    e[0,0] = 1/lapse(X)
    E = Espat(X)
    for a in range(3):
        for i in range(3):
            e[a+1, i+1] = E[a][i]
    return e
def dcoord(F, X, mu):
    h = H_FD
    def at(s):
        Y = list(X); Y[mu] = Y[mu] + s*h; return F(Y)
    return (-at(2) + 8*at(1) - 8*at(-1) + at(-2)) / (12*h)
def dframe(F, X, a, e=None):
    """e_a(F) = e_a^mu d_mu F"""
    if e is None: e = frame(X)
    out = 0
    for mu in range(4):
        if e[a, mu] != 0:
            out = out + e[a, mu]*dcoord(F, X, mu)
    return out
def inv(M):
    m = mp.matrix(M.tolist()); mi = m**-1
    return np.array([[mi[i,j] for j in range(4)] for i in range(4)], dtype=object)
def gamma(X):
    e = frame(X)
    dE = [dcoord(frame, X, nu) for nu in range(4)]
    comm = np.zeros((4,4,4), dtype=object); comm[:] = mp.mpf(0)
    for a in range(4):
        for b in range(4):
            for mu in range(4):
                s = 0
                for nu in range(4):
                    s += e[a,nu]*dE[nu][b,mu] - e[b,nu]*dE[nu][a,mu]
                comm[a,b,mu] = s
    theta = inv(e.T)            # theta[c,mu] e[b,mu] = delta_cb
    g = np.zeros((4,4,4), dtype=object); g[:] = mp.mpf(0)
    for c in range(4):
        for a in range(4):
            for b in range(4):
                g[c,a,b] = sum(theta[c,mu]*comm[a,b,mu] for mu in range(4))
    return g
def kin(X, g=None):
    if g is None: g = gamma(X)
    ud = np.array([g[0,0,a+1] for a in range(3)], dtype=object)
    A = np.array([[g[b+1,0,a+1] for b in range(3)] for a in range(3)], dtype=object)  # A[a,b] = gamma^b_{0a}
    H = -(A[0,0]+A[1,1]+A[2,2])/3
    sig = np.array([[-(A[a,b]+A[b,a])/2 - (H if a==b else 0) for b in range(3)] for a in range(3)], dtype=object)
    Om = np.array([sum(EPS[c,a,b]*A[a,b] for a in range(3) for b in range(3))/2 for c in range(3)], dtype=object)
    om = np.array([g[0,a+1,b+1] for a in range(3) for b in range(3)], dtype=object)
    S = np.array([[[g[c+1,a+1,b+1] for b in range(3)] for a in range(3)] for c in range(3)], dtype=object)  # S[c,a,b]
    av = np.array([sum(S[b,a,b] for b in range(3))/2 for a in range(3)], dtype=object)
    n = np.zeros((3,3), dtype=object); n[:] = mp.mpf(0)
    for e_ in range(3):
        for c in range(3):
            s = 0
            for a in range(3):
                for b in range(3):
                    s += EPS[e_,a,b]*(S[c,a,b] - (av[a] if b==c else 0) + (av[b] if a==c else 0))
            n[e_,c] = s/2
    return dict(ud=ud, H=H, sig=sig, Om=Om, om=om, a=av, n=n)
def conn(X):
    g = gamma(X)
    gl = np.zeros((4,4,4), dtype=object)
    for c in range(4):
        gl[c] = ETA[c,c]*g[c]
    G = np.zeros((4,4,4), dtype=object)    # G[c,b,a] = Gamma_{cba}: c-component (lowered) of nabla_a e_b
    for c in range(4):
        for b in range(4):
            for a in range(4):
                G[c,b,a] = (gl[c,a,b] - gl[a,b,c] + gl[b,c,a])/2
    Gu = np.zeros((4,4,4), dtype=object)
    for c in range(4): Gu[c] = ETA[c,c]*G[c]
    return Gu   # Gu[c,b,a] = Gamma^c_{ba}
def riemann(X):
    e = frame(X); g = gamma(X); Gm = conn(X)
    dG = [dframe(conn, X, c, e) for c in range(4)]   # dG[c][a,b,d] = e_c(Gamma^a_{bd})
    R = np.zeros((4,4,4,4), dtype=object); R[:] = mp.mpf(0)
    for a in range(4):
        for b in range(4):
            for c in range(4):
                for d in range(4):
                    s = dG[c][a,b,d] - dG[d][a,b,c]
                    for f in range(4):
                        s += Gm[f,b,d]*Gm[a,f,c] - Gm[f,b,c]*Gm[a,f,d] - g[f,c,d]*Gm[a,b,f]
                    R[a,b,c,d] = s
    return R
def matter(X):
    R = riemann(X)
    Ric = np.array([[sum(R[a,b,a,d] for a in range(4)) for d in range(4)] for b in range(4)], dtype=object)
    Rs = sum(ETA[b,b]*Ric[b,b] for b in range(4))
    G = Ric - Rs*ETA/2
    mu = G[0,0]; q = np.array([-G[0,a+1] for a in range(3)], dtype=object)
    p = (G[1,1]+G[2,2]+G[3,3])/3
    pi = np.array([[G[a+1,b+1] - (p if a==b else 0) for b in range(3)] for a in range(3)], dtype=object)
    return dict(mu=mu, q=q, p=p, pi=pi)
def mx(x): return max(abs(v) for v in np.ravel(np.array(x, dtype=object)))
X0 = [mp.mpf('0.31'), mp.mpf('-0.47'), mp.mpf('0.83'), mp.mpf('0.22')]
e0 = frame(X0); K = kin(X0); M = matter(X0)
print("omega (must vanish):", mp.nstr(mx(K['om']),3), " n symmetric:", mp.nstr(mx(K['n']-K['n'].T),3))
H, sig, a, n, ud, Om = K['H'], K['sig'], K['a'], K['n'], K['ud'], K['Om']
sig2 = sum(sig[i,j]**2 for i in range(3) for j in range(3))/2
trn = n[0,0]+n[1,1]+n[2,2]; b = 2*(n@n) - trn*n; trb = b[0,0]+b[1,1]+b[2,2]
ea = lambda f, al: dframe(f, X0, al+1, e0)
div_a = sum(ea(lambda Y, i=i: kin(Y)['a'][i], i) for i in range(3))
R3 = 2*(2*div_a - 3*sum(a[i]**2 for i in range(3))) - trb/2
print("Gauss     3H^2 = sigma^2 + mu - R3/2          :", mp.nstr(3*H**2 - sig2 - M['mu'] + R3/2, 3))
eH = [ea(lambda Y: kin(Y)['H'], al) for al in range(3)]
for al in range(3):
    dsig = sum(ea(lambda Y, i=al, j=be: kin(Y)['sig'][i,j], be) for be in range(3))
    t1 = dsig - 3*sum(a[be]*sig[be,al] for be in range(3))
    t2 = sum(EPS[al,be,ga]*n[be,de]*sig[de,ga] for be in range(3) for ga in range(3) for de in range(3))
    print(f"Codazzi[{al}] (e_b-3a_b)sig^b_a - eps_abc n^b_d sig^dc - 2e_a H + q_a :", mp.nstr(t1 - t2 - 2*eH[al] + M['q'][al], 3))
e0H = dframe(lambda Y: kin(Y)['H'], X0, 0, e0)
div_ud = sum(ea(lambda Y, i=i: kin(Y)['ud'][i], i) for i in range(3))
rhs = -H**2 - 2*sig2/3 + (div_ud + sum((ud[i] - 2*a[i])*ud[i] for i in range(3)))/3 - (M['mu'] + 3*M['p'])/6
print("Raychaudhuri e0(H) = -H^2-(2/3)sig^2+(1/3)(e_a+ud_a-2a_a)ud^a-(mu+3p)/6 :", mp.nstr(e0H - rhs, 3))
e0mu = dframe(lambda Y: matter(Y)['mu'], X0, 0, e0)
div_q = sum(ea(lambda Y, i=i: matter(Y)['q'][i], i) for i in range(3))
rhs = -3*H*(M['mu'] + M['p']) - div_q - sum((2*ud[i] - 2*a[i])*M['q'][i] for i in range(3)) - sum(sig[i,j]*M['pi'][i,j] for i in range(3) for j in range(3))
print("energy  e0(mu) = -3H(mu+p) - (e_a+2ud_a-2a_a)q^a - sig:pi :", mp.nstr(e0mu - rhs, 3))
print("lapse   ud_a = e_a(ln N)                         :", mp.nstr(mx([ud[i] - ea(lambda Y: mp.log(lapse(Y)), i) for i in range(3)]), 3))
# photon transport: R = (1/E^2) dE/dlambda, V^a = (1/E) de^a/dlambda for k = (1, e)
Gm = conn(X0)
rng = np.random.default_rng(7)
worstR = worstV = mp.mpf(0); W = None
for trial in range(5):
    v = rng.normal(size=3); v = v/np.linalg.norm(v); ev = np.array([mp.mpf(str(x)) for x in v], dtype=object)
    k = np.array([mp.mpf(1)] + list(ev), dtype=object)
    Rnum = -sum(Gm[0,bb,cc]*k[bb]*k[cc] for bb in range(4) for cc in range(4))
    Vnum = np.array([-sum(Gm[al+1,bb,cc]*k[bb]*k[cc] for bb in range(4) for cc in range(4)) - ev[al]*Rnum for al in range(3)], dtype=object)
    se = sig @ ev; see = ev @ se; ude = ev @ ud; ade = ev @ a
    Rform = -H - see - ude
    ne = n @ ev; cross = np.array([ev[1]*ne[2]-ev[2]*ne[1], ev[2]*ne[0]-ev[0]*ne[2], ev[0]*ne[1]-ev[1]*ne[0]], dtype=object)
    Omx = np.array([Om[1]*ev[2]-Om[2]*ev[1], Om[2]*ev[0]-Om[0]*ev[2], Om[0]*ev[1]-Om[1]*ev[0]], dtype=object)  # Om x e
    base = -se + see*ev - a + ade*ev - cross - ud + ude*ev
    resid_plus = Vnum - (base + Omx); resid_minus = Vnum - (base - Omx)
    worstR = max(worstR, abs(Rnum - Rform))
    worstV = max(worstV, min(mx(resid_plus), mx(resid_minus)))
    W = '+Omega x e' if mx(resid_plus) < mx(resid_minus) else '-Omega x e'
print("photon  R = -H - sig:ee - ud.e                   :", mp.nstr(worstR, 3))
print("photon  V = -sig e+(sig:ee)e - a+(a.e)e - e x n e - ud+(ud.e)e", W, ":", mp.nstr(worstV, 3))
