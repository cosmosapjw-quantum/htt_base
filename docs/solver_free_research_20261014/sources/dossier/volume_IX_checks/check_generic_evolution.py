"""R163: generic (index-form) evolution identities for the normal frame, and the named
evolution equations of the spatial commutation functions a_alpha and n^{alpha beta}.
(1) Jacobi:  e_0(g^d_{ab}) = -e_a(g^d_{b0}) - e_b(g^d_{0a}) - g^f_{ab}g^d_{0f} - g^f_{b0}g^d_{af} - g^f_{0a}g^d_{bf}
(2) Ricci :  e_0(K_ab) = pi_ab + (mu-p)/2 delta_ab - R^g_{agb} + e_b(Gamma^0_{a0})
             - sum_f [Gamma^f_{ab}Gamma^0_{f0} - Gamma^f_{a0}Gamma^0_{fb} - g^f_{0b}Gamma^0_{af}],  K_ab = Gamma^0_{ab}
    where R^g_{agb} uses only spatial frame derivatives (c,d spatial)."""
import mpmath as mp, numpy as np
exec(open('check_onf_identities.py').read().split('def mx(x)')[0])
def mx(x): return max(abs(v) for v in np.ravel(np.array(x, dtype=object)))
X = [mp.mpf('-0.12'), mp.mpf('0.9'), mp.mpf('0.05'), mp.mpf('-0.61')]
e = frame(X); g = gamma(X); Gm = conn(X); K = kin(X); M = matter(X)
d0 = lambda f: dframe(f, X, 0, e)
dg = [dframe(gamma, X, c, e) for c in range(4)]           # dg[c][d,a,b] = e_c(g^d_ab)
# (1) Jacobi
res1 = mp.mpf(0)
for d in range(4):
    for a in range(1,4):
        for b in range(1,4):
            rhs = -dg[a][d,b,0] - dg[b][d,0,a]
            for f in range(4):
                rhs -= g[f,a,b]*g[d,0,f] + g[f,b,0]*g[d,a,f] + g[f,0,a]*g[d,b,f]
            res1 = max(res1, abs(dg[0][d,a,b] - rhs))
print("(1) generic Jacobi evolution of g^d_{ab}       :", mp.nstr(res1, 3))
# (2) Ricci-based K evolution
dG = [dframe(conn, X, c, e) for c in range(4)]            # dG[c][a,b,d] = e_c(Gamma^a_bd)
Kmat = np.array([[Gm[0,a,b] for b in range(1,4)] for a in range(1,4)], dtype=object)
H, sig = K['H'], K['sig']
print("    K_ab = Gamma^0_{ab} equals H delta + sigma   :", mp.nstr(mx(Kmat - (H*np.eye(3, dtype=object) + sig)), 3))
def Rsp(a, b, c, d):   # R^a_{bcd} with c,d spatial: needs only spatial derivatives
    s = dG[c][a,b,d] - dG[d][a,b,c]
    for f in range(4):
        s += Gm[f,b,d]*Gm[a,f,c] - Gm[f,b,c]*Gm[a,f,d] - g[f,c,d]*Gm[a,b,f]
    return s
e0K = d0(lambda Y: np.array([[conn(Y)[0,a,b] for b in range(1,4)] for a in range(1,4)], dtype=object))
res2 = mp.mpf(0)
for al in range(1,4):
    for be in range(1,4):
        rhs = M['pi'][al-1,be-1] + ((M['mu'] - M['p'])/2 if al==be else 0)
        rhs -= sum(Rsp(ga, al, ga, be) for ga in range(1,4))
        rhs += dG[be][0,al,0]
        for f in range(4):
            rhs -= Gm[f,al,be]*Gm[0,f,0] - Gm[f,al,0]*Gm[0,f,be] - g[f,0,be]*Gm[0,al,f]
        res2 = max(res2, abs(e0K[al-1,be-1] - rhs))
