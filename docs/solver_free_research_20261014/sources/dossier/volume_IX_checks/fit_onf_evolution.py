"""R163: identify the exact coefficients of the named 1+3 evolution equations (normal frame,
omega = 0) by least squares over generic points, using check_onf_identities.py machinery.
A correct formula shows simple rational coefficients and a residual at the FD floor."""
import mpmath as mp, numpy as np, itertools
exec(open('check_onf_identities.py').read().split('def mx(x)')[0])
def mx(x): return max(abs(v) for v in np.ravel(np.array(x, dtype=object)))
def sym(M): return (M + M.T)/2
def tf(M):
    t = (M[0,0]+M[1,1]+M[2,2])/3
    return M - t*np.eye(3, dtype=object)*1
def epsdot_vec_mat(v, M):   # (eps_{g d a} v_g M_{d b}) -> matrix [a,b]
    return np.array([[sum(EPS[g,d,a]*v[g]*M[d,b] for g in range(3) for d in range(3)) for b in range(3)] for a in range(3)], dtype=object)
def fit(rows, names, lhs):
    A = mp.matrix(rows); y = mp.matrix(lhs)
    At = A.T; c = mp.lu_solve(At*A, At*y)
    r = A*c - y
    print("   coefficients:", ", ".join(f"{n}={mp.nstr(c[i], 8)}" for i, n in enumerate(names)))
    print("   max residual:", mp.nstr(max(abs(r[i]) for i in range(r.rows)), 3), " (lhs scale", mp.nstr(max(abs(y[i]) for i in range(y.rows)), 3), ")")
pts = [[mp.mpf(s) for s in p] for p in (["0.31","-0.47","0.83","0.22"], ["-0.12","0.9","0.05","-0.61"], ["0.55","0.33","-0.71","0.4"], ["0.07","-0.2","0.36","0.94"])]
A_rows, A_lhs, N_rows, N_lhs, S_rows, S_lhs, Q_rows, Q_lhs = [], [], [], [], [], [], [], []
for X in pts:
    e = frame(X); K = kin(X); M = matter(X)
    H, sig, a, n, ud, Om = K['H'], K['sig'], K['a'], K['n'], K['ud'], K['Om']
    d0 = lambda f: dframe(f, X, 0, e)
    di = lambda f, al: dframe(f, X, al+1, e)
    e0a = d0(lambda Y: kin(Y)['a']); e0n = d0(lambda Y: kin(Y)['n']); e0s = d0(lambda Y: kin(Y)['sig'])
    dsig = [di(lambda Y: kin(Y)['sig'], al) for al in range(3)]     # dsig[g][d,b] = e_g(sig_db)
    da = [di(lambda Y: kin(Y)['a'], al) for al in range(3)]         # da[g][b] = e_g(a_b)
    dn = [di(lambda Y: kin(Y)['n'], al) for al in range(3)]
    dud = [di(lambda Y: kin(Y)['ud'], al) for al in range(3)]
    dH = [di(lambda Y: kin(Y)['H'], al) for al in range(3)]
    # --- a_alpha
    for al in range(3):
        T = [H*a[al], sum(sig[al,b]*a[b] for b in range(3)), sum(EPS[al,b,c]*Om[b]*a[c] for b in range(3) for c in range(3)),
             sum(dsig[b][b,al] for b in range(3)), sum(ud[b]*sig[b,al] for b in range(3)), dH[al], ud[al]*H]
        A_rows.append(T); A_lhs.append(e0a[al])
    # --- n^{ab}
    curl_s = np.array([[sum(EPS[g,d,al]*dsig[g][d,b] for g in range(3) for d in range(3)) for b in range(3)] for al in range(3)], dtype=object)
    for al in range(3):
        for b in range(al, 3):
            sn = sig@n; rot = epsdot_vec_mat(Om, n)
            T = [H*n[al,b], (sn + sn.T)[al,b], (rot + rot.T)[al,b], (curl_s + curl_s.T)[al,b],
                 (epsdot_vec_mat(ud, sig) + epsdot_vec_mat(ud, sig).T)[al,b], (n[0,0]+n[1,1]+n[2,2])*sig[al,b],
                 (1 if al==b else 0)*sum(sig[i,j]*n[i,j] for i in range(3) for j in range(3))]
            N_rows.append(T); N_lhs.append(e0n[al,b])
    # --- sigma_{ab}
    trn = n[0,0]+n[1,1]+n[2,2]; bmat = 2*(n@n) - trn*n
    ea_b = np.array([[da[al][b] for b in range(3)] for al in range(3)], dtype=object)
    eud = np.array([[dud[al][b] for b in range(3)] for al in range(3)], dtype=object)
    curl_n = np.array([[sum(EPS[g,d,al]*dn[g][d,b] for g in range(3) for d in range(3)) for b in range(3)] for al in range(3)], dtype=object)
    terms = [H*sig, tf(sym(eud)), tf(sym(np.outer(ud,ud))), tf(sym(np.outer(a,ud))), M['pi'], tf(sym(ea_b)), tf(bmat),
             tf(sym(curl_n)), tf(sym(epsdot_vec_mat(a, n))), tf(sym(epsdot_vec_mat(Om, sig))), tf(sym(epsdot_vec_mat(ud, n))), tf(sig@sig)]
    for al in range(3):
        for b in range(al, 3):
            if al == 2 and b == 2: continue
            S_rows.append([T_[al,b] for T_ in terms]); S_lhs.append(e0s[al,b])
    # --- q_alpha
    e0q = d0(lambda Y: matter(Y)['q']); dpi = [di(lambda Y: matter(Y)['pi'], al) for al in range(3)]; dp = [di(lambda Y: matter(Y)['p'], al) for al in range(3)]
    q, pi, mu, p = M['q'], M['pi'], M['mu'], M['p']
    for al in range(3):
        T = [H*q[al], sum(sig[al,b]*q[b] for b in range(3)), sum(EPS[al,b,c]*Om[b]*q[c] for b in range(3) for c in range(3)),
             (mu+p)*ud[al], dp[al], sum(dpi[b][b,al] for b in range(3)), sum(ud[b]*pi[b,al] for b in range(3)),
             sum(a[b]*pi[b,al] for b in range(3)), sum(EPS[al,b,c]*n[b,d]*pi[d,c] for b in range(3) for c in range(3) for d in range(3))]
        Q_rows.append(T); Q_lhs.append(e0q[al])
print("e0(a_a): terms [H a, sig.a, eps Om a, e_b sig_ba, ud_b sig_ba, e_a H, ud_a H]"); fit(A_rows, ["Ha","sig a","Om x a","div sig","ud.sig","eH","udH"], A_lhs)
print("e0(n_ab): terms [H n, sig n+n sig, rot, curl sig sym, ud x sig sym, trn sig, delta sig:n]"); fit(N_rows, ["Hn","2sym(sig n)","rot","curl sig","ud x sig","trn sig","delta sig:n"], N_lhs)
print("e0(sig_ab): terms"); fit(S_rows, ["H sig","e<a ud b>","ud ud","a ud","pi","e<a a b>","b<ab>","curl n","eps a n","eps Om sig","eps ud n","sig sig"], S_lhs)
print("e0(q_a): terms"); fit(Q_rows, ["Hq","sig q","Om x q","(mu+p)ud","e_a p","div pi","ud.pi","a.pi","eps n pi"], Q_lhs)
