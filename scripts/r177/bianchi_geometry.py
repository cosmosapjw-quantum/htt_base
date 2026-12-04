"""Homogeneous Einstein constraints and instantaneous scalar RKTE characteristics.

Oriented orthonormal, time-Fermi invariant triad, signature (-,+,+,+).
N,a are inverse lengths; H,sigma are inverse seconds. Normal energy, flux
(j, physical energy current c*j), pressure and stress have energy-density
units. Public routines take c,G in the same system (defaults SI).
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import brentq

from scripts.r68.fiveview_geometry import E as STF_BASIS
from scripts.r68.fiveview_geometry import stf_coordinates, stf_matrix
from scripts.r69.fiveview_response import kinetic_flux_stress_gauge

C_SI = 299792458.0
G_SI = 6.67430e-11
I3 = np.eye(3)
EPS = np.finfo(float).eps
EPSILON = np.cross(I3[:, None, :], I3[None, :, :])


class MomentBoundaryUnresolved(ValueError):
    """A nearly tangent moment pencil needs exact or higher-precision analysis."""


def _array(value, name, shape=None):
    if np.iscomplexobj(value):
        raise ValueError(f"{name} must be real")
    a = np.asarray(value, dtype=float)
    if (shape is not None and a.shape != shape) or not np.all(np.isfinite(a)):
        raise ValueError(f"{name} requires finite real values of shape {shape}")
    return a


def _scalar(value, name):
    return float(_array(value, name, ()))


def _positive(value, name):
    x = _scalar(value, name)
    if x <= 0:
        raise ValueError(f"{name} must be positive")
    return x


def _symmetric(value, name):
    a = _array(value, name, (3, 3))
    if np.max(np.abs(a-a.T)) > 1e-12*np.max(np.abs(a)):
        raise ValueError(f"{name} must be symmetric")
    return (a + a.T) / 2


def _stf(value, name):
    a = _symmetric(value, name)
    stf_coordinates(a)
    return a


def tracefree(value):
    """Orthogonal projection of a symmetric 3x3 tensor onto STF tensors."""
    a = _symmetric(value, "tensor")
    # Center before summation; an isotropic input projects exactly to zero.
    a = a - a[0, 0]*I3
    return a - (np.trace(a)/3)*I3


def _constants(c, G):
    c = _positive(c, "c")
    return c, 8*math.pi*_positive(G, "G")/c**4


@dataclass(frozen=True, eq=False)
class CodazziSpace:
    matrix: np.ndarray
    rank: int
    image_projector: np.ndarray
    pseudoinverse: np.ndarray
    kernel_basis: np.ndarray  # columns in the R68 Frobenius basis
    singular_values: np.ndarray
    rank_threshold: float


@dataclass(frozen=True, eq=False)
class LieGeometry:
    a: np.ndarray
    N: np.ndarray

    def __post_init__(self):
        a = _array(self.a, "a", (3,)).copy()
        N = _symmetric(self.N, "N")
        # Relative Jacobi test, including very small dimensional inputs.
        a_scale, N_scale = np.max(np.abs(a)), np.max(np.abs(N))
        if a_scale and N_scale and np.linalg.norm((N/N_scale) @ (a/a_scale)) > 2e-12:
            raise ValueError("Lie data violate Jacobi (N a = 0)")
        a.setflags(write=False)
        N.setflags(write=False)
        object.__setattr__(self, "a", a)
        object.__setattr__(self, "N", N)

    def structure_constants(self):
        """C[i,j,k]=<[e_i,e_j],e_k>."""
        aI = np.einsum("i,jk->ijk", self.a, I3)
        return np.einsum("ijl,kl->ijk", EPSILON, self.N) + aI-aI.swapaxes(0,1)

    def connection(self):
        """Gamma[i,j,k]=<D_i e_j,e_k> from the Koszul formula."""
        C = self.structure_constants()
        return (C-C.transpose(2,0,1)+C.transpose(1,2,0))/2

    def ricci_koszul(self):
        """Independent Riemann contraction using only brackets and connection."""
        C = self.structure_constants()
        g = self.connection()
        return (np.einsum("ijm,kmk->ij", g,g) - np.einsum("kjm,imk->ij", g,g)
                - np.einsum("kim,mjk->ij", C,g))

    def ricci(self):
        a, N = self.a, self.N
        A = np.cross(a, I3).T  # A v = a x v
        tr = np.trace(N)
        return (2*N@N - tr*N + (tr*tr/2-np.sum(N*N)-2*(a@a))*I3
                + A@N-N@A)

    def scalar_curvature(self):
        return float(np.trace(self.N)**2/2 - np.sum(self.N**2) - 6*(self.a@self.a))

    def codazzi(self, sigma):
        """L sigma = D_j sigma^j_i = -8 pi G j_i/c^3."""
        sigma = _stf(sigma, "sigma")
        return -3*sigma@self.a + np.einsum("ijk,jl,lk->i", EPSILON,sigma,tracefree(self.N))

    def codazzi_space(self, rtol=1e-12):
        """Numerical image/rank in the actual metric, with the SVD cutoff exposed."""
        rtol = _positive(rtol, "rtol")
        L = np.column_stack([self.codazzi(s) for s in STF_BASIS])
        U, singular, Vt = np.linalg.svd(L, full_matrices=True)
        scale = max(np.max(np.abs(self.N)), np.max(np.abs(self.a)))
        cutoff = max(rtol*singular[0], 32*EPS*scale)
        rank = int(np.count_nonzero(singular > cutoff))
        U_r = U[:, :rank]
        pinv = (Vt[:rank].T/singular[:rank]) @ U_r.T
        return CodazziSpace(L, rank, U_r@U_r.T, pinv, Vt[rank:].T, singular, cutoff)


def representatives(inverse_length=1.):
    """Sixteen named metric strata, with entries scaled by inverse_length."""
    scale = _positive(inverse_length, "inverse_length")
    cases = {
        "I": (0,0,0,0), "II": (0,1,0,0), "VI0": (0,0,2,-3),
        "VII0": (0,0,2,3), "VII0-degenerate": (0,0,2,2),
        "VIII": (0,-1,2,3), "VIII-degenerate": (0,-1,2,2),
        "IX": (0,1,2,3), "IX-two-equal": (0,1,2,2), "IX-round": (0,2,2,2),
        "III=VI-1": (1,0,1,-1), "IV": (1,0,2,0), "V": (1,0,0,0),
        "VIh": (1,0,2,-3), "VI-1/9": (1,0,3,-3), "VIIh": (1,0,2,3),
    }
    return {key: LieGeometry(scale*np.array([a,0,0]),scale*np.diag(d))
            for key, (a,*d) in cases.items()}


@dataclass(frozen=True, eq=False)
class Stress:
    energy: float
    j: np.ndarray
    pressure: np.ndarray

    def __post_init__(self):
        energy = _scalar(self.energy, "normal energy")
        j = _array(self.j, "j", (3,)).copy()
        pressure = _symmetric(self.pressure, "pressure")
        j.setflags(write=False)
        pressure.setflags(write=False)
        object.__setattr__(self, "energy", energy)
        object.__setattr__(self, "j", j)
        object.__setattr__(self, "pressure", pressure)

    @property
    def pi(self):
        return tracefree(self.pressure)

    def tensor(self):
        """Contravariant orthonormal T^ab, T^0i=j_i."""
        return np.block([[np.array([[self.energy]]), self.j[None,:]],
                         [self.j[:,None], self.pressure]])

    def __add__(self, other):
        if not isinstance(other, Stress):
            return NotImplemented
        return Stress(self.energy+other.energy, self.j+other.j, self.pressure+other.pressure)


def _velocity(beta):
    beta = _array(beta, "beta=v/c", (3,))
    speed = math.hypot(*beta)
    if speed >= 1:
        raise ValueError("timelike beta=v/c requires |beta|<1")
    return beta, 1/math.sqrt((1-speed)*(1+speed))


def perfect_fluid(rest_energy, pressure, beta):
    """Material velocity beta is relative to the geometric normal."""
    e = _scalar(rest_energy, "rest energy")
    p = _scalar(pressure, "rest pressure")
    if e < 0:
        raise ValueError("rest energy must be nonnegative")
    beta, gamma = _velocity(beta)
    coeff = (e+p)*gamma**2
    return Stress(coeff-p, coeff*beta, p*I3+coeff*np.outer(beta,beta))


def observer_boost(beta_observer):
    """Passive Lorentz map from normal components to the observer's tetrad."""
    b, g = _velocity(beta_observer)
    spatial = I3 + (g*(g/(g+1)))*np.outer(b,b)
    return np.block([[np.array([[g]]), -g*b[None,:]], [-g*b[:,None], spatial]])


