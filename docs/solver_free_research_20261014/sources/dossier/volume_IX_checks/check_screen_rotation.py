"""R163: screen (polarization basis) rotation rate along a photon in the inhomogeneous normal
frame. Parallel-transport a screen vector b (b.e = 0, b^0 = 0) with dk-free gauge and compare
its rotation about e with  omega_s = -Omega.e + n:ee - (1/2) tr n   (this volume's Omega sign)."""
import mpmath as mp, numpy as np
exec(open('check_onf_identities.py').read().split('def mx(x)')[0])
X = [mp.mpf('0.31'), mp.mpf('-0.47'), mp.mpf('0.83'), mp.mpf('0.22')]
K = kin(X); Gm = conn(X); n, Om = K['n'], K['Om']
rng = np.random.default_rng(3); worst = mp.mpf(0)
for trial in range(6):
    v = rng.normal(size=3); v /= np.linalg.norm(v)
    ev = np.array([mp.mpf(str(x)) for x in v], dtype=object); ev = ev/mp.sqrt(sum(x*x for x in ev))
    w = rng.normal(size=3); wv = np.array([mp.mpf(str(x)) for x in w], dtype=object)
    b = wv - (wv@ev)*ev; b = b/mp.sqrt(sum(x*x for x in b))
    k = np.array([mp.mpf(1)] + list(ev), dtype=object); B = np.array([mp.mpf(0)] + list(b), dtype=object)
    dB = np.array([-sum(Gm[a,bb,c]*B[bb]*k[c] for bb in range(4) for c in range(4)) for a in range(4)], dtype=object)
    db_perp = np.array([dB[al+1] - dB[0]*ev[al] for al in range(3)], dtype=object)
    exb = np.array([ev[1]*b[2]-ev[2]*b[1], ev[2]*b[0]-ev[0]*b[2], ev[0]*b[1]-ev[1]*b[0]], dtype=object)
    omega_num = db_perp @ exb
    omega_form = -(Om@ev) + ev@(n@ev) - (n[0,0]+n[1,1]+n[2,2])/2
    worst = max(worst, abs(omega_num - omega_form))
print("screen rotation omega_s = -Omega.e + n:ee - tr(n)/2 :", mp.nstr(worst, 3))
