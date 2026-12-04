"""Exact VIII/IX coasting witness with a conserved phenomenological DEC source.

This is a named exact family, not a general Einstein--matter evolution solver.
The equality concerns normal homogeneous scalar photon transport only. The
source has negative mean pressure and is not a positive kinetic distribution.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import solve_ivp

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'htt/src'), str(ROOT/'htt')]
from scripts.r177 import bianchi_geometry as bg

D = np.diag([-3., 1., 2.])
ZERO3 = np.zeros((3, 3))


def massless_history_trace(D0):
    """Necessary s for a nonstationary class-A scalar-history ambiguity.

    N=(D0+s I)/A, D0 nonzero STF in a fixed Fermi frame (inverse length).
    All anisotropic stress is separately collisionless homogeneous massless
    radiation; other matter is normal-isotropic (D0:pi_other=0 suffices).
    Conserved A^4 D0:pi and Einstein shear balance force
    s=-2 tr(D0^3)/tr(D0^2). This is not a sufficiency/existence test.
    Constant A and D0=0 are not covered; there is no single-sky estimator here.
    """
    D0 = bg._stf(D0, 'D0')
    scale = np.max(np.abs(D0))
    if scale == 0:
        raise ValueError('D0=0 does not identify the trace by this condition')
    normalized = D0/scale
    return float(scale*(-2*np.trace(normalized@normalized@normalized)/np.sum(normalized**2)))


def positive(value, name):
    if np.iscomplexobj(value) or np.ndim(value) != 0:
        raise ValueError(f'{name} must be a positive finite real scalar')
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f'{name} must be a positive finite real scalar')
    return value


@dataclass(frozen=True)
class CoastingState:
    time_seconds: float
    scale: float
    H: float
    Hdot: float
    geometry: bg.LieGeometry
    source: bg.Stress
    radiation: bg.Stress
    remainder: bg.Stress
    kappa: float
    ell0: float


def coasting_background(t, branch, *, ell0=1., c=bg.C_SI, G=bg.G_SI):
    """Metric -c^2 dt^2 + (t/t0)^2 h_branch, t0=ell0/(3c), t>=t0.

    The total source is computed from the Einstein tensor, Lambda=0. A small
    separately conserved isotropic radiation component is also returned; its
    remainder obeys DEC but no microscopic action/constitutive law is supplied.
    """
    t, ell0, c, G = [positive(x, n) for x, n in
                     [(t, 't'), (ell0, 'ell0'), (c, 'c'), (G, 'G')]]
    if branch not in ('VIII', 'IX'):
        raise ValueError('this exact family has branches VIII and IX only')
    t0 = ell0/(3*c)
    if t < t0:
        raise ValueError('the certified radiation-subtraction domain is t>=t0')
    scale = t/t0
    H, Hdot = 1/t, -1/t**2
    kappa = 8*math.pi*G/c**4
    sign = 1 if branch == 'VIII' else -1
    geometry = bg.LieGeometry(np.zeros(3), (D+sign*2.5*np.eye(3))/(ell0*scale))
    R = geometry.scalar_curvature()
    # Independently recognizable warped-product Einstein projections.
    energy = (3*H**2/c**2 + R/2)/kappa
    pressure = (geometry.ricci() - R*np.eye(3)/2
                - (2*Hdot+3*H**2)*np.eye(3)/c**2)/kappa
    source = bg.Stress(energy, np.zeros(3), pressure)
    er = 1/(kappa*ell0**2*scale**4)
    radiation = bg.Stress(er, np.zeros(3), er*np.eye(3)/3)
    remainder = bg.Stress(energy-er, np.zeros(3), pressure-er*np.eye(3)/3)
    return CoastingState(t, scale, H, Hdot, geometry, source,
                         radiation, remainder, kappa, ell0)


def characteristic_control():
    """Bounded numerical check; exact equality follows from the scalar formula.

    Integrates the original N, not its explicitly trace-subtracted matrix,
    in log(t/t0). This does not integrate spatial or polarization transport.
    """
    initial = np.array([[1., 0., 0.], [1., 2., 3.], [-2., 1., .5]])
    initial /= np.linalg.norm(initial, axis=1)[:, None]
    y0 = np.concatenate([initial.ravel(), [0.]])
    grid = np.linspace(0., math.log(20.), 151)
    solutions = []
    for sign in (1, -1):
        Nbar = D+sign*2.5*np.eye(3)
        def rhs(s, y):
            k = y[:-1].reshape((-1, 3))
            return np.concatenate([(-np.cross(k, k@Nbar)/3).ravel(), [-1.]])
        sol = solve_ivp(rhs, (grid[0], grid[-1]), y0, method='DOP853',
                        t_eval=grid, rtol=2e-12, atol=2e-14)
        if not sol.success:
            raise RuntimeError(sol.message)
        solutions.append(sol.y)
    rays = solutions[0][:-1].T.reshape((-1, len(initial), 3))
    invariant = np.einsum('tni,ij,tnj->tn', rays, D, rays)
    return {
        'scale_interval': [1., 20.], 'ray_count': len(initial),
        'method': 'DOP853 in log(t/t0), original signed N matrices',
        'max_branch_trajectory_difference': float(np.max(np.abs(solutions[0]-solutions[1]))),
        'max_unit_sphere_error': float(np.max(np.abs(np.sum(rays*rays, axis=-1)-1))),
        'max_energy_log_error': float(np.max(np.abs(solutions[0][-1]+grid))),
        'max_D_quadratic_invariant_error': float(np.max(np.abs(invariant-invariant[0]))),
    }


def run():
    reference = {'c': 1., 'G': 1/(8*math.pi), 'ell0': 1.}
    rows = {}
    for branch in ('VIII', 'IX'):
        state = coasting_background(1/3, branch, **reference)
        ricci = state.geometry.ricci()
        pressure = np.linalg.eigvalsh(state.source.pressure)
        remainder_pressure = np.linalg.eigvalsh(state.remainder.pressure)
        rows[branch] = {
            'normal_energy_coefficient': state.source.energy,
            'principal_pressure_diagonal_coefficients': np.diag(state.source.pressure).tolist(),
            'spatial_Ricci_eigenvalues_coefficients': np.linalg.eigvalsh(ricci).tolist(),
            'spatial_Ricci_norm_squared_coefficient': float(np.sum(ricci*ricci)),
            'minimum_DEC_margin': float(state.source.energy-np.max(np.abs(pressure))),
            'minimum_remainder_DEC_margin_at_scale_1': float(state.remainder.energy-np.max(np.abs(remainder_pressure))),
            'D_contract_STF_Ricci': float(np.sum(D*bg.tracefree(ricci))),
            'pressure_trace_minus_energy': float(np.trace(state.source.pressure)-state.source.energy),
        }
    return {
        'owner': 'R177 conditional inverse/kinetic theory',
        'convention': 'reported coefficients in c=1,8piG=1,ell0=1 at A=1; production retains explicit c,G,ell0',
        'scope': 'exact all-time VIII/IX phenomenological DEC backgrounds, homogeneous scalar test-photon transport, t>=t0',
        'excluded_claims': ['Einstein-Vlasov solution', 'all-type global solver',
                            'identical spatial Liouville or polarization transport',
                            'observational type inference', 'new shear-free construction in general'],
        'branches': rows, 'characteristics': characteristic_control(),
        'necessary_massless_source_trace_shift': massless_history_trace(D),
        'trace_condition_scope': 'necessary only on any nonconstant scale-factor interval; all anisotropic stress from separately collisionless homogeneous massless radiation, or other stress with D:pi_other=0',
        'kinetic_obstruction': 'trace P=-energy<0; also A^4 D:pi_rad is conserved for separately collisionless massless radiation whereas required A^4 D:pi_total grows as A^2 with nonzero coefficient',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(args.output)


if __name__ == '__main__':
    main()