def observed_stress(stress, beta_observer):
    transform = observer_boost(beta_observer)
    T = transform @ stress.tensor() @ transform.T
    # Congruence is symmetric; remove antisymmetric multiplication roundoff
    # before extracting a pressure block that can vanish in the rest frame.
    T = (T+T.T)/2
    return Stress(T[0,0], T[0,1:], T[1:,1:])


def constraint_sources(geometry, H, sigma, *, Lambda=0., c=C_SI, G=G_SI):
    """Return (rho,j) fixed by Hamiltonian and momentum constraints."""
    c, kappa = _constants(c,G)
    H = _scalar(H, "H")
    sigma = _stf(sigma, "sigma")
    R = geometry.scalar_curvature()
    rho = (R+(6*H*H-np.sum(sigma*sigma))/c**2-2*_scalar(Lambda,"Lambda"))/(2*kappa)
    return float(rho), -geometry.codazzi(sigma)/(kappa*c)


@dataclass(frozen=True, eq=False)
class DustRealization:
    feasible: bool
    reason: str
    shear_budget: float
    minimum_shear_squared: float
    image_residual: float
    sigma: np.ndarray | None
    rest_energy: float | None
    beta: np.ndarray | None


def construct_dust(geometry,H,energy,j,*,Lambda=0.,c=C_SI,G=G_SI,rtol=1e-12):
    """One timelike dust and one shear at fixed metric, H, energy and flux.

    Image membership uses rtol relative to the target. The squared-shear
    boundary allows roundoff in the Hamiltonian subtraction. Additional
    shears differ in the STF kernel of L.
    """
    c, kappa = _constants(c,G)
    H = _scalar(H,"H")
    rho = _scalar(energy,"energy")
    j = _array(j,"j",(3,))
    Lambda = _scalar(Lambda,"Lambda")
    space = geometry.codazzi_space(rtol)
    y = -kappa*c*j
    minimum = space.pseudoinverse@y
    m2 = float(minimum@minimum)
    residual = math.hypot(*(space.image_projector@y-y))
    terms = [6*H**2,c**2*geometry.scalar_curvature(),-2*c**2*Lambda,-2*c**2*kappa*rho]
    B = math.fsum(terms)
    roundoff = 64*EPS*(sum(map(abs,terms))+m2)
    reason = None
    if rho <= 0 or math.hypot(*j) >= rho:
        reason = "requires positive energy and strict |j| < energy"
    elif residual > rtol*math.hypot(*y):
        reason = "flux lies outside the numerical Codazzi image"
    elif B < m2-roundoff:
        reason = "insufficient squared-shear budget"
    if reason:
        return DustRealization(False,reason,B,m2,residual,None,None,None)
    coeff = minimum+math.sqrt(max(0.,B-m2))*space.kernel_basis[:,0]
    beta = j/rho
    speed = math.hypot(*beta)
    return DustRealization(True,"feasible",B,m2,residual,stf_matrix(coeff),
                           rho*(1-speed)*(1+speed),beta)


