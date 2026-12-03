"""R163: PSTF (Thorne STF) couplings of the fully nonlinear energy-moment hierarchy.
For a rank-l STF multipole P(e) = F_{A_l} e^{A_l}, written as a harmonic polynomial, apply the
verified kinematic operator  O[P] = -k R P + V . grad_S P  with
   R = -(H + sig:ee + ud.e),  V = -sig e+(sig:ee)e - ud+(ud.e)e - a+(a.e)e - e x (n e) + e x Om,
and compare its harmonic projections with the STF coefficients claimed in Volume IX."""
import numpy as np
from scipy.special import sph_harm_y
rng = np.random.default_rng(11)
nth, nph = 64, 128
x, w = np.polynomial.legendre.leggauss(nth)
TH, PH = np.meshgrid(np.arccos(x), np.linspace(0, 2*np.pi, nph, endpoint=False), indexing='ij')
W = np.outer(w, np.full(nph, 2*np.pi/nph))
E = np.stack([np.sin(TH)*np.cos(PH), np.sin(TH)*np.sin(PH), np.cos(TH)], -1)
def proj(f, L):
    out = np.zeros_like(f, dtype=complex)
    for m in range(-L, L+1):
        Y = sph_harm_y(L, m, TH, PH); out += Y*np.sum(W*np.conj(Y)*f)
    return out.real
def null_vec():
    u = rng.normal(size=3); v = rng.normal(size=3); v -= u*(u@v)/(u@u); v *= np.linalg.norm(u)/np.linalg.norm(v)
    return u + 1j*v
def harm(l, nterm=3):
    A = [null_vec() for _ in range(nterm)]; c = rng.normal(size=nterm)
    P = sum(ci*((E@a)**l) for ci, a in zip(c, A)).real
    G = sum(ci*l*np.einsum('b,...->...b', a, (E@a)**(l-1)) for ci, a in zip(c, A)).real if l >= 1 else np.zeros(E.shape)
    HH = sum(ci*l*(l-1)*np.einsum('b,c,...->...bc', a, a, (E@a)**(l-2)) for ci, a in zip(c, A)).real if l >= 2 else np.zeros(E.shape+(3,))
    return P, G, HH          # P on sphere, Euclidean gradient, Euclidean Hessian (of the homogeneous extension)
def rel(a, b, scale=None): return np.max(np.abs(a-b))/max(np.max(np.abs(b)), 1e-3*np.max(np.abs(a)) if np.max(np.abs(a))>0 else 1e-300, 1e-300)
k = 4.0
sig = rng.normal(size=(3,3)); sig = (sig+sig.T)/2; sig -= np.trace(sig)/3*np.eye(3)
n = rng.normal(size=(3,3)); n = (n+n.T)/2
ud = rng.normal(size=3); a = rng.normal(size=3); Om = rng.normal(size=3)
worst = {}
for l in range(1, 6):
    P, G, HH = harm(l)
    gS = G - E*np.einsum('...b,...b->...', E, G)[...,None]          # grad_S P
    se = E@sig; see = np.einsum('...b,...b->...', se, E)
    # --- shear
    Os = k*see*P + np.einsum('...b,...b->...', -se + see[...,None]*E, gS)
    s_same = np.einsum('...b,...b->...', se, G)/l                    # sig_bc e^c F_{bA} e^A
    tau = np.einsum('bc,...bc->...', sig, HH)/(l*(l-1)) if l >= 2 else 0*P
    worst['shear l+2'] = max(worst.get('shear l+2',0), rel(proj(Os, l+2), (k+l)*proj(see*P, l+2)))
    worst['shear l']   = max(worst.get('shear l',0),   rel(proj(Os, l), l*(2*k-3)/(2*l+3)*proj(s_same, l)))
    if l >= 2: worst['shear l-2'] = max(worst.get('shear l-2',0), np.max(np.abs(proj(Os, l-2) - l*(l-1)*(k-l-1)/((2*l-1)*(2*l+1))*tau))/np.max(np.abs(Os)))
    # --- acceleration (with the -kR part)
    ue = E@ud
    Ou = k*ue*P + np.einsum('...b,...b->...', -ud + ue[...,None]*E, gS)
    worst['accel l+1'] = max(worst.get('accel l+1',0), rel(proj(Ou, l+1), (k+l)*proj(ue*P, l+1)))
    worst['accel l-1'] = max(worst.get('accel l-1',0), np.max(np.abs(proj(Ou, l-1) - l*(k-l-1)/(2*l+1)*(G@ud)/l))/np.max(np.abs(Ou)))
    # --- structure vector a (no k part)
    ae = E@a
    Oa = np.einsum('...b,...b->...', -a + ae[...,None]*E, gS)
    worst['a l+1'] = max(worst.get('a l+1',0), rel(proj(Oa, l+1), l*proj(ae*P, l+1)))
    worst['a l-1'] = max(worst.get('a l-1',0), rel(proj(Oa, l-1), -l*(l+1)/(2*l+1)*(G@a)/l))
    # --- n (direction flow -e x n e)
    ne = E@n; exne = np.cross(E, ne)
    On = np.einsum('...b,...b->...', -exne, gS)
    wpoly = np.einsum('...b,...b->...', exne, G)/l
    worst['n l+1'] = max(worst.get('n l+1',0), rel(proj(On, l+1), -l*proj(wpoly, l+1)))
    if l >= 2:
        taup = np.einsum('...c,...d,df,...bf->...', E, np.ones(E.shape[:-1]+(3,)), n, HH)  # placeholder, replaced below
        eps = np.zeros((3,3,3)); eps[0,1,2]=eps[1,2,0]=eps[2,0,1]=1; eps[0,2,1]=eps[2,1,0]=eps[1,0,2]=-1
        taup = np.einsum('cdb,...c,df,...bf->...', eps, E, n, HH)/(l*(l-1))
        worst['n l-1'] = max(worst.get('n l-1',0), rel(proj(On, l-1), -l*(l-1)/(2*l+1)*taup))
    # --- frame rotation (e x Om)
    Oo = np.einsum('...b,...b->...', np.cross(E, Om), gS)
    worst['Om l'] = max(worst.get('Om l',0), rel(proj(Oo, l), Oo))
for key, v in worst.items(): print(f"{key:10s} max relative mismatch {v:.2e}")
