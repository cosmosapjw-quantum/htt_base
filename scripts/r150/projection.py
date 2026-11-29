"""Low-degree signed all-m T/E/B projection in the native BASS sky convention.

Directions are OUTWARD and Q+iU uses the outward (e_theta,e_phi) dyad.
Input solid-angle weights are used as supplied, without 4*pi renormalization.
The factorial Wigner sum is deliberately independent of BASS's recurrence;
this bounded implementation supports lmax<=8 only. Units pass through.
"""
import math
import numpy as np


def _angles(directions):
    n = np.asarray(directions,dtype=float)
    if n.ndim != 2 or n.shape[1] != 3 or len(n)==0 or not np.isfinite(n).all():
        raise ValueError("expected nonempty finite Nx3 outward directions")
    norm = np.linalg.norm(n,axis=1)
    if np.max(abs(norm-1)) > 1e-9:
        raise ValueError("directions must be unit vectors")
    z = np.clip(n[:,2]/norm,-1,1)
    radius = np.hypot(n[:,0],n[:,1])/norm
    phi = np.where(radius==0,0.,np.arctan2(n[:,1],n[:,0]))
    # Stable complementary half angle near either pole.
    ch = np.sqrt((1+z)/2); sh = np.sqrt((1-z)/2)
    north = z>=0
    sh[north] = radius[north]/(2*ch[north])
    ch[~north] = radius[~north]/(2*sh[~north])
    return ch,sh,phi


def spin_harmonics(directions,lmax=8,spin=0):
    """Return [sample,l(l+1)+m] with _sY=(-1)^s sqrt((2l+1)/4pi)d[m,-s]exp(im phi)."""
    if type(lmax) is not int or not 0<=lmax<=8 or spin not in (0,2,-2):
        raise ValueError("supports integer 0<=lmax<=8 and spin 0,+2,-2")
    ch,sh,phi = _angles(directions)
    out=np.zeros((len(ch),(lmax+1)**2),complex)
    fact=[math.factorial(i) for i in range(2*lmax+1)]
    n=-spin
    for ell in range(abs(spin),lmax+1):
        for m in range(-ell,ell+1):
            pref=math.sqrt(fact[ell+n]*fact[ell-n]*fact[ell+m]*fact[ell-m])
            d=np.zeros(len(ch))
            for k in range(max(0,n-m),min(ell+n,ell-m)+1):
                denominator=fact[ell+n-k]*fact[k]*fact[ell-m-k]*fact[k-n+m]
                sign=1 if (k-m+n)%2==0 else -1
                d += (sign*pref/denominator)*ch**(2*ell-2*k+n-m)*sh**(2*k-n+m)
            out[:,ell*(ell+1)+m]=math.sqrt((2*ell+1)/(4*np.pi))*d*np.exp(1j*m*phi)
    return out


class ObserverProjector:
    """Reusable projection for one observer quadrature; accepts batch (...,N,3)."""
    def __init__(self,directions,weights,lmax=8):
        self.lmax=lmax
        self.directions=np.asarray(directions,dtype=float).copy()
        self.weights=np.asarray(weights,dtype=float).copy()
        if self.weights.shape!=(len(self.directions),) or not np.isfinite(self.weights).all() or np.any(self.weights<=0):
            raise ValueError("positive finite solid angles required")
        self.matrices=[self.weights[:,None]*spin_harmonics(self.directions,lmax,s).conj() for s in (0,2,-2)]

    def project(self,tqu):
        field=np.asarray(tqu)
        if np.iscomplexobj(field) or field.shape[-2:]!=(len(self.weights),3) or not np.isfinite(field).all():
            raise ValueError("real finite (...,N,3) T,Q,U required")
        field=field.astype(float,copy=False)
        temperature=np.einsum('nm,...n->...m',self.matrices[0],field[...,0])
        plus=np.einsum('nm,...n->...m',self.matrices[1],field[...,1]+1j*field[...,2])
        minus=np.einsum('nm,...n->...m',self.matrices[2],field[...,1]-1j*field[...,2])
        result=np.stack((temperature,-0.5*(plus+minus),0.5j*(plus-minus)),axis=-1)
        # Same exact real-field representation convention as native analyze.
        for ell in range(self.lmax+1):
            center=ell*(ell+1)
            result[...,center,:]=result[...,center,:].real
            for m in range(1,ell+1):
                result[...,center-m,:]=(-1)**m*result[...,center+m,:].conj()
        return result


def project_teb(directions,weights,tqu,lmax=8):
    return ObserverProjector(directions,weights,lmax).project(tqu)


def harmonic_rms(alm,ell_min=2):
    """R148 RMS per T/E/B: sqrt(sum_lm |a_lm|^2/(4*pi))."""
    a=np.asarray(alm)
    if a.shape[-1:]!=(3,) or type(ell_min) is not int or ell_min<0:
        raise ValueError("expected all-m T/E/B and nonnegative ell_min")
    return np.sqrt(np.sum(abs(a[...,ell_min**2:,:])**2,axis=-2)/(4*np.pi))