def _directions(k):
    k = _array(k, "directions")
    if k.ndim not in (1,2) or k.shape[-1] != 3 or k.size == 0:
        raise ValueError("directions must have shape (3,) or (n,3)")
    if np.any(np.abs(np.linalg.norm(k,axis=-1)-1) > 1e-12):
        raise ValueError("unit photon propagation directions required")
    return k


def _project(k, v):
    return v - np.sum(k*v,axis=-1,keepdims=True)*k


def scalar_stream(geometry,H,sigma,k,*,c=C_SI):
    """(d ln E/dt, dk/dt) for one ray or rows of unit future directions."""
    k = _directions(k)
    H = _scalar(H,"H")
    sigma = _stf(sigma,"sigma")
    c = _positive(c,"c")
    s_k = k@sigma
    radial = -H-np.sum(k*s_k,axis=-1)
    geometric = _project(k,geometry.a) + np.cross(k,k@tracefree(geometry.N))
    return radial, -_project(k,s_k)-c*geometric


@dataclass(frozen=True, eq=False)
class RecoveredStream:
    H: float
    sigma: np.ndarray
    a: np.ndarray
    N0: np.ndarray
    radial_residual: float
    angular_residual: float


def invert_scalar_stream(k,dlogE,V,*,c=C_SI,rtol=1e-11):
    """Fit the full homogeneous characteristic model to identified ray fields.

    Samples must span both design matrices. The inverse returns N0 only.
    Input must be consistent with the harmonic model within rtol. For
    class B, apply jacobi_trace separately to check Lie admissibility.
    Data need not occur in antipodal pairs. This is not a sky-map inversion.
    """
    k = _directions(k)
    if k.ndim != 2:
        raise ValueError("sampled rays must have shape (n,3)")
    c = _positive(c,"c")
    rtol = _positive(rtol,"rtol")
    rate = _array(dlogE,"radial field",(len(k),))
    V = _array(V,"directional field",k.shape)
    quadrupole = np.einsum("ni,aij,nj->na",k,STF_BASIS,k)
    radial_design = np.column_stack((np.ones(len(k)),quadrupole))
    fit, _, rank, radial_sv = np.linalg.lstsq(radial_design,-rate,rcond=rtol)
    if rank != 6:
        raise ValueError("ray sample fails to span monopole and shear")
    H = float(fit[0])
    sigma = stf_matrix(fit[1:])
    angular_cols = ([_project(k,e) for e in I3]
                    + [np.cross(k,k@e) for e in STF_BASIS])
    angular_design = np.column_stack([col.ravel() for col in angular_cols])
    target = (-V-_project(k,k@sigma))/c
    coeff, _, rank, _ = np.linalg.lstsq(angular_design,target.ravel(),rcond=rtol)
    if rank != 8:
        raise ValueError("ray sample fails to span a and trace-free N")
    radial_residual = np.linalg.norm(radial_design@fit+rate)
    angular_residual = c*np.linalg.norm(angular_design@coeff-target.ravel())
    # Radial cancellation can leave exact V=0; propagate radial fit error
    # into the angular test with a relative backward-error allowance.
    speed_norm = np.linalg.norm(V)
    angular_scale = speed_norm + math.sqrt(len(k))*np.linalg.norm(sigma)
    radial_roundoff = 32*EPS*(radial_sv[0]/radial_sv[-1])*np.linalg.norm(rate)
    if np.linalg.norm(np.sum(k*V,axis=1)) > rtol*speed_norm:
        raise ValueError("sampled angular field must be tangent to the sphere")
    if (radial_residual > rtol*np.linalg.norm(rate)
            or angular_residual > rtol*angular_scale+radial_roundoff):
        raise ValueError("sampled data are inconsistent with a homogeneous scalar generator")
    return RecoveredStream(H,sigma,coeff[:3],stf_matrix(coeff[3:]),
                           float(radial_residual),float(angular_residual))