print("(2) generic Ricci evolution of K_ab              :", mp.nstr(res2, 3))
# (3) named a, n evolution
a, n, ud, Om = K['a'], K['n'], K['ud'], K['Om']
dOm = [dframe(lambda Y: kin(Y)['Om'], X, al+1, e) for al in range(3)]
dsig = [dframe(lambda Y: kin(Y)['sig'], X, al+1, e) for al in range(3)]
dH = [dframe(lambda Y: kin(Y)['H'], X, al+1, e) for al in range(3)]
e0a = d0(lambda Y: kin(Y)['a']); e0n = d0(lambda Y: kin(Y)['n'])
ra = []
for al in range(3):
    rhs = -H*a[al] - sum(sig[al,b]*a[b] for b in range(3)) + sum(EPS[al,b,c]*Om[c]*a[b] for b in range(3) for c in range(3))
    rhs += -(dH[al] + ud[al]*H) + sum(dsig[b][al,b] + ud[b]*sig[al,b] for b in range(3))/2
    rhs += -sum(EPS[al,b,c]*(dOm[b][c] + ud[b]*Om[c]) for b in range(3) for c in range(3))/2
    ra.append(e0a[al] - rhs)
print("(3a) e0(a_a) = -(H d_ab + sig_ab) a_b - (Om x a)_a - (e_a+ud_a)H + (1/2)(e_b+ud_b)sig_ab - (1/2)eps_abc(e_b+ud_b)Om_c :", mp.nstr(mx(ra), 3))
# n via n^{dc} = 1/2 eps_{dab} g^c_{ab} - eps_{dac} a_a, using Jacobi for e0(g) (already verified)
e0g = dg[0]
e0n_from = np.array([[sum(EPS[d,a_,b_]*e0g[c+1,a_+1,b_+1] for a_ in range(3) for b_ in range(3))/2
                      - sum(EPS[d,a_,c]*e0a[a_] for a_ in range(3)) for c in range(3)] for d in range(3)], dtype=object)
print("(3b) e0(n) from the linear map of e0(g) and e0(a):", mp.nstr(mx(e0n - e0n_from), 3))
# named n candidate (vEU form with rotation and Omega gradients)
def symm(M): return (M + M.T)/2
curl = np.array([[sum(EPS[c_,d_,al]*(dsig[c_][d_,b] + ud[c_]*sig[d_,b]) for c_ in range(3) for d_ in range(3)) for b in range(3)] for al in range(3)], dtype=object)
rot = np.array([[sum(EPS[c_,d_,al]*n[b,c_]*Om[d_] for c_ in range(3) for d_ in range(3)) for b in range(3)] for al in range(3)], dtype=object)
gradOm = np.array([[dOm[al][b] + ud[al]*Om[b] for b in range(3)] for al in range(3)], dtype=object)
divOm = sum(gradOm[i,i] for i in range(3))
cand = -H*n + 2*symm(sig@n) - symm(curl) + 2*symm(rot) - symm(gradOm) + divOm*np.eye(3, dtype=object)
best = None
for s_rot in (1, -1):
    for s_om in (1, -1):
        c2 = -H*n + 2*symm(sig@n) - symm(curl) + 2*s_rot*symm(rot) + s_om*(-symm(gradOm) + divOm*np.eye(3, dtype=object))
        r = mx(e0n - c2)
        if best is None or r < best[0]: best = (r, s_rot, s_om)
print("(3c) e0(n_ab) = -H n + 2 sig_(a^c n_b)c - eps_cd(a (e_c+ud_c) sig_b)d + 2 s1 eps_cd(a n_b)c Om_d + s2[-(e_(a+ud_(a)Om_b) + delta (e_c+ud_c)Om_c]")
print("     best signs s1, s2 =", best[1], best[2], " residual:", mp.nstr(best[0], 3), " (scale", mp.nstr(mx(e0n), 3), ")")
