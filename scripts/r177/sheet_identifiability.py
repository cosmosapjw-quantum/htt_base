"""Exact body geometry for the class-A scalar-streaming trace ambiguity.

These functions compare admissible *sets of supplied shear jets*. They do not
infer a geometric generator or jet from a sky map. Hamiltonian and Codazzi
admissibility, common frame, and correct matter energy/flux are prior inputs.
"""
from __future__ import annotations
import math
import numpy as np
from scripts.r177.bianchi_geometry import (
    C_SI, G_SI, _array, _scalar, _positive, _stf, _constants, tracefree,
    LieGeometry, timejet_radiation,
)


def generator_jet_trace(N0, H, sigma, N0_dot):
    """Recover tau from the full angular-generator first jet when sigma != 0.

    A common time-Fermi invariant triad is required. Near-zero shear is
    ill-conditioned; no universal numerical detection threshold is asserted.
    """
    N0=_stf(N0,'N0');sigma=_stf(sigma,'sigma');dN=_stf(N0_dot,'N0_dot')
    H=_scalar(H,'H')
    scale=np.max(abs(sigma))
    if scale==0:
        raise ValueError('zero shear: the full-generator first-jet trace formula is singular')
    S=sigma/scale
    residual=dN+H*N0-tracefree(sigma@N0+N0@sigma)
    tau=float(np.sum(S*residual)/(2*scale*np.sum(S*S)))
    mismatch=residual-2*tau*sigma
    return {'tau':tau,'unmodelled_residual_norm':float(np.linalg.norm(mismatch)),
            'sigma_norm_per_second':float(np.linalg.norm(sigma)),
            'inverse_sensitivity_scale_seconds':float(1/(2*np.linalg.norm(sigma)))}


def kinetic_sheet_overlap(N0, abs_tau, energy, j, *, c=C_SI, G=G_SI):
    """Sharp radiation/positive-kinetic (energy,flux,STFstress) body overlap.

    For positive energy, d=energy-|j|²/energy. The two radiation pressure
    Schur complements have trace d and differ by Delta=2|tau|N0/kappa.
    Existence of a common jet is equivalent to ||Delta||_* <= 2d.
    At equality the allowed blocks can be singular measures. Results near the
    equality boundary carry a floating-point tolerance, with exact examples
    separately proved. Q_difference_body is a genuine radial gauge at fixed d.
    """
    _,kappa=_constants(c,G)
    N0=_stf(N0,'N0');t=_scalar(abs_tau,'abs_tau');energy=_positive(energy,'energy')
    j=_array(j,'j',(3,))
    if t<0:
        raise ValueError('abs_tau must be nonnegative')
    flux_norm=math.hypot(*j)
    flux_ratio=flux_norm/energy
    # Do not square a dimensional flux before division: that can overflow or
    # underflow while the dimensionless ratio is well resolved. Causal
    # admissibility must not borrow a tolerance from an unrelated large Delta.
    deficit=energy*(1-flux_ratio)*(1+flux_ratio)
    delta=2*t*N0/kappa
    vals,R=np.linalg.eigh(delta)
    positive=(R*np.maximum(vals,0))@R.T
    negative=(R*np.maximum(-vals,0))@R.T
    need=float(np.sum(np.maximum(vals,0)))
    tol=64*np.finfo(float).eps*max(abs(deficit),need,np.linalg.norm(delta,2))
    base_admissible=flux_norm<=energy
    # Never turn a large Q_difference_body into overlap using the much larger
    # total energy as an absolute tolerance. At d=0 only Delta=0 is allowed.
    # The diagnostic tolerance records uncertainty; it does not admit a
    # negative construction slack or fabricate a feasible witness.
    common=base_admissible and need<=deficit
    gauge=need/deficit if deficit>0 else (0. if need==0 and deficit>=0 else None)
    out={'energy':energy,'flux_norm':float(flux_norm),
         'schur_trace_budget':float(deficit),'required_positive_trace':need,
         'Q_difference_body':float(gauge) if gauge is not None else None,
         'base_moment_body_nonempty':bool(base_admissible),
         'common_jet_exists':bool(common),'backward_error_tolerance_energy':float(tol),
         'classification':'EMPTY_BASE_BODY' if not base_admissible else ('OVERLAP' if common else 'DISJOINT'),
         'delta_pi':delta.tolist(), 'scope':'fixed energy/flux and already qualified Gauss/Codazzi; common shear-jet set, no observed inference'}
    if not common:
        out['common_jet_witness']=None
        return out
    slack=max(0.,deficit-need)*np.eye(3)/3
    kinetic_flux=energy*np.outer(j/energy,j/energy)
    Pp=positive+slack+kinetic_flux
    Pm=negative+slack+kinetic_flux
    gp=LieGeometry(np.zeros(3),N0+t*np.eye(3));gm=LieGeometry(np.zeros(3),N0-t*np.eye(3))
    Yp=kappa*tracefree(Pp)-tracefree(gp.ricci())
    Ym=kappa*tracefree(Pm)-tracefree(gm.ricci())
    out['common_jet_witness']={'P_plus':Pp.tolist(),'P_minus':Pm.tolist(),'Y':Yp.tolist(),
        'jet_equality_residual':float(np.linalg.norm(Yp-Ym)),
        'pressure_trace_residual':float(max(abs(np.trace(Pp)-energy),abs(np.trace(Pm)-energy))),
        'minimum_schur_eigenvalue':float(min(np.linalg.eigvalsh(Pp-kinetic_flux)[0],np.linalg.eigvalsh(Pm-kinetic_flux)[0]))}
    return out


def zero_flux_dec_pressure_interval(energy, pi):
    """All isotropic pressures for total DEC stress at normal j=0.

    Returns a closed interval or None. This is not a nonzero-flux DEC test,
    a fluid equation of state or a kinetic realizability condition.
    """
    energy=_positive(energy,'energy');pi=_stf(pi,'pi')
    eig=np.linalg.eigvalsh(pi)
    lo=-energy-float(eig[0]);hi=energy-float(eig[-1])
    return (lo,hi) if lo<=hi else None


def comparison_examples():
    """Exact reference-unit examples, c=1 and 8 pi G=1, ell0=1."""
    c=1.;G=1/(8*math.pi);D=np.diag([-3.,1.,2.]);t=2.5;j=np.zeros(3)
    gp=LieGeometry(j,D+t*np.eye(3));gm=LieGeometry(j,D-t*np.eye(3));Y=-tracefree(gp.ricci())
    results={}
    for name,e in [('low_energy',11/16),('DEC_but_not_kinetic',14.),('touching',15.),('overlap_interior',16.)]:
        Pp,Qp=timejet_radiation(gp,Y,e,j,c=c,G=G)
        Pm,Qm=timejet_radiation(gm,Y,e,j,c=c,G=G)
        pi_minus=tracefree(Pm)
        H=math.sqrt((2*e-gp.scalar_curvature())/6)
        results[name]={'reference_units':{'c':c,'8piG':1.,'ell0':1.},'energy':e,'H':H,
            'fixed_isotropic_plus_jet_minus_pi':pi_minus.tolist(),
            'fixed_jet_Q_plus':Qp['Q_kinetic_moment_body'],'fixed_jet_Q_minus':Qm['Q_kinetic_moment_body'],
            'zero_flux_DEC_mean_pressure_interval_minus':zero_flux_dec_pressure_interval(e,pi_minus),
            'all_jet_sets':kinetic_sheet_overlap(D,t,e,j,c=c,G=G)}
    return results