def jacobi_trace(a,N0,*,atol=0.):
    """Class-B tau from N a=0; atol is an input uncertainty in inverse length."""
    a = _array(a,"a",(3,))
    N0 = _stf(N0,"N0")
    atol = _scalar(atol,"atol")
    if atol < 0:
        raise ValueError("atol must be nonnegative")
    scale = np.max(np.abs(a))
    if scale == 0:
        raise ValueError("Jacobi cannot determine the class-A trace")
    unit = a/scale
    unit /= np.linalg.norm(unit)
    tau = -float(unit@(N0@unit))
    if np.linalg.norm(N0@unit+tau*unit) > atol+2e-12*np.max(np.abs(N0)):
        raise ValueError("a is not an eigenvector of N0; Jacobi is incompatible")
    return tau


def class_a_trace_candidates(N0,R):
    """All signed tau from R=3 tau^2/2-tr(N0^2), up to roundoff."""
    N0 = _stf(N0,"N0")
    R = _scalar(R,"R")
    norm2 = float(np.sum(N0*N0))
    value = math.fsum([R,norm2])
    tol = 32*EPS*(abs(R)+norm2)
    if value < -tol:
        return ()
    if value <= 0.:
        return (0.,)
    root = math.sqrt(2*value/3)
    return -root,root


