"""R163: spatial Jacobi-identity constraint of the normal frame (omega = 0) on the generic
inhomogeneous test spacetime of check_onf_identities.py:
   (C_J)_alpha = (e_beta - 2 a_beta) n^{beta alpha} + eps^{alpha beta gamma} e_beta(a_gamma) = 0,
and the direction-flow factorisation V = g x e, omega_s = g.e with
   g = -Omega + (a + udot) x e + n e - (1/2) tr(n) e - e x (sigma e)."""
import mpmath as mp, numpy as np
exec(open('check_onf_identities.py').read().split('def mx(x)')[0])
def mx(x): return max(abs(v) for v in np.ravel(np.array(x, dtype=object)))
def cr(u, v): return np.array([u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]], dtype=object)
worst = mp.mpf(0)
for X in ([mp.mpf('0.31'), mp.mpf('-0.47'), mp.mpf('0.83'), mp.mpf('0.22')],
          [mp.mpf('-0.12'), mp.mpf('0.66'), mp.mpf('0.05'), mp.mpf('-0.71')]):
    e0 = frame(X); K = kin(X); a, n = K['a'], K['n']
    ea = lambda f, al: dframe(f, X, al+1, e0)
    for al in range(3):
        t1 = sum(ea(lambda Y, b=b: kin(Y)['n'][b, al], b) for b in range(3)) - 2*sum(a[b]*n[b, al] for b in range(3))
        t2 = sum(EPS[al, b, c]*ea(lambda Y, c=c: kin(Y)['a'][c], b) for b in range(3) for c in range(3))
        worst = max(worst, abs(t1 + t2))
print("spatial Jacobi constraint (e_b-2a_b)n^ba + eps^abc e_b a_c :", mp.nstr(worst, 3))
X = [mp.mpf('0.31'), mp.mpf('-0.47'), mp.mpf('0.83'), mp.mpf('0.22')]
K = kin(X); Gm = conn(X); H, sig, a, n, ud, Om = K['H'], K['sig'], K['a'], K['n'], K['ud'], K['Om']
rng = np.random.default_rng(5); wV = wS = mp.mpf(0)
for trial in range(5):
    v = rng.normal(size=3); v /= np.linalg.norm(v)
    ev = np.array([mp.mpf(str(x)) for x in v], dtype=object); ev = ev/mp.sqrt(sum(x*x for x in ev))
    k = np.array([mp.mpf(1)] + list(ev), dtype=object)
    Rnum = -sum(Gm[0, bb, cc]*k[bb]*k[cc] for bb in range(4) for cc in range(4))
    Vnum = np.array([-sum(Gm[al+1, bb, cc]*k[bb]*k[cc] for bb in range(4) for cc in range(4)) - ev[al]*Rnum for al in range(3)], dtype=object)
    trn = n[0,0] + n[1,1] + n[2,2]
    g = -Om + cr(a + ud, ev) + n @ ev - trn/2*ev - cr(ev, sig @ ev)
    wV = max(wV, mx(Vnum - cr(g, ev)))
    w = rng.normal(size=3); wv = np.array([mp.mpf(str(x)) for x in w], dtype=object)
    b = wv - (wv @ ev)*ev; b = b/mp.sqrt(sum(x*x for x in b)); B = np.array([mp.mpf(0)] + list(b), dtype=object)
    dB = np.array([-sum(Gm[q, bb, c]*B[bb]*k[c] for bb in range(4) for c in range(4)) for q in range(4)], dtype=object)
    db_perp = np.array([dB[al+1] - dB[0]*ev[al] for al in range(3)], dtype=object)
    # full screen-vector transport: the projected change of a parallel-propagated screen vector is the
    # rigid rotation d b/d lambda = g x b (its e-component -b.V keeps b orthogonal to e)
    wS = max(wS, mx(db_perp - cr(g, b)))
print("direction flow V = g x e                         :", mp.nstr(wV, 3))
print("screen transport d b = g x b (b^0 removed mod k) :", mp.nstr(wS, 3))
