# Check: derivative of the exact moving-electron Thomson term at finite background velocity beta
# equals B_beta^{-1} { [S,K4_{dU'}] + (dU'.e')(1-S) } B_beta J  (Wigner rotation drops out).
import numpy as np
exec(open('check_boost.py').read().split('for eps in')[0])   # reuse grid, J_of, exact_C, S_rest, grad_dot
def lorentz(b):
    b = np.asarray(b, float); bb = b@b; g = 1/np.sqrt(1-bb)
    L = np.eye(4); L[0,0] = g; L[0,1:] = -g*b; L[1:,0] = -g*b
    L[1:,1:] += (g-1)*np.outer(b,b)/bb
    return L
def predicted_dC(beta, dbeta):
    beta = np.asarray(beta); L = lorentz(beta); Linv = np.linalg.inv(L)
    g = 1/np.sqrt(1-beta@beta); g2 = 1/np.sqrt(1-(beta+dbeta)@(beta+dbeta))
    U = g*np.r_[1, beta]; U2 = g2*np.r_[1, beta+dbeta]
    dUp = (L@(U2-U))[1:]                     # rest-frame components of dU (time comp ~ 0)
    def to_lab(q):                            # rest direction q -> (lab direction, D=E_rest/E_lab)
        k = np.concatenate([np.ones(q.shape[:-1]+(1,)), q], -1)
        kl = np.einsum('ab,...b->...a', Linv, k)
        return kl[...,1:]/kl[...,0:1], 1.0/kl[...,0]
    def Jrest(q):
        el, D = to_lab(q); return D**4*J_of(el)
    def S_of(fun):
        vals = fun(E); mono = np.sum(W*vals)/(4*np.pi); Q = np.einsum('ij,ija,ijb->ab', W*vals, E, E)
        return lambda q: (3/(16*np.pi))*(4*np.pi*mono + np.einsum('...a,ab,...b->...', q, Q, q))
    def K4(fun, v):
        def out(q):
            phi = q@v; xi = v - phi[...,None]*q; h = 1e-5
            q2 = q + h*xi; q2 /= np.linalg.norm(q2, axis=-1)[...,None]
            q1 = q - h*xi; q1 /= np.linalg.norm(q1, axis=-1)[...,None]
            return (fun(q2)-fun(q1))/(2*h) - 4*phi*fun(q)
        return out
    SJ = S_of(Jrest); K4J = K4(Jrest, dUp); S_K4J = S_of(K4J); K4_SJ = K4(SJ, dUp)
    # lab grid -> rest directions e'
    k = np.concatenate([np.ones(E.shape[:-1]+(1,)), E], -1)
    kr = np.einsum('ab,...b->...a', L, k); ep = kr[...,1:]/kr[...,0:1]; D = kr[...,0]
    val = S_K4J(ep) - K4_SJ(ep) + (ep@dUp)*(Jrest(ep) - SJ(ep))
    return D**-3*val
beta = np.array([0.25, -0.1, 0.3])
for eps in [2e-3, 1e-3, 5e-4]:
    db = eps*np.array([-0.4, 0.7, 0.2])
    ex = exact_C(beta+db) - exact_C(beta); pr = predicted_dC(beta, db)
    print(f"|dbeta|={np.linalg.norm(db):.2e}  max|exact-pred| = {np.max(np.abs(ex-pr)):.3e}   max|pred| = {np.max(np.abs(pr)):.3e}")