def shear_jet(H,sigma,sigma_dot,*,c=C_SI):
    """Y=(D_t sigma+3 H sigma)/c^2 in a common time-Fermi frame."""
    return (_stf(sigma_dot,"sigma_dot")+3*_scalar(H,"H")*_stf(sigma,"sigma"))/_positive(c,"c")**2


def timejet_radiation(geometry,Y,energy,j,*,c=C_SI,G=G_SI):
    """Required radiation pressure/moment gauge for a supplied material jet.

    energy,j are the radiation-sector inputs; Y is for pure radiation or
    has the independently known kappa*pi_other already subtracted.
    """
    _, kappa = _constants(c,G)
    Y = _stf(Y,"Y")
    energy = _positive(energy,"radiation energy")
    j = _array(j,"radiation flux",(3,))
    pi = tracefree(Y+tracefree(geometry.ricci()))/kappa
    P = energy/3*I3+pi
    gauge = kinetic_flux_stress_gauge(j/energy,pi/energy)
    return P, gauge


def _psd_interval(A,B):
    """Numerical PSD interval of A+tB for a nonzero indefinite symmetric B.

    Normalize B to spectral radius one. Diagonal Rayleigh inequalities bound
    t. On that bracket the minimum eigenvalue is concave. Its derivative for
    a simple bottom eigenvalue is v.T B v. At a multiple eigenvalue any such
    value is a supergradient, so its sign gives a valid bisection step.
    """
    slope, axes = np.linalg.eigh(B)
    scale = np.max(np.abs(slope))
    slope = slope/scale
    B = B/scale
    diag = np.diag(axes.T@A@axes)
    # One positive and one negative slope always exist for nonzero STF B.
    pos, neg = np.argmax(slope),np.argmin(slope)
    lo, hi = -diag[pos]/slope[pos], -diag[neg]/slope[neg]
    tol = 128*EPS*max(1.,np.linalg.norm(A,2),abs(lo),abs(hi))
    if lo > hi+tol:
        return None
    if lo > hi:
        lo = hi = (lo+hi)/2

    # Remove a common kernel so the concave eigenvalue is positive inside
    # a nontrivial feasible interval. This also treats saturated flux beams.
    stacked = np.vstack((A/(np.linalg.norm(A,2) or 1.),B))
    _, s, Vt = np.linalg.svd(stacked,full_matrices=False)
    keep = Vt[s>64*EPS*s[0]].T
    A = keep.T@A@keep
    B = keep.T@B@keep

    left,right = lo,hi
    for _ in range(100):
        mid = left+(right-left)/2
        if mid == left or mid == right:
            break
        _, vectors = np.linalg.eigh(A+mid*B)
        v = vectors[:,0]
        if v@(B@v) > 0:
            left = mid
        else:
            right = mid
    def bottom(t):
        return float(np.linalg.eigvalsh(A+t*B)[0])

    center = max((lo, (left+right)/2, hi),key=bottom)
    peak = bottom(center)
    if peak < -tol:
        return None
    if peak <= 0:
        # Small eigenvalue margin does not imply a narrow interval: an almost
        # null constant direction can give a wide positive plateau. A singleton
        # is accepted only when the independent Rayleigh brackets coincide to
        # backward error; otherwise the unresolved sign must remain explicit.
        if hi-lo <= tol:
            return float(center/scale),float(center/scale)
        raise MomentBoundaryUnresolved(
            'PSD margin is unresolved; parameter width is not certified. '
            f'peak={peak}, bracket=({lo/scale},{hi/scale}), energy_tol={tol}')
    # Scale-aware root tolerance in the dimensionless pencil coordinate.
    xtol = max(np.finfo(float).tiny,4*EPS*max(abs(lo),abs(hi)))
    lower = lo if bottom(lo) >= 0 else brentq(bottom,lo,center,xtol=xtol)
    upper = hi if bottom(hi) >= 0 else brentq(bottom,center,hi,xtol=xtol)
    return float(lower/scale),float(upper/scale)


def class_a_timejet_interval(N0,Y,energy,j,*,c=C_SI,G=G_SI):
    """Pre-Gauss closed numerical interval in dimensional tau, or None if empty.

    Pure massless matter at specified positive normal energy and flux.
    An exactly zero slope yields an unbounded or empty set. Boundaries and
    singleton classification are floating-point statements at the pencil's
    backward-error scale. Use exact arithmetic for nearly tangent branches.
    """
    _, kappa = _constants(c,G)
    N0 = _stf(N0,"N0")
    Y = _stf(Y,"Y")
    energy = _positive(energy,"radiation energy")
    j = _array(j,"radiation flux",(3,))
    f = j/energy
    pi0 = tracefree(Y+2*tracefree(N0@N0))/(kappa*energy)
    if not np.any(N0):
        gauge = kinetic_flux_stress_gauge(f,pi0)
        return (-math.inf,math.inf) if gauge["physically_admissible_first_second_moments"] else None
    schur = I3/3+pi0-np.outer(f,f)
    return _psd_interval(schur,N0/(kappa*energy))


def timejet_witness(*,length=1.,c=C_SI,G=G_SI):
    """VIII/IX Einstein time-jet witness. Outputs retain dimensional units."""
    length = _positive(length,"length")
    c,kappa = _constants(c,G)
    N0 = np.diag([-3.,1.,2.])/length
    tau = 2.5/length
    plus = LieGeometry(np.zeros(3),N0+tau*I3)
    minus = LieGeometry(np.zeros(3),N0-tau*I3)
    H = c/length
    rho,j = constraint_sources(plus,H,np.zeros((3,3)),c=c,G=G)
    Y = -tracefree(plus.ricci())
    Pplus,qplus = timejet_radiation(plus,Y,rho,j,c=c,G=G)
    Pminus,qminus = timejet_radiation(minus,Y,rho,j,c=c,G=G)
    return {
        "length":length,"c":c,"G":G,"kappa":kappa,"H":H,"energy":rho,
        "kappa_energy_length_squared":kappa*rho*length**2,
        "R":plus.scalar_curvature(),"N0":N0.tolist(),"Y":Y.tolist(),
        "signed_Gauss_roots":list(class_a_trace_candidates(N0,plus.scalar_curvature())),
        "pre_Gauss_interval":list(class_a_timejet_interval(N0,Y,rho,j,c=c,G=G)),
        "plus_P":Pplus.tolist(),"minus_P":Pminus.tolist(),
        "plus_gauge":qplus["Q_kinetic_moment_body"],"minus_gauge":qminus["Q_kinetic_moment_body"],
        "plus_admissible":qplus["physically_admissible_first_second_moments"],
        "minus_admissible":qminus["physically_admissible_first_second_moments"],
    }
